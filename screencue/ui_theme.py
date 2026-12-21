"""Quiet cinema chrome for ScreenCue settings - light, dark, or system-follow."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QStyleFactory

THEME_SYSTEM = "system"
THEME_LIGHT = "light"
THEME_DARK = "dark"
THEME_CHOICES = (THEME_SYSTEM, THEME_LIGHT, THEME_DARK)
THEME_LABELS = {
    THEME_SYSTEM: "System",
    THEME_LIGHT: "Light",
    THEME_DARK: "Dark",
}

_DARK = {
    "window": "#1a1d24",
    "base": "#0c0f16",
    "alt": "#12151b",
    "panel": "#1a1d24",
    "text": "#e8eaed",
    "muted": "#9aa3b2",
    "border": "#2e3542",
    "border_soft": "#2a303a",
    "nav": "#12151b",
    "nav_item": "#b0b6c0",
    "nav_hover": "#1c222c",
    "nav_selected_bg": "#243040",
    "nav_selected_fg": "#65e5ff",
    "input": "#0c0f16",
    "input_focus": "#10141c",
    "button": "#2a313c",
    "button_border": "#3a4250",
    "button_hover": "#343c49",
    "button_pressed": "#1e2430",
    "primary": "#1e4d5c",
    "primary_hover": "#256575",
    "primary_fg": "#e8fbff",
    "accent": "#65e5ff",
    "highlight": "#2a5a6e",
    "placeholder": "#6a7382",
    "preview": "#0d1016",
    "check_bg": "#10131a",
    "spin_btn": "#151922",
    "title": "#ffffff",
}

_LIGHT = {
    "window": "#f3f5f8",
    "base": "#ffffff",
    "alt": "#e8ecf2",
    "panel": "#f3f5f8",
    "text": "#1a1d24",
    "muted": "#5c6573",
    "border": "#c5cad3",
    "border_soft": "#d0d5de",
    "nav": "#e6eaef",
    "nav_item": "#4a5260",
    "nav_hover": "#dce2ea",
    "nav_selected_bg": "#d4eef4",
    "nav_selected_fg": "#0a6a7c",
    "input": "#ffffff",
    "input_focus": "#ffffff",
    "button": "#e8ecf2",
    "button_border": "#b8bfca",
    "button_hover": "#dde3eb",
    "button_pressed": "#d0d6e0",
    "primary": "#1a7a8c",
    "primary_hover": "#156878",
    "primary_fg": "#ffffff",
    "accent": "#0a7a8c",
    "highlight": "#b8e0e8",
    "placeholder": "#8a93a3",
    "preview": "#1a1d24",
    "check_bg": "#ffffff",
    "spin_btn": "#e8ecf2",
    "title": "#12151b",
}


def normalize_theme_preference(value) -> str:
    text = str(value or THEME_SYSTEM).strip().lower()
    if text in ("auto", "default", "follow"):
        return THEME_SYSTEM
    return text if text in THEME_CHOICES else THEME_SYSTEM


def system_is_dark() -> bool:
    try:
        scheme = QGuiApplication.styleHints().colorScheme()
        return scheme == Qt.ColorScheme.Dark
    except Exception:
        return True


def resolve_effective_theme(preference: str) -> str:
    pref = normalize_theme_preference(preference)
    if pref == THEME_SYSTEM:
        return THEME_DARK if system_is_dark() else THEME_LIGHT
    return pref


def _stylesheet(t: dict) -> str:
    return f"""
