import asyncio
from playwright.async_api import async_playwright

PROFILE_URL = "https://chithi.me/asifbhaibd"
MESSAGE_TEXT = "ভাই ভালো আছেন?"
HEADLESS = True
num = 228

async def send_and_wait_for_confirmation(url, message, headless=False, confirm_timeout=7000):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        ctx = await browser.new_context()
        page = await ctx.new_page()
        await page.goto(url, wait_until="networkidle")

        tex = page.locator("textarea[placeholder*='এখানে']").first
        if await tex.count() == 0:
            tex = page.locator("textarea").first
        await tex.click()
        await tex.fill(message)

        handle = await tex.element_handle()
        await handle.evaluate("(el)=>{ el.dispatchEvent(new Event('input',{bubbles:true})); el.blur(); }")

        send_btn = page.locator('button:has-text("Send Letter")').first
        if await send_btn.count() > 0:
            await send_btn.click()
        else:
            await page.keyboard.press("Enter")

        try:
            confirmation = await page.wait_for_selector("text=/sent|thanks|delivered|success|submitted|thank you/i", timeout=confirm_timeout)
            print("Confirmation element detected:", await confirmation.inner_text())
            ok = True
        except Exception:
            ok = False

        try:
            cur_val = await page.locator("textarea[placeholder*='এখানে']").input_value()
            if cur_val.strip() == "":
                print("Textarea is empty -> likely sent.")
                ok = True
        except Exception:
            pass

        await page.screenshot(path="confirm_check_snapshot.png", full_page=True)
        print(f"Saved confirm_check_snapshot.png; result ok = {ok}")

        await ctx.close()
        await browser.close()
        return ok

async def loop_sender():
    global num
    while True:
        ok = await send_and_wait_for_confirmation(PROFILE_URL, MESSAGE_TEXT, headless=HEADLESS)
        print(f"Final result: {ok}")
        if ok:
            num += 1
            print(f"Message #{num} sent successfully.")
        if num >= 450:
            print("Reached 450 messages. Stopping.")
            break
        await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(loop_sender())