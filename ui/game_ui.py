from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

BUTTON_BG = "#DCD7CD"
BUTTON_HOVER = "#C8C0B0"

def show_province_panel(mw, province_name):
    data = mw.engine.provinces_data.get(province_name) if mw.engine else None
    if not data:
        return
    owner_name = None
    for country_name, country_data in mw.engine.countries_data.items():
        if province_name in country_data.get("provinces", []):
            owner_name = country_name
            break
    is_mine = (owner_name == mw.selected_country)
    army_count = mw.engine.army_positions.get(province_name, {}).get("count", 0) if mw.engine else 0

    panel = QWidget(mw)
    panel.province_panel = True
    panel.setFixedSize(400, 250)
    panel.move(20, mw.height() - 270)
    panel.setStyleSheet("background-color: rgba(32, 35, 40, 220); border: 1px solid #555;")
    layout = QVBoxLayout()
    layout.setSpacing(8)
    panel.setLayout(layout)

    header = QHBoxLayout()
    title = QLabel(province_name.upper())
    title.setFont(QFont("Courier New", 18, QFont.Weight.Bold))
    title.setStyleSheet("color: white; border: none;")
    header.addWidget(title)
    header.addStretch()
    close_btn = QPushButton("✕")
    close_btn.setFixedSize(30, 30)
    close_btn.setFont(QFont("Courier New", 16))
    close_btn.setStyleSheet("QPushButton { background-color: #c44; color: white; border: none; border-radius: 15px; } QPushButton:hover { background-color: #e55; }")
    close_btn.clicked.connect(lambda: mw.close_province_panel(panel))
    header.addWidget(close_btn)
    layout.addLayout(header)
    line = QLabel("─" * 35)
    line.setStyleSheet("color: #888; border: none;")
    layout.addWidget(line)

    info_layout = QVBoxLayout()
    info_layout.setSpacing(4)
    info_layout.addWidget(_info_label(f"Ресурс: {data.get('resource', '—')}"))
    info_layout.addWidget(_info_label(f"Государство: {owner_name or '—'}"))
    info_layout.addWidget(_info_label(f"Дивизий: {army_count}"))
    info_layout.addWidget(_info_label(f"Уровень: {data.get('level', 1)}"))
    layout.addLayout(info_layout)
    layout.addSpacing(10)

    if is_mine:
        btn_layout = QHBoxLayout()
        train_btn = QPushButton("Тренировать войска")
        train_btn.setFont(QFont("Courier New", 14))
        train_btn.setStyleSheet(f"QPushButton {{ background-color: {BUTTON_BG}; color: #282828; border: none; padding: 8px; }} QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}")
        train_btn.clicked.connect(lambda: mw.engine.buy_army(province_name))
        btn_layout.addWidget(train_btn)
        if army_count > 0:
            move_btn = QPushButton("Переместить армию")
            move_btn.setFont(QFont("Courier New", 14))
            move_btn.setStyleSheet(f"QPushButton {{ background-color: {BUTTON_BG}; color: #282828; border: none; padding: 8px; }} QPushButton:hover {{ background-color: {BUTTON_HOVER}; }}")
            move_btn.clicked.connect(lambda: mw.engine.move_army(province_name))
            btn_layout.addWidget(move_btn)
        layout.addLayout(btn_layout)
    else:
        foreign_label = QLabel("Чужая провинция")
        foreign_label.setFont(QFont("Courier New", 14))
        foreign_label.setStyleSheet("color: #888; border: none;")
        layout.addWidget(foreign_label)

    panel.show()

def _info_label(text):
    label = QLabel(text)
    label.setFont(QFont("Courier New", 13))
    label.setStyleSheet("color: #ccc; border: none;")
    return label

def close_province_panel(mw, panel=None):
    if panel:
        panel.deleteLater()
    elif mw.selected_province:
        for child in mw.findChildren(QWidget):
            if hasattr(child, 'province_panel') and child.province_panel:
                child.deleteLater()
    mw.selected_province = None
