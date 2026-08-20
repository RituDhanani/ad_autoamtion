"""
counterpro_script.py — RDX Rewards "Counter Pro" WebView reward-flow automation.

Stand-alone Appium reference script (same shape as onescroree_script.py): the
execution wrapper injects `get_driver()` and `DEVICE_ID`, and this module drives
the flow at exec time. The app (com.rdxrewards.counterpro) opens a Chrome
WebView hosting a "Free rRRRx Games" rewards page; the flow closes the opening
ad, picks an entry-fee tile, answers a YES/NO prompt, then picks one of the final
survey's dynamically-named options — handling interstitial ads along the way.

Per the spec: each target is scrolled into the TOP third of the screen before
tapping (`scroll_until_top`), and WebView elements are tapped by their center
coordinates so views that report clickable=false still register.
"""
import os
import random
import subprocess
import time
from datetime import datetime

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


# ── Constants ────────────────────────────────────────────────────────────
# RDX Rewards "Counter Pro". Launched directly; it brings up a Chrome WebView.
PACKAGE = "com.rblxcounter.freerobux.rblxtracker"

# DEVICE_ID is injected by the execution wrapper; fall back to the env var / a
# placeholder so the script is also runnable raw (same as onescroree_script.py).
try:
    DEVICE_ID  # type: ignore  # provided by the wrapper
except NameError:
    DEVICE_ID = os.getenv("DEVICE_ID", "device")

# Root of the rewards WebView — used as a "page loaded" sentinel.
WEBVIEW_ROOT = '//android.webkit.WebView[@text="Free rRRRx Games"]'

# Consent form that can pop up a few seconds after the app opens. Handled
# before the rest of the flow; absence is fine (it doesn't always appear).
CONSENT_BTN = '//android.widget.Button[@content-desc="Consent"]'

# Image element tapped right after consent, by its CENTER coordinates. Its node
# path is deep/positional and the view can report clickable=false, so we read its
# bounds and tap the centre rather than calling element.click().
START_IMAGE = (
    '//android.webkit.WebView[@text="Free rRRRx Games"]'
    '/android.view.View[3]/android.view.View[1]/android.view.View'
    '/android.view.View/android.widget.Image'
)

# Discrete "Close Ad" button — the first thing the flow dismisses.
CLOSE_AD_BTN = '//android.widget.Button[@content-desc="Close Ad"]'

# Entry-fee game tiles (content-desc). One is picked at random. The bullet "●"
# is part of the label.
ENTRY_FEE_TILES = [
    '//android.view.View[@content-desc="200 ● Entry Fee: 10 coins"]',
    '//android.view.View[@content-desc="500 ● Entry Fee: 10 coins"]',
    '//android.view.View[@content-desc="2500 ● Entry Fee: 10 coins"]',
    '//android.view.View[@content-desc="5000 ● Entry Fee: 10 coins"]',
]

# YES / NO prompt.
YES_NO_CHOICES = [
    '//android.widget.Button[@text="YES"]',
    '//android.widget.Button[@text="NO"]',
]

# Final survey options live under this container, but their content-desc text
# changes per run (e.g. "Buy items", "Every day", …) so we can't hardcode them.
# `click_random_dynamic` enumerates the views with a content-desc inside this
# container at runtime and taps a random one.
DYNAMIC_OPTIONS_CONTAINER = (
    '//android.webkit.WebView[@text="Free rRRRx Games"]'
    '/android.view.View[1]'
)

# Generic interstitial / video-ad close selectors. "Close Ad" is first because
# it's this app's own ad-close button.
AD_SELECTORS = [
    '//android.widget.Button[@content-desc="Close Ad"]',
    '//android.widget.Button[@resource-id="dismiss-button"]',
    '//android.view.View[@resource-id="dismiss-button"]',
    '//android.widget.ImageView[contains(@content-desc,"cross")]',
    '//android.widget.TextView[@text="Close"]',
    '//android.widget.Button[@content-desc="Close"]',
    '//android.widget.ImageButton[@content-desc="Close"]',
    '//android.widget.ImageButton[@content-desc="Interstitial close button"]',
    '//android.widget.Button[@resource-id="close_button"]',
    '//android.widget.Button[@content-desc="CLOSE VIDEO"]',
    '//android.widget.Button[@text="Close ad"]',
    '//android.widget.Button[@content-desc="Close ad"]',
    '//android.widget.TextView[@text="CLOSE"]',
    '//android.widget.TextView[@text="Continue to app"]',
    '//android.widget.Button[contains(@text,"Skip")]',
]

