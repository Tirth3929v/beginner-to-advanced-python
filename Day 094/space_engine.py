"""
Day 94: Space Invaders 2D Arcade Game
Physics Engine, Fleet Vector Dynamics, Power-Ups, Mystery UFO, Combos & Collision Detection
"""

import json
import os
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


POWERUP_KINDS = ("rapid", "spread", "shield", "score2x")

DIFFICULTY_SETTINGS: Dict[str, Dict[str, Any]] = {
    "cadet": {"fleet_dx": 0.55, "bomb_prob": 0.08, "lives": 4, "bomb_speed": -0.65, "max_bombs": 3},
    "arcade": {"fleet_dx": 0.80, "bomb_prob": 0.12, "lives": 3, "bomb_speed": -0.80, "max_bombs": 5},
    "nightmare": {"fleet_dx": 1.05, "bomb_prob": 0.20, "lives": 3, "bomb_speed": -1.05, "max_bombs": 8},
}


@dataclass
class Alien:
    x: float
    y: float
    row: int
    points: int
    alive: bool = True
    char: str = "👾"
    kind: str = "octopus"


@dataclass
class Laser:
    x: float
    y: float
    vy: float
    from_player: bool
    vx: float = 0.0
    color: str = "cyan"


@dataclass
class Bunker:
    x: float
    y: float
    width: float = 3.0
    height: float = 1.0
    health: int = 4
    max_health: int = 4


@dataclass
class MysteryUfo:
    x: float
    y: float
    vx: float
    points: int = 150
    alive: bool = True


@dataclass
class PowerUp:
    x: float
    y: float
    kind: str
    vy: float = -0.32


@dataclass
class GameEvent:
    kind: str
    x: float
    y: float
    color: str = "#ffffff"
    text: str = ""
    value: int = 0


def _highscore_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")


def load_high_score() -> int:
    try:
        path = _highscore_path()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return max(0, int(data.get("high_score", 0)))
    except Exception:
        pass
    return 0


def save_high_score(score: int) -> None:
    try:
        with open(_highscore_path(), "w", encoding="utf-8") as f:
            json.dump({"high_score": int(score)}, f, indent=2)
    except Exception:
        pass


