"""Quiet cinema chrome for ScreenCue settings."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QStyleFactory


SETTINGS_STYLESHEET = """
QWidget#SettingsRoot {
  background: #1a1d24;
  color: #e8eaed;
  font-size: 13px;
}
QStackedWidget {
  background: #1a1d24;
}
QWidget#TonightPage,
QWidget#OverlayPage,
QWidget#AboutHost,
QWidget#ControlsHost {
  background: #1a1d24;
  color: #e8eaed;
}
QLabel {
  color: #e8eaed;
  background: transparent;
}
QListWidget#SettingsNav {
  background: #12151b;
  border: none;
  border-right: 1px solid #2a303a;
  padding: 12px 8px;
  outline: none;
}
QListWidget#SettingsNav::item {
  padding: 10px 14px;
  margin: 2px 0;
  border-radius: 6px;
  color: #b0b6c0;
}
QListWidget#SettingsNav::item:selected {
  background: #243040;
  color: #65e5ff;
  font-weight: 600;
}
QListWidget#SettingsNav::item:hover:!selected {
  background: #1c222c;
  color: #e8eaed;
}
QLineEdit, QSpinBox, QComboBox, QAbstractSpinBox {
  background-color: #0c0f16;
  border: 1px solid #2e3542;
  border-radius: 6px;
  padding: 6px 8px;
  color: #e8eaed;
  selection-background-color: #2a5a6e;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QAbstractSpinBox:focus {
  border-color: #65e5ff;
  background-color: #10141c;
}
QComboBox::drop-down {
  border: none;
  width: 22px;
  background: #0c0f16;
}
QComboBox::down-arrow {
  width: 10px;
  height: 10px;
}
QComboBox QAbstractItemView {
  background: #0c0f16;
  color: #e8eaed;
  border: 1px solid #2e3542;
  selection-background-color: #2a5a6e;
}
QSpinBox::up-button, QSpinBox::down-button {
  background: #151922;
  border: none;
  width: 18px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {
  background: #243040;
}
QPushButton {
  background: #2a313c;
  border: 1px solid #3a4250;
  border-radius: 6px;
  padding: 8px 12px;
  color: #e8eaed;
}
QPushButton:hover {
  background: #343c49;
  border-color: #65e5ff;
}
QPushButton:pressed {
  background: #1e2430;
}
QPushButton#PrimaryButton {
  background: #1e4d5c;
  border-color: #65e5ff;
  color: #e8fbff;
  font-weight: 600;
}
QPushButton#PrimaryButton:hover {
  background: #256575;
}
QCheckBox {
  spacing: 8px;
  color: #e8eaed;
  background: transparent;
}
QCheckBox::indicator {
  width: 16px;
  height: 16px;
  border: 1px solid #333a46;
  border-radius: 3px;
  background: #10131a;
}
QCheckBox::indicator:checked {
  background: #1e4d5c;
  border-color: #65e5ff;
}
QSlider {
  background: transparent;
}
QSlider::groove:horizontal {
  height: 6px;
  background: #2a313c;
  border-radius: 3px;
}
QSlider::handle:horizontal {
  width: 14px;
  margin: -5px 0;
  background: #65e5ff;
  border-radius: 7px;
}
QScrollArea {
  border: none;
  background: #1a1d24;
}
QScrollArea > QWidget > QWidget {
  background: #1a1d24;
}
QScrollArea QWidget {
  background: #1a1d24;
  color: #e8eaed;
}
QWidget#StatusStrip {
  background: #12151b;
  border-bottom: 1px solid #2a303a;
}
QLabel#StatusCountdown {
  color: #9aa3b2;
  font-family: Consolas, "Segoe UI";
  background: transparent;
}
QLabel#SectionTitle {
  font-size: 18px;
  font-weight: 700;
  color: #ffffff;
  background: transparent;
}
QLabel#Muted {
  color: #9aa3b2;
  background: transparent;
}
QFrame#PreviewFrame {
  background: #0d1016;
  border: 1px solid #2a303a;
  border-radius: 8px;
}
"""


def apply_settings_theme(widget) -> None:
    # Fusion honors stylesheet Base/Window fills; Windows native often ignores them.
    fusion = QStyleFactory.create("Fusion")
    if fusion is not None:
        widget.setStyle(fusion)
    palette = widget.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#1a1d24"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#0c0f16"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#12151b"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#e8eaed"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#e8eaed"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#2a313c"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e8eaed"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2a5a6e"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#e8fbff"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#6a7382"))
    widget.setPalette(palette)
    widget.setStyleSheet(SETTINGS_STYLESHEET)
    widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