NEXT_BTN = '//android.view.View[@content-desc="Next"]'

# After closing a video ad, one of these may need a confirming tap.
CHOICE_SELECTORS = [
    '//android.widget.TextView[@text="Skip"]',
    '//android.widget.TextView[@text="Resume"]',
    '//android.widget.TextView[@text="RESUME VIDEO"]',
    '//android.widget.TextView[@text="CLOSE VIDEO"]',
]

# safe_click refuses to tap anything that looks like an install/open lure.
BLOCKED_KEYWORDS = ["install", "open", "download", "learn", "resume", "play"]


# ── Helpers ──────────────────────────────────────────────────────────────
def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] [{DEVICE_ID}] {msg}", flush=True)


def is_alive(d):
    try:
        _ = d.current_activity
        return True
    except Exception:
        return False


def is_crash(exc):
    return any(k in str(exc).lower() for k in [
        "cannot be proxied", "instrumentation process",
        "not running", "probably crashed", "uiautomator2", "crashed",
    ])


def jitter(a=1.0, b=2.5):
    time.sleep(random.uniform(a, b))


def get_size(d):
    try:
        s = d.get_window_size()
        return s["width"], s["height"]
    except Exception:
        return 0, 0


def do_swipe(d, sx, sy, ex, ey, dur=800):
    try:
        d.swipe(sx, sy, ex, ey, dur)
        return True
    except Exception:
        return False


