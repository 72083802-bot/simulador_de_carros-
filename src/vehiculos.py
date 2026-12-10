import pygame
import math
from src.niveles import LEVELS_DATA

VEHICLES = {
    "AUTO": {
        "title": "AUTO DEPORTIVO",
        "color": (0, 195, 255),
        "max_speed": 880.0,
        "accel": 440.0,
        "brake": 780.0,
        "steer_speed": 1.65,
        "width_factor": 1.0,
        "levels": LEVELS_DATA["AUTO"]
    },
    "CAMION": {
        "title": "CAMIÓN DE CARGA",
        "color": (255, 165, 30),
        "max_speed": 640.0,
        "accel": 270.0,
        "brake": 560.0,
        "steer_speed": 1.25,
        "width_factor": 1.25,
        "levels": LEVELS_DATA["CAMION"]
    },
    "VOLQUETE": {
        "title": "VOLQUETE MINERO",
        "color": (245, 205, 35),
        "max_speed": 520.0,
        "accel": 225.0,
        "brake": 500.0,
        "steer_speed": 1.08,
        "width_factor": 1.35,
        "levels": LEVELS_DATA["VOLQUETE"]
    }
}


def draw_traffic_car_sprite(surf, ox, oy, ow, oh, color, steer_dir=0):
    """Dibuja un coche de tráfico estilo Top Gear (16-bits) visto desde atrás."""
    dark = tuple(max(0, c - 65) for c in color)
    light = tuple(min(255, c + 45) for c in color)
    shift = int(steer_dir * ow * 0.08)

    # Sombra en el asfalto
    pygame.draw.ellipse(surf, (18, 22, 26), (ox - int(ow * 0.56), oy - int(oh * 0.14), int(ow * 1.12), int(oh * 0.24)))

    # Neumáticos anchos
    tw = max(4, int(ow * 0.18))
    th = max(5, int(oh * 0.34))
    pygame.draw.rect(surf, (15, 15, 18), (ox - int(ow * 0.52), oy - th, tw, th), border_radius=2)
    pygame.draw.rect(surf, (15, 15, 18), (ox + int(ow * 0.52) - tw, oy - th, tw, th), border_radius=2)

    # Carrocería inferior trasera
    body_h = int(oh * 0.50)
    body_rect = pygame.Rect(ox - ow // 2, oy - int(oh * 0.12) - body_h, ow, body_h)
    pygame.draw.rect(surf, color, body_rect, border_radius=max(2, int(ow * 0.06)))
    pygame.draw.rect(surf, (15, 15, 20), body_rect, max(1, int(ow * 0.02)), border_radius=max(2, int(ow * 0.06)))

    # Franja superior brillante del parachoques
    pygame.draw.rect(surf, light, (body_rect.x + 2, body_rect.y + 2, body_rect.w - 4, max(2, int(body_h * 0.18))))

    # Cabina trapezoidal con inclinación dinámica
    cab_top_w = int(ow * 0.62)
    cab_bot_w = int(ow * 0.80)
    cab_y_bot = body_rect.y + 2
    cab_y_top = oy - oh
    cab_pts = [
        (ox - cab_bot_w // 2, cab_y_bot),
        (ox + cab_bot_w // 2, cab_y_bot),
        (ox + cab_top_w // 2 + shift, cab_y_top),
        (ox - cab_top_w // 2 + shift, cab_y_top)
    ]
    pygame.draw.polygon(surf, dark, cab_pts)
    pygame.draw.polygon(surf, (15, 15, 20), cab_pts, max(1, int(ow * 0.02)))

    # Luneta trasera
    win_pts = [
        (ox - int(cab_bot_w * 0.38), cab_y_bot - 3),
        (ox + int(cab_bot_w * 0.38), cab_y_bot - 3),
        (ox + int(cab_top_w * 0.38) + shift, cab_y_top + 4),
        (ox - int(cab_top_w * 0.38) + shift, cab_y_top + 4)
    ]
    pygame.draw.polygon(surf, (45, 65, 90), win_pts)

    # Luces traseras y doble tubo de escape
    lw = max(4, int(ow * 0.22))
    lh = max(3, int(body_h * 0.26))
    ly = body_rect.y + int(body_h * 0.25)
    pygame.draw.rect(surf, (235, 35, 35), (body_rect.x + int(ow * 0.07), ly, lw, lh))
    pygame.draw.rect(surf, (235, 35, 35), (body_rect.right - int(ow * 0.07) - lw, ly, lw, lh))

    if ow >= 45:
        ex_r = max(2, int(ow * 0.03))
        pygame.draw.circle(surf, (190, 195, 205), (ox - int(ow * 0.28), body_rect.bottom - 4), ex_r)
        pygame.draw.circle(surf, (190, 195, 205), (ox + int(ow * 0.28), body_rect.bottom - 4), ex_r)


def draw_vehicle_preview(surf, v_type, cx, cy):
    if v_type == "AUTO":
        draw_traffic_car_sprite(surf, cx, cy + 35, 175, 96, (230, 235, 245), 0)
    elif v_type == "CAMION":
        pygame.draw.rect(surf, (30, 30, 35), (cx - 72, cy + 12, 22, 34), border_radius=4)
        pygame.draw.rect(surf, (30, 30, 35), (cx + 50, cy + 12, 22, 34), border_radius=4)
        pygame.draw.rect(surf, (235, 145, 25), (cx - 66, cy - 68, 132, 92), border_radius=6)
        pygame.draw.rect(surf, (255, 200, 95), (cx - 58, cy - 60, 116, 76), 3)
        pygame.draw.rect(surf, (220, 30, 30), (cx - 60, cy + 10, 26, 10))
        pygame.draw.rect(surf, (220, 30, 30), (cx + 34, cy + 10, 26, 10))
    else:
        pygame.draw.rect(surf, (25, 25, 28), (cx - 80, cy + 12, 26, 36), border_radius=4)
        pygame.draw.rect(surf, (25, 25, 28), (cx + 54, cy + 12, 26, 36), border_radius=4)
        pygame.draw.polygon(surf, (235, 190, 20), [(cx - 72, cy - 55), (cx + 72, cy - 55), (cx + 62, cy + 22), (cx - 62, cy + 22)])
        pygame.draw.polygon(surf, (120, 115, 110), [(cx - 60, cy - 55), (cx - 25, cy - 72), (cx + 22, cy - 70), (cx + 58, cy - 55)])
        pygame.draw.rect(surf, (220, 30, 30), (cx - 56, cy + 8, 24, 10))
        pygame.draw.rect(surf, (220, 30, 30), (cx + 32, cy + 8, 24, 10))


def draw_player_vehicle(surf, v_type, player, elapsed, width, height, braking=False):
    cx = width // 2 + int(player["steer"] * 22)
    bob = int(math.sin(elapsed * 24) * 2) if player["speed"] > 30 else 0
    cy = height - 42 + bob
    tilt = int(player["steer"] * 14)

    if v_type == "AUTO":
        # Estilo deportivo blanco/perla con detalles estilo Top Gear (16-bits)
        ow, oh = 216, 112
        # Sombra
        pygame.draw.ellipse(surf, (15, 18, 22), (cx - 122, cy - 16, 244, 30))

        # Neumáticos anchos con banda de rodadura
        pygame.draw.rect(surf, (18, 18, 22), (cx - 114, cy - 38, 36, 40), border_radius=5)
        pygame.draw.rect(surf, (18, 18, 22), (cx + 78, cy - 38, 36, 40), border_radius=5)

        # Carrocería principal
        body = pygame.Rect(cx - ow // 2, cy - 64, ow, 52)
        pygame.draw.rect(surf, (232, 236, 244), body, border_radius=8)
        pygame.draw.rect(surf, (20, 22, 28), body, 3, border_radius=8)
        # Línea superior de carrocería y alerón trasero
        pygame.draw.rect(surf, (255, 255, 255), (body.x + 6, body.y + 3, ow - 12, 8))
        pygame.draw.rect(surf, (185, 192, 205), (cx - 104 + tilt // 2, cy - 70, 208, 8), border_radius=3)
        pygame.draw.rect(surf, (20, 22, 28), (cx - 104 + tilt // 2, cy - 70, 208, 8), 2, border_radius=3)

        # Cabina y luneta inclinada según dirección
        cab = [(cx - 86, cy - 64), (cx + 86, cy - 64), (cx + 64 + tilt, cy - oh), (cx - 64 + tilt, cy - oh)]
        pygame.draw.polygon(surf, (195, 202, 214), cab)
        pygame.draw.polygon(surf, (20, 22, 28), cab, 3)

        win = [(cx - 68, cy - 68), (cx + 68, cy - 68), (cx + 50 + tilt, cy - 104), (cx - 50 + tilt, cy - 104)]
        pygame.draw.polygon(surf, (42, 62, 88), win)

        # Ópticas traseras (se iluminan fuerte al frenar)
        tail_col = (255, 45, 45) if braking else (185, 25, 25)
        pygame.draw.rect(surf, tail_col, (cx - 96, cy - 52, 48, 15), border_radius=3)
        pygame.draw.rect(surf, tail_col, (cx + 48, cy - 52, 48, 15), border_radius=3)
        pygame.draw.rect(surf, (255, 195, 40), (cx - 96, cy - 52, 12, 15))
        pygame.draw.rect(surf, (255, 195, 40), (cx + 84, cy - 52, 12, 15))

        # Cuádruple escape cromado estilo Top Gear
        for ex in (-76, -62, 62, 76):
            pygame.draw.circle(surf, (175, 182, 195), (cx + ex, cy - 20), 6)
            pygame.draw.circle(surf, (25, 28, 35), (cx + ex, cy - 20), 3)

        # Chispas laterales si gira brusco a alta velocidad
        if abs(player["steer"]) > 0.7 and player["speed"] > 550:
            spark_x = cx - 95 if player["steer"] > 0 else cx + 95
            pygame.draw.circle(surf, (255, 225, 90), (spark_x, cy - 6), 5)

    elif v_type == "CAMION":
        pygame.draw.ellipse(surf, (15, 18, 22), (cx - 115, cy - 16, 230, 30))
        pygame.draw.rect(surf, (20, 20, 25), (cx - 102, cy - 42, 34, 44), border_radius=5)
        pygame.draw.rect(surf, (20, 20, 25), (cx + 68, cy - 42, 34, 44), border_radius=5)

        c_shift = int(player["cargo_tilt"] * 12)
        box = [
            (cx - 92, cy - 18),
            (cx + 92, cy - 18),
            (cx + 92 + c_shift, cy - 168),
            (cx - 92 + c_shift, cy - 168)
        ]
        pygame.draw.polygon(surf, (235, 145, 25), box)
        pygame.draw.polygon(surf, (20, 22, 28), box, 3)

        inner = [
            (cx - 78, cy - 34),
            (cx + 78, cy - 34),
            (cx + 78 + c_shift, cy - 154),
            (cx - 78 + c_shift, cy - 154)
        ]
        pygame.draw.polygon(surf, (215, 125, 15), inner)
        pygame.draw.line(surf, (20, 22, 28), (cx + c_shift // 2, cy - 168), (cx, cy - 18), 3)

        tail_col = (255, 45, 45) if braking else (185, 25, 25)
        pygame.draw.rect(surf, tail_col, (cx - 84, cy - 30, 36, 12))
        pygame.draw.rect(surf, tail_col, (cx + 48, cy - 30, 36, 12))

    else:
        pygame.draw.ellipse(surf, (15, 18, 22), (cx - 125, cy - 16, 250, 32))
        pygame.draw.rect(surf, (20, 20, 25), (cx - 114, cy - 46, 40, 48), border_radius=6)
        pygame.draw.rect(surf, (20, 20, 25), (cx + 74, cy - 46, 40, 48), border_radius=6)

        c_shift = int(player["cargo_tilt"] * 10)
        mound = [
            (cx - 82, cy - 128),
            (cx - 40 + c_shift, cy - 156),
            (cx + 25 + c_shift, cy - 154),
            (cx + 82, cy - 128)
        ]
        pygame.draw.polygon(surf, (125, 118, 110), mound)
        pygame.draw.polygon(surf, (35, 32, 30), mound, 2)

        hopper = [
            (cx - 88, cy - 18),
            (cx + 88, cy - 18),
            (cx + 104 + c_shift, cy - 130),
            (cx - 104 + c_shift, cy - 130)
        ]
        pygame.draw.polygon(surf, (240, 195, 25), hopper)
        pygame.draw.polygon(surf, (20, 22, 28), hopper, 3)

        for rx in (-60, 0, 60):
            pygame.draw.line(surf, (195, 150, 10), (cx + rx, cy - 22), (cx + int(rx * 1.15) + c_shift, cy - 126), 5)

        tail_col = (255, 45, 45) if braking else (185, 25, 25)
        pygame.draw.rect(surf, tail_col, (cx - 78, cy - 30, 34, 12))
        pygame.draw.rect(surf, tail_col, (cx + 44, cy - 30, 34, 12))