QWidget#SettingsRoot {{
  background: {t["window"]};
  color: {t["text"]};
  font-size: 13px;
}}
QStackedWidget {{
  background: {t["window"]};
}}
QWidget#TonightPage,
QWidget#OverlayPage,
QWidget#AboutHost,
QWidget#ControlsHost {{
  background: {t["panel"]};
  color: {t["text"]};
}}
QLabel {{
  color: {t["text"]};
  background: transparent;
}}
QListWidget#SettingsNav {{
  background: {t["nav"]};
  border: none;
  border-right: 1px solid {t["border_soft"]};
  padding: 12px 8px;
  outline: none;
}}
QListWidget#SettingsNav::item {{
  padding: 10px 14px;
  margin: 2px 0;
  border-radius: 6px;
  color: {t["nav_item"]};
}}
QListWidget#SettingsNav::item:selected {{
  background: {t["nav_selected_bg"]};
  color: {t["nav_selected_fg"]};
  font-weight: 600;
}}
QListWidget#SettingsNav::item:hover:!selected {{
  background: {t["nav_hover"]};
  color: {t["text"]};
}}
QLineEdit, QSpinBox, QComboBox, QAbstractSpinBox {{
  background-color: {t["input"]};
  border: 1px solid {t["border"]};
  border-radius: 6px;
  padding: 6px 8px;
  color: {t["text"]};
  selection-background-color: {t["highlight"]};
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QAbstractSpinBox:focus {{
  border-color: {t["accent"]};
  background-color: {t["input_focus"]};
}}
QComboBox::drop-down {{
  border: none;
  width: 22px;
  background: {t["input"]};
}}
QComboBox::down-arrow {{
  width: 10px;
  height: 10px;
}}
QComboBox QAbstractItemView {{
  background: {t["input"]};
  color: {t["text"]};
  border: 1px solid {t["border"]};
  selection-background-color: {t["highlight"]};
}}
QSpinBox::up-button, QSpinBox::down-button {{
  background: {t["spin_btn"]};
  border: none;
  width: 18px;
}}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
  background: {t["nav_hover"]};
}}
QPushButton {{
  background: {t["button"]};
  border: 1px solid {t["button_border"]};
  border-radius: 6px;
  padding: 8px 12px;
  color: {t["text"]};
}}
QPushButton:hover {{
  background: {t["button_hover"]};
  border-color: {t["accent"]};
}}
QPushButton:pressed {{
  background: {t["button_pressed"]};
}}
QPushButton#PrimaryButton {{
  background: {t["primary"]};
  border-color: {t["accent"]};
  color: {t["primary_fg"]};
  font-weight: 600;
}}
QPushButton#PrimaryButton:hover {{
  background: {t["primary_hover"]};
}}
QPushButton#ThemeToggle {{
  background: transparent;
  border: 1px solid {t["border_soft"]};
  border-radius: 6px;
  padding: 4px 10px;
  color: {t["muted"]};
  font-size: 12px;
  min-width: 72px;
}}
QPushButton#ThemeToggle:hover {{
  color: {t["text"]};
  border-color: {t["accent"]};
  background: {t["nav_hover"]};
}}
QCheckBox {{
  spacing: 8px;
  color: {t["text"]};
  background: transparent;
}}
QCheckBox::indicator {{
  width: 16px;
  height: 16px;
  border: 1px solid {t["border"]};
  border-radius: 3px;
  background: {t["check_bg"]};
}}
QCheckBox::indicator:checked {{
  background: {t["primary"]};
  border-color: {t["accent"]};
}}
QRadioButton {{
  spacing: 10px;
  color: {t["text"]};
  background: transparent;
  padding: 4px 2px;
}}
QRadioButton::indicator {{
  width: 18px;
  height: 18px;
  border: 2px solid {t["border"]};
  border-radius: 10px;
  background: {t["check_bg"]};
}}
QRadioButton::indicator:hover {{
  border-color: {t["accent"]};
}}
QRadioButton::indicator:checked {{
  background: {t["accent"]};
  border-color: {t["accent"]};
}}
QRadioButton:hover {{
  color: {t["title"]};
}}
QSlider {{
  background: transparent;
}}
QSlider::groove:horizontal {{
  height: 6px;
  background: {t["button"]};
  border-radius: 3px;
}}
QSlider::handle:horizontal {{
  width: 14px;
  margin: -5px 0;
  background: {t["accent"]};
  border-radius: 7px;
}}
QScrollArea {{
  border: none;
  background: {t["window"]};
}}
QScrollArea > QWidget > QWidget {{
  background: {t["window"]};
}}
QScrollArea QWidget {{
  background: {t["window"]};
  color: {t["text"]};
}}
QWidget#StatusStrip {{
  background: {t["alt"]};
  border-bottom: 1px solid {t["border_soft"]};
}}
QLabel#StatusCountdown {{
  color: {t["muted"]};
  font-family: Consolas, "Segoe UI";
  background: transparent;
}}
QLabel#SectionTitle {{
  font-size: 18px;
  font-weight: 700;
  color: {t["title"]};
  background: transparent;
}}
QLabel#SubsectionTitle {{
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: {t["muted"]};
  background: transparent;
  margin-top: 6px;
}}
QLabel#HouseStatusBanner {{
  font-size: 15px;
  font-weight: 700;
  color: {t["title"]};
  background: {t["alt"]};
  border: 1px solid {t["border"]};
  border-radius: 6px;
  padding: 10px 12px;
}}
QLabel#Muted {{
  color: {t["muted"]};
  background: transparent;
}}
QFrame#PreviewFrame {{
  background: {t["preview"]};
  border: 1px solid {t["border_soft"]};
  border-radius: 8px;
}}
QFrame#CornerMap {{
  background: {t["preview"]};
  border: 1px solid {t["border"]};
  border-radius: 8px;
}}
QToolButton#CornerTile {{
  background: {t["check_bg"]};
  border: 1px solid {t["border"]};
  border-radius: 4px;
  padding: 0;
  margin: 0;
}}
QToolButton#CornerTile:hover {{
  border-color: {t["accent"]};
  background: {t["nav_hover"]};
}}
QToolButton#CornerTile:checked {{
  background: {t["primary"]};
  border-color: {t["accent"]};
}}
QToolButton#CornerTile:checked:hover {{
  background: {t["primary_hover"]};
}}
"""


def _palette_for(t: dict) -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(t["window"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(t["base"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(t["alt"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(t["text"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(t["text"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(t["button"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(t["text"]))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(t["highlight"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(t["primary_fg"]))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(t["placeholder"]))
    return palette


def apply_settings_theme(widget, preference: str = THEME_SYSTEM) -> str:
    """Apply Settings chrome. Returns effective theme ('light' or 'dark')."""
    fusion = QStyleFactory.create("Fusion")
    if fusion is not None:
        widget.setStyle(fusion)
    effective = resolve_effective_theme(preference)
    tokens = _DARK if effective == THEME_DARK else _LIGHT
    widget.setPalette(_palette_for(tokens))
    widget.setStyleSheet(_stylesheet(tokens))
    widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    return effective


def _wizard_stylesheet(t: dict) -> str:
    """Cinema chrome for FirstRunWizard - same tokens as Settings, QWizard-aware."""
    base = _stylesheet(t)
    return (
        base
        + f"""
