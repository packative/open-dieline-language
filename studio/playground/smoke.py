"""Run against a locally served site with a browser automation installation."""
import os
import sys

from playwright.sync_api import sync_playwright


def download(page):
    with page.expect_download() as event:
        page.get_by_text("Download DXF", exact=True).click()
    data = event.value.path().read_text()
    assert "ENTITIES" in data
    return data


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(accept_downloads=True)
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    page.goto(sys.argv[1])
    page.get_by_text("Open playground", exact=True).first.click()
    page.wait_for_selector(".badge.success")
    original = download(page)
    page.locator(".params input").first.fill("127")
    page.wait_for_function("() => document.querySelector('.badge.success') === null")
    page.wait_for_selector(".badge.success")
    assert download(page) != original
    page.locator(".cm-content").first.click()
    page.keyboard.press("ControlOrMeta+a")
    page.keyboard.type("broken")
    page.wait_for_selector(".badge.destructive")
    assert page.get_by_text("Download DXF").is_disabled()
    options = page.locator(".appbar select option").all()[1:]
    assert len(options) >= 12
    for option in options:
        page.locator(".appbar select").select_option(option.get_attribute("value"))
        page.wait_for_selector(".badge.success")
        download(page)
    assert not any("/api/" in url for url in requests)
    browser.close()
