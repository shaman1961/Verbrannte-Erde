import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QGridLayout
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPixmap
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = "#F2EEE4"
DARK = "#282828"
BUTTON_BG = "#DCD7CD"
BUTTON_HOVER = "#C8C0B0"

def get_available_scenarios():
    scenarios_dir = os.path.join(BASE_DIR, "data", "scenarios")
    if not os.path.exists(scenarios_dir):
        return [1938, 1941]
    years = []
    for folder in os.listdir(scenarios_dir):
        folder_path = os.path.join(scenarios_dir, folder)
        if os.path.isdir(folder_path):
            prov = os.path.join(folder_path, "provinces.json")
            count = os.path.join(folder_path, "countries.json")
            if os.path.exists(prov) and os.path.exists(count):
                try:
                    years.append(int(folder))
                except ValueError:
                    pass
    return sorted(years) if years else [1938, 1941]

def build_main_menu(mw):
    if mw.game_widget:
        mw.game_widget.deleteLater()
        mw.game_widget = None

    menu = QWidget()
    mw.setCentralWidget(menu)
    layout = QVBoxLayout()
    layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.setSpacing(15)
    menu.setLayout(layout)

    title = QLabel("VERBRANNTE ERDE")
    title.setFont(QFont("Courier New", 36, QFont.Weight.Bold))
    title.setStyleSheet(f"color: {DARK};")
    title.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(title)

    subtitle = QLabel("Военно-стратегический симулятор")
    subtitle.setFont(QFont("Courier New", 14))
    subtitle.setStyleSheet(f"color: {DARK};")
    subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(subtitle)
    layout.addSpacing(30)

    for text, slot in [("Новая игра", mw.new_game),
                       ("Мультиплеер", lambda: print("Мультиплеер")),
                       ("Выход", mw.close)]:
        btn = QPushButton(text)
        btn.setFont(QFont("Courier New", 18))
        btn.setFixedSize(350, 50)
        btn.setStyleSheet(f"""
            QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; }}
            QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
        """)
        btn.clicked.connect(slot)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)

def show_scenario_menu(mw):
    menu = QWidget()
    mw.setCentralWidget(menu)
    layout = QVBoxLayout()
    layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.setSpacing(15)
    menu.setLayout(layout)

    title = QLabel("ДОСТУПНЫЕ СЦЕНАРИИ")
    title.setFont(QFont("Courier New", 36, QFont.Weight.Bold))
    title.setStyleSheet(f"color: {DARK};")
    title.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(title)
    layout.addSpacing(30)

    scenarios = get_available_scenarios()
    for year in scenarios:
        btn = QPushButton(f"НАЧАТЬ КАМПАНИЮ {year}")
        btn.setFont(QFont("Courier New", 18))
        btn.setFixedSize(450, 50)
        btn.setStyleSheet(f"""
            QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; }}
            QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
        """)
        btn.clicked.connect(lambda checked, y=year: mw.select_year(y))
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)

    layout.addSpacing(20)
    back = QPushButton("< НАЗАД")
    back.setFont(QFont("Courier New", 18))
    back.setFixedSize(250, 50)
    back.setStyleSheet(f"""
        QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; }}
        QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
    """)
    back.clicked.connect(lambda: build_main_menu(mw))
    layout.addWidget(back, alignment=Qt.AlignmentFlag.AlignCenter)

def show_country_select(mw):
    scenario_dir = os.path.join(BASE_DIR, "data", "scenarios", str(mw.selected_year))
    with open(os.path.join(scenario_dir, "countries.json"), "r", encoding="utf-8") as f:
        countries_data = json.load(f)
    countries = list(countries_data.keys())

    menu = QWidget()
    mw.setCentralWidget(menu)
    layout = QVBoxLayout()
    layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    menu.setLayout(layout)

    title = QLabel(f"ВЫБОР СТРАНЫ — {mw.selected_year}")
    title.setFont(QFont("Courier New", 28, QFont.Weight.Bold))
    title.setStyleSheet(f"color: {DARK};")
    title.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(title)
    layout.addSpacing(20)

    grid = QGridLayout()
    grid.setSpacing(10)
    cols = 6
    for i, country in enumerate(countries):
        block = QVBoxLayout()
        block.setSpacing(5)
        block.setAlignment(Qt.AlignmentFlag.AlignCenter)
        flag_path = os.path.join(BASE_DIR, "images/flags", f"{country}.png")
        flag_label = QLabel()
        flag_label.setFixedSize(120, 75)
        flag_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if os.path.exists(flag_path):
            flag_label.setPixmap(QPixmap(flag_path).scaled(120, 75, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            flag_label.setText(country[:3])
            flag_label.setFont(QFont("Courier New", 12))
            flag_label.setStyleSheet(f"color: {DARK};")
        block.addWidget(flag_label, alignment=Qt.AlignmentFlag.AlignCenter)
        btn = QPushButton(country)
        btn.setFont(QFont("Courier New", 14))
        btn.setFixedSize(200, 35)
        btn.setStyleSheet(f"""
            QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; }}
            QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
        """)
        btn.clicked.connect(lambda checked, c=country: mw.start_new_game(c))
        block.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)
        grid.addLayout(block, i // cols, i % cols)

    layout.addLayout(grid)
    layout.addSpacing(20)
    back = QPushButton("< НАЗАД")
    back.setFont(QFont("Courier New", 18))
    back.setFixedSize(250, 50)
    back.setStyleSheet(f"""
        QPushButton {{ background-color: {BUTTON_BG}; color: {DARK}; border: none; }}
        QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}
    """)
    back.clicked.connect(lambda: show_scenario_menu(mw))
    layout.addWidget(back, alignment=Qt.AlignmentFlag.AlignCenter)