QWizard {{
  background: {t["window"]};
  color: {t["text"]};
}}
QWizard QWidget {{
  background: transparent;
  color: {t["text"]};
}}
QWizard QFrame#TipCard,
QWizard QFrame#TipCardMagenta {{
  background: {t["alt"]};
  border: 1px solid {t["border_soft"]};
  border-left: 3px solid {t["accent"]};
  border-radius: 8px;
  padding: 10px 12px;
}}
QWizard QFrame#TipCardMagenta {{
  border-left-color: #ff4fd8;
}}
QWizard QLabel#HeroTitle {{
  font-size: 22px;
  font-weight: 700;
  color: {t["title"]};
}}
QWizard QLabel#HeroSub {{
  font-size: 14px;
  color: {t["muted"]};
}}
QWizard QLabel#TipTitle {{
  font-size: 13px;
  font-weight: 600;
  color: {t["accent"]};
}}
QWizard QFrame#TipCardMagenta QLabel#TipTitle {{
  color: #ff4fd8;
}}
QWizard QLabel#StepBadge {{
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: {t["accent"]};
}}
QWizard QLabel#PreviewCaption {{
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  color: {t["muted"]};
}}
QWizard QFrame#PreviewWell {{
  background: {t["preview"]};
  border: 1px solid {t["border_soft"]};
  border-radius: 10px;
}}
QWizard QLabel#ChoiceHint {{
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.04em;
  color: {t["muted"]};
}}
QWizard QFrame#ChoiceCard {{
  background: {t["alt"]};
  border: 1px solid {t["border"]};
  border-radius: 8px;
}}
QWizard QFrame#ChoiceCard:hover {{
  border-color: {t["accent"]};
  background: {t["nav_hover"]};
}}
QWizard QFrame#ChoiceCard[selected="true"] {{
  border: 2px solid {t["accent"]};
  background: {t["nav_selected_bg"]};
}}
QWizard QFrame#ChoiceCard QRadioButton {{
  padding: 10px 12px;
  font-size: 13px;
  font-weight: 600;
}}
"""
    )


def apply_wizard_theme(wizard, preference: str = THEME_DARK) -> str:
    """Apply quiet cinema chrome to the first-run wizard (always dark by default)."""
    fusion = QStyleFactory.create("Fusion")
    if fusion is not None:
        wizard.setStyle(fusion)
    effective = resolve_effective_theme(preference)
    # First-run is a brand moment - prefer dark cinema even when system is light.
    tokens = _DARK if effective == THEME_DARK else _DARK
    wizard.setPalette(_palette_for(tokens))
    wizard.setStyleSheet(_wizard_stylesheet(tokens))
    wizard.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    return THEME_DARK


# Back-compat for anything importing the old constant.
SETTINGS_STYLESHEET = _stylesheet(_DARK)
