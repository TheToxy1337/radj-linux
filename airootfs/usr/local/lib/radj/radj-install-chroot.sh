#!/usr/bin/env bash
# Radj Installer – Einrichtung des Zielsystems (läuft in arch-chroot als root).
# Alle Werte kommen als Umgebungsvariablen vom Backend.
set -euo pipefail

log() { printf 'LOG %s\n' "$*"; }
die() { printf 'ERROR %s\n' "$*"; exit 1; }

: "${RADJ_USER:?}"
: "${RADJ_FULLNAME:?}"
: "${RADJ_PASSWORD:?}"
: "${RADJ_HOSTNAME:?}"
: "${RADJ_LANG:?}"
: "${RADJ_KEYMAP:?}"
: "${RADJ_XKB:?}"
: "${RADJ_TZ:?}"
: "${RADJ_DISK:?}"
: "${RADJ_AUTOLOGIN:=0}"

log "Entferne Live-System-Anpassungen ..."
rm -f /etc/systemd/system/multi-user.target.wants/choose-mirror.service \
      /etc/systemd/system/multi-user.target.wants/livecd-talk.service \
      /etc/systemd/system/multi-user.target.wants/pacman-init.service \
      /etc/systemd/system/multi-user.target.wants/radj-live-user.service \
      /etc/systemd/system/sound.target.wants/livecd-alsa-unmuter.service
rm -f /etc/systemd/system/choose-mirror.service \
      /etc/systemd/system/livecd-talk.service \
      /etc/systemd/system/pacman-init.service \
      /etc/systemd/system/radj-live-user.service \
      /etc/systemd/system/livecd-alsa-unmuter.service \
      /usr/local/bin/radj-live-user
rm -f /etc/systemd/system/getty@tty1.service.d/autologin.conf
rmdir /etc/systemd/system/getty@tty1.service.d 2>/dev/null || true
rm -f /etc/sddm.conf.d/10-radj.conf /etc/sudoers.d/10-radj

log "Entferne Installer aus dem Zielsystem ..."
rm -f /usr/local/bin/radj-installer \
      /usr/local/bin/radj-installer-autostart \
      /usr/local/lib/radj/radj-installer-gui.py \
      /usr/local/lib/radj/radj-installer-backend.py \
      /usr/local/lib/radj/radj-install-chroot.sh \
      /usr/share/applications/radj-installer.desktop \
      /etc/xdg/autostart/radj-installer.desktop \
      /etc/skel/Desktop/install-radj.desktop
rmdir /etc/skel/Desktop 2>/dev/null || true

log "Entferne Archiso-Initramfs-Konfiguration ..."
rm -f /etc/mkinitcpio.conf.d/archiso.conf

log "Setze Rechnernamen ..."
printf '%s\n' "$RADJ_HOSTNAME" > /etc/hostname
cat > /etc/hosts <<EOF
127.0.0.1   localhost
::1         localhost
127.0.1.1   $RADJ_HOSTNAME.localdomain $RADJ_HOSTNAME
EOF

log "Setze Sprache, Tastatur und Zeitzone ..."
cat > /etc/locale.gen <<'EOF'
de_DE.UTF-8 UTF-8
en_US.UTF-8 UTF-8
EOF
locale-gen
printf 'LANG=%s.UTF-8\n' "$RADJ_LANG" > /etc/locale.conf
printf 'KEYMAP=%s\n' "$RADJ_KEYMAP" > /etc/vconsole.conf
# Wayland/labwc liest die Tastaturbelegung aus der Umgebung.
if grep -q '^XKB_DEFAULT_LAYOUT=' /etc/environment 2>/dev/null; then
  sed -i "s/^XKB_DEFAULT_LAYOUT=.*/XKB_DEFAULT_LAYOUT=$RADJ_XKB/" /etc/environment
else
  printf 'XKB_DEFAULT_LAYOUT=%s\n' "$RADJ_XKB" >> /etc/environment
fi
mkdir -p /etc/X11/xorg.conf.d
cat > /etc/X11/xorg.conf.d/00-keyboard.conf <<EOF
Section "InputClass"
        Identifier "system-keyboard"
        MatchIsKeyboard "on"
        Option "XkbLayout" "$RADJ_XKB"
EndSection
EOF
if [ -e "/usr/share/zoneinfo/$RADJ_TZ" ]; then
  ln -sf "/usr/share/zoneinfo/$RADJ_TZ" /etc/localtime
else
  die "Unbekannte Zeitzone: $RADJ_TZ"
fi
hwclock --systohc 2>/dev/null || true

log "Erzeuge neue Machine-ID ..."
rm -f /etc/machine-id /var/lib/dbus/machine-id
systemd-machine-id-setup
mkdir -p /var/lib/dbus
ln -sf /etc/machine-id /var/lib/dbus/machine-id

