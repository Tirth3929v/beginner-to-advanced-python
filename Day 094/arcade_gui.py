"""
Day 94: Space Invaders 60 FPS Animated Tkinter Arcade Renderer
Features pixel-art animated invaders, parallax starfield, particle explosions,
screen shake, Mystery UFO, power-up capsules, combo HUD, and chiptune audio.
"""

import math
import random
import tkinter as tk
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from sound_fx import SoundFXManager
from space_engine import DIFFICULTY_SETTINGS, SpaceInvadersEngine


CANVAS_W = 860
CANVAS_H = 720
HUD_TOP = 66
FIELD_PAD_X = 36
FIELD_TOP = 84
FIELD_BOTTOM = CANVAS_H - 56


# Crisp classic 2-frame pixel-art invader bitmaps
SPRITES: Dict[str, List[List[str]]] = {
    "squid": [
        [
            "...##...",
            "..####..",
            ".######.",
            "##.##.##",
            "########",
            "..#..#..",
            ".#.##.#.",
            "#.#..#.#",
        ],
        [
            "...##...",
            "..####..",
            ".######.",
            "##.##.##",
            "########",
            ".#.##.#.",
            "#......#",
            ".#....#.",
        ],
    ],
    "crab": [
        [
            "..#.....#..",
            "...#...#...",
            "..#######..",
            ".##.###.##.",
            "###########",
            "#.#######.#",
            "#.#.....#.#",
            "...##.##...",
        ],
        [
            "..#.....#..",
            "#..#...#..#",
            "#.#######.#",
            "###.###.###",
            "###########",
            ".#########.",
            "..#.....#..",
            ".#.......#.",
        ],
    ],
    "octopus": [
        [
            "....####....",
            ".##########.",
            "############",
            "###..##..###",
            "############",
            "...##..##...",
            "..##.##.##..",
            "##........##",
        ],
        [
            "....####....",
            ".##########.",
            "############",
            "###..##..###",
            "############",
            "..###..###..",
            ".##..##..##.",
            "..##....##..",
        ],
    ],
    "ufo": [
        [
            "....######....",
            "..##########..",
            ".############.",
            "##.##.##.##.##",
            "##############",
            "..###....###..",
        ],
        [
            "....######....",
            "..##########..",
            ".############.",
            "#.###.##.###.#",
            "##############",
            "..###....###..",
        ],
    ],
}


@dataclass
class Star:
    x: float
    y: float
    speed: float
    size: int
    color: str
    phase: float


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


def _precompute_spans(matrix: List[str]) -> List[Tuple[int, int, int]]:
    """Merges horizontal pixel runs into (row, col_start, col_end) tuples for fast Canvas rendering."""
    spans: List[Tuple[int, int, int]] = []
    for r, row in enumerate(matrix):
        c = 0
        while c < len(row):
            if row[c] == "#":
                start = c
                while c < len(row) and row[c] == "#":
                    c += 1
                spans.append((r, start, c))
            else:
                c += 1
    return spans


COMPILED_SPRITES: Dict[str, List[Tuple[int, int, List[Tuple[int, int, int]]]]] = {
    kind: [(len(frames[f][0]), len(frames[f]), _precompute_spans(frames[f])) for f in range(len(frames))]
    for kind, frames in SPRITES.items()
}


