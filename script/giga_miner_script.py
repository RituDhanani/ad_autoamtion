from builtins import print as console_print
from datetime import datetime
from pathlib import Path
import random
import sys
from threading import Lock, local
import time
from appium import webdriver
from appium.options.android import UiAutomator2Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.common.by import By
from concurrent.futures import ThreadPoolExecutor
from start_appium import (
    get_device_configs,
    start_appium_servers,
)


# DEVICE = "10BD7C0FXU0008D"

# APPIUM_PORT = 4723
# SYSTEM_PORT = 8202
# CHROME_PORT = 9500
APP_PACKAGE = "com.giga.btccloud.cryptominer"
APP_ACTIVITY = "com.giga.btccloud.cryptominer.MainActivity"
LOGS_DIRECTORY = Path(__file__).resolve().parent / "logs"
_log_context = local()
_log_lock = Lock()


def configure_device_logging(device_id):
    """Create and select this worker's persistent device-specific log file."""
    device_log_directory = LOGS_DIRECTORY / device_id
    device_log_directory.mkdir(parents=True, exist_ok=True)
    _log_context.file_path = device_log_directory / "automation.log"


def clear_device_logging():
    """Remove the per-thread log target after the device worker finishes."""
    _log_context.file_path = None


def print(*args, **kwargs):
    """Mirror normal console output to the active device's automation log."""
    console_print(*args, **kwargs)

    log_file = getattr(_log_context, "file_path", None)
    output_file = kwargs.get("file")
    if not log_file or output_file not in (None, sys.stdout):
        return

    message = kwargs.get("sep", " ").join(str(arg) for arg in args)
    line_end = kwargs.get("end", "\n")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with _log_lock:
        with log_file.open("a", encoding="utf-8") as log:
            log.write(f"[{timestamp}] {message}{line_end}")

#xpaths
SLIDE_TO_START = '//android.widget.ImageView[@content-desc="Slide to Start"]'
START_MINING_BUTTON = '//android.view.View[@content-desc="Start Mining"]'
ONBOARDING_NEXT_BUTTON = '//android.widget.FrameLayout[@resource-id="android:id/content"]/android.widget.FrameLayout/android.view.View/android.view.View/android.view.View/android.widget.ImageView[3]'

