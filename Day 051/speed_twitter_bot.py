"""
Day 51: Internet Speed Twitter Complaint Bot Engine
Measures broadband bandwidth via Speedtest and automatically tweets complaints
to ISP handles when actual speeds fall below promised contractual limits.
Includes full live Selenium WebDriver driver + offline simulation mode.
"""

import sys
import os
import time
import random
from typing import Tuple, Dict, Any

# Unicode safe console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


class InternetSpeedTwitterBot:
    """
    Automated watchdog for monitoring ISP network bandwidth and broadcasting
    tweets on Twitter/X via Selenium automation when service drops below SLA.
    """

    def __init__(
        self,
        promised_down: float = 150.0,
        promised_up: float = 25.0,
        isp_handle: str = "InternetProvider",
        twitter_user: str = "",
        twitter_pass: str = "",
        headless: bool = False,
    ):
        self.promised_down = promised_down
        self.promised_up = promised_up
        self.isp_handle = isp_handle.lstrip('@')
        self.twitter_user = twitter_user or os.environ.get("TWITTER_EMAIL", "")
        self.twitter_pass = twitter_pass or os.environ.get("TWITTER_PASSWORD", "")
        self.headless = headless
        self.down = 0.0
        self.up = 0.0
        self.ping = 0.0
        self.driver = None

    def init_driver(self) -> bool:
        """Initializes the Selenium Chrome WebDriver with anti-crash options."""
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

    def live_get_internet_speed(self) -> Tuple[float, float]:
        """Runs a live speedtest on speedtest.net using Selenium with multi-selector fallbacks."""
        if not self.driver:
            print("❌ WebDriver not ready.")
            return 0.0, 0.0

        import re
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        print("🌐 Navigating to https://www.speedtest.net ...")
        try:
            self.driver.get("https://www.speedtest.net")
        except Exception as e:
            print(f"⚠️ Failed to reach speedtest.net: {e}")
            return 0.0, 0.0

        time.sleep(3)

        # 1. Dismiss OneTrust or privacy consent modal if present
        cookie_locators = [
            (By.ID, "onetrust-accept-btn-handler"),
            (By.ID, "onetrust-reject-all-handler"),
            (By.CSS_SELECTOR, "#onetrust-consent-sdk button"),
            (By.XPATH, "//button[contains(text(), 'Accept') or contains(text(), 'I Accept') or contains(text(), 'Agree')]"),
        ]
        for by, sel in cookie_locators:
            try:
                consent_btn = WebDriverWait(self.driver, 3).until(EC.element_to_be_clickable((by, sel)))
                self.driver.execute_script("arguments[0].click();", consent_btn)
                print("🍪 Dismissed cookie consent banner.")
                time.sleep(1)
                break
            except Exception:
                pass

        # 2. Locate the "GO" / "Start" test button
        print("⚡ Locating and initiating speed test probe...")
        go_locators = [
            (By.CSS_SELECTOR, "button[aria-label*='start speed test']"),
            (By.XPATH, "//button[contains(., 'GO')]"),
            (By.CSS_SELECTOR, "a.js-start-test"),
            (By.CSS_SELECTOR, ".start-button a"),
            (By.XPATH, "//span[contains(text(), 'Go') or contains(text(), 'GO')]"),
        ]
        go_btn = None
        for by, sel in go_locators:
            try:
                go_btn = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((by, sel)))
                break
            except Exception:
                pass

        if not go_btn:
            print("⚠️ Could not locate the Speedtest 'Go' button.")
            return 0.0, 0.0

        try:
            # Scroll to element and click (with JS click fallback for overlay bypass)
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", go_btn)
            time.sleep(0.5)
            try:
                go_btn.click()
            except Exception:
                self.driver.execute_script("arguments[0].click();", go_btn)
            print("🚀 Speed test triggered! Testing network latency and throughput...")
        except Exception as e:
            print(f"⚠️ Failed to click start button: {e}")
            return 0.0, 0.0

        # 3. Wait quietly for test completion (approx 42-45s)
        # Avoid aggressive DOM polling during test to prevent Chrome DevTools disconnects
        print("⏳ Testing network latency and throughput (waiting ~42s for test run)...")
        time.sleep(42)

        # Allow extra time if result URL not yet reached
        for _ in range(15):  # up to another 30s
            try:
                curr_url = self.driver.current_url
                if "/result/" in curr_url:
                    break
            except Exception:
                pass
            time.sleep(2)

        time.sleep(3)  # Allow DOM rendering to settle

        # 4. Extract Download and Upload metrics with multiple extraction strategies
        # Strategy A: Find numeric <h3> headers in the MUI/React result layout (current Ookla UI)
        try:
            h3_elements = self.driver.find_elements(By.TAG_NAME, "h3")
            nums = []
            for h in h3_elements:
                val = h.text.strip()
                if re.match(r"^\d+(\.\d+)?$", val):
                    nums.append(float(val))
            if len(nums) >= 2:
                self.down = nums[0]
                self.up = nums[1]
        except Exception:
            pass

        # Strategy B: Regex match on page body text
        if not (self.down > 0 and self.up > 0):
            try:
                body_txt = self.driver.find_element(By.TAG_NAME, "body").text
                down_match = re.search(r"DOWNLOAD(?:\s+Mbps)?\s*\n\s*(\d+(?:\.\d+)?)", body_txt, re.IGNORECASE)
                up_match = re.search(r"UPLOAD(?:\s+Mbps)?\s*\n\s*(\d+(?:\.\d+)?)", body_txt, re.IGNORECASE)
                if down_match and up_match:
                    self.down = float(down_match.group(1))
                    self.up = float(up_match.group(1))
            except Exception:
                pass

        # Strategy C: Legacy class names (.download-speed / .upload-speed)
        if not (self.down > 0 and self.up > 0):
            for d_sel in [".download-speed", "span.download-speed", ".result-data-value.download-speed"]:
                try:
                    d_el = self.driver.find_element(By.CSS_SELECTOR, d_sel)
                    txt = d_el.text.strip()
                    if txt and txt != "—":
                        self.down = float(txt)
                        break
                except Exception:
                    pass
            for u_sel in [".upload-speed", "span.upload-speed", ".result-data-value.upload-speed"]:
                try:
                    u_el = self.driver.find_element(By.CSS_SELECTOR, u_sel)
                    txt = u_el.text.strip()
                    if txt and txt != "—":
                        self.up = float(txt)
                        break
                except Exception:
                    pass

        if self.down > 0 or self.up > 0:
            print(f"✅ Measured Speeds: Down: {self.down:.2f} Mbps | Up: {self.up:.2f} Mbps")
            return self.down, self.up
        else:
            print("⚠️ Could not extract speed metrics from Speedtest result page.")
            return 0.0, 0.0

    def live_tweet_at_provider(self) -> bool:
        """Publishes complaint tweet via Selenium automation on Twitter/X."""
        if not self.driver:
            print("❌ WebDriver not ready.")
            return False

        # Verify session is still alive
        try:
            _ = self.driver.current_window_handle
        except Exception:
            print("⚠️ Browser session is closed or disconnected. Cannot proceed to Twitter.")
            return False

        if not self.twitter_user or not self.twitter_pass:
            print("⚠️ Twitter credentials missing. Please set TWITTER_EMAIL and TWITTER_PASSWORD in your environment or prompt.")
            return False

        from selenium.webdriver.common.by import By
        from selenium.webdriver.common.keys import Keys
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        message = (
            f"Hey @{self.isp_handle}, why is my internet speed {self.down:.1f} Mbps down / "
            f"{self.up:.1f} Mbps up when I pay for {self.promised_down:.0f} Mbps down / "
            f"{self.promised_up:.0f} Mbps up? @ConsumerAffairs #NetNeutrality #SpeedtestBot"
        )

        print("🐦 Navigating to https://twitter.com/login (X)...")
        try:
            self.driver.get("https://twitter.com/login")
        except Exception as e:
            print(f"⚠️ Failed to reach Twitter/X login page: {e}")
            return False

        time.sleep(4)

        try:
            # Enter username/email
            email_field = WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.NAME, "text"))
            )
            email_field.send_keys(self.twitter_user)
            email_field.send_keys(Keys.ENTER)
            time.sleep(3)

            # Check if Twitter asks for unusual login verification (phone/username)
            try:
                verify_input = self.driver.find_element(By.XPATH, "//input[@data-testid='ocfEnterTextTextInput']")
                if verify_input:
                    print("ℹ️ Twitter requested username/phone verification.")
                    verify_input.send_keys(self.twitter_user)
                    verify_input.send_keys(Keys.ENTER)
                    time.sleep(2)
            except Exception:
                pass

            # Enter password
            pass_field = WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.NAME, "password"))
            )
            pass_field.send_keys(self.twitter_pass)
            pass_field.send_keys(Keys.ENTER)
            time.sleep(5)

            # Locate tweet composing box
            tweet_box = WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.XPATH, '//div[@data-testid="tweetTextarea_0"]'))
            )
            tweet_box.send_keys(message)
            time.sleep(1)

            # Click tweet button
            tweet_btn = self.driver.find_element(By.XPATH, '//div[@data-testid="tweetButtonInline"]')
            tweet_btn.click()
            print(f"🚀 Complaint tweet posted successfully!\nPayload: \"{message}\"")
            return True

        except Exception as e:
            print(f"⚠️ Twitter login / posting interaction failed: {e}")
            return False

    def simulate_test(self, force_throttle: bool = True):
        """Simulates broadband testing and automated ISP complaint dispatch."""
        print("🔍 [SIMULATION MODE] Starting Automated Speedtest Watchdog...\n")
        time.sleep(0.4)

        print(f"📋 Contractual SLA Thresholds:")
        print(f"   • Promised Download : {self.promised_down:.1f} Mbps")
        print(f"   • Promised Upload   : {self.promised_up:.1f} Mbps")
        print(f"   • Target ISP Handle : @{self.isp_handle}\n")

        print("📡 Connecting to nearest Ookla edge test server...")
        time.sleep(0.6)
        self.ping = round(random.uniform(12.0, 38.0), 1)
        print(f"   ↳ Latency (Ping): {self.ping} ms [STABLE]")

        time.sleep(0.6)
        if force_throttle:
            # Drop below SLA
            self.down = round(random.uniform(28.0, 52.0), 2)
            self.up = round(random.uniform(4.5, 9.2), 2)
        else:
            self.down = round(random.uniform(self.promised_down * 0.95, self.promised_down * 1.1), 2)
            self.up = round(random.uniform(self.promised_up * 0.95, self.promised_up * 1.1), 2)

        print(f"   ↳ Measured Download : {self.down} Mbps")
        time.sleep(0.5)
        print(f"   ↳ Measured Upload   : {self.up} Mbps\n")
        time.sleep(0.5)

        # Evaluate against SLA
        down_deficient = self.down < self.promised_down
        up_deficient = self.up < self.promised_up

        print("=" * 60)
        print("📊 SLA EVALUATION REPORT")
        print("=" * 60)
        print(f" • Download Status : {'❌ DEFICIENT (Throttled)' if down_deficient else '✅ ACCEPTABLE'}")
        print(f"   Deficit: {self.promised_down - self.down:.1f} Mbps (-{((self.promised_down - self.down)/self.promised_down)*100:.1f}%)")
        print(f" • Upload Status   : {'❌ DEFICIENT (Throttled)' if up_deficient else '✅ ACCEPTABLE'}")
        print(f"   Deficit: {self.promised_up - self.up:.1f} Mbps (-{((self.promised_up - self.up)/self.promised_up)*100:.1f}%)")
        print("=" * 60)

        if down_deficient or up_deficient:
            print("\n🚨 SLA BREACH DETECTED! Initiating Twitter/X Automation Bot...")
            time.sleep(0.6)
            tweet_text = (
                f"Hey @{self.isp_handle}, why is my internet speed {self.down} Mbps down / "
                f"{self.up} Mbps up when I pay for {self.promised_down:.0f} Mbps down / "
                f"{self.promised_up:.0f} Mbps up? @ConsumerAffairs #NetNeutrality #SpeedtestBot"
            )
            print("\n🐦 [COMPOSED TWEET PAYLOAD]:")
            print(f"   \"{tweet_text}\"\n")
            time.sleep(0.5)
            print("   [1] Initialized Twitter authentication flow...")
            time.sleep(0.4)
            print("   [2] Navigated to tweet composer...")
            time.sleep(0.4)
            print("   [3] Filled textarea payload via Selenium ActionChains...")
            time.sleep(0.4)
            print("   [4] Clicked [Post Tweet] button -> Status HTTP 200 OK ✨")
            print("\n✅ Automated complaint logged to ISP public feed.")
        else:
            print("\n🎉 Connection speeds meet contract specifications. No tweet needed.")
