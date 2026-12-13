from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for width in [1280, 375]:
        t = b.new_page(viewport={"width": width, "height": 820})
        t.set_default_timeout(3000)
        t.on("pageerror", lambda e: print(e))
        t.route("https://**/*", lambda route: route.abort())
        t.goto("http://127.0.0.1:8766", wait_until="domcontentloaded")
        click = lambda x: t.get_by_text(x, exact=False).first.click()
        click("Подобрать фильм")
        click("Начать свайпы")
        t.wait_for_function("page==='deck'")
        for i in range(5):
            t.keyboard.press("ArrowRight")
            t.wait_for_function("!busy")
        assert t.locator("dialog").is_visible()
        click("Турнир")
        t.wait_for_function("page==='battle'")
        t.reload(wait_until="domcontentloaded")
        t.wait_for_function("page==='battle'")
        t.wait_for_function(
            "document.querySelector('.duel img').naturalWidth>0 && document.querySelector('.duel img').src.endsWith('fallback.svg')"
        )
        for i in range(4):
            assert t.locator(".steps progress").evaluate("p=>[p.value,p.max]") == [i, 4]
            t.keyboard.press("ArrowLeft")
            t.wait_for_function("!busy")
        assert t.evaluate("page") == "winner"
        assert t.locator(".steps progress").evaluate("p=>p.position") == 1
        print(
            width,
            t.evaluate("document.body.scrollWidth"),
            t.locator("footer").inner_text(),
        )
        click("Повторить турнир")
        r = t.locator(".duel").bounding_box()
        t.mouse.move(width / 2, r["y"] + 12)
        t.mouse.down()
        t.mouse.move(width / 2 + 90, r["y"] + 12)
        t.mouse.up()
        t.wait_for_function("!busy")
        assert t.evaluate("s.round.length") == 4
