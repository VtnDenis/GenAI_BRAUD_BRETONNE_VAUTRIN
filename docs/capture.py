"""Capture deux ecrans de l'interface pour le rapport: agent a outils et confirmation."""
import pathlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
Q1 = "Quelles versions de ClearPass Policy Manager sont affectees par CVE-2024-26297 ?"
Q2 = "Envoie une alerte a l'equipe pour CVE-2024-26297, sa gravite justifie une action immediate."


def settle(page, pause=2500):
    last, still = "", 0
    while still < 2000:
        page.wait_for_timeout(500)
        text = page.inner_text("body")
        still = still + 500 if text == last else 0
        last = text
    page.wait_for_timeout(pause)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800}, locale="fr-FR")
        page.goto("http://localhost:8000", wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.click("text=N2")
        page.wait_for_timeout(800)
        page.fill("#chat-input", Q1)
        page.press("#chat-input", "Enter")
        settle(page)
        for button in page.query_selector_all("button"):
            if (button.inner_text() or "").strip().startswith("Utilise"):
                button.click()
                break
        page.wait_for_timeout(1200)
        page.screenshot(path=str(DOCS / "ui_n2.png"))
        page.fill("#chat-input", Q2)
        page.press("#chat-input", "Enter")
        page.wait_for_selector("text=Autoriser", timeout=120000)
        page.wait_for_timeout(1500)
        page.screenshot(path=str(DOCS / "ui_confirmation.png"))
        page.click("text=Refuser")
        settle(page)
        browser.close()
    print("captures ok")


if __name__ == "__main__":
    main()
