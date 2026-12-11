"""
Day 95: Custom 2D Racing Game
Physics Engine, Relative Kinematics, Pickups, Near-Miss Combos, and Track Rendering
"""

import json
import os
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


DIFFICULTY_PRESETS: Dict[str, Dict[str, Any]] = {
    "cruise": {"max_traffic": 3, "spawn_prob": 0.18, "base_max_speed": 140.0},
    "grand_prix": {"max_traffic": 4, "spawn_prob": 0.25, "base_max_speed": 150.0},
    "hyper": {"max_traffic": 6, "spawn_prob": 0.36, "base_max_speed": 175.0},
}


@dataclass
class TrafficCar:
    x: float
    y: float
    speed: float  # Absolute speed (km/h)
    symbol: str = "🚘"
    width: float = 2.5
    height: float = 3.0
    kind: str = "sedan"
    near_missed: bool = False


@dataclass
class RoadPickup:
    x: float
    y: float
    kind: str  # "coin" | "nitro" | "shield" | "magnet"
    speed: float = 15.0


@dataclass
class RacingEvent:
    kind: str
    x: float
    y: float
    color: str = "#ffffff"
    text: str = ""


def _highscore_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")


def load_high_score() -> int:
    try:
        path = _highscore_path()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return max(0, int(json.load(f).get("high_score", 0)))
    except Exception:
        pass
    return 0


def save_high_score(score: int) -> None:
    try:
        with open(_highscore_path(), "w", encoding="utf-8") as f:
            json.dump({"high_score": int(score)}, f, indent=2)
    except Exception:
        pass


