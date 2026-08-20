# with ads counting code

from datetime import datetime
import os
from pathlib import Path
import random
import sys
import time

from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

APP_PACKAGE = "com.btcmining.tracker.crypto.hub"
APP_ACTIVITY = "com.btcmining.tracker.crypto.hub.MainActivity"

CHROME_PACKAGE = "com.android.chrome"

SLIDE_TO_START = '//android.widget.ImageView[@content-desc="Slide to Start"]'
START_SESSION = '//android.widget.ImageView[@content-desc="Start Session"]'

AD_CLOSE_BUTTON = [
    '//android.widget.TextView[@text="Close"]',
    '//android.widget.ImageButton[@content-desc="Fullscreen ad close button"]',
    '//android.widget.Button[@content-desc="Close"]',
    '//android.view.View[@content-desc="Close"]',
    '//android.widget.TextView[@resource-id="dismiss-button"]',
    '//android.widget.TextView[@text="Close and continue to app"]',
    '//android.view.View[@resource-id="dismiss-button"]',
    '//android.widget.Button[@content-desc="Skip"]',
    '//android.widget.TextView[@text="बंद करें"]',
    '//android.widget.Button[@resource-id="dismiss-button"]',
    '//android.widget.ImageView[contains(@content-desc,"cross")]',
    '//android.widget.TextView[@text="Continue to app"]',
    '//android.widget.ImageButton[@content-desc="Interstitial close button"]',
    '//android.widget.Button[@resource-id="close_button"]',
    '//android.widget.Button[@content-desc="CLOSE VIDEO"]',
    '//android.widget.Button[@text="Close ad"]',
    '//android.widget.Button[@content-desc="Close ad"]',
    '//android.widget.ImageButton[@content-desc="Close"]',
    '//android.widget.TextView[@text="CLOSE"]',
    '//android.widget.Button[contains(@text,"Skip")]',
    '//android.widget.RelativeLayout/android.widget.FrameLayout/android.webkit.WebView/android.webkit.WebView/android.view.View[2]/android.view.View[2]/android.widget.Button',
    '//android.widget.TextView[@resource-id="close-button-icon"]',
]

CHOICE_SELECTORS = [
    '//android.widget.TextView[@text="Skip"]',
    '//android.widget.TextView[@text="Resume"]',
    '//android.widget.TextView[@text="RESUME VIDEO"]',
    '//android.widget.TextView[@text="CLOSE VIDEO"]',
]

HOME_BUTTON = '//android.widget.ImageView[@content-desc="Home"]'
BOOST_BUTTON = '//android.widget.ImageView[@content-desc="Boost"]'
BOARD_BUTTON = '//android.widget.ImageView[@content-desc="Board"]'
SETTING_BUTTON = '//android.widget.ImageView[@content-desc="Setting"]'

RANDOM_NAV_BUTTONS = [
    {
        "name": "Home",
        "x_ratio": 119 / 1080,
        "y_ratio": 2214 / 2400,
    },
    {
        "name": "Boost",
        "x_ratio": 320 / 1080,
        "y_ratio": 2214 / 2400,
    },
    {
        "name": "Board",
        "x_ratio": 521 / 1080,
        "y_ratio": 2214 / 2400,
    },
    {
        "name": "Setting",
        "x_ratio": 720 / 1080,
        "y_ratio": 2214 / 2400,
    },
]

UPGRADE_BUTTONS = [
    '(//android.view.View[@content-desc="Upgrade"])[1]',
    '(//android.view.View[@content-desc="Upgrade"])[2]',
    '(//android.view.View[@content-desc="Upgrade"])[3]',
]

WATCH_ADS_BUTTON = '//android.view.View[@content-desc="Watch Ads"]'
BACK_ARROW = '//android.widget.FrameLayout[@resource-id="android:id/content"]/android.widget.FrameLayout/android.view.View/android.view.View/android.view.View/android.view.View[1]/android.widget.ImageView'
NEXT_BUTTON = '//android.view.View[@content-desc="Next"]'
HOME_BUTTON = '//android.widget.ImageView[@content-desc="Home"]'
PLAY_GAMES_BANNER = '//android.widget.ImageView[contains(@content-desc,"Play games & earn coins")]'
START_GAME_BUTTON = '//android.view.View[@content-desc="Start"]'
CLAIM_REWARD_BUTTON = '//android.view.View[contains(@content-desc, "Claim Reward")]'
DONE_BUTTON = '//android.view.View[contains(@content-desc, "Done")]'
PROGRESS_BAR = '//android.widget.TextView[@resource-id="mys-progress-bar"]'
REWARD_GRANTED = '//android.widget.TextView[@text="Reward granted"]'

