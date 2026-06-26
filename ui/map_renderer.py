"""Отрисовка карты, провинций, армий и подписей"""
import math
import os
import pygame


def calculate_angle(region, provinces_data):
    """Вычисляет угол наклона региона для подписи"""
    if len(region) < 3:
        return 0

    cx = sum(provinces_data[p]["center_x"] for p in region) / len(region)
    cy = sum(provinces_data[p]["center_y"] for p in region) / len(region)

    cov_xx = sum((provinces_data[p]["center_x"] - cx) ** 2 for p in region)
    cov_yy = sum((provinces_data[p]["center_y"] - cy) ** 2 for p in region)
    cov_xy = sum((provinces_data[p]["center_x"] - cx) * (provinces_data[p]["center_y"] - cy) for p in region)

    if cov_xx - cov_yy == 0:
        return 0

    angle_rad = 0.5 * math.atan2(2 * cov_xy, cov_xx - cov_yy)
    angle_deg = math.degrees(angle_rad)
    angle_deg = max(-45, min(45, angle_deg))

    return angle_deg


def precompute_country_regions(countries_data, provinces_data, neighbors):
    """Вычисляет связные области для всех стран (вызывается один раз)"""
    regions_cache = {}

    for country_name, country_data in countries_data.items():
        provinces = [p for p in country_data.get("provinces", []) if p in provinces_data]
        if not provinces:
            continue

        visited = set()
        regions = []

        for start in provinces:
            if start in visited:
                continue
            region = []
            queue = [start]
            visited.add(start)
            while queue:
                current = queue.pop(0)
                region.append(current)
                for neighbor in neighbors.get(current, []):
                    if neighbor in provinces and neighbor not in visited:
                        visited.add(neighbor)
                        queue.append(neighbor)
            regions.append(region)

        regions_cache[country_name] = regions

    return regions_cache


def draw_map(screen, map_image, cam_x, cam_y, zoom):
    """Отрисовка фона карты"""
    cx = screen.get_width() // 2
    cy = screen.get_height() // 2
    scaled = pygame.transform.scale(map_image,
        (int(map_image.get_width() * zoom),
         int(map_image.get_height() * zoom)))
    screen.blit(scaled, (cx - int(cam_x * zoom), cy - int(cam_y * zoom)))


def draw_provinces(screen, provinces_data, province_images, province_colors, cam_x, cam_y, zoom):
    """Отрисовка провинций с раскраской"""
    cx = screen.get_width() // 2
    cy = screen.get_height() // 2

    for name, data in provinces_data.items():
        img = province_images.get(name)
        if img is None:
            continue
        try:
            px = float(data.get("center_x", 0))
            py = float(data.get("center_y", 0))

            scaled = pygame.transform.scale(img,
                (int(img.get_width() * zoom), int(img.get_height() * zoom)))

            color = province_colors.get(name)
            if color:
                colored = scaled.copy()
                tint = pygame.Surface(scaled.get_size(), pygame.SRCALPHA)
                tint.fill((*color, 255))
                colored.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            else:
                colored = scaled

            draw_x = cx + int((px - cam_x) * zoom) - scaled.get_width() // 2
            draw_y = cy + int((py - cam_y) * zoom) - scaled.get_height() // 2
            screen.blit(colored, (draw_x, draw_y))
        except:
            pass


def draw_armies(screen, army_positions, provinces_data, cam_x, cam_y, zoom, images_dir):
    """Отрисовка шлемов с количеством дивизий"""
    if not army_positions:
        return

    cx = screen.get_width() // 2
    cy = screen.get_height() // 2

    if not hasattr(draw_armies, 'helmet_green'):
        draw_armies.helmet_green = pygame.image.load(
            os.path.join(images_dir, 'шлем зеленый 3.png')).convert_alpha()
        draw_armies.helmet_red = pygame.image.load(
            os.path.join(images_dir, 'шлем красный 3.png')).convert_alpha()
        draw_armies.font = pygame.font.SysFont("Arial", 14, bold=True)

    for prov_name, army_data in army_positions.items():
        if prov_name not in provinces_data:
            continue

        data = provinces_data[prov_name]
        px = data["center_x"]
        py = data["center_y"]

        screen_x = cx + int((px - cam_x) * zoom)
        screen_y = cy + int((py - cam_y) * zoom)

        owner = army_data.get("owner") if isinstance(army_data, dict) else army_data
        count = army_data.get("count", 1) if isinstance(army_data, dict) else 1

        helmet = draw_armies.helmet_green if owner == "player" else draw_armies.helmet_red

        size = int(50 * zoom)
        scaled_helmet = pygame.transform.scale(helmet, (size, size))
        helmet_rect = scaled_helmet.get_rect(center=(screen_x, screen_y))
        screen.blit(scaled_helmet, helmet_rect)

        text = draw_armies.font.render(str(count), True, (255, 255, 255))
        text_rect = text.get_rect(center=(screen_x, screen_y + size // 2 + 5))
        screen.blit(text, text_rect)


def draw_country_labels(screen, countries_data, provinces_data, regions_cache, cam_x, cam_y, zoom):
    """Отрисовка названий стран (использует предвычисленные регионы)"""
    if zoom > 0.3:
        return

    cx = screen.get_width() // 2
    cy = screen.get_height() // 2

    for country_name, regions in regions_cache.items():
        for region in regions:
            if len(region) < 2:
                continue

            avg_x = sum(provinces_data[p]["center_x"] for p in region) / len(region)
            avg_y = sum(provinces_data[p]["center_y"] for p in region) / len(region)

            screen_x = cx + int((avg_x - cam_x) * zoom)
            screen_y = cy + int((avg_y - cam_y) * zoom)

            region_size = len(region)
            if region_size >= 20:
                font_size = 22
            elif region_size >= 10:
                font_size = 18
            elif region_size >= 5:
                font_size = 14
            else:
                font_size = 10

            font = pygame.font.SysFont("Courier New", font_size * 2, bold=True)
            text = font.render(country_name.upper(), True, (255, 255, 255))

            angle = calculate_angle(region, provinces_data)
            rotated_text = pygame.transform.rotate(text, -angle)
            rotated_text = pygame.transform.smoothscale(
                rotated_text,
                (rotated_text.get_width() // 2, rotated_text.get_height() // 2)
            )
            rotated_rect = rotated_text.get_rect(center=(screen_x, screen_y))
            screen.blit(rotated_text, rotated_rect)
