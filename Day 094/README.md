# Day 94: Space Invaders 2D Arcade Game (Neon Edition)

Welcome to **Day 94** of the **#100DaysOfCode** Python Bootcamp!

## 📌 Project Overview
**Space Invaders 2D Arcade Game** is part of **Phase 5: Portfolio**. This upgraded Neon Arcade edition combines a pure-Python 2D physics simulation engine with a 60 FPS animated Tkinter Canvas renderer and synthesized 8-bit chiptune audio.

---

## ✨ Features & Animations
- **2-Frame Pixel-Art Sprite Animation:** Custom compiled bitmap sprites for Squid Commanders (`30 pts`), Crab Fighters (`20 pts`), Octopus Scouts (`10 pts`), and flashing Mystery UFOs (`50–300 pts`).
- **60 FPS Visual FX Engine:** 3-layer parallax scrolling starfield with twinkle modulation, warp-speed wave transitions, multi-color particle explosion starbursts, glowing laser beams, muzzle flashes, floating score popups, and decayed screen shake.
- **Mystery UFO & Power-Up Capsules:** Destroy UFOs or lucky invaders to collect **Rapid Fire (`[R]`)**, **3-Way Spread Shot (`[S]`)**, **Energy Shield + Bunker Repair (`[D]`)**, and **2X Score Boost (`[2X]`)**.
- **Combo Multiplier & Progressive Bunker Erosion:** Build consecutive hit streaks up to `x4` (or `x8` with `2X Score`) while 4-tier defensive bunker shields fracture and shift color with damage.
- **Synthesized Retro Chiptune Audio:** Standard-library WAV synthesizer (`wave` + `winsound`) generating 8 non-blocking arcade sound effects with `[M]` mute support.
- **Difficulty Presets & High Score Persistence:** Switch between **Cadet**, **Arcade**, and **Nightmare** modes directly from the animated title screen, with persistent `highscore.json` tracking.

---

## 🎮 Controls (Desktop GUI)
| Key | Action |
| :--- | :--- |
| `←` / `→` or `A` / `D` | Smooth continuous movement |
| `Space` / `↑` / `W` | Fire laser cannon (hold for auto-fire) |
| `1` / `2` / `3` | Select Cadet / Arcade / Nightmare difficulty |
| `P` | Pause / Resume mission |
| `R` | Restart mission |
| `M` | Mute / Unmute retro SFX |
| `Esc` | Quit GUI and return to menu |

---

## 🛠️ Requirements & Setup
Make sure you have Python 3.10+ installed (uses Python standard library only — `tkinter`, `wave`, `winsound`, `dataclasses`, `json`).

---

## ⚡ How to Run
Execute the project from your terminal:
```bash
python main.py
```