class SpaceInvadersArcadeApp:
    """Interactive 60 FPS Space Invaders Desktop Arcade Cabinet."""

    def __init__(self, difficulty: str = "arcade", max_frames: Optional[int] = None):
        self.root = tk.Tk()
        self.root.title("Space Invaders • 1978 Neon Arcade (Day 94)")
        self.root.resizable(False, False)
        self.root.configure(bg="#050816")

        self.canvas = tk.Canvas(
            self.root,
            width=CANVAS_W,
            height=CANVAS_H,
            bg="#050816",
            highlightthickness=0,
        )
        self.canvas.pack()

        self.sfx = SoundFXManager(enabled=True)
        self.difficulty = difficulty if difficulty in DIFFICULTY_SETTINGS else "arcade"
        self.engine = SpaceInvadersEngine(
            width=50,
            height=24,
            difficulty=self.difficulty,
            persist_high_score=True,
        )

        self.max_frames = max_frames
        self.frame_count = 0
        self.state = "TITLE"  # TITLE | PLAYING | PAUSED | GAME_OVER
        self.keys_held = set()
        self.muzzle_flash = 0
        self.shake_timer = 0
        self.shake_mag = 0.0
        self.is_new_high_score = False
        self.last_score_before_run = self.engine.high_score

        rng = random.Random(94)
        star_colors = ("#334155", "#475569", "#94a3b8", "#38bdf8", "#e2e8f0")
        self.stars: List[Star] = [
            Star(
                x=rng.uniform(0, CANVAS_W),
                y=rng.uniform(0, CANVAS_H),
                speed=rng.choice((0.4, 0.85, 1.55)),
                size=rng.choice((1, 1, 2, 2, 3)),
                color=rng.choice(star_colors),
                phase=rng.uniform(0, math.pi * 2),
            )
            for _ in range(95)
        ]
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
            # Allow clicking difficulty pills
            if 510 <= event.y <= 548:
                if 205 <= event.x <= 345:
                    self._select_difficulty("cadet")
                    return
                if 360 <= event.x <= 500:
                    self._select_difficulty("arcade")
                    return
                if 515 <= event.x <= 655:
                    self._select_difficulty("nightmare")
                    return
            self._start_game()
        elif self.state == "GAME_OVER":
            self._start_game()

    def _select_difficulty(self, diff: str) -> None:
        self.difficulty = diff
        self.sfx.play("powerup")

    def _start_game(self) -> None:
        self.last_score_before_run = self.engine.high_score
        self.is_new_high_score = False
        self.engine.reset(difficulty=self.difficulty)
        self.particles.clear()
        self.popups.clear()
        self.muzzle_flash = 0
        self.shake_timer = 0
        self.state = "PLAYING"
        self.sfx.play("wave_clear")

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
                self._select_difficulty("cadet")
            elif key == "2":
                self._select_difficulty("arcade")
            elif key == "3":
                self._select_difficulty("nightmare")
            elif key in ("space", "return"):
                self._start_game()
        elif self.state == "PLAYING":
            if key == "p":
                self.state = "PAUSED"
            elif key == "r":
                self._start_game()
        elif self.state == "PAUSED":
            if key in ("p", "space", "return"):
                self.state = "PLAYING"
            elif key == "r":
                self._start_game()
        elif self.state == "GAME_OVER":
            if key == "1":
                self._select_difficulty("cadet")
                self._start_game()
            elif key == "2":
                self._select_difficulty("arcade")
                self._start_game()
            elif key == "3":
                self._select_difficulty("nightmare")
                self._start_game()
            elif key in ("r", "space", "return"):
                self._start_game()

    def _on_key_release(self, event) -> None:
        self.keys_held.discard(event.keysym.lower())

    def _quit(self) -> None:
        self._running = False
        try:
            self.root.destroy()
        except Exception:
            pass

    def _world_to_screen(self, wx: float, wy: float, sx_off: float = 0.0, sy_off: float = 0.0) -> Tuple[float, float]:
        usable_w = CANVAS_W - 2 * FIELD_PAD_X
        usable_h = FIELD_BOTTOM - FIELD_TOP
        sx = FIELD_PAD_X + (wx / self.engine.width) * usable_w + sx_off
        sy = FIELD_BOTTOM - (wy / self.engine.height) * usable_h + sy_off
        return sx, sy

    def _draw_sprite(
        self,
        cx: float,
        cy: float,
        kind: str,
        frame_idx: int,
        pixel_size: float,
        color: str,
    ) -> None:
        frames = COMPILED_SPRITES[kind]
        w_cells, h_cells, spans = frames[frame_idx % len(frames)]
        x0 = cx - (w_cells * pixel_size) / 2.0
        y0 = cy - (h_cells * pixel_size) / 2.0
        for row, start_c, end_c in spans:
            self.canvas.create_rectangle(
                x0 + start_c * pixel_size,
                y0 + row * pixel_size,
                x0 + end_c * pixel_size,
                y0 + (row + 1) * pixel_size,
                fill=color,
                outline="",
            )

    def _spawn_burst(
        self,
        sx: float,
        sy: float,
        color: str,
        count: int = 16,
        speed: float = 4.2,
        size: float = 3.5,
    ) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.pi * 2)
            spd = random.uniform(speed * 0.3, speed)
            life = random.randint(16, 32)
            self.particles.append(
                Particle(
                    x=sx,
                    y=sy,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd,
                    life=life,
                    max_life=life,
                    size=random.uniform(size * 0.6, size * 1.4),
                    color=color,
                )
            )

    def _process_engine_events(self) -> None:
        for ev in self.engine.pop_events():
            sx, sy = self._world_to_screen(ev.x, ev.y)
            if ev.kind == "laser_fire":
                self.sfx.play("laser")
                self.muzzle_flash = 4
            elif ev.kind == "laser_spread":
                self.sfx.play("spread")
                self.muzzle_flash = 6
            elif ev.kind == "explosion":
                self.sfx.play("explosion")
                self._spawn_burst(sx, sy, ev.color, count=18, speed=4.4, size=3.4)
                if ev.text:
                    self.popups.append(FloatingPopup(sx, sy - 8, ev.text, ev.color))
            elif ev.kind == "ufo_spawn":
                self.sfx.play("ufo")
            elif ev.kind == "ufo_hit":
                self.sfx.play("explosion")
                self.shake_timer = 14
                self.shake_mag = 6.0
                self._spawn_burst(sx, sy, "#fb7185", count=28, speed=5.5, size=4.2)
                self._spawn_burst(sx, sy, "#fde047", count=14, speed=3.5, size=3.0)
                if ev.text:
                    self.popups.append(FloatingPopup(sx, sy - 10, ev.text, "#fde047", life=60))
            elif ev.kind == "clash":
                self._spawn_burst(sx, sy, "#fde047", count=10, speed=2.8, size=2.5)
            elif ev.kind == "bunker_hit":
                self._spawn_burst(sx, sy, ev.color, count=7, speed=2.5, size=2.4)
            elif ev.kind == "powerup_pickup":
                self.sfx.play("powerup")
                self._spawn_burst(sx, sy, ev.color, count=20, speed=4.0, size=3.2)
                if ev.text:
                    self.popups.append(FloatingPopup(sx, sy - 16, ev.text, ev.color, life=55))
            elif ev.kind == "shield_block":
                self._spawn_burst(sx, sy, "#34d399", count=14, speed=3.5, size=3.0)
                self.popups.append(FloatingPopup(sx, sy - 14, "BLOCKED!", "#34d399", life=30))
            elif ev.kind == "player_hit":
                self.sfx.play("player_hit")
                self.shake_timer = 18
                self.shake_mag = 8.0
                self._spawn_burst(sx, sy, "#ef4444", count=26, speed=5.2, size=4.0)
                self._spawn_burst(sx, sy, "#fbbf24", count=14, speed=3.0, size=3.0)
            elif ev.kind == "wave_clear":
                self.sfx.play("wave_clear")
                self.popups.append(FloatingPopup(CANVAS_W / 2.0, CANVAS_H / 2.0 - 40, ev.text, "#38bdf8", life=70))
            elif ev.kind == "game_over":
                self.sfx.play("game_over")
                if self.engine.score > self.last_score_before_run and self.engine.score > 0:
                    self.is_new_high_score = True
                self.state = "GAME_OVER"

    def _update_fx(self) -> None:
        warp = 3.2 if (self.state == "PLAYING" and self.engine.wave_banner_timer > 35) else 1.0
        for st in self.stars:
            st.y += st.speed * warp
            if st.y > CANVAS_H:
                st.y = 0
                st.x = random.uniform(0, CANVAS_W)

        next_particles: List[Particle] = []
        for p in self.particles:
            p.x += p.vx
            p.y += p.vy
            p.vx *= 0.94
            p.vy *= 0.94
            p.life -= 1
            if p.life > 0:
                next_particles.append(p)
        self.particles = next_particles

        next_popups: List[FloatingPopup] = []
        for pop in self.popups:
            pop.y -= 0.9
            pop.life -= 1
            if pop.life > 0:
                next_popups.append(pop)
        self.popups = next_popups

        if self.muzzle_flash > 0:
            self.muzzle_flash -= 1
        if self.shake_timer > 0:
            self.shake_timer -= 1

    def _draw_background(self, sx_off: float, sy_off: float) -> None:
        # Subtle deep-space nebula band & horizon grid line
        self.canvas.create_rectangle(0, HUD_TOP, CANVAS_W, HUD_TOP + 2, fill="#1e293b", outline="")
        for st in self.stars:
            twinkle = math.sin(self.frame_count * 0.08 + st.phase)
            if twinkle > -0.7:
                self.canvas.create_rectangle(
                    st.x + sx_off * 0.3,
                    st.y + sy_off * 0.3,
                    st.x + st.size + sx_off * 0.3,
                    st.y + st.size + sy_off * 0.3,
                    fill=st.color,
                    outline="",
                )
        # Ground energy line
        gy = FIELD_BOTTOM + 12 + sy_off
        self.canvas.create_line(FIELD_PAD_X, gy, CANVAS_W - FIELD_PAD_X, gy, fill="#0ea5e9", width=2)

    def _draw_hud(self) -> None:
        self.canvas.create_rectangle(0, 0, CANVAS_W, HUD_TOP, fill="#090f24", outline="")

        # Score & Combo
        self.canvas.create_text(
            24, 18, anchor="w", text="SCORE", fill="#94a3b8", font=("Consolas", 10, "bold")
        )
        self.canvas.create_text(
            24, 42, anchor="w", text=f"{self.engine.score:06d}", fill="#38bdf8", font=("Consolas", 20, "bold")
        )

        mult = self.engine.get_score_multiplier()
        if mult > 1:
            self.canvas.create_rectangle(142, 27, 224, 53, fill="#701a75", outline="#e879f9", width=1)
            self.canvas.create_text(
                183, 40, text=f"MULT x{mult}", fill="#f5d0fe", font=("Consolas", 10, "bold")
            )

        # High score & Wave
        self.canvas.create_text(
            CANVAS_W / 2 - 70, 18, text="HIGH SCORE", fill="#94a3b8", font=("Consolas", 10, "bold")
        )
        self.canvas.create_text(
            CANVAS_W / 2 - 70, 42, text=f"{self.engine.high_score:06d}", fill="#facc15", font=("Consolas", 18, "bold")
        )

        self.canvas.create_text(
            CANVAS_W / 2 + 80, 18, text=f"WAVE • {self.difficulty.upper()}", fill="#94a3b8", font=("Consolas", 10, "bold")
        )
        self.canvas.create_text(
            CANVAS_W / 2 + 80, 42, text=f"#{self.engine.wave:02d}", fill="#4ade80", font=("Consolas", 18, "bold")
        )

        # Lives & Sound Toggle
        self.canvas.create_text(
            CANVAS_W - 140, 18, anchor="e", text="LIVES", fill="#94a3b8", font=("Consolas", 10, "bold")
        )
        for i in range(max(0, self.engine.player_lives)):
            lx = CANVAS_W - 150 - i * 24
            ly = 42
            self.canvas.create_polygon(
                lx, ly - 8, lx - 8, ly + 6, lx + 8, ly + 6, fill="#00f5ff", outline="#e0f2fe"
            )

        mute_bg = "#334155" if self.sfx.muted else "#0f2942"
        mute_txt = "[M] MUTED" if self.sfx.muted else "[M] SFX ON"
        mute_col = "#94a3b8" if self.sfx.muted else "#38bdf8"
        self.canvas.create_rectangle(CANVAS_W - 118, 20, CANVAS_W - 18, 48, fill=mute_bg, outline=mute_col, width=1)
        self.canvas.create_text(CANVAS_W - 68, 34, text=mute_txt, fill=mute_col, font=("Consolas", 10, "bold"))

    def _draw_powerup_bars(self) -> None:
        active = [(k, v) for k, v in self.engine.powerup_timers.items() if v > 0]
        if not active:
            self.canvas.create_text(
                CANVAS_W / 2,
                CANVAS_H - 18,
                text="MOVE: [←/→ or A/D]   FIRE: [SPACE]   PAUSE: [P]   MUTE: [M]   RESTART: [R]",
                fill="#64748b",
                font=("Consolas", 10),
            )
            return

        meta = {
            "rapid": ("RAPID FIRE", "#38bdf8", 480),
            "spread": ("SPREAD SHOT", "#facc15", 420),
            "shield": ("ENERGY SHIELD", "#34d399", 480),
            "score2x": ("2X SCORE", "#e879f9", 600),
        }
        start_x = 30
        for kind, ticks in active:
            label, col, max_t = meta[kind]
            ratio = min(1.0, ticks / max_t)
            self.canvas.create_text(
                start_x, CANVAS_H - 27, anchor="w", text=label, fill=col, font=("Consolas", 9, "bold")
            )
            self.canvas.create_rectangle(start_x, CANVAS_H - 17, start_x + 150, CANVAS_H - 9, fill="#1e293b", outline=col)
            self.canvas.create_rectangle(start_x, CANVAS_H - 17, start_x + 150 * ratio, CANVAS_H - 9, fill=col, outline="")
            start_x += 175

    def _draw_playfield(self, sx_off: float, sy_off: float) -> None:
        # Bunkers with progressive visual erosion
        bunker_palette = {4: ("#22c55e", "#86efac"), 3: ("#84cc16", "#bef264"), 2: ("#f59e0b", "#fde68a"), 1: ("#ef4444", "#fca5a5")}
        for b in self.engine.bunkers:
            if b.health <= 0:
                continue
            bx, by = self._world_to_screen(b.x, b.y, sx_off, sy_off)
            fill_col, rim_col = bunker_palette.get(b.health, ("#22c55e", "#86efac"))
            bw = 54
            bh = 22
            # Classic notched bunker arch polygon
            self.canvas.create_polygon(
                bx - bw / 2, by + bh / 2,
                bx - bw / 2, by - bh / 4,
                bx - bw / 3, by - bh / 2,
                bx + bw / 3, by - bh / 2,
                bx + bw / 2, by - bh / 4,
                bx + bw / 2, by + bh / 2,
                bx + bw / 4, by + bh / 2,
                bx + bw / 6, by + 2,
                bx - bw / 6, by + 2,
                bx - bw / 4, by + bh / 2,
                fill=fill_col,
                outline=rim_col,
                width=2,
            )
            # Draw fracture cutouts when damaged
            if b.health <= 3:
                self.canvas.create_rectangle(bx - 16, by - 8, bx - 8, by - 2, fill="#050816", outline="")
            if b.health <= 2:
                self.canvas.create_rectangle(bx + 6, by - 9, bx + 15, by + 1, fill="#050816", outline="")
            if b.health == 1:
                self.canvas.create_rectangle(bx - 5, by - 11, bx + 4, by - 3, fill="#050816", outline="")
            # Armor pips below bunker
            for pip in range(b.max_health):
                px = bx - 15 + pip * 10
                pcol = fill_col if pip < b.health else "#1e293b"
                self.canvas.create_rectangle(px - 3, by + 15, px + 3, by + 19, fill=pcol, outline="")

        # Mystery UFO with animated flashing dome lights
        if self.engine.ufo and self.engine.ufo.alive:
            ux, uy = self._world_to_screen(self.engine.ufo.x, self.engine.ufo.y, sx_off, sy_off)
            ufo_frame = (self.frame_count // 6) % 2
            ufo_color = "#fb7185" if ufo_frame == 0 else "#f43f5e"
            self._draw_sprite(ux, uy, "ufo", ufo_frame, 3.2, ufo_color)
            self.canvas.create_text(
                ux, uy - 17, text=f"{self.engine.ufo.points} PTS", fill="#fde047", font=("Consolas", 9, "bold")
            )

        # Alien Fleet (2-frame animated pixel silhouettes)
        alien_colors = {
            "squid": "#e879f9",
            "crab": "#4ade80",
            "octopus": "#fbbf24",
        }
        bob = math.sin(self.frame_count * 0.14) * 2.2
        for a in self.engine.aliens:
            if not a.alive:
                continue
            ax, ay = self._world_to_screen(a.x, a.y, sx_off, sy_off)
            col = alien_colors.get(a.kind, "#38bdf8")
            self._draw_sprite(ax, ay + bob * (1 if a.row % 2 == 0 else -1), a.kind, self.engine.anim_frame, 2.8, col)

        # Falling Power-Up Capsules
        pu_meta = {
            "rapid": ("R", "#38bdf8"),
            "spread": ("S", "#facc15"),
            "shield": ("D", "#34d399"),
            "score2x": ("2X", "#e879f9"),
        }
        for pu in self.engine.powerups:
            px, py = self._world_to_screen(pu.x, pu.y, sx_off, sy_off)
            badge, col = pu_meta.get(pu.kind, ("*", "#ffffff"))
            pulse = 12 + math.sin(self.frame_count * 0.3) * 2
            self.canvas.create_oval(px - pulse, py - pulse, px + pulse, py + pulse, fill="#0f172a", outline=col, width=2)
            self.canvas.create_text(px, py, text=badge, fill=col, font=("Consolas", 10, "bold"))

        # Lasers & Animated Enemy Plasma Bolts
        zig = 4 if (self.frame_count // 4) % 2 == 0 else -4
        for l in self.engine.lasers:
            lx, ly = self._world_to_screen(l.x, l.y, sx_off, sy_off)
            if l.from_player:
                # Neon outer aura + bright white core
                self.canvas.create_rectangle(lx - 3, ly - 10, lx + 3, ly + 10, fill=l.color, outline="")
                self.canvas.create_rectangle(lx - 1, ly - 9, lx + 1, ly + 9, fill="#ffffff", outline="")
            else:
                self.canvas.create_line(
                    lx - zig, ly - 7,
                    lx + zig, ly,
                    lx - zig, ly + 7,
                    fill="#fb7185",
                    width=3,
                )
                self.canvas.create_oval(lx - 3, ly + 4, lx + 3, ly + 10, fill="#fda4af", outline="")

        # Player Starfighter (blink while invincible)
        px, py = self._world_to_screen(self.engine.player_x, self.engine.player_y, sx_off, sy_off)
        blink_skip = self.engine.invincible_ticks > 0 and (self.frame_count // 3) % 2 == 1
        if not blink_skip:
            # Thruster exhaust flame
            flame_len = random.uniform(10, 17) + (4 if abs(self.engine.player_vx) > 0.05 else 0)
            self.canvas.create_polygon(
                px - 6, py + 12,
                px + 6, py + 12,
                px, py + 12 + flame_len,
                fill="#fb923c",
                outline="",
            )
            self.canvas.create_polygon(
                px - 3, py + 12,
                px + 3, py + 12,
                px, py + 10 + flame_len * 0.65,
                fill="#fef08a",
                outline="",
            )
            # Wing cannons
            self.canvas.create_rectangle(px - 17, py - 4, px - 13, py + 10, fill="#0ea5e9", outline="")
            self.canvas.create_rectangle(px + 13, py - 4, px + 17, py + 10, fill="#0ea5e9", outline="")
            # Main fuselage
            self.canvas.create_polygon(
                px, py - 18,
                px - 22, py + 12,
                px - 8, py + 8,
                px, py + 13,
                px + 8, py + 8,
                px + 22, py + 12,
                fill="#00f5ff",
                outline="#e0f2fe",
                width=2,
            )
            # Cockpit dome
            self.canvas.create_oval(px - 4, py - 7, px + 4, py + 3, fill="#0f172a", outline="#f8fafc", width=1)

        if self.muzzle_flash > 0:
            r = self.muzzle_flash * 2.5
            self.canvas.create_oval(px - r, py - 20 - r, px + r, py - 20 + r, fill="#fef08a", outline="")

        if self.engine.has_powerup("shield"):
            sr = 28 + math.sin(self.frame_count * 0.25) * 2
            self.canvas.create_oval(px - sr, py - sr, px + sr, py + sr, outline="#34d399", width=2)

        # Particle Starbursts
        for p in self.particles:
            ratio = p.life / max(1, p.max_life)
            sz = max(1.0, p.size * ratio)
            self.canvas.create_rectangle(p.x - sz, p.y - sz, p.x + sz, p.y + sz, fill=p.color, outline="")

        # Floating Popups
        for pop in self.popups:
            self.canvas.create_text(
                pop.x, pop.y, text=pop.text, fill=pop.color, font=("Consolas", 11, "bold")
            )

        # Wave intro banner
        if self.engine.wave_banner_timer > 0:
            by = CANVAS_H / 2 - 140
            self.canvas.create_rectangle(CANVAS_W / 2 - 165, by - 28, CANVAS_W / 2 + 165, by + 28, fill="#0f172a", outline="#38bdf8", width=2)
            self.canvas.create_text(
                CANVAS_W / 2, by, text=f"WAVE {self.engine.wave} INCOMING", fill="#38bdf8", font=("Consolas", 18, "bold")
            )

    def _draw_title_screen(self) -> None:
        self.canvas.create_text(
            CANVAS_W / 2, 130, text="SPACE INVADERS", fill="#00f5ff", font=("Consolas", 42, "bold")
        )
        self.canvas.create_text(
            CANVAS_W / 2, 168, text="1978 NEON ARCADE ENGINE • DAY 94", fill="#94a3b8", font=("Consolas", 13, "bold")
        )

        # Animated Invader Legend Card
        self.canvas.create_rectangle(150, 200, CANVAS_W - 150, 465, fill="#0b1128", outline="#1e3a5f", width=2)
        anim = (self.frame_count // 18) % 2
        legend = [
            ("ufo", "#fb7185", 2.8, "= MYSTERY UFO   (50 - 300 PTS + POWER-UP)"),
            ("squid", "#e879f9", 2.6, "= SQUID COMMANDER              (30 PTS)"),
            ("crab", "#4ade80", 2.4, "= CRAB FIGHTER                 (20 PTS)"),
            ("octopus", "#fbbf24", 2.3, "= OCTOPUS SCOUT                (10 PTS)"),
        ]
        for idx, (kind, col, px_sz, label) in enumerate(legend):
            ry = 236 + idx * 46
            self._draw_sprite(220, ry, kind, anim, px_sz, col)
            self.canvas.create_text(275, ry, anchor="w", text=label, fill=col, font=("Consolas", 12, "bold"))

        self.canvas.create_text(
            CANVAS_W / 2,
            428,
            text="POWER-UPS: [R] Rapid Fire   [S] Spread Shot   [D] Shield   [2X] Double Score",
            fill="#cbd5e1",
            font=("Consolas", 10, "bold"),
        )

        # Difficulty Selector Pills
        self.canvas.create_text(
            CANVAS_W / 2, 492, text="SELECT DIFFICULTY (Press 1 / 2 / 3 or Click):", fill="#94a3b8", font=("Consolas", 11, "bold")
        )
        pills = [("1: CADET", "cadet", 205), ("2: ARCADE", "arcade", 360), ("3: NIGHTMARE", "nightmare", 515)]
        for text, diff_key, x0 in pills:
            selected = self.difficulty == diff_key
            fill_c = "#0e7490" if selected else "#0f172a"
            out_c = "#00f5ff" if selected else "#334155"
            self.canvas.create_rectangle(x0, 510, x0 + 140, 548, fill=fill_c, outline=out_c, width=2)
            self.canvas.create_text(x0 + 70, 529, text=text, fill="#ffffff" if selected else "#94a3b8", font=("Consolas", 11, "bold"))

        # Flashing Start Prompt
        if (self.frame_count // 20) % 2 == 0:
            self.canvas.create_text(
                CANVAS_W / 2,
                602,
                text="[ PRESS SPACE OR CLICK TO LAUNCH MISSION ]",
                fill="#facc15",
                font=("Consolas", 16, "bold"),
            )

    def _draw_pause_overlay(self) -> None:
        self.canvas.create_rectangle(230, 250, CANVAS_W - 230, 450, fill="#090f24", outline="#38bdf8", width=3)
        self.canvas.create_text(CANVAS_W / 2, 300, text="MISSION PAUSED", fill="#38bdf8", font=("Consolas", 26, "bold"))
        self.canvas.create_text(
            CANVAS_W / 2, 355, text="[P] Resume   •   [R] Restart   •   [M] Mute Audio", fill="#e2e8f0", font=("Consolas", 12, "bold")
        )
        self.canvas.create_text(CANVAS_W / 2, 395, text="[ESC] Exit to Terminal", fill="#94a3b8", font=("Consolas", 11))

    def _draw_game_over_overlay(self) -> None:
        self.canvas.create_rectangle(180, 175, CANVAS_W - 180, 540, fill="#090f24", outline="#ef4444", width=3)
        self.canvas.create_text(CANVAS_W / 2, 222, text="GAME OVER", fill="#ef4444", font=("Consolas", 34, "bold"))

        if self.is_new_high_score:
            self.canvas.create_rectangle(CANVAS_W / 2 - 125, 255, CANVAS_W / 2 + 125, 285, fill="#713f12", outline="#facc15", width=2)
            self.canvas.create_text(CANVAS_W / 2, 270, text="★ NEW HIGH SCORE! ★", fill="#fde047", font=("Consolas", 12, "bold"))

        acc = (self.engine.shots_hit / max(1, self.engine.shots_fired)) * 100.0
        stats = [
            f"FINAL SCORE       : {self.engine.score:06d}",
            f"ALL-TIME HIGH     : {self.engine.high_score:06d}",
            f"WAVES SURVIVED    : {self.engine.wave}",
            f"ALIENS DESTROYED  : {self.engine.aliens_destroyed}",
            f"MAX COMBO STREAK  : x{self.engine.max_combo} ({self.engine.difficulty.upper()})",
            f"SHOT ACCURACY     : {acc:.1f}%",
        ]
        for idx, line in enumerate(stats):
            self.canvas.create_text(
                CANVAS_W / 2, 318 + idx * 28, text=line, fill="#e2e8f0", font=("Consolas", 13, "bold")
            )

        self.canvas.create_text(
            CANVAS_W / 2,
            504,
            text="[R / SPACE] PLAY AGAIN    [ESC] QUIT",
            fill="#facc15",
            font=("Consolas", 14, "bold"),
        )

    def _tick(self) -> None:
        if not self._running:
            return

        self.frame_count += 1

        if self.state == "PLAYING":
            move_dir = 0.0
            if "left" in self.keys_held or "a" in self.keys_held:
                move_dir -= 1.0
            if "right" in self.keys_held or "d" in self.keys_held:
                move_dir += 1.0
            firing = any(k in self.keys_held for k in ("space", "up", "w"))

            self.engine.step_realtime(move_dir=move_dir, fire=firing, frame_index=self.frame_count)
            self._process_engine_events()

        self._update_fx()

        sx_off = random.uniform(-self.shake_mag, self.shake_mag) if self.shake_timer > 0 else 0.0
        sy_off = random.uniform(-self.shake_mag, self.shake_mag) if self.shake_timer > 0 else 0.0

        self.canvas.delete("all")
        self._draw_background(sx_off, sy_off)
        self._draw_hud()

        if self.state == "TITLE":
            self._draw_title_screen()
        else:
            self._draw_playfield(sx_off, sy_off)
            self._draw_powerup_bars()
            if self.state == "PAUSED":
                self._draw_pause_overlay()
            elif self.state == "GAME_OVER":
                self._draw_game_over_overlay()

        if self.max_frames is not None and self.frame_count >= self.max_frames:
            self._quit()
            return

        self.root.after(16, self._tick)

    def run(self) -> None:
        self.root.after(16, self._tick)
        self.root.mainloop()


def run_arcade_gui(difficulty: str = "arcade", max_frames: Optional[int] = None) -> None:
    """Launches the 60 FPS animated Space Invaders desktop arcade experience."""
    app = SpaceInvadersArcadeApp(difficulty=difficulty, max_frames=max_frames)
    app.run()
