import pygame
import math
import random
import sys
from src.vehiculos import VEHICLES, draw_vehicle_preview, draw_player_vehicle, draw_traffic_car_sprite
from src.parqueo import PARKING_LEVELS, ParkingMode, draw_parking_icon
from src.audio import AudioManager

# --- INICIALIZACIÓN ---
pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Simulador de Manejo y Parqueo Profesional")
clock = pygame.time.Clock()

# --- FUENTES ---
font_xs = pygame.font.SysFont("arial", 16, bold=True)
font_sm = pygame.font.SysFont("arial", 20, bold=True)
font_md = pygame.font.SysFont("arial", 28, bold=True)
font_lg = pygame.font.SysFont("arial", 44, bold=True)
font_xl = pygame.font.SysFont("arial", 58, bold=True)


def draw_text(surf, text, font, color, x, y, align="left", shadow=True):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if align == "center":
        rect.center = (x, y)
    elif align == "right":
        rect.topright = (x, y)
    else:
        rect.topleft = (x, y)
    if shadow:
        sh = font.render(text, True, (0, 0, 0))
        surf.blit(sh, (rect.x + 2, rect.y + 2))
    surf.blit(img, rect)


SEG_LEN = 40
METERS_PER_SEG = 2.0


class DrivingSimulator:
    def __init__(self):
        self.state = "SELECT_VEHICLE"
        self.selected_vehicle = "AUTO"
        self.selected_level = 0
        self.level_scroll = 0
        self.elapsed = 0.0
        self.message = ""
        self.msg_color = (255, 80, 60)
        self.msg_timer = 0.0
        self.auto_next_timer = 0.0
        self.parking = ParkingMode(WIDTH, HEIGHT)
        self.audio = AudioManager()

    def start_level(self, vehicle_key, level_idx):
        self.selected_vehicle = vehicle_key
        self.selected_level = level_idx
        self.audio.set_mode("PARK" if vehicle_key == "PARQUEO" else "DRIVE")
        self.audio.play("start")

        if vehicle_key == "PARQUEO":
            self.parking.start(level_idx)
            self.state = "PARK"
            return

        v_cfg = VEHICLES[vehicle_key]
        l_cfg = v_cfg["levels"][level_idx]

        self.total_segs = l_cfg["dist"]
        self.segments = []

        # 1. Construir geometría estilo Top Gear: curvas suaves y colinas (elevación Y)
        for i in range(self.total_segs):
            curve = 0.0
            block_id = i // 160
            if 60 < i < self.total_segs - 60 and (block_id % 2 == 1):
                local_t = (i % 160) / 160.0
                direction_sign = 1.0 if ((block_id // 2 + level_idx) % 2 == 0) else -1.0
                curve = direction_sign * math.sin(local_t * math.pi) * (l_cfg["curve_amp"] * 1.45)

            hill_y = 0.0
            if i > 20:
                hill_y = math.sin(i * 0.032 + level_idx) * 260.0 + math.cos(i * 0.015) * 140.0

            props = []
            if i % 9 == 0:
                props.append({"side": -1.38, "kind": "TREE" if (i // 9) % 2 == 0 else "BUSH"})
            if i % 11 == 0:
                props.append({"side": 1.38, "kind": "BUSH" if (i // 11) % 2 == 0 else "TREE"})

            self.segments.append({
                "index": i,
                "curve": curve,
                "y": hill_y,
                "sign": None,
                "sign_checked": False,
                "props": props,
                "crosswalk": (i % 64 == 0)
            })

        # Minimapa del circuito
        self.minimap_pts = []
        mx, my, heading = 0.0, 0.0, -math.pi / 2
        for i in range(0, self.total_segs, 10):
            heading += self.segments[i]["curve"] * 0.035
            mx += math.cos(heading) * 3.0
            my += math.sin(heading) * 3.0
            self.minimap_pts.append((mx, my))

        min_x = min(pt[0] for pt in self.minimap_pts)
        max_x = max(pt[0] for pt in self.minimap_pts)
        min_y = min(pt[1] for pt in self.minimap_pts)
        max_y = max(pt[1] for pt in self.minimap_pts)
        span = max(1.0, max(max_x - min_x, max_y - min_y))
        self.minimap_norm = [
            (28 + int(((pt[0] - min_x) / span) * 105), 145 + int(((pt[1] - min_y) / span) * 155))
            for pt in self.minimap_pts
        ]

        max_kmh_veh = 180 if vehicle_key == "AUTO" else (120 if vehicle_key == "CAMION" else 95)

        # 2. Sucesión de 2 señales de Límite de Velocidad por nivel
        lim_1 = max(40, ((int(max_kmh_veh * 0.65)) // 10) * 10)
        lim_2 = max(60, ((int(max_kmh_veh * 0.85)) // 10) * 10)
        self.segments[50]["sign"] = {"type": "VELOCIDAD", "side": 1.15, "val": lim_1}
        self.segments[105]["sign"] = {"type": "VELOCIDAD", "side": 1.15, "val": lim_2}

        # 3. Señales de PARE con paso peatonal
        for pare_pos in (int(self.total_segs * 0.45), int(self.total_segs * 0.78)):
            if self.segments[pare_pos]["sign"] is None:
                self.segments[pare_pos]["sign"] = {
                    "type": "PARE",
                    "side": 1.15,
                    "val": 0,
                    "stop_timer": 3.0,
                    "completed": False,
                    "failed": False
                }
                self.segments[pare_pos]["crosswalk"] = True

        # 4. Señales de CURVA sincronizadas antes de cada curva
        safe_curve_kmh = int(max_kmh_veh * 0.82)
        for i in range(160, self.total_segs - 60, 160):
            block_id = i // 160
            if block_id % 2 == 1:
                sign_idx = i - 18
                peak_curve = self.segments[min(self.total_segs - 1, i + 40)]["curve"]
                direction = "CURVA_DER" if peak_curve >= 0 else "CURVA_IZQ"
                self.segments[sign_idx]["sign"] = {"type": direction, "side": 1.15, "val": safe_curve_kmh}

        # 5. Tráfico y obstáculos
        self.obstacles = []
        safe_warn_kmh = int(max_kmh_veh * 0.82)
        step = max(24, (self.total_segs - 70) // max(1, l_cfg["traffic"]))
        top_gear_colors = [(45, 75, 225), (175, 45, 185), (215, 45, 45), (50, 175, 85), (235, 195, 35)]
        for idx_o in range(50, self.total_segs - 35, step):
            lane = random.choice([-0.58, 0.0, 0.58])
            if vehicle_key == "VOLQUETE":
                obs_type = "CONOS" if random.random() < 0.45 else "COCHE"
            else:
                obs_type = "COCHE" if random.random() < (0.76 + level_idx * 0.04) else "CONOS"

            obs_col = random.choice(top_gear_colors)
            base_spd = l_cfg["traffic_speed"]
            spd = 0.0 if obs_type == "CONOS" else random.uniform(base_spd * 0.75, base_spd * 1.15)
            self.obstacles.append({
                "z": float(idx_o * SEG_LEN),
                "x": lane,
                "target_x": lane,
                "steer_dir": 0,
                "speed": spd,
                "type": obs_type,
                "color": obs_col,
                "hit_cd": 0.0
            })

            if obs_type == "CONOS":
                warn_idx = max(20, idx_o - 22)
                if self.segments[warn_idx]["sign"] is None:
                    self.segments[warn_idx]["sign"] = {"type": "PELIGRO", "side": -1.15, "val": safe_warn_kmh}

        # Peatones que atraviesan los pasos peatonales. Se mueven en
        # dirección transversal a la carretera y deben ceder ante el vehículo.
        self.pedestrians = []
        pedestrian_colors = [(220, 190, 150), (70, 130, 190), (190, 70, 70), (50, 180, 120)]
        for idx_ped in range(64, self.total_segs - 35, 64):
            pedestrian_count = 2 if idx_ped % 128 == 0 else 1
            for ped_no in range(pedestrian_count):
                self.pedestrians.append({
                    "z": float(idx_ped * SEG_LEN),
                    "x": -1.25 + ped_no * 0.42,
                    "speed": random.uniform(0.22, 0.38),
                    "direction": 1 if ped_no % 2 == 0 else -1,
                    "color": random.choice(pedestrian_colors),
                    "hit_cd": 0.0
                })

        self.player = {
            "x": 0.0,
            "z": 0.0,
            "speed": 0.0,
            "steer": 0.0,
            "damage": 0,
            "cargo_tilt": 0.0,
            "speed_limit": max_kmh_veh
        }

        self.braking = False
        self.time_left = float(l_cfg["time"] + 35)
        self.run_time = 0.0
        self.world_scroll = 0.0
        self.result_win = False
        self.result_reason = ""
        self.auto_next_timer = 0.0
        self.infractions = []
        self.active_pare = None
        self.state = "DRIVE"

    def notify(self, text, color=(255, 80, 60)):
        self.message = text
        self.msg_color = color
        self.msg_timer = 2.2

    def get_current_kmh(self):
        v_cfg = VEHICLES[self.selected_vehicle]
        max_kmh = 180 if self.selected_vehicle == "AUTO" else (120 if self.selected_vehicle == "CAMION" else 95)
        return int((self.player["speed"] / v_cfg["max_speed"]) * max_kmh)

    def get_distance_meters(self):
        return (self.player["z"] / SEG_LEN) * METERS_PER_SEG

    def update(self, dt):
        self.elapsed += dt
        if self.msg_timer > 0:
            self.msg_timer -= dt

        if self.state == "PAUSED":
            return

        if self.state == "PARK":
            was_finished = self.parking.finished
            self.parking.update(dt, pygame.key.get_pressed())
            self.audio.update_engine(abs(self.parking.car["speed"]) / 195.0)
            if not was_finished and self.parking.finished:
                self.audio.play("success" if self.parking.win else "warning")
            return

        level_count = len(PARKING_LEVELS) if self.selected_vehicle == "PARQUEO" else len(VEHICLES[self.selected_vehicle]["levels"])
        if self.state == "RESULT" and self.result_win and self.selected_level < level_count - 1:
            self.auto_next_timer -= dt
            if self.auto_next_timer <= 0:
                self.start_level(self.selected_vehicle, self.selected_level + 1)
            return

        if self.state != "DRIVE":
            return

        v_cfg = VEHICLES[self.selected_vehicle]
        p = self.player
        keys = pygame.key.get_pressed()

        accel = keys[pygame.K_UP] or keys[pygame.K_w]
        brake = keys[pygame.K_DOWN] or keys[pygame.K_s]
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        self.braking = brake

        self.run_time += dt
        self.time_left -= dt
        if self.time_left <= 0:
            self.time_left = 0
            self.result_win = False
            self.result_reason = "¡SE AGOTÓ EL TIEMPO DE ENTREGA!"
            self.state = "RESULT"
            self.audio.play("warning")
            return

        target_steer = (-1.0 if left else 0.0) + (1.0 if right else 0.0)
        p["steer"] += (target_steer - p["steer"]) * min(1.0, dt * 8.5)
        p["cargo_tilt"] += (p["steer"] * (p["speed"] / v_cfg["max_speed"]) - p["cargo_tilt"]) * min(1.0, dt * 5.0)

        seg_idx = min(self.total_segs - 1, int(p["z"] // SEG_LEN))
        next_idx = min(self.total_segs - 1, seg_idx + 1)
        cur_seg = self.segments[seg_idx]
        slope = (self.segments[next_idx]["y"] - cur_seg["y"]) / SEG_LEN

        road_limit = 0.88 - max(0.0, v_cfg["width_factor"] - 1.0) * 0.08
        max_spd = v_cfg["max_speed"]
        if abs(p["x"]) > road_limit * 0.78:
            max_spd *= 0.55

        slope_effect = -slope * 18.0
        if accel:
            p["speed"] = min(max_spd, max(0.0, p["speed"] + (v_cfg["accel"] + slope_effect) * dt))
        elif brake:
            p["speed"] = max(0.0, p["speed"] - v_cfg["brake"] * dt)
        else:
            drag = 135.0 if self.selected_vehicle in ("CAMION", "VOLQUETE") else 195.0
            p["speed"] = max(0.0, p["speed"] - drag * dt)

        spd_ratio = p["speed"] / v_cfg["max_speed"]
        self.audio.update_engine(spd_ratio)
        kmh = self.get_current_kmh()

        # --- CONTROL DE SEÑAL DE PARE CON CONTEO DE 3 SEGUNDOS ---
        self.active_pare = None
        for scan_i in range(max(0, seg_idx - 2), min(self.total_segs, seg_idx + 14)):
            s_cand = self.segments[scan_i]["sign"]
            if s_cand and s_cand["type"] == "PARE" and not s_cand["completed"] and not s_cand["failed"]:
                if seg_idx >= scan_i - 12 and seg_idx <= scan_i + 1:
                    self.active_pare = (scan_i, s_cand)
                    if kmh <= 5:
                        s_cand["stop_timer"] = max(0.0, s_cand["stop_timer"] - dt)
                        if s_cand["stop_timer"] <= 0.0:
                            s_cand["completed"] = True
                            self.time_left += 4.0
                            self.notify("¡PARE CUMPLIDO (3s)! PUEDES CONTINUAR (+4s)", (80, 235, 130))
                            self.audio.play("success")
                    break

        for past_i in range(max(0, seg_idx - 4), seg_idx):
            s_past = self.segments[past_i]["sign"]
            if s_past and s_past["type"] == "PARE" and not s_past["completed"] and not s_past["failed"]:
                s_past["failed"] = True
                m_pos = int(past_i * METERS_PER_SEG)
                self.infractions.append(f"No cumplió señal de PARE (conteo 3s) en {m_pos}m")
                self.notify("¡INFRACCIÓN! NO HICISTE EL PARE DE 3s", (255, 70, 70))

        # --- VERIFICAR SEÑALES AL CRUZARLAS ---
        if cur_seg["sign"] and not cur_seg["sign_checked"]:
            cur_seg["sign_checked"] = True
            s_info = cur_seg["sign"]
            m_pos = int(seg_idx * METERS_PER_SEG)

            if s_info["type"] == "VELOCIDAD":
                p["speed_limit"] = s_info["val"]
                if kmh > s_info["val"] + 4:
                    self.infractions.append(f"Límite {s_info['val']} Km/h incumplido (ibas a {kmh} Km/h) en {m_pos}m")
                    self.notify(f"¡INFRACCIÓN! LÍMITE {s_info['val']} Km/h", (255, 90, 60))
                else:
                    self.notify(f"LÍMITE {s_info['val']} Km/h CUMPLIDO", (80, 235, 130))

            elif s_info["type"] in ("CURVA_DER", "CURVA_IZQ"):
                if kmh > s_info["val"]:
                    dir_txt = "derecha" if s_info["type"] == "CURVA_DER" else "izquierda"
                    self.infractions.append(f"No redujo velocidad en Curva a la {dir_txt} ({kmh} > {s_info['val']} Km/h) en {m_pos}m")
                    self.notify(f"¡INFRACCIÓN! BAJA A <{s_info['val']} Km/h EN CURVA", (255, 160, 50))
                else:
                    self.notify("CURVA TOMADA A VELOCIDAD SEGURA", (80, 235, 130))

            elif s_info["type"] == "PELIGRO":
                if kmh > s_info["val"]:
                    self.infractions.append(f"Exceso de velocidad en Zona de Obra ({kmh} > {s_info['val']} Km/h) en {m_pos}m")
                    self.notify(f"¡INFRACCIÓN! BAJA A <{s_info['val']} Km/h EN OBRA", (255, 160, 50))
                else:
                    self.notify("ZONA DE OBRA SUPERADA CON PRECAUCIÓN", (80, 235, 130))

        curve_pull = 0.24 + self.selected_level * 0.025
        p["x"] += p["steer"] * v_cfg["steer_speed"] * spd_ratio * dt
        p["x"] -= cur_seg["curve"] * curve_pull * (spd_ratio ** 1.25) * dt
        p["x"] = max(-road_limit, min(road_limit, p["x"]))

        self.world_scroll += cur_seg["curve"] * p["speed"] * dt * 0.1
        p["z"] += p["speed"] * dt

        finish_z = (self.total_segs - 4) * SEG_LEN
        if p["z"] >= finish_z:
            if len(self.infractions) > 0:
                self.result_win = False
                self.result_reason = "¡NIVEL REPROBADO POR INCUMPLIR SEÑALES!"
            else:
                self.result_win = True
                level_count = len(VEHICLES[self.selected_vehicle]["levels"])
                if self.selected_level < level_count - 1:
                    self.result_reason = f"¡NIVEL {self.selected_level + 1} APROBADO SIN INFRACCIONES!"
                    self.auto_next_timer = 3.5
                else:
                    self.result_reason = "¡CAMPEONATO COMPLETADO AL 100%!"
            self.state = "RESULT"
            self.audio.play("success" if self.result_win else "warning")
            return

        hit_width = 0.26 * v_cfg["width_factor"]
        dmg_per_hit = 20 + self.selected_level * 5
        for obs in self.obstacles:
            if obs["hit_cd"] > 0:
                obs["hit_cd"] -= dt
            obs["z"] += obs["speed"] * dt

            if obs["type"] == "COCHE" and self.selected_level >= 1:
                if random.random() < dt * (0.30 + self.selected_level * 0.14):
                    obs["target_x"] = random.choice([-0.58, 0.0, 0.58])
                dx = obs["target_x"] - obs["x"]
                obs["steer_dir"] = 1 if dx > 0.05 else (-1 if dx < -0.05 else 0)
                obs["x"] += dx * min(1.0, dt * 2.4)

            if abs(obs["z"] - p["z"]) < 26 and abs(obs["x"] - p["x"]) < hit_width and obs["hit_cd"] <= 0:
                obs["hit_cd"] = 1.2
                p["speed"] *= 0.35
                p["damage"] = min(100, p["damage"] + dmg_per_hit)
                self.audio.play("collision")
                self.notify(f"¡IMPACTO! (+{dmg_per_hit}% DAÑO)", (255, 80, 60))
                if p["damage"] >= 100:
                    self.result_win = False
                    self.result_reason = "¡VEHÍCULO AVERIADO POR IMPACTOS!"
                    self.state = "RESULT"
                    return

        # Animación y detección de peatones en los pasos peatonales.
        pedestrian_hit_width = 0.28 * v_cfg["width_factor"]
        for ped in self.pedestrians:
            if ped["hit_cd"] > 0:
                ped["hit_cd"] -= dt

            ped["x"] += ped["speed"] * ped["direction"] * dt
            if ped["x"] > 1.25:
                ped["x"] = 1.25
                ped["direction"] = -1
            elif ped["x"] < -1.25:
                ped["x"] = -1.25
                ped["direction"] = 1

            if abs(ped["z"] - p["z"]) < 24 and abs(ped["x"] - p["x"]) < pedestrian_hit_width and ped["hit_cd"] <= 0:
                ped["hit_cd"] = 2.0
                p["speed"] *= 0.25
                p["damage"] = min(100, p["damage"] + 35)
                self.audio.play("collision")
                self.infractions.append("Atropelló a un peatón en el paso habilitado")
                self.notify("¡PELIGRO! ATROPELLASTE A UN PEATÓN", (255, 45, 45))
                if p["damage"] >= 100:
                    self.result_win = False
                    self.result_reason = "¡VEHÍCULO AVERIADO POR ATROPELLAR!"
                    self.state = "RESULT"
                    return

    def draw_traffic_sign(self, sign, sx, sy, s1):
        pole_w = max(3, int(9 * s1))
        pole_h = max(24, int(115 * s1))
        pygame.draw.rect(screen, (150, 155, 165), (sx - pole_w // 2, sy - pole_h, pole_w, pole_h))
        pygame.draw.rect(screen, (40, 45, 50), (sx - pole_w // 2, sy - pole_h, pole_w, pole_h), 1)

        r = max(12, int(44 * s1))
        cy = sy - pole_h
        stype = sign["type"]

        if stype == "PARE":
            pts = []
            for k in range(8):
                ang = math.radians(22.5 + k * 45)
                pts.append((sx + math.cos(ang) * r, cy + math.sin(ang) * r))
            fill_c = (40, 185, 85) if sign.get("completed") else (220, 25, 25)
            pygame.draw.polygon(screen, fill_c, pts)
            pygame.draw.polygon(screen, (255, 255, 255), pts, max(2, int(4 * s1)))
            if r >= 18:
                f_sign = pygame.font.SysFont("arial", max(10, int(18 * s1)), bold=True)
                lbl = "OK" if sign.get("completed") else "PARE"
                draw_text(screen, lbl, f_sign, (255, 255, 255), sx, cy, "center", shadow=False)

        elif stype == "VELOCIDAD":
            pygame.draw.circle(screen, (255, 255, 255), (sx, cy), r)
            pygame.draw.circle(screen, (220, 25, 25), (sx, cy), r, max(3, int(7 * s1)))
            if r >= 16:
                f_sign = pygame.font.SysFont("arial", max(11, int(24 * s1)), bold=True)
                draw_text(screen, str(sign["val"]), f_sign, (15, 15, 20), sx, cy, "center", shadow=False)

        elif stype in ("CURVA_DER", "CURVA_IZQ"):
            pts = [(sx, cy - r), (sx + r, cy), (sx, cy + r), (sx - r, cy)]
            pygame.draw.polygon(screen, (255, 205, 0), pts)
            pygame.draw.polygon(screen, (15, 15, 15), pts, max(2, int(4 * s1)))
            d = 1 if stype == "CURVA_DER" else -1
            lw = max(2, int(5 * s1))
            pygame.draw.line(screen, (15, 15, 15), (sx - d * r // 4, cy + r // 3), (sx - d * r // 4, cy - r // 6), lw)
            pygame.draw.line(screen, (15, 15, 15), (sx - d * r // 4, cy - r // 6), (sx + d * r // 3, cy - r // 6), lw)
            tip = (sx + d * int(r * 0.48), cy - r // 6)
            pygame.draw.polygon(screen, (15, 15, 15), [
                tip,
                (tip[0] - d * int(r * 0.25), tip[1] - int(r * 0.2)),
                (tip[0] - d * int(r * 0.25), tip[1] + int(r * 0.2))
            ])

        elif stype == "PELIGRO":
            pts = [(sx, cy - r), (sx + r, cy + int(r * 0.8)), (sx - r, cy + int(r * 0.8))]
            pygame.draw.polygon(screen, (255, 195, 0), pts)
            pygame.draw.polygon(screen, (200, 30, 20), pts, max(2, int(5 * s1)))
            if r >= 16:
                f_sign = pygame.font.SysFont("arial", max(12, int(28 * s1)), bold=True)
                draw_text(screen, "!", f_sign, (15, 15, 15), sx, cy + int(r * 0.15), "center", shadow=False)

    def draw(self):
        if self.state == "SELECT_VEHICLE":
            self.draw_vehicle_menu()
        elif self.state == "SELECT_LEVEL":
            self.draw_level_menu()
        elif self.state == "PARK":
            self.parking.draw(screen)
        elif self.state == "PAUSED":
            if getattr(self, "paused_from", None) == "PARK":
                self.parking.draw(screen)
            elif getattr(self, "paused_from", None) in ("DRIVE", "RESULT"):
                self.draw_road()
                if getattr(self, "paused_from", None) == "DRIVE":
                    draw_player_vehicle(screen, self.selected_vehicle, self.player, self.elapsed, WIDTH, HEIGHT, self.braking)
            self.draw_pause_overlay()
        elif self.state == "DRIVE":
            self.draw_road()
            draw_player_vehicle(screen, self.selected_vehicle, self.player, self.elapsed, WIDTH, HEIGHT, self.braking)
            self.draw_hud()
        elif self.state == "RESULT":
            self.draw_road()
            draw_player_vehicle(screen, self.selected_vehicle, self.player, self.elapsed, WIDTH, HEIGHT, self.braking)
            self.draw_result()

    def draw_vehicle_menu(self):
        screen.fill((22, 28, 42))
        draw_text(screen, "SIMULADOR DE MANEJO PROFESIONAL", font_xl, (255, 200, 40), WIDTH // 2, 78, "center")
        draw_text(screen, "SELECCIONA UN VEHÍCULO DE RUTA O EL MODO DE PARQUEO EN ESPACIOS PEQUEÑOS", font_sm, (180, 220, 255), WIDTH // 2, 132, "center")

        keys = ["AUTO", "CAMION", "VOLQUETE", "PARQUEO"]
        card_w, card_h = 282, 415
        gap = 24
        start_x = (WIDTH - (4 * card_w + 3 * gap)) // 2
        y = 185

        self.veh_rects = []
        for i, k in enumerate(keys):
            rx = start_x + i * (card_w + gap)
            rect = pygame.Rect(rx, y, card_w, card_h)
            self.veh_rects.append((k, rect))

            if k == "PARQUEO":
                accent = (75, 185, 255)
                pygame.draw.rect(screen, (30, 44, 68), rect, border_radius=14)
                pygame.draw.rect(screen, accent, rect, 4, border_radius=14)

                draw_parking_icon(screen, rx + card_w // 2, y + 135)
                draw_text(screen, "PARQUEO", font_md, accent, rx + card_w // 2, y + 220, "center")
                draw_text(screen, "ESPACIOS PEQUEÑOS", font_xs, (255, 230, 120), rx + card_w // 2, y + 255, "center")
                draw_text(screen, "15 MANIOBRAS DE PRECISIÓN", font_xs, (220, 235, 255), rx + card_w // 2, y + 285, "center")

                draw_text(screen, "Precisión:", font_xs, (200, 200, 200), rx + 22, y + 325)
                pygame.draw.rect(screen, (20, 24, 34), (rx + 108, y + 327, 150, 14), border_radius=4)
                pygame.draw.rect(screen, (80, 235, 140), (rx + 108, y + 327, 150, 14), border_radius=4)

                draw_text(screen, "Reversa:", font_xs, (200, 200, 200), rx + 22, y + 355)
                pygame.draw.rect(screen, (20, 24, 34), (rx + 108, y + 357, 150, 14), border_radius=4)
                pygame.draw.rect(screen, (75, 185, 255), (rx + 108, y + 357, 138, 14), border_radius=4)
            else:
                cfg = VEHICLES[k]
                pygame.draw.rect(screen, (34, 42, 60), rect, border_radius=14)
                pygame.draw.rect(screen, cfg["color"], rect, 4, border_radius=14)

                draw_vehicle_preview(screen, k, rx + card_w // 2, y + 140)
                title_short = "AUTO" if k == "AUTO" else ("CAMIÓN" if k == "CAMION" else "VOLQUETE")
                draw_text(screen, title_short, font_md, cfg["color"], rx + card_w // 2, y + 225, "center")
                draw_text(screen, "15 NIVELES CON SEÑALES", font_xs, (255, 255, 255), rx + card_w // 2, y + 265, "center")

                spd_pct = cfg["max_speed"] / 900.0
                peso_pct = 0.35 if k == "AUTO" else (0.75 if k == "CAMION" else 1.0)
                draw_text(screen, "Velocidad:", font_xs, (200, 200, 200), rx + 22, y + 315)
                pygame.draw.rect(screen, (20, 24, 34), (rx + 108, y + 317, 150, 14), border_radius=4)
                pygame.draw.rect(screen, (0, 220, 255), (rx + 108, y + 317, int(150 * spd_pct), 14), border_radius=4)

                draw_text(screen, "Carga:", font_xs, (200, 200, 200), rx + 22, y + 345)
                pygame.draw.rect(screen, (20, 24, 34), (rx + 108, y + 347, 150, 14), border_radius=4)
                pygame.draw.rect(screen, (255, 180, 40), (rx + 108, y + 347, int(150 * peso_pct), 14), border_radius=4)

        draw_text(screen, "HAZ CLIC EN UNA OPCIÓN PARA COMENZAR  |  [M] SILENCIAR / ACTIVAR AUDIO", font_sm, (220, 220, 220), WIDTH // 2, HEIGHT - 45, "center")

    def draw_level_menu(self):
        screen.fill((22, 28, 42))
        self.lvl_rects = []
        card_w, card_h = 390, 66
        gap_x, gap_y = 18, 14
        grid_w = 3 * card_w + 2 * gap_x
        rx = (WIDTH - grid_w) // 2
        dificultades = [
            "FÁCIL", "NORMAL", "MEDIO", "DIFÍCIL", "EXTREMO",
            "PRO", "EXPERTO", "AVANZADO", "TÉCNICO", "VETERANO",
            "ÉLITE", "MAESTRO", "COMPETICIÓN", "PROFESIONAL", "MÁXIMA EXIGENCIA"
        ]
        level_count = len(PARKING_LEVELS) if self.selected_vehicle == "PARQUEO" else len(VEHICLES[self.selected_vehicle]["levels"])

        if self.selected_vehicle == "PARQUEO":
            accent = (75, 185, 255)
            draw_text(screen, "PARQUEO EN ESPACIOS PEQUEÑOS - ELIGE MANIOBRA", font_lg, accent, WIDTH // 2, 75, "center")
            draw_text(screen, "ESTACIONA DENTRO DEL RECUADRO SIN CHOCAR Y MANTENTE DETENIDO 2 SEGUNDOS", font_sm, (210, 220, 235), WIDTH // 2, 125, "center")

            for i, lvl in enumerate(PARKING_LEVELS):
                col, row = i % 3, i // 3
                cx = rx + col * (card_w + gap_x)
                ry = 150 + row * (card_h + gap_y)
                rect = pygame.Rect(cx, ry, card_w, card_h)
                self.lvl_rects.append((i, rect))

                pygame.draw.rect(screen, (32, 44, 66), rect, border_radius=10)
                pygame.draw.rect(screen, accent, rect, 3, border_radius=10)

                draw_text(screen, lvl["name"], font_sm, (255, 255, 255), cx + 14, ry + 10)
                draw_text(screen, f"{dificultades[i]}  |  {lvl['time']}s", font_xs, (180, 225, 255), cx + card_w - 14, ry + 42, "right")
        else:
            v_cfg = VEHICLES[self.selected_vehicle]
            draw_text(screen, f"{v_cfg['title']} - SELECCIONA RUTA", font_lg, v_cfg["color"], WIDTH // 2, 75, "center")
            draw_text(screen, "PARA AVANZAR DE NIVEL DEBES COMPLETAR EL RECORRIDO CON 0 INFRACCIONES", font_sm, (210, 220, 235), WIDTH // 2, 125, "center")

            for i, lvl in enumerate(v_cfg["levels"]):
                col, row = i % 3, i // 3
                cx = rx + col * (card_w + gap_x)
                ry = 150 + row * (card_h + gap_y)
                rect = pygame.Rect(cx, ry, card_w, card_h)
                self.lvl_rects.append((i, rect))

                pygame.draw.rect(screen, (36, 44, 62), rect, border_radius=10)
                pygame.draw.rect(screen, v_cfg["color"], rect, 3, border_radius=10)

                draw_text(screen, lvl["name"], font_sm, (255, 255, 255), cx + 14, ry + 8)
                dist_m = int(lvl["dist"] * METERS_PER_SEG)
                info = f"{dist_m}m  |  {dificultades[i]}  |  {lvl['time'] + 35}s"
                draw_text(screen, info, font_xs, (180, 220, 255), cx + card_w - 14, ry + 42, "right")
        draw_text(
            screen,
            f"15 NIVELES DISPONIBLES - SELECCIONA UNO PARA COMENZAR",
            font_xs,
            (210, 220, 235),
            WIDTH // 2,
            HEIGHT - 100,
            "center"
        )
        draw_text(screen, "[ESC] VOLVER AL MENÚ PRINCIPAL", font_sm, (255, 215, 0), WIDTH // 2, HEIGHT - 40, "center")

    def draw_road(self):
        base_horizon = int(HEIGHT * 0.40)
        screen.fill((25, 145, 235) if self.selected_level != 2 else (18, 26, 48))

        shift = (self.world_scroll * 0.35) % 1280
        hill_col_1 = (135, 145, 45) if self.selected_level != 2 else (28, 42, 38)
        for rep in range(-1280, WIDTH + 1280, 1280):
            pts_h = [(rep - shift, base_horizon + 35)]
            for hx in range(0, 1281, 40):
                hy = base_horizon - 36 - int(math.sin(hx * 0.008) * 24 + math.cos(hx * 0.019) * 14)
                pts_h.append((rep + hx - shift, hy))
            pts_h.append((rep + 1280 - shift, base_horizon + 35))
            pygame.draw.polygon(screen, hill_col_1, pts_h)

        pygame.draw.rect(screen, (25, 125, 25) if self.selected_level != 2 else (18, 48, 24), (0, base_horizon, WIDTH, HEIGHT - base_horizon))

        p = self.player
        base_idx = int(p["z"] // SEG_LEN)
        player_y = self.segments[min(self.total_segs - 1, base_idx)]["y"]
        projected = []
        x_acc, dx_curve = 0.0, 0.0
        road_half = 450.0

        for n in range(1, 70):
            idx = base_idx + n
            if idx >= self.total_segs:
                break
            seg = self.segments[idx]
            dx_curve += seg["curve"] * 0.45
            x_acc += dx_curve

            cam_z = n * SEG_LEN - (p["z"] % SEG_LEN)
            if cam_z <= 1:
                cam_z = 1
            scale = 260.0 / cam_z
            rel_y = seg["y"] - player_y
            sy = base_horizon + int((195.0 - rel_y * 0.35) * scale)
            sx = WIDTH // 2 - int((p["x"] * road_half - x_acc) * scale)
            sw = int(road_half * scale)
            projected.append((n, seg, sx, sy, sw, scale))

        max_y = HEIGHT + 40
        for i in range(len(projected) - 1):
            n, seg, x2, y2, w2, _ = projected[i]
            _, _, x1, y1, w1, s1 = projected[i + 1]

            if y1 >= max_y:
                continue
            clip_y2 = min(y2, max_y)
            if clip_y2 <= y1:
                continue

            alt = (seg["index"] // 2) % 2 == 0
            g_col = (28, 132, 28) if alt else (20, 114, 20)
            if self.selected_level == 2:
                g_col = (20, 50, 26) if alt else (15, 40, 20)
            r_col = (72, 76, 82) if alt else (62, 66, 72)
            b_col = (225, 35, 35) if alt else (240, 240, 240)

            pygame.draw.rect(screen, g_col, (0, y1, WIDTH, clip_y2 - y1 + 1))

            bw1, bw2 = int(w1 * 1.13), int(w2 * 1.13)
            pygame.draw.polygon(screen, b_col, [(x1 - bw1, y1), (x1 + bw1, y1), (x2 + bw2, y2), (x2 - bw2, y2)])
            pygame.draw.polygon(screen, r_col, [(x1 - w1, y1), (x1 + w1, y1), (x2 + w2, y2), (x2 - w2, y2)])

            if alt:
                for lane_x in (-0.33, 0.33):
                    lx1 = x1 + int(w1 * lane_x)
                    lx2 = x2 + int(w2 * lane_x)
                    lw = max(2, int(6 * s1))
                    pygame.draw.line(screen, (235, 235, 235), (lx1, y1), (lx2, y2), lw)

            if seg["crosswalk"]:
                for stripe in (-0.75, -0.45, -0.15, 0.15, 0.45, 0.75):
                    sx_a1 = x1 + int(w1 * (stripe - 0.08))
                    sx_b1 = x1 + int(w1 * (stripe + 0.08))
                    sx_a2 = x2 + int(w2 * (stripe - 0.08))
                    sx_b2 = x2 + int(w2 * (stripe + 0.08))
                    pygame.draw.polygon(screen, (240, 240, 240), [(sx_a1, y1), (sx_b1, y1), (sx_b2, y2), (sx_a2, y2)])

            if seg["sign"] and seg["sign"]["type"] == "PARE":
                line_c = (60, 220, 110) if seg["sign"].get("completed") else (235, 45, 45)
                pygame.draw.polygon(screen, line_c, [(x1 - w1, y1), (x1 + w1, y1), (x2 + w2, y2), (x2 - w2, y2)])

            if seg["index"] >= self.total_segs - 5:
                pygame.draw.polygon(screen, (255, 255, 255), [(x1 - w1, y1), (x1 + w1, y1), (x2 + w2, y2), (x2 - w2, y2)])

            max_y = y1

        for i in range(len(projected) - 1, -1, -1):
            n, seg, x1, y1, w1, s1 = projected[i]
            if y1 > HEIGHT + 20:
                continue

            for prop in seg["props"]:
                px = int(x1 + prop["side"] * w1)
                if prop["kind"] == "TREE":
                    tw = max(4, int(14 * s1))
                    th = max(16, int(75 * s1))
                    pygame.draw.rect(screen, (110, 75, 45), (px - tw // 2, y1 - th, tw, th))
                    cr = max(10, int(36 * s1))
                    pygame.draw.circle(screen, (35, 115, 40), (px, y1 - th), cr)
                    pygame.draw.circle(screen, (55, 145, 55), (px - cr // 4, y1 - th - cr // 5), int(cr * 0.7))
                else:
                    br = max(7, int(22 * s1))
                    pygame.draw.ellipse(screen, (30, 100, 35), (px - br, y1 - br, br * 2, br))

            if seg["sign"]:
                sx_sign = int(x1 + seg["sign"]["side"] * w1)
                self.draw_traffic_sign(seg["sign"], sx_sign, y1, s1)

            for ped in self.pedestrians:
                if int(ped["z"] // SEG_LEN) == seg["index"]:
                    px = int(x1 + ped["x"] * w1)
                    ped_h = max(10, int(58 * s1))
                    ped_w = max(5, int(20 * s1))
                    py = int(y1 - ped_h)
                    pygame.draw.rect(screen, (45, 45, 50), (px - ped_w // 2, py + int(ped_h * 0.48), ped_w, int(ped_h * 0.52)), border_radius=3)
                    pygame.draw.circle(screen, (220, 185, 145), (px, py + int(ped_h * 0.18)), max(4, int(ped_h * 0.20)))
                    pygame.draw.rect(screen, ped["color"], (px - ped_w // 2, py + int(ped_h * 0.32), ped_w, int(ped_h * 0.32)), border_radius=3)

            for obs in self.obstacles:
                if int(obs["z"] // SEG_LEN) == seg["index"]:
                    ox = int(x1 + obs["x"] * w1)
                    oy = int(y1 - 2 * s1)
                    ow = max(24, int(135 * s1))
                    oh = max(16, int(76 * s1))
                    if obs["type"] == "CONOS":
                        for c_off in (-ow // 3, 0, ow // 3):
                            pts = [(ox + c_off, oy - oh // 2), (ox + c_off - ow // 8, oy), (ox + c_off + ow // 8, oy)]
                            pygame.draw.polygon(screen, (255, 110, 20), pts)
                    else:
                        draw_traffic_car_sprite(screen, ox, oy, ow, oh, obs["color"], obs.get("steer_dir", 0))

    def draw_hud(self):
        v_cfg = VEHICLES[self.selected_vehicle]
        l_cfg = v_cfg["levels"][self.selected_level]
        p = self.player
        dificultades = [
            "FÁCIL", "NORMAL", "MEDIO", "DIFÍCIL", "EXTREMO",
            "PRO", "EXPERTO", "AVANZADO", "TÉCNICO", "VETERANO",
            "ÉLITE", "MAESTRO", "COMPETICIÓN", "PROFESIONAL", "MÁXIMA EXIGENCIA"
        ]

        pygame.draw.rect(screen, (20, 26, 38), (20, 18, 380, 92), border_radius=8)
        pygame.draw.rect(screen, v_cfg["color"], (20, 18, 380, 92), 2, border_radius=8)
        draw_text(screen, f"{v_cfg['title']} [{dificultades[self.selected_level]}]", font_sm, v_cfg["color"], 34, 24)
        draw_text(screen, f"NIVEL {l_cfg['name']}", font_xs, (255, 255, 255), 34, 52)
        inf_c = (255, 90, 90) if self.infractions else (100, 235, 140)
        draw_text(screen, f"INFRACCIONES: {len(self.infractions)} (Máx: 0)", font_xs, inf_c, 34, 78)

        if len(self.minimap_norm) > 2:
            pygame.draw.lines(screen, (15, 18, 24), False, self.minimap_norm, 12)
            pygame.draw.lines(screen, (245, 245, 245), False, self.minimap_norm, 7)
            prog_idx = min(len(self.minimap_norm) - 1, int((p["z"] / max(1.0, self.total_segs * SEG_LEN)) * len(self.minimap_norm)))
            px_m, py_m = self.minimap_norm[prog_idx]
            pygame.draw.circle(screen, (220, 35, 35), (px_m, py_m), 7)
            pygame.draw.circle(screen, (255, 255, 255), (px_m, py_m), 7, 2)

        pygame.draw.rect(screen, (20, 26, 38), (WIDTH // 2 - 95, 18, 190, 64), border_radius=8)
        t_col = (255, 70, 70) if self.time_left < 10 else (255, 220, 50)
        draw_text(screen, "TIEMPO RESTANTE", font_xs, (200, 210, 225), WIDTH // 2, 32, "center")
        draw_text(screen, f"{self.time_left:05.1f} s", font_md, t_col, WIDTH // 2, 60, "center")

        total_m = (self.total_segs - 4) * METERS_PER_SEG
        dist_m = min(total_m, self.get_distance_meters())
        prog = min(1.0, dist_m / max(1.0, total_m))
        v_ms = dist_m / max(0.01, self.run_time)
        v_kmh_avg = v_ms * 3.6

        pygame.draw.rect(screen, (20, 26, 38), (WIDTH - 360, 18, 340, 142), border_radius=8)
        pygame.draw.rect(screen, (60, 220, 110), (WIDTH - 360, 18, 340, 142), 2, border_radius=8)

        rpm_ratio = (p["speed"] / v_cfg["max_speed"])
        bars = 18
        active_bars = int(rpm_ratio * bars)
        for b in range(bars):
            bx = WIDTH - 344 + b * 17
            by = 44 - int(math.sin((b / bars) * math.pi * 0.7) * 18)
            b_col = (40, 46, 58)
            if b < active_bars:
                b_col = (50, 225, 80) if b < 11 else ((245, 215, 40) if b < 15 else (235, 45, 45))
            pygame.draw.rect(screen, b_col, (bx, by, 13, 12), border_radius=2)

        draw_text(screen, f"Distancia (d): {int(dist_m)} / {int(total_m)} m", font_xs, (255, 255, 255), WIDTH - 345, 64)
        draw_text(screen, f"Tiempo (t): {self.run_time:05.1f} s", font_xs, (200, 225, 255), WIDTH - 345, 86)
        draw_text(screen, f"Vel. Media (d/t): {v_ms:04.1f} m/s ({int(v_kmh_avg)} Km/h)", font_xs, (255, 220, 60), WIDTH - 345, 108)

        pygame.draw.rect(screen, (40, 48, 65), (WIDTH - 345, 132, 310, 16), border_radius=5)
        pygame.draw.rect(screen, (60, 220, 110), (WIDTH - 345, 132, int(310 * prog), 16), border_radius=5)

        kmh = self.get_current_kmh()
        ms_inst = kmh / 3.6
        if kmh < 1:
            gear = "N"
        elif kmh < 35:
            gear = "1"
        elif kmh < 65:
            gear = "2"
        elif kmh < 95:
            gear = "3"
        elif kmh < 125:
            gear = "4"
        else:
            gear = "5"
        pygame.draw.rect(screen, (20, 26, 38), (20, HEIGHT - 125, 360, 105), border_radius=8)
        spd_col = (255, 70, 70) if kmh > p["speed_limit"] else (0, 230, 255)
        draw_text(screen, f"{kmh} Km/h ({ms_inst:.1f} m/s)  |  MARCHA {gear}", font_md, spd_col, 34, HEIGHT - 112)
        dmg_col = (255, 70, 70) if p["damage"] >= 50 else (120, 235, 130)
        draw_text(screen, f"DAÑO VEHÍCULO: {p['damage']}%", font_xs, dmg_col, 34, HEIGHT - 52)

        pygame.draw.circle(screen, (255, 255, 255), (332, HEIGHT - 72), 30)
        pygame.draw.circle(screen, (220, 25, 25), (332, HEIGHT - 72), 30, 5)
        draw_text(screen, str(p["speed_limit"]), font_sm, (15, 15, 20), 332, HEIGHT - 72, "center", shadow=False)

        draw_text(screen, "[W/ARRIBA] Acelerar  |  [S/ABAJO] Frenar  |  [H] Bocina  |  [P] Pausa  |  [M] Audio", font_xs, (235, 235, 235), WIDTH - 24, HEIGHT - 34, "right")

        if self.active_pare:
            _, pare_sign = self.active_pare
            box_w, box_h = 520, 115
            bx = WIDTH // 2 - box_w // 2
            by = 165
            pygame.draw.rect(screen, (165, 20, 20), (bx, by, box_w, box_h), border_radius=14)
            pygame.draw.rect(screen, (255, 255, 255), (bx, by, box_w, box_h), 4, border_radius=14)
            if kmh > 5:
                draw_text(screen, "¡SEÑAL DE PARE! FRENA A 0 Km/h", font_md, (255, 255, 255), WIDTH // 2, by + 36, "center")
                draw_text(screen, "Debes detenerte 3 segundos para continuar", font_sm, (255, 230, 120), WIDTH // 2, by + 78, "center")
            else:
                cnt = math.ceil(pare_sign["stop_timer"])
                draw_text(screen, f"DETENIDO EN PARE: {pare_sign['stop_timer']:.1f}s ({cnt})", font_md, (255, 255, 100), WIDTH // 2, by + 36, "center")
                draw_text(screen, "Mantente frenado hasta completar los 3 segundos...", font_sm, (255, 255, 255), WIDTH // 2, by + 78, "center")

        elif self.msg_timer > 0:
            draw_text(screen, self.message, font_md, self.msg_color, WIDTH // 2, 155, "center")

    def draw_pause_overlay(self):
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 175))
        screen.blit(ov, (0, 0))

        panel = pygame.Rect(WIDTH // 2 - 260, HEIGHT // 2 - 120, 520, 240)
        pygame.draw.rect(screen, (28, 35, 50), panel, border_radius=16)
        pygame.draw.rect(screen, (255, 210, 60), panel, 4, border_radius=16)
        draw_text(screen, "JUEGO EN PAUSA", font_lg, (255, 220, 60), WIDTH // 2, HEIGHT // 2 - 55, "center")
        draw_text(screen, "[P] CONTINUAR", font_md, (255, 255, 255), WIDTH // 2, HEIGHT // 2 + 20, "center")
        draw_text(screen, "[ESC] VOLVER A LAS OPCIONES", font_sm, (180, 220, 255), WIDTH // 2, HEIGHT // 2 + 72, "center")

    def draw_result(self):
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 205))
        screen.blit(ov, (0, 0))

        col = (80, 235, 120) if self.result_win else (255, 85, 75)
        draw_text(screen, self.result_reason, font_lg, col, WIDTH // 2, 95, "center")

        dist_m = self.get_distance_meters()
        v_ms = dist_m / max(0.01, self.run_time)
        v_kmh = v_ms * 3.6
        calc_str = f"CÁLCULO: v = {int(dist_m)}m / {self.run_time:.1f}s = {v_ms:.2f} m/s ({v_kmh:.1f} Km/h)"
        draw_text(screen, calc_str, font_md, (0, 230, 255), WIDTH // 2, 160, "center")

        rep_w, rep_h = 880, 320
        rx = WIDTH // 2 - rep_w // 2
        ry = 205
        pygame.draw.rect(screen, (26, 32, 46), (rx, ry, rep_w, rep_h), border_radius=12)
        border_c = (255, 95, 85) if self.infractions else (80, 235, 130)
        pygame.draw.rect(screen, border_c, (rx, ry, rep_w, rep_h), 3, border_radius=12)

        draw_text(screen, "REPORTE DE SEÑALES DE TRÁNSITO EN EL RECORRIDO:", font_sm, (255, 220, 60), WIDTH // 2, ry + 28, "center")

        if not self.infractions:
            draw_text(screen, "¡FELICITACIONES! CUMPLISTE TODAS LAS SEÑALES DE TRÁNSITO (0 INFRACCIONES)", font_sm, (80, 235, 130), WIDTH // 2, ry + 150, "center")
        else:
            for idx_i, inf_txt in enumerate(self.infractions[:7]):
                draw_text(screen, f"• {inf_txt}", font_sm, (255, 130, 120), rx + 35, ry + 65 + idx_i * 34)
            if len(self.infractions) > 7:
                draw_text(screen, f"... y {len(self.infractions) - 7} infracciones adicionales.", font_xs, (220, 180, 180), rx + 35, ry + 295)

        level_count = len(VEHICLES[self.selected_vehicle]["levels"])
        if self.result_win and self.selected_level < level_count - 1:
            sub = f"CARGANDO NIVEL {self.selected_level + 2} EN {max(0.0, self.auto_next_timer):.1f}s... (O PRESIONA [ENTER])"
        elif self.result_win:
            sub = "¡DOMINASTE TODOS LOS NIVELES DE ESTE VEHÍCULO!  |  [ESC] MENÚ"
        else:
            sub = "DEBES CUMPLIR TODAS LAS SEÑALES PARA PASAR — PRESIONA [R] PARA REINTENTAR  |  [ESC] MENÚ"
        draw_text(screen, sub, font_sm, (255, 225, 80), WIDTH // 2, HEIGHT - 65, "center")


def main():
    sim = DrivingSimulator()
    while True:
        dt = min(0.05, clock.tick(60) / 1000.0)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if sim.state == "SELECT_VEHICLE":
                    for k, rect in getattr(sim, "veh_rects", []):
                        if rect.collidepoint(event.pos):
                            sim.selected_vehicle = k
                            sim.state = "SELECT_LEVEL"
                            sim.level_scroll = 0
                elif sim.state == "SELECT_LEVEL":
                    for idx, rect in getattr(sim, "lvl_rects", []):
                        if rect.collidepoint(event.pos):
                            sim.start_level(sim.selected_vehicle, idx)
            if event.type == pygame.MOUSEBUTTONDOWN and sim.state == "SELECT_LEVEL":
                level_count = len(PARKING_LEVELS) if sim.selected_vehicle == "PARQUEO" else len(VEHICLES[sim.selected_vehicle]["levels"])
                if event.button == 4:
                    sim.level_scroll = max(0, sim.level_scroll - 1)
                elif event.button == 5:
                    sim.level_scroll = min(level_count - 5, sim.level_scroll + 1)

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if sim.state == "PAUSED":
                        sim.state = "SELECT_LEVEL"
                        sim.audio.set_mode("MENU")
                    elif sim.state == "SELECT_LEVEL":
                        sim.state = "SELECT_VEHICLE"
                    elif sim.state in ("DRIVE", "RESULT", "PARK"):
                        sim.state = "SELECT_LEVEL"
                        sim.audio.set_mode("MENU")
                elif event.key == pygame.K_p:
                    if sim.state in ("DRIVE", "PARK"):
                        sim.paused_from = sim.state
                        sim.state = "PAUSED"
                        sim.audio.set_mode("PAUSED")
                    elif sim.state == "PAUSED":
                        sim.state = sim.paused_from
                        sim.audio.set_mode(sim.paused_from)
                elif event.key == pygame.K_m:
                    sim.audio.toggle_mute()
                elif event.key == pygame.K_h and sim.state in ("DRIVE", "PARK"):
                    sim.audio.play("horn")
                elif sim.state == "PARK" and sim.parking.finished:
                    if not sim.parking.win and event.key == pygame.K_r:
                        sim.parking.start(sim.parking.level_idx)
                    elif sim.parking.win and sim.parking.level_idx < len(PARKING_LEVELS) - 1 and event.key == pygame.K_RETURN:
                        sim.parking.start(sim.parking.level_idx + 1)
                elif sim.state == "RESULT":
                    if not sim.result_win and event.key == pygame.K_r:
                        sim.start_level(sim.selected_vehicle, sim.selected_level)
                    elif sim.result_win and sim.selected_level < len(VEHICLES[sim.selected_vehicle]["levels"]) - 1 and event.key == pygame.K_RETURN:
                        sim.start_level(sim.selected_vehicle, sim.selected_level + 1)

        sim.update(dt)
        sim.draw()
        pygame.display.flip()


if __name__ == "__main__":
    main()