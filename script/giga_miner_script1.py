#  formated script 

"""Giga BTC cloud miner — mining, boosts, mini-games and Fortune Spins.

Platform script: the execution wrapper supplies `get_driver()` and the
DEVICE_ID / port environment.

A straight port of the standalone runner — same steps, same order, same waits,
same helpers. Only the scaffolding the platform owns was removed, because
keeping it would actively break the run:

* `create_driver` / `start_appium_servers` / `get_device_configs` — the
  platform allocates the ports, boots Appium and hands over a live driver.
  Creating a second one here would fight the port manager for the device.
* `ThreadPoolExecutor` over device configs — the session manager already runs
  one execution per device in parallel, each with its own driver. Fanning out
  here would put two drivers on one phone.
* `while True` session loop — one execution is ONE session; looping is the
  session's job (loop mode / interval). An endless loop here never reports a
  result and cannot be stopped from the UI.
* `if __name__ == "__main__"` — the wrapper executes this file's body directly.
* `configure_device_logging` / `clear_device_logging` / LOGS_DIRECTORY — the
  platform already captures stdout into
  logs/scripts/<script>/<device>/<token>.log.
"""

from builtins import print as console_print
from datetime import datetime
import os
import random
import sys
import time
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.common.by import By


APP_PACKAGE = "com.giga.btccloud.cryptominer"
APP_ACTIVITY = "com.giga.btccloud.cryptominer.MainActivity"

# DEVICE_ID is injected by the execution wrapper; fall back to the env var so
# the script is still runnable outside the platform.
try:
    DEVICE_ID  # type: ignore  # provided by the wrapper
except NameError:
    DEVICE_ID = os.getenv("DEVICE_ID", "device")

# The one line format shared by every script writing into an execution log:
#     [2026-08-03 12:05:45] [INFO] [GIGA] Start Mining button tapped
# The device is not repeated per line — an execution log already belongs to one
# device and lives in a per-device directory.
LOG_STAGE = "GIGA"


