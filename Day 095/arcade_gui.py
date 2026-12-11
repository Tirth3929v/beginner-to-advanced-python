"""
Day 95: Custom 2D Highway Racing 60 FPS Animated Tkinter GUI
Features scrolling 4-lane asphalt, rumble curbs, roadside trees, vector supercars
with steering tilt, nitro flame jets, speed lines, pickups, and chiptune SFX.
"""

import math
import random
import tkinter as tk
from dataclasses import dataclass
from typing import List, Optional, Tuple

from racing_engine import DIFFICULTY_PRESETS, RacingEngine
from sound_fx import RacingSoundFX


CANVAS_W = 780
CANVAS_H = 740
HUD_TOP = 68
ROAD_LEFT = 150
ROAD_RIGHT = CANVAS_W - 150
ROAD_W = ROAD_RIGHT - ROAD_LEFT


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: int
    max_life: int
    size: float
    color: str


@dataclass
class FloatingPopup:
    x: float
    y: float
    text: str
    color: str
    life: int = 44


class HighwayRacerApp:
    """60 FPS Animated 2D Highway Racing Desktop Application."""

    def __init__(self, difficulty: str = "grand_prix", max_frames: Optional[int] = None):
        self.root = tk.Tk()
        self.root.title("Turbo Grand Prix • 2D Highway Racer (Day 95)")
        self.root.resizable(False, False)
        self.root.configure(bg="#090f24")

        self.canvas = tk.Canvas(
            self.root, width=CANVAS_W, height=CANVAS_H, bg="#0b132b", highlightthickness=0
        )
        self.canvas.pack()

        self.sfx = RacingSoundFX(enabled=True)
        self.difficulty = difficulty if difficulty in DIFFICULTY_PRESETS else "grand_prix"
        self.engine = RacingEngine(
            track_width=36,
            track_height=22,
            difficulty=self.difficulty,
            persist_high_score=True,
        )

        self.max_frames = max_frames
        self.frame_count = 0
        self.state = "TITLE"  # TITLE | PLAYING | PAUSED | GAME_OVER
        self.keys_held = set()
        self.shake_timer = 0
        self.shake_mag = 0.0
        self.scroll_px = 0.0
        self.is_new_high_score = False
        self.last_best = self.engine.high_score

        self.particles: List[Particle] = []
        self.popups: List[FloatingPopup] = []
        self._running = True

        self._bind_events()
        self.root.focus_force()

    def _bind_events(self) -> None:
        self.root.bind("<KeyPress>", self._on_key_press)
        self.root.bind("<KeyRelease>", self._on_key_release)
        self.root.bind("<FocusOut>", lambda _e: self.keys_held.clear())
        self.root.protocol("WM_DELETE_WINDOW", self._quit)
        self.canvas.bind("<Button-1>", self._on_click)

    def _on_click(self, event) -> None:
        if self.state == "TITLE":
            if 485 <= event.y <= 523:
                if 150 <= event.x <= 290:
                    self.difficulty = "cruise"
                    self.sfx.play("coin")
                    return
                if 320 <= event.x <= 460:
                    self.difficulty = "grand_prix"
                    self.sfx.play("coin")
                    return
                if 490 <= event.x <= 630:
                    self.difficulty = "hyper"
                    self.sfx.play("coin")
                    return
            self._start_race()
        elif self.state == "GAME_OVER":
            self._start_race()

    def _start_race(self) -> None:
        self.last_best = self.engine.high_score
        self.is_new_high_score = False
        self.engine.reset(difficulty=self.difficulty)
        self.particles.clear()
        self.popups.clear()
        self.shake_timer = 0
        self.state = "PLAYING"
        self.sfx.play("start")

    def _on_key_press(self, event) -> None:
        key = event.keysym.lower()
        self.keys_held.add(key)

        if key == "escape":
            self._quit()
            return
        if key == "m":
            self.sfx.toggle_mute()
            return

        if self.state == "TITLE":
            if key == "1":
                self.difficulty = "cruise"
                self.sfx.play("coin")
            elif key == "2":
                self.difficulty = "grand_prix"
                self.sfx.play("coin")
            elif key == "3":
                self.difficulty = "hyper"
                self.sfx.play("coin")
            elif key in ("space", "return"):
                self._start_race()
        elif self.state == "PLAYING":
            if key == "p":
                self.state = "PAUSED"
            elif key == "r":
                self._start_race()
        elif self.state == "PAUSED":
            if key in ("p", "space", "return"):
                self.state = "PLAYING"
            elif key == "r":
                self._start_race()
        elif self.state == "GAME_OVER":
            if key in ("r", "space", "return"):
                self._start_race()

    def _on_key_release(self, event) -> None:
        self.keys_held.discard(event.keysym.lower())

    def _quit(self) -> None:
        self._running = False
        try:
            self.root.destroy()
        except Exception:
            pass

    def _world_to_screen(self, wx: float, wy: float, sx_off: float = 0.0, sy_off: float = 0.0) -> Tuple[float, float]:
        # World road spans x in [3, 33] -> screen [ROAD_LEFT, ROAD_RIGHT]
        norm_x = (wx - 3.0) / (self.engine.track_width - 6.0)
        sx = ROAD_LEFT + norm_x * ROAD_W + sx_off
        sy = (CANVAS_H - 24) - (wy / self.engine.track_height) * (CANVAS_H - HUD_TOP - 32) + sy_off
        return sx, sy

    def _spawn_burst(self, sx: float, sy: float, color: str, count: int = 16, speed: float = 4.2) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.pi * 2)
            spd = random.uniform(speed * 0.3, speed)
            life = random.randint(15, 30)
            self.particles.append(
                Particle(
                    x=sx,
                    y=sy,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd,
                    life=life,
                    max_life=life,
                    size=random.uniform(2.5, 5.0),
                    color=color,
                )
            )

    def _process_events(self) -> None:
        for ev in self.engine.pop_events():
            sx, sy = self._world_to_screen(ev.x, ev.y)
            if ev.kind == "nitro_on":
                self.sfx.play("nitro")
            elif ev.kind == "coin":
                self.sfx.play("coin")
                self._spawn_burst(sx, sy, "#facc15", count=10, speed=3.2)
                self.popups.append(FloatingPopup(sx, sy - 10, ev.text, ev.color))
            elif ev.kind == "powerup":
                self.sfx.play("powerup")
                self._spawn_burst(sx, sy, ev.color, count=18, speed=4.0)
                self.popups.append(FloatingPopup(sx, sy - 14, ev.text, ev.color, life=55))
            elif ev.kind == "near_miss":
                self.sfx.play("near_miss")
                self._spawn_burst(sx, sy, "#38bdf8", count=10, speed=3.5)
                self.popups.append(FloatingPopup(sx, sy - 18, ev.text, "#38bdf8", life=48))
            elif ev.kind == "shield_hit":
                self.sfx.play("shield_hit")
                self.shake_timer = 12
                self.shake_mag = 5.0
                self._spawn_burst(sx, sy, "#34d399", count=24, speed=5.0)
                self.popups.append(FloatingPopup(sx, sy - 14, ev.text, "#34d399", life=55))
            elif ev.kind == "crash":
                self.sfx.play("crash")
                self.shake_timer = 22
                self.shake_mag = 9.0
                self._spawn_burst(sx, sy, "#ef4444", count=34, speed=6.0)
                self._spawn_burst(sx, sy, "#fde047", count=18, speed=3.8)
                if self.engine.score > self.last_best and self.engine.score > 0:
                    self.is_new_high_score = True
                self.state = "GAME_OVER"

    def _update_fx(self) -> None:
        # Scroll road smoothly based on vehicle speed (or cruise speed on title screen)
        spd = self.engine.speed if self.state == "PLAYING" else (65.0 if self.state == "TITLE" else 0.0)
        self.scroll_px = (self.scroll_px + spd * 0.14) % 80.0

        # Emit nitro exhaust particles when boosting
        if self.state == "PLAYING" and self.engine.is_nitro_active and not self.engine.crashed:
            px, py = self._world_to_screen(self.engine.player_x, self.engine.player_y)
            for offset in (-8, 8):
                self.particles.append(
                    Particle(
                        x=px + offset + random.uniform(-2, 2),
                        y=py + 28,
                        vx=random.uniform(-0.6, 0.6),
                        vy=random.uniform(3.5, 6.0),
                        life=12,
                        max_life=12,
                        size=random.uniform(3.0, 5.5),
                        color=random.choice(("#38bdf8", "#fb923c", "#fde047")),
                    )
                )

        next_p: List[Particle] = []
        for p in self.particles:
            p.x += p.vx
            p.y += p.vy
            p.life -= 1
            if p.life > 0:
                next_p.append(p)
        self.particles = next_p

        next_pop: List[FloatingPopup] = []
        for pop in self.popups:
            pop.y -= 1.0
            pop.life -= 1
            if pop.life > 0:
                next_pop.append(pop)
        self.popups = next_pop

        if self.shake_timer > 0:
            self.shake_timer -= 1

    def _draw_road(self, sx_off: float, sy_off: float) -> None:
        # Grass shoulders
        self.canvas.create_rectangle(0, HUD_TOP, ROAD_LEFT, CANVAS_H, fill="#064e3b", outline="")
        self.canvas.create_rectangle(ROAD_RIGHT, HUD_TOP, CANVAS_W, CANVAS_H, fill="#064e3b", outline="")

        # Asphalt highway
        self.canvas.create_rectangle(
            ROAD_LEFT + sx_off, HUD_TOP, ROAD_RIGHT + sx_off, CANVAS_H, fill="#1e293b", outline=""
        )

        # Animated red/white rumble curbs
        seg_h = 40
        offset = int(self.scroll_px) % (seg_h * 2)
        for y in range(HUD_TOP - seg_h * 2, CANVAS_H + seg_h, seg_h):
            ry = y + offset + sy_off
            is_red = ((y // seg_h) % 2) == 0
            curb_col = "#ef4444" if is_red else "#f8fafc"
            self.canvas.create_rectangle(ROAD_LEFT - 12 + sx_off, ry, ROAD_LEFT + sx_off, ry + seg_h, fill=curb_col, outline="")
            self.canvas.create_rectangle(ROAD_RIGHT + sx_off, ry, ROAD_RIGHT + 12 + sx_off, ry + seg_h, fill=curb_col, outline="")

        # Scrolling roadside trees
        tree_step = 160
        tree_off = int(self.scroll_px * 2) % tree_step
        for y in range(HUD_TOP - tree_step, CANVAS_H + tree_step, tree_step):
            ty = y + tree_off + sy_off
            for tx in (65, CANVAS_W - 65):
                self.canvas.create_oval(tx - 24, ty - 24, tx + 24, ty + 24, fill="#065f46", outline="#10b981", width=2)
                self.canvas.create_oval(tx - 12, ty - 14, tx + 12, ty + 10, fill="#10b981", outline="")

        # 3 Dashed lane dividers
        lane_w = ROAD_W / 4.0
        for idx in (1, 2, 3):
            lx = ROAD_LEFT + idx * lane_w + sx_off
            for y in range(HUD_TOP - 80, CANVAS_H + 80, 80):
                dy = y + self.scroll_px + sy_off
                self.canvas.create_rectangle(lx - 2, dy, lx + 2, dy + 42, fill="#cbd5e1", outline="")

        # Speed warp lines when cruising fast or boosting
        if self.state == "PLAYING" and (self.engine.speed > 130 or self.engine.is_nitro_active):
            line_col = "#38bdf8" if self.engine.is_nitro_active else "#94a3b8"
            for i in range(6):
                wx = ROAD_LEFT + 14 + (i % 2) * (ROAD_W - 28) + random.uniform(-6, 6)
                wy = random.uniform(HUD_TOP + 20, CANVAS_H - 40)
                self.canvas.create_line(wx, wy, wx, wy + random.uniform(35, 70), fill=line_col, width=2)

    def _draw_car_body(
        self,
        cx: float,
        cy: float,
        w: float,
        h: float,
        body_col: str,
        trim_col: str,
        tilt: float = 0.0,
        is_taxi: bool = False,
        is_player: bool = False,
    ) -> None:
        # Subtle lateral tilt offset for top-down banking feel
        top_shift = tilt * 0.35
        self.canvas.create_polygon(
            cx - w / 2 + top_shift, cy - h / 2,
            cx + w / 2 + top_shift, cy - h / 2,
            cx + w / 2, cy + h / 2,
            cx - w / 2, cy + h / 2,
            fill=body_col,
            outline=trim_col,
            width=2,
        )
        # Windshield
        self.canvas.create_polygon(
            cx - w * 0.34 + top_shift * 0.7, cy - h * 0.22,
            cx + w * 0.34 + top_shift * 0.7, cy - h * 0.22,
            cx + w * 0.38, cy + h * 0.08,
            cx - w * 0.38, cy + h * 0.08,
            fill="#0f172a",
            outline="#94a3b8",
            width=1,
        )
        # Headlights
        self.canvas.create_rectangle(cx - w * 0.38 + top_shift, cy - h / 2 - 2, cx - w * 0.16 + top_shift, cy - h / 2 + 3, fill="#fef08a", outline="")
        self.canvas.create_rectangle(cx + w * 0.16 + top_shift, cy - h / 2 - 2, cx + w * 0.38 + top_shift, cy - h / 2 + 3, fill="#fef08a", outline="")

        if is_taxi:
            self.canvas.create_rectangle(cx - 7, cy - 4, cx + 7, cy + 4, fill="#f8fafc", outline="#0f172a")
        if is_player:
            # Rear wing spoiler + brake/tail lights
            self.canvas.create_rectangle(cx - w * 0.54, cy + h * 0.38, cx + w * 0.54, cy + h * 0.50, fill="#0284c7", outline="#e0f2fe")
            tail_col = "#ff003c" if self.engine.is_braking else "#991b1b"
            self.canvas.create_rectangle(cx - w * 0.42, cy + h * 0.48, cx - w * 0.18, cy + h * 0.54, fill=tail_col, outline="")
            self.canvas.create_rectangle(cx + w * 0.18, cy + h * 0.48, cx + w * 0.42, cy + h * 0.54, fill=tail_col, outline="")

    def _draw_entities(self, sx_off: float, sy_off: float) -> None:
        # Pickups
        pu_meta = {
            "coin": ("$", "#facc15"),
            "nitro": ("N2O", "#38bdf8"),
            "shield": ("SHD", "#34d399"),
            "magnet": ("MAG", "#e879f9"),
        }
        for pu in self.engine.pickups:
            px, py = self._world_to_screen(pu.x, pu.y, sx_off, sy_off)
            label, col = pu_meta.get(pu.kind, ("*", "#ffffff"))
            r = 14 + math.sin(self.frame_count * 0.25) * 2
            self.canvas.create_oval(px - r, py - r, px + r, py + r, fill="#090f24", outline=col, width=2)
            self.canvas.create_text(px, py, text=label, fill=col, font=("Consolas", 9, "bold"))

        # Traffic vehicles
        car_styles = {
            "sedan": (34, 56, "#3b82f6", "#93c5fd", False),
            "taxi": (34, 56, "#eab308", "#fef08a", True),
            "sport": (34, 54, "#ef4444", "#fca5a5", False),
            "truck": (40, 74, "#64748b", "#cbd5e1", False),
        }
        for car in self.engine.traffic:
            cx, cy = self._world_to_screen(car.x, car.y, sx_off, sy_off)
            w, h, bcol, tcol, is_taxi = car_styles.get(car.kind, (34, 56, "#3b82f6", "#93c5fd", False))
            self._draw_car_body(cx, cy, w, h, bcol, tcol, is_taxi=is_taxi)

        # Player Supercar
        px, py = self._world_to_screen(self.engine.player_x, self.engine.player_y, sx_off, sy_off)
        if self.engine.is_nitro_active and not self.engine.crashed:
            jet = random.uniform(16, 26)
            self.canvas.create_polygon(px - 10, py + 28, px - 2, py + 28, px - 6, py + 28 + jet, fill="#38bdf8", outline="")
            self.canvas.create_polygon(px + 2, py + 28, px + 10, py + 28, px + 6, py + 28 + jet, fill="#38bdf8", outline="")

        self._draw_car_body(px, py, 36, 58, "#00f5ff", "#e0f2fe", tilt=self.engine.car_tilt, is_player=True)

        if self.engine.shield_timer > 0:
            sr = 38 + math.sin(self.frame_count * 0.25) * 2
            self.canvas.create_oval(px - sr, py - sr, px + sr, py + sr, outline="#34d399", width=2)

        # Particles & Popups
        for p in self.particles:
            ratio = p.life / max(1, p.max_life)
            sz = max(1.0, p.size * ratio)
            self.canvas.create_rectangle(p.x - sz, p.y - sz, p.x + sz, p.y + sz, fill=p.color, outline="")

        for pop in self.popups:
            self.canvas.create_text(pop.x, pop.y, text=pop.text, fill=pop.color, font=("Consolas", 11, "bold"))

    def _draw_hud(self) -> None:
        self.canvas.create_rectangle(0, 0, CANVAS_W, HUD_TOP, fill="#090f24", outline="")
        self.canvas.create_rectangle(0, HUD_TOP - 2, CANVAS_W, HUD_TOP, fill="#1e293b", outline="")

        # Speedometer
        spd_col = "#38bdf8" if self.engine.is_nitro_active else "#e2e8f0"
        self.canvas.create_text(20, 18, anchor="w", text="SPEED", fill="#94a3b8", font=("Consolas", 10, "bold"))
        self.canvas.create_text(20, 42, anchor="w", text=f"{int(self.engine.speed):3d} KM/H", fill=spd_col, font=("Consolas", 18, "bold"))

        # Nitro Gauge
        self.canvas.create_text(170, 18, anchor="w", text="NITRO", fill="#94a3b8", font=("Consolas", 10, "bold"))
        self.canvas.create_rectangle(170, 32, 300, 50, fill="#1e293b", outline="#38bdf8", width=1)
        fill_w = max(0, (self.engine.nitro_gauge / 100.0) * 130)
        bar_col = "#fde047" if self.engine.is_nitro_active else "#0ea5e9"
        if fill_w > 0:
            self.canvas.create_rectangle(170, 32, 170 + fill_w, 50, fill=bar_col, outline="")

        # Distance & Score
        self.canvas.create_text(380, 18, text="DIST", fill="#94a3b8", font=("Consolas", 10, "bold"))
        self.canvas.create_text(380, 42, text=f"{int(self.engine.distance)}m", fill="#4ade80", font=("Consolas", 16, "bold"))

        self.canvas.create_text(510, 18, text="SCORE", fill="#94a3b8", font=("Consolas", 10, "bold"))
        self.canvas.create_text(510, 42, text=f"{self.engine.score:06d}", fill="#facc15", font=("Consolas", 18, "bold"))

        mult = self.engine.get_multiplier()
        if mult > 1:
            self.canvas.create_rectangle(580, 26, 636, 52, fill="#701a75", outline="#e879f9")
            self.canvas.create_text(608, 39, text=f"x{mult}", fill="#f5d0fe", font=("Consolas", 12, "bold"))

        # Mute toggle pill
        mute_col = "#94a3b8" if self.sfx.muted else "#38bdf8"
        mute_txt = "[M] MUTED" if self.sfx.muted else "[M] SFX ON"
        self.canvas.create_rectangle(CANVAS_W - 116, 20, CANVAS_W - 16, 48, fill="#0f172a", outline=mute_col)
        self.canvas.create_text(CANVAS_W - 66, 34, text=mute_txt, fill=mute_col, font=("Consolas", 10, "bold"))

    def _draw_title(self) -> None:
        self.canvas.create_rectangle(115, 130, CANVAS_W - 115, 610, fill="#090f24", outline="#38bdf8", width=2)
        self.canvas.create_text(CANVAS_W / 2, 185, text="TURBO GRAND PRIX", fill="#00f5ff", font=("Consolas", 36, "bold"))
        self.canvas.create_text(CANVAS_W / 2, 224, text="2D HIGHWAY RACER • DAY 95", fill="#94a3b8", font=("Consolas", 12, "bold"))

        info = [
            f"HIGH SCORE: {self.engine.high_score:06d}",
            "STEER: [←/→ or A/D]   ACCEL: [↑/W]   BRAKE: [↓/S]   NITRO: [SPACE]",
            "COLLECT: [$] Coins   [N2O] Nitro Refill   [SHD] Shield   [MAG] Magnet",
            "NEAR MISSES: Overtake traffic closely to build x4 Score Combos!",
        ]
        for idx, line in enumerate(info):
            self.canvas.create_text(CANVAS_W / 2, 280 + idx * 36, text=line, fill="#e2e8f0", font=("Consolas", 11, "bold"))

        self.canvas.create_text(CANVAS_W / 2, 455, text="SELECT TRAFFIC MODE (1 / 2 / 3 or Click):", fill="#94a3b8", font=("Consolas", 11, "bold"))
        pills = [("1: CRUISE", "cruise", 150), ("2: GRAND PRIX", "grand_prix", 320), ("3: HYPER", "hyper", 490)]
        for text, key, x0 in pills:
            sel = self.difficulty == key
            self.canvas.create_rectangle(x0, 485, x0 + 140, 523, fill="#0e7490" if sel else "#0f172a", outline="#00f5ff" if sel else "#334155", width=2)
            self.canvas.create_text(x0 + 70, 504, text=text, fill="#ffffff" if sel else "#94a3b8", font=("Consolas", 11, "bold"))

        if (self.frame_count // 20) % 2 == 0:
            self.canvas.create_text(CANVAS_W / 2, 570, text="[ PRESS SPACE OR CLICK TO START RACE ]", fill="#facc15", font=("Consolas", 15, "bold"))

    def _draw_pause(self) -> None:
        self.canvas.create_rectangle(210, 260, CANVAS_W - 210, 440, fill="#090f24", outline="#38bdf8", width=3)
        self.canvas.create_text(CANVAS_W / 2, 310, text="RACE PAUSED", fill="#38bdf8", font=("Consolas", 26, "bold"))
        self.canvas.create_text(CANVAS_W / 2, 365, text="[P] Resume   •   [R] Restart   •   [ESC] Quit", fill="#e2e8f0", font=("Consolas", 12, "bold"))

    def _draw_game_over(self) -> None:
        self.canvas.create_rectangle(170, 180, CANVAS_W - 170, 540, fill="#090f24", outline="#ef4444", width=3)
        self.canvas.create_text(CANVAS_W / 2, 226, text="WRECKED!", fill="#ef4444", font=("Consolas", 34, "bold"))

        if self.is_new_high_score:
            self.canvas.create_rectangle(CANVAS_W / 2 - 125, 258, CANVAS_W / 2 + 125, 288, fill="#713f12", outline="#facc15", width=2)
            self.canvas.create_text(CANVAS_W / 2, 273, text="★ NEW HIGH SCORE! ★", fill="#fde047", font=("Consolas", 12, "bold"))

        rows = [
            f"FINAL SCORE    : {self.engine.score:06d}",
            f"HIGH SCORE     : {self.engine.high_score:06d}",
            f"DISTANCE       : {int(self.engine.distance)} m",
            f"TOP SPEED      : {int(self.engine.top_speed_reached)} km/h",
            f"OVERTAKES      : {self.engine.overtakes} (Near Misses: {self.engine.near_misses})",
        ]
        for idx, line in enumerate(rows):
            self.canvas.create_text(CANVAS_W / 2, 322 + idx * 30, text=line, fill="#e2e8f0", font=("Consolas", 13, "bold"))

        self.canvas.create_text(CANVAS_W / 2, 502, text="[R / SPACE] RACE AGAIN    [ESC] QUIT", fill="#facc15", font=("Consolas", 14, "bold"))

    def _tick(self) -> None:
        if not self._running:
            return

        self.frame_count += 1

        if self.state == "PLAYING":
            steer = 0.0
            if "left" in self.keys_held or "a" in self.keys_held:
                steer -= 1.0
            if "right" in self.keys_held or "d" in self.keys_held:
                steer += 1.0
            accel = any(k in self.keys_held for k in ("up", "w"))
            brake = any(k in self.keys_held for k in ("down", "s"))
            nitro = "space" in self.keys_held

            self.engine.step_realtime(steer_input=steer, accelerate=accel, brake=brake, nitro=nitro)
            self._process_events()

        self._update_fx()

        sx_off = random.uniform(-self.shake_mag, self.shake_mag) if self.shake_timer > 0 else 0.0
        sy_off = random.uniform(-self.shake_mag, self.shake_mag) if self.shake_timer > 0 else 0.0

        self.canvas.delete("all")
        self._draw_road(sx_off, sy_off)
        if self.state != "TITLE":
            self._draw_entities(sx_off, sy_off)
        self._draw_hud()

        if self.state == "TITLE":
            self._draw_title()
        elif self.state == "PAUSED":
            self._draw_pause()
        elif self.state == "GAME_OVER":
            self._draw_game_over()

        if self.max_frames is not None and self.frame_count >= self.max_frames:
            self._quit()
            return

        self.root.after(16, self._tick)

    def run(self) -> None:
        self.root.after(16, self._tick)
        self.root.mainloop()


def run_racing_gui(difficulty: str = "grand_prix", max_frames: Optional[int] = None) -> None:
    """Launches the 60 FPS animated 2D Highway Racing GUI."""
    app = HighwayRacerApp(difficulty=difficulty, max_frames=max_frames)
    app.run()
