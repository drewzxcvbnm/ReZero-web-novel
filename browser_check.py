"""Optional end-to-end smoke test with Playwright and system Chromium."""

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium")
    page = browser.new_page(viewport={"width": 1320, "height": 920})
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)

    def offline(route):
        if route.request.url.startswith("http://127.0.0.1:7270/"):
            route.continue_()
        else:
            errors.append(route.request.url)
            route.abort()

    page.route("**/*", offline)
    page.goto("http://127.0.0.1:7270/")
    page.wait_for_selector("#paper h1")
    page.wait_for_timeout(500)
    assert page.eval_on_selector("#paper", "e=>getComputedStyle(e).fontSize") == "22px"
    page.screenshot(path="data/reader.png")
    page.click("#compare")
    page.wait_for_selector("#reference h1")
    assert "洗礼" in page.inner_text("#reference h1")
    page.screenshot(path="data/compare.png")
    page.click("#closeRef")
    page.click("#paper img")
    page.click("#viewer button")
    page.click("#bookmark")
    page.evaluate('document.querySelector("#primary").scrollTop=5600')
    page.wait_for_timeout(250)

    def place():
        return page.evaluate('JSON.parse(localStorage.getItem("rezero.place.498"))')

    old = place()
    assert old["fraction"] > 0
    page.reload()
    page.wait_for_selector("#paper h1")
    page.wait_for_timeout(500)
    assert abs(page.eval_on_selector("#primary", "e=>e.scrollTop") - 5600) < 5
    page.click("#type")
    page.click("[data-theme=sepia]")
    page.locator("#size").fill("26")
    page.click("#illustrations")
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)
    assert abs(place()["index"] - old["index"]) <= 1
    page.screenshot(path="data/sepia.png")
    page.click("#next")
    page.wait_for_selector('#paper h1:text("Animal Tracking")')
    page.click("#contents")
    page.click("#saved")
    assert page.locator("#results button").count() == 1
    page.click("#results button")
    page.wait_for_selector('#paper h1:text("Baptism")')
    page.click("#type")
    page.click("#reset")
    page.keyboard.press("Escape")
    page.click("#contents")
    page.screenshot(path="data/contents.png")
    page.fill("#search", "54B")
    page.click("#results button")
    page.wait_for_selector('#paper h1:text("Covering")')
    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_timeout(400)
    page.screenshot(path="data/mobile.png")
    page.click("#compare")
    page.wait_for_selector("#reference h1")
    page.click("#closeRef")
    page.click("#infoButton")
    assert "library/english/" in page.inner_text("#sources")
    page.keyboard.press("Escape")
    page.click("#contents")
    page.select_option("#arc", "10")
    page.check("#extras")
    page.locator("#results button").last.click()
    page.wait_for_selector("#paper[lang=ja] h1")
    assert page.is_disabled("#next") and page.is_disabled("#compare")
    assert "missing" not in page.inner_text("#paper")
    page.click("#contents")
    page.uncheck("#extras")
    page.locator("#results button").last.click()
    page.wait_for_selector("#paper[lang=en] h1")
    page.click("#compare")
    assert page.inner_text("#jpPaper h1")
    assert not errors, errors
    print("Browser checks passed")
    browser.close()
