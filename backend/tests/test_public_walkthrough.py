"""Exercise the public build with its real fixture PDFs and public verification route."""

import socket
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import expect, sync_playwright

from app.public_coverage import router as coverage_router
from app.public_review import router

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


@pytest.fixture(scope="module")
def walkthrough_origin():
    dist = FRONTEND / "dist"
    assert (dist / "index.html").exists(), "Build the frontend before the browser tests"
    app = FastAPI()
    app.include_router(router)
    app.include_router(coverage_router)

    @app.get("/demo")
    def demo():
        return FileResponse(dist / "index.html")

    app.mount("/", StaticFiles(directory=dist, html=True))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(timeout=10)


def exercise(page, origin, width):
    errors, network, failures, popups = [], [], [], []
    page.on(
        "console",
        lambda message: (
            errors.append((message.text, message.location.get("url")))
            if message.type == "error"
            else None
        ),
    )
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on(
        "response",
        lambda r: network.append((urlsplit(r.url).path, r.request.method, r.status)),
    )
    page.on("requestfailed", lambda r: failures.append((r.url, r.failure)))
    page.on("popup", lambda _: popups.append(True))

    def step(name):
        link = page.get_by_role("navigation", name="Local workflow steps").get_by_role(
            "link", name=name
        )
        changed = link.get_attribute("aria-current") != "step"
        link.focus()
        page.keyboard.press("Enter")
        if changed:
            expect(page.locator(".walk-panel h2:visible").first).to_be_focused()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.goto(origin + "/demo")
    page.get_by_role("link", name="Local walkthrough").click()
    expect(page.get_by_role("heading", name="Supplier dashboard")).to_be_visible()
    assert (
        'navigation "Local workflow steps"' in page.get_by_role("main").aria_snapshot()
    )
    step("1. Dashboard")
    expect(page.get_by_text("Awaiting bank letter", exact=True)).to_be_visible()
    step("4. Review findings")
    expect(
        page.get_by_text("The bank-holder check needs two documents.", exact=False)
    ).to_be_visible()
    navigation = page.get_by_role("navigation", name="Local workflow steps")
    navigation.get_by_role("link", name="1. Dashboard").focus()
    page.keyboard.press("Tab")
    expect(navigation.get_by_role("link", name="2. Upload a PDF")).to_be_focused()
    page.keyboard.press("Enter")
    expect(
        page.get_by_role("heading", name="Attach a sample bank letter")
    ).to_be_focused()
    page.keyboard.press("Tab")
    edition = page.get_by_role("combobox", name="Bank letter edition")
    expect(edition).to_be_focused()
    page.keyboard.press("s")
    expect(edition).to_have_value("scan")
    page.keyboard.press("Tab")
    expect(page.get_by_role("button", name="Use sample PDF")).to_be_focused()
    edition.select_option("original")
    selector = page.get_by_label("Choose a sample PDF")
    for name, mime, data, expected in (
        ("wrong.txt", "text/plain", b"example", "Choose a PDF file"),
        ("fake.pdf", "application/pdf", b"unrecognized file", "PDF header"),
        (
            "private.pdf",
            "application/pdf",
            b"%PDF-1.4 fictional unknown sample",
            "stayed on your device",
        ),
        ("large.pdf", "application/pdf", bytes(5 * 1024**2 + 1), "5 MiB"),
    ):
        selector.set_input_files({"name": name, "mimeType": mime, "buffer": data})
        expect(page.get_by_role("alert")).to_contain_text(expected)
    page.get_by_role("button", name="Use sample PDF").click()
    expect(page.get_by_role("status")).to_contain_text("Original letter attached")
    step("3. Inspect extraction")
    page.get_by_text("Inspect source · page 1", exact=True).first.click()
    expect(
        page.get_by_text("Legal name: Orchid Metal Works Ltd", exact=True)
    ).to_be_visible()
    with page.expect_download() as exhibit:
        page.get_by_role("link", name="Download source PDF").first.click()
    assert exhibit.value.suggested_filename == "registration.pdf"
    assert exhibit.value.path().read_bytes().startswith(b"%PDF-")
    step("4. Review findings")
    expect(page.get_by_role("heading", name="Account holder mismatch")).to_be_visible()
    page.get_by_role("button", name="Run live verification").click()
    with page.expect_download() as result:
        page.get_by_role("link", name="Download evidence note").click(timeout=95000)
    note = result.value.path().read_text()
    assert "original.pdf" in note and "registration.pdf" in note and "verify/4" in note
    step("1. Dashboard")
    expect(
        page.get_by_text("Account holder mismatch", exact=True).first
    ).to_be_visible()
    page.go_back()
    expect(page.get_by_role("link", name="Download evidence note")).to_be_visible()
    page.go_forward()
    expect(page.get_by_role("heading", name="Supplier dashboard")).to_be_visible()
    step("4. Review findings")
    page.reload()
    expect(page.get_by_role("heading", name="Account holder mismatch")).to_be_visible()
    expect(page.get_by_role("link", name="Download evidence note")).to_have_count(0)
    step("2. Upload a PDF")
    sample = FRONTEND / "public/demo/packet/corrected.pdf"
    if width == 390:
        selector.set_input_files(sample)
    else:
        transfer = page.evaluate_handle(
            """bytes => {
          const data = new DataTransfer();
          data.items.add(new File([new Uint8Array(bytes)], 'corrected.pdf', {type:'application/pdf'}));
          return data;
        }""",
            list(sample.read_bytes()),
        )
        page.locator(".walk-drop").dispatch_event("drop", {"dataTransfer": transfer})
    expect(page.get_by_role("status")).to_contain_text("Corrected letter attached")
    step("4. Review findings")
    expect(page.get_by_role("heading", name="Account holder matches")).to_be_visible()
    if width == 1440:
        for edition in ("scan", "pending"):
            step("2. Upload a PDF")
            page.get_by_label("Bank letter edition").select_option(edition)
            page.get_by_role("button", name="Use sample PDF").click()
            expect(page.get_by_role("status")).to_contain_text("attached to the demo")
            step("3. Inspect extraction")
            expect(
                page.get_by_text("Human review required.", exact=False)
            ).to_be_visible()
            step("4. Review findings")
            expect(
                page.get_by_role("heading", name="Account holder unconfirmed")
            ).to_be_visible()
            page.get_by_role("button", name="Run live verification").click()
            expect(
                page.get_by_role("link", name="Download evidence note")
            ).to_be_visible(timeout=95000)
    assert page.locator(".walk img").count() == 0 and not popups
    assert all(method == "GET" and status < 400 for _, method, status in network), (
        network
    )
    assert all(
        path.startswith("/api/v1/public/review/")
        for path, _, _ in network
        if path.startswith("/api/")
    )
    assert not errors and not failures, (errors, failures)


