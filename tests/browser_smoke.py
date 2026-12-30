"""Browser smoke test for a running local app, with no inference or saved user data."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright


def exercise(page, folder):
    page.goto("http://127.0.0.1:7877", wait_until="domcontentloaded")
    page.wait_for_selector("#story-form")

    def click(name):
        page.locator(f'[data-do="{name}"]:visible').first.click()

    for width in (320, 390, 840, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator('[data-do="voice"] span').is_visible()
        sample = page.locator("#sample-label").bounding_box()
        assert sample["y"] + sample["height"] <= 800

    for language in ("en", "de", "es", "fr", "it", "pt", "da"):
        page.locator("#book-language").select_option(language)
        cover = page.locator("#sample-title")
        assert cover.get_attribute("lang") == language
        title = cover.text_content()
        click("sample")
        page.wait_for_selector("#read-view")
        assert page.locator("#book-title").text_content() == title
        assert page.locator("#page-words").get_attribute("lang") == language
        if language != "da":
            click("home")

    click("listen")
    page.wait_for_function(
        'document.querySelector("#position").innerText.includes("2 of 4")', timeout=30000
    )
    click("listen")
    page.keyboard.press("ArrowRight")
    assert "3 of 4" in page.locator("#position").inner_text()
    click("shelf")
    assert page.locator('[data-do="resume"]').is_hidden()
    click("home")
    click("sample")
    page.wait_for_selector("#read-view")
    click("save")
    page.wait_for_function('document.querySelector("[data-do=save]").innerText.includes("Saved")')
    with page.expect_download() as saved:
        click("download")
    output = Path(folder) / "story.html"
    saved.value.save_as(output)
    page.reload()
    page.wait_for_selector("#story-form")
    click("shelf")
    page.locator("#saved-books article button").first.click()
    page.wait_for_selector("#read-view")
    assert page.locator("#page-words").get_attribute("lang") == "da"
    page.context.set_offline(True)
    page.goto(output.as_uri())
    assert page.locator("section").count() == page.locator("audio").count() == 4
    assert page.evaluate("Array.from(document.images).every(i => i.naturalWidth > 0)")
    page.evaluate("document.querySelector('audio').play()")
    page.wait_for_function("document.querySelector('audio').currentTime > 0.1")


if __name__ == "__main__":
    with sync_playwright() as pw, TemporaryDirectory() as directory:
        browser = pw.chromium.launch(channel="chrome" if "--chrome" in sys.argv else "chromium")
        exercise(browser.new_page(), directory)
        browser.close()
        print("Reader, shelf, automatic narration and offline export passed.")