class SpaceInvadersEngine:
    """
    Core arcade physics engine for Space Invaders.
    Handles fleet vector motion, animated frames, Mystery UFO, power-ups,
    combo multipliers, laser interception, bunker erosion, and difficulty scaling.
    """

    def __init__(
        self,
        width: int = 50,
        height: int = 24,
        difficulty: str = "arcade",
        persist_high_score: bool = False,
    ):
        self.width = width
        self.height = height
        self.difficulty = difficulty if difficulty in DIFFICULTY_SETTINGS else "arcade"
        self.persist_high_score = persist_high_score
        self.settings = DIFFICULTY_SETTINGS[self.difficulty]

        self.high_score = load_high_score() if persist_high_score else 0
        self.reset()

    def reset(self, difficulty: Optional[str] = None) -> None:
        """Resets the game state while retaining high score telemetry."""
        if difficulty and difficulty in DIFFICULTY_SETTINGS:
            self.difficulty = difficulty
            self.settings = DIFFICULTY_SETTINGS[self.difficulty]

        self.player_x = self.width / 2.0
        self.player_y = 2.0
        self.player_vx = 0.0
        self.player_lives = int(self.settings["lives"])
        self.score = 0
        self.wave = 1
        self.game_over = False
        self.victory = False

        self.fleet_dx = float(self.settings["fleet_dx"])
        self.fleet_dy = 1.0
        self.fleet_dir = 1.0
        self.anim_frame = 0

        self.aliens: List[Alien] = []
        self.lasers: List[Laser] = []
        self.bunkers: List[Bunker] = []
        self.powerups: List[PowerUp] = []
        self.events: List[GameEvent] = []
        self.ufo: Optional[MysteryUfo] = None
        self.ufo_x: Optional[float] = None
        self._ufo_cooldown = 360

        self.powerup_timers: Dict[str, int] = {k: 0 for k in POWERUP_KINDS}
        self.fire_cooldown = 0
        self.invincible_ticks = 0
        self.wave_banner_timer = 90

        self.combo_count = 0
        self.combo_timer = 0
        self.max_combo = 0
        self.shots_fired = 0
        self.shots_hit = 0
        self.aliens_destroyed = 0

        self.spawn_fleet()
        self.spawn_bunkers()

    def spawn_fleet(self) -> None:
        """Spawns an organized grid of alien invaders."""
        self.aliens.clear()
        rows = 3
        cols = 8
        spacing_x = 4.0
        spacing_y = 2.0
        start_x = 6.0
        start_y = self.height - 4.0

        row_meta = {
            0: (30, "🛸", "squid"),
            1: (20, "👾", "crab"),
            2: (10, "👽", "octopus"),
        }
        for r in range(rows):
            pts, char, kind = row_meta.get(r, (10, "👽", "octopus"))
            for c in range(cols):
                self.aliens.append(
                    Alien(
                        x=start_x + (c * spacing_x),
                        y=start_y - (r * spacing_y),
                        row=r,
                        points=pts,
                        char=char,
                        kind=kind,
                    )
                )

    def spawn_bunkers(self) -> None:
        """Spawns defensive bunkers between the player and alien fleet."""
        self.bunkers.clear()
        num_bunkers = 4
        spacing = self.width / (num_bunkers + 1)
        for i in range(num_bunkers):
            bx = (i + 1) * spacing
            self.bunkers.append(Bunker(x=bx, y=5.0, width=3.2, health=4, max_health=4))

    def spawn_ufo(self, direction: Optional[int] = None) -> MysteryUfo:
        """Spawns a Mystery Bonus UFO sweeping across the top lane."""
        dir_sign = direction if direction in (-1, 1) else random.choice((-1, 1))
        start_x = 1.5 if dir_sign > 0 else self.width - 1.5
        points = random.choice((50, 100, 150, 300))
        self.ufo = MysteryUfo(
            x=start_x,
            y=self.height - 1.6,
            vx=0.45 * dir_sign,
            points=points,
            alive=True,
        )
        self.ufo_x = self.ufo.x
        self.events.append(GameEvent(kind="ufo_spawn", x=start_x, y=self.ufo.y, color="#fb7185"))
        return self.ufo

    def has_powerup(self, kind: str) -> bool:
        return self.powerup_timers.get(kind, 0) > 0

    def get_combo_multiplier(self) -> int:
        if self.combo_count >= 10:
            return 4
        if self.combo_count >= 6:
            return 3
        if self.combo_count >= 3:
            return 2
        return 1

    def get_score_multiplier(self) -> int:
        mult = self.get_combo_multiplier()
        if self.has_powerup("score2x"):
            mult *= 2
        return mult

    def _add_score(self, points: int) -> None:
        self.score += points
        if self.score > self.high_score:
            self.high_score = self.score
            if self.persist_high_score:
                save_high_score(self.high_score)

    def fire_player_laser(self) -> bool:
        """Fires cannon laser(s) from player ship respecting active buffs and caps."""
        if self.game_over:
            return False

        player_lasers = [l for l in self.lasers if l.from_player]
        max_lasers = 5 if (self.has_powerup("rapid") or self.has_powerup("spread")) else 2
        if len(player_lasers) >= max_lasers:
            return False

        is_spread = self.has_powerup("spread")
        is_rapid = self.has_powerup("rapid")
        beam_color = "#facc15" if is_spread else ("#38bdf8" if is_rapid else "#00f5ff")

        if is_spread:
            for vx in (-0.28, 0.0, 0.28):
                self.lasers.append(
                    Laser(
                        x=self.player_x + (vx * 1.2),
                        y=self.player_y + 1.0,
                        vy=1.25,
                        vx=vx,
                        from_player=True,
                        color=beam_color,
                    )
                )
            self.shots_fired += 3
            self.fire_cooldown = 8 if is_rapid else 14
            self.events.append(GameEvent(kind="laser_spread", x=self.player_x, y=self.player_y + 1.0, color=beam_color))
        else:
            self.lasers.append(
                Laser(
                    x=self.player_x,
                    y=self.player_y + 1.0,
                    vy=1.3 if is_rapid else 1.2,
                    vx=0.0,
                    from_player=True,
                    color=beam_color,
                )
            )
            self.shots_fired += 1
            self.fire_cooldown = 6 if is_rapid else 12
            self.events.append(GameEvent(kind="laser_fire", x=self.player_x, y=self.player_y + 1.0, color=beam_color))
        return True

    def alien_fire_bomb(self) -> None:
        """Selects a random front-line alien to drop an energy bomb."""
        alive_aliens = [a for a in self.aliens if a.alive]
        if not alive_aliens or self.game_over:
            return

        enemy_bolts = [l for l in self.lasers if not l.from_player]
        if len(enemy_bolts) >= self.settings["max_bombs"]:
            return

        bottom_aliens: Dict[int, Alien] = {}
        for a in alive_aliens:
            col_key = int(round(a.x))
            if col_key not in bottom_aliens or a.y < bottom_aliens[col_key].y:
                bottom_aliens[col_key] = a

        shooter = random.choice(list(bottom_aliens.values()))
        vy = float(self.settings["bomb_speed"]) - min(0.25, (self.wave - 1) * 0.05)
        self.lasers.append(
            Laser(x=shooter.x, y=shooter.y - 0.8, vy=vy, from_player=False, color="#fb7185")
        )

    def apply_powerup(self, kind: str) -> None:
        """Activates a collected power-up buff."""
        durations = {"rapid": 480, "spread": 420, "shield": 480, "score2x": 600}
        labels = {
            "rapid": ("RAPID FIRE!", "#38bdf8"),
            "spread": ("SPREAD SHOT!", "#facc15"),
            "shield": ("SHIELD + REPAIR!", "#34d399"),
            "score2x": ("2X SCORE BOOST!", "#e879f9"),
        }
        self.powerup_timers[kind] = durations.get(kind, 420)
        if kind == "shield":
            for bunker in self.bunkers:
                if bunker.health < bunker.max_health:
                    bunker.health += 1
        label, color = labels.get(kind, (kind.upper(), "#ffffff"))
        self.events.append(GameEvent(kind="powerup_pickup", x=self.player_x, y=self.player_y + 1.2, color=color, text=label))

    def _maybe_drop_powerup(self, x: float, y: float, guaranteed: bool = False) -> None:
        if guaranteed or random.random() < 0.14:
            kind = random.choice(POWERUP_KINDS)
            self.powerups.append(PowerUp(x=x, y=y, kind=kind))

    def update_ufo(self, speed_scale: float = 1.0) -> None:
        """Advances active Mystery UFO or decrements spawn timer."""
        if self.ufo and self.ufo.alive:
            self.ufo.x += self.ufo.vx * speed_scale
            self.ufo_x = self.ufo.x
            if self.ufo.x < -1.0 or self.ufo.x > self.width + 1.0:
                self.ufo = None
                self.ufo_x = None
                self._ufo_cooldown = random.randint(420, 720)
        else:
            self._ufo_cooldown -= 1
            if self._ufo_cooldown <= 0 and not self.game_over:
                self.spawn_ufo()

    def update_powerups(self, speed_scale: float = 1.0) -> None:
        """Moves falling power-up capsules and handles player collection."""
        remaining: List[PowerUp] = []
        for pu in self.powerups:
            pu.y += pu.vy * speed_scale
            if pu.y <= 0.5:
                continue
            if abs(pu.x - self.player_x) <= 2.2 and abs(pu.y - self.player_y) <= 1.5:
                self.apply_powerup(pu.kind)
                continue
            remaining.append(pu)
        self.powerups = remaining

    def update_fleet(self) -> None:
        """Updates fleet positions, handles wall bounces, wave clears, and animations."""
        alive_aliens = [a for a in self.aliens if a.alive]
        if not alive_aliens:
            bonus = self.wave * 100
            self._add_score(bonus)
            self.wave += 1
            self.fleet_dx = min(1.8, self.fleet_dx + 0.18)
            self.wave_banner_timer = 110
            # Remove stray enemy bolts between waves and partially reinforce bunkers
            self.lasers = [l for l in self.lasers if l.from_player]
            for bunker in self.bunkers:
                if 0 < bunker.health < bunker.max_health:
                    bunker.health += 1
            self.events.append(
                GameEvent(
                    kind="wave_clear",
                    x=self.width / 2.0,
                    y=self.height / 2.0,
                    color="#38bdf8",
                    text=f"WAVE {self.wave - 1} CLEARED! +{bonus}",
                    value=bonus,
                )
            )
            self.spawn_fleet()
            return

        self.anim_frame = 1 - self.anim_frame

        bounce = False
        for a in alive_aliens:
            next_x = a.x + (self.fleet_dx * self.fleet_dir)
            if next_x <= 2.0 or next_x >= self.width - 3.0:
                bounce = True
                break

        if bounce:
            self.fleet_dir *= -1.0
            for a in alive_aliens:
                a.y -= self.fleet_dy
                if a.y <= self.player_y + 1.0:
                    self.game_over = True
                    self.events.append(GameEvent(kind="game_over", x=self.player_x, y=self.player_y, color="#ef4444"))
        else:
            for a in alive_aliens:
                a.x += self.fleet_dx * self.fleet_dir

    def update_lasers(self, speed_scale: float = 1.0) -> None:
        """Moves all lasers and handles AABB collision detection."""
        destroyed_indices = set()

        for idx, laser in enumerate(self.lasers):
            if idx in destroyed_indices:
                continue

            laser.x += laser.vx * speed_scale
            laser.y += laser.vy * speed_scale

            if laser.y <= 0 or laser.y >= self.height or laser.x < 0 or laser.x > self.width:
                if laser.from_player and laser.y >= self.height:
                    self.combo_count = 0
                destroyed_indices.add(idx)
                continue

            hit = False

            if laser.from_player:
                # 1. Intercept enemy bombs mid-air
                for o_idx, other in enumerate(self.lasers):
                    if (
                        o_idx != idx
                        and o_idx not in destroyed_indices
                        and not other.from_player
                        and abs(laser.x - other.x) <= 0.9
                        and abs(laser.y - other.y) <= 0.85
                    ):
                        destroyed_indices.add(o_idx)
                        hit = True
                        self.events.append(GameEvent(kind="clash", x=laser.x, y=laser.y, color="#fde047"))
                        break

                # 2. Mystery UFO collision
                if not hit and self.ufo and self.ufo.alive:
                    if abs(laser.x - self.ufo.x) <= 2.0 and abs(laser.y - self.ufo.y) <= 1.2:
                        self.ufo.alive = False
                        mult = self.get_score_multiplier()
                        pts = self.ufo.points * mult
                        self._add_score(pts)
                        self.shots_hit += 1
                        self.combo_count += 1
                        self.combo_timer = 135
                        self.max_combo = max(self.max_combo, self.combo_count)
                        ux, uy = self.ufo.x, self.ufo.y
                        self.ufo = None
                        self.ufo_x = None
                        self._ufo_cooldown = random.randint(450, 750)
                        self.events.append(
                            GameEvent(kind="ufo_hit", x=ux, y=uy, color="#fb7185", text=f"+{pts} UFO!", value=pts)
                        )
                        self._maybe_drop_powerup(ux, uy, guaranteed=True)
                        hit = True

                # 3. Alien fleet collision
                if not hit:
                    for alien in self.aliens:
                        if alien.alive and abs(laser.x - alien.x) <= 1.5 and abs(laser.y - alien.y) <= 1.0:
                            alien.alive = False
                            self.aliens_destroyed += 1
                            self.shots_hit += 1
                            self.combo_count += 1
                            self.combo_timer = 135
                            self.max_combo = max(self.max_combo, self.combo_count)
                            mult = self.get_score_multiplier()
                            pts = alien.points * mult
                            self._add_score(pts)
                            color_map = {"squid": "#e879f9", "crab": "#4ade80", "octopus": "#fbbf24"}
                            popup = f"+{pts}" + (f" x{mult}" if mult > 1 else "")
                            self.events.append(
                                GameEvent(
                                    kind="explosion",
                                    x=alien.x,
                                    y=alien.y,
                                    color=color_map.get(alien.kind, "#38bdf8"),
                                    text=popup,
                                    value=pts,
                                )
                            )
                            self._maybe_drop_powerup(alien.x, alien.y, guaranteed=False)
                            hit = True
                            break

                # 4. Bunker collision
                if not hit:
                    for bunker in self.bunkers:
                        if bunker.health > 0 and abs(laser.x - bunker.x) <= bunker.width / 2 and abs(laser.y - bunker.y) <= 1.0:
                            bunker.health -= 1
                            self.events.append(GameEvent(kind="bunker_hit", x=laser.x, y=bunker.y, color="#22c55e"))
                            hit = True
                            break
            else:
                # Alien bomb vs Player
                if abs(laser.x - self.player_x) <= 1.5 and abs(laser.y - self.player_y) <= 1.0:
                    if self.has_powerup("shield") or self.invincible_ticks > 0:
                        self.events.append(GameEvent(kind="shield_block", x=self.player_x, y=self.player_y + 0.5, color="#34d399"))
                    else:
                        self.player_lives -= 1
                        self.combo_count = 0
                        self.combo_timer = 0
                        self.invincible_ticks = 75
                        self.events.append(GameEvent(kind="player_hit", x=self.player_x, y=self.player_y, color="#ef4444"))
                        if self.player_lives <= 0:
                            self.game_over = True
                            self.events.append(GameEvent(kind="game_over", x=self.player_x, y=self.player_y, color="#ef4444"))
                    hit = True

                # Alien bomb vs Bunker
                if not hit:
                    for bunker in self.bunkers:
                        if bunker.health > 0 and abs(laser.x - bunker.x) <= bunker.width / 2 and abs(laser.y - bunker.y) <= 1.0:
                            bunker.health -= 1
                            self.events.append(GameEvent(kind="bunker_hit", x=laser.x, y=bunker.y, color="#fb923c"))
                            hit = True
                            break

            if hit:
                destroyed_indices.add(idx)

        self.lasers = [l for i, l in enumerate(self.lasers) if i not in destroyed_indices]

    def _tick_timers(self) -> None:
        if self.fire_cooldown > 0:
            self.fire_cooldown -= 1
        if self.invincible_ticks > 0:
            self.invincible_ticks -= 1
        if self.wave_banner_timer > 0:
            self.wave_banner_timer -= 1
        if self.combo_timer > 0:
            self.combo_timer -= 1
            if self.combo_timer == 0:
                self.combo_count = 0
        for key in POWERUP_KINDS:
            if self.powerup_timers[key] > 0:
                self.powerup_timers[key] -= 1

    def step(self, action: Optional[str] = None) -> Dict[str, Any]:
        """
        Advances the game state by one discrete simulation step (CLI/AI mode).
        action: 'left', 'right', 'fire', or None
        """
        if self.game_over:
            return {"game_over": True, "score": self.score, "lives": self.player_lives, "wave": self.wave}

        self._tick_timers()

        if action == "left":
            self.player_x = max(2.0, self.player_x - 1.5)
        elif action == "right":
            self.player_x = min(self.width - 2.0, self.player_x + 1.5)
        elif action == "fire":
            self.fire_player_laser()

        self.update_fleet()
        self.update_lasers(speed_scale=1.0)
        self.update_powerups(speed_scale=1.0)
        self.update_ufo(speed_scale=1.0)

        if random.random() < self.settings["bomb_prob"]:
            self.alien_fire_bomb()

        return {
            "game_over": self.game_over,
            "score": self.score,
            "high_score": self.high_score,
            "lives": self.player_lives,
            "wave": self.wave,
            "combo": self.combo_count,
            "aliens_remaining": sum(1 for a in self.aliens if a.alive),
        }

    def step_realtime(self, move_dir: float, fire: bool, frame_index: int) -> Dict[str, Any]:
        """
        Advances the game smoothly for 60 FPS animated desktop play.
        """
        if self.game_over:
            return {"game_over": True, "score": self.score, "lives": self.player_lives}

        self._tick_timers()

        # Smooth continuous horizontal ship motion
        self.player_vx = move_dir * 0.42
        self.player_x = max(2.0, min(self.width - 2.0, self.player_x + self.player_vx))

        if fire and self.fire_cooldown <= 0:
            self.fire_player_laser()

        # Dynamic fleet march cadence speeds up cleanly as fewer aliens remain
        alive_count = sum(1 for a in self.aliens if a.alive)
        base_interval = 18 if self.difficulty == "cadet" else (14 if self.difficulty == "arcade" else 11)
        march_interval = max(4, int(base_interval * (alive_count / 24.0)) + 3)

        if alive_count == 0 or frame_index % march_interval == 0:
            self.update_fleet()

        self.update_lasers(speed_scale=0.38)
        self.update_powerups(speed_scale=0.36)
        self.update_ufo(speed_scale=0.38)

        # Calibrated bomb firing rate per 60 FPS tick
        per_frame_prob = (self.settings["bomb_prob"] / 3.2) * (1.0 + (self.wave - 1) * 0.12)
        if random.random() < min(0.08, per_frame_prob):
            self.alien_fire_bomb()

        return {
            "game_over": self.game_over,
            "score": self.score,
            "high_score": self.high_score,
            "lives": self.player_lives,
            "wave": self.wave,
            "combo": self.combo_count,
        }

    def pop_events(self) -> List[GameEvent]:
        """Returns and clears queued visual/audio events."""
        pending = list(self.events)
        self.events.clear()
        return pending

    def render_ascii_frame(self) -> str:
        """Renders the game board as an ASCII matrix for terminal display."""
        grid = [[" " for _ in range(self.width)] for _ in range(self.height)]

        # Draw Mystery UFO
        if self.ufo and self.ufo.alive:
            ux = int(round(self.ufo.x))
            uy = int(round(self.ufo.y))
            if 0 <= uy < self.height:
                for offset, ch in zip((-1, 0, 1), ("<", "U", ">")):
                    if 0 <= ux + offset < self.width:
                        grid[uy][ux + offset] = ch

        # Draw aliens with alternating 2-frame glyph animation
        for a in self.aliens:
            if a.alive:
                gx = int(round(a.x))
                gy = int(round(a.y))
                if 0 <= gy < self.height and 0 <= gx < self.width:
                    if a.row == 0:
                        grid[gy][gx] = "W" if self.anim_frame == 0 else "M"
                    elif a.row == 1:
                        grid[gy][gx] = "X" if self.anim_frame == 0 else "H"
                    else:
                        grid[gy][gx] = "O" if self.anim_frame == 0 else "Q"

        # Draw bunkers
        for b in self.bunkers:
            if b.health > 0:
                bx = int(round(b.x))
                by = int(round(b.y))
                char = "#" if b.health >= 3 else ("=" if b.health == 2 else "-")
                for offset in (-1, 0, 1):
                    if 0 <= by < self.height and 0 <= bx + offset < self.width:
                        grid[by][bx + offset] = char

        # Draw falling power-ups
        badge = {"rapid": "R", "spread": "S", "shield": "D", "score2x": "2"}
        for pu in self.powerups:
            px = int(round(pu.x))
            py = int(round(pu.y))
            if 0 <= py < self.height and 0 <= px < self.width:
                grid[py][px] = badge.get(pu.kind, "*")

        # Draw lasers
        for l in self.lasers:
            lx = int(round(l.x))
            ly = int(round(l.y))
            if 0 <= ly < self.height and 0 <= lx < self.width:
                grid[ly][lx] = "|" if l.from_player else "v"

        # Draw player ship
        px = int(round(self.player_x))
        py = int(round(self.player_y))
        if 0 <= py < self.height and 0 <= px < self.width:
            grid[py][px] = "A"
            if px > 0:
                grid[py][px - 1] = "(" if self.has_powerup("shield") else "/"
            if px < self.width - 1:
                grid[py][px + 1] = ")" if self.has_powerup("shield") else "\\"

        active_buffs = [k.upper() for k in POWERUP_KINDS if self.has_powerup(k)]
        buff_txt = f" | BUFFS: {','.join(active_buffs)}" if active_buffs else ""
        combo_txt = f" | x{self.get_score_multiplier()}" if self.get_score_multiplier() > 1 else ""
        lines = [
            f" SCORE: {self.score:05d} | LIVES: {'♥ ' * self.player_lives}| WAVE: {self.wave}{combo_txt}{buff_txt}"
        ]
        lines.append("=" * self.width)
        for row in reversed(grid):
            lines.append("".join(row))
        lines.append("=" * self.width)
        return "\n".join(lines)


def run_turtle_game(difficulty: str = "arcade"):
    """Launches the upgraded 60 FPS animated Space Invaders desktop arcade GUI."""
    from arcade_gui import run_arcade_gui

    run_arcade_gui(difficulty=difficulty)
