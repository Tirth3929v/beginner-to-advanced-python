# Day 95: Custom 2D Racing Game (Turbo Grand Prix)

Welcome to **Day 95** of the **#100DaysOfCode** Python Bootcamp!

## 📌 Project Overview
**Custom 2D Racing Game** is part of **Phase 5: Portfolio**. This upgraded edition pairs a relative-velocity highway physics engine with a 60 FPS animated Tkinter Canvas renderer and synthesized retro racing audio.

---

## ✨ Features & Animations
- **60 FPS Scrolling 4-Lane Highway:** Smooth speed-scaled lane dividers, red-and-white rumble curbs, scrolling roadside trees, and high-speed warp lines during Nitro boosts.
- **Vector Vehicles & Steering Tilt:** Player supercar with lateral banking tilt, headlights, dynamic brake lights, and dual Nitrous flame jets, alongside Sedans, Taxis, Sports Cars, and Cargo Trucks.
- **Road Pickups & Near-Miss Combos:** Collect **Coins (`$`)**, **Nitro Refills (`N2O`)**, **Energy Shields (`SHD`)**, and **Coin Magnets (`MAG`)**, and weave closely past traffic for **Near-Miss** bonuses up to `x4`!
- **Synthesized Racing SFX:** Pure Python standard-library WAV sound effects (`start`, `nitro`, `coin`, `powerup`, `near_miss`, `shield_hit`, `crash`) with `[M]` mute support.
- **Traffic Modes & High Score Persistence:** Choose **Cruise**, **Grand Prix**, or **Hyper** mode from the title screen, with persistent `highscore.json` tracking.

---

## 🎮 Controls (Desktop GUI)
| Key | Action |
| :--- | :--- |
| `←` / `→` or `A` / `D` | Smooth steering |
| `↑` / `W` | Accelerate |
| `↓` / `S` | Brake |
| `Space` | Nitrous Oxide (N2O) Boost |
| `1` / `2` / `3` | Select Cruise / Grand Prix / Hyper mode |
| `P` / `R` / `M` / `Esc` | Pause / Restart / Mute SFX / Quit |

---

## 🛠️ Requirements & Setup
Make sure you have Python 3.10+ installed (uses Python standard library only — `tkinter`, `wave`, `winsound`, `dataclasses`, `json`).

---

## ⚡ How to Run
Execute the project from your terminal:
```bash
python main.py
```
