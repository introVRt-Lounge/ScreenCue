"""First-run FUE for hosts setting up ScreenCue for movie nights."""
from __future__ import annotations

import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSystemTrayIcon,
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
    load_screencue_tile,
    normalize_brand_preset,
    screencue_mark,
)
from .custom_images import ImageError, ImageStore
from .ui_theme import THEME_DARK, apply_wizard_theme

ONBOARDING_COMPLETED_KEY = "onboarding/completed"
BRAND_PRESET_KEY = "content/brand_preset"

TMDB_SIGNUP_URL = "https://www.themoviedb.org/signup"
TMDB_API_SETTINGS_URL = "https://www.themoviedb.org/settings/api"
PLEX_TOKEN_HELP_URL = (
    "https://support.plex.tv/articles/204059436-finding-an-authentication-token-x-plex-token/"
)
USER_AGENT = "ScreenCue-FirstRun/1.0"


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


def fetch_logo_from_url(url: str, *, dest_dir: Path | None = None) -> Path:
    """Download an image URL into dest_dir (or a temp dir) and validate it.

    Returns the local file path. Raises ImageError / ValueError on failure.
    """
    text = (url or "").strip()
    if not text:
        raise ImageError("Paste an image URL first.")
    parsed = QUrl(text)
    if parsed.scheme() not in ("http", "https") or not parsed.host():
        raise ImageError("Logo URL must be http:// or https://.")
    folder = Path(dest_dir) if dest_dir is not None else Path(tempfile.mkdtemp(prefix="screencue-logo-"))
    folder.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        text,
        headers={"User-Agent": USER_AGENT, "Accept": "image/*,*/*"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = response.read(50 * 1024 * 1024 + 1)
            content_type = (response.headers.get_content_type() or "").lower()
    except urllib.error.HTTPError as err:
        raise ImageError(f"Download failed (HTTP {err.code}).") from err
    except urllib.error.URLError as err:
        raise ImageError(f"Could not reach that URL: {err.reason}") from err
    except TimeoutError as err:
        raise ImageError("Download timed out. Try again or upload a file.") from err
    if len(data) > 50 * 1024 * 1024:
        raise ImageError("Please choose an image smaller than 50 MB.")
    suffix = ".png"
    if "jpeg" in content_type or "jpg" in content_type:
        suffix = ".jpg"
    elif "webp" in content_type:
        suffix = ".webp"
    elif "png" in content_type:
        suffix = ".png"
    else:
        lower = text.lower().split("?", 1)[0]
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            if lower.endswith(ext):
                suffix = ".jpg" if ext == ".jpeg" else ext
                break
    destination = folder / f"logo-url{suffix}"
    destination.write_bytes(data)
    ImageStore.decode(destination)
    return destination


def _open_url(url: str) -> None:
    QDesktopServices.openUrl(QUrl(url))


def _tip_card(title: str, body: str, *, magenta: bool = False) -> QFrame:
    frame = QFrame()
    frame.setObjectName("TipCardMagenta" if magenta else "TipCard")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(12, 10, 12, 10)
    layout.setSpacing(4)
    heading = QLabel(title)
    heading.setObjectName("TipTitle")
    heading.setWordWrap(True)
    copy = QLabel(body)
    copy.setObjectName("Muted")
    copy.setWordWrap(True)
    layout.addWidget(heading)
    layout.addWidget(copy)
    return frame


def _refresh_frame_style(frame: QFrame) -> None:
    style = frame.style()
    style.unpolish(frame)
    style.polish(frame)
    frame.update()


def _choice_card(radio: QRadioButton) -> QFrame:
    """Clickable card around a radio so brand picks read as selectable, not plain text."""
    frame = QFrame()
    frame.setObjectName("ChoiceCard")
    frame.setCursor(Qt.CursorShape.PointingHandCursor)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    layout.addWidget(radio)

    def _sync(checked: bool) -> None:
        frame.setProperty("selected", "true" if checked else "false")
        _refresh_frame_style(frame)

    radio.toggled.connect(_sync)
    _sync(radio.isChecked())

    def _press(_event) -> None:
        radio.setChecked(True)

    frame.mousePressEvent = _press  # type: ignore[method-assign]
    return frame


def _mark_pixmap(size: int = 128) -> QPixmap:
    try:
        tile = load_screencue_tile(size)
        if tile is not None and not tile.isNull():
            return tile
    except Exception:
        pass
    mark = screencue_mark()
    if mark.isNull():
        return QPixmap()
    return QPixmap.fromImage(mark).scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


class WelcomePage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Welcome")
        self.setSubTitle("Quiet overlays for VR movie nights - any host group, any Discord.")
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        hero = QLabel()
        hero.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero.setPixmap(_mark_pixmap(128))
        layout.addWidget(hero)

        title = QLabel("ScreenCue")
        title.setObjectName("HeroTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        sub = QLabel("Your house brand + UP NEXT card, on a timer - never louder than the movie.")
        sub.setObjectName("HeroSub")
        sub.setWordWrap(True)
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)

        layout.addWidget(
            _tip_card(
                "Logo + invite URL",
                "Guests see your mark and Discord / shortlink on a quiet house card.",
            )
        )
        layout.addWidget(
            _tip_card(
                "UP NEXT announcement",
                "Optional second card for the next film - timed so it does not steal the show.",
                magenta=True,
            )
        )
        layout.addWidget(
            _tip_card(
                "You Start from the tray",
                "ScreenCue does not detect Bigscreen. Click the tray icon when the room is ready "
                "(or optionally let Plex Start later).",
            )
        )

        foot = QLabel("Next: house link, then branding. Finish leaves ScreenCue in the system tray.")
        foot.setObjectName("Muted")
        foot.setWordWrap(True)
        layout.addWidget(foot)
        layout.addStretch(1)


class HouseUrlPage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("House link")
        self.setSubTitle("Discord invite, shortlink, or website shown under your logo.")
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        step = QLabel("STEP 1 OF 3")
        step.setObjectName("StepBadge")
        layout.addWidget(step)
        layout.addWidget(
            _tip_card(
                "This text rides under your logo",
                "Pick something guests already recognize - a Discord invite, shortlink, or house site.",
            )
        )
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText(DEFAULT_HOUSE_URL_PLACEHOLDER)
        self.url_edit.setClearButtonEnabled(True)
        self.url_edit.textChanged.connect(lambda _text: self.completeChanged.emit())
        layout.addWidget(QLabel("House / invite URL"))
        layout.addWidget(self.url_edit)
        tip = QLabel("Example: discord.gg/your-invite or a shortlink your guests already know.")
        tip.setObjectName("Muted")
        tip.setWordWrap(True)
        layout.addWidget(tip)
        layout.addStretch(1)
        self.registerField("house_url*", self.url_edit)

    def isComplete(self) -> bool:
        return bool(self.url_edit.text().strip())


class BrandPage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Brand graphics")
        self.setSubTitle("What guests see on the logo and UP NEXT cards.")
        self.upload_path: Path | None = None
        self._url_temp_dir = Path(tempfile.mkdtemp(prefix="screencue-brand-"))
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        step = QLabel("STEP 2 OF 3")
        step.setObjectName("StepBadge")
        layout.addWidget(step)
        layout.addWidget(
            _tip_card(
                "Default mark is ready to ship",
                "ScreenCue's cyan screen + magenta toast is the quiet public default. "
                "introVRt hosts can pick the lounge preset; everyone else can upload.",
            )
        )

        choose = QLabel("CHOOSE ONE - click a card")
        choose.setObjectName("ChoiceHint")
        layout.addWidget(choose)

        self.group = QButtonGroup(self)
        self.radio_screencue = QRadioButton("ScreenCue default mark (neutral)")
        self.radio_introvrt = QRadioButton("introVRt Lounge preset (lounge hosts)")
        self.radio_upload = QRadioButton("Upload my logo (PNG / JPG / WEBP)")
        self.radio_url = QRadioButton("Load logo from image URL")
        self.radio_screencue.setChecked(True)
        self._choice_cards: list[QFrame] = []
        for radio in (
            self.radio_screencue,
            self.radio_introvrt,
            self.radio_upload,
            self.radio_url,
        ):
            self.group.addButton(radio)
            card = _choice_card(radio)
            self._choice_cards.append(card)
            layout.addWidget(card)
            radio.toggled.connect(lambda _checked: self._on_brand_choice_changed())

        self.upload_panel = QFrame()
        self.upload_panel.setObjectName("TipCard")
        upload_layout = QVBoxLayout(self.upload_panel)
        upload_layout.setContentsMargins(12, 10, 12, 10)
        self.upload_label = QLabel("No file chosen yet.")
        self.upload_label.setObjectName("Muted")
        self.upload_label.setWordWrap(True)
        upload_layout.addWidget(self.upload_label)
        pick_row = QHBoxLayout()
        self.pick_button = QPushButton("Choose image…")
        self.pick_button.clicked.connect(self._choose_image)
        pick_row.addWidget(self.pick_button)
        pick_row.addStretch(1)
        upload_layout.addLayout(pick_row)
        layout.addWidget(self.upload_panel)

        self.url_panel = QFrame()
        self.url_panel.setObjectName("TipCard")
        url_layout = QVBoxLayout(self.url_panel)
        url_layout.setContentsMargins(12, 10, 12, 10)
        self.logo_url_edit = QLineEdit()
        self.logo_url_edit.setPlaceholderText("https://example.com/house-logo.png")
        self.logo_url_edit.setClearButtonEnabled(True)
        self.logo_url_edit.textChanged.connect(lambda _t: self.completeChanged.emit())
        url_layout.addWidget(QLabel("Image URL"))
        url_layout.addWidget(self.logo_url_edit)
        url_row = QHBoxLayout()
        self.fetch_button = QPushButton("Fetch logo")
        self.fetch_button.clicked.connect(self._fetch_logo_url)
        url_row.addWidget(self.fetch_button)
        url_row.addStretch(1)
        url_layout.addLayout(url_row)
        layout.addWidget(self.url_panel)

        preview_caption = QLabel("LIVE PREVIEW")
        preview_caption.setObjectName("PreviewCaption")
        layout.addWidget(preview_caption)
        well = QFrame()
        well.setObjectName("PreviewWell")
        well_layout = QHBoxLayout(well)
        well_layout.setContentsMargins(12, 12, 12, 12)
        well_layout.setSpacing(16)
        self.preview_logo = QLabel()
        self.preview_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_announce = QLabel()
        self.preview_announce.setAlignment(Qt.AlignmentFlag.AlignCenter)
        well_layout.addWidget(self.preview_logo, 1)
        well_layout.addWidget(self.preview_announce, 1)
        layout.addWidget(well)
        self._on_brand_choice_changed()

    def initializePage(self) -> None:
        self._on_brand_choice_changed()
        self._refresh_preview()

    def brand_preset(self) -> str:
        if self.radio_introvrt.isChecked():
            return BRAND_PRESET_INTROVRT
        return BRAND_PRESET_SCREENCUE

    def is_upload(self) -> bool:
        return (
            (self.radio_upload.isChecked() or self.radio_url.isChecked())
            and self.upload_path is not None
            and self.upload_path.is_file()
        )

    def isComplete(self) -> bool:
        if self.radio_upload.isChecked():
            return self.upload_path is not None and self.upload_path.is_file()
        if self.radio_url.isChecked():
            return self.upload_path is not None and self.upload_path.is_file()
        return True

    def _on_brand_choice_changed(self) -> None:
        self.upload_panel.setVisible(self.radio_upload.isChecked())
        self.url_panel.setVisible(self.radio_url.isChecked())
        self._refresh_preview()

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

    def _fetch_logo_url(self) -> None:
        self.radio_url.setChecked(True)
        try:
            path = fetch_logo_from_url(self.logo_url_edit.text(), dest_dir=self._url_temp_dir)
        except ImageError as err:
            QMessageBox.warning(self, "Logo URL", str(err))
            return
        self.upload_path = path
        self.upload_label.setText(f"Fetched: {path.name}")
        self.completeChanged.emit()
        self._refresh_preview()

    def _refresh_preview(self) -> None:
        self.pick_button.setEnabled(True)
        self.fetch_button.setEnabled(True)
        self.logo_url_edit.setEnabled(True)
        url = self.field("house_url")
        url_text = str(url or "").strip() or DEFAULT_HOUSE_URL_PLACEHOLDER
        custom = False
        logo = None
        if (
            (self.radio_upload.isChecked() or self.radio_url.isChecked())
            and self.upload_path
            and self.upload_path.is_file()
        ):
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
        self.setSubTitle("ScreenCue will sit in the system tray when you finish.")
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        step = QLabel("STEP 3 OF 3")
        step.setObjectName("StepBadge")
        layout.addWidget(step)

        hero_row = QHBoxLayout()
        mark = QLabel()
        mark.setPixmap(_mark_pixmap(64))
        hero_row.addWidget(mark)
        hero_copy = QLabel(
            "Basics are set. Finish parks ScreenCue in the tray - the same mark as your Setup icon."
        )
        hero_copy.setWordWrap(True)
        hero_row.addWidget(hero_copy, 1)
        layout.addLayout(hero_row)

        layout.addWidget(
            _tip_card(
                "After Finish",
                "Click the tray icon to Start the house clock. Double-click (or right-click → Settings) "
                "for lineup and timing.",
            )
        )
        layout.addWidget(
            _tip_card(
                "Optional Advanced",
                "Check the box below to continue into guided TMDB and Plex setup "
                "(Finish becomes Next). Skip anytime - Config still works later.",
                magenta=True,
            )
        )
        self.advanced_check = QCheckBox("Advanced: set up TMDB and Plex now")
        # QWizard caches canContinue/canFinish; completeChanged alone does not refresh them.
        # setFinalPage() calls updateCurrentPage so Next replaces Finish when Advanced is on.
        self.advanced_check.toggled.connect(self._on_advanced_toggled)
        layout.addWidget(self.advanced_check)
        layout.addStretch(1)
        self.setFinalPage(True)

    def initializePage(self) -> None:
        self._sync_final_page()

    def _on_advanced_toggled(self, checked: bool) -> None:
        self._sync_final_page(checked)

    def _sync_final_page(self, checked: bool | None = None) -> None:
        if checked is None:
            checked = self.advanced_check.isChecked()
        self.setFinalPage(not checked)
        self.completeChanged.emit()

    def nextId(self) -> int:
        wizard = self.wizard()
        if wizard is None:
            return -1
        if self.advanced_check.isChecked():
            return wizard.id_tmdb
        return -1


class TmdbAdvancedPage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("TMDB (optional)")
        self.setSubTitle("Powers Tonight → TMDB search for titles and catalogue runtime.")
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(
            _tip_card(
                "Bring your own key",
                "Free TMDB developer key. Leave blank to skip - you can paste it later in Settings → Config.",
            )
        )
        steps = QLabel(
            "1. Create a free TMDB account (desktop browser - their API form is not mobile-friendly):\n"
            f"   {TMDB_SIGNUP_URL}\n"
            "2. Verify your email, then open Settings → API (or go straight to the API page).\n"
            f"   {TMDB_API_SETTINGS_URL}\n"
            "3. Request an API key for personal / developer use and accept the terms.\n"
            "4. Copy the short 32-character API Key (not the long Read Access Token).\n"
            "5. Paste it below. You can leave this blank and configure later in Settings → Config."
        )
        steps.setWordWrap(True)
        layout.addWidget(steps)
        links = QHBoxLayout()
        signup = QPushButton("Open TMDB signup")
        signup.clicked.connect(lambda: _open_url(TMDB_SIGNUP_URL))
        api_btn = QPushButton("Open TMDB API settings")
        api_btn.clicked.connect(lambda: _open_url(TMDB_API_SETTINGS_URL))
        links.addWidget(signup)
        links.addWidget(api_btn)
        links.addStretch(1)
        layout.addLayout(links)
        form = QFormLayout()
        self.key_edit = QLineEdit()
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("TMDB v3 API key")
        self.key_edit.setClearButtonEnabled(True)
        form.addRow("API key", self.key_edit)
        layout.addLayout(form)
        tip = QLabel("Stored only under %LOCALAPPDATA%\\ScreenCue. Never committed.")
        tip.setObjectName("Muted")
        tip.setWordWrap(True)
        layout.addWidget(tip)

    def nextId(self) -> int:
        wizard = self.wizard()
        if wizard is None:
            return -1
        return wizard.id_plex


class PlexAdvancedPage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Plex (optional)")
        self.setSubTitle("Library search, Plex now, and optional Start-from-Plex. Not Bigscreen.")
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(
            _tip_card(
                "Opt-in only",
                "Plex is never required. Skip if you Start from the tray. This is not Bigscreen coupling.",
                magenta=True,
            )
        )
        steps = QLabel(
            "1. Pick a Server URL this PC can open in a browser, e.g. http://192.168.x.x:32400 "
            "(LAN) or a Tailscale MagicDNS / 100.x URL.\n"
            "2. Get an X-Plex-Token for the signed-in PMS owner:\n"
            "   Plex Web → open any library item → Get Info → View XML → copy X-Plex-Token=… "
            "from the URL (temporary token). Official guide:\n"
            f"   {PLEX_TOKEN_HELP_URL}\n"
            "3. Paste URL + token below. Use Test in Settings → Config after Finish if you want "
            "to verify.\n"
            "4. Optionally enable Start house clock when Plex starts a movie (poll / webhook)."
        )
        steps.setWordWrap(True)
        layout.addWidget(steps)
        open_help = QPushButton("Open Plex token help")
        open_help.clicked.connect(lambda: _open_url(PLEX_TOKEN_HELP_URL))
        layout.addWidget(open_help)
        form = QFormLayout()
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("http://192.168.x.x:32400")
        self.url_edit.setClearButtonEnabled(True)
        form.addRow("Server URL", self.url_edit)
        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_edit.setPlaceholderText("X-Plex-Token")
        self.token_edit.setClearButtonEnabled(True)
        form.addRow("Token", self.token_edit)
        layout.addLayout(form)
        self.start_enabled = QCheckBox("Start house clock when Plex movie plays")
        layout.addWidget(self.start_enabled)
        tip = QLabel(
            "Skip entirely if you will Start from the tray. You can add Plex later in Config. "
            "Right-click the tray icon to toggle Start-from-Plex once URL+token are set."
        )
        tip.setObjectName("Muted")
        tip.setWordWrap(True)
        layout.addWidget(tip)

    def nextId(self) -> int:
        return -1


class FirstRunWizard(QWizard):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ScreenCue - First run")
        self.setWizardStyle(QWizard.WizardStyle.ModernStyle)
        self.setOption(QWizard.WizardOption.NoBackButtonOnStartPage, True)
        apply_wizard_theme(self, THEME_DARK)
        logo = _mark_pixmap(48)
        if not logo.isNull():
            self.setPixmap(QWizard.WizardPixmap.LogoPixmap, logo)
            self.setPixmap(QWizard.WizardPixmap.WatermarkPixmap, _mark_pixmap(96))
        self.welcome = WelcomePage(self)
        self.house = HouseUrlPage(self)
        self.brand = BrandPage(self)
        self.ready = ReadyPage(self)
        self.tmdb = TmdbAdvancedPage(self)
        self.plex = PlexAdvancedPage(self)
        self.addPage(self.welcome)
        self.addPage(self.house)
        self.addPage(self.brand)
        self.id_ready = self.addPage(self.ready)
        self.id_tmdb = self.addPage(self.tmdb)
        self.id_plex = self.addPage(self.plex)
        self.resize(640, 760)

    def house_url(self) -> str:
        return self.house.url_edit.text().strip()

    def brand_preset(self) -> str:
        return normalize_brand_preset(self.brand.brand_preset())

    def upload_path(self) -> Path | None:
        if self.brand.is_upload():
            return self.brand.upload_path
        return None

    def tmdb_key(self) -> str:
        return self.tmdb.key_edit.text().strip()

    def plex_url(self) -> str:
        return self.plex.url_edit.text().strip()

    def plex_token(self) -> str:
        return self.plex.token_edit.text().strip()

    def plex_start_enabled(self) -> bool:
        return self.plex.start_enabled.isChecked()

    def advanced_chosen(self) -> bool:
        return self.ready.advanced_check.isChecked()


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

    if wizard.advanced_chosen():
        key = wizard.tmdb_key()
        if hasattr(settings, "tmdb_key_input"):
            settings.tmdb_key_input.setText(key)
        settings.preferences.setValue("integrations/tmdb_api_key", key)
        plex_url = wizard.plex_url()
        plex_token = wizard.plex_token()
        if hasattr(settings, "plex_url_input"):
            settings.plex_url_input.setText(plex_url)
            settings.plex_token_input.setText(plex_token)
        settings.preferences.setValue("integrations/plex_base_url", plex_url)
        settings.preferences.setValue("integrations/plex_token", plex_token)
        start_enabled = wizard.plex_start_enabled()
        settings.preferences.setValue("integrations/plex_start_enabled", bool(start_enabled))
        if hasattr(settings, "plex_start_enabled"):
            settings.plex_start_enabled.setChecked(start_enabled)
        if hasattr(settings, "_sync_plex_poll_timer"):
            settings._arm_plex_session_baseline()
            settings._sync_plex_poll_timer()
        elif hasattr(settings, "_sync_plex_start_timer"):
            settings._arm_plex_session_baseline()
            settings._sync_plex_start_timer()
        if hasattr(settings, "_refresh_plex_tray_action"):
            settings._refresh_plex_tray_action()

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
    # Leave the host in the tray, ready to Start with a single click.
    settings.hide()
    try:
        settings.tray.showMessage(
            "ScreenCue is ready",
            "Click the tray icon to Start the house clock. Double-click for Settings. "
            "Right-click for the menu (including Plex Start when configured).",
            QSystemTrayIcon.MessageIcon.Information,
            8000,
        )
    except Exception:
        pass
    settings.tray.setToolTip("ScreenCue - click to Start, double-click Settings")
    return True