PLAY_GAME_BUTTONS = [
    {
        "xpath": '//android.widget.ImageView[contains(@content-desc, "Running Ninja")]',
        "name": "Running Ninja",
    },
    {
        "xpath": '//android.widget.ImageView[contains(@content-desc, "Go Panda")]',
        "name": "Go Panda",
    },
    {
        "xpath": '//android.widget.ImageView[contains(@content-desc, "Slope Run")]',
        "name": "Slope Run",
    },
    {
        "xpath": '//android.widget.ImageView[contains(@content-desc, "Archer Hero")]',
        "name": "Archer Hero",
    },
    {
        "xpath": '//android.widget.ImageView[contains(@content-desc, "Multitrack Drifting")]',
        "name": "Multitrack Drifting",
    },
]

AD_CLOSE_UNION = " | ".join(AD_CLOSE_BUTTON)
CHOICE_UNION = " | ".join(CHOICE_SELECTORS)

# The execution wrapper may use a separate local scope, so the counter is
# explicitly stored in the runtime global dictionary used by helper functions.
globals()["session_ads_count"] = 0


def jitter(min_s=1, max_s=3):
    time.sleep(random.uniform(min_s, max_s))


def logger(device, msg):
    """Log one line in the shared execution-log format: [time] [LEVEL] [STAGE] msg."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [INFO] [MINE] {msg}", flush=True)


def milestone(message=""):
    ms = globals().get("milestone")
    if callable(ms):
        try:
            ms(message)
            return
        except Exception:
            pass
    try:
        one_line = str(message).replace("|", "/").replace("\n", " ").replace("\r", " ")
        print(f"EXECMARK|MILESTONE|{time.time():.3f}|{one_line}", flush=True)
    except Exception:
        pass


def swipe(driver, start_x, start_y, end_x, end_y, duration=1000):
    try:
        driver.swipe(start_x, start_y, end_x, end_y, duration)
        return True
    except Exception as e:
        logger("MINE", "Error during swipe:")
        return False


def swipe_left(driver, duration=500):
    try:
        size = driver.get_window_size()
        width = size["width"]
        height = size["height"]

        start_x = int(width * 0.85)
        end_x = int(width * 0.15)
        y = height // 2

        return swipe(driver, start_x, y, end_x, y, duration=duration)
    except Exception as e:
        logger("MINE", "Error swiping left:")
        return False


def swipe_right(driver, duration=500):
    try:
        size = driver.get_window_size()
        width = size["width"]
        height = size["height"]

        start_x = int(width * 0.15)
        end_x = int(width * 0.85)
        y = height // 2

        return swipe(driver, start_x, y, end_x, y, duration=duration)
    except Exception as e:
        logger("MINE", "Error swiping right:")
        return False


def slide_to_start(driver, xpath=SLIDE_TO_START):
    try:
        wait = WebDriverWait(driver, 5)
        slider = wait.until(
            EC.presence_of_element_located(
                (AppiumBy.XPATH, xpath)
            )
        )

        location = slider.location
        size = slider.size
        start_x = location["x"] + 20
        start_y = location["y"] + (size["height"] // 2)
        end_x = location["x"] + size["width"] - 20
        end_y = start_y

        swipe(
            driver,
            start_x=start_x,
            start_y=start_y,
            end_x=end_x,
            end_y=end_y,
            duration=500,
        )

        time.sleep(5)
        return True

    except Exception as e:
        logger("MINE", f"Error sliding to start: {e}")
        return False


def tap_gesture(driver, x, y, name="element"):
    try:
        driver.execute_script("mobile: clickGesture", {"x": x, "y": y})
        logger("MINE", f"{name} tapped at ({x}, {y}).")
        return True
    except Exception as e:
        logger("MINE", f"Error tapping {name}: {e}")
        return False


def click_button(driver, xpath, name, timeout=20):
    try:
        button = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.XPATH, xpath))
        )

        button.click()
        logger("MINE", f"{name} clicked.")
        return True

    except Exception as e:
        logger("MINE", f"Failed to click {name}: {e}")
        return False


def click_if_available(driver, xpath, name):
    try:
        for element in driver.find_elements(By.XPATH, xpath):
            if element.is_displayed() and element.is_enabled():
                element.click()
                logger("MINE", f"{name} clicked.")
                return True
    except Exception as e:
        logger("MINE", f"Could not check {name}: {e}")
        return False

    logger("MINE", f"{name} is unavailable or on cooldown. Skipping.")
    return False


def is_button_available(driver, xpath, name):
    try:
        for element in driver.find_elements(By.XPATH, xpath):
            if element.is_displayed() and element.is_enabled():
                logger("MINE", f"{name} is available. Running the mining flow.")
                return True
    except Exception as e:
        logger("MINE", f"Could not check {name}: {e}")
        return False

    logger("MINE", f"{name} is not available. Skipping session button and going directly to Fortune Spins.")
    return False


def click_start_session(driver, xpath=START_SESSION, name="Start session button"):
    play_button = driver.find_elements(AppiumBy.XPATH, xpath)

    if not play_button:
        logger("MINE", f"{name} not found. Skipping.")
        return False

    rect = play_button[0].rect

    x = rect["x"] + rect["width"] * 0.88
    y = rect["y"] + rect["height"] // 2

    return tap_gesture(driver, x, y, name=name)


def click_first_visible(driver, union_xpath, name):
    try:
        driver.implicitly_wait(0)
        elements = driver.find_elements(By.XPATH, union_xpath)
    except Exception as e:
        logger("MINE", f"Could not scan for {name}: {type(e).__name__}: {e}")
        return False

    for element in elements:
        try:
            if element.is_displayed() and element.is_enabled():
                element.click()
                logger("MINE", f"{name} clicked.")
                return True
        except Exception:
            continue
    return False


def wait_for_progress_bar_to_disappear(driver, timeout=50):
    """
    Wait until the rewarded ad progress bar disappears.
    Returns True when the ad is complete.
    """

    start = time.time()

    while time.time() - start < timeout:

        progress = driver.find_elements(AppiumBy.XPATH, PROGRESS_BAR)
        reward_granted = driver.find_elements(AppiumBy.XPATH, REWARD_GRANTED)

        # Reward is granted (progress bar + reward message)
        if progress and reward_granted:
            print("✅ Rewarded ad completed.")
            return True

        print("🎬 Rewarded ad is still playing...")
        time.sleep(1)

    print("⚠ Timeout while waiting for rewarded ad.")
    return False


def handle_ad_choice(driver):
    if click_first_visible(driver, CHOICE_UNION, "Ad choice"):
        logger("MINE", "✅ Ad choice safely closed")
        time.sleep(3)
        return True

    return False


def reset_session_ads_count():
    """Reset the total before a new session starts or after it ends."""
    globals()["session_ads_count"] = 0


def get_session_ads_count():
    """Read the current session total from the helper runtime scope."""
    return globals().get("session_ads_count", 0)


def record_completed_ad_flow():
    """Count exactly one ad after its close flow is confirmed complete."""
    session_ads_count = globals().get("session_ads_count", 0) + 1
    globals()["session_ads_count"] = session_ads_count
    logger(
        "MINE",
        f"✅ Ad flow fully handled. Session ads count: {session_ads_count}",
    )
    return True


def return_to_app_from_chrome(driver, max_back_presses=10, wait_after_back=1):
    """
    If Chrome is currently in the foreground, press Android Back
    repeatedly until the Mine Tapper app comes back.

    Returns:
        True  -> APP_PACKAGE is back in foreground
        False -> APP_PACKAGE could not be restored
    """

    logger("MINE", "🔍 Checking current foreground package...")

    for attempt in range(1, max_back_presses + 1):
        try:
            current_package = driver.current_package

            logger(
                "MINE",
                f"📱 Current package: {current_package}"
            )

            # App is already back
            if current_package == APP_PACKAGE:
                logger(
                    "MINE",
                    "✅ Mine Tapper app is in foreground."
                )
                return True

            # Chrome is in foreground
            if current_package == CHROME_PACKAGE:
                logger(
                    "MINE",
                    f"🌐 Chrome detected. Pressing Back "
                    f"({attempt}/{max_back_presses})..."
                )

                driver.press_keycode(4)  # Android BACK
                time.sleep(wait_after_back)

                continue

            # Some other package is in foreground
            logger(
                "MINE",
                f"⚠️ Unexpected package detected: {current_package}"
            )

            # Try Back as well, then check again
            
            driver.press_keycode(4)
            time.sleep(wait_after_back)

        except Exception as e:
            logger(
                "MINE",
                f"❌ Error while returning to Mine Tapper: "
                f"{type(e).__name__}: {e}"
            )
            return False

    try:
        current_package = driver.current_package

        if current_package == APP_PACKAGE:
            logger(
                "MINE",
                "✅ Mine Tapper app restored successfully."
            )
            return True

        logger(
            "MINE",
            f"❌ Could not return to Mine Tapper. "
            f"Current package: {current_package}"
        )

    except Exception as e:
        logger(
            "MINE",
            f"❌ Could not verify current package: "
            f"{type(e).__name__}: {e}"
        )

    return False


def close_ad_if_present(driver, next_step_xpath=None, timeout=60, max_closes=10, pre_wait=5, scan_interval=1):
    logger("MINE", "🔍 Checking for ads (SAFE MODE)")

    if pre_wait:
        logger("MINE", f"Waiting {pre_wait}s before scanning...")
        time.sleep(pre_wait)

    start_time = time.time()
    deadline = start_time + timeout
    close_count = 0
    last_next_step_check = start_time

    while time.time() < deadline and close_count < max_closes:
        try:
            driver.current_activity
            # ---------------------------------------------------------
            # CHECK IF AD OPENED CHROME
            # ---------------------------------------------------------
            if not return_to_app_from_chrome(driver):
                logger(
                    "MINE",
                    "⚠️ Could not restore Mine Tapper app. "
                    "Continuing ad check..."
                )

        except Exception as e:
            logger("MINE", f"❌ Appium session is no longer available: {type(e).__name__}: {e}")
            # The flow cannot be confirmed as complete if the Appium session
            # disappears, so do not add it to the session count.
            return False

        try:
            driver.implicitly_wait(0)
        except Exception:
            pass


        # STEP 1
        # Check if rewarded ad is still running
        progress = driver.find_elements(AppiumBy.XPATH, PROGRESS_BAR)
        reward_granted = driver.find_elements(AppiumBy.XPATH, REWARD_GRANTED)

        # Wait only while reward is not yet granted
        if progress and not reward_granted:
            print("🎬 Rewarded ad detected.")
            wait_for_progress_bar_to_disappear(driver)

            
        clicked = click_first_visible(
            driver,
            AD_CLOSE_UNION,
            "Ad close button"
        )

        if clicked:
            close_count += 1
            logger("MINE", f"✅ Ad closed ({close_count}/{max_closes})")
            time.sleep(2)
            handle_ad_choice(driver)
            time.sleep(2)

            # Re-check next-step element immediately after closing an ad
            if next_step_xpath:
                logger("MINE", "🔎 Checking next-step element after ad close...")
                next_step_visible = False
                try:
                    elements = driver.find_elements(By.XPATH, next_step_xpath)
                    for el in elements:
                        if el.is_displayed():
                            next_step_visible = True
                            break
                except Exception:
                    next_step_visible = False

                if next_step_visible:
                    logger("MINE", "✅ Next-step element detected.")
                    ad_still_present = click_first_visible(driver, AD_CLOSE_UNION, "Ad close button")
                    if not ad_still_present:
                        logger("MINE", "✅ Next-step element visible and no ad present. Ad check completed.")
                        return record_completed_ad_flow()
            continue

        now = time.time()
        if next_step_xpath and (now - last_next_step_check >= 15):
            last_next_step_check = now
            logger("MINE", "🔎 Checking next-step element...")

            next_step_visible = False
            try:
                elements = driver.find_elements(By.XPATH, next_step_xpath)
                for el in elements:
                    if el.is_displayed():
                        next_step_visible = True
                        break
            except Exception:
                next_step_visible = False

            if next_step_visible:
                logger("MINE", "✅ Next-step element detected.")
                ad_present_again = click_first_visible(
                    driver,
                    AD_CLOSE_UNION,
                    "Ad close button"
                )
                if ad_present_again:
                    logger("MINE", "⚠️ Ad close button still present. Closing ad first...")
                    close_count += 1
                    logger("MINE", f"✅ Ad closed ({close_count}/{max_closes})")
                    time.sleep(2)
                    handle_ad_choice(driver)
                    time.sleep(2)
                    continue
                else:
                    logger("MINE", "✅ Next-step element visible and no ad present. Ad check completed.")
                    return record_completed_ad_flow()
            else:
                logger("MINE", "⏳ Next-step element not visible yet. Continuing ad scan...")

        time.sleep(scan_interval)

    if close_count == 0:
        logger("MINE", "ℹ️ No ads detected.")
    else:
        logger("MINE", f"Finished. Closed {close_count} ads.")

    return close_count > 0


def click_random_upgrades_until_zero(driver):
    logger("MINE", "🔄 Starting random Upgrade clicks...")

    remaining_upgrades = UPGRADE_BUTTONS.copy()
    click_count = 0

    while remaining_upgrades:
        available_upgrades = []

        for index, xpath in enumerate(remaining_upgrades, start=1):
            try:
                elements = driver.find_elements(By.XPATH, xpath)
                for element in elements:
                    if element.is_displayed() and element.is_enabled():
                        available_upgrades.append((xpath, element))
                        break
            except Exception:
                continue

        if not available_upgrades:
            logger("MINE", "ℹ️ No remaining Upgrade buttons are available.")
            break

        xpath, element = random.choice(available_upgrades)
        upgrade_number = UPGRADE_BUTTONS.index(xpath) + 1

        try:
            element.click()
            click_count += 1
            logger("MINE", f"⬆️ Random Upgrade clicked: #{upgrade_number} ({click_count})")
            remaining_upgrades.remove(xpath)
            logger("MINE", f"📋 Remaining Upgrade options: {len(remaining_upgrades)}")

            time.sleep(1)

            while True:
                watch_ads_available = False
                try:
                    elements = driver.find_elements(By.XPATH, WATCH_ADS_BUTTON)
                    for watch_button in elements:
                        if watch_button.is_displayed() and watch_button.is_enabled():
                            watch_ads_available = True
                            break
                except Exception:
                    watch_ads_available = False

                if not watch_ads_available:
                    logger("MINE", "ℹ️ Watch Ads button not available.")
                    break

                logger("MINE", "▶️ Watch Ads button found. Clicking...")

                if click_button(driver, WATCH_ADS_BUTTON, "Watch Ads button"):
                    time.sleep(2)
                    close_ad_if_present(driver, next_step_xpath=WATCH_ADS_BUTTON)
                    time.sleep(2)
                    logger("MINE", "🔍 Checking Watch Ads button again...")
                else:
                    logger("MINE", "⚠️ Failed to click Watch Ads.")
                    break

            logger("MINE", "⬅️ Watch Ads no longer available. Clicking Back Arrow.")
            click_button(driver, BACK_ARROW, "Back Arrow")
            time.sleep(3)

        except Exception as e:
            logger("MINE", f"⚠️ Failed to click Upgrade #{upgrade_number}: {type(e).__name__}: {e}")
            time.sleep(0.5)

    if not remaining_upgrades:
        logger("MINE", f"✅ All 3 Upgrade options have been used once. Total upgrades clicked: {click_count}")
    else:
        logger("MINE", f"⚠️ Upgrade flow stopped. {len(remaining_upgrades)} option(s) remaining.")

    return click_count


def scroll_until_visible(driver, xpath, direction="up", max_swipes=10, duration=500):
    for attempt in range(max_swipes):
        elements = driver.find_elements(By.XPATH, xpath)
        if elements and elements[0].is_displayed():
            logger("MINE", f"Element visible after {attempt} swipe(s): {xpath}")
            return True

        size = driver.get_window_size()
        x = size["width"] // 2
        height = size["height"]

        if direction == "up":
            start_y, end_y = int(height * 0.75), int(height * 0.25)
        else:
            start_y, end_y = int(height * 0.25), int(height * 0.75)

        swipe(driver, x, start_y, x, end_y, duration=duration)
        time.sleep(1)

    logger("MINE", f"Element not visible after {max_swipes} swipes: {xpath}")
    return False


def click_done(
    driver,
    xpath=DONE_BUTTON,
    timeout=20
):
    try:
        # ---------------------------------------------------------
        # 1. Wait until the Done button/element is present
        # ---------------------------------------------------------
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located(
                (By.XPATH, xpath)
            )
        )

        logger(
            "MINE",
            "✅ Done button detected."
        )

        # ---------------------------------------------------------
        # 2. Get current device screen size
        # ---------------------------------------------------------
        size = driver.get_window_size()

        screen_width = size["width"]
        screen_height = size["height"]

        logger(
            "MINE",
            f"📱 Screen size: "
            f"{screen_width}x{screen_height}"
        )

        # ---------------------------------------------------------
        # 3. Reference device
        #
        # Reference screen:
        #     1080 x 2400
        #
        # Correct Done coordinate:
        #     x = 530
        #     y = 1469
        # ---------------------------------------------------------
        REFERENCE_WIDTH = 1080
        REFERENCE_HEIGHT = 2400

        REFERENCE_DONE_X = 530
        REFERENCE_DONE_Y = 1469

        # ---------------------------------------------------------
        # 4. Convert reference coordinates to ratios
        # ---------------------------------------------------------
        x_ratio = REFERENCE_DONE_X / REFERENCE_WIDTH
        y_ratio = REFERENCE_DONE_Y / REFERENCE_HEIGHT

        # ---------------------------------------------------------
        # 5. Calculate coordinates for current device
        # ---------------------------------------------------------
        x = int(screen_width * x_ratio)
        y = int(screen_height * y_ratio)

        logger(
            "MINE",
            f"🎯 Done dynamic position: "
            f"x={x}, y={y}"
        )

        # ---------------------------------------------------------
        # 6. Tap Done
        # ---------------------------------------------------------
        driver.execute_script(
            "mobile: clickGesture",
            {
                "x": x,
                "y": y
            }
        )

        logger(
            "MINE",
            f"👆 Done tap sent to ({x}, {y})"
        )

        time.sleep(2)

        # ---------------------------------------------------------
        # 7. Verify Done element is no longer visible
        # ---------------------------------------------------------
        done_elements = driver.find_elements(
            By.XPATH,
            xpath
        )

        still_visible = False

        for element in done_elements:
            try:
                if element.is_displayed():
                    still_visible = True
                    break
            except Exception:
                continue

        if still_visible:
            logger(
                "MINE",
                "⚠️ Done button is still visible "
                "after the tap."
            )
            return False

        # ---------------------------------------------------------
        # 8. Success
        # ---------------------------------------------------------
        logger(
            "MINE",
            "✅ Done button successfully clicked."
        )

        return True

    except TimeoutException:
        logger(
            "MINE",
            "❌ Done button was not found "
            f"within {timeout} seconds."
        )
        return False

    except Exception as e:
        logger(
            "MINE",
            f"❌ Done click failed: "
            f"{type(e).__name__}: {e}"
        )
        return False


def click_claim_reward(
    driver,
    xpath=CLAIM_REWARD_BUTTON,
    timeout=20
):
    try:
        # ---------------------------------------------------------
        # 1. Wait until the Claim Reward popup is present
        # ---------------------------------------------------------
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located(
                (By.XPATH, xpath)
            )
        )

        logger(
            "MINE",
            "🎁 Claim Reward popup detected."
        )

        # ---------------------------------------------------------
        # 2. Get the current device screen size
        # ---------------------------------------------------------
        size = driver.get_window_size()

        screen_width = size["width"]
        screen_height = size["height"]

        logger(
            "MINE",
            f"📱 Screen size: "
            f"{screen_width}x{screen_height}"
        )

        # ---------------------------------------------------------
        # 3. Reference device
        #
        # Reference screen:
        #     1080 x 2400
        #
        # Correct Claim Reward coordinate:
        #     x = 510
        #     y = 1551
        # ---------------------------------------------------------
        REFERENCE_WIDTH = 1080
        REFERENCE_HEIGHT = 2400

        REFERENCE_CLAIM_X = 510
        REFERENCE_CLAIM_Y = 1551

        # ---------------------------------------------------------
        # 4. Convert reference coordinates to ratios
        # ---------------------------------------------------------
        x_ratio = REFERENCE_CLAIM_X / REFERENCE_WIDTH
        y_ratio = REFERENCE_CLAIM_Y / REFERENCE_HEIGHT

        # ---------------------------------------------------------
        # 5. Calculate coordinates for current device
        # ---------------------------------------------------------
        x = int(screen_width * x_ratio)
        y = int(screen_height * y_ratio)

        logger(
            "MINE",
            f"🎯 Claim Reward dynamic position: "
            f"x={x}, y={y}"
        )

        # ---------------------------------------------------------
        # 6. Tap the calculated position
        # ---------------------------------------------------------
        driver.execute_script(
            "mobile: clickGesture",
            {
                "x": x,
                "y": y
            }
        )

        logger(
            "MINE",
            f"👆 Claim Reward tap sent to "
            f"({x}, {y})"
        )

        # Give the UI time to react
        time.sleep(2)

        # ---------------------------------------------------------
        # 7. Verify whether Claim Reward is still visible
        # ---------------------------------------------------------
        claim_elements = driver.find_elements(
            By.XPATH,
            xpath
        )

        still_visible = False

        for element in claim_elements:
            try:
                if element.is_displayed():
                    still_visible = True
                    break
            except Exception:
                continue

        if still_visible:
            logger(
                "MINE",
                "⚠️ Claim Reward is still visible "
                "after the tap."
            )
            return False

        # ---------------------------------------------------------
        # 8. Success
        # ---------------------------------------------------------
        logger(
            "MINE",
            "✅ Claim Reward successfully clicked."
        )

        return True

    except TimeoutException:
        logger(
            "MINE",
            "❌ Claim Reward popup was not found "
            f"within {timeout} seconds."
        )
        return False

    except Exception as e:
        logger(
            "MINE",
            f"❌ Claim Reward click failed: "
            f"{type(e).__name__}: {e}"
        )
        return False


def play_all_games(
    driver,
    game_buttons=PLAY_GAME_BUTTONS,
    start_xpath=START_GAME_BUTTON,
    claim_xpath=CLAIM_REWARD_BUTTON,
    back_xpath=BACK_ARROW,
    done_xpath=DONE_BUTTON,
    wait_after_start=30,
):
    remaining = list(game_buttons)

    while remaining:
        choice = remaining.pop(random.randrange(len(remaining)))

        logger(
            "MINE",
            f"Playing: {choice['name']} "
            f"({len(remaining)} remaining after this)"
        )

        try:
            if not click_if_available(
                driver,
                choice["xpath"],
                choice["name"]
            ):
                continue

            time.sleep(2)

            if not click_button(
                driver,
                start_xpath,
                "Start button"
            ):
                continue

            time.sleep(wait_after_start)

            # Dynamically locate popup and calculate
            # Claim Reward coordinates
            if not click_claim_reward(driver, claim_xpath):
                logger(
                    "MINE",
                    "⚠️ Claim Reward could not be clicked."
                )
                continue

            time.sleep(3)

            close_ad_if_present(
                driver,
                next_step_xpath=done_xpath
            )

            time.sleep(2)

            if not click_done(driver):
                logger("MINE", "⚠️ Done button could not be clicked.")

        except Exception as e:
            logger(
                "MINE",
                f"{choice['name']} path not found: {e}"
            )
            continue

    click_button(driver, back_xpath, "Back arrow")


def click_bottom_nav(driver, button):
    try:
        size = driver.get_window_size()

        screen_width = size["width"]
        screen_height = size["height"]

        x = int(screen_width * button["x_ratio"])
        y = int(screen_height * button["y_ratio"])

        logger(
            "MINE",
            f"🎯 {button['name']} dynamic position: "
            f"x={x}, y={y} "
            f"(screen={screen_width}x{screen_height})"
        )

        driver.execute_script(
            "mobile: clickGesture",
            {
                "x": x,
                "y": y,
            }
        )

        logger(
            "MINE",
            f"✅ {button['name']} tapped at ({x}, {y})"
        )

        time.sleep(2)

        return True

    except Exception as e:
        logger(
            "MINE",
            f"❌ Failed to tap {button['name']}: "
            f"{type(e).__name__}: {e}"
        )
        return False
    

def random_navigation_with_ad_checks(driver, rounds=2):

    logger("MINE", "🎲 Starting random navigation flow...")

    for round_number in range(1, rounds + 1):

        logger(
            "MINE",
            f"🎲 Random navigation round {round_number}/{rounds}"
        )

        # Select 3 different buttons
        random_buttons = random.sample(RANDOM_NAV_BUTTONS, 3)

        successful_clicks = 0

        for button in random_buttons:

            logger(
                "MINE",
                f"🎯 Random navigation click "
                f"{successful_clicks + 1}/3: {button['name']}"
            )

            if click_bottom_nav(driver, button):
                successful_clicks += 1
            else:
                logger(
                    "MINE",
                    f"⚠️ Could not click {button['name']}"
                )

            time.sleep(2)

        # Check ads after 3 successful taps
        if successful_clicks == 3:

            logger(
                "MINE",
                f"🔍 3 successful navigation taps completed "
                f"(round {round_number}/{rounds}). Checking ads..."
            )

            close_ad_if_present(
                driver,
                timeout=60,
                max_closes=10,
                pre_wait=5,
                scan_interval=1,
            )

            time.sleep(3)

        else:

            logger(
                "MINE",
                f"⚠️ Only {successful_clicks}/3 navigation taps "
                f"succeeded. Skipping ad check."
            )

    logger(
        "MINE",
        "✅ Random navigation + ad-check flow completed."
    )


def force_close_app(driver):
    try:
        driver.terminate_app(APP_PACKAGE)
        logger("MINE", f"Force-stopped {APP_PACKAGE}")
    except Exception as e:
        logger("MINE", f"Could not force-stop app ({e}); continuing")
    time.sleep(3)


def run_tapper_session(driver):
    """One complete pass over the Mine Tapper flow."""
    driver.activate_app(APP_PACKAGE)
    time.sleep(10)

    milestone("slide to start")
    if slide_to_start(driver):
        logger("MINE", "Slide to Start completed successfully!")
        time.sleep(5)
        close_ad_if_present(driver, next_step_xpath=NEXT_BUTTON)
    else:
        logger("MINE", "Slide to Start failed!")
        raise Exception("Slide to Start failed")

    milestone("onboarding steps")
    for i in range(3):
        time.sleep(3)
        if click_button(driver, NEXT_BUTTON, "next button click"):
            time.sleep(5)
            next_elem = NEXT_BUTTON if i < 2 else START_SESSION
            close_ad_if_present(driver, next_step_xpath=next_elem)

    if is_button_available(driver, START_SESSION, "start session"):
        milestone("mining session")
        start_session_clicked = click_start_session(driver)
        time.sleep(5)

        if start_session_clicked:
            close_ad_if_present(driver, next_step_xpath=BOOST_BUTTON)
            time.sleep(5)

            if click_button(driver, BOOST_BUTTON, "Boost button"):
                milestone("boost upgrades")
                time.sleep(3)
                click_random_upgrades_until_zero(driver)
                time.sleep(3)
                close_ad_if_present(driver, next_step_xpath=HOME_BUTTON)
                time.sleep(3)
                click_button(driver, HOME_BUTTON, "Home button click")
                time.sleep(3)

    if scroll_until_visible(driver, PLAY_GAMES_BANNER, direction="up", max_swipes=5):
        if click_button(driver, PLAY_GAMES_BANNER, "Play games & earn coins banner"):
            milestone("play games")
            time.sleep(3)
            play_all_games(driver)
            time.sleep(3)
            # Make sure we are back on Home
        # Make sure we are back on Home
        logger("MINE", "🏠 Returning to Home after Play Games flow...")

        home_button = next(
            button for button in RANDOM_NAV_BUTTONS
            if button["name"] == "Home"
        )

        click_bottom_nav(driver, home_button)

        time.sleep(3)

        # ---------------------------------------------------------
        # Random navigation:
        # 3 clicks -> check ads
        # 3 more clicks -> check ads
        # ---------------------------------------------------------
        random_navigation_with_ad_checks(
            driver,
            rounds=2
        )

        time.sleep(3)

    force_close_app(driver)


def _env_int(name, default):
    try:
        return max(1, int(os.getenv(name, str(default))))
    except (TypeError, ValueError):
        return default


MAX_ATTEMPTS = _env_int("TAPPER_MAX_ATTEMPTS", 3)


def _report_failure(reason):
    reporter = globals().get("report_result")
    if callable(reporter):
        try:
            reporter(False, reason)
        except Exception:
            pass


# ── Module Level Execution (Wrapper Entry) ──────────────────────────────────
driver = get_driver()

last_error = None
for attempt in range(1, MAX_ATTEMPTS + 1):
    # Each retry is a new session, so it starts with a clean ad count.
    reset_session_ads_count()
    logger("MINE", f"Session {attempt}: session_ads_count reset to 0")

    try:
        logger("MINE", f"Attempt {attempt}/{MAX_ATTEMPTS} — running Mine Tapper flow from beginning")
        run_tapper_session(driver)
        logger("MINE", f"Session {attempt} total fully handled ads: {get_session_ads_count()}")
        logger("MINE", f"Mine Tapper flow completed successfully on attempt {attempt}")
        last_error = None
        break
    except Exception as e:
        last_error = e
        summary = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
        logger("MINE", f"Session {attempt} total fully handled ads: {get_session_ads_count()}")
        logger("MINE", f"Attempt {attempt}/{MAX_ATTEMPTS} failed: {summary}")

        if attempt < MAX_ATTEMPTS:
            logger("MINE", "Closing app completely before restarting the flow")
            force_close_app(driver)
        else:
            logger("MINE", f"All {MAX_ATTEMPTS} attempts failed; giving up")
    finally:
        # The total has already been printed above; clear it before this
        # session/loop ends so the next one always starts at zero.
        reset_session_ads_count()
        logger("MINE", f"Session {attempt} completed: session_ads_count reset to 0")

if last_error is not None:
    _report_failure(f"all {MAX_ATTEMPTS} attempts failed: "
                    f"{str(last_error).strip().splitlines()[0] if str(last_error).strip() else type(last_error).__name__}")
    raise last_error
