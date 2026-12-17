import pygame
import math

PARKING_LEVELS = [
    {
        "name": "1. Batería Frontal (Espacio Estándar)",
        "time": 60,
        "start": (260, 520, -90),   # x, y, ángulo en grados (-90 = arriba)
        "target": (640, 215, -90, 62, 112),  # x, y, ángulo objetivo, ancho, largo
        "parked_cars": [
            (555, 215, -90, (210, 55, 55)),
            (725, 215, -90, (55, 115, 215)),
            (470, 215, -90, (160, 165, 175)),
            (810, 215, -90, (55, 175, 95)),
        ],
        "walls": [
            pygame.Rect(140, 95, 1000, 26),
            pygame.Rect(140, 95, 26, 540),
            pygame.Rect(1114, 95, 26, 540),
            pygame.Rect(140, 610, 1000, 26),
        ],
        "cones": [(598, 272), (682, 272)]
    },
    {
        "name": "2. Paralelo en Calle Estrecha (Reversa)",
        "time": 75,
        "start": (420, 440, 0),
        "target": (710, 315, 0, 116, 58),
        "parked_cars": [
            (565, 315, 0, (55, 115, 215)),
            (855, 315, 0, (225, 185, 40)),
            (420, 315, 0, (175, 55, 185)),
        ],
        "walls": [
            pygame.Rect(140, 225, 1000, 48),   # Acera superior
            pygame.Rect(140, 535, 1000, 48),   # Acera inferior
            pygame.Rect(140, 225, 26, 358),
            pygame.Rect(1114, 225, 26, 358),
        ],
        "cones": [(642, 345), (778, 345)]
    },
    {
        "name": "3. Batería en Reversa (Centro Comercial)",
        "time": 80,
        "start": (310, 480, 0),
        "target": (760, 230, 90, 58, 110),   # 90 = mirando hacia abajo (entrar de reversa)
        "parked_cars": [
            (680, 230, 90, (210, 55, 55)),
            (840, 230, 90, (65, 175, 95)),
            (600, 230, 90, (150, 155, 165)),
            (920, 230, 90, (55, 115, 215)),
        ],
        "walls": [
            pygame.Rect(140, 110, 1000, 26),
            pygame.Rect(140, 585, 1000, 26),
            pygame.Rect(140, 110, 26, 500),
            pygame.Rect(1114, 110, 26, 500),
            pygame.Rect(460, 340, 46, 46),     # Columna de concreto
        ],
        "cones": [(722, 286), (798, 286)]
    },
    {
        "name": "4. Parqueo Diagonal 45° (Espacio Reducido)",
        "time": 85,
        "start": (250, 510, 0),
        "target": (690, 255, -45, 58, 110),
        "parked_cars": [
            (595, 255, -45, (55, 115, 215)),
            (785, 255, -45, (210, 55, 55)),
            (500, 255, -45, (230, 145, 35)),
            (880, 255, -45, (155, 160, 170)),
        ],
        "walls": [
            pygame.Rect(140, 110, 1000, 26),
            pygame.Rect(140, 595, 1000, 26),
            pygame.Rect(140, 110, 26, 510),
            pygame.Rect(1114, 110, 26, 510),
        ],
        "cones": [(635, 305), (745, 305)]
    },
    {
        "name": "5. Sótano Estrecho (Maniobra en L y Reversa)",
        "time": 95,
        "start": (250, 540, -90),
        "target": (960, 235, 180, 112, 56),  # 180 = mirando izquierda (entrar de reversa al fondo)
        "parked_cars": [
            (960, 162, 180, (210, 55, 55)),
            (960, 308, 180, (55, 115, 215)),
            (560, 495, 0, (155, 160, 170)),
        ],
        "walls": [
            pygame.Rect(140, 100, 1000, 26),
            pygame.Rect(140, 605, 1000, 26),
            pygame.Rect(140, 100, 26, 530),
            pygame.Rect(1114, 100, 26, 530),
            pygame.Rect(370, 310, 380, 115),   # Bloque central que obliga a girar en L
        ],
        "cones": [(895, 198), (895, 272)]
    },
    {
        "name": "6. Caja Angosta (Entrada Frontal)",
        "time": 100,
        "start": (300, 520, 0),
        "target": (720, 260, 0, 86, 52),
        "parked_cars": [(610, 260, 0, (210, 55, 55)), (830, 260, 0, (55, 115, 215))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530)],
        "cones": [(668, 290), (772, 290)]
    },
    {
        "name": "7. Reversa entre Barreras",
        "time": 105,
        "start": (520, 540, 180),
        "target": (520, 230, 180, 96, 54),
        "parked_cars": [(390, 230, 180, (160, 165, 175)), (650, 230, 180, (55, 175, 95))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530)],
        "cones": [(470, 285), (570, 285)]
    },
    {
        "name": "8. Garaje con Columna",
        "time": 110,
        "start": (240, 500, -90),
        "target": (770, 270, -90, 58, 112),
        "parked_cars": [(670, 270, -90, (210, 55, 55)), (870, 270, -90, (55, 115, 215))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530), pygame.Rect(520, 250, 42, 42)],
        "cones": [(732, 326), (808, 326)]
    },
    {
        "name": "9. Paralelo Realista",
        "time": 115,
        "start": (250, 430, 0),
        "target": (820, 350, 0, 120, 58),
        "parked_cars": [(675, 350, 0, (55, 115, 215)), (965, 350, 0, (225, 185, 40)), (530, 350, 0, (175, 55, 185))],
        "walls": [pygame.Rect(140, 260, 1000, 38), pygame.Rect(140, 535, 1000, 38), pygame.Rect(140, 260, 26, 313), pygame.Rect(1114, 260, 26, 313)],
        "cones": [(748, 380), (892, 380)]
    },
    {
        "name": "10. Doble Giro",
        "time": 120,
        "start": (240, 540, 0),
        "target": (920, 185, 90, 58, 110),
        "parked_cars": [(920, 330, 90, (210, 55, 55)), (820, 185, 90, (55, 115, 215))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530), pygame.Rect(420, 290, 220, 80), pygame.Rect(760, 390, 220, 70)],
        "cones": [(882, 240), (958, 240)]
    },
    {
        "name": "11. Cajón en Curva",
        "time": 125,
        "start": (300, 520, -45),
        "target": (760, 260, -45, 58, 112),
        "parked_cars": [(660, 260, -45, (150, 155, 165)), (860, 260, -45, (55, 115, 215))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530)],
        "cones": [(710, 310), (810, 310)]
    },
    {
        "name": "12. Patio Comercial",
        "time": 130,
        "start": (250, 540, 180),
        "target": (650, 220, 180, 112, 58),
        "parked_cars": [(650, 150, 180, (210, 55, 55)), (650, 290, 180, (55, 115, 215)), (850, 220, 180, (160, 165, 175))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530)],
        "cones": [(595, 250), (705, 250)]
    },
    {
        "name": "13. Laberinto de Conos",
        "time": 135,
        "start": (220, 520, 0),
        "target": (900, 220, 0, 92, 58),
        "parked_cars": [(780, 220, 0, (55, 115, 215)), (1020, 220, 0, (210, 55, 55))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530)],
        "cones": [(430, 430), (520, 370), (610, 430), (700, 370), (848, 250), (952, 250)]
    },
    {
        "name": "14. Reversa de Precisión",
        "time": 140,
        "start": (420, 540, 90),
        "target": (420, 180, 90, 58, 112),
        "parked_cars": [(420, 330, 90, (210, 55, 55)), (300, 180, 90, (55, 115, 215)), (540, 180, 90, (160, 165, 175))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530)],
        "cones": [(382, 236), (458, 236)]
    },
    {
        "name": "15. Examen Maestro de Maniobras",
        "time": 150,
        "start": (220, 540, -90),
        "target": (960, 220, 180, 112, 58),
        "parked_cars": [(960, 150, 180, (210, 55, 55)), (960, 290, 180, (55, 115, 215)), (560, 500, 0, (160, 165, 175))],
        "walls": [pygame.Rect(140, 100, 1000, 26), pygame.Rect(140, 605, 1000, 26), pygame.Rect(140, 100, 26, 530), pygame.Rect(1114, 100, 26, 530), pygame.Rect(380, 300, 350, 100), pygame.Rect(790, 390, 220, 50)],
        "cones": [(895, 190), (895, 250), (895, 310), (640, 460)]
    }
]