class RacingEngine:
    """
    2D Top-down arcade racing engine with multi-lane highway kinematics,
    dynamic traffic spawning, nitro boost, pickups, near-miss combos, and collision detection.
    """

    def __init__(
        self,
        track_width: int = 36,
        track_height: int = 22,
        difficulty: str = "grand_prix",
        persist_high_score: bool = False,
    ):
        self.track_width = track_width
        self.track_height = track_height
        self.lane_centers = [7.0, 14.0, 21.0, 28.0]
        self.difficulty = difficulty if difficulty in DIFFICULTY_PRESETS else "grand_prix"
        self.persist_high_score = persist_high_score
        self.high_score = load_high_score() if persist_high_score else 0
        self.reset()

    def reset(self, difficulty: Optional[str] = None) -> None:
        if difficulty and difficulty in DIFFICULTY_PRESETS:
            self.difficulty = difficulty
        self.preset = DIFFICULTY_PRESETS[self.difficulty]

        self.player_x = self.lane_centers[1]
        self.player_y = 3.0
        self.player_width = 2.5
        self.player_height = 3.0
        self.car_tilt = 0.0

        self.speed = 60.0
        self.min_speed = 30.0
        self.base_max_speed = float(self.preset["base_max_speed"])
        self.top_speed_reached = 60.0
        self.nitro_gauge = 100.0
        self.is_nitro_active = False
        self.is_braking = False

        self.distance = 0.0
        self.score = 0
        self.crashed = False
        self.road_offset = 0.0

        self.combo_count = 0
        self.combo_timer = 0
        self.near_misses = 0
        self.overtakes = 0
        self.shield_timer = 0
        self.magnet_timer = 0

        self.traffic: List[TrafficCar] = []
        self.pickups: List[RoadPickup] = []
        self.events: List[RacingEvent] = []

        # Seed initial traffic ahead so the highway is populated from frame 1
        self._seed_initial_traffic()

    def _seed_initial_traffic(self) -> None:
        lanes = list(self.lane_centers)
        random.shuffle(lanes)
        for lane, y_pos in zip(lanes[:3], (11.5, 16.5, 20.5)):
            kind = random.choice(("sedan", "taxi", "truck", "sport"))
            symbols = {"sedan": "🚙", "taxi": "🚕", "truck": "🚚", "sport": "🚗"}
            self.traffic.append(
                TrafficCar(
                    x=lane,
                    y=y_pos,
                    speed=random.uniform(35.0, 50.0),
                    symbol=symbols[kind],
                    width=2.6 if kind == "truck" else 2.4,
                    height=3.6 if kind == "truck" else 3.0,
                    kind=kind,
                )
            )

    def _add_score(self, pts: int) -> None:
        self.score += pts
        if self.score > self.high_score:
            self.high_score = self.score
            if self.persist_high_score:
                save_high_score(self.high_score)

    def get_multiplier(self) -> int:
        if self.combo_count >= 6:
            return 4
        if self.combo_count >= 4:
            return 3
        if self.combo_count >= 2:
            return 2
        return 1

    def steer(self, direction: str) -> None:
        """Steers the car left or right within track boundaries."""
        if self.crashed:
            return
        delta = 2.5 if direction == "left" else (-2.5 if direction == "right" else 0.0)
        new_x = self.player_x - delta
        if 4.0 <= new_x <= self.track_width - 5.0:
            self.player_x = new_x

    def accelerate(self, active: bool = True) -> None:
        """Accelerates the vehicle up to max speed."""
        if self.crashed:
            return
        top_speed = self.base_max_speed * (1.4 if self.is_nitro_active else 1.0)
        if active:
            self.speed = min(top_speed, self.speed + (6.0 if self.is_nitro_active else 3.0))
        else:
            self.speed = max(self.min_speed, self.speed - 1.5)
        self.top_speed_reached = max(self.top_speed_reached, self.speed)

    def brake(self) -> None:
        """Applies vehicle brakes."""
        if self.crashed:
            return
        self.speed = max(self.min_speed, self.speed - 6.0)

    def trigger_nitro(self, activate: bool = True) -> None:
        """Activates nitrous oxide boost if gauge > 5%."""
        if activate and self.nitro_gauge > 5.0 and not self.crashed:
            was_active = self.is_nitro_active
            self.is_nitro_active = True
            self.nitro_gauge = max(0.0, self.nitro_gauge - 2.5)
            if not was_active:
                self.events.append(RacingEvent(kind="nitro_on", x=self.player_x, y=self.player_y, color="#38bdf8"))
        else:
            self.is_nitro_active = False
            if not activate:
                self.nitro_gauge = min(100.0, self.nitro_gauge + 0.3)

    def spawn_traffic(self) -> None:
        """Spawns slower competitor vehicles ahead on the road."""
        if len(self.traffic) < self.preset["max_traffic"] and random.random() < self.preset["spawn_prob"]:
            lane = random.choice(self.lane_centers)
            if not any(abs(t.x - lane) < 3.0 and t.y > self.track_height - 6.0 for t in self.traffic):
                kind = random.choice(("sedan", "taxi", "truck", "sport"))
                speed_ranges = {
                    "truck": (35.0, 58.0),
                    "sedan": (50.0, 75.0),
                    "taxi": (55.0, 82.0),
                    "sport": (70.0, 98.0),
                }
                s_min, s_max = speed_ranges[kind]
                traffic_speed = min(random.uniform(s_min, s_max), max(22.0, self.speed - 14.0))
                symbols = {"sedan": "🚙", "taxi": "🚕", "truck": "🚚", "sport": "🚗"}
                self.traffic.append(
                    TrafficCar(
                        x=lane,
                        y=float(self.track_height + 2),
                        speed=traffic_speed,
                        symbol=symbols[kind],
                        width=2.6 if kind == "truck" else 2.4,
                        height=3.6 if kind == "truck" else 3.0,
                        kind=kind,
                    )
                )

    def spawn_pickup(self) -> None:
        """Occasionally spawns coins or power-ups in a clear lane."""
        if len(self.pickups) < 2 and random.random() < 0.08:
            lane = random.choice(self.lane_centers)
            if not any(abs(t.x - lane) < 3.0 and t.y > self.track_height - 4.0 for t in self.traffic):
                kind = random.choices(
                    ("coin", "nitro", "shield", "magnet"),
                    weights=(55, 22, 13, 10),
                    k=1,
                )[0]
                self.pickups.append(RoadPickup(x=lane, y=float(self.track_height + 1.5), kind=kind))

    def update_pickups(self, speed_scale: float = 1.0) -> None:
        """Moves road pickups and checks player collection."""
        surviving: List[RoadPickup] = []
        for pu in self.pickups:
            rel_speed = max(1.2, (self.speed - pu.speed) * 0.08) * speed_scale
            pu.y -= rel_speed

            if self.magnet_timer > 0 and pu.kind == "coin" and abs(pu.y - self.player_y) < 7.0:
                pu.x += (self.player_x - pu.x) * 0.22

            if abs(pu.x - self.player_x) < 2.2 and abs(pu.y - self.player_y) < 2.2:
                if pu.kind == "coin":
                    pts = 100 * self.get_multiplier()
                    self._add_score(pts)
                    self.events.append(RacingEvent("coin", pu.x, pu.y, "#facc15", f"+{pts}"))
                elif pu.kind == "nitro":
                    self.nitro_gauge = min(100.0, self.nitro_gauge + 40.0)
                    self.events.append(RacingEvent("powerup", pu.x, pu.y, "#38bdf8", "NITRO +40%"))
                elif pu.kind == "shield":
                    self.shield_timer = 480
                    self.events.append(RacingEvent("powerup", pu.x, pu.y, "#34d399", "SHIELD UP!"))
                elif pu.kind == "magnet":
                    self.magnet_timer = 480
                    self.events.append(RacingEvent("powerup", pu.x, pu.y, "#e879f9", "COIN MAGNET!"))
                continue

            if pu.y > -2.0:
                surviving.append(pu)
        self.pickups = surviving

    def update_traffic_and_collisions(self, speed_scale: float = 1.0) -> None:
        """Calculates relative vehicle velocity vectors, near-misses, and AABB collisions."""
        relative_mult = 0.08 * speed_scale
        surviving_traffic: List[TrafficCar] = []

        for car in self.traffic:
            rel_speed = (self.speed - car.speed) * relative_mult
            new_y = car.y - rel_speed

            x_overlap = abs(self.player_x - car.x) < (self.player_width + car.width) / 2.0
            car_y_min = min(car.y, new_y) - (car.height / 2.0)
            car_y_max = max(car.y, new_y) + (car.height / 2.0)
            player_y_min = self.player_y - (self.player_height / 2.0)
            player_y_max = self.player_y + (self.player_height / 2.0)
            y_overlap = (car_y_min <= player_y_max) and (car_y_max >= player_y_min)

            if x_overlap and y_overlap:
                if self.shield_timer > 0:
                    self.shield_timer = 0
                    self.events.append(RacingEvent("shield_hit", car.x, car.y, "#34d399", "SHIELD SAVED!"))
                    continue
                else:
                    self.crashed = True
                    self.events.append(RacingEvent("crash", self.player_x, self.player_y, "#ef4444", "CRASH!"))

            # Near-miss detection when overtaking closely
            if not car.near_missed and car.y >= self.player_y and new_y < self.player_y:
                if abs(self.player_x - car.x) < 4.2 and not self.crashed:
                    car.near_missed = True
                    self.near_misses += 1
                    self.combo_count += 1
                    self.combo_timer = 180
                    bonus = 50 * self.get_multiplier()
                    self._add_score(bonus)
                    self.events.append(
                        RacingEvent("near_miss", self.player_x, self.player_y + 1.5, "#38bdf8", f"NEAR MISS +{bonus}!")
                    )

            car.y = new_y

            if -3.0 < car.y <= self.track_height + 5.0:
                surviving_traffic.append(car)
            elif car.y <= -3.0:
                self.overtakes += 1
                self._add_score(int(car.speed))

        self.traffic = surviving_traffic

    def _tick_timers(self) -> None:
        if self.shield_timer > 0:
            self.shield_timer -= 1
        if self.magnet_timer > 0:
            self.magnet_timer -= 1
        if self.combo_timer > 0:
            self.combo_timer -= 1
            if self.combo_timer == 0:
                self.combo_count = 0

    def step(
        self,
        steer_dir: Optional[str] = None,
        accelerate: bool = False,
        brake: bool = False,
        nitro: bool = False,
    ) -> Dict[str, Any]:
        """Advances the racing engine by 1 discrete tick (CLI/AI/Tests)."""
        if self.crashed:
            return {"crashed": True, "score": self.score, "distance": self.distance}

        self._tick_timers()
        if steer_dir:
            self.steer(steer_dir)

        self.trigger_nitro(nitro)
        if brake:
            self.brake()
        else:
            self.accelerate(accelerate)

        meters_this_tick = (self.speed * 1000.0 / 3600.0) * 0.1
        self.distance += meters_this_tick
        self._add_score(int(meters_this_tick * 0.5))
        self.road_offset = (self.road_offset + (self.speed * 0.02)) % 4.0

        self.spawn_traffic()
        self.spawn_pickup()
        self.update_traffic_and_collisions(speed_scale=1.0)
        self.update_pickups(speed_scale=1.0)

        return {
            "crashed": self.crashed,
            "speed": round(self.speed, 1),
            "distance_m": round(self.distance, 1),
            "nitro": round(self.nitro_gauge, 1),
            "score": self.score,
            "traffic_count": len(self.traffic),
        }

    def step_realtime(
        self,
        steer_input: float,
        accelerate: bool,
        brake: bool,
        nitro: bool,
    ) -> Dict[str, Any]:
        """Smooth 60 FPS continuous step for desktop GUI gameplay."""
        if self.crashed:
            return {"crashed": True, "score": self.score, "distance": self.distance}

        self._tick_timers()
        self.is_braking = brake

        # Smooth lateral steering + visual tilt angle
        self.player_x = max(4.2, min(self.track_width - 5.2, self.player_x + steer_input * 0.34))
        target_tilt = steer_input * 14.0
        self.car_tilt += (target_tilt - self.car_tilt) * 0.28

        self.trigger_nitro(nitro)
        if brake:
            self.speed = max(self.min_speed, self.speed - 2.6)
        elif accelerate:
            top = self.base_max_speed * (1.4 if self.is_nitro_active else 1.0)
            self.speed = min(top, self.speed + (2.4 if self.is_nitro_active else 1.1))
        else:
            self.speed = max(self.min_speed, self.speed - 0.55)
        self.top_speed_reached = max(self.top_speed_reached, self.speed)

        meters_this_frame = (self.speed * 1000.0 / 3600.0) * (1.0 / 60.0)
        self.distance += meters_this_frame
        if int(self.distance) > int(self.distance - meters_this_frame):
            self._add_score(1 * self.get_multiplier())

        self.road_offset = (self.road_offset + (self.speed * 0.009)) % 4.0

        if random.random() < 0.35:
            self.spawn_traffic()
        if random.random() < 0.35:
            self.spawn_pickup()

        self.update_traffic_and_collisions(speed_scale=0.38)
        self.update_pickups(speed_scale=0.38)

        return {
            "crashed": self.crashed,
            "speed": round(self.speed, 1),
            "distance_m": round(self.distance, 1),
            "nitro": round(self.nitro_gauge, 1),
            "score": self.score,
        }

    def pop_events(self) -> List[RacingEvent]:
        pending = list(self.events)
        self.events.clear()
        return pending

    def render_ascii_frame(self) -> str:
        """Renders the racing track as an ASCII matrix for terminal animation."""
        grid = [[" " for _ in range(self.track_width)] for _ in range(self.track_height)]

        for y in range(self.track_height):
            grid[y][3] = "║"
            grid[y][self.track_width - 4] = "║"
            for div_x in (10, 18, 25):
                if (y + int(self.road_offset)) % 3 != 0:
                    grid[y][div_x] = "┆"

        pu_chars = {"coin": "$", "nitro": "N", "shield": "S", "magnet": "M"}
        for pu in self.pickups:
            px, py = int(round(pu.x)), int(round(pu.y))
            if 0 <= py < self.track_height and 0 <= px < self.track_width:
                grid[py][px] = pu_chars.get(pu.kind, "*")

        for car in self.traffic:
            cx, cy = int(round(car.x)), int(round(car.y))
            if 0 <= cy < self.track_height and 0 <= cx < self.track_width:
                grid[cy][cx] = "X"
                if cy > 0:
                    grid[cy - 1][cx] = "T"

        px, py = int(round(self.player_x)), int(round(self.player_y))
        if 0 <= py < self.track_height and 0 <= px < self.track_width:
            grid[py][px] = "▲"
            if py > 0:
                grid[py - 1][px] = "█"
                if px > 0:
                    grid[py - 1][px - 1] = "(" if self.shield_timer > 0 else "▌"
                if px < self.track_width - 1:
                    grid[py - 1][px + 1] = ")" if self.shield_timer > 0 else "▐"

        nitro_bar = "■" * int(self.nitro_gauge // 10) + "░" * (10 - int(self.nitro_gauge // 10))
        status = (
            f" SPEED: {int(self.speed):3d} KM/H | "
            f"NITRO: [{nitro_bar}] | "
            f"DIST: {int(self.distance):4d}M | "
            f"SCORE: {self.score:05d}"
        )

        lines = ["=" * self.track_width, status, "=" * self.track_width]
        for row in reversed(grid):
            lines.append("".join(row))
        lines.append("=" * self.track_width)

        if self.crashed:
            lines.append("💥💥 CRASH DETECTED! VEHICLE TOTALED! 💥💥")

        return "\n".join(lines)


def run_turtle_racer(difficulty: str = "grand_prix") -> None:
    """Launches the upgraded 60 FPS animated 2D Highway Racing GUI."""
    from arcade_gui import run_racing_gui

    run_racing_gui(difficulty=difficulty)
