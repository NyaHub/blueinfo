import sys
import subprocess
import re
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QListWidget, QLabel, 
                             QFrame, QGraphicsDropShadowEffect)
from PyQt6.QtCore import Qt, QPoint, QTimer
from PyQt6.QtGui import QColor, QPalette, QIcon

import os

def resource_path(relative_path):
    """ Получает абсолютный путь к ресурсам, работает для dev и для PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

class MaterialButton(QPushButton):
    def __init__(self, text, primary=False):
        super().__init__(text)
        if primary:
            self.setObjectName("primaryBtn")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(8)
        shadow.setXOffset(0)
        shadow.setYOffset(2)
        shadow.setColor(QColor(0, 0, 0, 40))
        self.setGraphicsEffect(shadow)

class BluetoothManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bluetooth Manager")
        self.setWindowIcon(QIcon(resource_path("icon.png")))
        self.setMinimumSize(800, 550)
        
        self.scan_process = None
        self.is_scanning = False
        self.scan_timer = QTimer()
        self.scan_timer.timeout.connect(self.load_devices)

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.outer_layout = QVBoxLayout()
        self.outer_layout.setContentsMargins(10, 10, 10, 10)
        
        self.main_frame = QFrame()
        self.main_frame.setObjectName("mainFrame")
        self.outer_layout.addWidget(self.main_frame)
        
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.central_widget.setLayout(self.outer_layout)

        window_shadow = QGraphicsDropShadowEffect()
        window_shadow.setBlurRadius(15)
        window_shadow.setColor(QColor(0, 0, 0, 80))
        window_shadow.setOffset(0, 0)
        self.main_frame.setGraphicsEffect(window_shadow)

        self.content_layout = QVBoxLayout(self.main_frame)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)

        self.title_bar = QFrame()
        self.title_bar.setFixedHeight(45)
        self.title_bar.setObjectName("titleBar")
        title_layout = QHBoxLayout(self.title_bar)
        title_layout.setContentsMargins(15, 0, 10, 0)

        self.title_label = QLabel("Bluetooth Manager")
        self.title_label.setStyleSheet("font-weight: bold; font-size: 13px; letter-spacing: 0.5px;")
        
        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(30, 30)
        self.btn_close.setObjectName("closeBtn")
        self.btn_close.clicked.connect(self.close)

        self.btn_min = QPushButton("—")
        self.btn_min.setFixedSize(30, 30)
        self.btn_min.setObjectName("minBtn")
        self.btn_min.clicked.connect(self.showMinimized)

        title_layout.addWidget(self.title_label)
        title_layout.addStretch()
        title_layout.addWidget(self.btn_min)
        title_layout.addWidget(self.btn_close)
        
        self.content_layout.addWidget(self.title_bar)

        self.body_layout = QHBoxLayout()
        self.body_layout.setContentsMargins(20, 20, 20, 20)
        self.body_layout.setSpacing(20)
        
        self.left_layout = QVBoxLayout()
        self.left_layout.addWidget(QLabel("УСТРОЙСТВА"))
        
        self.device_list = QListWidget()
        self.device_list.setFrameShape(QFrame.Shape.NoFrame)
        self.device_list.itemClicked.connect(self.show_device_info)
        self.left_layout.addWidget(self.device_list)
        
        self.scan_btn = MaterialButton("НАЧАТЬ СКАН")
        self.scan_btn.clicked.connect(self.toggle_scan)
        self.left_layout.addWidget(self.scan_btn)

        self.refresh_btn = MaterialButton("ОБНОВИТЬ СПИСОК")
        self.refresh_btn.clicked.connect(self.load_devices)
        self.left_layout.addWidget(self.refresh_btn)

        self.card = QFrame()
        self.card.setObjectName("card")
        self.card_layout = QVBoxLayout(self.card)
        self.card_layout.setContentsMargins(25, 25, 25, 25)
        self.card_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.info_title = QLabel("Выберите устройство")
        self.info_title.setWordWrap(True)
        self.info_title.setStyleSheet("font-size: 20px; font-weight: 500;")
        self.card_layout.addWidget(self.info_title)

        self.details_label = QLabel("")
        self.details_label.setWordWrap(True)
        self.card_layout.addWidget(self.details_label)

        self.card_layout.addStretch()
        self.connect_btn = MaterialButton("ПОДКЛЮЧИТЬ", primary=True)
        self.connect_btn.clicked.connect(lambda: self.manage_device("connect"))
        self.card_layout.addWidget(self.connect_btn)

        self.disconnect_btn = MaterialButton("ОТКЛЮЧИТЬ")
        self.disconnect_btn.clicked.connect(lambda: self.manage_device("disconnect"))
        self.card_layout.addWidget(self.disconnect_btn)

        self.body_layout.addLayout(self.left_layout, 1)
        self.body_layout.addWidget(self.card, 1)
        self.content_layout.addLayout(self.body_layout)

        self._drag_pos = QPoint()

        self.apply_styles()
        self.load_devices()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def apply_styles(self):
        palette = self.palette()
        bg = palette.color(QPalette.ColorRole.Window).name()
        text = palette.color(QPalette.ColorRole.WindowText).name()
        base = palette.color(QPalette.ColorRole.Base).name()
        high = palette.color(QPalette.ColorRole.Highlight).name()

        self.setStyleSheet(f"""
            #mainFrame {{ background-color: {bg}; border-radius: 12px; }}
            #titleBar {{ background-color: rgba(128, 128, 128, 15); border-top-left-radius: 12px; border-top-right-radius: 12px; }}
            #closeBtn, #minBtn {{ border: none; background: transparent; border-radius: 15px; font-size: 14px; color: {text}; }}
            #closeBtn:hover {{ background-color: #e74c3c; color: white; }}
            #minBtn:hover {{ background-color: rgba(128, 128, 128, 30); }}
            
            QListWidget {{ background-color: {base}; border-radius: 8px; color: {text}; }}
            QListWidget::item {{ padding: 12px; border-radius: 6px; }}
            QListWidget::item:selected {{ background-color: {high}; color: white; }}
            
            #card {{ background-color: {base}; border-radius: 12px; border: 1px solid rgba(128, 128, 128, 30); }}
            QPushButton {{ background-color: {bg}; border: 1px solid rgba(128, 128, 128, 50); padding: 10px; border-radius: 6px; font-weight: bold; color: {text}; }}
            #primaryBtn {{ background-color: {high}; color: white; border: none; }}
        """)

    def run_bt_command(self, args):
        try:
            return subprocess.run(["bluetoothctl"] + args, capture_output=True, text=True, timeout=5).stdout
        except: return ""

    def toggle_scan(self):
        if not self.is_scanning:
            try:
                self.scan_process = subprocess.Popen(
                    ["bluetoothctl"], 
                    stdin=subprocess.PIPE, 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.PIPE, 
                    text=True
                )
                self.scan_process.stdin.write("scan on\n")
                self.scan_process.stdin.flush()
                
                self.is_scanning = True
                self.scan_btn.setText("ОСТАНОВИТЬ ПОИСК")
                self.scan_btn.setStyleSheet("background-color: #e74c3c; color: white; border: none;")
                
                self.scan_timer.start(3000)
            except Exception as e:
                print(f"Ошибка сканирования: {e}")
        else:
            self.stop_scan()

    def stop_scan(self):
        if self.scan_process:
            try:
                self.scan_process.stdin.write("scan off\n")
                self.scan_process.stdin.write("exit\n")
                self.scan_process.stdin.flush()
                self.scan_process.terminate()
            except: pass
            self.scan_process = None

        self.is_scanning = False
        self.scan_timer.stop()
        self.scan_btn.setText("НАЧАТЬ СКАН")
        self.apply_styles()

    def load_devices(self):
        current_mac = self.get_selected_mac()
        
        self.device_list.clear()
        output = self.run_bt_command(["devices"])
        devices = re.findall(r"Device\s+((?:[0-9A-F]{2}:){5}[0-9A-F]{2})\s+(.*)", output)
        
        for mac, name in devices:
            item_text = f"{name} [{mac}]"
            self.device_list.addItem(item_text)
            if current_mac and mac == current_mac:
                self.device_list.setCurrentRow(self.device_list.count() - 1)

    def show_device_info(self):
        mac = self.get_selected_mac()
        if not mac: return
        
        raw_info = self.run_bt_command(["info", mac])
        info = self.parse_info(raw_info)
        
        name = self.device_list.currentItem().text().split(' [')[0]
        self.info_title.setText(name)
        self.details_label.setText(
            f"<div style='line-height: 160%;'>"
            f"<b>MAC:</b> <span style='color: gray;'>{mac}</span><br>"
            f"<b>Подключено:</b> {info['Connected']}<br>"
            f"<b>В паре:</b> {info['Paired']}<br>"
            f"<b>Доверенное:</b> {info['Trusted']}<br>"
            f"<b>Заряд:</b> <span style='font-size: 18px; color: #4CAF50;'>{info['Battery']}</span>"
            f"</div>"
        )

    def get_selected_mac(self):
        item = self.device_list.currentItem()
        if item:
            match = re.search(r"\[(.*?)\]", item.text())
            return match.group(1) if match else None
        return None

    def parse_info(self, raw_text):
        data = {}
        for key in ["Paired", "Trusted", "Blocked", "Connected"]:
            match = re.search(fr"{key}:\s+(yes|no)", raw_text)
            data[key] = "Да" if (match and match.group(1) == "yes") else "Нет"
        
        battery_match = re.search(r"Battery Percentage:.*?\((\d+)\)", raw_text)
        data["Battery"] = f"{battery_match.group(1)}%" if battery_match else "-"
        return data

    def manage_device(self, action):
        mac = self.get_selected_mac()
        if mac:
            self.run_bt_command([action, mac])
            QTimer.singleShot(500, self.show_device_info)

    def closeEvent(self, event):
        self.stop_scan()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion") 
    window = BluetoothManager()
    window.show()
    sys.exit(app.exec())