# Radj Linux

Arch-basiertes Live-ISO (archiso, Profil "releng") mit eigenem Bootmenü, Budgie-Desktop (Wayland) und Radj-Branding.

## ISO bauen

Auf einem Arch-Linux-System oder in einem Arch-Container, als root (braucht Internet für die Pakete, ca. 3-4 GB Platz):

```bash
sudo ./build.sh
```

Das fertige ISO liegt danach in `out/`.

## Testen

BIOS-Modus:

```bash
qemu-system-x86_64 -enable-kvm -m 4G -cdrom out/radj-*.iso
```

UEFI-Modus (benötigt das Paket `edk2-ovmf`):

```bash
qemu-system-x86_64 -enable-kvm -m 4G -bios /usr/share/edk2/x64/OVMF.4m.fd -cdrom out/radj-*.iso
```

Auf einen USB-Stick schreiben (Gerät vorher prüfen, `/dev/sdX` wird überschrieben!):

```bash
sudo dd if=out/radj-*.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

## Was beim Start passiert

1. **Bootmenü** (BIOS: syslinux, UEFI: systemd-boot) mit vier Einträgen:
   - Radj Linux Live (grafisch)
   - Radj Linux Live (in den RAM laden)
   - Radj Linux Live (Softwaregrafik, `WLR_RENDERER=pixman`)
   - Radj Linux Rettungskonsole (Textmodus)
2. Der Dienst `radj-live-user` legt den Benutzer `radj` an (ohne Passwort, mit `sudo`).
3. **SDDM** meldet `radj` automatisch an und startet **Budgie** (Wayland, Compositor labwc) mit dunklem Theme (Materia-dark, Papirus-Dark) und dem Brotbaum-Wallpaper.
4. Auf dem Desktop liegt **"Radj installieren"**. Das startet `archinstall` in einem Terminal.

## Aufbau

| Datei | Zweck |
|---|---|
| `build.sh` | kopiert das releng-Profil, legt Branding/Menüs darüber, ruft `mkarchiso` auf |
| `profiledef.sh` | Name, Label, Version, Bootmodi, Dateirechte |
| `packages.extra` | Zusatzpakete (Budgie, SDDM, Nautilus, NetworkManager, Firefox, Tools ...) |
| `syslinux/` | BIOS-Bootmenü (Farben, Einträge, `splash.png` mit Logo) |
| `efiboot/loader/` | UEFI-Bootmenü (`loader.conf` + vier Einträge) |
| `airootfs/usr/lib/os-release` | Distro-Identität (`ID=radj`, `ID_LIKE=arch`) |
| `airootfs/etc/{issue,motd}` | Login-Banner |
| `airootfs/etc/sddm.conf.d/` | Autologin in die Budgie-Session |
| `airootfs/etc/dconf/` | Budgie-Standardeinstellungen (Theme, Icons, Wallpaper) |
| `airootfs/etc/skel/Desktop/` | Installer-Starter auf dem Desktop |
| `airootfs/etc/systemd/system/` | Dienste: SDDM, NetworkManager, Live-User |
| `airootfs/usr/local/bin/radj-live-user` | legt den Live-Benutzer an und führt `dconf update` aus |
| `airootfs/usr/share/backgrounds/radj/` | Wallpaper: `radj-brotbaum.jpg` (Standard), `radj-winterwald.jpg`, `radj-logo-dunkel.png` |
| `airootfs/usr/share/pixmaps/` | Logo als PNG (transparent) und als einfaches SVG |
| `airootfs/etc/fastfetch/`, `usr/share/radj/logo.txt` | fastfetch mit ASCII-Logo |

## Hinweise

- **Budgie 10.10 läuft nur unter Wayland.** In virtuellen Maschinen braucht der Desktop eine brauchbare Grafikemulation, z. B. `-device virtio-vga-gl -display gtk,gl=on` bei QEMU. Hilft das nicht, den Menüeintrag "Softwaregrafik" wählen.
- Das Wallpaper wird über den GNOME-Standardschlüssel `org.gnome.desktop.background` gesetzt. Ob Budgie 10.10 diesen Schlüssel auswertet, ist ungeprüft. Falls nicht, das Bild in den Budgie-Einstellungen wählen.
- Der Boot-Splash und `radj.png` stammen aus deinem Original-Logo. `radj.svg` und `logo.txt` sind nur vereinfachte Nachzeichnungen.
- Der Installer ist `archinstall` (Text-Oberfläche). Eine grafische Installation wie bei Manjaro oder EndeavourOS bräuchte Calamares. Das ist nicht in den offiziellen Arch-Repos und müsste aus dem AUR oder einem eigenen Repo kommen.
- Den Platzhalter `https://radj.example` in `profiledef.sh` und `os-release` durch deine echte URL ersetzen.
- Das ISO wurde noch nicht gebaut oder gebootet. Die Konfiguration ist auf Syntax geprüft, ein Testlauf mit `mkarchiso` steht noch aus.