AD_CLOSE_BUTTON = [
    '//android.widget.TextView[@text="Close"]',
    '//android.widget.ImageButton[@content-desc="Fullscreen ad close button"]',
    '//android.widget.Button[@content-desc="Close"]',
    '//android.widget.TextView[@resource-id="dismiss-button"]',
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
    '//android.widget.RelativeLayout/android.widget.FrameLayout/android.webkit.WebView/android.webkit.WebView/android.view.View[2]/android.view.View[2]/android.widget.Button'
    '//android.widget.TextView[@resource-id="close-button-icon"]'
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

PLAY_GAME_BUTTONS = [
    # Inspector exposes these descriptions with newlines and can append a
    # cooldown timer. Match the stable game name instead of exact text.
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Running Ninja")]', "name": "running ninja"},
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Go Panda")]', "name": "go panda"},
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Slope Run")]', "name": "Slope Run game"},
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Archer Hero")]', "name": "Archer Hero game"},
    {"xpath": '//android.widget.ImageView[contains(@content-desc, "PLAY") and contains(@content-desc, "Multitrack Drifting")]', "name": "Multitrack Drifting game"},
]




def create_driver(
    device,
    appium_port,
    system_port,
    chrome_port,
    app_package,
    app_activity=None,
):
    caps = {
        "platformName": "Android",
        "automationName": "UiAutomator2",
        "udid": device,
        "deviceName": device,
        "systemPort": system_port,
        "appPackage": app_package,
        "appActivity": app_activity,
        "appWaitActivity": "*",
        "autoLaunch": False,
        "noReset": True,
        "disableWindowAnimation": True,
        "ignoreHiddenApiPolicyError": True,
        "autoGrantPermissions": False,
        "skipUnlock": True,
        "chromedriverPort": chrome_port,
        "chromedriverAutodownload": True,
        "newCommandTimeout": 300,
        "uiautomator2ServerReadTimeout": 120000,
        "uiautomator2ServerLaunchTimeout": 120000,
        "uiautomator2ServerInstallTimeout": 120000,
    }

    options = UiAutomator2Options().load_capabilities(caps)

    driver = webdriver.Remote(
        command_executor=f"http://127.0.0.1:{appium_port}",
        options=options,
    )

    return driver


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


def refresh_automation_session(driver, device, appium_port, system_port, chrome_port):
    """Reconnect UiAutomator2 without resetting the app or app data."""
    close_driver(driver)
    refreshed_driver = create_driver(
        device=device,
        appium_port=appium_port,
        system_port=system_port,
        chrome_port=chrome_port,
        app_package=APP_PACKAGE,
        app_activity=APP_ACTIVITY,
    )
    start_app(refreshed_driver, APP_PACKAGE)
    time.sleep(3)
    print("UiAutomator2 session refreshed.")
    return refreshed_driver


def swipe(driver, start_x, start_y, end_x, end_y, duration=1000):
    try:
        driver.swipe(start_x, start_y, end_x, end_y, duration)
        return True
    except Exception as e:
        print(f"Error during swipe:")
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
        print(f"Error swiping left:")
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
        print(f"Error swiping right: ")
        return False


def scroll_until_visible(driver, xpath, direction="up", max_swipes=10, duration=500):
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
        print(f"Error sliding to start on device {device}: ")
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


# def close_ad_if_present(driver, xpaths=AD_CLOSE_BUTTON, max_wait=60, poll_interval=1):
#     """
#     Wait up to `max_wait` seconds for an ad close button.
#     Checks close controls in groups of three to reduce UiAutomator2 calls.
#     """
#     end_time = time.time() + max_wait

#     while time.time() < end_time:
#         for index in range(0, len(xpaths), 3):
#             try:
#                 xpath_group = " | ".join(xpaths[index:index + 3])
#                 elements = driver.find_elements(By.XPATH, xpath_group)

#                 for element in elements:
#                     if element.is_displayed():
#                         element.click()
#                         print("Ad close button clicked successfully!")
#                         return True

#             except Exception:
#                 continue

#         time.sleep(poll_interval)

#     print("No ad close button found within timeout.")
#     return False


def handle_ad_choice(driver):
    random.shuffle(CHOICE_SELECTORS)

    for xpath in CHOICE_SELECTORS:
        if click_button(driver, xpath, "Ad choice"):
            print( "✅ Ad choice safely closed")
            time.sleep(3)
            return True

    return False

def close_ad_if_present(driver,timeout=60, max_closes=5):
    print( "🔍 Checking for ads (SAFE MODE)")
    start_time = time.time()
    close_count = 0

    while time.time() - start_time < timeout and close_count < max_closes:
        closed_this_round = False
        random.shuffle(AD_CLOSE_BUTTON)

        for xpath in AD_CLOSE_BUTTON:
            if click_button(driver, xpath, "Ad close button"):
                close_count += 1
                closed_this_round = True
                print(f"✅ Ad closed safely ({close_count}/{max_closes})")

                time.sleep(2)
                handle_ad_choice(driver)
                time.sleep(3)
                break  # restart scanning

        if not closed_this_round:
            print("ℹ️ No more ads detected")
            break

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

        time.sleep(3)
        close_ad_if_present(driver)

        # A losing spin shows Try Again instead of Claim Reward. Dismiss it
        # and return directly to the next Spin Now iteration.
        if click_if_available(driver, try_again_xpath, "Try Again button"):
            time.sleep(2)
            continue

        if not click_button(driver, claim_xpath, "Claim Reward button", timeout=8):
            print("Claim Reward could not be completed; ending Fortune spins.")
            break
        close_ad_if_present(driver)
        time.sleep(2)

    return driver


def terminate_app(driver, app_package):
    driver.terminate_app(app_package)


def run_test(device_config):

    device = device_config["udid"]
    appium_port = device_config["appium_port"]
    system_port = device_config["system_port"]
    chrome_port = device_config["chrome_port"]

    driver = None
    configure_device_logging(device)

    
    session_count = 0

    try:
        while True: 
            session_count += 1

            print(f"\n========== SESSION {session_count} ==========")
            print(f"=== [{device}] Automation started ===")

            driver = create_driver(
                device=device,
                appium_port=appium_port,
                system_port=system_port,
                chrome_port=chrome_port,
                app_package=APP_PACKAGE,
                app_activity=APP_ACTIVITY,
            )

            start_app(driver, APP_PACKAGE)
            time.sleep(12)

            if slide_to_start(driver, device):
                print("Slide to Start completed successfully!")
                time.sleep(5)
            else:
                print("Slide to Start failed!")
                return

            click_onboarding_next(driver, count=3)
            driver = refresh_automation_session(driver, device, appium_port, system_port, chrome_port)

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

            close_driver(driver)
            driver = None
            print(f"=== Session {session_count} completed ===")

    except Exception as e:
        print(f"[{device}] Error: {type(e).__name__}: {e}")

    finally:
        if driver:
            close_driver(driver)

      
        clear_device_logging()


if __name__ == "__main__":

    device_configs = get_device_configs()

    if not device_configs:
        print("No Android devices connected.")
        exit()

    start_appium_servers(device_configs)

    time.sleep(10)

    with ThreadPoolExecutor(max_workers=len(device_configs)) as executor:
        executor.map(run_test, device_configs)
