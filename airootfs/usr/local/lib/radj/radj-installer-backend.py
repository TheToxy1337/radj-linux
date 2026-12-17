#!/usr/bin/env python3
"""Radj Installer – Backend.

Wird vom grafischen Installer mit root-Rechten aufgerufen:

    sudo -n python3 radj-installer-backend.py /run/radj-installer/job.json

Das Skript partitioniert den gewählten Datenträger, kopiert das laufende
Live-System (SquashFS-Inhalt) und richtet GRUB für BIOS und UEFI ein.
Die Ausgabe ist zeilenbasiert und wird vom GUI gelesen:

    STEP <n> <text>
    PROGRESS <0-100>
    LOG <text>
    DONE
    ERROR <text>
"""

from __future__ import annotations

import json
import os
import re
import shlex
import stat
import subprocess
import sys
import time

MNT = os.environ.get("RADJ_MNT", "/mnt")
SOURCE = os.environ.get("RADJ_SOURCE", "/")
CHROOT_SCRIPT = os.environ.get(
    "RADJ_CHROOT_SCRIPT", "/usr/local/lib/radj/radj-install-chroot.sh"
)

SWAP_DEV: str | None = None

GIB = 1024**3
MIN_DISK = 16 * GIB


class InstallError(Exception):
    pass


def emit(kind: str, text: str = "") -> None:
    print(f"{kind} {text}".rstrip(), flush=True)


def run(cmd, check=True, capture=False, env=None):
    emit("LOG", "$ " + " ".join(str(c) for c in cmd))
    p = subprocess.run(cmd, text=True, capture_output=capture, env=env)
    if check and p.returncode != 0:
        detail = ""
        if capture:
            detail = (p.stdout or "").strip() or (p.stderr or "").strip()
        msg = f"Befehl fehlgeschlagen ({p.returncode}): {' '.join(map(str, cmd))}"
        if detail:
            msg += f" – {detail[-400:]}"
        raise InstallError(msg)
    return p


def check_disk(disk: str) -> int:
    if not disk.startswith("/dev/"):
        raise InstallError("Ungültiger Datenträger.")
    try:
        st = os.stat(disk)
    except FileNotFoundError:
        raise InstallError(f"Datenträger {disk} existiert nicht.") from None
    if not stat.S_ISBLK(st.st_mode):
        raise InstallError(f"{disk} ist kein Blockgerät.")
    return int(run(["blockdev", "--getsize64", disk], capture=True).stdout.strip())


def live_disk() -> str | None:
    try:
        src = run(
            ["findmnt", "-no", "SOURCE", "/run/archiso/bootmnt"], capture=True
        ).stdout.strip()
    except InstallError:
        return None
    if not src:
        return None
    src = src.split("[")[0]
    if not src.startswith("/dev/"):
        return None
    try:
        parent = run(["lsblk", "-no", "PKNAME", src], capture=True).stdout.strip()
    except InstallError:
        parent = ""
    return "/dev/" + parent if parent else src


def unmount_disk(disk: str) -> None:
    p = run(["lsblk", "-lnpo", "NAME,MOUNTPOINT", disk], capture=True)
    rows = [line.split(None, 1) for line in p.stdout.splitlines()]
    for row in reversed(rows):
        if len(row) == 2 and row[1]:
            run(["umount", "-lf", row[0]], check=False)
    p = run(["lsblk", "-lnpo", "NAME,FSTYPE", disk], capture=True)
    for line in p.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == "swap":
            run(["swapoff", parts[0]], check=False)
    if os.path.ismount(MNT):
        run(["umount", "-R", MNT], check=False)


def partition(disk: str):
    global SWAP_DEV
    run(["wipefs", "-a", disk])
    run(["sgdisk", "--zap-all", disk])
    run(["sgdisk", "-n", "1:0:+1M", "-t", "1:ef02", "-c", "1:BIOS boot", disk])
    run(["sgdisk", "-n", "2:0:+512M", "-t", "2:ef00", "-c", "2:RADJ_ESP", disk])
    run(["sgdisk", "-n", "3:0:+2G", "-t", "3:8200", "-c", "3:RADJ_SWAP", disk])
    run(["sgdisk", "-n", "4:0:0", "-t", "4:8300", "-c", "4:RADJ_ROOT", disk])
    run(["partprobe", disk])
    run(["udevadm", "settle"])

    def by_partnum(num: int) -> str:
        p = run(["lsblk", "-lnpo", "NAME,PARTN", disk], capture=True)
        for line in p.stdout.splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1] == str(num):
                return parts[0]
        raise InstallError(f"Partition {num} auf {disk} nicht gefunden.")

    esp, swap, root = by_partnum(2), by_partnum(3), by_partnum(4)
    run(["mkfs.fat", "-F32", "-n", "RADJ_ESP", esp])
    run(["mkswap", "-L", "RADJ_SWAP", swap])
    fs = job["filesystem"]
    if fs == "ext4":
        run(["mkfs.ext4", "-F", "-L", "RADJ_ROOT", root])
    elif fs == "btrfs":
        run(["mkfs.btrfs", "-f", "-L", "RADJ_ROOT", root])
    elif fs == "xfs":
        run(["mkfs.xfs", "-f", "-L", "RADJ_ROOT", root])
    else:
        raise InstallError(f"Unbekanntes Dateisystem: {fs}")

    run(["mkdir", "-p", MNT])
    run(["mount", root, MNT])
    run(["mkdir", "-p", f"{MNT}/boot/efi"])
    run(["mount", esp, f"{MNT}/boot/efi"])
    run(["swapon", swap])
    SWAP_DEV = swap


