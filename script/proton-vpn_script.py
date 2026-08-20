from datetime import datetime

from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time, random, os

APP_PACKAGE = "ch.protonvpn.android"
APP_ACTIVITY = "ch.protonvpn.android.RoutingActivity"

COUNTRY_BUTTON = '//android.view.View[@resource-id="mainBottomBar"]/android.view.View/android.view.View[2]'
SEARCH_ICON = '//android.widget.ImageView[@content-desc="search"]'
SEARCH_INPUT = '//android.widget.EditText[@resource-id="searchInput"]'
THREE_DOT = "//androidx.compose.ui.platform.ComposeView/android.view.View/android.view.View/android.view.View/android.view.View/android.view.View[3]/android.view.View/android.view.View"
LOCATION_PATTERN = "//android.view.ViewGroup/android.view.View/android.view.View/android.view.View/android.view.View/android.view.View/android.view.View[3]/android.view.View[{index}]"

# ---------------- New Locators ----------------

ACCOUNT_TAB = '//android.view.View[@resource-id="mainBottomBar"]/android.view.View/android.view.View[4]'

HOME_TAB = '//android.view.View[@resource-id="mainBottomBar"]/android.view.View/android.view.View[1]'

CONNECT_BUTTON = '//android.view.View[@resource-id="connectCardButton"]/android.widget.Button'

SIGN_IN = '//android.widget.TextView[@text="Sign in"]'

ACCOUNT_CARD = '//android.widget.ScrollView/android.view.View[1]'

VPN_PLUS = '//android.widget.TextView[@text="VPN Plus"]'

PROTON_FREE = '//android.widget.TextView[@text="Proton Free"]'

BACK_BUTTON = '//android.view.View[@content-desc="Back"]'


def jitter(min_s=1, max_s=3):
    time.sleep(random.uniform(min_s, max_s))

def logger(device, msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{device.upper()}] {msg}")

def safe_click(driver, wait, xpath):
    el = wait.until(
        EC.element_to_be_clickable((AppiumBy.XPATH, xpath))
    )
    el.click()
    jitter(1, 2)


def is_present(driver, xpath, timeout=3):
    try:
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((AppiumBy.XPATH, xpath))
        )
        return True
    except TimeoutException:
        return False


def get_locations(driver):
    locations = []
    for i in range(1, 30):
        xp = LOCATION_PATTERN.format(index=i)
        try:
            el = driver.find_element(AppiumBy.XPATH, xp)
            if el.is_displayed():
                locations.append(el)
        except Exception:
            break
    return locations


def check_account(driver, wait):
    logger("VPN", "Checking account type...")

    # Open Account tab
    safe_click(driver, wait, ACCOUNT_TAB)

    # ---------------- Guest ----------------
    if is_present(driver, SIGN_IN, 3):
        logger("VPN", "Guest account detected.")
        return "guest"

    # ---------------- Logged-in ----------------
    safe_click(driver, wait, ACCOUNT_CARD)

    # VPN Plus
    if is_present(driver, VPN_PLUS, 3):
        logger("VPN", "VPN Plus account detected.")

        # Go back to previous screen
        safe_click(driver, wait, BACK_BUTTON)

        return "plus"

    # Any other account (Free / Expired / etc.)
    logger("VPN", "Non Plus account detected.")

    safe_click(driver, wait, BACK_BUTTON)

    return "normal"


def run_flow(driver, wait):
    country = os.getenv("VPN_COUNTRY") or random.choice([
        "Canada",
        "Australia",
        "Denmark",
        "Germany",
        "New Zealand"
    ])

    logger("VPN", f"Selected country: {country}")

    safe_click(driver, wait, COUNTRY_BUTTON)
    safe_click(driver, wait, SEARCH_ICON)

    inp = wait.until(
        EC.presence_of_element_located(
            (AppiumBy.XPATH, SEARCH_INPUT)
        )
    )

    inp.click()
    inp.clear()
    inp.send_keys(country)
    jitter(1, 2)

    safe_click(driver, wait, THREE_DOT)
    jitter(3, 5)

    locations = get_locations(driver)
    if not locations:
        raise Exception("No locations found")

    random.choice(locations).click()
    logger("VPN", "Location selected")

    time.sleep(10)

# Platform wrapper provides get_driver()
driver = get_driver()
wait = WebDriverWait(driver, 15)

vpn_country = os.getenv("VPN_COUNTRY", "").strip()
if vpn_country:
    print(f"[INFO] Scheduled VPN country: {vpn_country}")

driver.activate_app(APP_PACKAGE)
time.sleep(8)

# Returns True if already connected (Guest/Free)
# Returns False if VPN Plus (continue country selection)

account = check_account(driver, wait)

# Go to Home tab for all account types
safe_click(driver, wait, HOME_TAB)

if account == "plus":
    logger("VPN", "Running VPN Plus flow")
    run_flow(driver, wait)

else:
    logger("VPN", "Running Guest/Normal flow")

    CHANGE_SERVER_BUTTON = '//android.widget.TextView[@text="Change server"]'

    if is_present(driver, CHANGE_SERVER_BUTTON, 3):
        logger("VPN", "Change Server found. Clicking it.")
        safe_click(driver, wait, CHANGE_SERVER_BUTTON)

    elif is_present(driver, CONNECT_BUTTON, 3):
        logger("VPN", "Connect button found. Clicking it.")
        safe_click(driver, wait, CONNECT_BUTTON)

    else:
        raise Exception("Neither Change Server nor Connect button found.")

driver.back()
time.sleep(2)
driver.back()
driver.press_keycode(3)