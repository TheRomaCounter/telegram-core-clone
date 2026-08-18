import os
import sys
import json
import asyncio
import requests
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QFileDialog)
from PyQt6.QtCore import QThread, pyqtSignal, Qt
import websockets

SERVER_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/ws"

class WebSocketReceiver(QThread):
    message_signal = pyqtSignal(str)

    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.running = True
        self.loop = None
        self.websocket = None

    def run(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.listen())

    async def listen(self):
        url = f"{WS_URL}/{self.user_id}"
        try:
            async with websockets.connect(url) as ws:
                self.websocket = ws
                while self.running:
                    try:
                        message = await ws.recv()
                        self.message_signal.emit(message)
                    except websockets.ConnectionClosed:
                        break
        except Exception:
            pass

    def send_message_sync(self, text):
        if self.websocket and self.loop:
            asyncio.run_coroutine_threadsafe(self.websocket.send(text), self.loop)

    def stop(self):
        self.running = False
        if self.websocket:
            asyncio.run_coroutine_threadsafe(self.websocket.close(), self.loop)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.user_id = None
        self.username = ""
        self.ws_thread = None

        self.setWindowTitle("Telegram Core Client")
        self.setMinimumSize(450, 600)
        
        self.setStyleSheet("""
            QMainWindow { background-color: #0e1621; }
            QLabel { color: #f5f5f5; font-family: 'Segoe UI', sans-serif; font-size: 13px; font-weight: 600; }
            QLineEdit { background-color: #17212b; border: 1px solid #24303f; border-radius: 6px; color: #f5f5f5; padding: 10px; font-size: 14px; }
            QLineEdit:focus { border-color: #5288c1; }
            QTextEdit { background-color: #0e1621; border: 1px solid #24303f; border-radius: 8px; color: #f5f5f5; font-family: 'Segoe UI', sans-serif; font-size: 14px; padding: 10px; }
            QPushButton { background-color: #2481cc; color: #ffffff; font-weight: 700; font-size: 13px; border: none; border-radius: 6px; padding: 10px 16px; }
            QPushButton:hover { background-color: #2a8ece; }
            QPushButton#attachBtn { background-color: #17212b; border: 1px solid #24303f; color: #5288c1; }
            QPushButton#attachBtn:hover { background-color: #202b36; }
        """)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.show_login_screen()

    def show_login_screen(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Telegram Login")
        title.setStyleSheet("font-size: 24px; font-weight: 800; color: #ffffff; margin-bottom: 20px;")
        layout.addWidget(title)

        layout.addWidget(QLabel("ENTER YOUR USERNAME:"))
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("@username")
        layout.addWidget(self.username_input)

        login_btn = QPushButton("Start Messaging")
        login_btn.clicked.connect(self.handle_login)
        layout.addWidget(login_btn)

        self.central_widget.setLayout(layout)

    def handle_login(self):
        username = self.username_input.text().strip()
        if not username:
            return

        try:
            response = requests.post(f"{SERVER_URL}/register", json={"username": username})
            if response.status_code == 201 or response.status_code == 200:
                data = response.json()
                self.user_id = data["id"]
                self.username = data["username"]
                self.show_chat_screen()
        except Exception:
            pass

    def show_chat_screen(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        header = QHBoxLayout()
        header.addWidget(QLabel(f"💬 Chat Room — Authorized as {self.username}"))
        layout.addLayout(header)

        self.chat_area = QTextEdit()
        self.chat_area.setReadOnly(True)
        layout.addWidget(self.chat_area)

        input_layout = QHBoxLayout()
        
        self.attach_btn = QPushButton("📎")
        self.attach_btn.setObjectName("attachBtn")
        self.attach_btn.setFixedWidth(40)
        self.attach_btn.clicked.connect(self.handle_file_upload)
        input_layout.addWidget(self.attach_btn)

        self.msg_input = QLineEdit()
        self.msg_input.setPlaceholderText("Write a message...")
        self.msg_input.returnPressed.connect(self.handle_send_message)
        input_layout.addWidget(self.msg_input)

        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self.handle_send_message)
        input_layout.addWidget(self.send_btn)

        layout.addLayout(input_layout)
        
        new_widget = QWidget()
        new_widget.setLayout(layout)
        self.setCentralWidget(new_widget)

        self.load_message_history()

        self.ws_thread = WebSocketReceiver(self.user_id)
        self.ws_thread.message_signal.connect(self.display_new_message)
        self.ws_thread.start()

    def load_message_history(self):
        try:
            response = requests.get(f"{SERVER_URL}/messages")
            if response.status_code == 200:
                for msg in response.json():
                    if msg["is_file"]:
                        self.chat_area.append(f"📁 {msg['username']}: {msg['content']}")
                    else:
                        self.chat_area.append(f"👤 {msg['username']}: {msg['content']}")
        except Exception:
            pass

    def handle_send_message(self):
        text = self.msg_input.text().strip()
        if not text:
            return
        if self.ws_thread:
            self.ws_thread.send_message_sync(text)
            self.msg_input.clear()

    def handle_file_upload(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File to Upload")
        if not file_path:
            return
        
        file_name = os.path.basename(file_path)
        try:
            with open(file_path, 'rb') as f:
                files = {'file': (file_name, f)}
                requests.post(f"{SERVER_URL}/upload?sender_id={self.user_id}", files=files)
        except Exception:
            pass

    def display_new_message(self, ws_data_str):
        try:
            data = json.loads(ws_data_str)
            if data["is_file"]:
                self.chat_area.append(f"📁 {data['username']}: {data['content']}")
            else:
                self.chat_area.append(f"👤 {data['username']}: {data['content']}")
        except Exception:
            pass

    def closeEvent(self, event):
        if self.ws_thread:
            self.ws_thread.stop()
            self.ws_thread.wait()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