def rsync_progress(line: str, last: list[int]) -> None:
    match = re.search(r"(\d+)%", line)
    if match:
        pct = int(match.group(1))
        overall = 20 + int(pct * 0.6)
        if overall != last[0]:
            last[0] = overall
            emit("PROGRESS", str(overall))
        return
    line = line.strip()
    if line:
        emit("LOG", line)


def copy_system() -> None:
    excludes = [
        "/proc/*",
        "/sys/*",
        "/dev/*",
        "/run/*",
        "/tmp/*",
        "/mnt/*",
        "/media/*",
        "/var/tmp/*",
        "/var/log/*",
        "/var/cache/pacman/pkg/*",
        "/home/*",
        "/root/*",
        "/etc/fstab",
        "/etc/machine-id",
        "/etc/resolv.conf",
        "/etc/ssh/ssh_host_*",
        "/etc/NetworkManager/system-connections/*",
        "/var/lib/NetworkManager/*",
        "/var/lib/systemd/random-seed",
        "/boot/grub/grub.cfg",
    ]
    cmd = [
        "rsync",
        "-aHAX",
        "--numeric-ids",
        "--no-inc-recursive",
        "--info=progress2",
    ]
    cmd += [f"--exclude={e}" for e in excludes]
    cmd += [SOURCE.rstrip("/") + "/", MNT + "/"]

    emit("LOG", "$ " + " ".join(cmd))
    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=0
    )
    last = [-1]
    buf = ""
    assert proc.stdout is not None
    while True:
        chunk = proc.stdout.read(4096)
        if not chunk:
            break
        buf += chunk
        while True:
            idx_cr = buf.find("\r")
            idx_nl = buf.find("\n")
            hits = [i for i in (idx_cr, idx_nl) if i >= 0]
            if not hits:
                break
            idx = min(hits)
            line, buf = buf[:idx], buf[idx + 1 :]
            rsync_progress(line, last)
    if buf.strip():
        rsync_progress(buf, last)
    if proc.wait() != 0:
        raise InstallError("Kopieren der Systemdateien ist fehlgeschlagen.")


def write_fstab() -> None:
    run(["bash", "-c", f"genfstab -U {shlex.quote(MNT)} > {shlex.quote(MNT)}/etc/fstab"])
    # resolv.conf als echte Datei, damit arch-chroot sie bind-mounten kann.
    with open(f"{MNT}/etc/resolv.conf", "w", encoding="utf-8") as fh:
        fh.write("nameserver 1.1.1.1\nnameserver 9.9.9.9\n")


def configure_system(disk: str) -> None:
    script_dst = f"{MNT}/root/radj-chroot.sh"
    run(["install", "-m", "0700", CHROOT_SCRIPT, script_dst])
    env = os.environ.copy()
    env.update(
        {
            "RADJ_USER": job["username"],
            "RADJ_FULLNAME": job["fullname"],
            "RADJ_PASSWORD": job["password"],
            "RADJ_HOSTNAME": job["hostname"],
            "RADJ_LANG": job["language"],
            "RADJ_KEYMAP": job["keymap"],
            "RADJ_XKB": job["xkb"],
            "RADJ_TZ": job["timezone"],
            "RADJ_DISK": disk,
            "RADJ_AUTOLOGIN": "1" if job.get("autologin") else "0",
        }
    )
    run(["arch-chroot", MNT, "/root/radj-chroot.sh"], env=env)
    run(["rm", "-f", script_dst], check=False)


def main() -> int:
    global job
    if len(sys.argv) != 2:
        emit("ERROR", "Aufruf: radj-installer-backend.py <job.json>")
        return 2
    with open(sys.argv[1], encoding="utf-8") as fh:
        job = json.load(fh)

    os.umask(0o077)
    disk = job["disk"]
    try:
        size = check_disk(disk)
        if SOURCE == "/":
            ld = live_disk()
            if ld and os.path.realpath(disk) == os.path.realpath(ld):
                raise InstallError("Das laufende Live-Medium kann nicht Ziel sein.")
        if size < MIN_DISK:
            raise InstallError(
                f"Der Datenträger ist zu klein ({size / GIB:.1f} GiB). "
                "Mindestens 16 GiB sind nötig."
            )

        emit("STEP", "1 Partitioniere Datenträger")
        emit("PROGRESS", "5")
        unmount_disk(disk)
        partition(disk)
        emit("PROGRESS", "18")

        emit("STEP", "2 Kopiere Systemdateien")
        emit("PROGRESS", "20")
        copy_system()
        emit("PROGRESS", "80")

        emit("STEP", "3 Konfiguriere das neue System")
        write_fstab()
        emit("PROGRESS", "84")
        configure_system(disk)
        emit("PROGRESS", "98")

        emit("STEP", "4 Fertig")
        emit("PROGRESS", "100")
        emit("DONE")
        return 0
    except InstallError as exc:
        emit("ERROR", str(exc))
        return 1
    except Exception as exc:  # noqa: BLE001 - dem GUI eine lesbare Meldung geben
        emit("ERROR", f"Unerwarteter Fehler: {exc}")
        return 1
    finally:
        # Aufräumen: erst Swap, dann die Mountpunkte.
        try:
            if SWAP_DEV:
                subprocess.run(["swapoff", SWAP_DEV], check=False)
            if os.path.ismount(MNT):
                subprocess.run(["umount", "-R", MNT], check=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