log "Schreibe pacman-Mirrors ..."
cat > /etc/pacman.d/mirrorlist <<'EOF'
Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch
Server = https://mirror.rackspace.com/archlinux/$repo/os/$arch
Server = https://mirrors.kernel.org/archlinux/$repo/os/$arch
EOF

log "Passe Desktop-Standardeinstellungen an ..."
DC=/etc/dconf/db/radj.d/00-radj
if [ -f "$DC" ]; then
  sed -i -E 's/^idle-delay=.*/idle-delay=uint32 300/' "$DC"
  sed -i -E 's/^lock-enabled=.*/lock-enabled=true/' "$DC"
  sed -i -E 's/^idle-activation-enabled=.*/idle-activation-enabled=true/' "$DC"
  dconf update || true
fi

log "Lege Benutzer $RADJ_USER an ..."
if id "$RADJ_USER" >/dev/null 2>&1; then
  userdel -r "$RADJ_USER" 2>/dev/null || true
fi
useradd -m -G wheel -s /bin/bash -c "$RADJ_FULLNAME" "$RADJ_USER"
for group in audio video render input; do
  if getent group "$group" >/dev/null; then
    usermod -aG "$group" "$RADJ_USER"
  fi
done
printf '%s:%s\n' "$RADJ_USER" "$RADJ_PASSWORD" | chpasswd
# Der Installer-Starter wird aus dem Live-Skel ins Benutzerkonto kopiert;
# im installierten System soll er nicht mehr auftauchen.
rm -f "/home/$RADJ_USER/Desktop/install-radj.desktop"
rmdir "/home/$RADJ_USER/Desktop" 2>/dev/null || true
passwd -l root >/dev/null 2>&1 || true
printf '%%wheel ALL=(ALL:ALL) ALL\n' > /etc/sudoers.d/10-wheel
chmod 440 /etc/sudoers.d/10-wheel

if [ "$RADJ_AUTOLOGIN" = "1" ]; then
  log "Aktiviere automatische Anmeldung ..."
  mkdir -p /etc/sddm.conf.d
  printf '[Autologin]\nUser=%s\nSession=budgie-desktop.desktop\nRelogin=false\n' \
    "$RADJ_USER" > /etc/sddm.conf.d/10-autologin.conf
else
  rm -f /etc/sddm.conf.d/10-autologin.conf
fi

log "Erzeuge Initramfs ..."
# Im Live-System liegt der Kernel nur unter /usr/lib/modules (archiso entfernt
# /boot). Für das installierte System nach /boot kopieren, damit mkinitcpio
# und GRUB ihn finden.
if [ ! -e /boot/vmlinuz-linux ]; then
  KVER=$(ls -1 /usr/lib/modules 2>/dev/null | sort -V | tail -n 1)
  if [ -n "$KVER" ] && [ -r "/usr/lib/modules/$KVER/vmlinuz" ]; then
    install -m 0644 "/usr/lib/modules/$KVER/vmlinuz" /boot/vmlinuz-linux
  else
    die "Kernelabbild nicht gefunden."
  fi
fi
mkinitcpio -P

log "Installiere GRUB (BIOS und UEFI) ..."
if [ -f /etc/default/grub ]; then
  sed -i 's/^GRUB_DISTRIBUTOR=.*/GRUB_DISTRIBUTOR="Radj"/' /etc/default/grub
  sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=5/' /etc/default/grub
fi
grub-install --target=i386-pc --recheck --no-floppy "$RADJ_DISK"
grub-install --target=x86_64-efi --efi-directory=/boot/efi \
  --bootloader-id=Radj --removable --no-nvram --recheck
if [ -d /sys/firmware/efi ]; then
  grub-install --target=x86_64-efi --efi-directory=/boot/efi \
    --bootloader-id=Radj --recheck
fi
grub-mkconfig -o /boot/grub/grub.cfg

log "Aktiviere Dienste ..."
# --root=/ erzwingt den Offline-Modus; /run ist im Chroot an den Host gebunden.
systemctl --root=/ enable NetworkManager.service
systemctl --root=/ enable sddm.service
systemctl --root=/ enable fstrim.timer 2>/dev/null || true
if [ -f /usr/lib/systemd/system/bluetooth.service ]; then
  systemctl --root=/ enable bluetooth.service 2>/dev/null || true
fi
systemctl --root=/ disable systemd-time-wait-sync.service 2>/dev/null || true

log "Räume auf ..."
rm -f /root/radj-chroot.sh /var/lib/systemd/random-seed
rm -rf /var/log/journal/* 2>/dev/null || true
find /var/log -maxdepth 1 -type f -name '*.log' -delete 2>/dev/null || true
sync
log "Systemkonfiguration abgeschlossen."
