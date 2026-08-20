import time
import random
import requests
from concurrent.futures import ThreadPoolExecutor
from start_appium import (
    get_device_configs,
    start_appium_servers,
)
from appium import webdriver
from appium.options.android import UiAutomator2Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# DEVICE = "ZD2222D8SR"

# APPIUM_PORT = 4723
# SYSTEM_PORT = 8200
# CHROME_PORT = 9500

#xpaths
HOME_SCREEN_START_BUTTON = '//android.widget.LinearLayout[@resource-id="com.blower.freesongmaker.birthday:id/llStart"]/android.widget.LinearLayout'
CROSS_BUTTON = '//android.widget.ImageButton[@content-desc="Close tab"]'
PLAY_NOW_BUTTON = '//android.widget.Button[@text="Play Now"]'
CAR_BUTTON = '//android.widget.Button[@text="Car Ad"]'
HEALTH_BUTTON = '//android.widget.Button[@text="Health Ad"]'
AD_BUTTONS = [
    PLAY_NOW_BUTTON,
    CAR_BUTTON,
    HEALTH_BUTTON,
]
HERO_DATA = '//android.view.View[@resource-id="hero_data"]'

APP_PACKAGE = "com.blower.freesongmaker.birthday"
APP_ACTIVITY = (
    "com.blower.freesongmaker.birthday.CB_admanager.activity.CB_StartActivity"
)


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
        "uiautomator2ServerLaunchTimeout": 60000,
        "uiautomator2ServerInstallTimeout": 60000,
    }

    options = UiAutomator2Options().load_capabilities(caps)

    driver = webdriver.Remote(
        command_executor=f"http://127.0.0.1:{appium_port}",
        options=options,
    )

    return driver


def wait_for_appium(port, timeout=60):
    url = f"http://127.0.0.1:{port}/status"

    start = time.time()

    while time.time() - start < timeout:
        try:
            r = requests.get(url, timeout=2)

            if r.status_code == 200:
                print(f"Appium {port} Ready")
                return

        except Exception:
            pass

        time.sleep(1)

    raise Exception(f"Appium {port} failed to start")

def start_app(driver, app_package):
    driver.activate_app(app_package)


def click_start_button(driver,xpath):
    button = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable(
            (By.XPATH, xpath)
        )
    )
    button.click()
    print(f"{HOME_SCREEN_START_BUTTON} clicked successfully!")


def click_random_ad(driver):
    random_xpath = random.choice(AD_BUTTONS)

    print(f"Selected XPath: {random_xpath}")

    for _ in range(8):

        elements = driver.find_elements(By.XPATH, random_xpath)

        if elements:
            elements[0].click()
            print(f"{random_xpath} button clicked successfully!")
            return random_xpath

        scroll_down(driver)

    raise Exception(f"{random_xpath} not found")


def collect_and_click_random_hero(driver):

    unique_heroes = []

    total_scrolls = random.randint(0, 3)

    print(f"Random Scroll Count : {total_scrolls}")

    # Collect all hero items from hero_data
    for i in range(total_scrolls + 1):

        hero_items = driver.find_elements(
            By.XPATH,
            f'{HERO_DATA}//android.view.View[@content-desc]'
        )

        print(f"Visible Heroes : {len(hero_items)}")

        for hero in hero_items:

            desc = hero.get_attribute("contentDescription") or hero.get_attribute("content-desc")

            if not desc:
                continue

            # Skip duplicates
            if desc not in [item["desc"] for item in unique_heroes]:
                unique_heroes.append({
                    "desc": desc
                })

                print(f"Found Hero : {desc}")

        if i < total_scrolls:
            scroll_down(driver)

    if not unique_heroes:
        raise Exception("No Heroes Found")

    selected_hero = random.choice(unique_heroes)

    print(f"Selected Hero : {selected_hero['desc']}")

    # Scroll until selected hero is visible
    hero_xpath = (
    f'{HERO_DATA}//android.view.View[@content-desc="{selected_hero["desc"]}"]'
    )

    max_scrolls = total_scrolls + 3

    for attempt in range(max_scrolls):

        # First check if the hero is already visible
        elements = driver.find_elements(By.XPATH, hero_xpath)

        if elements:
            elements[0].click()
            print(f'Hero Clicked : {selected_hero["desc"]}')
            return

        print(f'Hero not found. Scroll Up {attempt + 1}/{max_scrolls}')
        scroll_up(driver)

    raise Exception(f'Selected Hero "{selected_hero["desc"]}" not found')


def scroll_up(driver):
    size = driver.get_window_size()

    x = size["width"] // 2

    start_y = int(size["height"] * 0.55)
    end_y = int(size["height"] * 0.75)
    driver.swipe(x, start_y, x, end_y, 500)
    time.sleep(1)


def scroll_down(driver):
    size = driver.get_window_size()

    x = size["width"] // 2

    start_y = int(size["height"] * 0.8)
    end_y = int(size["height"] * 0.3)

    driver.swipe(x,start_y,x,end_y,500)
    time.sleep(random.uniform(1, 2))



def terminate_app(driver, app_package):
    driver.terminate_app(app_package)


def run_test(device):

    driver = create_driver(
        device=device["udid"],
        appium_port=device["appium_port"],
        system_port=device["system_port"],
        chrome_port=device["chrome_port"],
        app_package=APP_PACKAGE,
        app_activity=APP_ACTIVITY,
    )

    try:

        for i in range(5):

            print(
                f'{device["udid"]} : Iteration {i+1}'
            )

            start_app(driver, APP_PACKAGE)

            time.sleep(10)

            click_start_button(driver, HOME_SCREEN_START_BUTTON)

            time.sleep(10)

            selected_button = click_random_ad(driver)

            time.sleep(10)

            if selected_button == PLAY_NOW_BUTTON:
                collect_and_click_random_hero(driver)

            time.sleep(10)

            click_start_button(driver, CROSS_BUTTON)

            time.sleep(10)

            terminate_app(driver, APP_PACKAGE)

    finally:
        driver.quit()

if __name__ == "__main__":

    device_configs = get_device_configs()

    processes = start_appium_servers(device_configs)

    for device in device_configs:
        wait_for_appium(device["appium_port"])

    with ThreadPoolExecutor(max_workers=len(device_configs)) as executor:
        executor.map(run_test, device_configs)