import os
import json
from PyQt6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt, QTimer, QEvent
from PyQt6.QtGui import QFont, QPixmap
from game.engine import GameEngine
from ui.menu import build_main_menu, show_scenario_menu, show_country_select
from ui.game_ui import show_province_panel, close_province_panel
from network_client import NetworkClient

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
        self.network = None
        self.selected_year = 1938
        self.selected_country = None
        self.selected_province = None

        # HUD элементы
        self.turn_counter = None
        self.date_label = None
        self.top_panel = None
        self.end_turn_btn = None
        self.econ_btn = None
        self.stats_btn = None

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

        # Подключаемся к серверу
        self.network = NetworkClient()

        # Регистрируемся
        if not self.network.player_id:
            player_id = self.network.register("Player")
            if not player_id:
                print("❌ Не удалось зарегистрироваться на сервере")
                return
            print(f"✅ Зарегистрирован: {player_id}")

        # Создаём игру
        game_id = self.network.create_game(year=self.selected_year)
        if not game_id:
            print("❌ Не удалось создать игру")
            return
        print(f"✅ Игра создана: {game_id}")

        # Включаем ботов
        self.network.enable_bots()
        print("✅ Боты включены")

        # Присоединяемся
        self.network.join_game(game_id, country)
        print(f"✅ Присоединился как {country}")

        # Запускаем игру на сервере
        self.network._req('POST', f'/api/game/{game_id}/start', json={"player_id": self.network.player_id})
        print("✅ Игра запущена")

        self.game_widget = QWidget()
        self.game_widget.setStyleSheet("background-color: #2A2C2C;")
        self.game_widget.setMouseTracking(True)
        self.game_widget.installEventFilter(self)
        self.setCentralWidget(self.game_widget)

        self.engine = GameEngine(self, self.selected_year, country)
        QTimer.singleShot(0, lambda: self.engine.init(self.game_widget))

        self._setup_game_hud()

    def _setup_game_hud(self):
        # Верхняя панель
        self.top_panel = QWidget(self)
        self.top_panel.setFixedSize(self.width(), 70)
        self.top_panel.move(0, 0)
        self.top_panel.setStyleSheet("background-color: rgba(40, 42, 48, 230); border-bottom: 2px solid #555;")
        self.top_panel.show()

        panel_layout = QHBoxLayout()
        panel_layout.setContentsMargins(15, 5, 15, 5)
        panel_layout.setSpacing(15)
        self.top_panel.setLayout(panel_layout)

        flag_path = os.path.join(BASE_DIR, "images/flags", f"{self.selected_country}.png")
        flag_label = QLabel()
        flag_label.setFixedSize(70, 50)
        if os.path.exists(flag_path):
            flag_label.setPixmap(QPixmap(flag_path).scaled(70, 50, Qt.AspectRatioMode.KeepAspectRatio,
                                                           Qt.TransformationMode.SmoothTransformation))
        else:
            flag_label.setText(self.selected_country[:3].upper())
            flag_label.setFont(QFont("Courier New", 13, QFont.Weight.Bold))
            flag_label.setStyleSheet("color: white; border: none;")
        panel_layout.addWidget(flag_label)

        country_label = QLabel(self.selected_country.upper())
        country_label.setFont(QFont("Courier New", 16, QFont.Weight.Bold))
        country_label.setStyleSheet("color: white; border: none;")
        panel_layout.addWidget(country_label)
        panel_layout.addStretch()

        self.date_label = QLabel("1 Января 1938", self)
        self.date_label.setFont(QFont("Courier New", 13))
        self.date_label.setStyleSheet("color: #aaa; border: none;")
        self.date_label.move(20, self.height() - 100)
        self.date_label.show()

        self.turn_counter = QLabel("Ход: 1", self)
        self.turn_counter.setFont(QFont("Courier New", 16, QFont.Weight.Bold))
        self.turn_counter.setStyleSheet(
            "color: white; background-color: rgba(0, 0, 0, 160); padding: 8px 15px; border-radius: 4px;")
        self.turn_counter.move(20, self.height() - 60)
        self.turn_counter.show()

        self.econ_btn = QPushButton(" Экономика")
        self.econ_btn.setFont(QFont("Courier New", 13))
        self.econ_btn.setFixedSize(160, 38)
        self.econ_btn.setStyleSheet(f"""
            QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; border-radius: 4px; }}
            QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
        """)
        self.econ_btn.clicked.connect(self.show_economy_panel)
        panel_layout.addWidget(self.econ_btn)

        self.stats_btn = QPushButton("📊 Статистика")
        self.stats_btn.setFont(QFont("Courier New", 13))
        self.stats_btn.setFixedSize(180, 38)
        self.stats_btn.setStyleSheet(f"""
            QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; border-radius: 4px; }}
            QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
        """)
        self.stats_btn.clicked.connect(self.show_stats_panel)
        panel_layout.addWidget(self.stats_btn)

        self.end_turn_btn = QPushButton("Завершить ход", self)
        self.end_turn_btn.setFont(QFont("Courier New", 16, QFont.Weight.Bold))
        self.end_turn_btn.setFixedSize(250, 60)
        self.end_turn_btn.setStyleSheet("""
            QPushButton { background-color: #c44; color: white; border: none; border-radius: 5px; }
            QPushButton:hover { background-color: #e55; }
        """)
        self.end_turn_btn.clicked.connect(self.engine.end_turn)
        self.end_turn_btn.move(self.width() - 270, self.height() - 80)
        self.end_turn_btn.show()

    def show_stats_panel(self):
        if not self.engine: return
        panel = QWidget(self)
        panel.setFixedSize(600, 500)
        panel.move((self.width() - 600) // 2, (self.height() - 500) // 2)
        panel.setStyleSheet("background-color: rgba(28, 30, 34, 240); border: 1px solid #555;")
        layout = QVBoxLayout()
        layout.setSpacing(8)
        panel.setLayout(layout)

        title = QLabel(f"СТАТИСТИКА — {self.selected_country.upper()}")
        title.setFont(QFont("Courier New", 22, QFont.Weight.Bold))
        title.setStyleSheet("color: white; border: none;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(QLabel("─" * 50, styleSheet="color: #888; border: none;"))

        country_data = self.engine.countries_data.get(self.selected_country, {})
        provinces = country_data.get("provinces", [])
        layout.addWidget(
            QLabel(f"Провинций: {len(provinces)}", styleSheet="color: #ccc; border: none; font: 14px Courier New;"))

        prov_text = ", ".join(provinces[:20]) + (f"\n... и ещё {len(provinces) - 20}" if len(provinces) > 20 else "")
        layout.addWidget(
            QLabel(prov_text, styleSheet="color: #aaa; border: none; font: 11px Courier New;", wordWrap=True))
        layout.addWidget(QLabel("─" * 50, styleSheet="color: #888; border: none;"))
        layout.addWidget(QLabel(f"Столица: {country_data.get('capital', '—')}",
                                styleSheet="color: #ccc; border: none; font: 14px Courier New;"))

        economy = {}
        if self.network:
            state = self.network.get_game_state()
            if state:
                economy = state.get('map_state', {}).get('economies', {}).get(self.network.player_id, {})

        res_label = QLabel(
            f"💰 Золото: {economy.get('gold', 0)}\n"
            f"🌾 Пшеница: {int(economy.get('wheat', 0))}\n"
            f"🔩 Металл: {int(economy.get('metal', 0))}\n"
            f" Дерево: {int(economy.get('wood', 0))}\n"
            f" Уголь: {int(economy.get('coal', 0))}\n"
            f"🛢 Нефть: {int(economy.get('oil', 0))}"
        )
        res_label.setFont(QFont("Courier New", 13))
        res_label.setStyleSheet("color: #ccc; border: none;")
        layout.addWidget(res_label)
        layout.addStretch()

        close_btn = QPushButton("Закрыть")
        close_btn.setFont(QFont("Courier New", 14))
        close_btn.setFixedSize(200, 40)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; border-radius: 5px; }}
            QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
        """)
        close_btn.clicked.connect(panel.deleteLater)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        panel.show()

    def show_economy_panel(self):
        if not self.engine: return
        panel = QWidget(self)
        panel.setFixedSize(400, 300)
        panel.move((self.width() - 400) // 2, (self.height() - 300) // 2)
        panel.setStyleSheet("background-color: rgba(28, 30, 34, 240); border: 1px solid #555;")
        layout = QVBoxLayout()
        layout.setSpacing(8)
        panel.setLayout(layout)

        layout.addWidget(QLabel("ЭКОНОМИКА", font=QFont("Courier New", 22, QFont.Weight.Bold),
                                styleSheet="color: white; border: none;", alignment=Qt.AlignmentFlag.AlignCenter))
        layout.addWidget(QLabel("─" * 35, styleSheet="color: #888; border: none;"))

        economy = {}
        if self.network:
            state = self.network.get_game_state()
            if state:
                economy = state.get('map_state', {}).get('economies', {}).get(self.network.player_id, {})

        layout.addWidget(QLabel(f"💰 Золото: {economy.get('gold', 0)}", font=QFont("Courier New", 18, QFont.Weight.Bold),
                                styleSheet="color: gold; border: none;"))
        layout.addWidget(QLabel(f"️ Всего дивизий: {economy.get('army_count', 0)}", font=QFont("Courier New", 14),
                                styleSheet="color: #ccc; border: none;"))
        layout.addWidget(QLabel("Стоимость найма: 50 золота", font=QFont("Courier New", 12),
                                styleSheet="color: #aaa; border: none;"))
        layout.addStretch()

        close_btn = QPushButton("Закрыть")
        close_btn.setFont(QFont("Courier New", 14))
        close_btn.setFixedSize(200, 40)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; border-radius: 5px; }}
            QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
        """)
        close_btn.clicked.connect(panel.deleteLater)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        panel.show()

    def show_province_panel(self, province_name):
        show_province_panel(self, province_name)

    def close_province_panel(self, panel=None):
        close_province_panel(self, panel)

    def stop_game(self):
        if self.engine:
            self.engine.stop()
            self.engine = None
        if self.network:
            self.network.close()
            self.network = None
        if self.game_widget:
            self.game_widget.releaseMouse()

        # Скрываем все элементы HUD
        for attr in ['end_turn_btn', 'turn_counter', 'date_label', 'top_panel']:
            if hasattr(self, attr) and getattr(self, attr):
                try:
                    getattr(self, attr).clicked.disconnect()
                except:
                    pass
                getattr(self, attr).hide()

        self.end_turn_btn = None
        self.turn_counter = None
        self.date_label = None
        self.top_panel = None

        build_main_menu(self)