def draw_parking_icon(surf, cx, cy):
    """Dibuja el ícono de Parqueo para la 4ta tarjeta del menú."""
    sign = pygame.Rect(cx - 46, cy - 58, 92, 92)
    pygame.draw.rect(surf, (25, 110, 220), sign, border_radius=14)
    pygame.draw.rect(surf, (255, 255, 255), sign, 4, border_radius=14)
    f_p = pygame.font.SysFont("arial", 58, bold=True)
    txt = f_p.render("P", True, (255, 255, 255))
    surf.blit(txt, txt.get_rect(center=sign.center))


def get_car_corners(x, y, angle_deg, length=88, width=44):
    rad = math.radians(angle_deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    hl, hw = length / 2.0, width / 2.0
    local = [(hl, -hw), (hl, hw), (-hl, hw), (-hl, -hw)]
    return [(x + lx * cos_a - ly * sin_a, y + lx * sin_a + ly * cos_a) for lx, ly in local]


def polygons_overlap(poly_a, poly_b):
    for poly in (poly_a, poly_b):
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            ax, ay = poly[i]
            bx, by = poly[j]
            nx, ny = -(by - ay), bx - ax
            a_projected = [px * nx + py * ny for px, py in poly_a]
            b_projected = [px * nx + py * ny for px, py in poly_b]
            if max(a_projected) < min(b_projected) or max(b_projected) < min(a_projected):
                return False
    return True


def point_in_polygon(x, y, polygon):
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def draw_topdown_car(surf, x, y, angle_deg, color, steer_deg=0.0, braking=False, reverse=False):
    car_surf = pygame.Surface((130, 80), pygame.SRCALPHA)
    cx, cy = 65, 40

    # Ruedas delanteras giratorias y traseras fijas
    for wx, wy, turn in [(26, -22, steer_deg), (26, 22, steer_deg), (-26, -22, 0), (-26, 22, 0)]:
        w_s = pygame.Surface((20, 8), pygame.SRCALPHA)
        pygame.draw.rect(w_s, (18, 20, 24), (0, 0, 20, 8), border_radius=2)
        rot_w = pygame.transform.rotate(w_s, -turn)
        car_surf.blit(rot_w, rot_w.get_rect(center=(cx + wx, cy + wy)))

    # Sombra y carrocería principal
    pygame.draw.rect(car_surf, (15, 18, 22, 130), (cx - 44, cy - 21, 92, 46), border_radius=10)
    body = pygame.Rect(cx - 44, cy - 22, 88, 44)
    pygame.draw.rect(car_surf, color, body, border_radius=10)
    pygame.draw.rect(car_surf, (20, 22, 28), body, 2, border_radius=10)

    # Parabrisas delantero, techo y luneta trasera
    pygame.draw.polygon(car_surf, (40, 58, 82), [(cx + 10, cy - 17), (cx + 25, cy - 14), (cx + 25, cy + 14), (cx + 10, cy + 17)])
    pygame.draw.polygon(car_surf, (40, 58, 82), [(cx - 28, cy - 14), (cx - 18, cy - 16), (cx - 18, cy + 16), (cx - 28, cy + 14)])
    dark_roof = tuple(max(0, c - 35) for c in color)
    pygame.draw.rect(car_surf, dark_roof, (cx - 17, cy - 16, 26, 32), border_radius=5)

    # Faros delanteros
    pygame.draw.rect(car_surf, (255, 245, 180), (cx + 40, cy - 18, 4, 9))
    pygame.draw.rect(car_surf, (255, 245, 180), (cx + 40, cy + 9, 4, 9))

    # Luces traseras (freno rojo intenso y luz blanca de reversa)
    tail_c = (255, 45, 45) if braking else (180, 25, 25)
    pygame.draw.rect(car_surf, tail_c, (cx - 44, cy - 18, 4, 10))
    pygame.draw.rect(car_surf, tail_c, (cx - 44, cy + 8, 4, 10))
    if reverse:
        pygame.draw.rect(car_surf, (255, 255, 255), (cx - 44, cy - 7, 4, 5))
        pygame.draw.rect(car_surf, (255, 255, 255), (cx - 44, cy + 2, 4, 5))

    rotated = pygame.transform.rotate(car_surf, -angle_deg)
    surf.blit(rotated, rotated.get_rect(center=(int(x), int(y))))


class ParkingMode:
    def __init__(self, width, height):
        self.W = width
        self.H = height
        self.font_xs = pygame.font.SysFont("arial", 16, bold=True)
        self.font_sm = pygame.font.SysFont("arial", 20, bold=True)
        self.font_md = pygame.font.SysFont("arial", 30, bold=True)
        self.font_lg = pygame.font.SysFont("arial", 44, bold=True)

    def start(self, level_idx):
        self.level_idx = level_idx
        cfg = PARKING_LEVELS[level_idx]
        sx, sy, sang = cfg["start"]
        self.car = {
            "x": float(sx),
            "y": float(sy),
            "angle": float(sang),
            "speed": 0.0,
            "steer": 0.0,
            "damage": 0
        }
        self.time_left = float(cfg["time"])
        self.run_time = 0.0
        self.hold_timer = 0.0
        self.braking = False
        self.hit_cd = 0.0
        self.aligned_ok = False
        self.finished = False
        self.win = False
        self.reason = ""
        self.auto_next = 0.0

    def update(self, dt, keys):
        if self.finished:
            if self.win and self.level_idx < len(PARKING_LEVELS) - 1:
                self.auto_next -= dt
                if self.auto_next <= 0:
                    self.start(self.level_idx + 1)
            return

        if self.hit_cd > 0:
            self.hit_cd -= dt

        self.run_time += dt
        self.time_left -= dt
        if self.time_left <= 0:
            self.time_left = 0
            self.finished = True
            self.win = False
            self.reason = "¡SE AGOTÓ EL TIEMPO DE PARQUEO!"
            return

        c = self.car
        up = keys[pygame.K_UP] or keys[pygame.K_w]
        down = keys[pygame.K_DOWN] or keys[pygame.K_s]
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        space = keys[pygame.K_SPACE]
        self.braking = space or (up and c["speed"] < -10) or (down and c["speed"] > 10)

        # Dirección estilo Ackermann
        target_steer = (-32.0 if left else 0.0) + (32.0 if right else 0.0)
        c["steer"] += (target_steer - c["steer"]) * min(1.0, dt * 9.0)

        # Aceleración adelante y reversa
        if space:
            if abs(c["speed"]) < 12:
                c["speed"] = 0.0
            else:
                c["speed"] -= math.copysign(320.0 * dt, c["speed"])
        elif up:
            c["speed"] = min(195.0, c["speed"] + 210.0 * dt)
        elif down:
            c["speed"] = max(-145.0, c["speed"] - 190.0 * dt)
        else:
            if abs(c["speed"]) < 8:
                c["speed"] = 0.0
            else:
                c["speed"] -= math.copysign(135.0 * dt, c["speed"])

        # Cinemática de bicicleta (al retroceder invierte el sentido de giro como un auto real)
        wheelbase = 56.0
        if abs(c["speed"]) > 0.5:
            angular_vel = (c["speed"] / wheelbase) * math.tan(math.radians(c["steer"]))
            c["angle"] = (c["angle"] + math.degrees(angular_vel) * dt) % 360

        rad = math.radians(c["angle"])
        prev_x, prev_y = c["x"], c["y"]
        c["x"] += math.cos(rad) * c["speed"] * dt
        c["y"] += math.sin(rad) * c["speed"] * dt

        # Detección de colisiones con muros, autos estacionados y conos
        cfg = PARKING_LEVELS[self.level_idx]
        corners = get_car_corners(c["x"], c["y"], c["angle"], 86, 42)
        collided = False

        for w_rect in cfg["walls"]:
            if any(w_rect.collidepoint(px, py) for px, py in corners):
                collided = True
                break

        if not collided:
            for ox, oy, oang, _ in cfg["parked_cars"]:
                o_corners = get_car_corners(ox, oy, oang, 86, 42)
                if polygons_overlap(corners, o_corners):
                    collided = True
                    break

        if not collided:
            for cx_k, cy_k in cfg["cones"]:
                if any(math.hypot(px - cx_k, py - cy_k) < 14 for px, py in corners):
                    collided = True
                    break

        if collided:
            c["x"], c["y"] = prev_x, prev_y
            c["speed"] = -c["speed"] * 0.35
            if self.hit_cd <= 0:
                self.hit_cd = 0.8
                c["damage"] = min(100, c["damage"] + 25)
                if c["damage"] >= 100:
                    self.finished = True
                    self.win = False
                    self.reason = "¡VEHÍCULO AVERIADO POR ROZAR EN EL PARQUEO!"
                    return

        # Verificar alineación dentro del cajón objetivo
        tx, ty, tang, *_ = cfg["target"]
        dist_center = math.hypot(c["x"] - tx, c["y"] - ty)
        ang_diff = abs((c["angle"] - tang + 180) % 360 - 180)
        target_width = cfg["target"][3]
        target_length = cfg["target"][4]
        target_corners = get_car_corners(tx, ty, tang, target_length, target_width)
        car_corners = get_car_corners(c["x"], c["y"], c["angle"], 86, 42)
        fully_inside = all(point_in_polygon(px, py, target_corners) for px, py in car_corners)
        self.aligned_ok = (
            dist_center <= 18.0
            and ang_diff <= 9.0
            and fully_inside
        )

        if self.aligned_ok and abs(c["speed"]) <= 4.0:
            self.hold_timer += dt
            if self.hold_timer >= 2.0:
                self.finished = True
                self.win = True
                self.reason = f"¡ESTACIONAMIENTO PERFECTO EN NIVEL {self.level_idx + 1}!"
                self.auto_next = 3.0
        else:
            self.hold_timer = max(0.0, self.hold_timer - dt * 1.5)

    def draw(self, surf):
        cfg = PARKING_LEVELS[self.level_idx]
        surf.fill((46, 50, 58))

        # Cuadrícula sutil del pavimento del parqueo
        for gx in range(140, 1140, 60):
            pygame.draw.line(surf, (54, 58, 66), (gx, 95), (gx, 635), 1)
        for gy in range(95, 635, 60):
            pygame.draw.line(surf, (54, 58, 66), (140, gy), (1140, gy), 1)

        # Cajón de estacionamiento objetivo (amarillo -> verde al alinear)
        tx, ty, tang, tw, tl = cfg["target"]
        slot_s = pygame.Surface((tl + 12, tw + 12), pygame.SRCALPHA)
        slot_col = (50, 235, 115) if self.aligned_ok else (255, 210, 40)
        pygame.draw.rect(slot_s, (*slot_col, 55), (6, 6, tl, tw), border_radius=6)
        pygame.draw.rect(slot_s, slot_col, (6, 6, tl, tw), 4, border_radius=6)
        # Flecha indicando el frente del cajón
        pygame.draw.polygon(slot_s, slot_col, [(tl - 8, tw // 2 + 6), (tl - 24, tw // 2 - 6), (tl - 24, tw // 2 + 18)])
        rot_slot = pygame.transform.rotate(slot_s, -tang)
        surf.blit(rot_slot, rot_slot.get_rect(center=(int(tx), int(ty))))

        # Muros y aceras
        for w_rect in cfg["walls"]:
            pygame.draw.rect(surf, (125, 130, 140), w_rect)
            pygame.draw.rect(surf, (230, 190, 35), w_rect, 3)

        # Conos delimitadores
        for cx_k, cy_k in cfg["cones"]:
            pygame.draw.circle(surf, (255, 110, 20), (cx_k, cy_k), 9)
            pygame.draw.circle(surf, (255, 255, 255), (cx_k, cy_k), 4)

        # Autos estacionados vecinos
        for ox, oy, oang, ocol in cfg["parked_cars"]:
            draw_topdown_car(surf, ox, oy, oang, ocol)

        # Auto del jugador
        c = self.car
        draw_topdown_car(surf, c["x"], c["y"], c["angle"], (235, 240, 248), c["steer"], self.braking, c["speed"] < -2)

        # HUD superior
        pygame.draw.rect(surf, (20, 26, 38), (20, 16, 440, 64), border_radius=8)
        pygame.draw.rect(surf, (50, 165, 255), (20, 16, 440, 64), 2, border_radius=8)
        t1 = self.font_sm.render(f"PARQUEO: {cfg['name']}", True, (110, 210, 255))
        t2 = self.font_xs.render(f"Integridad del auto: {100 - c['damage']}%   |   Marcha: {'REVERSA (R)' if c['speed'] < -2 else 'DIRECTA (D)'}", True, (235, 235, 235))
        surf.blit(t1, (34, 22))
        surf.blit(t2, (34, 50))

        pygame.draw.rect(surf, (20, 26, 38), (self.W - 230, 16, 210, 64), border_radius=8)
        t_col = (255, 75, 75) if self.time_left < 12 else (255, 220, 50)
        tt = self.font_md.render(f"{self.time_left:05.1f} s", True, t_col)
        surf.blit(tt, tt.get_rect(center=(self.W - 125, 48)))

        # Indicador de confirmación de parqueo (2.0s detenido dentro del cajón)
        if self.aligned_ok and not self.finished:
            bw, bh = 460, 56
            bx, by = self.W // 2 - bw // 2, 92
            pygame.draw.rect(surf, (20, 110, 55), (bx, by, bw, bh), border_radius=10)
            pygame.draw.rect(surf, (90, 255, 145), (bx, by, bw, bh), 3, border_radius=10)
            msg = f"¡ALINEADO! MANTÉN FRENADO: {self.hold_timer:.1f} / 2.0 s"
            mt = self.font_sm.render(msg, True, (255, 255, 255))
            surf.blit(mt, mt.get_rect(center=(self.W // 2, by + bh // 2)))

        # Controles abajo
        ctrl = self.font_xs.render("[W/ARRIBA] Avanzar  |  [S/ABAJO] Reversa  |  [A/D] Volante  |  [ESPACIO] Freno  |  [H] Bocina  |  [P] Pausa", True, (230, 235, 240))
        surf.blit(ctrl, ctrl.get_rect(center=(self.W // 2, self.H - 22)))

        # Pantalla de resultado del nivel de parqueo
        if self.finished:
            ov = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 195))
            surf.blit(ov, (0, 0))
            col = (80, 235, 120) if self.win else (255, 85, 75)
            rt = self.font_lg.render(self.reason, True, col)
            surf.blit(rt, rt.get_rect(center=(self.W // 2, self.H // 2 - 40)))

            if self.win and self.level_idx < len(PARKING_LEVELS) - 1:
                sub = f"SIGUIENTE MANIOBRA EN {max(0.0, self.auto_next):.1f}s... (O PRESIONA [ENTER])"
            elif self.win:
                sub = "¡COMPLETASTE TODOS LOS ESTACIONAMIENTOS EN ESPACIOS REDUCIDOS!  |  [ESC] MENÚ"
            else:
                sub = "PRESIONA [R] PARA REINTENTAR EL PARQUEO  |  [ESC] MENÚ"
            st = self.font_sm.render(sub, True, (255, 225, 80))
            surf.blit(st, st.get_rect(center=(self.W // 2, self.H // 2 + 35)))