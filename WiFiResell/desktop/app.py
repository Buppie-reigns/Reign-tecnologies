"""WiFiResell Windows desktop app — portable Hosted Network + ICS edition."""
from __future__ import annotations

import ctypes
import sys
from PySide6.QtWidgets import (
    QApplication, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)
from hotspot_engine import WindowsHotspotEngine


def relaunch_as_admin():
    if sys.platform != "win32":
        return False
    try:
        if ctypes.windll.shell32.IsUserAnAdmin():
            return False
        params = " ".join(f'"{arg}"' for arg in sys.argv)
        result = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, params, None, 1
        )
        if result > 32:
            raise SystemExit(0)
        return True
    except SystemExit:
        raise
    except Exception:
        return False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.engine = WindowsHotspotEngine()
        self.setWindowTitle("WiFiResell | Reigns Technology")
        self.setMinimumSize(760, 560)
        self.setStyleSheet("""
            QWidget { background:#f4f6fb; color:#182230; font-family:Segoe UI; font-size:14px; }
            QFrame#panel { background:white; border:1px solid #e5eaf2; border-radius:14px; }
            QLabel#brand { color:#18294a; font-size:25px; font-weight:800; }
            QLabel#muted { color:#748094; }
            QLineEdit { background:white; border:1px solid #dce3ee; border-radius:8px; padding:11px; }
            QPushButton { border:0; border-radius:9px; padding:12px 18px; font-weight:700; }
            QPushButton#start { background:#356df3; color:white; }
            QPushButton#stop { background:#e9edf5; color:#344258; }
            QPushButton#refresh { background:#edf2ff; color:#315fcf; }
        """)
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(30, 28, 30, 28)
        layout.setSpacing(18)
        title = QLabel("WiFiResell")
        title.setObjectName("brand")
        subtitle = QLabel("Internet hotspot management · Reigns Technology")
        subtitle.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        panel = QFrame()
        panel.setObjectName("panel")
        form = QFormLayout(panel)
        form.setContentsMargins(24, 24, 24, 24)
        form.setSpacing(14)
        self.ssid = QLineEdit("Reigns-WiFi")
        self.ssid.setMaxLength(32)
        self.password = QLineEdit()
        self.password.setPlaceholderText("At least 8 characters")
        self.password.setEchoMode(QLineEdit.Password)
        form.addRow("Wi-Fi network name", self.ssid)
        form.addRow("Wi-Fi password", self.password)
        layout.addWidget(panel)

        buttons = QHBoxLayout()
        start = QPushButton("Start Hotspot")
        start.setObjectName("start")
        stop = QPushButton("Stop Hotspot")
        stop.setObjectName("stop")
        refresh = QPushButton("Refresh status")
        refresh.setObjectName("refresh")
        start.clicked.connect(self.start_hotspot)
        stop.clicked.connect(self.stop_hotspot)
        refresh.clicked.connect(self.refresh_status)
        buttons.addWidget(start)
        buttons.addWidget(stop)
        buttons.addWidget(refresh)
        layout.addLayout(buttons)

        status_panel = QFrame()
        status_panel.setObjectName("panel")
        status_layout = QVBoxLayout(status_panel)
        status_layout.setContentsMargins(24, 20, 24, 20)
        label = QLabel("HOTSPOT STATUS")
        label.setObjectName("muted")
        self.status_text = QLabel("Not checked yet")
        self.status_text.setStyleSheet("font-size:18px;font-weight:700;")
        self.clients_text = QLabel("Connected devices: —")
        self.clients_text.setObjectName("muted")
        status_layout.addWidget(label)
        status_layout.addWidget(self.status_text)
        status_layout.addWidget(self.clients_text)
        layout.addWidget(status_panel)

        note = QLabel(
            "This build uses Windows WLAN Hosted Network and Internet Connection "
            "Sharing when supported by your Wi-Fi driver. Start MyPublicWiFi only "
            "after stopping it here, and stop it before switching back."
        )
        note.setWordWrap(True)
        note.setObjectName("muted")
        layout.addWidget(note)
        layout.addStretch(1)
        self.setCentralWidget(root)

    def show_result(self, result):
        self.status_text.setText(result.message)
        if result.client_count is not None:
            self.clients_text.setText(f"Connected devices: {result.client_count}")
        if not result.success:
            QMessageBox.warning(self, "WiFiResell", result.message)

    def start_hotspot(self):
        self.status_text.setText("Starting hotspot and configuring internet sharing…")
        QApplication.processEvents()
        self.show_result(self.engine.start(self.ssid.text(), self.password.text()))

    def stop_hotspot(self):
        self.status_text.setText("Stopping hotspot…")
        QApplication.processEvents()
        self.show_result(self.engine.stop())

    def refresh_status(self):
        self.show_result(self.engine.status())


def main():
    if sys.platform == "win32" and not ctypes.windll.shell32.IsUserAnAdmin():
        relaunch_as_admin()
        return
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
