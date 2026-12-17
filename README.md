<p align="center">
  <img src="airootfs/usr/share/pixmaps/radj.png" width="240" alt="Radj Linux Logo">
</p>

<h1 align="center">Radj Linux</h1>
<p align="center"><strong>Built on Linux. Powered by Brot. Rooted in Baum.</strong></p>

> [!WARNING]
> **Radj Linux ist nur ein AI-Slop-Joke – keine ernsthafte Distribution!**
> Dieses Projekt ist eine KI-generierte Witz-Distribution („AI Slop“). Sie dient keinem sinnvollen Zweck außer zu existieren, wurde rein zum Spaß erstellt und ist **nicht** für den produktiven Einsatz, für Server, für wichtige Daten oder als sicheres Alltagssystem gedacht. Es gibt keinen Support, keine Garantie für Stabilität oder Sicherheit und keine ernsthafte Roadmap. Benutzung auf eigene Gefahr – und bitte nichts davon ernst nehmen.

---

## Über Radj Linux

**Radj Linux** ist eine schlanke, eigenständige Linux-Distribution für den Desktop – mit Budgie auf Wayland, einem eigenen Anmeldebildschirm, Brotbaum-Ästhetik und einem grafischen Installer, der komplett offline arbeitet. Sie richtet sich an Leute, die ein kleines, direkt bootbares Live-System mit eigenem Charakter mögen – und an alle, die über KI-generierten Distributions-Humor lachen können.

Technisch basiert Radj Linux auf Arch Linux (archiso-Profil, rolling-release-Pakete). Es ist **keine** offizielle Arch-Distribution und steht in keiner Verbindung zum Arch-Projekt.

| | |
|---|---|
| **Name** | Radj Linux |
| **Version** | 2026.12.03.1 |
| **Basis** | Arch Linux (rolling) |
| **Desktop** | Budgie Desktop 10.10 auf Wayland (Compositor: labwc) |
| **Anmeldebildschirm** | Pixie SDDM Theme (Qt6, Material Design 3) |
| **Architektur** | x86_64 |
| **Boot** | BIOS (syslinux) und UEFI (systemd-boot) |
| **Sprachen** | Deutsch, Englisch |
| **Status** | ⚠️ AI-Slop-Joke, nicht ernst gemeint |

### Was drin ist

- **Budgie Desktop 10.10 (Wayland/labwc)** mit dunklem Radj-Theme, Papirus-Icons und Brotbaum-Wallpaper
- **Pixie-SDDM-Theme** mit Radj-Hintergrund, Avatar, Schriften und Material-Design-3-Oberfläche
- **Grafischer Installer „Radj installieren“** (GTK3, komplett offline): Willkommen, Sprache/Zeitzone, Datenträger, Benutzerkonto, Zusammenfassung, Installation, Abschluss
- **Automatischer Start**: Im Live-System öffnet sich der Installer nach dem Desktop-Start von selbst; im installierten System wird der Autostart entfernt
- **Eigenes Branding**: Bootmenü, Boot-Splash, Logo, Wallpaper, dconf-Standardwerte, `os-release` und Terminal-Branding
- **Live-Benutzer `radj`**: Autologin, `sudo` ohne Passwort, Zeitzone `Europe/Berlin`
- **Minimales Live-System**: Doku, Manpages, Header, statische Bibliotheken, unnötige Locales/Icon-Themes und Rettungspakete werden beim Bau entfernt; SquashFS mit XZ und maximaler Kompression
- **Software**: Firefox, Nautilus, GNOME Terminal, NetworkManager, PipeWire, GParted, fastfetch, Vim, GRUB, NTFS-3G u. a.
- **Installation**: GPT (BIOS-Boot, ESP, Swap, Root), ext4/Btrfs/XFS, GRUB für BIOS und UEFI inklusive Removable-Fallback

---

## Download

Die aktuelle ISO liegt unter **Releases**:

