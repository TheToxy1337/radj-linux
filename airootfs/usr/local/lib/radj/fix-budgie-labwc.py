#!/usr/bin/env python3
"""Radj Linux: Budgie-labwc-Konfiguration für labwc 0.20 bereinigen.

Budgie 10.10 erzeugt in rc.xml Einträge, die labwc 0.20 nicht akzeptiert
(u. a. key="undefined", leere Aktionen und ":iconify,max,close:" als
Titelleisten-Layout). Dadurch erscheint beim Login die rote Leiste
"Config errors detected". Dieses Skript entfernt diese Einträge.

Aufruf:
  fix-budgie-labwc.py                 # Systemdateien im laufenden System
  fix-budgie-labwc.py --root DIR      # Systemdateien unterhalb von DIR
  fix-budgie-labwc.py --sanitize-file DATEI [...]
"""

from __future__ import annotations

import os
import sys
import xml.etree.ElementTree as ET

ROOT = "/"
args = sys.argv[1:]
if len(args) >= 2 and args[0] == "--root":
    ROOT = args[1]
    args = args[2:]

TEMPLATE = os.path.join(ROOT, "usr/share/budgie-desktop/labwc/rc.xml")
BRIDGE = os.path.join(ROOT, "usr/lib/budgie-desktop/labwc_bridge.py")


def clean_layout(text: str) -> str:
    """GNOME-Layout (:iconify,max,close:) in labwc-Syntax (links:rechts) bringen."""
    parts = text.strip().split(":", 1)
    left = ",".join(p.strip(" ,:") for p in parts[0].split(",") if p.strip(" ,:"))
    right = ",".join(
        p.strip(" ,:") for p in (parts[1] if len(parts) > 1 else "").split(",") if p.strip(" ,:")
    )
    return f"{left}:{right}"


def sanitize(root: ET.Element) -> bool:
    """Entfernt alle bekannten labwc-0.20-Inkompatibilitäten. True = geändert."""
    changed = False

    keyboard = root.find("./keyboard")
    if keyboard is not None:
        for keybind in list(keyboard.findall("keybind")):
            key = (keybind.get("key") or "").strip()
            actions = keybind.findall("action")
            bad = not key or key == "undefined" or "Above_Tab" in key or not actions
            for action in actions:
                name = (action.get("name") or "").strip()
                command = (action.get("command") or "").strip()
                if not name or (name == "Execute" and not command):
                    bad = True
            if bad:
                keyboard.remove(keybind)
                changed = True

    layout = root.find("./theme/titlebar/layout")
    if layout is not None and layout.text:
        new_layout = clean_layout(layout.text)
        if new_layout != layout.text:
            layout.text = new_layout
            changed = True

    switcher = root.find("./windowSwitcher")
    if switcher is not None:
        for attr in ("style", "allWorkspaces"):
            if attr in switcher.attrib:
                del switcher.attrib[attr]
                changed = True

    for device in root.findall(".//libinput/device"):
        for tap in list(device.findall("tapButtonMap")):
            if (tap.text or "").strip() in ("", "default"):
                device.remove(tap)
                changed = True

    return changed


def sanitize_file(path: str) -> bool:
    try:
        tree = ET.parse(path)
    except (OSError, ET.ParseError) as exc:
        print(f"WARNUNG: {path}: {exc}", file=sys.stderr)
        return False
    if not sanitize(tree.getroot()):
        return False
    tree.write(path, encoding="UTF-8", xml_declaration=False)
    return True


def patch_bridge() -> bool:
    if not os.path.isfile(BRIDGE):
        return False
    with open(BRIDGE, encoding="utf-8") as handle:
        text = handle.read()
    if "RADJ-LABWC-SANITIZER" in text:
        return False

    old = '''        path = self.user_config()
        Et.indent(self.et, space="\\t", level=0)
        self.et.write(path)

        # reload config for labwc
        subprocess.call("labwc -r", shell=True)'''
    new = '''        path = self.user_config()
        Et.indent(self.et, space="\\t", level=0)
        self.et.write(path)

        # RADJ-LABWC-SANITIZER: Einträge entfernen, die labwc 0.20 nicht parst
        subprocess.call(["/usr/local/lib/radj/fix-budgie-labwc.py", "--sanitize-file", path])

        # reload config for labwc
        subprocess.call("labwc -r", shell=True)'''
    if old not in text:
        print(f"WARNUNG: write_config in {BRIDGE} nicht gefunden", file=sys.stderr)
        return False
    with open(BRIDGE, "w", encoding="utf-8") as handle:
        handle.write(text.replace(old, new, 1))
    return True


def main() -> int:
    if args and args[0] == "--sanitize-file":
        for path in args[1:]:
            if os.path.isfile(path):
                sanitize_file(path)
        return 0

    if os.path.isfile(TEMPLATE):
        if sanitize_file(TEMPLATE):
            print(f"labwc-Template bereinigt: {TEMPLATE}")
    else:
        print(f"WARNUNG: {TEMPLATE} fehlt", file=sys.stderr)

    if patch_bridge():
        print(f"labwc-Bridge gepatcht: {BRIDGE}")

    homes_dir = os.path.join(ROOT, "home")
    if os.path.isdir(homes_dir):
        for name in sorted(os.listdir(homes_dir)):
            path = os.path.join(homes_dir, name, ".config", "budgie-desktop", "labwc", "rc.xml")
            if os.path.isfile(path):
                if sanitize_file(path):
                    print(f"Benutzerkonfiguration bereinigt: {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