def log(message, level="INFO"):
    """Write one formatted line into this execution's log."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    console_print(f"[{timestamp}] [{level}] [{LOG_STAGE}] {message}", flush=True)


def print(*args, **kwargs):
    """Shim so the script's existing print() calls get the shared format.

    Kept rather than rewriting every call site. Output routed to a file other
    than stdout is passed straight through untouched.
    """
    output_file = kwargs.get("file")
    if output_file not in (None, sys.stdout):
        console_print(*args, **kwargs)
        return
    log(kwargs.get("sep", " ").join(str(arg) for arg in args))


#xpaths
SLIDE_TO_START = '//android.widget.ImageView[@content-desc="Slide to Start"]'
START_MINING_BUTTON = '//android.view.View[@content-desc="Start Mining"]'
ONBOARDING_NEXT_BUTTON = '//android.widget.FrameLayout[@resource-id="android:id/content"]/android.widget.FrameLayout/android.view.View/android.view.View/android.view.View/android.widget.ImageView[3]'

AD_CLOSE_BUTTON = [
    '//android.widget.TextView[@text="Close"]',
    '//android.widget.ImageButton[@content-desc="Fullscreen ad close button"]',
    '//android.widget.Button[@content-desc="Close"]',
    '//android.view.View[@content-desc="Close"]',
    '//android.widget.TextView[@resource-id="dismiss-button"]',
    '//android.widget.TextView[@text="Close and continue to app"]',
    '//android.view.View[@resource-id="dismiss-button"]',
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
    # NOTE: these two were missing the comma between them, so Python silently
    # concatenated them into ONE selector — "…/Button//…TextView[close-button-icon]",
    # which is valid XPath but means "a close-button-icon INSIDE that WebView
    # button". Both intended selectors were therefore dead.
    '//android.widget.RelativeLayout/android.widget.FrameLayout/android.webkit.WebView/android.webkit.WebView/android.view.View[2]/android.view.View[2]/android.widget.Button',
    '//android.widget.TextView[@resource-id="close-button-icon"]',
]

CHOICE_SELECTORS = [
    '//android.widget.TextView[@text="Skip"]',
    '//android.widget.TextView[@text="Resume"]',
    '//android.widget.TextView[@text="RESUME VIDEO"]',
    '//android.widget.TextView[@text="CLOSE VIDEO"]',
]

BOOST_BUTTON = '//android.widget.ImageView[@content-desc="Boost"]'
SPEED_BOOST_BUTTON = '//android.view.View[@content-desc="Speed Boost"]'
TIME_BOOST_BUTTON = '//android.view.View[@content-desc="Time Boost"]'
WATCH_ADS_BUTTON = '//android.view.View[@content-desc="Watch Ads"]'
BACK_ARROW = '//android.widget.FrameLayout[@resource-id="android:id/content"]/android.widget.FrameLayout/android.view.View/android.view.View/android.view.View/android.view.View[1]/android.view.View[1]'

RANDOM_MENU_BUTTONS = [
    {"xpath": '//android.widget.ImageView[@content-desc="Payments"]', "name": "Payments menu"},
    {"xpath": '//android.widget.ImageView[@content-desc="Account"]', "name": "Account menu"},
]

MINING_BUTTON = '//android.widget.ImageView[@content-desc="Mining"]'
PLAY_GAMES_BANNER = '//android.widget.ImageView[contains(@content-desc,"Play games & earn coins")]'
START_GAME_BUTTON = '//android.view.View[@content-desc="Start"]'
MISSION_COMPLETE_CLAIM = '//android.widget.ImageView[contains(@content-desc,"Mission Complete")]'
ACCOUNT_BUTTON = '//android.widget.ImageView[@content-desc="Account"]'
FORTUNE_GAMES_BUTTON = '//android.widget.ImageView[@content-desc="Fortune Games"]'
SPIN_NOW_BUTTON = '//android.view.View[@content-desc="Spin Now!"]'
CLAIM_REWARD_BUTTON = '//android.view.View[@content-desc="Claim Reward"]'
TRY_AGAIN_BUTTON = '//android.view.View[@content-desc="Try Again"]'
PROGRESS_BAR = '//android.widget.TextView[@resource-id="mys-progress-bar"]'
REWARD_GRANTED = '//android.widget.TextView[@text="Reward granted"]'

PLAY_GAME_BUTTONS = [
    # Inspector exposes these descriptions with newlines and can append a
    # cooldown timer. Match the stable game name instead of exact text.
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Running Ninja")]', "name": "running ninja"},
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Go Panda")]', "name": "go panda"},
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Slope Run")]', "name": "Slope Run game"},
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Archer Hero")]', "name": "Archer Hero game"},
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Multitrack Drifting")]', "name": "Multitrack Drifting game"},
]


def start_app(driver, app_package):
    driver.activate_app(app_package)


def close_driver(driver):
    """Close a session safely even after UiAutomator2 has stopped."""
    if not driver:
        return
    try:
        driver.quit()
    except Exception as e:
        print(f"Appium session was already unavailable while closing: {e}")


def refresh_automation_session(driver):
    """Reconnect UiAutomator2 without resetting the app or app data.

    The device/port arguments are gone because the platform owns them: the
    wrapper's get_driver() already knows this device's udid and ports. Clearing
    the wrapper's memoised instance first is what makes it build a NEW session
    rather than hand back the one just closed.
    """
    close_driver(driver)
    globals()["_driver_instance"] = None   # force the wrapper to rebuild
    refreshed_driver = get_driver()  # noqa: F821 — provided by the wrapper
    start_app(refreshed_driver, APP_PACKAGE)
    time.sleep(3)
    print("UiAutomator2 session refreshed.")
    return refreshed_driver


def swipe(driver, start_x, start_y, end_x, end_y, duration=1000):
    """
    Perform a swipe gesture between two screen coordinates.

    This is the low-level swipe function used by all scroll/navigation
    operations. It simulates a finger drag from the start coordinates to
    the end coordinates.

    Args:
        driver (webdriver.Remote): Appium driver instance
        start_x (int): Starting X coordinate (horizontal position)
        start_y (int): Starting Y coordinate (vertical position)
        end_x (int): Ending X coordinate
        end_y (int): Ending Y coordinate
        duration (int): Duration of the swipe in milliseconds. Default: 1000

    Returns:
        bool: True if swipe was successful, False otherwise
    """
    try:
        driver.swipe(start_x, start_y, end_x, end_y, duration)
        return True
    except Exception as e:
        print(f"Error during swipe:")
        return False


def swipe_left(driver, duration=500):
    """
    Swipe from right to left across the middle of the screen.

    Use this to navigate to the "next" page/screen in the app (e.g. after
    an ad closes and you want to move the app forward).

    Returns:
        bool: True if swipe was successful, False otherwise
    """
    try:
        size = driver.get_window_size()
        width = size["width"]
        height = size["height"]

        start_x = int(width * 0.85)
        end_x = int(width * 0.15)
        y = height // 2

        return swipe(driver, start_x, y, end_x, y, duration=duration)
    except Exception as e:
        print(f"Error swiping left:")
        return False


def swipe_right(driver, duration=500):
    """
    Swipe from left to right across the middle of the screen.

    Use this to navigate to the "previous" page/screen in the app.

    Returns:
        bool: True if swipe was successful, False otherwise
    """
    try:
        size = driver.get_window_size()
        width = size["width"]
        height = size["height"]

        start_x = int(width * 0.15)
        end_x = int(width * 0.85)
        y = height // 2

        return swipe(driver, start_x, y, end_x, y, duration=duration)
    except Exception as e:
        print(f"Error swiping right: ")
        return False


def scroll_until_visible(driver, xpath, direction="up", max_swipes=10, duration=500):
    """
    Repeatedly swipe until the element at `xpath` is visible on screen, or
    `max_swipes` attempts are exhausted.

    Args:
        driver (webdriver.Remote): Appium driver instance
        xpath (str): XPath of the element to reveal
        direction (str): "up" reveals content below (swipes bottom-to-top),
            "down" reveals content above (swipes top-to-bottom)
        max_swipes (int): Maximum number of swipe attempts
        duration (int): Duration of each swipe in milliseconds

    Returns:
        bool: True if the element became visible, False otherwise
    """
    for attempt in range(max_swipes):
        elements = driver.find_elements(By.XPATH, xpath)
        if elements and elements[0].is_displayed():
            print(f"Element visible after {attempt} swipe(s): {xpath}")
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

    print(f"Element not visible after {max_swipes} swipes: {xpath}")
    return False


def slide_to_start(driver, device, xpath=SLIDE_TO_START):
    """
    Slide the unlock button from left to right to start mining.

    Locates the slider element, calculates its position and size, and
    performs a swipe gesture from left to right to unlock and start mining.

    Returns:
        bool: True if slider was found and slide action completed, False otherwise
    """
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
        # The cause was previously dropped, leaving "Error sliding to start on
        # device X:" with nothing after it — unusable when this is the step that
        # decides whether the whole flow restarts.
        print(f"Error sliding to start on device {device}: {type(e).__name__}: {e}")
        return False


def tap_gesture(driver, x, y, name="element"):
    """
    Tap at explicit screen coordinates via Appium's "mobile: clickGesture".

    Pass a human-readable `name` for logging. Use this (instead of
    click_button) when a target must be tapped at a computed/offset point
    rather than a plain element click - e.g. dynamically positioned
    buttons found via find_elements/rect math.

    Returns:
        bool: True if the tap was issued successfully, False otherwise
    """
    try:
        driver.execute_script("mobile: clickGesture", {"x": x, "y": y})
        print(f"{name} tapped at ({x}, {y}).")
        return True
    except Exception as e:
        print(f"Error tapping {name}: ")
        return False


def click_button(driver, xpath, name, timeout=20):
    """
    Wait for a button to become clickable, click it, and log the result.

    This is the single reusable click function for every plain button in
    the app: pass the button's xpath and a human-readable name, and it
    handles waiting, clicking, and consistent success/failure logging so
    callers never repeat that boilerplate per button.

    Args:
        driver (webdriver.Remote): Appium driver instance
        xpath (str): XPath of the button to click
        name (str): Human-readable button name, used in log messages
        timeout (int): Seconds to wait for the button to be clickable

    Returns:
        bool: True if the button was clicked, False otherwise
    """

    try:
        button = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.XPATH, xpath))
        )

        button.click()
        print(f"{name} clicked.")
        return True

    except Exception as e:
        print(f"Failed to click {name}:")
        return False


def click_if_available(driver, xpath, name):
    """Click a visible target; do not wait when a game/boost is unavailable."""
    try:
        for element in driver.find_elements(By.XPATH, xpath):
            if element.is_displayed() and element.is_enabled():
                element.click()
                print(f"{name} clicked.")
                return True
    except Exception as e:
        print(f"Could not check {name}: ")
        return False

    print(f"{name} is unavailable or on cooldown. Skipping.")
    return False


def is_button_available(driver, xpath, name):
    """Check whether a visible, enabled button is present without clicking it."""
    try:
        for element in driver.find_elements(By.XPATH, xpath):
            if element.is_displayed() and element.is_enabled():
                print(f"{name} is available. Running the mining flow.")
                return True
    except Exception as e:
        print(f"Could not check {name}:")
        return False

    print(f"{name} is not available. Skipping mining and going directly to Fortune Spins.")
    return False


def click_within_element(driver, xpath, x_ratio, y_ratio, name, timeout=20):
    """
    Wait for an element to be present, then tap a point inside its
    bounding box at (x_ratio, y_ratio) of its width/height instead of
    its center.

    Use this when an element's xpath refers to an entire container
    (banner, card, ...) but the actual tappable control (e.g. a CLAIM
    button drawn inside a larger image) sits at a specific spot within
    it rather than at the container's center.

    Args:
        driver (webdriver.Remote): Appium driver instance
        xpath (str): XPath of the container element
        x_ratio (float): Horizontal tap position within the element, 0-1
        y_ratio (float): Vertical tap position within the element, 0-1
        name (str): Human-readable name, used in log messages
        timeout (int): Seconds to wait for the element to be present

    Returns:
        bool: True if the tap was issued, False otherwise
    """
    try:
        element = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.XPATH, xpath))
        )

        rect = element.rect
        x = rect["x"] + rect["width"] * x_ratio
        y = rect["y"] + rect["height"] * y_ratio

        return tap_gesture(driver, x, y, name=name)

    except Exception as e:
        print(f"Error locating {name}: ")
        return False


def click_onboarding_next(driver, xpath=ONBOARDING_NEXT_BUTTON, count=3):
    for i in range(count):
        try:
            button = WebDriverWait(driver, 20).until(
                EC.presence_of_element_located(
                    (AppiumBy.XPATH, xpath)
                )
            )

            rect = button.rect
            x = rect["x"] + rect["width"] // 2
            y = rect["y"] + rect["height"] // 2

            tap_gesture(driver, x, y, name=f"Onboarding next button ({i + 1}/{count})")

            time.sleep(2)

        except Exception as e:
            print(f"Onboarding button not found on click {i + 1}: ")
            break


def click_start_mining(driver, xpath=START_MINING_BUTTON, name="Start Mining button"):
    play_button = driver.find_elements(AppiumBy.XPATH, xpath)

    if not play_button:
        print(f"{name} not found. Skipping.")
        return False

    rect = play_button[0].rect

    # Play icon sits near the right edge of this element, not its center.
    x = rect["x"] + rect["width"] * 0.88
    y = rect["y"] + rect["height"] // 2

    return tap_gesture(driver, x, y, name=name)


AD_CLOSE_UNION = " | ".join(AD_CLOSE_BUTTON)
CHOICE_UNION = " | ".join(CHOICE_SELECTORS)


def click_first_visible(driver, union_xpath, name):
    """Click the first visible, enabled match of a union xpath. One UIA2 call.

    No per-selector waiting: an ad close button is either on screen now or it
    is not, and the caller polls. Waiting 20s on a selector that will never
    match is what made the scan take minutes.
    """
    try:
        elements = driver.find_elements(By.XPATH, union_xpath)
    except Exception as e:
        print(f"Could not scan for {name}: {type(e).__name__}: {e}")
        return False

    for element in elements:
        try:
            if element.is_displayed() and element.is_enabled():
                element.click()
                print(f"{name} clicked.")
                return True
        except Exception:
            continue          # element went stale or moved — try the next match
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
        print( "✅ Ad choice safely closed")
        time.sleep(3)
        return True

    return False

def close_ad_if_present(driver, timeout=90, max_closes=10, pre_wait=5, scan_interval=1):

    print("🔍 Checking for ads (SAFE MODE)")

    if pre_wait:
        print(f"Waiting {pre_wait}s before scanning...")
        time.sleep(pre_wait)

    start_time = time.time()
    deadline = start_time + timeout
    close_count = 0

    time.sleep(5)
    while time.time() < deadline and close_count < max_closes:

        # STEP 1
        # Check if rewarded ad is still running
        progress = driver.find_elements(AppiumBy.XPATH, PROGRESS_BAR)
        reward_granted = driver.find_elements(AppiumBy.XPATH, REWARD_GRANTED)

        # Wait only while reward is not yet granted
        if progress and not reward_granted:
            print("🎬 Rewarded ad detected.")
            wait_for_progress_bar_to_disappear(driver)

        time.sleep(5)
        # STEP 2
        # Search for Close button
        if click_first_visible(driver, AD_CLOSE_UNION, "Ad close button"):

            close_count += 1

            print(f"✅ Ad closed ({close_count}/{max_closes})")

            time.sleep(2)

            handle_ad_choice(driver)

            time.sleep(3)

            continue

        time.sleep(scan_interval)

    if close_count == 0:
        print("ℹ️ No ads detected.")

    print(f"Finished. Closed {close_count} ads.")

    return close_count > 0


def click_random_button(driver, buttons):
    """
    Pick one entry at random from a list of {"xpath": ..., "name": ...}
    dicts and click it via click_button.

    Reused wherever the script must choose one of several equivalent
    options (a menu item, a mini-game tile, ...) instead of a fixed one.
    """
    choice = random.choice(buttons)
    return click_button(driver, choice["xpath"], choice["name"])


def click_random_menu(driver, menu_buttons=RANDOM_MENU_BUTTONS):
    return click_random_button(driver, menu_buttons)


def play_all_games(
    driver,
    game_buttons=PLAY_GAME_BUTTONS,
    start_xpath=START_GAME_BUTTON,
    claim_xpath=MISSION_COMPLETE_CLAIM,
    back_xpath=BACK_ARROW,
    wait_after_start=30,
):
    """
    Play every mini-game in `game_buttons` once, in random order, then go back.

    Each round: pick one remaining game at random and drop it from the
    pool, open it, tap Start, wait `wait_after_start` seconds for it to
    finish, dismiss any ad, tap the CLAIM button on the "Mission Complete"
    banner, dismiss any ad that follows, then move to the next game.
    Repeats until every game has been played once.
    """
    remaining = list(game_buttons)

    while remaining:
        choice = remaining.pop(random.randrange(len(remaining)))
        print(f"Playing: {choice['name']} ({len(remaining)} remaining after this)")

        try :
            if not click_if_available(driver, choice["xpath"], choice["name"]):
                continue

            time.sleep(2)

            if not click_button(driver, start_xpath, "Start button"):
                continue

            time.sleep(wait_after_start)

            # close_ad_if_present(driver)

            # The CLAIM button sits near the right edge of the mission-complete
            # banner image, not at its center.
            click_within_element(
                driver, claim_xpath,
                x_ratio=0.83, y_ratio=0.5,
                name="Mission Complete CLAIM button",
            )

            close_ad_if_present(driver)
            time.sleep(2)

        except Exception as e :
            print(f"{choice['name']} path not found.")
            continue

    click_button(driver, back_xpath, "Back arrow")


def play_fortune_wheel(
    driver,
    account_xpath=ACCOUNT_BUTTON,
    fortune_games_xpath=FORTUNE_GAMES_BUTTON,
    spin_xpath=SPIN_NOW_BUTTON,
    claim_xpath=CLAIM_REWARD_BUTTON,
    try_again_xpath=TRY_AGAIN_BUTTON,
    max_spins=3,
):
    """
    Navigate to Account > Fortune Games and spin the wheel a random number
    of times (1 to `max_spins`), claiming the reward and dismissing any ad
    after each spin.

    Returns:
        webdriver.Remote: Active driver (possibly refreshed after a crash).
    """
    if not click_button(driver, account_xpath, "Account menu"):
        return driver
    time.sleep(3)

    if not click_button(driver, fortune_games_xpath, "Fortune Games"):
        return driver
    time.sleep(3)

    spins = random.randint(1, max_spins)
    print(f"Spinning Fortune Games {spins} time(s).")

    for i in range(spins):
        print(f"Spin {i + 1}/{spins}")

        if not click_button(driver, spin_xpath, "Spin Now! button"):
            driver = refresh_automation_session(driver)
            if not click_button(driver, spin_xpath, "Spin Now! button", timeout=8):
                print("Spin screen is no longer available; ending Fortune spins.")
                break

        # A losing spin shows Try Again instead of Claim Reward. Dismiss it
        # and return directly to the next Spin Now iteration.
        if click_if_available(driver, try_again_xpath, "Try Again button"):
            time.sleep(2)
            continue

        time.sleep(5)
        if not click_button(driver, claim_xpath, "Claim Reward button", timeout=8):
            print("Claim Reward could not be completed; ending Fortune spins.")
            break

        close_ad_if_present(driver)
        time.sleep(2)

    return driver


def terminate_app(driver, app_package):
    driver.terminate_app(app_package)


def run_test(driver):
    """One session — the body of the original per-device loop.

    Raises on failure instead of swallowing, so the attempt loop at the bottom
    can close the app and rerun the whole flow. Previously every error was
    caught here and the run ended quietly on whatever screen it had reached.
    """
    device = DEVICE_ID

    print(f"=== [{device}] Automation started ===")

    start_app(driver, APP_PACKAGE)
    time.sleep(12)

    if slide_to_start(driver, device):
        print("Slide to Start completed successfully!")
        time.sleep(5)
    else:
        # A hard precondition: without it the app never reaches the main
        # screen, so every later step would fail against the wrong view.
        # Restarting from a cold launch is the only thing that helps.
        raise RuntimeError("Slide to Start failed")

    click_onboarding_next(driver, count=3)
    driver = refresh_automation_session(driver)

    close_ad_if_present(driver)
    time.sleep(5)
    # Mining is optional. If its entry button is absent, do not spend time
    # on mining, boosts, ads, or games; continue directly to Fortune Spins.
    if is_button_available(driver, MINING_BUTTON, "Mining button"):
        start_mining_clicked = click_start_mining(driver)
        time.sleep(5)


        if start_mining_clicked:
            close_ad_if_present(driver)
            time.sleep(5)

            if click_button(driver, BOOST_BUTTON, "Boost button"):
                time.sleep(3)

                if click_button(driver, SPEED_BOOST_BUTTON, "Speed Boost button"):
                    click_button(driver, WATCH_ADS_BUTTON, "Watch Ads button")
                    close_ad_if_present(driver)
                    click_button(driver, WATCH_ADS_BUTTON, "Watch Ads button")
                    close_ad_if_present(driver)
                    click_button(driver, BACK_ARROW, "Back arrow")

                    # Redirect to the next app page after the reward is collected.
                    swipe_left(driver)
                    time.sleep(2)

                if click_if_available(driver, TIME_BOOST_BUTTON, "Time Boost button"):
                    click_button(driver, WATCH_ADS_BUTTON, "Watch Ads button")
                    close_ad_if_present(driver)
                    click_button(driver, WATCH_ADS_BUTTON, "Watch Ads button")
                    close_ad_if_present(driver)
                    click_button(driver, BACK_ARROW, "Back arrow")

                if click_button(driver, MINING_BUTTON, "Mining button"):
                    time.sleep(3)

            if scroll_until_visible(driver, PLAY_GAMES_BANNER, direction="up", max_swipes=5):
                if click_button(driver, PLAY_GAMES_BANNER, "Play games & earn coins banner"):
                    time.sleep(3)
                    play_all_games(driver)
                    time.sleep(3)

    driver = play_fortune_wheel(driver)

    terminate_app(driver, APP_PACKAGE)

    print(f"=== Session completed ===")


    return driver


def _env_int(name, default):
    """Defensive int env read — a bad value must not stop the run."""
    try:
        return max(1, int(os.getenv(name, str(default))))
    except (TypeError, ValueError):
        return default


# How many times the whole flow may run. Every attempt after the first begins
# with the app fully force-stopped, so it starts from a real cold launch rather
# than from whatever screen the previous attempt died on.
MAX_ATTEMPTS = _env_int("GIGA_MAX_ATTEMPTS", 3)


def force_close_app(driver):
    """Force-stop the app so the next launch starts from a clean first screen.

    This is the difference between a retry that works and one that repeats the
    same failure. `activate_app` only brings the EXISTING instance to the
    foreground — it keeps whatever screen, dialog or half-finished navigation
    the failed attempt left behind, so the retry re-runs against exactly the
    state that just broke. `terminate_app` is an `am force-stop`: the process
    dies and the next `activate_app` is a genuine cold start.
    """
    try:
        driver.terminate_app(APP_PACKAGE)
        print(f"Force-stopped {APP_PACKAGE}")
    except Exception as e:
        print(f"Could not force-stop the app ({type(e).__name__}: {e}); "
              "continuing to relaunch anyway")
    time.sleep(3)


def report_failure(reason):
    """Give the Master the verified reason, when running under the wrapper."""
    reporter = globals().get("report_result")
    if callable(reporter):
        try:
            reporter(False, reason)
        except Exception:
            pass


# ── Driver lifecycle (get_driver is injected by the execution wrapper) ────────
driver = get_driver()  # noqa: F821 — provided by the wrapper

last_error = None
for attempt in range(1, MAX_ATTEMPTS + 1):
    try:
        print(f"Attempt {attempt}/{MAX_ATTEMPTS} — running the flow from the beginning")
        driver = run_test(driver)
        print(f"Flow completed successfully on attempt {attempt}")
        last_error = None
        break
    except Exception as e:
        # Any error at all restarts the whole flow. A failed step usually means
        # the app is on an unexpected screen, and every later step in this
        # attempt would fail against it too.
        last_error = e
        summary = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
        print(f"Attempt {attempt}/{MAX_ATTEMPTS} failed: {type(e).__name__}: {summary}")

        # run_test may have swapped the session (refresh_automation_session), so
        # take the one the wrapper currently holds rather than the stale local.
        try:
            driver = get_driver()  # noqa: F821
        except Exception:
            pass

        if attempt < MAX_ATTEMPTS:
            print("Closing the app completely before restarting the flow")
            force_close_app(driver)
        else:
            print(f"All {MAX_ATTEMPTS} attempts failed; giving up")

if last_error is not None:
    _summary = (str(last_error).strip().splitlines()[0]
                if str(last_error).strip() else type(last_error).__name__)
    report_failure(f"all {MAX_ATTEMPTS} attempts failed: {_summary}")
    raise last_error
