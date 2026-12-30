"""Movie Night Overlay — transparent branding, placement, and timers."""
import sys
import time
import math
from dataclasses import replace
from .timing import Appearance, Timeline
from .animations import STYLES, animation_frame
from .custom_images import ImageStore,ImageError
from .branding import (
    BRAND_PRESET_INTROVRT,
    DEFAULT_BRAND_PRESET,
    DEFAULT_HOUSE_URL,
    DEFAULT_HOUSE_URL_PLACEHOLDER,
    brand_mark,
    compose,
    normalize_brand_preset,
    paint_screencue_tile,
    tight_image,
    anchored_rect,
)
from pathlib import Path
from PySide6.QtCore import Qt, QRect, QRectF, QSettings, Property, QTimer, QStandardPaths, QThread, Signal
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QPainter, QPixmap, QFont
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QLabel,
    QPushButton, QSystemTrayIcon, QMenu, QHBoxLayout, QSlider, QLineEdit, QSpinBox, QFormLayout, QComboBox, QScrollArea, QColorDialog, QCheckBox, QFileDialog, QMessageBox,
    QListWidget, QListWidgetItem, QStackedWidget, QFrame, QSizePolicy)

from .about_dialog import AboutDialog, show_about as open_about_dialog
from .first_run_wizard import needs_first_run, run_first_run

from .duration_widgets import (
    make_hm_edit,
    make_ms_edit,
    qtime_to_minutes,
    qtime_to_seconds,
)
from .lineup import TonightLineup, estimate_logo_appearances
from .corner_map import CornerMap
from .overlay_screen import PRIMARY_CHOICE, combo_choices, find_screen, live_screens, resolve_qscreen, screen_identity
from .placement_mode import CORNERS, PlacementPolicy
from .run_state import banner_text, tray_status_icon, tooltip_text
from .plex_drive import apply_drive_to_state
from .url_pulse import pulse_intensity
import json
from .app_update import (
    bootstrap_velopack,
    check_for_updates,
    download_and_apply,
    fetch_release_notes,
    is_velopack_installed,
    open_releases_page,
    update_target_version,
)
from .app_version import APP_VERSION
from .placement_preview import MODE_SEQUENCE, OverlayCue, PlacementPreview
from .ui_theme import (
    THEME_CHOICES,
    THEME_LABELS,
    THEME_SYSTEM,
    apply_settings_theme,
    normalize_theme_preference,
)
from .lineup_api import LineupApiServer
from .tonight_lineup_widget import TonightLineupWidget
from .whats_new_dialog import show_whats_new as open_whats_new_dialog


class _ReleaseNotesWorker(QThread):
    finished_ok = Signal(object)
    finished_err = Signal(str)

    def run(self):
        try:
            self.finished_ok.emit(fetch_release_notes())
        except Exception as err:  # pragma: no cover - UI path
            self.finished_err.emit(str(err))


class _UpdateCheckWorker(QThread):
    finished_ok = Signal(object)
    finished_err = Signal(str)

    def run(self):
        try:
            self.finished_ok.emit(check_for_updates())
        except Exception as err:  # pragma: no cover - UI path
            self.finished_err.emit(str(err))


def app_icon():
    """Tray/window icon - size-aware paint (tray drops seats; large matches README mark)."""
    icon = QIcon()
    for size in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        icon.addPixmap(paint_screencue_tile(size))
    return icon


