import os
import json
from PyQt6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt, QTimer, QEvent
from PyQt6.QtGui import QFont
from game.engine import GameEngine
from ui.menu import build_main_menu, show_scenario_menu, show_country_select
from ui.game_ui import show_province_panel, close_province_panel

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = "#F2EEE4"
DARK = "#282828"
BUTTON_BG = "#DCD7CD"
BUTTON_HOVER = "#C8C0B0"

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Verbrannte Erde")
        self.showFullScreen()
        self.setStyleSheet(f"background-color: {BG};")

        self.engine = None
        self.game_widget = None
        self.selected_year = 1938
        self.selected_country = None
        self.selected_province = None

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        build_main_menu(self)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.engine and self.engine.game_active:
            self.stop_game()

    def eventFilter(self, obj, event):
        if obj == self.game_widget and self.engine and self.engine.game_active and self.engine.screen:
            if event.type() == QEvent.Type.Wheel:
                delta = event.angleDelta().y() / 120.0
                mx, my = event.position().x(), event.position().y()
                cx = self.engine.screen.get_width() / 2
                cy = self.engine.screen.get_height() / 2
                world_x = self.engine.cam_x + (mx - cx) / self.engine.zoom
                world_y = self.engine.cam_y + (my - cy) / self.engine.zoom
                new_zoom = max(0.3, min(3.0, self.engine.zoom + delta * 0.3))
                if new_zoom != self.engine.zoom:
                    self.engine.zoom = new_zoom
                    self.engine.cam_x = world_x - (mx - cx) / self.engine.zoom
                    self.engine.cam_y = world_y - (my - cy) / self.engine.zoom
                return True
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self.engine.drag_start_pos = (event.position().x(), event.position().y())
                self.engine.drag_distance = 0
                self.engine.dragging = True
                self.engine.last_mouse = (event.position().x(), event.position().y())
                self.game_widget.grabMouse()
                return True
            elif event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                self.engine.dragging = False
                self.game_widget.releaseMouse()
                if self.engine.drag_distance < 5:
                    self.engine.handle_click(event.position().x(), event.position().y())
                return True
            elif event.type() == QEvent.Type.MouseMove and self.engine.dragging:
                mx, my = event.position().x(), event.position().y()
                dx = mx - self.engine.last_mouse[0]
                dy = my - self.engine.last_mouse[1]
                self.engine.drag_distance += abs(dx) + abs(dy)
                self.engine.cam_x -= dx * 3.0
                self.engine.cam_y -= dy * 3.0
                self.engine.last_mouse = (mx, my)
                self.engine.clamp_camera()
                return True
        return super().eventFilter(obj, event)

    def new_game(self):
        show_scenario_menu(self)

    def select_year(self, year):
        self.selected_year = year
        show_country_select(self)

    def start_new_game(self, country):
        self.selected_country = country
        self.game_widget = QWidget()
        self.game_widget.setStyleSheet("background-color: #2A2C2C;")
        self.game_widget.setMouseTracking(True)
        self.game_widget.installEventFilter(self)
        self.setCentralWidget(self.game_widget)
        self.engine = GameEngine(self, self.selected_year, country)
        QTimer.singleShot(0, lambda: self.engine.init(self.game_widget))

    def show_province_panel(self, province_name):
        show_province_panel(self, province_name)

    def close_province_panel(self, panel=None):
        close_province_panel(self, panel)

    def stop_game(self):
        if self.engine:
            self.engine.stop()
            self.engine = None
        if self.game_widget:
            self.game_widget.releaseMouse()
        build_main_menu(self)
