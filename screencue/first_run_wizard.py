"""First-run house setup for public / non-lounge installs."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QRadioButton,
    QVBoxLayout,
    QWizard,
    QWizardPage,
)

from .branding import (
    BRAND_PRESET_INTROVRT,
    BRAND_PRESET_SCREENCUE,
    DEFAULT_HOUSE_URL_PLACEHOLDER,
    INTROVRT_HOUSE_URL,
    brand_mark,
    compose,
    normalize_brand_preset,
)

ONBOARDING_COMPLETED_KEY = "onboarding/completed"
BRAND_PRESET_KEY = "content/brand_preset"


def _truthy(value) -> bool:
    return str(value or "").strip().lower() in ("true", "1", "yes")


def mark_onboarding_complete(preferences) -> None:
    preferences.setValue(ONBOARDING_COMPLETED_KEY, True)
    preferences.sync()


def needs_first_run(preferences, *, settings_file: Path | None = None) -> bool:
    """True only for a truly empty settings file. Existing installs skip and get marked done.

    Call before Settings writes any defaults - QSettings creates the file on first setValue.
    """
    if _truthy(preferences.value(ONBOARDING_COMPLETED_KEY, False)):
        return False
    path = Path(settings_file) if settings_file is not None else Path(preferences.fileName())
    try:
        fresh = (not path.exists()) or path.stat().st_size == 0
    except OSError:
        fresh = True
    if fresh:
        return True
    mark_onboarding_complete(preferences)
    return False


class WelcomePage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Welcome to ScreenCue")
        self.setSubTitle("Quiet overlays for VR movie nights - any host group, any Discord.")
        layout = QVBoxLayout(self)
        body = QLabel(
            "ScreenCue shows a house logo + invite URL, and an UP NEXT card, on a timer.\n\n"
            "It does not detect Bigscreen. You Start the house clock when the room is ready "
            "(or optionally let Plex Start for you later).\n\n"
            "Next: pick your house invite link and branding."
        )
        body.setWordWrap(True)
        layout.addWidget(body)


class HouseUrlPage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("House link")
        self.setSubTitle("Discord invite, shortlink, or website shown under your logo.")
        layout = QVBoxLayout(self)
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText(DEFAULT_HOUSE_URL_PLACEHOLDER)
        self.url_edit.setClearButtonEnabled(True)
        self.url_edit.textChanged.connect(lambda _text: self.completeChanged.emit())
        layout.addWidget(QLabel("Logo URL"))
        layout.addWidget(self.url_edit)
        tip = QLabel("Example: discord.gg/your-invite or a shortlink your guests already know.")
        tip.setObjectName("Muted")
        tip.setWordWrap(True)
        layout.addWidget(tip)
        self.registerField("house_url*", self.url_edit)

    def isComplete(self) -> bool:
        return bool(self.url_edit.text().strip())


class BrandPage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Brand graphics")
        self.setSubTitle("What guests see on the logo and UP NEXT cards.")
        self.upload_path: Path | None = None
        layout = QVBoxLayout(self)

        self.group = QButtonGroup(self)
        self.radio_screencue = QRadioButton("ScreenCue default mark (neutral)")
        self.radio_introvrt = QRadioButton("introVRt Lounge preset (lounge hosts)")
        self.radio_upload = QRadioButton("Upload my logo (PNG / JPG / WEBP)")
        self.radio_screencue.setChecked(True)
        for radio in (self.radio_screencue, self.radio_introvrt, self.radio_upload):
            self.group.addButton(radio)
            layout.addWidget(radio)
            radio.toggled.connect(lambda _checked: self._refresh_preview())

        self.upload_label = QLabel("No file chosen yet.")
        self.upload_label.setWordWrap(True)
        layout.addWidget(self.upload_label)
        pick_row = QHBoxLayout()
        from PySide6.QtWidgets import QPushButton

        self.pick_button = QPushButton("Choose image…")
        self.pick_button.clicked.connect(self._choose_image)
        pick_row.addWidget(self.pick_button)
        pick_row.addStretch(1)
        layout.addLayout(pick_row)

        self.preview_logo = QLabel()
        self.preview_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_announce = QLabel()
        self.preview_announce.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(QLabel("Preview"))
        layout.addWidget(self.preview_logo)
        layout.addWidget(self.preview_announce)
        self._refresh_preview()

    def initializePage(self) -> None:
        self._refresh_preview()

    def brand_preset(self) -> str:
        if self.radio_introvrt.isChecked():
            return BRAND_PRESET_INTROVRT
        if self.radio_upload.isChecked():
            return BRAND_PRESET_SCREENCUE
        return BRAND_PRESET_SCREENCUE

    def is_upload(self) -> bool:
        return self.radio_upload.isChecked() and self.upload_path is not None

    def isComplete(self) -> bool:
        if self.radio_upload.isChecked():
            return self.upload_path is not None and self.upload_path.is_file()
        return True

    def _choose_image(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Choose overlay image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp)",
        )
        if not filename:
            return
        self.upload_path = Path(filename)
        self.radio_upload.setChecked(True)
        self.upload_label.setText(self.upload_path.name)
        self.completeChanged.emit()
        self._refresh_preview()

    def _refresh_preview(self) -> None:
        self.pick_button.setEnabled(True)
        url = self.field("house_url")
        url_text = str(url or "").strip() or DEFAULT_HOUSE_URL_PLACEHOLDER
        custom = False
        logo = None
        if self.radio_upload.isChecked() and self.upload_path and self.upload_path.is_file():
            from PySide6.QtGui import QImage

            logo = QImage(str(self.upload_path))
            custom = not logo.isNull()
            if logo.isNull():
                logo = brand_mark(BRAND_PRESET_SCREENCUE)
                custom = False
        elif self.radio_introvrt.isChecked():
            logo = brand_mark(BRAND_PRESET_INTROVRT)
        else:
            logo = brand_mark(BRAND_PRESET_SCREENCUE)

        logo_card = compose(0, url_text, logo, url_text, custom_logo=custom)
        announce_card = compose(
            1,
            "Sample Film Title",
            logo,
            url_text,
            custom_logo=custom,
        )
        self.preview_logo.setPixmap(
            QPixmap.fromImage(logo_card).scaled(
                360, 160, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
        )
        self.preview_announce.setPixmap(
            QPixmap.fromImage(announce_card).scaled(
                360, 200, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
        )
        self.completeChanged.emit()


class ReadyPage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("You are ready")
        self.setSubTitle("Settings opens on Tonight when you finish.")
        layout = QVBoxLayout(self)
        body = QLabel(
            "Build a lineup, tweak Logo / Announcement timing, then hit Start when the house is ready.\n\n"
            "Optional later: TMDB search, Plex library / Start-from-Plex, local lineup API - Config page."
        )
        body.setWordWrap(True)
        layout.addWidget(body)


class FirstRunWizard(QWizard):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ScreenCue - First run")
        self.setWizardStyle(QWizard.WizardStyle.ModernStyle)
        self.setOption(QWizard.WizardOption.NoBackButtonOnStartPage, True)
        self.welcome = WelcomePage(self)
        self.house = HouseUrlPage(self)
        self.brand = BrandPage(self)
        self.ready = ReadyPage(self)
        self.addPage(self.welcome)
        self.addPage(self.house)
        self.addPage(self.brand)
        self.addPage(self.ready)
        self.resize(560, 640)

    def house_url(self) -> str:
        return self.house.url_edit.text().strip()

    def brand_preset(self) -> str:
        return normalize_brand_preset(self.brand.brand_preset())

    def upload_path(self) -> Path | None:
        if self.brand.is_upload():
            return self.brand.upload_path
        return None


def apply_first_run_to_settings(settings, wizard: FirstRunWizard) -> None:
    """Persist wizard choices onto a live Settings window."""
    url = wizard.house_url()
    preset = wizard.brand_preset()
    if wizard.brand.radio_introvrt.isChecked() and not url:
        url = INTROVRT_HOUSE_URL

    settings.preferences.setValue("content/url", url)
    settings.preferences.setValue(BRAND_PRESET_KEY, preset)
    settings.url_input.setText(url)

    upload = wizard.upload_path()
    if upload is not None:
        settings.select_image_file(0, upload)
        settings.use_image_for_both(0)
    else:
        settings.set_image_choice(0, "")
        settings.set_image_choice(1, "")

    mark_onboarding_complete(settings.preferences)
    settings.update_content()
    for index in (0, 1):
        settings.load_overlay_image(index)


def run_first_run(settings) -> bool:
    """Show the wizard. Returns True if the user finished (not cancelled)."""
    wizard = FirstRunWizard(settings)
    # Prefill introVRt URL when they flip to that preset for convenience.
    wizard.brand.radio_introvrt.toggled.connect(
        lambda checked: wizard.house.url_edit.setText(INTROVRT_HOUSE_URL)
        if checked and not wizard.house.url_edit.text().strip()
        else None
    )
    result = wizard.exec()
    if result != QWizard.DialogCode.Accepted:
        # Still mark complete so we do not trap hosts in a loop; they can edit Tonight.
        if not settings.url_input.text().strip():
            settings.url_input.setText("")
        settings.preferences.setValue(BRAND_PRESET_KEY, BRAND_PRESET_SCREENCUE)
        mark_onboarding_complete(settings.preferences)
        settings.update_content()
        return False
    apply_first_run_to_settings(settings, wizard)
    return True
