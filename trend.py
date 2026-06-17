import sys
import os
import random
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
import pygame
import cv2
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QDesktopWidget
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QImage, QPixmap

# --- KONFIGURASI TIMELINE ---
LYRICS_TIMELINE = [
    {"time": 0.2, "text": "'Cuz I always had a vision of us standing like this"},
    {"time": 2.5, "text": "All pressed up in the bathroom line"},
    {"time": 6.0, "text": "You're looking like an angel on the walls of Versailles"},
    {"time": 10.5, "text": "The most alive I've ever been"},
    {"time": 13.5, "text": "But kiss me and I might..."},
    {"time": 17.5, "text": "kiss me and I might..."},
    {"time": 19.5, "text": "kiss me and I might..."},
]

# Kemunculan video dari folder assets (ditampilkan di tengah)
VIDEO_TIMELINE = [
    {"time": 2.5, "path": "assets/video 1.mp4"},
    {"time": 9.5, "path": "assets/video 2.mp4"}
]

# Waktu kapan layar berubah menjadi hitam dengan tulisan "DROP" (dalam detik)
DROP_TIME = 24.5
# Waktu tulisan berubah menjadi "DROP DEAD" (dalam detik)
DROP_DEAD_TIME = 25

# Kecepatan kedip hitam-putih pada jendela lirik (dalam ms)
BLINK_SPEED_MS = 250
# Kecepatan efek ketik (dalam ms per huruf)
TYPE_SPEED_MS = 40
# Kecepatan lirik/video melayang ke atas (semakin besar semakin cepat)
SCROLL_SPEED = 3 

class LyricWindow(QWidget):
    def __init__(self, text, x, y):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        
        self.layout = QVBoxLayout()
        self.label = QLabel("")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setWordWrap(True) 
        self.label.setFont(QFont("Arial", 22, QFont.Bold))
        self.layout.addWidget(self.label)
        self.setLayout(self.layout)
        
        self.setFixedSize(400, 400)
        self.move(x, y)
        
        self.is_black = False
        self.update_colors()
        
        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self.toggle_color)
        self.blink_timer.start(BLINK_SPEED_MS)
        
        self.full_text = text
        self.current_text = ""
        self.char_idx = 0
        
        self.type_timer = QTimer(self)
        self.type_timer.timeout.connect(self.type_next_char)
        self.type_timer.start(TYPE_SPEED_MS)
        
    def type_next_char(self):
        if self.char_idx < len(self.full_text):
            self.current_text += self.full_text[self.char_idx]
            self.label.setText(self.current_text.upper())
            self.char_idx += 1
        else:
            self.type_timer.stop()
        
    def toggle_color(self):
        self.is_black = not self.is_black
        self.update_colors()
        
    def update_colors(self):
        if self.is_black:
            self.setStyleSheet("background-color: black; color: white;")
        else:
            self.setStyleSheet("background-color: white; color: black;")


class VideoWindow(QWidget):
    def __init__(self, video_path, x, y):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.label = QLabel()
        self.label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.label)
        self.setLayout(self.layout)
        
        self.setFixedSize(400, 400)
        self.move(x, y)
        
        self.setStyleSheet("background-color: black; border: 5px solid white;")
        
        full_path = os.path.abspath(os.path.join(os.path.dirname(__file__), video_path))
        
        # Membaca video menggunakan OpenCV (Lebih stabil di Windows)
        self.cap = cv2.VideoCapture(full_path)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)
        self.timer.start(33) # 30 FPS
        
    def next_frame(self):
        ret, frame = self.cap.read()
        if ret:
            # Konversi warna dari BGR ke RGB
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = frame.shape
            bytes_per_line = ch * w
            qimg = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qimg)
            self.label.setPixmap(pixmap.scaled(400, 400, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            # Loop video jika habis
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            
    def closeEvent(self, event):
        self.cap.release()
        super().closeEvent(event)


class DropWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.showFullScreen()
        self.setStyleSheet("background-color: black; color: white;")
        
        self.layout = QVBoxLayout()
        self.label = QLabel("DROP")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setFont(QFont("Arial", 120, QFont.Bold))
        self.layout.addWidget(self.label)
        self.setLayout(self.layout)
        
    def show_drop_dead(self):
        self.label.setText("DROP DEAD")


class Controller(QWidget):
    def __init__(self):
        super().__init__()
        self.windows = []
        self.current_lyric_idx = 0
        self.current_video_idx = 0
        self.drop_triggered = False
        self.drop_dead_triggered = False
        
        self.screen = QDesktopWidget().screenGeometry()
        
        self.start_music()
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_timeline)
        self.timer.start(50) 
        
        self.scroll_timer = QTimer(self)
        self.scroll_timer.timeout.connect(self.scroll_windows)
        self.scroll_timer.start(16)
        
    def scroll_windows(self):
        for win in self.windows:
            win.move(win.x(), win.y() - SCROLL_SPEED)
            
    def start_music(self):
        pygame.mixer.init()
        music_path = os.path.join(os.path.dirname(__file__), "assets", "music.mp3")
        
        if os.path.exists(music_path):
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.play()
        else:
            self.dummy_start_time = pygame.time.get_ticks()
            
    def get_current_time(self):
        if pygame.mixer.music.get_busy():
            return pygame.mixer.music.get_pos() / 1000.0 
        elif not os.path.exists(os.path.join(os.path.dirname(__file__), "assets", "music.mp3")):
            return (pygame.time.get_ticks() - self.dummy_start_time) / 1000.0
        return 0.0
            
    def check_timeline(self):
        current_time = self.get_current_time()
        
        if current_time == 0.0 and self.drop_dead_triggered:
            return
            
        start_y = self.screen.height() - 50
        
        if self.current_lyric_idx < len(LYRICS_TIMELINE):
            lyric_data = LYRICS_TIMELINE[self.current_lyric_idx]
            if current_time >= lyric_data["time"]:
                margin = 100
                if self.current_lyric_idx % 2 == 0:
                    start_x = margin # Kiri
                else:
                    start_x = self.screen.width() - 400 - margin # Kanan
                
                win = LyricWindow(lyric_data["text"], start_x, start_y)
                win.show()
                self.windows.append(win)
                self.current_lyric_idx += 1
                
        if self.current_video_idx < len(VIDEO_TIMELINE):
            vid_data = VIDEO_TIMELINE[self.current_video_idx]
            if current_time >= vid_data["time"]:
                start_x = (self.screen.width() - 400) // 2
                
                win = VideoWindow(vid_data["path"], start_x, start_y)
                win.show()
                self.windows.append(win)
                self.current_video_idx += 1
                
        if not self.drop_triggered and current_time >= DROP_TIME:
            self.drop_triggered = True
            self.scroll_timer.stop()
            for win in self.windows:
                win.close()
            self.windows.clear()
            
            self.drop_window = DropWindow()
            self.drop_window.show()
            
        if self.drop_triggered and not self.drop_dead_triggered and current_time >= DROP_DEAD_TIME:
            self.drop_dead_triggered = True
            self.drop_window.show_drop_dead()
            
        if self.drop_dead_triggered and current_time >= DROP_DEAD_TIME + 4.0:
            QApplication.quit()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    controller = Controller()
    controller.hide()
    sys.exit(app.exec_())
