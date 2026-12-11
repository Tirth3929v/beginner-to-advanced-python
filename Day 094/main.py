"""
Day 94: Space Invaders 2D Arcade Game
Phase 5: Portfolio

Key Concepts:
60 FPS Animated Tkinter/Turtle Engine, 2-Frame Pixel Sprites, Particle FX,
Alien Fleet Movement Vectors, Laser Interception, Power-Ups, Mystery UFO & Chiptune Audio
"""

import sys
import time

# Ensure UTF-8 output encoding for Windows terminals
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from art import LOGO, INVADER_SCENE
from space_engine import (
    SpaceInvadersEngine,
    run_turtle_game,
    Alien,
    Laser,
    PowerUp,
    DIFFICULTY_SETTINGS,
)


def banner():
    """Prints the project banner and ASCII art."""
    print("=" * 72)
    print(LOGO)
    print(INVADER_SCENE)
    print("=" * 72)
    print(" 🚀 DAY 94: SPACE INVADERS 2D ARCADE GAME (NEON EDITION)")
    print(" 📚 Phase 5: Portfolio | 100 Days of Code Python Bootcamp")
    print(" Features: 60 FPS Sprite Animation, Particle FX, UFOs, Power-Ups & SFX")
    print("=" * 72 + "\n")


def run_automated_tests():
    """Validates the Space Invaders engine kinematics, collisions, power-ups, and state machines."""
    print("\n🔍 Running Day 94 Automated Space Invaders Arcade Test Suite...")
    print("-" * 72)

    engine = SpaceInvadersEngine(width=50, height=24)

    # 1. Fleet spawning test
    assert len(engine.aliens) == 24, f"Expected 24 aliens, found {len(engine.aliens)}"
    top_row = [a for a in engine.aliens if a.row == 0]
    assert len(top_row) == 8
    assert top_row[0].points == 30
    print(" [PASS] 1. Alien fleet grid initialization verified (3x8 grid, 24 invaders, points mapped).")

    # 2. Player laser firing
    fired = engine.fire_player_laser()
    assert fired is True
    assert len(engine.lasers) == 1
    assert engine.lasers[0].from_player is True
    assert engine.lasers[0].vy > 0
    print(" [PASS] 2. Laser cannon projectile kinematics verified (positive upward velocity).")

    # 3. Laser vs Alien collision
    target_alien = engine.aliens[0]
    engine.lasers = [Laser(x=target_alien.x, y=target_alien.y - 0.5, vy=1.0, from_player=True)]
    initial_score = engine.score
    engine.update_lasers()
    assert not target_alien.alive, "Alien was not destroyed on direct laser collision"
    assert engine.score == initial_score + target_alien.points, "Score did not increment"
    assert len(engine.lasers) == 0, "Laser did not dissipate upon impact"
    print(" [PASS] 3. Laser vs Alien AABB collision detection & score accrual verified.")

    # 4. Alien bomb vs Bunker degradation
    bunker = engine.bunkers[0]
    initial_health = bunker.health
    engine.lasers = [Laser(x=bunker.x, y=bunker.y + 0.5, vy=-0.8, from_player=False)]
    engine.update_lasers()
    assert bunker.health == initial_health - 1, "Bunker failed to absorb damage"
    print(" [PASS] 4. Defensive bunker damage absorption verified.")

    # 5. Alien bomb vs Player damage
    engine.lasers = [Laser(x=engine.player_x, y=engine.player_y + 0.5, vy=-0.8, from_player=False)]
    initial_lives = engine.player_lives
    engine.update_lasers()
    assert engine.player_lives == initial_lives - 1, "Player failed to lose life on alien bomb hit"
    print(" [PASS] 5. Player damage kinematics and life decrement verified.")

    # 6. Wave advancement
    for a in engine.aliens:
        a.alive = False
    engine.update_fleet()
    assert engine.wave == 2, "Wave failed to advance when all aliens were destroyed"
    assert len([a for a in engine.aliens if a.alive]) == 24, "Fleet failed to respawn in new wave"
    print(" [PASS] 6. Wave progression & fleet replenishment state machine verified.")

    # 7. Mystery UFO bonus ship & guaranteed power-up drop
    engine_ufo = SpaceInvadersEngine(width=50, height=24)
    ufo = engine_ufo.spawn_ufo(direction=1)
    ufo_pts = ufo.points
    engine_ufo.lasers = [Laser(x=ufo.x, y=ufo.y - 0.5, vy=1.0, from_player=True)]
    engine_ufo.update_lasers()
    assert engine_ufo.ufo is None, "Mystery UFO should clear after destruction"
    assert engine_ufo.score == ufo_pts, "Mystery UFO points were not awarded"
    assert len(engine_ufo.powerups) == 1, "Mystery UFO should drop a power-up capsule"
    print(f" [PASS] 7. Mystery UFO combat (+{ufo_pts} pts) & guaranteed power-up drop verified.")

    # 8. Power-up collection & 3-way Spread Shot activation
    engine_pu = SpaceInvadersEngine(width=50, height=24)
    engine_pu.powerups = [PowerUp(x=engine_pu.player_x, y=engine_pu.player_y + 0.4, kind="spread", vy=-0.5)]
    engine_pu.update_powerups()
    assert engine_pu.has_powerup("spread"), "Spread shot power-up did not activate on pickup"
    assert engine_pu.fire_player_laser() is True
    assert len(engine_pu.lasers) == 3, f"Expected 3 spread lasers, got {len(engine_pu.lasers)}"
    print(" [PASS] 8. Power-up collection & 3-way Spread Shot volley verified.")

    # 9. Combo multiplier scaling & Energy Shield deflection
    engine_combo = SpaceInvadersEngine(width=50, height=24)
    for idx in range(3):
        alien = engine_combo.aliens[idx]
        engine_combo.lasers = [Laser(x=alien.x, y=alien.y - 0.5, vy=1.0, from_player=True)]
        engine_combo.update_lasers()
    assert engine_combo.combo_count == 3 and engine_combo.get_combo_multiplier() == 2
    engine_combo.apply_powerup("shield")
    lives_before = engine_combo.player_lives
    engine_combo.lasers = [Laser(x=engine_combo.player_x, y=engine_combo.player_y + 0.5, vy=-0.8, from_player=False)]
    engine_combo.update_lasers()
    assert engine_combo.player_lives == lives_before, "Active shield failed to deflect enemy bomb"
    print(" [PASS] 9. Combo multiplier escalation (x2) & Energy Shield deflection verified.")

    # 10. Mid-air laser interception & difficulty presets
    engine_clash = SpaceInvadersEngine(width=50, height=24, difficulty="nightmare")
    assert engine_clash.fleet_dx == DIFFICULTY_SETTINGS["nightmare"]["fleet_dx"]
    engine_clash.lasers = [
        Laser(x=20.0, y=10.0, vy=1.0, from_player=True),
        Laser(x=20.0, y=11.8, vy=-1.0, from_player=False),
    ]
    engine_clash.update_lasers()
    assert len(engine_clash.lasers) == 0, "Player laser and enemy bolt failed to intercept cleanly"
    print(" [PASS] 10. Mid-air laser interception & difficulty scaling presets verified.")

    print("-" * 72)
    print("✨ ALL 10 TESTS PASSED! Space Invaders 2D Arcade Engine fully operational.\n")


