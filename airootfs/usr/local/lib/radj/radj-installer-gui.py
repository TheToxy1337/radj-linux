#!/usr/bin/env python3
"""Radj Installer – grafischer Assistent für das Live-System."""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, GLib, Gtk, Pango  # noqa: E402

APP_TITLE = "Radj Linux installieren"
BACKEND = "/usr/local/lib/radj/radj-installer-backend.py"
JOB_DIR = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", f"radj-installer-{os.getuid()}")
JOB_FILE = os.path.join(JOB_DIR, "job.json")
LOG_FILE = "/tmp/radj-installer.log"
MIN_DISK = 16 * 1024**3

CSS = b"""
.radj-title { font-size: 26px; font-weight: bold; }
.radj-subtitle { font-size: 15px; }
.radj-small { font-size: 11px; }
.radj-warning { color: #c01c28; font-weight: bold; }
.radj-step { font-size: 15px; font-weight: bold; }
.radj-summary-key { font-weight: bold; }
"""


def cmd_out(args) -> str:
    try:
        return subprocess.check_output(
            args, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return ""


def live_disk() -> str | None:
    src = cmd_out(["findmnt", "-no", "SOURCE", "/run/archiso/bootmnt"])
    if not src:
        return None
    src = src.split("[")[0]
    if not src.startswith("/dev/"):
        return None
    parent = cmd_out(["lsblk", "-no", "PKNAME", src])
    return "/dev/" + parent if parent else src


def fmt_size(num: int) -> str:
    value = float(num)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            if unit in ("B", "KiB"):
                return f"{value:.0f} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TiB"


def list_disks():
    raw = cmd_out(
        ["lsblk", "-J", "-b", "-dn", "-o", "NAME,SIZE,TYPE,MODEL,TRAN"]
    )
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    skip = live_disk()
    disks = []
    for item in data.get("blockdevices", []):
        if item.get("type") != "disk":
            continue
        path = "/dev/" + item["name"]
        if skip and os.path.realpath(path) == os.path.realpath(skip):
            continue
        try:
            size = int(item.get("size") or 0)
        except (TypeError, ValueError):
            size = 0
        disks.append(
            {
                "path": path,
                "size": size,
                "model": (item.get("model") or "").strip(),
                "tran": (item.get("tran") or "").strip(),
            }
        )
    return disks


def timezones():
    zones = []
    try:
        with open("/usr/share/zoneinfo/zone1970.tab", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("#"):
                    continue
                parts = line.rstrip("\n").split("\t")
                if len(parts) >= 3:
                    zones.append(parts[2])
    except OSError:
        pass
    if "Europe/Berlin" not in zones:
        zones.insert(0, "Europe/Berlin")
    return zones


def slugify(text: str) -> str:
    table = str.maketrans(
        {
            "ä": "ae",
            "ö": "oe",
            "ü": "ue",
            "ß": "ss",
            "Ä": "Ae",
            "Ö": "Oe",
            "Ü": "Ue",
        }
    )
    text = text.translate(table).lower()
    text = re.sub(r"[^a-z0-9_-]+", "", text)
    return text[:24]


class Installer(Gtk.Assistant):
    def __init__(self):
        super().__init__()
        self.set_default_size(920, 660)
        self.set_title(APP_TITLE)
        try:
            self.set_icon_from_file("/usr/share/pixmaps/radj.png")
        except Exception:
            pass
        self.set_position(Gtk.WindowPosition.CENTER)

        self.installing = False
        self.installed = False
        self.failed = False
        self.proc = None
        self.log_lines: list[str] = []
        self._autofill = False
        self.username_edited = False

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            self.get_screen(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.welcome_page = self._build_welcome()
        self.location_page = self._build_location()
        self.disk_page = self._build_disk()
        self.user_page = self._build_user()
        self.summary_page = self._build_summary()
        self.progress_page = self._build_progress()
        self.finish_page = self._build_finish()

        for page, title, ptype in (
            (self.welcome_page, "Willkommen", Gtk.AssistantPageType.INTRO),
            (self.location_page, "Sprache und Zeitzone", Gtk.AssistantPageType.CONTENT),
            (self.disk_page, "Datenträger", Gtk.AssistantPageType.CONTENT),
            (self.user_page, "Benutzer", Gtk.AssistantPageType.CONTENT),
            (self.summary_page, "Zusammenfassung", Gtk.AssistantPageType.CONTENT),
            (self.progress_page, "Installation", Gtk.AssistantPageType.PROGRESS),
            (self.finish_page, "Fertig", Gtk.AssistantPageType.SUMMARY),
        ):
            self.append_page(page)
            self.set_page_title(page, title)
            self.set_page_type(page, ptype)

        self.set_page_complete(self.welcome_page, True)
        self.set_page_complete(self.location_page, True)
        self.set_page_complete(self.user_page, False)
        self.set_page_complete(self.summary_page, False)
        self.set_page_complete(self.finish_page, True)

        self.connect("prepare", self.on_prepare)
        self.connect("cancel", lambda *_: self._close())
        self.connect("close", lambda *_: self._close())
        self.connect("delete-event", self.on_delete)

        self.refresh_disks()
        self._update_user_complete()
        self._update_location_complete()

    # ------------------------------------------------------------------ Seiten
    def _page_box(self, spacing=14):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
        box.set_margin_start(36)
        box.set_margin_end(36)
        box.set_margin_top(24)
        box.set_margin_bottom(24)
        return box

    def _label(self, markup=None, text=None, xalign=0.0):
        label = Gtk.Label(xalign=xalign)
        if markup is not None:
            label.set_markup(markup)
        else:
            label.set_text(text or "")
        return label

    def _build_welcome(self):
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_shadow_type(Gtk.ShadowType.NONE)

        box = self._page_box(12)

        logo = None
        logo_path = "/usr/share/pixmaps/radj.png"
        if os.path.isfile(logo_path):
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                    logo_path, 150, 150, True
                )
                logo = Gtk.Image.new_from_pixbuf(pixbuf)
            except GLib.Error:
                logo = None
        if logo is None:
            logo = Gtk.Image.new_from_icon_name(
                "system-software-install", Gtk.IconSize.DIALOG
            )
        logo.set_halign(Gtk.Align.CENTER)
        box.pack_start(logo, False, False, 0)

        title = self._label(
            "<span size='xx-large' weight='bold'>Welcome to Radj Linux.</span>",
            xalign=0.5,
        )
        box.pack_start(title, False, False, 0)

        about = self._label(
            "<span size='small'>"
            "A modern Linux distribution built around simplicity, flexibility "
            "and open-source principles.\n\n"
            "Inspired by the timeless connection between bread and trees, Radj Linux "
            "brings together questionable ideas, artificial intelligence and an "
            "unnecessary amount of enthusiasm.\n\n"
            "<b>Built on Linux. Powered by Brot. Rooted in Baum.</b>\n\n"
            "Radj Linux is an unofficial, AI-generated joke distribution. It serves "
            "no meaningful purpose beyond existing, and was created purely for "
            "entertainment.\n\n"
            "Use at your own risk. Take nothing seriously."
            "</span>",
            xalign=0.5,
        )
        about.set_line_wrap(True)
        about.set_justify(Gtk.Justification.CENTER)
        about.set_max_width_chars(95)
        box.pack_start(about, False, False, 0)

        box.pack_start(Gtk.Separator(), False, False, 6)

        subtitle = self._label(
            "Dieser Assistent installiert Radj Linux auf deinem Computer.\n"
            "Das Live-System bleibt dabei unverändert.",
            xalign=0.5,
        )
        subtitle.set_line_wrap(True)
        subtitle.set_justify(Gtk.Justification.CENTER)
        box.pack_start(subtitle, False, False, 0)

        info = self._label(
            "<small>Offline-Installation · Budgie-Desktop mit Radj-Branding · "
            "GRUB für BIOS und UEFI</small>\n"
            "<small>Alle Daten auf dem Zieldatenträger werden gelöscht.</small>",
            xalign=0.5,
        )
        info.set_line_wrap(True)
        info.set_justify(Gtk.Justification.CENTER)
        box.pack_start(info, False, False, 0)

        note = self._label(
            "<small>Du kannst das Live-System weiter benutzen, ohne etwas zu ändern – "
            "einfach das Fenster schließen.</small>",
            xalign=0.5,
        )
        note.set_line_wrap(True)
        note.set_justify(Gtk.Justification.CENTER)
        box.pack_start(note, False, False, 0)

        scroller.add(box)
        return scroller

    def _build_location(self):
        box = self._page_box(16)
        box.pack_start(
            self._label(
                "<span size='x-large' weight='bold'>Sprache, Tastatur und Zeitzone</span>"
            ),
            False,
            False,
            0,
        )
        box.pack_start(
            self._label(
                text="Diese Einstellungen gelten für das installierte System."
            ),
            False,
            False,
            0,
        )

        grid = Gtk.Grid(column_spacing=18, row_spacing=14)
        grid.set_margin_top(10)

        grid.attach(self._label(text="Systemsprache:"), 0, 0, 1, 1)
        self.lang_combo = Gtk.ComboBoxText()
        self.lang_combo.append("de_DE", "Deutsch")
        self.lang_combo.append("en_US", "English")
        self.lang_combo.set_active_id("de_DE")
        grid.attach(self.lang_combo, 1, 0, 1, 1)

        grid.attach(self._label(text="Tastatur:"), 0, 1, 1, 1)
        self.kb_combo = Gtk.ComboBoxText()
        self.kb_combo.append("de", "Deutsch")
        self.kb_combo.append("us", "English (US)")
        self.kb_combo.set_active_id("de")
        grid.attach(self.kb_combo, 1, 1, 1, 1)

        grid.attach(self._label(text="Zeitzone:"), 0, 2, 1, 1)
        self.tz_entry = Gtk.Entry()
        self.tz_entry.set_text("Europe/Berlin")
        self.tz_entry.set_width_chars(28)
        completion = Gtk.EntryCompletion()
        model = Gtk.ListStore(str)
        for zone in timezones():
            model.append([zone])
        completion.set_model(model)
        completion.set_text_column(0)
        completion.set_minimum_key_length(1)
        self.tz_entry.set_completion(completion)
        self.tz_entry.connect("changed", lambda *_: self._update_location_complete())
        grid.attach(self.tz_entry, 1, 2, 1, 1)

        box.pack_start(grid, False, False, 0)
        return box

    def _update_location_complete(self):
        tz = self.tz_entry.get_text().strip()
        ok = bool(tz) and os.path.isfile(os.path.join("/usr/share/zoneinfo", tz))
        self.set_page_complete(self.location_page, ok)

    def _build_disk(self):
        box = self._page_box(12)
        box.pack_start(
            self._label(
                "<span size='x-large' weight='bold'>Wähle den Zieldatenträger</span>"
            ),
            False,
            False,
            0,
        )
        box.pack_start(
            self._label(
                text="Radj Linux wird auf dem gewählten Datenträger installiert. "
                "Der gesamte Datenträger wird dabei neu partitioniert."
            ),
            False,
            False,
            0,
        )

        self.disk_list = Gtk.ListBox()
        self.disk_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.disk_list.set_activate_on_single_click(True)
        self.disk_list.connect("row-selected", lambda *_: self._update_disk_complete())
        frame = Gtk.Frame()
        frame.add(self.disk_list)
        box.pack_start(frame, True, True, 4)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        row.pack_start(self._label(text="Dateisystem:"), False, False, 0)
        self.fs_combo = Gtk.ComboBoxText()
        self.fs_combo.append("ext4", "ext4 (empfohlen)")
        self.fs_combo.append("btrfs", "Btrfs")
        self.fs_combo.append("xfs", "XFS")
        self.fs_combo.set_active_id("ext4")
        row.pack_start(self.fs_combo, False, False, 0)
        refresh = Gtk.Button(label="Aktualisieren")
        refresh.connect("clicked", lambda *_: self.refresh_disks())
        row.pack_end(refresh, False, False, 0)
        box.pack_start(row, False, False, 0)

        self.disk_hint = self._label(text="", xalign=0)
        self.disk_hint.get_style_context().add_class("radj-warning")
        box.pack_start(self.disk_hint, False, False, 0)

        warning = self._label(
            text="Achtung: Alle Daten auf dem gewählten Datenträger werden gelöscht.",
        )
        warning.get_style_context().add_class("radj-warning")
        box.pack_start(warning, False, False, 0)
        return box

    def _build_user(self):
        box = self._page_box(12)
        box.pack_start(
            self._label(
                "<span size='x-large' weight='bold'>Benutzerkonto anlegen</span>"
            ),
            False,
            False,
            0,
        )
        box.pack_start(
            self._label(
                text="Der Benutzer darf mit sudo administrative Aufgaben ausführen. "
                "Das Root-Konto wird gesperrt."
            ),
            False,
            False,
            0,
        )

        grid = Gtk.Grid(column_spacing=18, row_spacing=10)
        self.fullname_entry = Gtk.Entry()
        self.fullname_entry.set_width_chars(30)
        self.fullname_entry.connect("changed", self.on_fullname_changed)
        grid.attach(self._label(text="Vollständiger Name:"), 0, 0, 1, 1)
        grid.attach(self.fullname_entry, 1, 0, 1, 1)

        self.username_entry = Gtk.Entry()
        self.username_entry.set_width_chars(30)
        self.username_entry.connect("changed", self.on_username_changed)
        grid.attach(self._label(text="Benutzername:"), 0, 1, 1, 1)
        grid.attach(self.username_entry, 1, 1, 1, 1)

        self.hostname_entry = Gtk.Entry()
        self.hostname_entry.set_text("radj-pc")
        self.hostname_entry.set_width_chars(30)
        self.hostname_entry.connect("changed", lambda *_: self._update_user_complete())
        grid.attach(self._label(text="Computername:"), 0, 2, 1, 1)
        grid.attach(self.hostname_entry, 1, 2, 1, 1)

        self.password_entry = Gtk.Entry()
        self.password_entry.set_visibility(False)
        self.password_entry.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        self.password_entry.set_width_chars(30)
        self.password_entry.connect("changed", lambda *_: self._update_user_complete())
        grid.attach(self._label(text="Passwort:"), 0, 3, 1, 1)
        grid.attach(self.password_entry, 1, 3, 1, 1)

        self.password2_entry = Gtk.Entry()
        self.password2_entry.set_visibility(False)
        self.password2_entry.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        self.password2_entry.set_width_chars(30)
        self.password2_entry.connect("changed", lambda *_: self._update_user_complete())
        grid.attach(self._label(text="Passwort wiederholen:"), 0, 4, 1, 1)
        grid.attach(self.password2_entry, 1, 4, 1, 1)

        box.pack_start(grid, False, False, 6)

        self.show_pw = Gtk.CheckButton(label="Passwörter anzeigen")
        self.show_pw.connect("toggled", self.on_show_password)
        box.pack_start(self.show_pw, False, False, 0)

        self.autologin = Gtk.CheckButton(
            label="Benutzer automatisch anmelden (ohne Passwortabfrage)"
        )
        box.pack_start(self.autologin, False, False, 0)

        self.user_hint = self._label(text="", xalign=0)
        self.user_hint.get_style_context().add_class("radj-warning")
        box.pack_start(self.user_hint, False, False, 0)
        return box

    def _build_summary(self):
        box = self._page_box(12)
        box.pack_start(
            self._label(
                "<span size='x-large' weight='bold'>Zusammenfassung</span>"
            ),
            False,
            False,
            0,
        )
        box.pack_start(
            self._label(text="Bitte prüfe die Angaben, bevor die Installation beginnt."),
            False,
            False,
            0,
        )

        self.summary_grid = Gtk.Grid(column_spacing=18, row_spacing=8)
        box.pack_start(self.summary_grid, False, False, 6)

        warning = self._label(
            text="Die Installation löscht alle Daten auf dem gewählten Datenträger.",
        )
        warning.get_style_context().add_class("radj-warning")
        box.pack_start(warning, False, False, 4)

        self.confirm_check = Gtk.CheckButton(
            label="Ich bin einverstanden und möchte Radj Linux jetzt installieren."
        )
        self.confirm_check.connect("toggled", self.on_confirm_toggled)
        box.pack_start(self.confirm_check, False, False, 0)
        return box

    def _build_progress(self):
        box = self._page_box(10)
        box.pack_start(
            self._label(
                "<span size='x-large' weight='bold'>Installation läuft</span>"
            ),
            False,
            False,
            0,
        )
        self.step_label = self._label(text="Vorbereitung ...")
        self.step_label.get_style_context().add_class("radj-step")
        box.pack_start(self.step_label, False, False, 0)

        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.set_show_text(True)
        box.pack_start(self.progress_bar, False, False, 0)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.set_min_content_height(280)
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_cursor_visible(False)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_view.override_font(Pango.FontDescription("monospace 9"))
        self.log_buffer = self.log_view.get_buffer()
        scroller.add(self.log_view)
        box.pack_start(scroller, True, True, 4)

        self.error_close = Gtk.Button(label="Schließen")
        self.error_close.connect("clicked", lambda *_: self.destroy())
        self.error_close.set_no_show_all(True)
        self.error_close.hide()
        box.pack_start(self.error_close, False, False, 0)
        return box

    def _build_finish(self):
        box = self._page_box(14)
        icon = self._label(
            "<span size='xx-large' weight='bold' foreground='#2ec27e'>✓</span>",
            xalign=0.5,
        )
        box.pack_start(icon, False, False, 8)

        title = self._label(
            "<span size='xx-large' weight='bold'>Installation abgeschlossen</span>",
            xalign=0.5,
        )
        box.pack_start(title, False, False, 0)

        self.finish_text = self._label(
            text="Radj Linux wurde auf dem Datenträger installiert.\n"
            "Du kannst jetzt neu starten oder das Live-System weiter benutzen.",
            xalign=0.5,
        )
        self.finish_text.set_line_wrap(True)
        self.finish_text.set_justify(Gtk.Justification.CENTER)
        box.pack_start(self.finish_text, False, False, 0)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        buttons.set_halign(Gtk.Align.CENTER)
        reboot = Gtk.Button(label="Jetzt neu starten")
        reboot.get_style_context().add_class("suggested-action")
        reboot.connect("clicked", self.on_reboot)
        close = Gtk.Button(label="Live-System weiter nutzen")
        close.connect("clicked", lambda *_: self.destroy())
        buttons.pack_start(reboot, False, False, 0)
        buttons.pack_start(close, False, False, 0)
        box.pack_start(buttons, False, False, 8)

        note = self._label(
            "<small>Denk daran, das Installationsmedium vor dem Neustart zu entfernen.</small>",
            xalign=0.5,
        )
        box.pack_start(note, False, False, 0)
        return box

    # ------------------------------------------------------------------ Disks
    def refresh_disks(self):
        for child in self.disk_list.get_children():
            self.disk_list.remove(child)
        disks = list_disks()
        for disk in disks:
            row = Gtk.ListBoxRow()
            row.disk = disk
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
            box.set_margin_top(10)
            box.set_margin_bottom(10)
            box.set_margin_start(12)
            box.set_margin_end(12)
            icon = Gtk.Image.new_from_icon_name("drive-harddisk", Gtk.IconSize.DND)
            box.pack_start(icon, False, False, 0)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            name = self._label(markup=f"<b>{disk['path']}</b>")
            detail = self._label(
                text=f"{fmt_size(disk['size'])}"
                + (f"  ·  {disk['model']}" if disk["model"] else "")
            )
            labels.pack_start(name, False, False, 0)
            labels.pack_start(detail, False, False, 0)
            box.pack_start(labels, True, True, 0)
            if disk["size"] < MIN_DISK:
                hint = self._label(text="zu klein")
                hint.get_style_context().add_class("radj-warning")
                box.pack_end(hint, False, False, 0)
            row.add(box)
            self.disk_list.add(row)
        self.disk_list.show_all()
        rows = self.disk_list.get_children()
        if rows:
            self.disk_list.select_row(rows[0])
            self.disk_hint.set_text("")
        else:
            self.disk_hint.set_text(
                "Kein geeigneter Datenträger gefunden. Bitte einen Datenträger anschließen."
            )
        self._update_disk_complete()

    def selected_disk(self):
        row = self.disk_list.get_selected_row()
        return row.disk if row else None

    def _update_disk_complete(self):
        disk = self.selected_disk()
        ok = bool(disk) and disk["size"] >= MIN_DISK
        self.set_page_complete(self.disk_page, ok)

    # ------------------------------------------------------------- Benutzer
    def on_fullname_changed(self, entry):
        if self.username_edited:
            return
        name = entry.get_text().strip()
        if not name:
            return
        self._autofill = True
        self.username_entry.set_text(slugify(name) or "radj")
        self._autofill = False
        self._update_user_complete()

    def on_username_changed(self, entry):
        if not self._autofill:
            self.username_edited = True
        self._update_user_complete()

    def _update_user_complete(self):
        ok = not self._validate_user()
        self.set_page_complete(self.user_page, ok)
        return ok

    def _validate_user(self):
        fullname = self.fullname_entry.get_text().strip()
        username = self.username_entry.get_text().strip()
        hostname = self.hostname_entry.get_text().strip()
        password = self.password_entry.get_text()
        password2 = self.password2_entry.get_text()

        hint = ""
        if not fullname:
            hint = "Bitte einen Namen eingeben."
        elif not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", username):
            hint = "Benutzername: nur Kleinbuchstaben, Ziffern, _ und - (max. 32)."
        elif not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,62}", hostname):
            hint = "Computername: nur Buchstaben, Ziffern und - (max. 63)."
        elif len(password) < 1:
            hint = "Bitte ein Passwort eingeben."
        elif "\n" in password:
            hint = "Das Passwort darf keinen Zeilenumbruch enthalten."
        elif password != password2:
            hint = "Die Passwörter stimmen nicht überein."
        self.user_hint.set_text(hint)
        return hint

    def on_show_password(self, button):
        visible = button.get_active()
        self.password_entry.set_visibility(visible)
        self.password2_entry.set_visibility(visible)

    # ------------------------------------------------------------ Summary
    def on_confirm_toggled(self, button):
        self.set_page_complete(self.summary_page, button.get_active())

    def _update_summary(self):
        disk = self.selected_disk()
        for child in self.summary_grid.get_children():
            self.summary_grid.remove(child)
        rows = [
            ("Datenträger", f"{disk['path']}  ({fmt_size(disk['size'])})" if disk else "–"),
            ("Dateisystem", self.fs_combo.get_active_id() or "ext4"),
            ("Benutzer", f"{self.fullname_entry.get_text().strip()} "
                        f"({self.username_entry.get_text().strip()})"),
            ("Computername", self.hostname_entry.get_text().strip()),
            ("Systemsprache", "Deutsch" if self.lang_combo.get_active_id() == "de_DE" else "English"),
            ("Tastatur", "Deutsch" if self.kb_combo.get_active_id() == "de" else "English (US)"),
            ("Zeitzone", self.tz_entry.get_text().strip()),
            ("Automatische Anmeldung", "Ja" if self.autologin.get_active() else "Nein"),
        ]
        for idx, (key, value) in enumerate(rows):
            k = self._label(markup=f"<b>{GLib.markup_escape_text(key)}</b>")
            v = self._label(text=value)
            self.summary_grid.attach(k, 0, idx, 1, 1)
            self.summary_grid.attach(v, 1, idx, 1, 1)
        self.summary_grid.show_all()
        self.confirm_check.set_active(False)
        self.set_page_complete(self.summary_page, False)

    # ------------------------------------------------------------- Ablauf
    def on_prepare(self, assistant, page):
        # Während der Installation darf nicht zurückgesprungen werden.
        if self.installing and page not in (self.progress_page, self.finish_page):
            GLib.idle_add(self._return_to_progress)
            return
        if page is self.summary_page:
            self._update_summary()
        elif page is self.progress_page and not self.installing and not self.installed:
            self.start_install()

    def _return_to_progress(self):
        if self.installing:
            self.set_current_page(5)
        return False

    def _job(self):
        keymap = "de-latin1" if self.kb_combo.get_active_id() == "de" else "us"
        return {
            "disk": self.selected_disk()["path"],
            "filesystem": self.fs_combo.get_active_id() or "ext4",
            "fullname": self.fullname_entry.get_text().strip(),
            "username": self.username_entry.get_text().strip(),
            "hostname": self.hostname_entry.get_text().strip(),
            "password": self.password_entry.get_text(),
            "language": self.lang_combo.get_active_id() or "de_DE",
            "keymap": keymap,
            "xkb": self.kb_combo.get_active_id() or "de",
            "timezone": self.tz_entry.get_text().strip(),
            "autologin": self.autologin.get_active(),
        }

    def start_install(self):
        self.installing = True
        self.failed = False
        self.log_lines.clear()
        self.progress_bar.set_fraction(0.0)
        self.step_label.set_text("Vorbereitung ...")
        self.set_page_complete(self.progress_page, False)
        try:
            os.makedirs(JOB_DIR, mode=0o700, exist_ok=True)
            os.chmod(JOB_DIR, 0o700)
            with open(JOB_FILE, "w", encoding="utf-8") as fh:
                json.dump(self._job(), fh)
            os.chmod(JOB_FILE, 0o600)
        except OSError as exc:
            self.show_error(f"Konfiguration konnte nicht geschrieben werden: {exc}")
            return

        cmd = [
            "sudo",
            "-n",
            "python3",
            "-u",
            BACKEND,
            JOB_FILE,
        ]
        try:
            self.proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
        except OSError as exc:
            self.show_error(f"Installer konnte nicht gestartet werden: {exc}")
            return
        threading.Thread(target=self._read_output, daemon=True).start()
        GLib.timeout_add(120, self._pulse)

    def _pulse(self):
        if self.installing and not self.failed:
            self.progress_bar.pulse()
            return True
        return False

    def _read_output(self):
        assert self.proc and self.proc.stdout
        for line in self.proc.stdout:
            GLib.idle_add(self._handle_line, line.rstrip("\n"))
        code = self.proc.wait()
        GLib.idle_add(self._install_finished, code)

    def _handle_line(self, line: str):
        self.log_lines.append(line)
        if line.startswith("STEP "):
            parts = line.split(" ", 2)
            if len(parts) == 3:
                self.step_label.set_text(parts[2])
        elif line.startswith("PROGRESS "):
            try:
                pct = int(line.split(" ", 1)[1])
                self.progress_bar.set_fraction(max(0.0, min(1.0, pct / 100)))
                self.progress_bar.set_text(f"{pct} %")
            except ValueError:
                pass
        elif line.startswith("LOG "):
            self._append_log(line[4:])
        elif line.startswith("ERROR "):
            self._append_log("FEHLER: " + line[6:])
            self.show_error(line[6:])
        elif line.startswith("DONE"):
            self._append_log("Installation erfolgreich abgeschlossen.")
        else:
            self._append_log(line)
        return False

    def _append_log(self, text: str):
        end = self.log_buffer.get_end_iter()
        self.log_buffer.insert(end, text + "\n")
        mark = self.log_buffer.create_mark(None, self.log_buffer.get_end_iter(), False)
        self.log_view.scroll_mark_onscreen(mark)

    def _install_finished(self, code: int):
        self.installing = False
        try:
            os.unlink(JOB_FILE)
        except OSError:
            pass
        if code == 0:
            self.installed = True
            self.progress_bar.set_fraction(1.0)
            self.progress_bar.set_text("100 %")
            self.step_label.set_text("Fertig")
            self.set_page_type(self.progress_page, Gtk.AssistantPageType.SUMMARY)
            self.set_page_complete(self.progress_page, True)
            self.set_current_page(self.get_n_pages() - 1)
        else:
            self.failed = True
            self.error_close.show()
            self._save_log()
            if not self.log_lines or not any(
                line.startswith("ERROR ") for line in self.log_lines
            ):
                self.show_error(
                    "Die Installation ist fehlgeschlagen. Details stehen im Protokoll."
                )
        return False

    def _save_log(self):
        try:
            with open(LOG_FILE, "w", encoding="utf-8") as fh:
                fh.write("\n".join(self.log_lines) + "\n")
        except OSError:
            pass

    def show_error(self, message: str):
        dialog = Gtk.MessageDialog(
            transient_for=self,
            flags=0,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.CLOSE,
            text="Installation fehlgeschlagen",
        )
        dialog.format_secondary_text(
            message + f"\n\nProtokoll: {LOG_FILE}"
        )
        dialog.run()
        dialog.destroy()

    # ------------------------------------------------------------- Aktionen
    def on_reboot(self, *_):
        try:
            subprocess.Popen(["sudo", "-n", "systemctl", "reboot"])
        except OSError:
            pass
        self.destroy()

    def on_delete(self, *_):
        if self.installing:
            dialog = Gtk.MessageDialog(
                transient_for=self,
                flags=0,
                message_type=Gtk.MessageType.INFO,
                buttons=Gtk.ButtonsType.OK,
                text="Installation läuft",
            )
            dialog.format_secondary_text(
                "Bitte warte, bis die Installation abgeschlossen ist. "
                "Das Fenster kann währenddessen nicht geschlossen werden."
            )
            dialog.run()
            dialog.destroy()
            return True
        return False

    def _close(self):
        if self.installing:
            if self.on_delete():
                return
        self.destroy()


def main():
    app = Installer()
    app.connect("destroy", Gtk.main_quit)
    app.show_all()
    app.present()
    Gtk.main()


if __name__ == "__main__":
    main()
