#!/usr/bin/env bash
# Radj Linux: Live-System auf das Nötigste reduzieren.
# Wird von mkarchiso als /root/customize_airootfs.sh im Chroot ausgeführt.
set -euo pipefail

log() { printf '[radj-trim] %s\n' "$*"; }

# --- Pakete, die für Live-Desktop + archinstall nicht gebraucht werden --------
# Keine Pakete entfernen, von denen Budgie, SDDM, NetworkManager, Nautilus,
# Firefox oder archinstall abhängen. pacman löst Abhängigkeiten selbst auf.
PACKAGES=(
  clonezilla
  cloud-init
  nmap
  neovim
  iwd
  testdisk
  ddrescue
  fsarchiver
  nfs-utils
  open-iscsi
  nbd
  open-vm-tools
  virtualbox-guest-utils-nox
  hyperv
  memtest86+
  memtest86+-efi
  refind
  edk2-shell
  wvdial
  vpnc
  openconnect
  pptpclient
  xl2tpd
  irssi
  lynx
  mc
  tmux
  lftp
  tcpdump
  git
  brltty
  espeakup
  man-db
  man-pages
)

# NTFS- und GPT-Werkzeuge sollen auch dann bleiben, wenn nur Clonezilla sie
# als Abhängigkeit eingebracht hat.
for pkg in ntfs-3g gptfdisk; do
  if pacman -Qq "$pkg" >/dev/null 2>&1; then
    pacman -D --asexplicit "$pkg" >/dev/null
  fi
done

installed=()
for pkg in "${PACKAGES[@]}"; do
  if pacman -Qq "$pkg" >/dev/null 2>&1; then
    installed+=("$pkg")
  fi
done

if ((${#installed[@]})); then
  log "Entferne ${#installed[@]} nicht benötigte Pakete ..."
  pacman -Rns --noconfirm "${installed[@]}"
else
  log "Keine der optionalen Pakete installiert."
fi

# --- Reine Entwicklungs-/Dokumentationsdateien -------------------------------
log "Entferne Header, statische Bibliotheken, CMake-/pkg-config-Daten ..."
rm -rf /usr/include /usr/lib/cmake /usr/lib/pkgconfig /usr/share/pkgconfig \
       /usr/share/aclocal /usr/share/vala /usr/share/gir-1.0 /usr/share/gtk-doc \
       /usr/share/man /usr/share/doc /usr/share/info /usr/share/help \
       /usr/share/libtool /usr/share/gettext /usr/share/gdb
find /usr/lib -type f -name '*.a' \
     ! -path '/usr/lib/firmware/*' ! -path '/usr/lib/modules/*' -delete

# --- Nicht benötigte Übersetzungen und Icon-Themes ---------------------------
log "Behalte nur deutsche und englische Locales ..."
find /usr/share/locale -mindepth 1 -maxdepth 1 \
     ! -name de ! -name en ! -name en_US ! -name de_DE ! -name locale.alias \
     -exec rm -rf {} +
rm -rf /usr/share/icons/Papirus-Light /usr/share/icons/HighContrast

# Standard-Hintergründe von Budgie entfernen; das Radj-Wallpaper bleibt.
find /usr/share/backgrounds -mindepth 1 -maxdepth 1 ! -name radj -exec rm -rf {} +

# --- Überflüssige Dienste abschalten -----------------------------------------
log "Deaktiviere nicht benötigte Dienste ..."
rm -f /etc/systemd/system/cloud-init.target.wants/* \
      /etc/systemd/system/multi-user.target.wants/sshd.service \
      /etc/systemd/system/multi-user.target.wants/ModemManager.service \
      /etc/systemd/system/multi-user.target.wants/vboxservice.service \
      /etc/systemd/system/multi-user.target.wants/vmtoolsd.service \
      /etc/systemd/system/multi-user.target.wants/vmware-vmblock-fuse.service \
      /etc/systemd/system/multi-user.target.wants/hv_fcopy_daemon.service \
      /etc/systemd/system/multi-user.target.wants/hv_kvp_daemon.service \
      /etc/systemd/system/multi-user.target.wants/hv_vss_daemon.service \
      /etc/systemd/system/dbus-org.freedesktop.ModemManager1.service \
      /etc/systemd/system/sysinit.target.wants/systemd-time-wait-sync.service \
      /etc/systemd/system/sockets.target.wants/pcscd.socket

# --- Caches aktualisieren ----------------------------------------------------
if command -v ldconfig >/dev/null 2>&1; then
  ldconfig || true
fi
if command -v dconf >/dev/null 2>&1; then
  dconf update || true
fi

log "Fertig."