def run_ai_autoplay(frames: int = 44):
    """Runs autonomous AI autoplay demonstrating UFO targeting, power-up pickup, and combos."""
    engine = SpaceInvadersEngine(width=50, height=20)
    engine.spawn_ufo(direction=1)
    print("\n  👾 Running Autonomous Space Invaders Simulation (UFO + Power-Up AI)...")

    for f in range(frames):
        alive = [a for a in engine.aliens if a.alive]
        if not alive or engine.game_over:
            break

        # Priority 1: Catch falling power-up if nearby
        target_x = None
        if engine.powerups:
            nearest_pu = min(engine.powerups, key=lambda p: abs(p.x - engine.player_x))
            if abs(nearest_pu.x - engine.player_x) < 12.0:
                target_x = nearest_pu.x
        # Priority 2: Snipe active Mystery UFO
        if target_x is None and engine.ufo and engine.ufo.alive:
            target_x = engine.ufo.x
        # Priority 3: Track closest front-line invader
        if target_x is None:
            closest = min(alive, key=lambda a: (a.y, abs(a.x - engine.player_x)))
            target_x = closest.x

        if abs(engine.player_x - target_x) > 1.3:
            action = "left" if engine.player_x > target_x else "right"
        else:
            action = "fire"

        engine.step(action)
        if f % 4 == 0:
            print(f"\n--- [Frame {f + 1}/{frames}] ---")
            print(engine.render_ascii_frame())
            time.sleep(0.08)

    print(
        f"\n  [✓] Simulation completed! Score: {engine.score} | Max Combo: x{max(1, engine.max_combo)} | Wave: {engine.wave}\n"
    )


def interactive_cli():
    """Interactive CLI menu."""
    banner()

    while True:
        print("\n" + "=" * 60)
        print("  SPACE INVADERS NEON ARCADE MENU")
        print("=" * 60)
        print("  [1] Watch Autonomous AI Autoplay (Terminal ASCII)")
        print("  [2] Launch 60 FPS Animated Arcade GUI (Sprites + SFX)")
        print("  [3] Run Automated Test Suite (10 Unit Tests)")
        print("  [4] Exit")
        print("=" * 60)

        choice = input("Enter option (1-4): ").strip()

        if choice == "1":
            run_ai_autoplay()
        elif choice == "2":
            try:
                print("\n[+] Launching 60 FPS Space Invaders Neon Arcade...")
                print("    Controls: Left/Right or A/D = Move | Space = Fire | P = Pause | M = Mute | R = Restart")
                run_turtle_game()
            except Exception as e:
                print(f"  [!] Graphical display note: {e}")
                print("  Running terminal simulation instead...")
                run_ai_autoplay()
        elif choice == "3":
            run_automated_tests()
        elif choice in ("4", "exit", "quit", "q"):
            print("\n👋 Exiting Space Invaders. Happy Gaming!\n")
            break
        else:
            print("  [!] Invalid option. Please choose 1-4.")


def main():
    try:
        interactive_cli()
    except (KeyboardInterrupt, EOFError):
        print("\n\n👋 Exiting Day 94 gracefully... Goodbye!\n")


if __name__ == "__main__":
    main()
