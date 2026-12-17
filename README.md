# Radj Linux

Schlankes, Arch-basiertes Live-ISO (archiso, Profil "releng") mit eigenem Bootmenü, Budgie-Desktop (Wayland), Radj-Branding und einem grafischen GTK-Installationsassistenten. In QEMU mit BIOS und UEFI getestet.

## ISO bauen

Auf einem Arch-Linux-System oder in einem Arch-Container, als root (braucht Internet für die Pakete, ca. 10 GB Platz im Arbeitsverzeichnis):

```bash
sudo ./build.sh
```

Das fertige ISO liegt danach in `out/`. Das Arbeitsverzeichnis ist `/var/tmp/radj-work` (nicht `/tmp`, damit das RAM nicht vollläuft). Ohne KVM dauert der Build etwa 60–90 Minuten, mit KVM deutlich schneller.

## Schlankes Live-System

`airootfs/root/customize_airootfs.sh` läuft während des Builds im Chroot und entfernt, was das Live-System nicht zum Starten oder Installieren braucht:

- Doku, Manpages, Header, CMake-/pkg-config-Daten und statische Bibliotheken
- nicht benötigte Übersetzungen (Deutsch und Englisch bleiben) sowie Papirus-Light/HighContrast
- reine Rescue-/Konsolenpakete (Clonezilla, nmap, TestDisk, ddrescue, git, neovim, cloud-init, VM-/VPN-Werkzeuge)
- überflüssige Dienste (cloud-init, sshd, ModemManager, VM-Guest-Agents, `systemd-time-wait-sync`)

Budgie, SDDM, NetworkManager, Firefox, GParted, GRUB, Vim, NTFS-3G und die Firmware bleiben erhalten. Das SquashFS wird mit XZ, 1-MiB-Blöcken und maximalem Wörterbuch gepackt.

## Testen

BIOS-Modus:

```bash
qemu-system-x86_64 -m 4G -smp 4 \
  -device virtio-vga -device virtio-rng-pci \
  -cdrom out/radj-*.iso
```

Ohne KVM zusätzlich `-accel tcg,thread=multi` (sehr langsam, aber funktioniert). Mit KVM `-enable-kvm` ergänzen.

UEFI-Modus (benötigt das Paket `edk2-ovmf`):

