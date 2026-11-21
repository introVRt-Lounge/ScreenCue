"""Quiet cinema chrome for ScreenCue settings."""

SETTINGS_STYLESHEET = """
QWidget#SettingsRoot {
  background: #1a1d24;
  color: #e8eaed;
  font-size: 13px;
}
QLabel {
  color: #e8eaed;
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
QLineEdit, QSpinBox, QComboBox {
  background: #10131a;
  border: 1px solid #333a46;
  border-radius: 6px;
  padding: 6px 8px;
  color: #e8eaed;
  selection-background-color: #2a5a6e;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
  border-color: #65e5ff;
}
QComboBox QAbstractItemView {
  background: #10131a;
  color: #e8eaed;
  selection-background-color: #2a5a6e;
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
}
QCheckBox::indicator {
  width: 16px;
  height: 16px;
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
  background: transparent;
}
QWidget#StatusStrip {
  background: #12151b;
  border-bottom: 1px solid #2a303a;
}
QLabel#StatusCountdown {
  color: #9aa3b2;
  font-family: Consolas, "Segoe UI";
}
QLabel#SectionTitle {
  font-size: 18px;
  font-weight: 700;
  color: #ffffff;
}
QLabel#Muted {
  color: #9aa3b2;
}
QFrame#PreviewFrame {
  background: #0d1016;
  border: 1px solid #2a303a;
  border-radius: 8px;
}
"""


def apply_settings_theme(widget) -> None:
    widget.setStyleSheet(SETTINGS_STYLESHEET)
