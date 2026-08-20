from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time
import random
from appium.options.android import UiAutomator2Options
from appium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
from start_appium import (
    get_device_configs,
    start_appium_servers,
)


# DEVICE = "ZD2222D8SR"
# APPIUM_PORT = 4723
# SYSTEM_PORT = 8200
# CHROME_PORT = 9500
APP_PACKAGE = "com.unicalc.loanemi.emicalcul.meityc.onescroree"
APP_ACTIVITY = (
    "com.google.android.libraries.ads.mobile.sdk.common.AdActivity"
)
CONTINUE_TO_APP_BUTTON = [
    '//android.widget.TextView[@text="ऐप्लिकेशन पर जाएं"]', 
    '//android.widget.TextView[@text="Continue to app"]']
NEXT_BUTTON = '//android.widget.Button[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/btnNext"]'
AD_CLOSE_BUTTONS = [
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
    '//android.widget.Button[contains(@text,"Skip")]']
    
LOAN_OPTIONS = [
    '//android.widget.LinearLayout[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/tilePersonalLoan"]',
    '//android.widget.LinearLayout[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/tileBusinessLoan"]',
    '//android.widget.LinearLayout[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/tileAge"]',
    '//android.widget.LinearLayout[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/tileCash"]',
    '//android.widget.LinearLayout[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/tileGst"]',
    '//android.widget.LinearLayout[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/tileVat"]',
    '//android.widget.LinearLayout[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/tileHomeLoan"]',
    '//android.widget.LinearLayout[@resource-id="com.unicalc.loanemi.emicalcul.meityc.onescroree:id/tileAutoLoan"]',
]
BACK_BUTTON = '//android.widget.ImageButton[@content-desc="Back"]'
LOGS_DIRECTORY = Path(__file__).resolve().parent / "logs"
               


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
    driver.device_serial = device

    return driver

def start_app(driver, app_package):
    driver.activate_app(app_package)


def log(device_serial, message):
    """Write a message to the console and its device-specific log file."""
    formatted_message = f"[{device_serial}] {message}"
    device_log_directory = LOGS_DIRECTORY / device_serial
    device_log_directory.mkdir(parents=True, exist_ok=True)

    print(formatted_message)
    with (device_log_directory / "automation.log").open(
        "a", encoding="utf-8"
    ) as log_file:
        log_file.write(f"{formatted_message}\n")


def create_device_log_directories(device_configs):
    """Create the shared logs root and reuse one folder per connected device."""
    LOGS_DIRECTORY.mkdir(exist_ok=True)
    for config in device_configs:
        (LOGS_DIRECTORY / config["udid"]).mkdir(exist_ok=True)


def get_device_serial(driver):
    return getattr(driver, "device_serial", driver.capabilities.get("udid", "unknown-device"))


def click_button(driver, xpath):
    button = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, xpath))
    )
    button.click()
    log(get_device_serial(driver), f"Clicked: {xpath}")


def close_ad_if_present(driver, max_wait=60, poll_interval=1):
    """
    Wait up to `max_wait` seconds for an ad close button.
    Checks every known XPath every `poll_interval` seconds.
    """
    device_serial = get_device_serial(driver)
    end_time = time.time() + max_wait

    while time.time() < end_time:
        for xpath in AD_CLOSE_BUTTONS:
            try:
                elements = driver.find_elements(By.XPATH, xpath)

                if elements and elements[0].is_displayed():
                    elements[0].click()
                    log(device_serial, f"Ad closed using: {xpath}")
                    return True

            except Exception:
                continue

        time.sleep(poll_interval)

    log(device_serial, "No ad close button found within timeout.")
    return False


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


def click_loan_option(driver, xpath, max_scrolls=3):
    """Click a loan tile, scrolling down until the selected tile is visible."""
    device_serial = get_device_serial(driver)
    log(device_serial, f"Selected loan option: {xpath}")

    for scroll_count in range(max_scrolls + 1):
        elements = driver.find_elements(By.XPATH, xpath)

        for element in elements:
            if element.is_displayed() and element.is_enabled():
                element.click()
                log(device_serial, f"Clicked loan option: {xpath}")
                return True

        if scroll_count == max_scrolls:
            break

        log(
            device_serial,
            f"Loan option is not visible; scrolling down "
            f"({scroll_count + 1}/{max_scrolls})",
        )
        scroll_down(driver)

    log(device_serial, f"Loan option was not found after scrolling: {xpath}")
    return False
    

def terminate_app(driver, app_package):
    driver.terminate_app(app_package)


def run_test(device):
    device_serial = device["udid"]
    driver = create_driver(
        device=device_serial,
        appium_port=device["appium_port"],
        system_port=device["system_port"],
        chrome_port=device["chrome_port"],
        app_package=APP_PACKAGE,
        app_activity=APP_ACTIVITY,
    )

    iteration = 0
    
    while True: 
        try:
            log(device_serial, "====================")
            log(device_serial, f"Iteration {iteration + 1}")
            iteration += 1
            
            start_app(driver, APP_PACKAGE)

            time.sleep(5)
            for xpath in CONTINUE_TO_APP_BUTTON:
                try:
                    click_button(driver, xpath)
                    break
                except:
                    continue

            time.sleep(5)  # Wait for the app to load after clicking "Continue to app"

            for i in range(6):
                click_button(driver, NEXT_BUTTON)
                log(device_serial, f"Next button clicked: {i + 1}/6")
                time.sleep(4) 

                if i == 1 or i == 4: # Check for ads after the 2nd and 5th clicks
                    log(device_serial, "Searching for ads...")
                    time.sleep(15) 
                    close_ad_if_present(driver)

            time.sleep(5)  

            # Pick random loan options
            loan_options = LOAN_OPTIONS.copy()
            random.shuffle(loan_options)
            loop_count = random.randint(1, 5) # randomly choose how many options to click (between 1 and 5)

            for i in range(loop_count):
                log(device_serial, f"Loan option iteration {i + 1}/{loop_count}")
                selected_option = loan_options[i]

                if not click_loan_option(driver, selected_option):
                    continue

                log(device_serial, f"{selected_option} option clicked successfully!")
                time.sleep(5)

                # close_ad_if_present(driver)

                # time.sleep(3)  
                click_button(driver, BACK_BUTTON)
                time.sleep(2)

                log(device_serial, "Searching for ads11111111...")
                time.sleep(15)
                close_ad_if_present(driver)

            time.sleep(5)  
            terminate_app(driver, APP_PACKAGE)

        except Exception as e:
            log(device_serial, f"Run failed: {e}")


if __name__ == "__main__":

    device_configs = get_device_configs()

    create_device_log_directories(device_configs)
    start_appium_servers(device_configs, log_callback=log)

    time.sleep(5)

    with ThreadPoolExecutor(
        max_workers=len(device_configs)
    ) as executor:

        executor.map(run_test, device_configs)

        