- **Release:** [Radj Linux 2026.12.03.1](https://github.com/TheToxy1337/radj-linux/releases/tag/v2026.12.03.1)
- **ISO:** [`radj-2026.12.03.1-x86_64.iso`](https://github.com/TheToxy1337/radj-linux/releases/download/v2026.12.03.1/radj-2026.12.03.1-x86_64.iso)
- **SHA256:** [`radj-2026.12.03.1-x86_64.iso.sha256`](https://github.com/TheToxy1337/radj-linux/releases/download/v2026.12.03.1/radj-2026.12.03.1-x86_64.iso.sha256)
- **Größe:** 1.619.853.312 Bytes (1,6 GB)
- **SHA256:** `f44719dba5612ee3e27ee19f36883780818b4bbdcb79f082b6f79aa0f833a183`

Prüfen:

```bash
sha256sum -c radj-2026.12.03.1-x86_64.iso.sha256
```

## Systemanforderungen

- 64-Bit-x86-Prozessor (x86_64), BIOS oder UEFI
- Mindestens 4 GB RAM für das Live-System (mehr ist besser)
- Mindestens 16 GB Datenträger für eine Installation (alle Daten werden gelöscht!)
- USB-Stick mit mindestens 2 GB für das ISO
- Grafik mit Wayland/DRM-Unterstützung; für schwache oder exotische Grafikemulation gibt es im Bootmenü einen Softwaregrafik-Eintrag (`WLR_RENDERER=pixman`)

---

## Installation

### 1. ISO auf USB-Stick schreiben

Gerät vorher prüfen – `/dev/sdX` wird vollständig überschrieben:

```bash
sudo dd if=radj-2026.12.03.1-x86_64.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

Alternativ eignet sich jedes Werkzeug, das ein bootfähiges ISO-Abbild auf USB schreiben kann.

### 2. Vom Stick booten

Im Bootmenü stehen vier Einträge zur Auswahl:

1. **Radj Linux Live (grafisch)**
2. **Radj Linux Live (in den RAM laden)**
3. **Radj Linux Live (Softwaregrafik, `WLR_RENDERER=pixman`)**
4. **Radj Linux Rettungskonsole (Textmodus)**

Nach dem Start meldet SDDM den Benutzer `radj` automatisch an. Budgie startet, und der Installer **„Radj installieren“** öffnet sich automatisch. Der Starter liegt zusätzlich auf dem Desktop und im Anwendungsmenü.

### 3. Installieren

Der Assistent führt durch sieben Schritte:

1. **Willkommen** – Intro-Text, Logo und Hinweise; das Live-System bleibt unverändert, solange das Fenster einfach geschlossen wird
2. **Sprache, Tastatur, Zeitzone** – Deutsch/Englisch, deutsche/US-Tastatur, Zeitzone mit Autovervollständigung
3. **Datenträger** – Ziel-Festplatte auswählen (das laufende Live-Medium wird ausgeblendet), Dateisystem: ext4, Btrfs oder XFS
4. **Benutzerkonto** – vollständiger Name, Benutzername, Rechnername, Passwort und optional Autologin; der Benutzer landet in `wheel` und darf `sudo` nutzen, Root wird gesperrt
5. **Zusammenfassung** – alle Angaben prüfen und das Löschen bestätigen
6. **Installation** – Fortschritt und Protokoll; läuft vollständig offline aus dem Live-System
7. **Abschluss** – Neustart oder Weiterbenutzung des Live-Systems

> [!CAUTION]
> Die Installation löscht **alle Daten** auf dem gewählten Datenträger und ist nur für eine Neuinstallation geeignet.

---

## ISO selbst bauen

Auf einem Arch-Linux-System oder in einem Arch-Container als root (benötigt Internet für die Pakete und ca. 10 GB Platz):

```bash
sudo ./build.sh
```

Das fertige ISO liegt danach in `out/`. Das Arbeitsverzeichnis ist `/var/tmp/radj-work` (nicht `/tmp`, damit das RAM nicht vollläuft). Ohne KVM dauert der Build etwa 60–90 Minuten, mit KVM deutlich schneller. Alternativ gibt es den GitHub-Actions-Workflow „Radj ISO bauen“ (manuell startbar, ISO als Artifact).

### Testen in QEMU

BIOS-Modus:

```bash
qemu-system-x86_64 -m 4G -smp 4 \
  -device virtio-vga -device virtio-rng-pci \
  -cdrom out/radj-*.iso
```

Ohne KVM zusätzlich `-accel tcg,thread=multi` (sehr langsam, funktioniert aber). Mit KVM `-enable-kvm` ergänzen.

UEFI-Modus (benötigt das Paket `edk2-ovmf`):

```bash
qemu-system-x86_64 -m 4G -smp 4 \
  -bios /usr/share/edk2/x86_64/OVMF.4m.fd \
  -device virtio-vga -device virtio-rng-pci \
  -cdrom out/radj-*.iso
```

---

## Aufbau des Projekts

| Datei / Verzeichnis | Zweck |
|---|---|
| `build.sh` | kopiert das archiso-releng-Profil, legt Branding/Menüs darüber, ruft `mkarchiso` auf |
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

---

## Getestet

- **Build:** mkarchiso 92-1, SquashFS mit XZ (1-MiB-Blöcke, maximales Wörterbuch), ISO `radj-2026.12.03.1-x86_64.iso` mit **1.619.853.312 Bytes (1,6 GB)**, SquashFS **1,4 GB**, SHA256 `f44719dba5612ee3e27ee19f36883780818b4bbdcb79f082b6f79aa0f833a183`.
- **BIOS:** Bootmenü, Kernel/Initramfs, SDDM-Autologin, Budgie/Wayland, Wallpaper, Panel und Desktop-Symbole inkl. „Radj installieren“ funktionieren. Die frühere labwc-Meldung „Config errors detected“ erscheint nicht mehr; die Uhr zeigt `Europe/Berlin`.
- **UEFI:** OVMF + systemd-boot starten dasselbe Live-System mit identischem Desktop.
- **ISO-Boot (2026.12.03.1):** Von CD in BIOS (syslinux) und UEFI (systemd-boot) gebootet; beide laden Kernel und Initramfs. Der Live-Desktop mit SDDM-Theme und Installer-Autostart wurde per direktem Kernelstart verifiziert.
- **SDDM-Theme:** Pixie-Theme mit Qt6-Greeter unter Xvfb und im gebooteten Live-System getestet; Sperrbildschirm, Login-Karte mit „Radj Live“, Avatar, Session-Auswahl und Passwortfeld werden korrekt dargestellt. Im Live-System ist Autologin aktiv, im installierten System erscheint der Anmeldebildschirm.
- **Grafischer Installer:** Der Assistent startet im Live-System unter Wayland und zeigt alle sieben Seiten. Zusätzlich wurde jede Seite unter Xvfb gerendert und geprüft.
- **Willkommensseite:** Das Logo wird auf maximal 150 px skaliert und der englische Intro-Text inklusive „Built on Linux. Powered by Brot. Rooted in Baum.“ passt vollständig auf die Seite; unter Xvfb und im gebooteten Live-System geprüft.
- **Installer-Autostart:** Im gebooteten Live-System öffnet sich der Installer nach dem Budgie-Start automatisch; die Willkommensseite wurde per QEMU-Screendump verifiziert. Im installierten System entfernt das Chroot-Skript den Autostart wieder.
- **Installations-Backend:** Kompletter Testlauf auf einem Loop-Image: GPT-Partitionierung, `rsync`, `fstab`, Benutzer, Initramfs und GRUB für BIOS und UEFI (Exit 0).
- **Leerlauf:** Nach mehr als 25 Minuten ohne Eingabe erscheint keine Bildschirmsperre; die Anzeige schaltet nur in den Energiesparmodus und kehrt per Tastendruck ohne Passwort zurück.
- **Seriell:** Branding (`ID=radj`), Benutzer `radj` (UID 1000, `wheel`), `sudo`, NetworkManager und der grafische Installer sind vorhanden.

## Bekannte Einschränkungen

- **AI-Slop:** Das Projekt ist ein Witz. Es wird nicht professionell gepflegt; Fehler dürfen bleiben, solange sie lustig sind (oder auch nicht).
- **Hardware:** Getestet wurde überwiegend in QEMU (TCG, ohne KVM, 4 GB RAM). Echte Hardware und Secure Boot wurden nicht umfassend getestet.
- **Anmeldung nach der Installation:** Auf manchen Geräten (z. B. ThinkPad X250) kann es nach der Installation vorkommen, dass die Anmeldung über SDDM kurz schwarz wird und wieder zum Login zurückspringt. Die Ursache wird noch untersucht; das Live-System ist davon nicht betroffen.
- **Budgie 10.10 läuft nur unter Wayland.** In QEMU funktioniert `-device virtio-vga`; der Menüeintrag „Softwaregrafik“ (`WLR_RENDERER=pixman`) ist der Fallback für schwache oder exotische Grafikemulation.
- **Kompression:** Das SquashFS nutzt XZ mit 1-MiB-Blöcken und maximalem Wörterbuch. Zusätzlich entfernt der Build Doku/Manpages, Header, statische Bibliotheken, unbenutzte Locales/Icon-Themes und reine Rescue-Pakete. Firefox, Firmware, Budgie, GParted, GRUB und Vim bleiben erhalten.
- **Entfernte Werkzeuge:** Clonezilla, nmap, TestDisk, ddrescue, git, neovim, cloud-init sowie VM-/VPN-/Konsolenpakete sind nicht enthalten. GParted, GRUB, Vim, NTFS-3G und die üblichen Dateisystemwerkzeuge bleiben.
- **Live-System ohne Passwortschutz:** Autologin als `radj`, `sudo` ohne Passwort. Das ist Absicht für das Live-ISO, aber nichts für den produktiven Einsatz.
- **Installer:** Eigener GTK3-Assistent mit Offline-Backend, kein Calamares, keine Internetverbindung nötig. Die Installation löscht den gewählten Datenträger vollständig.

## Credits & Lizenz

- **Pixie SDDM Theme** von [xCaptaiN09/pixie-sddm](https://github.com/xCaptaiN09/pixie-sddm) (MIT-Lizenz; Lizenzdatei unter `airootfs/usr/share/sddm/themes/pixie/LICENSE`).
- **Budgie Desktop**, **Arch Linux**, **archiso** und alle weiteren Pakete stehen unter ihren jeweiligen Lizenzen.
- Logo, Wallpaper, Bootmenü, Installer und der Großteil dieses Projekts wurden mit KI-Unterstützung erstellt – daher auch die ehrliche Bezeichnung **AI-Slop-Joke-Distribution**. 😄

Kein offizielles Projekt, kein Support, keine Garantie. Nur Brot, Baum und Spaß.
