"""
send_one_chithi.py

Sends one message to a chithi.me profile and exits.
Requirements:
    pip install playwright
    python -m playwright install
Usage:
    python send_one_chithi.py
"""

import time
import re
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

# ----- CONFIG -----
PROFILE_URL = "https://chithi.me/simulahmed003"   # <- your profile URL
MESSAGE_TEXT = "Love you Simul"                   # <- message to send
HEADLESS = False                                  # set True to run headless
NAV_TIMEOUT_MS = 30000                            # page navigation timeout
# ------------------

def debug_snapshot(page, prefix="debug"):
    ts = int(time.time())
    try:
        page.screenshot(path=f"{prefix}_screenshot_{ts}.png", full_page=True)
        with open(f"{prefix}_page_{ts}.html", "w", encoding="utf-8") as fh:
            fh.write(page.content())
        print(f"Saved debug files: {prefix}_screenshot_{ts}.png, {prefix}_page_{ts}.html")
    except Exception as ex:
        print("Failed to save debug snapshot:", ex)

def find_and_fill_input(page, text):
    """
    Try several selectors to find the message input and fill it.
    Returns True on success, False otherwise.
    """
    selectors = [
        'textarea',
        'textarea[name="message"]',
        'input[name="message"]',
        '[contenteditable="true"]',
        'input[placeholder*="message"]',
        'textarea[placeholder*="Write"]',
    ]

    for sel in selectors:
        try:
            el = page.query_selector(sel)
            if el:
                tag = el.evaluate("el => el.tagName.toLowerCase()")
                if tag in ("textarea", "input"):
                    el.fill(text)
                else:
                    el.click()
                    page.keyboard.type(text)
                return True
        except Exception:
            continue

    # try searching inside frames (common fallback)
    for frame in page.frames:
        try:
            for sel in selectors:
                el = frame.query_selector(sel)
                if el:
                    tag = el.evaluate("el => el.tagName.toLowerCase()")
                    if tag in ("textarea", "input"):
                        el.fill(text)
                    else:
                        el.click()
                        frame.keyboard.type(text)
                    return True
        except Exception:
            continue

    return False

def click_send(page):
    """
    Try multiple ways to submit the message. Return True if it looks like the action was attempted.
    """
    # 1) by accessible role (Playwright)
    try:
        btn = page.get_by_role("button", name=re.compile("send", re.I))
        if btn and btn.count() > 0:
            btn.first.click()
            return True
    except Exception:
        pass

    # 2) common textual buttons / submit
    possible_btn_selectors = [
        'button:has-text("Send")',
        'button:has-text("Send Letter")',
        'button:has-text("Send Message")',
        'button[type="submit"]',
        'input[type="submit"]'
    ]
    for bsel in possible_btn_selectors:
        try:
            loc = page.locator(bsel).first
            if loc and loc.count() > 0:
                loc.click()
                return True
        except Exception:
            continue

    # 3) try pressing Enter as last resort
    try:
        page.keyboard.press("Enter")
        return True
    except Exception:
        return False

def send_once(profile_url, message_text, headless=True):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context()
        page = context.new_page()

        try:
            page.goto(profile_url, timeout=NAV_TIMEOUT_MS, wait_until="load")
        except PWTimeout:
            print("Timeout loading page.")
            debug_snapshot(page, prefix="timeout")
            context.close()
            browser.close()
            return False
        except Exception as e:
            print("Failed to open page:", e)
            debug_snapshot(page, prefix="open_error")
            context.close()
            browser.close()
            return False

        # optional: close cookie/consent popups if they exist (best-effort)
        try:
            # try a few common accept/close buttons
            for sel in ['button:has-text("Accept")', 'button:has-text("Agree")', 'button:has-text("Close")', '.cookie-consent button']:
                try:
                    loc = page.locator(sel).first
                    if loc and loc.count() > 0:
                        loc.click(timeout=2000)
                        time.sleep(0.3)
                except Exception:
                    pass
        except Exception:
            pass

        # find & fill input
        try:
            ok_fill = find_and_fill_input(page, message_text)
            if not ok_fill:
                print("Could not find message input on the page. See debug files.")
                debug_snapshot(page, prefix="no_input")
                context.close()
                browser.close()
                return False
        except Exception as e:
            print("Error while filling input:", e)
            debug_snapshot(page, prefix="fill_error")
            context.close()
            browser.close()
            return False

        # click send
        try:
            ok_click = click_send(page)
            if not ok_click:
                print("Failed to find/click a send control. See debug files.")
                debug_snapshot(page, prefix="no_send")
                context.close()
                browser.close()
                return False
        except Exception as e:
            print("Error while attempting to send:", e)
            debug_snapshot(page, prefix="click_error")
            context.close()
            browser.close()
            return False

        # small wait and try to detect a success message (best-effort)
        try:
            # wait briefly for any success/confirmation text
            page.wait_for_timeout(1500)  # 1.5s
            # common success words - if present we consider success
            success = page.locator("text=/sent|thanks|delivered|success|submitted/i").first
            if success and success.count() > 0:
                print("Message sent (detected confirmation).")
            else:
                print("Send attempted — no explicit confirmation detected. Check the page or debug files.")
            # save a final snapshot for your record
            page.screenshot(path="final_snapshot.png", full_page=True)
        except Exception:
            # ignore
            pass

        # cleanup
        try:
            context.close()
            browser.close()
        except Exception:
            pass

        return True

if __name__ == "__main__":
    print(f"Sending one message to: {PROFILE_URL}")
    ok = send_once(PROFILE_URL, MESSAGE_TEXT, headless=HEADLESS)
    if ok:
        print("Done.")
    else:
        print("Failed to send message.")