def scroll_little_down(d, dur=500):
    """Small nudge that scrolls the page down a bit (reveals content below)."""
    w, h = get_size(d)
    return do_swipe(d, w // 2, int(h * 0.62), w // 2, int(h * 0.45), dur)


def scroll_little_up(d, dur=500):
    """Small nudge that scrolls the page up a bit — used by `scroll_until_top` to
    re-center an element that overshot above the top third."""
    w, h = get_size(d)
    return do_swipe(d, w // 2, int(h * 0.40), w // 2, int(h * 0.60), dur)


def elem_visible(d, xpath, timeout=3):
    try:
        el = WebDriverWait(d, timeout).until(
            EC.presence_of_element_located((AppiumBy.XPATH, xpath))
        )
        return el and el.is_displayed()
    except Exception:
        return False


def click_xpath(d, xpath, timeout=5):
    try:
        el = WebDriverWait(d, timeout).until(
            EC.element_to_be_clickable((AppiumBy.XPATH, xpath))
        )
        el.click()
        return True
    except Exception:
        return False


def find_and_click(d, xpath, attempts=3, timeout=4, wait=1.0):
    """Confirm an element is visible, then click it — retrying a few times.

    Each attempt re-locates the element fresh (`click_xpath`) so a stale handle
    can't leak through. On a miss it waits `wait` seconds and tries again, up to
    `attempts` times. Returns True on a successful click, False otherwise.
    """
    for attempt in range(1, attempts + 1):
        if elem_visible(d, xpath, timeout=timeout) and click_xpath(d, xpath, timeout=timeout):
            return True
        log(f"Not visible/clickable (attempt {attempt}/{attempts}) — retrying")
        time.sleep(wait)
    return False


def click_with_scroll(d, xpath, label=None, timeout=4, scroll_tries=3):
    """Click an element; if it isn't found, scroll down a little and retry.

    Implements the spec's "if the option isn't found, scroll a little bit down":
    a direct attempt first, then a small downward nudge with a re-check after
    each, up to `scroll_tries` times. Returns True once the tap lands, False if
    every attempt missed.
    """
    name = label or xpath
    if find_and_click(d, xpath, attempts=1, timeout=timeout):
        log(f"Clicked {name}")
        return True
    for i in range(scroll_tries):
        if not is_alive(d):
            raise WebDriverException("Driver died during scroll")
        scroll_little_down(d)
        time.sleep(0.5)
        if find_and_click(d, xpath, attempts=1, timeout=2):
            log(f"Clicked {name} after down-nudge {i + 1}")
            return True
    log(f"{name} not found after {scroll_tries} down-nudges")
    return False


def click_random_choice(d, xpaths, label="choice"):
    """Randomly pick one of `xpaths` and click it (scrolling a little if needed).

    Tries the options in random order so a single random pick is honoured, but
    falls through to the others if the first isn't on screen — guaranteeing one
    selection lands. Returns the xpath that was clicked, or None if none worked.
    """
    options = list(xpaths)
    random.shuffle(options)
    for xp in options:
        if click_with_scroll(d, xp, label=label):
            return xp
    log(f"No {label} option could be clicked")
    return None


def click_random_dynamic(d, container_xpath, label="option", scroll_tries=5):
    """Discover option views by their (changing) content-desc and tap one.

    The final survey's options aren't a fixed list — their content-desc text
    changes per run (e.g. "Buy items") — and they're usually ALREADY near the top
    of the screen, so we do NOT force a scroll-to-top here (that would push them
    off the top and make them unreachable). We enumerate every `android.view.View`
    with a non-empty content-desc inside `container_xpath`, keep the ones that are
    actually on-screen, and tap a random one by its CENTER coordinates (so
    clickable=false views still register). Only when nothing is tappable do we
    adjust: scroll UP if the options sit above the screen, otherwise scroll DOWN
    to reveal them. Returns True once a tap lands, False otherwise.
    """
    options_xpath = container_xpath + '//android.view.View[@content-desc and @content-desc!=""]'
    _, h = get_size(d)
    for attempt in range(scroll_tries + 1):
        try:
            els = d.find_elements(AppiumBy.XPATH, options_xpath)
        except Exception as exc:
            log(f"Dynamic {label} lookup failed: {exc}")
            els = []

        # Split candidates by on-screen position so we never tap an off-screen
        # element, and so we know which way to scroll if none are reachable.
        on_screen, any_above = [], False
        for el in els:
            try:
                r = el.rect
                cy = r["y"] + r["height"] / 2
                if cy < 0:
                    any_above = True
                elif cy <= h:
                    on_screen.append(el)
            except Exception:
                on_screen.append(el)  # geometry unreadable — still worth a try

        if on_screen:
            random.shuffle(on_screen)
            for el in on_screen:
                try:
                    desc = (el.get_attribute("content-desc") or "").strip()
                except Exception:
                    desc = ""
                if _tap_center_of(d, el, label=f"{label} {desc!r}"):
                    log(f"Tapped dynamic {label}: {desc!r} ({len(on_screen)} on-screen)")
                    return True

        if attempt < scroll_tries:
            if any_above and not on_screen:
                log(f"Dynamic {label} sits above the screen — scrolling up (try {attempt + 1})")
                scroll_little_up(d)
            else:
                log(f"No dynamic {label} on-screen — scrolling down (try {attempt + 1})")
                scroll_little_down(d)
            time.sleep(0.6)

    log(f"No dynamic {label} option could be tapped")
    return False


def scroll_until_top(d, xpath, label="element", max_scrolls=10):
    """Scroll until the element sits in the TOP third of the screen, adjusting
    direction each step based on where the element actually is.

    The screen is split into thirds (top / middle / bottom by y-coordinate).
    After every scroll we re-read the element's centre and adapt (spec: "every
    scroll check if it's in the top part, and adjust based on its position"):
      - below the top third  → scroll DOWN (moves it up),
      - overshot above-screen → scroll UP (brings it back down),
      - within the top third  → done.
    Returns True once positioned (or at least visible), False if never found.
    """
    _, h = get_size(d)
    top_third = (h / 3.0) if h else 0
    for _ in range(max_scrolls):
        try:
            el = d.find_element(AppiumBy.XPATH, xpath)
            r = el.rect
            cy = r["y"] + r["height"] / 2
            if 0 <= cy <= top_third:
                log(f"{label} in top third (cy={int(cy)} ≤ {int(top_third)})")
                return True
            if cy < 0:
                scroll_little_up(d)      # overshot above — bring it back down
            else:
                scroll_little_down(d)    # below the top third — move it up
        except Exception:
            scroll_little_down(d)        # not found yet — reveal more below
        time.sleep(0.5)
    if elem_visible(d, xpath, timeout=1):
        log(f"{label} visible after scrolling (not strictly top third)")
        return True
    log(f"{label} not found after {max_scrolls} scroll(s)")
    return False


def _tap_center_of(d, el, label="element"):
    """Tap an already-located element at its CENTER coordinates.

    Some WebView views report `clickable=false` (Appium Inspector: "interactions
    may not be available"), so `element.click()` can be a silent no-op. Reading
    the element's bounds and issuing a raw screen tap at its centre fires
    regardless of that flag. Falls back to `element.click()` if the tap API
    misbehaves. Returns True on a tap, False if the geometry can't be read.
    """
    try:
        try:
            r = el.rect  # {'x','y','width','height'} in device pixels
            x, y, w, h = r["x"], r["y"], r["width"], r["height"]
        except Exception:
            loc, sz = el.location, el.size
            x, y, w, h = loc["x"], loc["y"], sz["width"], sz["height"]
        cx, cy = int(x + w / 2), int(y + h / 2)
    except Exception as exc:
        log(f"{label}: could not read bounds ({exc})")
        return False
    try:
        d.tap([(cx, cy)])
        log(f"Tapped {label} at center ({cx}, {cy})")
        return True
    except Exception as exc:
        log(f"{label}: center tap failed ({exc}) — trying element.click()")
        try:
            el.click()
            return True
        except Exception:
            return False


def tap_element_center(d, xpath, label="element"):
    """Locate an element by xpath and tap its center (works on clickable=false)."""
    try:
        el = d.find_element(AppiumBy.XPATH, xpath)
    except Exception as exc:
        log(f"{label}: not found ({exc})")
        return False
    return _tap_center_of(d, el, label=label)


def tap_center_with_retry(d, xpath, label="element", attempts=4, timeout=4, wait=1.0):
    """Wait for an element to appear, then tap its CENTER — retrying before failing.

    Implements the spec's "if the element is not immediately visible, wait and
    retry before failing": each attempt waits up to `timeout`s for the element
    to be present + displayed (`elem_visible`), then taps the centre of its
    bounds (`tap_element_center`, which reads x/y/width/height and taps
    x+width//2, y+height//2 so clickable=false WebView views still register).
    Pauses `wait`s between misses, up to `attempts` times. Returns True once a
    tap lands, False if the element never became tappable.
    """
    for attempt in range(1, attempts + 1):
        if not is_alive(d):
            raise WebDriverException("Driver died while locating element")
        if elem_visible(d, xpath, timeout=timeout) and tap_element_center(d, xpath, label=label):
            log(f"Tapped {label} (attempt {attempt}/{attempts})")
            return True
        log(f"{label} not visible/tappable (attempt {attempt}/{attempts}) — waiting {wait}s")
        time.sleep(wait)
    log(f"{label} not found/tappable after {attempts} attempts")
    return False


def click_random_top(d, xpaths, label="option"):
    """Randomly pick an option, scroll it into the top third, then tap its center.

    Like `click_random_choice`, but positions the chosen element with
    `scroll_until_top` before tapping and taps by center coordinates so WebView
    views that report clickable=false still register. Tries options in random
    order; returns the xpath tapped, or None if none could be positioned/tapped.
    """
    options = list(xpaths)
    random.shuffle(options)
    for xp in options:
        if scroll_until_top(d, xp, label=label) and tap_element_center(d, xp, label=label):
            return xp
    log(f"No {label} option could be positioned/tapped")
    return None


def safe_click(d, xpath, timeout=1.5):
    """Click only if the element isn't an install/open/etc. lure (ad-safe)."""
    try:
        el = WebDriverWait(d, timeout).until(
            EC.presence_of_element_located((AppiumBy.XPATH, xpath))
        )
        text = (el.text or "").lower()
        desc = (el.get_attribute("content-desc") or "").lower()
        rid = (el.get_attribute("resource-id") or "").lower()
        if any(k in text or k in desc or k in rid for k in BLOCKED_KEYWORDS):
            return False
        if el.is_displayed() and el.is_enabled():
            el.click()
            return True
    except Exception:
        pass
    return False


def handle_consent(d, timeout=15):
    """Accept the consent form if it appears shortly after the app opens.

    The form shows up a few seconds after launch (not on every run), so we wait
    up to `timeout` seconds for the "Consent" button and tap it if present —
    retrying the tap a couple of times in case it's still animating in. Its
    absence is not an error. Returns True if consent was handled, else False.
    """
    log("Checking for consent form")
    if not elem_visible(d, CONSENT_BTN, timeout=timeout):
        log("No consent form appeared")
        return False
    if find_and_click(d, CONSENT_BTN, attempts=3, timeout=4):
        log("Consent accepted")
        time.sleep(2)
        return True
    log("Consent button visible but not clickable")
    return False


def handle_ads(d, timeout=45, max_closes=5):
    """Close up to `max_closes` interstitials/video ads within `timeout` seconds."""
    log("Checking for ads")
    start = time.time()
    count = 0
    while time.time() - start < timeout and count < max_closes:
        closed = False
        selectors = AD_SELECTORS[:]
        random.shuffle(selectors)
        for xp in selectors:
            if safe_click(d, xp):
                count += 1
                closed = True
                log(f"Ad closed ({count}/{max_closes})")
                time.sleep(2)
                random.shuffle(CHOICE_SELECTORS)
                for cxp in CHOICE_SELECTORS:
                    if safe_click(d, cxp):
                        log("Ad choice closed")
                        time.sleep(2)
                        break
                time.sleep(2)
                break
        if not closed:
            log("No more ads")
            break
    return count > 0


def close_chrome():
    try:
        subprocess.run(
            ["adb", "-s", DEVICE_ID, "shell", "am", "force-stop", "com.android.chrome"],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        log("Chrome closed")
    except Exception as exc:
        log(f"Chrome close failed: {exc}")


def close_app(d):
    """Terminate the rewards app at the end of the run.

    Tries Appium's terminate_app first (a clean stop while the driver is still
    alive); falls back to `adb force-stop` so the app is closed even if the
    driver is already unhealthy.
    """
    try:
        d.terminate_app(PACKAGE)
        log("App terminated")
        return
    except Exception as exc:
        log(f"terminate_app failed: {exc} — falling back to adb force-stop")
    try:
        subprocess.run(
            ["adb", "-s", DEVICE_ID, "shell", "am", "force-stop", PACKAGE],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        log("App force-stopped via adb")
    except Exception as exc:
        log(f"App force-stop failed: {exc}")


# ── Main flow ───────────────────────────────────────────────────────────────
def run_counterpro_flow(d):
    """Full WebView reward flow for com.rdxrewards.counterpro."""
    log("Starting counterpro rewards flow")

    # 0) Accept the consent form if it appears shortly after the app opens.
    handle_consent(d)
    jitter()

    # 0b) Tap the target image by its CENTER coordinates (wait + retry until it
    #     appears). Done right after consent, per spec.
    tap_center_with_retry(d, START_IMAGE, label="start image")
    jitter()

    # Wait for the Chrome WebView ("Free rRRRx Games") to load.
    if not elem_visible(d, WEBVIEW_ROOT, timeout=20):
        log("Rewards WebView not immediately visible — continuing anyway")

    # 1) Close the ad that's showing when the WebView opens.
    if find_and_click(d, CLOSE_AD_BTN, attempts=3, timeout=6):
        log("Closed Ad")
    jitter()

    # 2) Scroll a chosen entry-fee tile into the top third of the screen, then
    #    tap it (spec: "scroll down until it reaches the top part — split the
    #    screen into 3: top/middle/bottom").
    click_random_top(d, ENTRY_FEE_TILES, "entry-fee tile")
    jitter()

    # 3) Handle any ad that pops up after the tile pick.
    handle_ads(d)
    jitter()

    # 4) Scroll the YES/NO prompt into the top third, then tap a random one.
    click_random_top(d, YES_NO_CHOICES, "yes/no")
    jitter()

    # 5) Handle any ad that follows the prompt.
    handle_ads(d)
    jitter()

    # 6) Pick one of the final survey's dynamically-named options. They're usually
    #    already near the top, so we tap a random ON-SCREEN one directly and only
    #    scroll (up if it sits above the screen, else down) when none are tappable.
    click_random_dynamic(d, DYNAMIC_OPTIONS_CONTAINER, "survey option")
    jitter()

    log("counterpro flow completed")
    return True


# ── Driver lifecycle (get_driver/DEVICE_ID injected by the execution wrapper) ──
driver = get_driver()  # noqa: F821 — provided by the wrapper, like onescroree_script.py

log(f"Launching {PACKAGE}")
try:
    driver.activate_app(PACKAGE)
except Exception as exc:
    log(f"activate_app failed: {exc}")
time.sleep(10)

try:
    time.sleep(5)
    safe_click(driver, NEXT_BTN, timeout=3.0)
    print("Clicked Next button")
    time.sleep(5)   
    run_counterpro_flow(driver)
except WebDriverException as exc:
    # UiAutomator2 can crash mid-run on heavy ad screens — recover the driver
    # once and retry the flow from the top (same pattern as onescroree_script.py).
    log(f"Driver crash during flow: {exc} — recovering and retrying once")
    try:
        driver.quit()
    except Exception:
        pass
    driver = get_driver()  # noqa: F821
    try:
        driver.activate_app(PACKAGE)
        time.sleep(10)
        safe_click(driver, NEXT_BTN, timeout=3.0)
        time.sleep(2)   
        run_counterpro_flow(driver)
    except Exception as exc2:
        log(f"Retry after crash failed: {exc2}")
except Exception as exc:
    log(f"Flow error: {exc}")

time.sleep(5)
# Cleanup.
close_chrome()
time.sleep(6)
close_app(driver)  # terminate the rewards app while the driver is still alive
try:
    driver.quit()
    log("Driver quit")
except Exception:
    pass

log("counterpro rewards flow finished")
