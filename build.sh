#!/usr/bin/env bash
# Baut das Radj-ISO auf Basis des offiziellen archiso-"releng"-Profils.
# Muss auf einem Arch-Linux-System (oder in einem Arch-Container) als root laufen.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${WORK:-/var/tmp/radj-work}"
PROFILE="${PROFILE:-/var/tmp/radj-profile}"
OUT="${OUT:-$HERE/out}"

if [[ $EUID -ne 0 ]]; then
  echo "Bitte als root ausführen (sudo ./build.sh)" >&2
  exit 1
fi

command -v mkarchiso >/dev/null || pacman -S --needed --noconfirm archiso

rm -rf "$PROFILE" "$WORK"
cp -r /usr/share/archiso/configs/releng "$PROFILE"

# 1) Profil-Definition ersetzen (Name, Label, Publisher ...)
cp "$HERE/profiledef.sh" "$PROFILE/profiledef.sh"

# 1b) Eigene pacman.conf mit schnellen, festen Mirrors (falls vorhanden)
if [[ -f "$HERE/pacman.conf" ]]; then
  cp "$HERE/pacman.conf" "$PROFILE/pacman.conf"
fi

# 2) Zusatzpakete anhängen
grep -vE '^\s*(#|$)' "$HERE/packages.extra" >> "$PROFILE/packages.x86_64"

# 3) Branding, Desktop-Konfiguration und Dienste in das Live-System kopieren
#    (-a behält Symlinks, --remove-destination ersetzt vorhandene Dateien/Links)
cp -a --remove-destination "$HERE/airootfs/." "$PROFILE/airootfs/"
# Systemdateien im Live-System gehören root, nicht dem Build-Benutzer.
chown -R root:root "$PROFILE/airootfs"

# 3b) Releng nutzt systemd-networkd/iwd; Radj nutzt NetworkManager -> Konflikte entfernen
SYS="$PROFILE/airootfs/etc/systemd/system"
rm -f "$SYS"/multi-user.target.wants/systemd-networkd.service \
      "$SYS"/multi-user.target.wants/iwd.service \
      "$SYS"/sockets.target.wants/systemd-networkd.socket \
      "$SYS"/network-online.target.wants/systemd-networkd-wait-online.service \
      "$SYS"/dbus-org.freedesktop.network1.service

# 4) Bootmenüs ersetzen: BIOS (syslinux) und UEFI (systemd-boot)
rm -f "$PROFILE"/efiboot/loader/entries/*.conf
cp -a "$HERE/efiboot/." "$PROFILE/efiboot/"
cp -a "$HERE/syslinux/." "$PROFILE/syslinux/"
# restliche "Arch Linux"-Texte (z. B. PXE-Menü) umbenennen
grep -rlE 'Arch Linux' "$PROFILE/grub" "$PROFILE/syslinux" "$PROFILE/efiboot" 2>/dev/null \
  | xargs -r sed -i 's/Arch Linux/Radj/g'

# 5) ISO bauen
mkdir -p "$OUT"
mkarchiso -v -w "$WORK" -o "$OUT" "$PROFILE"

ISO="$(ls -1t "$OUT"/radj-*.iso | head -n1)"
( cd "$OUT" && sha256sum "$(basename "$ISO")" >"$(basename "$ISO").sha256" )

echo
echo "Fertig: $ISO ($(du -h "$ISO" | cut -f1))"
echo "Prüfsumme: $ISO.sha256"
echo "Test mit: qemu-system-x86_64 -enable-kvm -m 4G -cdrom \"$ISO\""
