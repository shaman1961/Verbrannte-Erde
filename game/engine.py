"""Игровой движок: Pygame, камера, отрисовка, взаимодействие с сервером"""
import os
import json
import pygame
from PyQt6.QtCore import QTimer
from ui.map_renderer import draw_map, draw_provinces, draw_country_labels, draw_armies, precompute_country_regions

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class GameEngine:
    def __init__(self, main_window, year, country):
        self.mw = main_window
        self.year = year
        self.country = country
        self.screen = None
        self.map_image = None
        self.map_h = 0
        self.province_images = {}
        self.province_colors = {}
        self.provinces_data = {}
        self.countries_data = {}
        self.country_regions = {}
        self.army_positions = {}
        self.province_neighbors = {}

        self.cam_x = 0.0
        self.cam_y = 0.0
        self.zoom = 1.0
        self.dragging = False
        self.drag_distance = 0
        self.last_mouse = (0.0, 0.0)
        self.drag_start_pos = (0.0, 0.0)

        self.timer = None
        self.game_active = False
        self.poll_timer = 0.0
        self.poll_interval = 2.0

    def init(self, game_widget):
        os.environ['SDL_WINDOWID'] = str(int(game_widget.winId()))
        pygame.init()
        w, h = game_widget.width(), game_widget.height()
        if w <= 0 or h <= 0:
            return
        self.screen = pygame.display.set_mode((w, h))
        pygame.display.set_caption("Verbrannte Erde")

        scenario_dir = os.path.join(BASE_DIR, "data", "scenarios", str(self.year))
        config_path = os.path.join(scenario_dir, "config.json")
        map_name = "europe"
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                config = json.load(f)
            map_name = config.get("map", "europe")

        map_dir = os.path.join(BASE_DIR, "data", "maps", map_name)
        bg_path = os.path.join(map_dir, "background.png")
        if not os.path.exists(bg_path):
            bg_path = os.path.join(BASE_DIR, "images/backgrounds/map.png")

        self.map_image = pygame.image.load(bg_path).convert_alpha()
        self.map_h = self.map_image.get_height()
        self.cam_x = self.map_image.get_width() / 2
        self.cam_y = self.map_h / 2

        with open(os.path.join(scenario_dir, "provinces.json"), "r", encoding="utf-8") as f:
            self.provinces_data = json.load(f)
        with open(os.path.join(scenario_dir, "countries.json"), "r", encoding="utf-8") as f:
            self.countries_data = json.load(f)

        import importlib.util
        neighbors_path = os.path.join(map_dir, "neighbors.py")
        spec = importlib.util.spec_from_file_location("neighbors", neighbors_path)
        nm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(nm)
        self.province_neighbors = nm.province_neighbors

        self.country_regions = precompute_country_regions(
            self.countries_data, self.provinces_data, self.province_neighbors)

        # Инверсия Y для соответствия экранной системе координат
        for data in self.provinces_data.values():
            data["center_y"] = self.map_h - float(data.get("center_y", 0))

        self.province_images = {}
        self.province_colors = {}
        for name in self.provinces_data:
            path = os.path.join(BASE_DIR, "images/provinces", f"{name}.png")
            try:
                self.province_images[name] = pygame.image.load(path).convert_alpha()
            except:
                pass
            for country_name, country_data in self.countries_data.items():
                if name in country_data.get("provinces", []):
                    self.province_colors[name] = tuple(country_data["color"])
                    break

        self.zoom = 1.0
        self.dragging = False
        self.game_active = True

        self.timer = QTimer()
        self.timer.timeout.connect(self.game_loop)
        self.timer.start(16)

        # Первичное обновление UI
        if self.mw.network:
            state = self.mw.network.get_game_state()
            if state:
                self.update_turn_and_date(state)

    def clamp_camera(self):
        if not self.screen or not self.map_image:
            return
        view_w = self.screen.get_width() / self.zoom
        view_h = self.screen.get_height() / self.zoom
        map_w = self.map_image.get_width()
        map_h = self.map_h

        if view_w >= map_w:
            self.cam_x = map_w / 2
        else:
            half = view_w / 2
            self.cam_x = max(half, min(map_w - half, self.cam_x))

        if view_h >= map_h:
            self.cam_y = map_h / 2
        else:
            half = view_h / 2
            self.cam_y = max(half, min(map_h - half, self.cam_y))

    def sync_from_server(self):
        if not self.mw.network or not self.mw.network.game_id:
            return

        state = self.mw.network.get_game_state()
        if not state:
            return

        map_state = state.get('map_state', {})

        # Армии
        armies = map_state.get('armies', {})
        for prov_name, info in armies.items():
            if isinstance(info, dict):
                self.army_positions[prov_name] = {"owner": info.get("owner"), "count": info.get("count", 1)}
            else:
                self.army_positions[prov_name] = {"owner": info, "count": 1}

        # Владельцы провинций
        province_owners = map_state.get('province_owners', {})
        for name, owner in province_owners.items():
            for country_name, country_data in self.countries_data.items():
                if owner == country_name and name in self.province_colors:
                    self.province_colors[name] = tuple(country_data["color"])
                    break

        # 🔑 КЛЮЧЕВОЕ ИСПРАВЛЕНИЕ: Обновляем UI при КАЖДОЙ синхронизации
        self.update_turn_and_date(state)

    def game_loop(self):
        if not self.game_active or not self.screen or not self.map_image:
            return

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.mw.stop_game()
                return

        self.clamp_camera()

        # Синхронизация с сервером
        if self.mw.network:
            self.poll_timer += 1/60
            if self.poll_timer >= self.poll_interval:
                self.poll_timer = 0.0
                self.sync_from_server()

        self.screen.fill((42, 44, 44))

        draw_map(self.screen, self.map_image, self.cam_x, self.cam_y, self.zoom)
        draw_provinces(self.screen, self.provinces_data, self.province_images,
                       self.province_colors, self.cam_x, self.cam_y, self.zoom)
        draw_armies(self.screen, self.army_positions, self.provinces_data,
                    self.cam_x, self.cam_y, self.zoom, os.path.join(BASE_DIR, "images"))
        draw_country_labels(self.screen, self.countries_data, self.provinces_data,
                            self.country_regions, self.cam_x, self.cam_y, self.zoom)

        pygame.display.flip()

    def handle_click(self, mx, my):
        self.mw.close_province_panel()
        cx = self.screen.get_width() // 2
        cy = self.screen.get_height() // 2
        world_x = self.cam_x + (mx - cx) / self.zoom
        world_y = self.cam_y + (my - cy) / self.zoom

        closest = None
        closest_dist = 25
        for name, data in self.provinces_data.items():
            px = data["center_x"]
            py = data["center_y"]
            dist = ((world_x - px) ** 2 + (world_y - py) ** 2) ** 0.5
            if dist < closest_dist:
                closest_dist = dist
                closest = name

        if closest:
            self.mw.selected_province = closest
            self.mw.show_province_panel(closest)

    def buy_army(self, province_name):
        if self.mw.network:
            self.mw.network.send_action('buy_army', position=province_name)
        else:
            if province_name not in self.army_positions:
                self.army_positions[province_name] = {"owner": "player", "count": 1}
            else:
                info = self.army_positions[province_name]
                if isinstance(info, dict):
                    info["count"] += 1
                else:
                    self.army_positions[province_name] = {"owner": "player", "count": 2}
        self.mw.close_province_panel()

    def move_army(self, province_name):
        self.mw.close_province_panel()

    def update_turn_and_date(self, state):
        """Обновляет счётчик хода и дату на основе состояния сервера"""
        turn = state.get('turn', 0)
        if hasattr(self.mw, 'turn_counter'):
            self.mw.turn_counter.setText(f"Ход: {turn + 1}")

        # Дата: каждый ход = 1 неделя
        total_days = turn * 7 + 1
        year = self.year
        remaining_days = total_days

        month_names = ["Января", "Февраля", "Марта", "Апреля", "Мая", "Июня",
                       "Июля", "Августа", "Сентября", "Октября", "Ноября", "Декабря"]
        days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

        month = 0
        while remaining_days > days_in_month[month]:
            remaining_days -= days_in_month[month]
            month += 1
            if month >= 12:
                month = 0
                year += 1

        if hasattr(self.mw, 'date_label'):
            self.mw.date_label.setText(f"{remaining_days} {month_names[month]} {year}")

    def end_turn(self):
        if self.mw.network:
            result = self.mw.network.end_turn()
            if result.get('success'):
                state = self.mw.network.get_game_state()
                if state:
                    self.update_turn_and_date(state)
        self.mw.close_province_panel()

    def stop(self):
        self.game_active = False
        if self.timer:
            self.timer.stop()
            self.timer = None
        try:
            pygame.quit()
        except:
            pass
        self.screen = None
