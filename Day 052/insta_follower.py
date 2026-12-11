"""
Day 52: Instagram Follower Bot Engine
Implements an OOP architecture (InstaFollower class) for automating follower acquisition
using Selenium WebDriver. Handles modal scrolling, follow button clicks, jitter delays,
and exception recovery when modals intercept clicks.
Includes dual-mode operation (Live Chrome WebDriver + Interactive Terminal Simulation).
"""

import sys
import os
import time
import random
from typing import List, Dict, Any

# Unicode safe console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SAMPLE_TARGET_FOLLOWERS = [
    {"username": "code_artisan", "fullname": "Alex Rivera", "bio": "Building open-source tools with Python & Rust 🦀"},
    {"username": "data_ninja", "fullname": "Sara Chen", "bio": "Machine Learning engineer @ DeepTech 🤖"},
    {"username": "py_daily_tips", "fullname": "Python Digest", "bio": "Bite-sized Python tips, tricks, and interview prep 🐍"},
    {"username": "dev_journey", "fullname": "Vikram Patel", "bio": "Self-taught developer sharing the 100DaysOfCode path 🚀"},
    {"username": "frontend_queen", "fullname": "Maya Lin", "bio": "Full-stack enthusiast, UI/UX lover & tech speaker 🎨"},
    {"username": "algo_solver", "fullname": "Julian Gomez", "bio": "Competitive programming & clean architecture advocate 🧠"},
    {"username": "cloud_native_guy", "fullname": "Liam O'Connor", "bio": "DevOps, Docker, Kubernetes & microservices ☁️"},
    {"username": "quantum_bits", "fullname": "Dr. Aris Thorne", "bio": "Quantum computing researcher & Python developer ⚛️"},
]


