"""Run from the repository root. No GPU or Windows installation required."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_page(page, base, language):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.set_default_timeout(12000)
    page.goto(base + ("en.html" if language == "en" else ""))
    assert page.locator("html").get_attribute("lang") == language
    for link in page.locator('a[href^="#"]').all():
        assert page.locator(link.get_attribute("href")).count() == 1
    results = json.loads(Path("benchmarks/results.json").read_text(encoding="utf8"))
    assert page.locator("#rows tr").count() == len(results["results"]) == 4
    for row in results["results"]:
        key = f'{row["mode"]}-{row["scale"]}'
        texts = page.locator(f'[data-result="{key}"] td').all_text_contents()
        values = [float(t.split()[0].replace(",", ".")) for t in texts]
        assert values == [row["median_s"], row["psnr_db"][0], row["bicubic_db"]]

    for width in (320, 360, 390, 600, 768, 821, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.locator("button").evaluate_all(
            "buttons => buttons.every(b => b.scrollWidth <= b.clientWidth + 1)"
        ), width
        if width not in (360, 1440):
            continue
        for scale in ("1", "2", "3"):
            page.click(f'[data-size="{scale}"]')
            assert page.locator("#arte").get_attribute("data-scale") == scale
        for key in ("fast-2", "normal-2", "normal-3", "fast-3"):
            page.click(f'[data-sample="{key}"]')
            page.wait_for_selector(f'[data-sample="{key}"][aria-pressed=true]')
            assert key in page.locator("#after").get_attribute("src")
            page.locator("#after").evaluate("img => img.decode()")
            assert page.locator("#after").evaluate("img => img.naturalWidth") == 1080
            assert page.locator("#before").evaluate("img => img.naturalWidth") == 1080 // int(key[-1])
        for detail in ("all", "leaf", "bill", "eye"):
            page.click(f'button[data-detail="{detail}"]')
            assert page.locator(".split").get_attribute("data-detail") == detail
        for key, value in (("Home", "0%"), ("End", "100%")):
            page.locator("input[type=range]").press(key)
            assert page.locator(".split").evaluate("s => s.style.getPropertyValue('--cut')") == value
        for theme in ("escuro", "claro"):
            page.click(f'[data-theme="{theme}"]')
            assert theme in page.locator("#preview").get_attribute("src")
        for trigger, panel in ((".intro .legal", "#aviso"), ("#abrir-guia", "#guia")):
            page.click(trigger)
            assert page.locator(panel).is_visible()
            page.keyboard.press("Escape")
            assert page.locator(panel).is_hidden()
        page.click('a[href="#requisitos"]')
        assert page.locator("#requisitos").get_attribute("open") is not None
    page.click(".language")
    page.wait_for_function("lang => document.documentElement.lang !== lang", arg=language)
    assert page.url.endswith("#requisitos"), page.url
    assert not errors, errors
    print(language, "OK")


if __name__ == "__main__":
    handler = partial(Handler, directory="docs")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as driver:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = driver.chromium.launch()
        for lang in ("pt-BR", "en"):
            tab = browser.new_page()
            check_page(tab, f"http://127.0.0.1:{server.server_port}/", lang)
            tab.close()
        browser.close()
        server.shutdown()