```bash
qemu-system-x86_64 -m 4G -smp 4 \
  -bios /usr/share/edk2/x64/OVMF.4m.fd \
  -device virtio-vga -device virtio-rng-pci \
  -cdrom out/radj-*.iso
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
2. Der Dienst `radj-live-user` legt den Benutzer `radj` an (ohne Passwort, mit `sudo`) und aktualisiert die dconf-Datenbank.
3. **SDDM** meldet `radj` automatisch an und startet **Budgie** (Wayland, Compositor labwc) mit dunklem Theme (Materia-dark, Papirus-Dark) und dem Brotbaum-Wallpaper. Der Anmeldebildschirm nutzt das mitgelieferte **Pixie-SDDM-Theme** mit dem Radj-Hintergrundbild.
4. Der grafische GTK-Installer **„Radj installieren“** öffnet sich nach dem Start automatisch; zusätzlich liegt der Starter auf dem Desktop und im Anwendungsmenü.
5. Für die Live-Session sind Bildschirmsperre und Leerlauf-Abschaltung deaktiviert; die Zeitzone ist `Europe/Berlin`.

## Grafische Installation

Der Starter **"Radj installieren"** öffnet einen Assistenten im Stil üblicher Distributionen:

1. **Willkommen** – englischer Radj-Intro-Text, korrekt skaliertes Logo, Installationshinweise und der Hinweis, dass das Live-System unverändert bleibt.
2. **Sprache, Tastatur, Zeitzone** – Deutsch/Englisch, deutsche/US-Tastatur und eine Zeitzone mit Autovervollständigung.
3. **Datenträger** – Auswahl der Ziel-Festplatte (das laufende Live-Medium wird ausgeblendet) und Dateisystem: ext4, Btrfs oder XFS.
4. **Benutzerkonto** – vollständiger Name, Benutzername, Rechnername, Passwort und optional Autologin. Der Benutzer kommt in die Gruppe `wheel` und darf `sudo` verwenden; das Root-Konto wird gesperrt.
5. **Zusammenfassung** – alle Angaben auf einen Blick, Sicherheitsabfrage vor dem Löschen.
6. **Installation** – Fortschritt und Protokoll. Die Installation läuft vollständig offline aus dem Live-System.
7. **Abschluss** – Neustart oder Weiterbenutzung des Live-Systems.

Das Backend legt eine GPT-Partitionierung an (1 MiB BIOS-Boot, 512 MiB ESP, 2 GiB Swap, Rest als Root), kopiert das Live-System per `rsync`, erzeugt `fstab` und Initramfs und installiert GRUB für BIOS und UEFI (inklusive Removable-Fallback). Live-Dienste, Autologin, Installer-Starter, Installer-Autostart und die abgeschaltete Bildschirmsperre werden im Zielsystem entfernt; die Sperre/Idle-Abschaltung wird wieder aktiviert.

Mindestens 16 GiB Datenträgergröße sind nötig. **Alle Daten auf dem gewählten Datenträger werden gelöscht.**

## SDDM-Theme

Das Live-System und das installierte System verwenden das Pixie-SDDM-Theme (Qt6, Material-Design-3-Optik) mit dem Radj-Hintergrund:

- Theme: `/usr/share/sddm/themes/pixie`
- Aktivierung: `/etc/sddm.conf.d/20-radj-theme.conf` mit `[Theme] Current=pixie`
- Hintergrund: `assets/background.jpg` (im Theme enthalten)
- Benötigt: `sddm` mit Qt6-Greeter und `qt6-declarative` (beides im ISO enthalten)

Das Theme stammt von [xCaptaiN09/pixie-sddm](https://github.com/xCaptaiN09/pixie-sddm) (MIT-Lizenz). Die Lizenz liegt unter `/usr/share/sddm/themes/pixie/LICENSE`.

## Getestet

- **Build:** mkarchiso 92-1, SquashFS mit XZ (1-MiB-Blöcke, maximales Wörterbuch), ISO `radj-2026.12.03.1-x86_64.iso` mit **1.619.853.312 Bytes (1,6 GB)**, SquashFS **1,4 GB**, SHA256 `f44719dba5612ee3e27ee19f36883780818b4bbdcb79f082b6f79aa0f833a183`. Die ungetrimmte Version war 1,8 GB (1.917.419.520 Bytes).
- **BIOS:** Bootmenü, Kernel/Initramfs, SDDM-Autologin, Budgie/Wayland, Wallpaper, Panel und Desktop-Symbole inkl. "Radj installieren" funktionieren. Die frühere labwc-Meldung "Config errors detected" erscheint nicht mehr; die Uhr zeigt `Europe/Berlin`.
- **UEFI:** OVMF + systemd-boot starten dasselbe Live-System mit identischem Desktop.
- **ISO-Boot (2026.12.03.1):** Die neue ISO wurde von CD in BIOS (syslinux) und UEFI (systemd-boot) gebootet; beide laden Kernel und Initramfs. Der Live-Desktop mit SDDM-Theme und Installer-Autostart wurde per direktem Kernelstart verifiziert.
- **SDDM-Theme:** Das Pixie-Theme wurde mit dem Qt6-Greeter unter Xvfb und im gebooteten Live-System getestet; Sperrbildschirm, Login-Karte mit „Radj Live“, Avatar, Session-Auswahl und Passwortfeld werden korrekt dargestellt. Im Live-System ist Autologin aktiv, im installierten System erscheint der Anmeldebildschirm.
- **Grafischer Installer:** Der Assistent startet im Live-System unter Wayland und zeigt alle sieben Seiten (Willkommen, Sprache/Zeitzone, Datenträger, Benutzer, Zusammenfassung, Installation, Abschluss). Zusätzlich wurde jede Seite unter Xvfb gerendert und geprüft.
- **Willkommensseite:** Das Logo wird jetzt auf maximal 150 px skaliert (vorher wurde das 982×867-PNG in Originalgröße angezeigt und lief über den Rand) und der englische Intro-Text inklusive „Built on Linux. Powered by Brot. Rooted in Baum.“ passt vollständig auf die Seite; unter Xvfb und im gebooteten Live-System geprüft.
- **Installer-Autostart:** Im gebooteten Live-System öffnet sich der Installer nach dem Budgie-Start automatisch; die Willkommensseite mit dem skalierten Logo und dem vollständigen Text wurde per QEMU-Screendump verifiziert. Im installierten System entfernt das Chroot-Skript den Autostart wieder.
- **Installations-Backend:** Kompletter Testlauf auf einem Loop-Image: GPT-Partitionierung, `rsync`, `fstab`, Benutzer, Initramfs und GRUB für BIOS und UEFI (Exit 0).
- **Leerlauf:** Nach mehr als 25 Minuten ohne Eingabe erscheint keine Bildschirmsperre; die Anzeige schaltet nur in den Energiesparmodus und kehrt per Tastendruck ohne Passwort zurück.
- **Seriell:** Branding (`ID=radj`), Benutzer `radj` (UID 1000, `wheel`), `sudo`, NetworkManager und der grafische Installer sind vorhanden.
- **Einschränkung:** Getestet wurde in QEMU (TCG, ohne KVM, 4 GB RAM) und ohne echte Hardware; Secure Boot wurde nicht getestet. Der grafische Installer wurde nicht bis zum Ende auf eine echte zweite QEMU-Disk durchgeklickt, das Backend aber separat vollständig getestet.

## Aufbau

| Datei | Zweck |
|---|---|
| `build.sh` | kopiert das releng-Profil, legt Branding/Menüs darüber, ruft `mkarchiso` auf |
| `airootfs/root/customize_airootfs.sh` | entfernt nach dem pacstrap nicht benötigte Pakete, Doku, Header, statische Libs, Locales und Dienste |
| `profiledef.sh` | Name, Label, Version, Bootmodi, Dateirechte |
| `packages.extra` | Zusatzpakete (Budgie, SDDM, Nautilus, NetworkManager, Firefox, Tools ...) |
| `syslinux/` | BIOS-Bootmenü (Farben, Einträge, `splash.png` mit Logo) |
| `efiboot/loader/` | UEFI-Bootmenü (`loader.conf` + vier Einträge) |
| `airootfs/usr/share/radj/` | Branding-Quellen: `os-release`, `issue`, `logo.txt` |
| `airootfs/etc/pacman.d/hooks/99-radj-branding.hook` | setzt Branding nach der `filesystem`-Installation |
| `airootfs/etc/pacman.d/hooks/97-radj-dconf.hook` | kompiliert die dconf-Systemdatenbank nach der `dconf`-Installation |
| `airootfs/etc/pacman.d/hooks/98-radj-budgie-labwc.hook` | bereinigt Budgies labwc-Konfiguration nach der `budgie-desktop`-Installation |
| `airootfs/usr/local/lib/radj/fix-budgie-labwc.py` | entfernt labwc-0.20-inkompatible Einträge (`key="undefined"`, leere Aktionen, falsches Titelleisten-Layout) |
| `airootfs/etc/sddm.conf.d/` | Autologin in die Budgie-Session und Auswahl des Pixie-Themes |
| `airootfs/usr/share/sddm/themes/pixie/` | mitgeliefertes SDDM-Theme inklusive Hintergrund, Avatar und Schriften |
| `airootfs/etc/dconf/` | Budgie-Standardwerte: Theme, Icons, Wallpaper, Desktop-Symbole, kein Idle-Lock |
| `airootfs/etc/skel/Desktop/` | Installer-Starter auf dem Desktop |
| `airootfs/etc/xdg/autostart/` | öffnet den Installer beim Start der Live-Sitzung automatisch |
| `airootfs/usr/local/bin/radj-installer` | startet den grafischen GTK-Installer |
| `airootfs/usr/local/bin/radj-installer-autostart` | wartet kurz auf die Budgie-Sitzung und startet den Installer |
| `airootfs/usr/local/lib/radj/radj-installer-gui.py` | Assistent mit Sprache, Datenträger, Benutzer, Zusammenfassung und Fortschritt |
| `airootfs/usr/local/lib/radj/radj-installer-backend.py` | Partitionierung, Dateisysteme, `rsync`, `fstab` und Aufruf des Chroot-Skripts |
| `airootfs/usr/local/lib/radj/radj-install-chroot.sh` | richtet Benutzer, Locale, Tastatur, Zeitzone, Initramfs und GRUB im Zielsystem ein |
| `airootfs/etc/systemd/system/` | Dienste: SDDM, NetworkManager, Live-User |
| `airootfs/usr/local/bin/radj-live-user` | legt den Live-Benutzer an und führt `dconf update` aus |
| `airootfs/etc/localtime` | Zeitzone `Europe/Berlin` |
| `airootfs/usr/share/backgrounds/radj/` | Wallpaper: `radj-brotbaum.jpg` (Standard), `radj-winterwald.jpg`, `radj-logo-dunkel.png` |
| `airootfs/usr/share/pixmaps/` | Logo als PNG (transparent) und als einfaches SVG |
| `airootfs/etc/fastfetch/`, `usr/share/radj/logo.txt` | fastfetch mit ASCII-Logo |

## Hinweise

- **Budgie 10.10 läuft nur unter Wayland.** In QEMU funktioniert `-device virtio-vga`; der Menüeintrag "Softwaregrafik" (`WLR_RENDERER=pixman`) ist der Fallback für schwache oder exotische Grafikemulation.
- **Kompression:** Das SquashFS nutzt XZ mit 1-MiB-Blöcken und maximalem Wörterbuch. Zusätzlich entfernt der Build Doku/Manpages, Header, statische Bibliotheken, unbenutzte Locales/Icon-Themes und reine Rescue-Pakete. Firefox, Firmware, Budgie, GParted, GRUB und Vim bleiben erhalten. zstd wäre größer, würde aber schneller entpacken und beim Booten weniger CPU brauchen.
- **Entfernte Werkzeuge:** Clonezilla, nmap, TestDisk, ddrescue, git, neovim, cloud-init sowie VM-/VPN-/Konsolenpakete sind nicht enthalten. GParted, GRUB, Vim, NTFS-3G und die üblichen Dateisystemwerkzeuge bleiben.
- Der Boot-Splash und `radj.png` stammen aus dem Original-Logo. `radj.svg` und `logo.txt` sind vereinfachte Nachzeichnungen.
- Der Installer ist ein eigener GTK3-Assistent mit Offline-Backend. Er benötigt kein Calamares und keine Internetverbindung; die Pakete kommen aus dem Live-System. Die Installation löscht den gewählten Datenträger vollständig und ist daher nur für eine Neuinstallation geeignet.
- Den Platzhalter `https://radj.example` in `profiledef.sh` und `os-release` durch die echte URL ersetzen.
- Das Live-System hat bewusst keinen Passwortschutz: Autologin als `radj`, `sudo` ohne Passwort. Für den produktiven Einsatz müsste das abgesichert werden.