class Overlay(QWidget):
    def __init__(self, title, subtitle):
        super().__init__(None, Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.title, self.subtitle = title, subtitle
        self.selected_opacity = 1.0
        self._fade_factor = 1.0
        self.animation_style = 'Slide + fade'
        self.motion_frame = None
        self.temporary_title = None
        self.heading_text = 'UP NEXT'
        self.custom_logo = False
        self.heading_color = '#65e5ff'
        self.url_size = 100
        self.server_url = DEFAULT_HOUSE_URL
        self.index = 0 if title != 'UP NEXT' else 1
        self.logo = brand_mark(DEFAULT_BRAND_PRESET)
        self.width_pixels = 220 if self.index == 0 else 240
        self.anchor = 'bottom left'
        self.horizontal = 6
        self.vertical = 6
        self.screen_provider = None
        self.url_pulse = 0.0
        self.rebuild_content()

    def target_screen(self):
        if callable(self.screen_provider):
            screen = self.screen_provider()
            if screen is not None:
                return screen
        return QApplication.primaryScreen()

    def target_geometry(self):
        screen = self.target_screen()
        if screen is not None:
            return screen.geometry()
        return QApplication.primaryScreen().geometry()

    def bind_to_target_screen(self):
        screen = self.target_screen()
        handle = self.windowHandle()
        if screen is not None and handle is not None:
            handle.setScreen(screen)

    def rebuild_content(self):
        # Determine the main-logo/title reference width independently of URL size.
        content = self.temporary_title if self.temporary_title is not None else self.subtitle
        baseline = compose(self.index, content, self.logo, self.server_url, self.url_size, heading_color=self.heading_color,heading_text=self.heading_text,custom_logo=self.custom_logo)
        reference = int(baseline.text('layout_width'))
        area = self.target_geometry()
        room = max(120, area.width() - self.horizontal - 6)
        max_width = max(160, int(room * reference / self.width_pixels))
        self.composition = compose(self.index, content, self.logo, self.server_url,
                                   self.url_size, max_width, self.heading_color,self.heading_text,self.custom_logo)
        self.rescale()

    def rescale(self):
        reference = int(self.composition.text('layout_width') or self.composition.width())
        scale = self.width_pixels / reference
        from PySide6.QtCore import QSize
        image = self.composition.scaled(QSize(max(1, round(self.composition.width()*scale)),
                                              max(1, round(self.composition.height()*scale))),
                                        Qt.AspectRatioMode.KeepAspectRatio,
                                        Qt.TransformationMode.SmoothTransformation)
        if self.custom_logo:
            area = self.target_geometry()
            if image.width()>area.width() or image.height()>area.height():
                image = image.scaled(area.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
            self.content_scale = image.width()/self.composition.width()
            self.rendered = image
        else:
            self.content_scale = self.width_pixels/reference
            self.rendered = tight_image(image)
        self.configure_canvas()
        self.apply_placement()
        self.update()

    def configure_canvas(self):
        self.motion_margin = 18 if self.motion_frame is not None and self.animation_style == 'Slide + fade' else 0
        self.resize(self.rendered.width() + 2*self.motion_margin,
                    self.rendered.height() + 2*self.motion_margin)

    def apply_placement(self, area=None):
        area = area if area is not None else self.target_geometry()
        horizontal = min(self.horizontal, max(0, area.width() - self.rendered.width()))
        vertical = min(self.vertical, max(0, area.height() - self.rendered.height()))
        self.saved_art_rect = anchored_rect(area, self.rendered.size(), self.anchor, horizontal, vertical)
        self.bind_to_target_screen()
        self.move(self.saved_art_rect.x()-self.motion_margin, self.saved_art_rect.y()-self.motion_margin)

    def set_animation(self, frame):
        self.motion_frame = frame
        self._fade_factor = frame.heading if frame is not None else 1.0
        self.configure_canvas()
        self.apply_placement()
        self.update()

    def set_temporary_title(self, title):
        if title != self.temporary_title:
            self.temporary_title = title
            self.rebuild_content()

    def set_selected_opacity(self, percent):
        self.selected_opacity = max(0, min(100, percent)) / 100.0
        self.update()

    def get_fade_factor(self):
        return self._fade_factor

    def set_fade_factor(self, value):
        self._fade_factor = max(0.0, min(1.0, value))
        self.update()

    # Fade animations target this multiplier, never the saved opacity.
    fade_factor = Property(float, get_fade_factor, set_fade_factor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        frame = self.motion_frame
        if frame is None:
            painter.setOpacity(self.selected_opacity * self._fade_factor)
            painter.drawImage(0, 0, self.rendered)
            self._paint_url_pulse(painter, 0, 0, self._fade_factor)
            return
        margin = self.motion_margin
        if self.index == 0:
            painter.setOpacity(self.selected_opacity * frame.heading)
            painter.drawImage(QRectF(margin+frame.heading_offset[0], margin+frame.heading_offset[1],
                                     self.rendered.width(), self.rendered.height()), self.rendered)
            self._paint_url_pulse(
                painter,
                margin + frame.heading_offset[0],
                margin + frame.heading_offset[1],
                frame.heading,
            )
        else:
            reference = int(self.composition.text('layout_width'))
            split = max(1, round(int(self.composition.text('heading_height')) * self.content_scale))
            split = min(split, self.rendered.height())
            for top, height, alpha, offset in [(0,split,frame.heading,frame.heading_offset),
                    (split,self.rendered.height()-split,frame.body,frame.body_offset)]:
                if height <= 0:
                    continue
                painter.setOpacity(self.selected_opacity * alpha)
                painter.drawImage(QRectF(margin+offset[0],margin+top+offset[1],self.rendered.width(),height),
                                  self.rendered,QRectF(0,top,self.rendered.width(),height))

    def _paint_url_pulse(self, painter, origin_x, origin_y, base_alpha):
        """Ripple the URL band during credits hold; no-op when pulse is quiet."""
        pulse = float(getattr(self, 'url_pulse', 0.0) or 0.0)
        if self.index != 0 or pulse <= 0.01 or self.rendered is None or self.rendered.isNull():
            return
        try:
            top_ratio = float(self.composition.text('url_top_ratio') or '0.7')
            height_ratio = float(self.composition.text('url_height_ratio') or '0.25')
        except ValueError:
            top_ratio, height_ratio = 0.7, 0.25
        top = max(0, min(self.rendered.height() - 1, round(self.rendered.height() * top_ratio)))
        height = max(1, min(self.rendered.height() - top, round(self.rendered.height() * height_ratio)))
        scale = 1.0 + 0.12 * pulse
        band_w = self.rendered.width() * scale
        band_h = height * scale
        dest = QRectF(
            origin_x + (self.rendered.width() - band_w) / 2,
            origin_y + top - (band_h - height) / 2,
            band_w,
            band_h,
        )
        painter.setOpacity(min(1.0, self.selected_opacity * base_alpha * (0.55 + 0.45 * pulse)))
        painter.drawImage(dest, self.rendered, QRectF(0, top, self.rendered.width(), height))



def user_settings_path():
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)) / 'ScreenCue'
    folder.mkdir(parents=True, exist_ok=True)
    return folder / 'settings.ini'


def lineup_path_for_settings(settings_file: Path | str) -> Path:
    return Path(settings_file).with_name('lineup.json')


class Settings(QWidget):
    def __init__(self, app, settings_path=None):
        super().__init__()
        self.app = app
        settings_file = Path(settings_path) if settings_path is not None else user_settings_path()
        self.preferences = QSettings(str(settings_file), QSettings.Format.IniFormat)
        # Capture before any setValue - defaults would create the ini and fake a legacy profile.
        self._pending_first_run = needs_first_run(self.preferences, settings_file=settings_file)
        if self.preferences.contains('content/brand_preset'):
            self.brand_preset = normalize_brand_preset(
                self.preferences.value('content/brand_preset', DEFAULT_BRAND_PRESET)
            )
        elif self._pending_first_run:
            self.brand_preset = DEFAULT_BRAND_PRESET
        else:
            # Pre-public installs shipped lounge art as the silent default.
            self.brand_preset = BRAND_PRESET_INTROVRT
        self.image_store = ImageStore(Path(self.preferences.fileName()).parent)
        self.lineup_path = lineup_path_for_settings(self.preferences.fileName())
        self.lineup = TonightLineup.load(self.lineup_path)
        if not self.lineup.movies:
            legacy = str(self.preferences.value('content/movie', '') or '').strip()
            if legacy:
                self.lineup = TonightLineup.migrate_legacy_title(legacy)
                self.lineup.save(self.lineup_path)
        self.setObjectName('SettingsRoot')
        self.setWindowTitle('ScreenCue - Settings')
        self.setWindowIcon(app_icon())
        self.theme_preference = normalize_theme_preference(
            self.preferences.value('appearance/theme', THEME_SYSTEM)
        )
        apply_settings_theme(self, self.theme_preference)
        self.resize(980, min(760, app.primaryScreen().availableGeometry().height() - 40))
        self.timeline = Timeline()
        self.overlays = [Overlay('ScreenCue', DEFAULT_HOUSE_URL),
                         Overlay('UP NEXT', '')]
        self.overlay_screen_choice = str(
            self.preferences.value('appearance/overlay_screen', PRIMARY_CHOICE) or PRIMARY_CHOICE
        )
        for overlay in self.overlays:
            overlay.screen_provider = self._overlay_qscreen

        self.interval_inputs = []
        self.duration_inputs = []
        self.countdowns = []
        self.preview_buttons = []
        self.opacity_sliders = []
        self.opacity_labels = []
        self.anchor_inputs = []
        self.corner_checks = []
        self.placement_mode_inputs = []
        self.placement_policies = []
        self.horizontal_inputs = []
        self.vertical_inputs = []
        self.size_sliders = []
        self.size_labels = []
        self.url_size_sliders = []
        self.url_size_labels = []
        self.animation_inputs = []
        self.image_thumbnails = []
        self.image_labels = []
        self.image_choices = []
        self.placement_previews = []

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.nav = QListWidget()
        self.nav.setObjectName('SettingsNav')
        self.nav.setFixedWidth(168)
        for label in ('Tonight', 'Logo', 'Announcement', 'Config', 'About'):
            QListWidgetItem(label, self.nav)
        self.nav.setCurrentRow(0)
        root.addWidget(self.nav)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        root.addLayout(right, stretch=1)

        self.status_strip = QFrame()
        self.status_strip.setObjectName('StatusStrip')
        strip = QHBoxLayout(self.status_strip)
        strip.setContentsMargins(16, 10, 16, 10)
        for index in range(2):
            countdown = QLabel()
            countdown.setObjectName('StatusCountdown')
            self.countdowns.append(countdown)
            strip.addWidget(countdown, stretch=1)
        hide = QPushButton('Hide All')
        hide.clicked.connect(self.hide_overlays)
        strip.addWidget(hide)
        self.theme_toggle = QPushButton()
        self.theme_toggle.setObjectName('ThemeToggle')
        self.theme_toggle.setToolTip('Appearance: System follows Windows light/dark. Click to cycle System / Light / Dark.')
        self.theme_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_toggle.setFlat(True)
        self.theme_toggle.clicked.connect(self.cycle_theme)
        self._refresh_theme_toggle_label()
        strip.addWidget(self.theme_toggle)
        right.addWidget(self.status_strip)
        try:
            QGuiApplication.styleHints().colorSchemeChanged.connect(self._on_system_color_scheme_changed)
        except Exception:
            pass

        self.pages = QStackedWidget()
        right.addWidget(self.pages, stretch=1)
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.tonight_page = QWidget()
        self.tonight_page.setObjectName('TonightPage')
        self.tonight_page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        tonight_outer = QHBoxLayout(self.tonight_page)
        tonight_outer.setContentsMargins(16, 16, 16, 16)
        tonight_outer.setSpacing(16)

        self.tonight_preview = PlacementPreview()
        # Preview is the minority column so right-hand controls stay wider / less scrolled.
        tonight_outer.addWidget(self.tonight_preview, stretch=2)

        tonight_scroll = QScrollArea()
        tonight_scroll.setWidgetResizable(True)
        tonight_scroll.setFrameShape(QFrame.Shape.NoFrame)
        tonight_scroll.setStyleSheet('QScrollArea { background: transparent; border: none; }')
        tonight_host = QWidget()
        tonight_host.setObjectName('ControlsHost')
        tonight_host.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        tonight = QVBoxLayout(tonight_host)
        tonight.setSpacing(10)
        tonight_scroll.setWidget(tonight_host)
        tonight_outer.addWidget(tonight_scroll, stretch=3)

        title = QLabel('Tonight')
        title.setObjectName('SectionTitle')
        tonight.addWidget(title)
        muted = QLabel('House view. Closing this window keeps ScreenCue in the tray.')
        muted.setObjectName('Muted')
        muted.setWordWrap(True)
        tonight.addWidget(muted)

        tonight.addWidget(self._subsection_label('House'))
        house = QFormLayout()
        saved_url = str(self.preferences.value('content/url', DEFAULT_HOUSE_URL) or '')
        if saved_url == 'example.com':
            saved_url = DEFAULT_HOUSE_URL
        self.url_input = QLineEdit(saved_url)
        self.url_input.setPlaceholderText(DEFAULT_HOUSE_URL_PLACEHOLDER)
        house.addRow('Logo URL', self.url_input)
        self.brand_preset_input = QComboBox()
        self.brand_preset_input.addItem('ScreenCue default', DEFAULT_BRAND_PRESET)
        self.brand_preset_input.addItem('introVRt Lounge preset', BRAND_PRESET_INTROVRT)
        preset_index = self.brand_preset_input.findData(self.brand_preset)
        self.brand_preset_input.setCurrentIndex(max(0, preset_index))
        self.brand_preset_input.currentIndexChanged.connect(self._change_brand_preset)
        house.addRow('Brand', self.brand_preset_input)
        self.overlay_screen_input = QComboBox()
        self.overlay_screen_input.setAccessibleName('Overlay screen')
        self.overlay_screen_input.setToolTip(
            'Which monitor the house logo and announcement sit on. Windows primary follows the OS. '
            'A named display stays put if Windows or Bigscreen reshuffles primary.'
        )
        self._fill_overlay_screen_combo()
        self.overlay_screen_input.currentIndexChanged.connect(self._change_overlay_screen)
        house.addRow('Overlay screen', self.overlay_screen_input)
        tonight.addLayout(house)

        tonight.addWidget(self._subsection_label('Lineup'))
        self.lineup_widget = TonightLineupWidget(
            api_key_provider=self.tmdb_api_key,
            plex_config_provider=self.plex_config,
        )
        self.lineup_widget.set_lineup(self.lineup)
        self.lineup_widget.changed.connect(self.update_content)
        tonight.addWidget(self.lineup_widget)
        self.logo_count_label = QLabel('')
        self.logo_count_label.setObjectName('Muted')
        self.logo_count_label.setWordWrap(True)
        tonight.addWidget(self.logo_count_label)

        tonight.addWidget(self._subsection_label('Announcement'))
        announce = QFormLayout()
        self.heading_input = QLineEdit(str(self.preferences.value('content/heading', self.lineup.heading or 'UP NEXT')))
        self.heading_input.setPlaceholderText('UP NEXT')
        announce.addRow('Heading', self.heading_input)
        self.announce_before_end = QSpinBox()
        self.announce_before_end.setRange(0, 180)
        self.announce_before_end.setSuffix(' min')
        self.announce_before_end.setSpecialValueText('Off (use intervals)')
        self.announce_before_end.setValue(int(self.lineup.announce_before_end_minutes or 0))
        self.announce_before_end.setToolTip(
            'When Start is pressed, fire the announcement once this many minutes before the first film runtime ends. 0 keeps the regular announcement interval.'
        )
        self.announce_before_end.valueChanged.connect(self._change_announce_before_end)
        announce.addRow('Minutes before first film ends', self.announce_before_end)
        tonight.addLayout(announce)
        announce_hint = QLabel(
            'One-shot on Start. Off keeps the regular Logo/Announcement interval.'
        )
        announce_hint.setObjectName('Muted')
        announce_hint.setWordWrap(True)
        tonight.addWidget(announce_hint)

        self.up_next_color_button = QPushButton()
        self.up_next_color_button.setAccessibleName('Announcement heading accent color')
        self.up_next_color_button.clicked.connect(self.pick_up_next_color)
        tonight.addWidget(self.up_next_color_button)
        saved_color = QColor(str(self.preferences.value('appearance/up_next_color', '#65e5ff')))
        self.set_up_next_color(saved_color if saved_color.isValid() else QColor('#65e5ff'))

        self.enable_up_next = QCheckBox('Enable announcements')
        self.enable_up_next.setChecked(str(self.preferences.value('schedule/up_next_enabled', 'true')).lower() in ('true', '1'))
        self.timeline.set_up_next_enabled(self.enable_up_next.isChecked())
        self.enable_up_next.toggled.connect(self.change_up_next_enabled)
        tonight.addWidget(self.enable_up_next)

        self.plex_start_enabled = QCheckBox('Start house clock when Plex movie plays')
        self.plex_start_enabled.setToolTip(
            'Opt-in fallback when the playing movie is not on Tonight\'s lineup. '
            'If a lineup film is playing in Plex, ScreenCue follows that film fully '
            '(elapsed, pause, UP NEXT, credits) without this checkbox. Not Bigscreen.'
        )
        self.plex_start_enabled.setChecked(
            str(self.preferences.value('integrations/plex_start_enabled', 'false')).lower() in ('true', '1')
        )
        self.plex_start_enabled.toggled.connect(self._change_plex_start_enabled)
        tonight.addWidget(self.plex_start_enabled)
        self.plex_credits_logo_enabled = QCheckBox('Show logo during Plex end credits')
        self.plex_credits_logo_enabled.setToolTip(
            'When Plex has end-credit markers for the playing movie, hold the house logo '
            'for that titles window and pulse the house URL every 30s. Quiet during the film body.'
        )
        self.plex_credits_logo_enabled.setChecked(
            str(self.preferences.value('integrations/plex_credits_logo_enabled', 'true')).lower()
            in ('true', '1')
        )
        self.plex_credits_logo_enabled.toggled.connect(self._change_plex_credits_logo_enabled)
        tonight.addWidget(self.plex_credits_logo_enabled)

        tonight.addWidget(self._subsection_label('Run'))
        self.house_status_banner = QLabel()
        self.house_status_banner.setObjectName('HouseStatusBanner')
        self.house_status_banner.setWordWrap(True)
        self.house_status_banner.setAccessibleName('House clock status')
        tonight.addWidget(self.house_status_banner)
        self.test_both_button = QPushButton('Test both overlays')
        self.test_both_button.setObjectName('PrimaryButton')
        self.test_both_button.setToolTip('Animated logo, 3-second hold, exit; 1-second gap; animated announcement, 3-second hold, exit. Timers are unchanged.')
        self.test_both_button.clicked.connect(self.test_both)
        tonight.addWidget(self.test_both_button)

        transport = QHBoxLayout()
        self.start_button = QPushButton('Start')
        self.start_button.setObjectName('PrimaryButton')
        self.pause_button = QPushButton('Pause')
        self.reset_button = QPushButton('Reset')
        self.start_button.clicked.connect(self.start_timers)
        self.pause_button.clicked.connect(self.pause_timers)
        self.reset_button.clicked.connect(self.reset_timers)
        for button in (self.start_button, self.pause_button, self.reset_button):
            transport.addWidget(button)
        tonight.addLayout(transport)
        tip = QLabel('Start begins the house clock. Pause holds popups. Reset stops. Quit from the tray.')
        tip.setObjectName('Muted')
        tip.setWordWrap(True)
        tonight.addWidget(tip)
        self.status = tip
        tonight.addStretch(1)
        self.pages.addWidget(self.tonight_page)

        self.url_input.textChanged.connect(self.update_content)
        self.heading_input.textChanged.connect(self.update_content)

        self.overlay_pages = []
        for index, overlay in enumerate(self.overlays):
            page = self._build_overlay_page(index, overlay)
            self.overlay_pages.append(page)
            self.pages.addWidget(page)

        self.pages.addWidget(self._build_config_page())

        about_host = QWidget()
        about_host.setObjectName('AboutHost')
        about_host.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        about_layout = QVBoxLayout(about_host)
        about_layout.setContentsMargins(0, 0, 0, 0)
        embedded = AboutDialog(about_host, embedded=True, brand_preset=self.brand_preset)
        embedded.setWindowFlags(Qt.WindowType.Widget)
        about_layout.addWidget(embedded)
        self.pages.addWidget(about_host)

        self.update_content()
        self._sync_announce_before_end()
        for index in range(2):
            self.load_overlay_image(index)
            self.change_placement(index)
            self.refresh_placement_preview(index)
        self.refresh_tonight_preview()

        self.lineup_api = None
        self._restart_lineup_api()

        # Custom pixmap icon (not live SystemIcons) - Windows blanks SystemIcons when assigned raw.
        self.tray = QSystemTrayIcon(app_icon(), self)
        self._tray_click_timer = QTimer(self)
        self._manual_pause_override = False
        self._plex_drive_film_index = None
        self._tray_click_timer.setSingleShot(True)
        self._tray_click_timer.setInterval(280)
        self._tray_click_timer.timeout.connect(self.tray_start_house_clock)
        menu = QMenu(self)
        menu.addAction('Settings', self.open_settings)
        menu.addSeparator()
        self.tray_pause_action = QAction('Pause', self)
        self.tray_pause_action.triggered.connect(self.pause_timers)
        menu.addAction(self.tray_pause_action)
        self.tray_stop_action = QAction('Stop', self)
        self.tray_stop_action.triggered.connect(self.tray_stop_house_clock)
        menu.addAction(self.tray_stop_action)
        menu.addAction('Hide All', self.hide_overlays)
        menu.addSeparator()
        self.plex_tray_action = QAction('Start when Plex plays', self)
        self.plex_tray_action.setCheckable(True)
        self.plex_tray_action.setChecked(self._plex_start_is_enabled())
        self.plex_tray_action.toggled.connect(self._tray_plex_start_toggled)
        menu.addAction(self.plex_tray_action)
        menu.addSeparator()
        menu.addAction('Check for updates…', self.check_for_updates_interactive)
        menu.addAction("What's New…", self.show_whats_new)
        menu.addAction('About…', self.show_about)
        menu.addSeparator()
        menu.addAction('Quit', app.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_activated)
        self.tray.show()
        self._refresh_plex_tray_action()
        self._refresh_house_status()
        app.aboutToQuit.connect(self.cleanup)
        QTimer.singleShot(2500, self.check_for_updates_quiet)
        self.tick_timer = QTimer(self)
        self.tick_timer.setInterval(16)
        self.tick_timer.timeout.connect(self.tick)
        self.timeline.advance(time.monotonic())
        self.tick_timer.start()
        self._plex_known_sessions: set[str] = set()
        self._plex_marker_cache: dict[str, list] = {}
        self._plex_credits_logo_hold = False
        self.plex_poll_timer = QTimer(self)
        self.plex_poll_timer.setInterval(5000)
        self.plex_poll_timer.timeout.connect(self._poll_plex)
        self._arm_plex_session_baseline()
        self._sync_plex_poll_timer()
        self.refresh_timer_labels()
        self._watch_overlay_screens()

    def tmdb_api_key(self) -> str:
        return str(self.preferences.value('integrations/tmdb_api_key', '') or '')

    def plex_base_url(self) -> str:
        return str(self.preferences.value('integrations/plex_base_url', '') or '')

    def plex_token(self) -> str:
        return str(self.preferences.value('integrations/plex_token', '') or '')

    def plex_config(self) -> tuple[str, str]:
        return self.plex_base_url(), self.plex_token()

    def _build_config_page(self):
        page = QWidget()
        page.setObjectName('ConfigPage')
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        title = QLabel('Config')
        title.setObjectName('SectionTitle')
        layout.addWidget(title)
        muted = QLabel('Integrations stay on this machine under LocalAppData. Keys are never committed.')
        muted.setObjectName('Muted')
        muted.setWordWrap(True)
        layout.addWidget(muted)

        layout.addWidget(self._subsection_label('TMDB'))
        form = QFormLayout()
        self.tmdb_key_input = QLineEdit(self.tmdb_api_key())
        self.tmdb_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.tmdb_key_input.setPlaceholderText('TMDB v3 API key')
        self.tmdb_key_input.setAccessibleName('TMDB API key')
        self.tmdb_key_input.editingFinished.connect(self._save_tmdb_key)
        form.addRow('API key', self.tmdb_key_input)
        layout.addLayout(form)

        layout.addWidget(self._subsection_label('Plex (optional)'))
        plex_form = QFormLayout()
        self.plex_url_input = QLineEdit(self.plex_base_url())
        self.plex_url_input.setPlaceholderText('http://192.168.x.x:32400')
        self.plex_url_input.setAccessibleName('Plex server URL')
        self.plex_url_input.editingFinished.connect(self._save_plex_settings)
        plex_form.addRow('Server URL', self.plex_url_input)
        self.plex_token_input = QLineEdit(self.plex_token())
        self.plex_token_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.plex_token_input.setPlaceholderText('X-Plex-Token')
        self.plex_token_input.setAccessibleName('Plex token')
        self.plex_token_input.editingFinished.connect(self._save_plex_settings)
        plex_form.addRow('Token', self.plex_token_input)
        layout.addLayout(plex_form)
        plex_row = QHBoxLayout()
        self.plex_test_button = QPushButton('Test Plex')
        self.plex_test_button.setToolTip('Ping /identity on the configured server')
        self.plex_test_button.clicked.connect(self._test_plex)
        plex_row.addWidget(self.plex_test_button)
        self.plex_status_label = QLabel('')
        self.plex_status_label.setObjectName('Muted')
        plex_row.addWidget(self.plex_status_label, stretch=1)
        layout.addLayout(plex_row)
        plex_hint = QLabel(
            'URL must reach PMS from this PC (LAN IP or Tailscale MagicDNS/100.x). '
            'PMS must accept that interface - prefer an address you can open in a browser from here.'
        )
        plex_hint.setObjectName('Muted')
        plex_hint.setWordWrap(True)
        layout.addWidget(plex_hint)

        layout.addWidget(self._subsection_label('Lineup API'))
        api_form = QFormLayout()
        self.api_enabled = QCheckBox('Enable local lineup API (no auth)')
        self.api_enabled.setChecked(
            str(self.preferences.value('api/lineup_enabled', 'true')).lower() in ('true', '1')
        )
        self.api_enabled.toggled.connect(self._save_lineup_api_settings)
        api_form.addRow(self.api_enabled)
        self.api_host_input = QLineEdit(str(self.preferences.value('api/lineup_host', '127.0.0.1') or '127.0.0.1'))
        self.api_host_input.setAccessibleName('Lineup API host')
        self.api_host_input.setToolTip(
            '127.0.0.1 = this PC only. Use 0.0.0.0 (or a Tailscale/LAN IP) so the Plex server can POST webhooks.'
        )
        self.api_host_input.editingFinished.connect(self._save_lineup_api_settings)
        api_form.addRow('API host', self.api_host_input)
        self.api_port_input = QSpinBox()
        self.api_port_input.setRange(1, 65535)
        self.api_port_input.setValue(self.read_int('api/lineup_port', 8765, 1, 65535))
        self.api_port_input.setAccessibleName('Lineup API port')
        self.api_port_input.valueChanged.connect(lambda _v: self._save_lineup_api_settings())
        api_form.addRow('API port', self.api_port_input)
        layout.addLayout(api_form)
        tip = QLabel(
            'TMDB: themoviedb.org → Settings → API. Tonight → TMDB fills catalogue runtime.\n'
            'Plex: optional. Tonight → Plex search / Plex now. Tonight checkbox can Start the house clock '
            'from a new Plex movie play (poll) or webhook POST /v1/plex/webhook (Plex Pass). Not Bigscreen.\n'
            'Lineup API: GET/PUT /v1/lineup, GET /v1/health, POST /v1/plex/webhook. '
            'Webhook needs a host the Plex machine can reach (not 127.0.0.1 only).'
        )
        tip.setObjectName('Muted')
        tip.setWordWrap(True)
        layout.addWidget(tip)
        self.api_status_label = QLabel('')
        self.api_status_label.setObjectName('Muted')
        layout.addWidget(self.api_status_label)
        layout.addStretch(1)
        return page

    def _save_tmdb_key(self):
        self.preferences.setValue('integrations/tmdb_api_key', self.tmdb_key_input.text().strip())
        self.preferences.sync()

    def _save_plex_settings(self):
        self.preferences.setValue('integrations/plex_base_url', self.plex_url_input.text().strip())
        self.preferences.setValue('integrations/plex_token', self.plex_token_input.text().strip())
        self.preferences.sync()
        self._plex_marker_cache = {}
        self._arm_plex_session_baseline()
        self._sync_plex_poll_timer()
        self._refresh_plex_tray_action()

    def _test_plex(self):
        from . import plex

        self._save_plex_settings()
        base, token = self.plex_config()
        if not plex.configured(base, token):
            self.plex_status_label.setText('Add a server URL and token first.')
            return
        try:
            name = plex.ping(base, token)
        except plex.PlexError as err:
            self.plex_status_label.setText(str(err))
            return
        self.plex_status_label.setText(f'Connected: {name}')

    def _change_plex_start_enabled(self, enabled: bool):
        self.preferences.setValue('integrations/plex_start_enabled', bool(enabled))
        self.preferences.sync()
        self._arm_plex_session_baseline()
        self._sync_plex_poll_timer()
        if hasattr(self, 'plex_tray_action'):
            blocked = self.plex_tray_action.blockSignals(True)
            self.plex_tray_action.setChecked(bool(enabled))
            self.plex_tray_action.blockSignals(blocked)
        self._refresh_plex_tray_action()

    def _change_plex_credits_logo_enabled(self, enabled: bool):
        self.preferences.setValue('integrations/plex_credits_logo_enabled', bool(enabled))
        self.preferences.sync()
        if not enabled:
            self._apply_plex_credits_logo(False)
        self._sync_plex_poll_timer()

    def _plex_start_is_enabled(self) -> bool:
        if hasattr(self, 'plex_start_enabled'):
            return self.plex_start_enabled.isChecked()
        return str(self.preferences.value('integrations/plex_start_enabled', 'false')).lower() in ('true', '1')

    def _plex_credits_logo_is_enabled(self) -> bool:
        if hasattr(self, 'plex_credits_logo_enabled'):
            return self.plex_credits_logo_enabled.isChecked()
        return str(
            self.preferences.value('integrations/plex_credits_logo_enabled', 'true')
        ).lower() in ('true', '1')

    def _plex_is_configured(self) -> bool:
        from . import plex

        base, token = self.plex_config()
        return plex.configured(base, token)

    def _refresh_plex_tray_action(self) -> None:
        if not hasattr(self, 'plex_tray_action'):
            return
        configured = self._plex_is_configured()
        self.plex_tray_action.setVisible(configured)
        self.plex_tray_action.setEnabled(configured)
        if configured:
            blocked = self.plex_tray_action.blockSignals(True)
            self.plex_tray_action.setChecked(self._plex_start_is_enabled())
            self.plex_tray_action.blockSignals(blocked)

    def _tray_plex_start_toggled(self, enabled: bool) -> None:
        if hasattr(self, 'plex_start_enabled'):
            blocked = self.plex_start_enabled.blockSignals(True)
            self.plex_start_enabled.setChecked(bool(enabled))
            self.plex_start_enabled.blockSignals(blocked)
        self._change_plex_start_enabled(enabled)

    def _arm_plex_session_baseline(self):
        """Snapshot current sessions so an already-playing movie does not Start immediately."""
        from . import plex

        self._plex_known_sessions = set()
        base, token = self.plex_config()
        if not plex.configured(base, token):
            return
        try:
            rows = plex.active_movie_sessions(base, token)
        except plex.PlexError:
            return
        self._plex_known_sessions = {row['session_key'] for row in rows}

    def _sync_plex_poll_timer(self):
        if not hasattr(self, 'plex_poll_timer'):
            return
        # Poll whenever Plex is configured: lineup match can fully drive the house clock.
        want = self._plex_is_configured()
        if want:
            self.plex_poll_timer.start()
        else:
            self.plex_poll_timer.stop()
            self._apply_plex_credits_logo(False)
            self._plex_drive_film_index = None
            self._plex_drive_rating_key = None

    def _poll_plex(self):
        from . import plex

        start_on = self._plex_start_is_enabled()
        credits_on = self._plex_credits_logo_is_enabled()
        base, token = self.plex_config()
        if not plex.configured(base, token):
            self._apply_plex_credits_logo(False)
            return
        try:
            rows = plex.active_movie_sessions(base, token)
        except plex.PlexError:
            return
        driven = self._apply_plex_lineup_drive(rows)
        if not driven:
            if start_on and self.timeline.state == 'stopped':
                known = getattr(self, '_plex_known_sessions', set())
                current = {row['session_key'] for row in rows}
                newcomers = current - known
                self._plex_known_sessions = current
                if newcomers:
                    self._start_from_plex(reason='Plex session')
            elif start_on:
                self._plex_known_sessions = {row['session_key'] for row in rows}
            if credits_on:
                self._update_plex_credits_logo(base, token, rows)
            else:
                self._apply_plex_credits_logo(False)
        elif credits_on:
            # Credits only for the matched lineup film when Plex is driving.
            matched_key = getattr(self, '_plex_drive_rating_key', None)
            matched_rows = [
                row for row in rows if matched_key and str(row.get('rating_key')) == str(matched_key)
            ]
            self._update_plex_credits_logo(base, token, matched_rows or [])
        else:
            self._apply_plex_credits_logo(False)

    def _apply_plex_lineup_drive(self, rows: list) -> bool:
        """When a lineup film is in Plex, Plex drives elapsed/pause/UP NEXT fully."""
        movies = list(getattr(self.lineup, 'movies', []) or [])
        if not movies:
            self._plex_drive_film_index = None
            self._plex_drive_rating_key = None
            return False
        decision = apply_drive_to_state(
            movies,
            rows,
            clock_state=self.timeline.state,
            manual_pause_override=bool(getattr(self, '_manual_pause_override', False)),
        )
        if decision is None:
            self._plex_drive_film_index = None
            self._plex_drive_rating_key = None
            return False
        previous_index = getattr(self, '_plex_drive_film_index', None)
        self._plex_drive_film_index = decision.film_index
        self._plex_drive_rating_key = decision.rating_key
        if decision.should_autostart:
            self._start_from_plex(reason='Plex lineup')
        # Sync clock to playback position.
        self.timeline.elapsed = float(decision.elapsed_seconds)
        # Refresh deadlines relative to new elapsed so intervals stay sane.
        for index, interval in enumerate(self.timeline.intervals):
            if interval > 0:
                # Next due is the next multiple of interval after elapsed.
                steps = int(self.timeline.elapsed // interval) + 1
                self.timeline.deadlines[index] = steps * interval
        if decision.announcement_title:
            self.timeline.movie_title = decision.announcement_title
            self.overlays[1].subtitle = decision.announcement_title
            self.overlays[1].rebuild_content()
        film = movies[decision.film_index]
        if previous_index != decision.film_index or decision.should_autostart:
            before = None
            if hasattr(self, 'announce_before_end'):
                before = int(self.announce_before_end.value())
            else:
                before = self.lineup.announce_before_end_minutes
            self.timeline.configure_announce_before_end(film.runtime_minutes, before)
        # Apply pause/running unless stopped mid-transition.
        if self.timeline.state != 'stopped':
            if decision.desired_state == 'paused' and self.timeline.state == 'running':
                self.timeline.state = 'paused'
            elif (
                decision.desired_state == 'running'
                and self.timeline.state == 'paused'
                and not getattr(self, '_manual_pause_override', False)
            ):
                self.timeline.state = 'running'
        self._plex_known_sessions = {row['session_key'] for row in rows}
        self.refresh_timer_labels()
        return True

    def _markers_for_rating_key(self, base: str, token: str, rating_key: str):
        from . import plex

        cache = getattr(self, '_plex_marker_cache', None)
        if cache is None:
            self._plex_marker_cache = {}
            cache = self._plex_marker_cache
        if rating_key in cache:
            return cache[rating_key]
        try:
            markers = plex.credits_markers(base, token, rating_key)
        except plex.PlexError:
            markers = []
        cache[rating_key] = markers
        return markers

    def _update_plex_credits_logo(self, base: str, token: str, rows: list):
        from . import plex

        in_credits = False
        for row in rows:
            rating_key = row.get('rating_key')
            view_offset = row.get('view_offset_ms')
            if not rating_key or view_offset is None:
                continue
            markers = self._markers_for_rating_key(base, token, str(rating_key))
            if plex.view_offset_in_end_credits(
                view_offset, markers, duration_ms=row.get('duration_ms')
            ):
                in_credits = True
                break
        self._apply_plex_credits_logo(in_credits)

    def _apply_plex_credits_logo(self, want: bool):
        """Hold house logo (overlay 0) while Plex reports end credits."""
        holding = bool(getattr(self, '_plex_credits_logo_hold', False))
        if want:
            if not holding:
                self._plex_credits_hold_started = time.monotonic()
            self._plex_credits_logo_hold = True
            active = self.timeline.active
            hold_seconds = max(float(self.timeline.durations[0]), 60.0)
            if active and active.index == 0 and not active.preview:
                active.duration = max(active.duration, active.age + 30.0)
            else:
                self.timeline.active = Appearance(0, hold_seconds)
            return
        if holding:
            self._plex_credits_logo_hold = False
            self._plex_credits_hold_started = None
            if self.overlays:
                self.overlays[0].url_pulse = 0.0
            active = self.timeline.active
            if active and active.index == 0 and not active.preview:
                self.timeline.active = None

    def _handle_plex_webhook(self, payload: dict):
        from . import plex

        if not self._plex_start_is_enabled():
            return
        if not plex.webhook_requests_start(payload):
            return
        # HTTP thread → UI thread
        QTimer.singleShot(0, lambda: self._start_from_plex(reason='Plex webhook'))

    def _start_from_plex(self, reason: str = 'Plex'):
        if self.timeline.state != 'stopped':
            return
        self.start_timers()
        if hasattr(self, 'status'):
            self.status.setText(f'{reason}: house clock started. Reset stops it.')

    def _save_lineup_api_settings(self, *_args):
        self.preferences.setValue('api/lineup_enabled', self.api_enabled.isChecked())
        self.preferences.setValue('api/lineup_host', self.api_host_input.text().strip() or '127.0.0.1')
        self.preferences.setValue('api/lineup_port', self.api_port_input.value())
        self.preferences.sync()
        self._restart_lineup_api()

    def _apply_lineup_from_api(self, night: TonightLineup):
        self.lineup = night
        self.lineup_widget.set_lineup(night)
        if hasattr(self, 'heading_input') and night.heading:
            self.heading_input.setText(night.heading)
        if hasattr(self, 'announce_before_end'):
            self.announce_before_end.setValue(int(night.announce_before_end_minutes or 0))
        self.update_content()

    def _restart_lineup_api(self):
        if getattr(self, 'lineup_api', None) is not None:
            try:
                self.lineup_api.stop()
            except Exception:
                pass
            self.lineup_api = None
        enabled = True
        host = '127.0.0.1'
        port = 8765
        if hasattr(self, 'api_enabled'):
            enabled = self.api_enabled.isChecked()
            host = self.api_host_input.text().strip() or '127.0.0.1'
            port = self.api_port_input.value()
        else:
            enabled = str(self.preferences.value('api/lineup_enabled', 'true')).lower() in ('true', '1')
            host = str(self.preferences.value('api/lineup_host', '127.0.0.1') or '127.0.0.1')
            port = self.read_int('api/lineup_port', 8765, 1, 65535)
        if not enabled:
            if hasattr(self, 'api_status_label'):
                self.api_status_label.setText('Lineup API stopped.')
            return
        try:
            self.lineup_api = LineupApiServer(
                get_lineup=lambda: self.lineup_widget.lineup() if hasattr(self, 'lineup_widget') else self.lineup,
                set_lineup=self._apply_lineup_from_api,
                host=host,
                port=port,
                on_plex_webhook=self._handle_plex_webhook,
            )
            self.lineup_api.start()
            if hasattr(self, 'api_status_label'):
                webhook = f'{self.lineup_api.base_url}/v1/plex/webhook'
                self.api_status_label.setText(f'Listening on {self.lineup_api.base_url} · webhook {webhook}')
        except OSError as err:
            self.lineup_api = None
            if hasattr(self, 'api_status_label'):
                self.api_status_label.setText(f'API failed to bind: {err}')

    def _change_announce_before_end(self, value: int):
        self.lineup.announce_before_end_minutes = value or None
        self.lineup.save(self.lineup_path)
        self._sync_announce_before_end()

    def _sync_announce_before_end(self):
        before = self.lineup.announce_before_end_minutes
        self.timeline.configure_announce_before_end(
            self.lineup.first_runtime_minutes(),
            before if before else None,
        )

    def _subsection_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName('SubsectionTitle')
        return label

    def _build_overlay_page(self, index, overlay):
        name = ('Logo + URL', 'Announcement')[index]
        page = QWidget()
        page.setObjectName('OverlayPage')
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QHBoxLayout(page)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.setSpacing(16)

        preview = PlacementPreview()
        self.placement_previews.append(preview)
        outer.addWidget(preview, stretch=2)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet('QScrollArea { background: #1a1d24; border: none; }')
        controls_host = QWidget()
        controls_host.setObjectName('ControlsHost')
        controls_host.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(controls_host)
        layout.setSpacing(10)
        scroll.setWidget(controls_host)
        outer.addWidget(scroll, stretch=3)

        heading = QLabel(name)
        heading.setObjectName('SectionTitle')
        layout.addWidget(heading)

        # --- Artwork ---
        layout.addWidget(self._subsection_label('Artwork'))
        image_row = QHBoxLayout()
        thumbnail = QLabel()
        thumbnail.setFixedSize(86, 64)
        thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumbnail.setAccessibleName(f'Overlay {index + 1} image thumbnail')
        image_row.addWidget(thumbnail)
        image_info = QVBoxLayout()
        image_label = QLabel()
        image_label.setObjectName('Muted')
        image_label.setWordWrap(True)
        image_info.addWidget(image_label)
        image_buttons = QHBoxLayout()
        choose = QPushButton('Choose image')
        choose.setToolTip('PNG, JPEG, or WebP. Artwork is copied locally and kept unchanged; transparency is preserved where present.')
        restore = QPushButton('Restore default')
        choose.clicked.connect(lambda checked=False, i=index: self.choose_image(i))
        restore.clicked.connect(lambda checked=False, i=index: self.set_image_choice(i, ''))
        image_buttons.addWidget(choose)
        image_buttons.addWidget(restore)
        if index == 0:
            share = QPushButton('Use for both overlays')
            share.setToolTip('Apply this artwork to both overlays; keep sizes, positions, and opacity independent.')
            share.clicked.connect(lambda checked=False, i=index: self.use_image_for_both(i))
            image_buttons.addWidget(share)
        image_info.addLayout(image_buttons)
        image_row.addLayout(image_info)
        layout.addLayout(image_row)
        self.image_thumbnails.append(thumbnail)
        self.image_labels.append(image_label)
        self.image_choices.append(str(self.preferences.value(f'overlay{index + 1}/image', '')))

        # --- Timing ---
        layout.addWidget(self._subsection_label('Timing'))
        timing = QFormLayout()
        saved_interval = self.read_int(f'overlay{index + 1}/interval_minutes', (15, 45)[index], 1, 24 * 60)
        saved_duration = self.read_int(f'overlay{index + 1}/duration_seconds', (15, 20)[index], 1, 59 * 60 + 59)
        interval = make_hm_edit(saved_interval)
        interval.setAccessibleName(f'{name} interval')
        duration = make_ms_edit(saved_duration)
        duration.setAccessibleName(f'{name} display duration')
        timing.addRow('Interval', interval)
        timing.addRow('On screen', duration)
        layout.addLayout(timing)
        self.interval_inputs.append(interval)
        self.duration_inputs.append(duration)
        self.change_interval(index, saved_interval)
        self.change_duration(index, saved_duration)
        interval.timeChanged.connect(lambda _time, i=index: self.change_interval(i, qtime_to_minutes(_time) or 1))
        duration.timeChanged.connect(lambda _time, i=index: self.change_duration(i, qtime_to_seconds(_time)))

        button = QPushButton(f'Preview {name}')
        self.preview_buttons.append(button)
        button.clicked.connect(lambda checked=False, i=index: self.preview(i))
        layout.addWidget(button)

        # --- Appearance ---
        layout.addWidget(self._subsection_label('Appearance'))
        label = QLabel()
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, 100)
        slider.setAccessibleName(f'Overlay {index + 1} opacity')
        slider.setToolTip('0% invisible - 100% fully opaque')
        label.setBuddy(slider)
        row = QHBoxLayout()
        row.addWidget(label)
        row.addWidget(slider)
        layout.addLayout(row)
        self.opacity_sliders.append(slider)
        self.opacity_labels.append(label)
        slider.valueChanged.connect(lambda value, i=index: self.change_opacity(i, value))
        try:
            value = int(self.preferences.value(f'overlay{index + 1}/opacity', 100))
        except (TypeError, ValueError):
            value = 100
        slider.setValue(max(0, min(100, value)))
        self.change_opacity(index, slider.value())

        size_label = QLabel()
        size_slider = QSlider(Qt.Orientation.Horizontal)
        size_slider.setRange(60, 1000)
        size_slider.setAccessibleName(f'{name} overall size')
        size_slider.setToolTip('Sets the main logo/title width. Enlarged URLs can extend beyond this width without shrinking the logo.')
        size_slider.setValue(self.read_int(f'overlay{index + 1}/width', (220, 240)[index], 60, 1000))
        size_row = QHBoxLayout()
        size_row.addWidget(size_label)
        size_row.addWidget(size_slider)
        layout.addLayout(size_row)
        self.size_sliders.append(size_slider)
        self.size_labels.append(size_label)
        size_slider.valueChanged.connect(lambda value, i=index: self.change_placement(i))

        url_label = QLabel()
        url_slider = QSlider(Qt.Orientation.Horizontal)
        url_slider.setRange(40, 300)
        url_slider.setAccessibleName(f'Overlay {index + 1} URL size')
        url_slider.setValue(self.read_int(f'overlay{index + 1}/url_size', 100, 40, 300))
        url_slider.setToolTip('Scale only the URL and Discord icon; the logo and title sizes stay unchanged.')
        url_row = QHBoxLayout()
        url_row.addWidget(url_label)
        url_row.addWidget(url_slider)
        layout.addLayout(url_row)
        self.url_size_sliders.append(url_slider)
        self.url_size_labels.append(url_label)
        url_slider.valueChanged.connect(lambda value, i=index: self.change_url_size(i, value))
        self.change_url_size(index, url_slider.value())

        # --- Corners (visual screen map) + Placement mode ---
        layout.addWidget(self._subsection_label('Corners'))
        policy = self._load_placement_policy(index, overlay.anchor)
        self.placement_policies.append(policy)
        corner_map = CornerMap(accessible_prefix=name)
        corner_map.set_corners(policy.corners)
        corner_map.changed.connect(lambda i=index: self._change_placement_policy(i))
        self.corner_checks.append(corner_map.buttons)
        layout.addWidget(corner_map, alignment=Qt.AlignmentFlag.AlignLeft)

        mode_form = QFormLayout()
        mode = QComboBox()
        mode.addItems(['Fixed', 'Sequence', 'Random'])
        mode.setAccessibleName(f'{name} placement mode')
        mode.setToolTip(
            'Fixed: always the first enabled corner. '
            'Sequence / Random: cycle among enabled corners each appearance.'
        )
        mode.setCurrentText(policy.mode.title())
        mode.currentTextChanged.connect(lambda _value, i=index: self._change_placement_policy(i))
        self.placement_mode_inputs.append(mode)
        # Placement - never "Rotate"; this picks corners, not spinning artwork.
        mode_form.addRow('Placement', mode)
        layout.addLayout(mode_form)

        # Hidden compat combo for older preview paths.
        anchor = QComboBox()
        anchor.addItems(['Top left', 'Top right', 'Bottom left', 'Bottom right'])
        anchor.setCurrentText(policy.corners[0].title())
        anchor.hide()
        self.anchor_inputs.append(anchor)

        # --- Margins ---
        layout.addWidget(self._subsection_label('Margins'))
        margins = QFormLayout()
        horizontal = QSpinBox()
        vertical = QSpinBox()
        for control, axis, label_text in (
            (horizontal, 'horizontal', 'From side'),
            (vertical, 'vertical', 'From edge'),
        ):
            control.setRange(0, 16000)
            control.setSuffix(' px')
            control.setAccessibleName(f'{name} {axis} distance from corner')
            control.setValue(self.read_int(f'overlay{index + 1}/{axis}', 6, 0, 16000))
            control.setToolTip('Distance from the selected screen edge; limited to keep the overlay on screen.')
            margins.addRow(label_text, control)
        layout.addLayout(margins)
        self.horizontal_inputs.append(horizontal)
        self.vertical_inputs.append(vertical)
        horizontal.valueChanged.connect(lambda value, i=index: self.change_placement(i))
        vertical.valueChanged.connect(lambda value, i=index: self.change_placement(i))
        self._change_placement_policy(index)

        # --- Motion ---
        layout.addWidget(self._subsection_label('Motion'))
        animation_form = QFormLayout()
        animation = QComboBox()
        animation.addItems(STYLES)
        saved_style = str(self.preferences.value(f'overlay{index + 1}/animation', 'Slide + fade'))
        animation.setCurrentText(saved_style if saved_style in STYLES else 'Slide + fade')
        overlay.animation_style = animation.currentText()
        animation.setAccessibleName(f'Overlay {index + 1} animation style')
        animation.currentTextChanged.connect(lambda value, i=index: self.change_animation(i, value))
        self.animation_inputs.append(animation)
        animation_form.addRow('Animation', animation)
        layout.addLayout(animation_form)
        layout.addStretch(1)
        return page

    def _cue_from_overlay(self, index):
        overlay = self.overlays[index]
        image = getattr(overlay, 'rendered', None) or getattr(overlay, 'composition', None)
        if image is None:
            return None
        if isinstance(image, QPixmap):
            pix = QPixmap(image)
        else:
            pix = QPixmap.fromImage(image)
        heading_split = None
        if index == 1 and overlay.rendered.height() > 0:
            try:
                heading_src = int(overlay.composition.text('heading_height') or 0)
                scale = float(getattr(overlay, 'content_scale', 1.0) or 1.0)
                heading_split = min(0.85, max(0.08, (heading_src * scale) / overlay.rendered.height()))
            except Exception:
                heading_split = 0.28
        return OverlayCue(
            pixmap=pix,
            anchor=overlay.anchor,
            horizontal=overlay.horizontal,
            vertical=overlay.vertical,
            opacity=overlay.selected_opacity,
            animation_style=overlay.animation_style,
            overlay_index=index,
            heading_split=heading_split,
        )

    def _preview_cues_for_overlay(self, index) -> list[OverlayCue]:
        """Build preview cues that demonstrate Fixed / Sequence / Random placement."""
        cue = self._cue_from_overlay(index)
        if cue is None:
            return []
        if index >= len(self.placement_policies):
            return [cue]
        policy = self.placement_policies[index]
        if policy.mode == 'fixed' or len(policy.corners) <= 1:
            return [replace(cue, anchor=policy.corners[0])]
        if policy.mode == 'sequence':
            return [replace(cue, anchor=corner) for corner in policy.corners]
        # Random: enough picks that the left preview visibly hops corners.
        demo = PlacementPolicy(corners=list(policy.corners), mode='random')
        count = max(6, len(policy.corners) * 3)
        return [replace(cue, anchor=demo.next_anchor()) for _ in range(count)]

    def refresh_placement_preview(self, index):
        if index >= len(self.placement_previews):
            return
        cues = self._preview_cues_for_overlay(index)
        if not cues:
            return
        preview = self.placement_previews[index]
        if len(cues) == 1:
            cue = cues[0]
            preview.set_overlay_image(
                cue.pixmap,
                cue.anchor,
                cue.horizontal,
                cue.vertical,
                cue.opacity,
                animation_style=cue.animation_style,
                overlay_index=cue.overlay_index,
                heading_split=cue.heading_split,
            )
        else:
            preview.set_overlay_cues(cues, mode=MODE_SEQUENCE)
        self.refresh_tonight_preview()

    def refresh_tonight_preview(self):
        """House reel: play logo, then announcement, never stacked simultaneously."""
        if not hasattr(self, 'tonight_preview'):
            return
        cues = []
        for index, _overlay in enumerate(self.overlays):
            if index == 1 and not self.enable_up_next.isChecked():
                continue
            cue = self._cue_from_overlay(index)
            if cue is not None:
                cues.append(cue)
        self.tonight_preview.set_overlay_cues(cues, mode=MODE_SEQUENCE)

    def _overlay_qscreen(self):
        return resolve_qscreen(self.app, getattr(self, 'overlay_screen_choice', PRIMARY_CHOICE))

    def _fill_overlay_screen_combo(self):
        if not hasattr(self, 'overlay_screen_input'):
            return
        combo = self.overlay_screen_input
        blocked = combo.blockSignals(True)
        combo.clear()
        choice = getattr(self, 'overlay_screen_choice', PRIMARY_CHOICE)
        selected = 0
        live_key = choice
        if choice != PRIMARY_CHOICE:
            infos = [info for _, info in live_screens(self.app)]
            found = find_screen(choice, infos)
            if found is not None:
                live_key = screen_identity(found)
        for index, (key, label) in enumerate(combo_choices(self.app)):
            combo.addItem(label, key)
            if key == live_key:
                selected = index
        combo.setCurrentIndex(selected)
        combo.blockSignals(blocked)

    def _change_overlay_screen(self, *_args):
        if not hasattr(self, 'overlay_screen_input'):
            return
        key = self.overlay_screen_input.currentData()
        self.overlay_screen_choice = str(key or PRIMARY_CHOICE)
        self.preferences.setValue('appearance/overlay_screen', self.overlay_screen_choice)
        self.preferences.sync()
        self.reposition_overlays()

    def _watch_overlay_screens(self):
        app = self.app
        app.primaryScreenChanged.connect(self._on_overlay_screens_changed)
        app.screenAdded.connect(self._on_overlay_screens_changed)
        app.screenRemoved.connect(self._on_overlay_screens_changed)
        for screen in app.screens():
            screen.geometryChanged.connect(self._on_overlay_screens_changed)

    def _on_overlay_screens_changed(self, *_args):
        for screen in self.app.screens():
            try:
                screen.geometryChanged.disconnect(self._on_overlay_screens_changed)
            except (TypeError, RuntimeError):
                pass
            screen.geometryChanged.connect(self._on_overlay_screens_changed)
        self._fill_overlay_screen_combo()
        self.reposition_overlays()

    def reposition_overlays(self, *args):
        for overlay in self.overlays:
            overlay.rebuild_content()
        for index in range(len(self.overlays)):
            self.refresh_placement_preview(index)
        self.refresh_tonight_preview()

    def read_int(self, key, default, low, high):
        try:
            return max(low, min(high, int(self.preferences.value(key, default))))
        except (TypeError, ValueError):
            return default

    def load_overlay_image(self,index):
        choice = self.image_choices[index]
        warning = ''
        try:
            image = self.image_store.load(choice)
        except (ImageError,OSError,ValueError):
            image = None
            warning = 'Saved image unavailable — using default'
        overlay = self.overlays[index]
        overlay.custom_logo = image is not None
        overlay.logo = image if image is not None else brand_mark(self.brand_preset)
        overlay.rebuild_content()
        if overlay.custom_logo:
            default_label = 'Custom image'
        elif self.brand_preset == BRAND_PRESET_INTROVRT:
            default_label = 'introVRt Lounge preset'
        else:
            default_label = 'ScreenCue default'
        self.image_labels[index].setText(warning or f'Overlay {index+1}: {default_label}')
        self.image_thumbnails[index].setPixmap(QPixmap.fromImage(overlay.logo).scaled(86,64,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        self.refresh_placement_preview(index)

    def _change_brand_preset(self, _index=None):
        self.brand_preset = normalize_brand_preset(self.brand_preset_input.currentData())
        self.preferences.setValue('content/brand_preset', self.brand_preset)
        self.preferences.sync()
        for i in (0, 1):
            if not self.image_choices[i]:
                self.load_overlay_image(i)
        self.update_content()

    def set_image_choice(self,index,choice):
        self.image_choices[index] = choice
        key = f'overlay{index+1}/image'
        if choice:self.preferences.setValue(key,choice)
        else:self.preferences.remove(key)
        self.preferences.sync()
        self.load_overlay_image(index)
        if self.preferences.status()!=QSettings.Status.NoError:
            self.image_labels[index].setText('Image changed, but settings could not be saved')

    def select_image_file(self,index,path):
        try:
            choice,image = self.image_store.import_image(path)
        except (ImageError,OSError) as error:
            QMessageBox.warning(self,'Image could not be selected',str(error))
            return False
        self.set_image_choice(index,choice)
        return True

    def choose_image(self,index):
        filename,_ = QFileDialog.getOpenFileName(self,'Choose overlay image',
            QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation),
            'Images (*.png *.jpg *.jpeg *.webp)')
        if filename:self.select_image_file(index,filename)

    def use_image_for_both(self,index):
        choice = self.image_choices[index]
        if choice:
            try:self.image_store.load(choice)
            except (ImageError,OSError,ValueError):
                QMessageBox.warning(self,'Image unavailable','Choose an available image first, or restore the default.')
                return
        for target in (0,1):self.set_image_choice(target,choice)

    def _load_placement_policy(self, index, fallback_anchor: str) -> PlacementPolicy:
        raw = str(self.preferences.value(f'overlay{index + 1}/placement_policy', '') or '')
        if raw:
            try:
                return PlacementPolicy.from_dict(json.loads(raw))
            except json.JSONDecodeError:
                pass
        return PlacementPolicy(corners=[fallback_anchor.lower()], mode='fixed')

    def _change_placement_policy(self, index):
        if index >= len(self.corner_checks) or index >= len(self.placement_mode_inputs):
            return
        corners = [name for name, box in self.corner_checks[index].items() if box.isChecked()]
        mode = self.placement_mode_inputs[index].currentText().lower()
        policy = PlacementPolicy(corners=corners or ['bottom left'], mode=mode)
        if index < len(self.placement_policies):
            self.placement_policies[index] = policy
        else:
            self.placement_policies.append(policy)
        policy.reset()
        self.anchor_inputs[index].setCurrentText(policy.corners[0].title())
        self.preferences.setValue(f'overlay{index + 1}/placement_policy', json.dumps(policy.to_dict()))
        self.preferences.setValue(f'overlay{index + 1}/anchor', policy.corners[0])
        self.preferences.sync()
        self.change_placement(index)

    def change_placement(self, index):
        overlay = self.overlays[index]
        if index < len(self.placement_policies):
            overlay.anchor = self.placement_policies[index].corners[0]
        else:
            overlay.anchor = self.anchor_inputs[index].currentText().lower()
        overlay.horizontal = self.horizontal_inputs[index].value()
        overlay.vertical = self.vertical_inputs[index].value()
        overlay.width_pixels = self.size_sliders[index].value()
        self.size_labels[index].setText(f'Overlay {index + 1} width: {overlay.width_pixels} px')
        overlay.rebuild_content()
        for key, value in (('anchor', overlay.anchor), ('horizontal', overlay.horizontal),
                           ('vertical', overlay.vertical), ('width', overlay.width_pixels)):
            self.preferences.setValue(f'overlay{index + 1}/{key}', value)
        self.preferences.sync()
        if self.preferences.status() != QSettings.Status.NoError:
            self.size_labels[index].setText(f'Overlay {index + 1} width: {overlay.width_pixels} px (save failed)')
        self.refresh_placement_preview(index)

    def _refresh_theme_toggle_label(self):
        label = THEME_LABELS.get(self.theme_preference, 'System')
        self.theme_toggle.setText(label)
        self.theme_toggle.setAccessibleName(f'Appearance {label}')

    def apply_theme_preference(self, preference: str):
        self.theme_preference = normalize_theme_preference(preference)
        apply_settings_theme(self, self.theme_preference)
        self._refresh_theme_toggle_label()
        # Re-assert heading swatch border after stylesheet refresh.
        if hasattr(self, 'up_next_color_button'):
            value = getattr(self.overlays[1], 'heading_color', '#65e5ff')
            self.up_next_color_button.setStyleSheet(f'border-left: 12px solid {value}; padding: 6px;')

    def cycle_theme(self):
        order = list(THEME_CHOICES)
        try:
            next_pref = order[(order.index(self.theme_preference) + 1) % len(order)]
        except ValueError:
            next_pref = THEME_SYSTEM
        self.apply_theme_preference(next_pref)
        self.preferences.setValue('appearance/theme', self.theme_preference)
        self.preferences.sync()

    def _on_system_color_scheme_changed(self, *_args):
        if self.theme_preference == THEME_SYSTEM:
            self.apply_theme_preference(THEME_SYSTEM)

    def set_up_next_color(self, color):
        color = QColor(color)
        if not color.isValid():
            return
        color.setAlpha(255)
        value = color.name()
        self.overlays[1].heading_color = value
        self.up_next_color_button.setText(f'Heading color: {value.upper()} - click to change')
        self.up_next_color_button.setStyleSheet(f'border-left: 12px solid {value}; padding: 6px;')
        self.overlays[1].rebuild_content()
        self.preferences.setValue('appearance/up_next_color', value)
        self.preferences.sync()
        if self.preferences.status() != QSettings.Status.NoError:
            self.up_next_color_button.setText(f'Heading color: {value.upper()} (save failed)')

    def pick_up_next_color(self):
        selected = QColorDialog.getColor(QColor(self.overlays[1].heading_color), self, 'Choose announcement heading color')
        if selected.isValid():
            self.set_up_next_color(selected)

    def change_url_size(self, index, value):
        self.overlays[index].url_size = value
        self.url_size_labels[index].setText(f'Overlay {index + 1} URL size: {value}%')
        self.overlays[index].rebuild_content()
        self.preferences.setValue(f'overlay{index + 1}/url_size', value)
        self.preferences.sync()
        if self.preferences.status() != QSettings.Status.NoError:
            self.url_size_labels[index].setText(f'Overlay {index + 1} URL size: {value}% (save failed)')
        self.refresh_placement_preview(index)

    def change_opacity(self, index, value):
        self.overlays[index].set_selected_opacity(value)
        self.opacity_labels[index].setText(f'Overlay {index + 1} opacity: {value}%')
        self.preferences.setValue(f'overlay{index + 1}/opacity', value)
        self.preferences.sync()
        if self.preferences.status() != QSettings.Status.NoError:
            self.opacity_labels[index].setText(f'Overlay {index + 1} opacity: {value}% (save failed)')
        self.refresh_placement_preview(index)

    def update_content(self):
        self.lineup = self.lineup_widget.lineup()
        self.lineup.heading = self.heading_input.text().strip() or 'UP NEXT'
        announcement = self.lineup.announcement_title()
        self.overlays[0].subtitle = self.url_input.text()
        self.overlays[1].subtitle = announcement
        self.overlays[1].heading_text = self.lineup.heading
        self.timeline.movie_title = announcement
        self.overlays[1].server_url = self.url_input.text()
        for overlay in self.overlays:
            overlay.rebuild_content()
        self.preferences.setValue('content/url', self.url_input.text())
        self.preferences.setValue('content/movie', announcement)
        self.preferences.setValue('content/heading', self.lineup.heading)
        self.preferences.sync()
        self.lineup.save(self.lineup_path)
        self._sync_announce_before_end()
        self._refresh_logo_count_hint()
        self._sync_plex_poll_timer()
        self._refresh_house_status()
        for index in range(len(self.overlays)):
            self.refresh_placement_preview(index)

    def _refresh_logo_count_hint(self):
        if not hasattr(self, 'logo_count_label'):
            return
        runtime = self.lineup.first_runtime_minutes()
        interval_minutes = max(1, qtime_to_minutes(self.interval_inputs[0].time()) if self.interval_inputs else 15)
        count = estimate_logo_appearances(runtime, interval_minutes)
        if count is None:
            self.logo_count_label.setText('Add a runtime on the first film to estimate logo appearances.')
        else:
            self.logo_count_label.setText(
                f'About {count} logo appearance{"s" if count != 1 else ""} during the first film '
                f'({runtime} min · every {interval_minutes} min).'
            )

    def change_animation(self, index, value):
        self.overlays[index].animation_style = value
        self.preferences.setValue(f'overlay{index+1}/animation', value)
        self.preferences.sync()
        self.render_timeline()
        self.refresh_placement_preview(index)

    def change_up_next_enabled(self, enabled):
        self.tick()
        self.timeline.set_up_next_enabled(enabled)
        self.preferences.setValue('schedule/up_next_enabled', enabled)
        self.preferences.sync()
        self.render_timeline()
        self.refresh_tonight_preview()

    def test_both(self):
        self.tick()
        if self.timeline.start_test([overlay.animation_style for overlay in self.overlays]):
            self.status.setText('Testing both overlays — schedules are unchanged. Hide All cancels immediately.')
        self.render_timeline()

    def change_interval(self, index, minutes):
        self.tick()
        minutes = max(1, int(minutes))
        self.timeline.set_interval(index, minutes * 60)
        self.preferences.setValue(f'overlay{index + 1}/interval_minutes', minutes)
        self.preferences.sync()
        self.refresh_timer_labels()
        if index == 0:
            self._refresh_logo_count_hint()

    def change_duration(self, index, seconds):
        seconds = max(1, int(seconds))
        self.timeline.durations[index] = seconds
        self.preferences.setValue(f'overlay{index + 1}/duration_seconds', seconds)
        self.preferences.sync()

    def start_timers(self):
        self.tick()
        self._manual_pause_override = False
        self.timeline.start()
        self.render_timeline()

    def pause_timers(self):
        self.tick()
        before = self.timeline.state
        self.timeline.pause_resume()
        # Operator Pause sticks until Resume even if Plex later reports playing.
        if before == 'running' and self.timeline.state == 'paused':
            self._manual_pause_override = True
        elif before == 'paused' and self.timeline.state == 'running':
            self._manual_pause_override = False
        self.refresh_timer_labels()

    def reset_timers(self):
        self.tick()
        self._manual_pause_override = False
        self._plex_drive_film_index = None
        self.timeline.reset()
        self.render_timeline()

    def preview(self, index):
        self.tick()
        if not self.timeline.preview(index):
            self.status.setText('Preview skipped: enter a movie title / announcement, or wait for the scheduled appearance to finish.')
        else:
            self.status.setText('Preview only — countdowns and future schedules are unchanged.')
        self.render_timeline()

    def tick(self):
        self.timeline.advance(time.monotonic())
        self.render_timeline()

    def render_timeline(self):
        active = self.timeline.display_active
        credits_hold = bool(getattr(self, '_plex_credits_logo_hold', False))
        pulse = 0.0
        if credits_hold:
            started = getattr(self, '_plex_credits_hold_started', None)
            if started is not None:
                pulse = pulse_intensity(time.monotonic() - started)
        for index, overlay in enumerate(self.overlays):
            title = active.temporary_title if active and active.index == index else None
            overlay.set_temporary_title(title)
            overlay.url_pulse = pulse if index == 0 and credits_hold else 0.0
            if active and active.index == index:
                if not getattr(active, 'placement_applied', False) and index < len(self.placement_policies):
                    overlay.anchor = self.placement_policies[index].next_anchor()
                    overlay.apply_placement()
                    active.placement_applied = True
                    self.refresh_placement_preview(index)
                else:
                    overlay.apply_placement()
                overlay.set_animation(animation_frame(index, overlay.animation_style, active.age, active.duration))
                overlay.show()
                overlay.apply_placement()
            else:
                overlay.hide()
                overlay.set_animation(None)
        busy = self.timeline.test_sequence is not None or bool(self.timeline.queue) or bool(self.timeline.active and not self.timeline.active.preview)
        self.test_both_button.setEnabled(not busy)
        self.refresh_timer_labels()

    def refresh_timer_labels(self):
        for index, label in enumerate(self.countdowns):
            seconds = math.ceil(self.timeline.remaining(index))
            minutes, seconds = divmod(seconds, 60)
            name = ('Logo + URL', 'Announcement')[index]
            blank = not self.timeline.movie_title.strip()
            suffix = ' • disabled' if index == 1 and not self.timeline.up_next_enabled else (' • blank message: appearances skipped' if index == 1 and blank else '')
            label.setText(f'{name}: {minutes:02d}:{seconds:02d} • {self.timeline.state}{suffix}')
        self.start_button.setEnabled(self.timeline.state == 'stopped')
        self.pause_button.setEnabled(self.timeline.state != 'stopped')
        self.pause_button.setText('Resume' if self.timeline.state == 'paused' else 'Pause')
        self._refresh_house_status()

    def _house_status_film(self) -> tuple[str | None, int | None, int | None]:
        movies = list(getattr(self.lineup, 'movies', []) or [])
        if not movies:
            title = (getattr(self.timeline, 'movie_title', '') or '').strip() or None
            return title, None, None
        index = getattr(self, '_plex_drive_film_index', None)
        if index is None or not (0 <= int(index) < len(movies)):
            index = 0
        movie = movies[int(index)]
        return movie.title, int(index), len(movies)

    def _refresh_house_status(self):
        state = getattr(self.timeline, 'state', 'stopped')
        film_title, film_index, film_count = self._house_status_film()
        if hasattr(self, 'house_status_banner'):
            self.house_status_banner.setText(
                banner_text(state, film_title=film_title, film_index=film_index, film_count=film_count)
            )
        if hasattr(self, 'tray'):
            self.tray.setToolTip(
                tooltip_text(state, film_title=film_title, film_index=film_index, film_count=film_count)
            )
            self.tray.setIcon(tray_status_icon(state))
        if hasattr(self, 'tray_pause_action'):
            self.tray_pause_action.setEnabled(state != 'stopped')
            self.tray_pause_action.setText('Resume' if state == 'paused' else 'Pause')
        if hasattr(self, 'tray_stop_action'):
            self.tray_stop_action.setEnabled(state != 'stopped')

    def hide_overlays(self):
        self.timeline.hide_all()
        self.render_timeline()

    def open_settings(self):
        # Double-click / Settings: open or foreground the settings window.
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def tray_start_house_clock(self):
        """Single-click tray: Start, or Restart if the house clock is already running."""
        if getattr(self.timeline, 'state', 'stopped') != 'stopped':
            self.reset_timers()
        self.start_timers()
        try:
            self.status.setText('House clock started from tray.')
        except Exception:
            pass

    def tray_stop_house_clock(self):
        """Tray menu: Stop (reset to idle)."""
        self.reset_timers()
        try:
            self.status.setText('House clock stopped from tray.')
        except Exception:
            pass

    def tray_activated(self, reason):
        # Debounce: Windows often fires Trigger then DoubleClick; cancel Start on double-click.
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._tray_click_timer.stop()
            self.open_settings()
        elif reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._tray_click_timer.start()

    def show_about(self):
        open_about_dialog(self)

    def show_whats_new(self):
        worker = _ReleaseNotesWorker(self)
        self._notes_worker = worker

        def ok(notes):
            open_whats_new_dialog(notes, self)

        def err(message):
            QMessageBox.warning(self, "What's New", f'Could not load release notes.\n{message}')

        worker.finished_ok.connect(ok)
        worker.finished_err.connect(err)
        worker.start()

    def check_for_updates_quiet(self):
        if not is_velopack_installed():
            return
        worker = _UpdateCheckWorker(self)
        self._quiet_update_worker = worker

        def ok(update):
            if update is None:
                return
            ver = update_target_version(update)
            try:
                self.tray.showMessage(
                    'Update available',
                    f'ScreenCue {ver} is ready. Use tray → Check for updates…',
                    QSystemTrayIcon.MessageIcon.Information,
                    5000,
                )
            except Exception:
                pass

        worker.finished_ok.connect(ok)
        worker.finished_err.connect(lambda _message: None)
        worker.start()

    def check_for_updates_interactive(self):
        if not is_velopack_installed():
            answer = QMessageBox.question(
                self,
                'ScreenCue',
                'This copy was not installed via Setup.exe (dev run or side-by-side publish).\n\n'
                'Open GitHub Releases to download the installer?',
            )
            if answer == QMessageBox.StandardButton.Yes:
                open_releases_page()
            return

        worker = _UpdateCheckWorker(self)
        self._update_worker = worker

        def ok(update):
            if update is None:
                QMessageBox.information(self, 'ScreenCue', 'You are up to date.')
                return
            ver = update_target_version(update)
            answer = QMessageBox.question(
                self,
                'Update available',
                f'ScreenCue {ver} is available. Download and restart now?',
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            try:
                download_and_apply(update)
            except Exception as err:
                QMessageBox.warning(self, 'Update failed', str(err))

        def err(message):
            QMessageBox.warning(self, 'Update check failed', message)

        worker.finished_ok.connect(ok)
        worker.finished_err.connect(err)
        worker.start()

    def closeEvent(self, event):
        if QSystemTrayIcon.isSystemTrayAvailable():
            event.ignore()
            self.hide()
        else:
            self.app.quit()

    def cleanup(self):
        self.tick_timer.stop()
        if hasattr(self, 'plex_poll_timer'):
            self.plex_poll_timer.stop()
        if getattr(self, 'lineup_api', None) is not None:
            try:
                self.lineup_api.stop()
            except Exception:
                pass
            self.lineup_api = None
        self.hide_overlays()
        self.tray.hide()


def main():
    bootstrap_velopack()
    app = QApplication(sys.argv)
    # Fusion honors dark stylesheet Base fills; Windows native ignores them.
    from PySide6.QtWidgets import QStyleFactory
    fusion = QStyleFactory.create('Fusion')
    if fusion is not None:
        app.setStyle(fusion)
    app.setApplicationName('ScreenCue')
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)
    if len(sys.argv) > 1 and sys.argv[1] == '--package-check':
        from .packaged_checks import run_package_checks
        return run_package_checks(app, sys.argv[2:])
    settings = Settings(app)
    show_settings = True
    if settings._pending_first_run:
        # Accepted FUE already hid to tray; cancelled still opens Settings.
        show_settings = not run_first_run(settings)
    if show_settings:
        settings.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