@pytest.mark.parametrize("width", [390, 768, 1024, 1280, 1440])
def test_interactive_public_walkthrough(walkthrough_origin, width):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        try:
            exercise(
                browser.new_page(viewport={"width": width, "height": 900}),
                walkthrough_origin,
                width,
            )
        finally:
            browser.close()


@pytest.mark.parametrize("javascript", [True, False])
def test_coverage_form_submits_and_recovers_locally(walkthrough_origin, javascript):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        try:
            page = browser.new_page(java_script_enabled=javascript)
            page.goto(walkthrough_origin + "/coverage.html")
            values = {
                "policy_start": "2028-02-28",
                "policy_end": "2028-02-29",
                "work_start": "2028-02-29",
                "work_end": "2028-03-01",
            }
            for name, value in values.items():
                page.locator(f'[name="{name}"]').fill(value)
            page.get_by_role("button", name="Check work dates").press("Enter")
            expect(
                page.get_by_text("1 of 2 scheduled days", exact=False)
            ).to_be_visible()
            if not javascript:
                page.get_by_role("link", name="Check another work period").click()
                for name, value in values.items():
                    page.locator(f'[name="{name}"]').fill(value)
            page.locator('[name="work_end"]').fill("2028-02-29")
            page.get_by_role("button", name="Check work dates").press("Enter")
            expect(page.get_by_role("heading", name="Work dates fit")).to_be_visible()
        finally:
            browser.close()
