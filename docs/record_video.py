"""Filme la demonstration: pages de titre, parcours N1/N0/N3/N2 dans Chainlit, figure."""
import pathlib
import shutil
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "video_raw"
SLIDES = ROOT / "docs" / "slides"
Q1 = "Quelle est la gravite de CVE-2024-26297 et quelles versions sont affectees ?"
Q2 = "Envoie une alerte a l'equipe pour CVE-2024-26297, sa gravite justifie une action immediate."


def settle(page, pause=11000, timeout=120000):
    """Attend que le texte du chat arrete de grandir, puis laisse le temps de lire."""
    last, still = "", 0
    waited = 0
    while waited < timeout:
        page.wait_for_timeout(500)
        waited += 500
        text = page.inner_text("body")
        if text == last:
            still += 500
        else:
            still, last = 0, text
        if still >= 2000:
            break
    page.wait_for_timeout(pause)


def scroll_bottom(page):
    page.evaluate("""() => {
        const boxes = [...document.querySelectorAll('div')].filter(
            (e) => e.scrollHeight > e.clientHeight + 80 && e.clientHeight > 300);
        boxes.forEach((e) => { e.scrollTop = e.scrollHeight; });
        window.scrollTo(0, document.body.scrollHeight);
    }""")


def footers(page):
    return page.evaluate("() => document.body.innerText.split('micro-dollars').length - 1")


def wait_footer(page, before, hold=16000):
    page.wait_for_function(
        "n => document.body.innerText.split('micro-dollars').length - 1 > n",
        arg=before, timeout=180000)
    page.wait_for_timeout(hold)
    scroll_bottom(page)


def ask(page, question, hold=16000):
    before = footers(page)
    page.fill("#chat-input", question)
    page.press("#chat-input", "Enter")
    wait_footer(page, before, hold)


def main():
    if RAW.exists():
        shutil.rmtree(RAW)
    RAW.mkdir(parents=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 720}, locale="fr-FR",
                                  record_video_dir=str(RAW), record_video_size={"width": 1280, "height": 720})
        page = ctx.new_page()
        page.goto((SLIDES / "titre.html").as_uri())
        page.wait_for_timeout(6500)
        page.goto("http://localhost:8000", wait_until="networkidle")
        page.wait_for_timeout(8000)

        page.click("text=N1")
        page.wait_for_timeout(1200)
        ask(page, Q1)

        page.click("text=N0")
        page.wait_for_timeout(1200)
        ask(page, Q1)

        page.click("text=N3")
        page.wait_for_timeout(1200)
        ask(page, Q1)

        page.click("text=N2")
        page.wait_for_timeout(1200)
        before = footers(page)
        page.fill("#chat-input", Q2)
        page.press("#chat-input", "Enter")
        page.wait_for_selector("text=Autoriser", timeout=120000)
        page.wait_for_timeout(3500)
        page.click("text=Refuser")
        wait_footer(page, before, hold=20000)

        page.goto((SLIDES / "resultats.html").as_uri())
        page.wait_for_timeout(40000)
        video = page.video
        path = video.path() if video else None
        ctx.close()
        browser.close()
    print("raw:", path)


if __name__ == "__main__":
    main()