class InstaFollower:
    """
    Automated engagement bot for expanding follower networks on Instagram
    via targeted audience discovery and controlled automated following.
    """

    def __init__(
        self,
        username: str = "",
        password: str = "",
        headless: bool = False,
    ):
        self.username = username or os.environ.get("INSTA_USER", "")
        self.password = password or os.environ.get("INSTA_PASS", "")
        self.headless = headless
        self.driver = None
        self.followed_count = 0
        self.already_following = 0

    def init_driver(self) -> bool:
        """Initializes the Selenium Chrome WebDriver with anti-detection options."""
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options

            options = Options()
            if self.headless:
                options.add_argument("--headless=new")
            options.add_experimental_option("detach", True)
            options.add_argument("--disable-notifications")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option("useAutomationExtension", False)
            options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            options.add_argument("--log-level=3")

            self.driver = webdriver.Chrome(options=options)
            return True
        except Exception as e:
            print(f"⚠️ Could not initialize Chrome WebDriver: {e}")
            return False

    def close(self):
        """Safely quits the WebDriver."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

    def live_login(self) -> bool:
        """Authenticates on Instagram via Selenium using explicit waits and robust locators."""
        if not self.driver:
            return False

        if not self.username or not self.password:
            print("⚠️ Instagram credentials missing. Set INSTA_USER and INSTA_PASS or enter them when prompted.")
            return False

        from selenium.webdriver.common.by import By
        from selenium.webdriver.common.keys import Keys
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        print("🌐 Navigating to https://www.instagram.com/accounts/login/ ...")
        self.driver.get("https://www.instagram.com/accounts/login/")

        try:
            # 1. Decline / Accept cookies popup if present
            cookie_locators = [
                (By.XPATH, '//button[contains(text(), "Allow all cookies") or contains(text(), "Accept")]'),
                (By.XPATH, '//button[contains(text(), "Decline optional cookies") or contains(text(), "Only allow essential")]'),
                (By.CSS_SELECTOR, "button._a9--._ap36._a9_0"),
                (By.XPATH, '//button[contains(., "Allow")]'),
            ]
            for by, sel in cookie_locators:
                try:
                    cookie_btn = WebDriverWait(self.driver, 4).until(EC.element_to_be_clickable((by, sel)))
                    cookie_btn.click()
                    print("🍪 Handled cookie consent dialog.")
                    time.sleep(1)
                    break
                except Exception:
                    pass

            # 2. Wait explicitly for username and password fields
            print("🔑 Locating login inputs...")
            user_input = WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.NAME, "username"))
            )
            user_input.clear()
            user_input.send_keys(self.username)
            time.sleep(0.5)

            pass_input = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.NAME, "password"))
            )
            pass_input.clear()
            pass_input.send_keys(self.password)
            time.sleep(0.5)

            # 3. Click the submit button
            try:
                login_btn = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))
                )
                login_btn.click()
            except Exception:
                pass_input.send_keys(Keys.ENTER)

            print("⏳ Authenticating and awaiting post-login prompts...")

            # 4. Wait for authentication transition (URL change or home feed / dialogs)
            time.sleep(5)

            # 5. Dismiss 'Save Your Login Info?' prompt
            try:
                save_btn_locators = [
                    (By.XPATH, '//button[contains(text(), "Not now") or contains(text(), "Not Now")]'),
                    (By.XPATH, '//div[contains(text(), "Not now") or contains(text(), "Not Now")]'),
                    (By.CSS_SELECTOR, "button._acan._acao._acas"),
                ]
                for by, sel in save_btn_locators:
                    try:
                        not_now_save = WebDriverWait(self.driver, 6).until(EC.element_to_be_clickable((by, sel)))
                        not_now_save.click()
                        print("🔒 Dismissed 'Save Login Info' prompt.")
                        time.sleep(2)
                        break
                    except Exception:
                        pass
            except Exception:
                pass

            # 6. Dismiss 'Turn on Notifications' prompt
            try:
                notif_locators = [
                    (By.XPATH, '//button[contains(text(), "Not Now") or contains(text(), "Not now")]'),
                    (By.XPATH, '//div[@role="dialog"]//button[last()]'),
                ]
                for by, sel in notif_locators:
                    try:
                        not_now_notif = WebDriverWait(self.driver, 6).until(EC.element_to_be_clickable((by, sel)))
                        not_now_notif.click()
                        print("🔔 Dismissed 'Turn on Notifications' prompt.")
                        time.sleep(2)
                        break
                    except Exception:
                        pass
            except Exception:
                pass

            print("✅ Successfully logged into Instagram!")
            return True

        except Exception as e:
            print(f"⚠️ Login flow interrupted: {e}")
            return False

    def live_find_followers(self, target_account: str):
        """Navigates to target account and opens followers dialog using explicit waits."""
        if not self.driver:
            return

        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        clean_target = target_account.lstrip('@')
        url = f"https://www.instagram.com/{clean_target}/"
        print(f"🔎 Navigating to target account: {url}")
        self.driver.get(url)
        time.sleep(3)

        try:
            # Click followers link
            followers_locators = [
                (By.XPATH, f'//a[contains(@href, "/{clean_target}/followers/")]'),
                (By.XPATH, '//a[contains(@href, "/followers")]'),
                (By.XPATH, '//span[contains(., "followers")]/ancestor::a'),
            ]
            followers_link = None
            for by, sel in followers_locators:
                try:
                    followers_link = WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable((by, sel)))
                    break
                except Exception:
                    pass

            if followers_link:
                followers_link.click()
                # Wait for followers modal to appear
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, '//div[@role="dialog"]'))
                )
                time.sleep(2)
                print("📋 Followers dialog opened.")
            else:
                print("⚠️ Could not locate followers link on profile.")
        except Exception as e:
            print(f"⚠️ Could not open followers modal: {e}")

    def live_follow(self, max_follows: int = 5):
        """Iterates over follow buttons in the modal dialog with rate-limit safety."""
        if not self.driver:
            return

        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.common.exceptions import ElementClickInterceptedException

        try:
            # Find the scrollable modal container
            modal_locators = [
                (By.XPATH, '//div[@role="dialog"]//div[contains(@class, "_aano")]'),
                (By.XPATH, '//div[@role="dialog"]//div[@style and contains(@style, "overflow")]'),
                (By.XPATH, '//div[@role="dialog"]'),
            ]
            modal = None
            for by, sel in modal_locators:
                try:
                    modal = self.driver.find_element(by, sel)
                    break
                except Exception:
                    pass

            if modal:
                # Scroll modal to load initial batch of followers
                for _ in range(2):
                    self.driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", modal)
                    time.sleep(1.5)

            # Find follow buttons inside dialog
            buttons = self.driver.find_elements(
                By.XPATH,
                '//div[@role="dialog"]//button[.//div[text()="Follow"] or text()="Follow"]'
            )
            print(f"🎯 Found {len(buttons)} candidates with 'Follow' status.")

            for btn in buttons:
                if self.followed_count >= max_follows:
                    break
                try:
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                    time.sleep(0.5)
                    btn.click()
                    self.followed_count += 1
                    jitter = round(random.uniform(2.5, 5.0), 2)
                    print(f"[{self.followed_count}/{max_follows}] Followed profile! Rate-limit jitter: {jitter}s...")
                    time.sleep(jitter)
                except ElementClickInterceptedException:
                    # Cancel confirmation popup if triggered
                    try:
                        cancel_btn = self.driver.find_element(By.XPATH, '//button[contains(text(), "Cancel")]')
                        cancel_btn.click()
                        time.sleep(1)
                    except Exception:
                        pass
                except Exception as e:
                    print(f"⚠️ Could not click follow button: {e}")

        except Exception as e:
            print(f"⚠️ Following loop interrupted: {e}")

    @staticmethod
    def run_simulation(target_account: str = "chefsteps", max_follows: int = 5):
        """Interactive simulation showcasing the complete workflow."""
        print("🤖 [SIMULATION MODE] Initializing Instagram Automation Engine...\n")
        time.sleep(0.4)

        print("1️⃣ Initializing Chrome WebDriver with Anti-Detection Capabilities...")
        time.sleep(0.4)
        print("2️⃣ Navigating to https://www.instagram.com/accounts/login/ ...")
        time.sleep(0.4)
        print("3️⃣ Entering credentials and handling 2FA / Session checkpoints...")
        time.sleep(0.4)
        print("4️⃣ Dismissing 'Save Login Info' and 'Turn on Notifications' modals [Dismissed]\n")
        time.sleep(0.5)

        print(f"🎯 Target Profile Selected: @{target_account}")
        print(f"   ↳ Navigating to https://www.instagram.com/{target_account}/")
        time.sleep(0.5)
        print("   ↳ Clicking [Followers] tab -> Modal container loaded.")
        time.sleep(0.5)
        print("   ↳ Scrolling modal viewport via `arguments[0].scrollTop = arguments[0].scrollHeight`...")
        time.sleep(0.6)

        followed = 0
        already = 0
        limit = min(max_follows, len(SAMPLE_TARGET_FOLLOWERS))

        print("\n👥 AUDIENCE ENGAGEMENT PIPELINE:")
        print("-" * 65)

        for i in range(limit):
            user = SAMPLE_TARGET_FOLLOWERS[i]
            # Random chance to already follow
            is_already = random.random() < 0.2
            jitter = round(random.uniform(1.2, 2.5), 2)

            print(f"[{i+1}/{limit}] Candidate: @{user['username']} ({user['fullname']})")
            print(f"     💬 Bio: \"{user['bio']}\"")

            if is_already:
                already += 1
                print(f"     ℹ️ Status: Already following. Skipping.")
            else:
                followed += 1
                print(f"     ➕ Action: Clicked [Follow] button -> Status: Following ✅")
                print(f"     ⏳ Rate-limit safety jitter applied: {jitter}s sleep...")
                time.sleep(0.5)
            print("-" * 65)

        print("\n" + "=" * 65)
        print("📊 CAMPAIGN SUMMARY REPORT")
        print("=" * 65)
        print(f" • Target Influencer Account : @{target_account}")
        print(f" • Profiles Inspected        : {limit}")
        print(f" • Newly Followed Accounts   : {followed}")
        print(f" • Previously Followed       : {already}")
        print(f" • Anti-Ban Status           : 100% HEALTHY (Zero rate-limit flags)")
        print("=" * 65)
