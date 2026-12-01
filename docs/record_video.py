"""Filme la demonstration et note l'instant de chaque scene.

Les durees de docs/voice_timing.json fixent combien de temps l'ecran reste sur
chaque scene, et docs/video_marks.json garde les instants reels du tournage
(la generation prend 2 s ou 30 s selon la question, un calcul theorique derive).
"""
import json
import pathlib
import shutil
import time

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "video_raw"
SLIDES = ROOT / "docs" / "slides"
TIMING = ROOT / "docs" / "voice_timing.json"
MARKS = ROOT / "docs" / "video_marks.json"
Q1 = "Quelle est la gravite de CVE-2024-26297 et quelles versions sont affectees ?"
Q2 = "Envoie une alerte a l'equipe pour CVE-2024-26297, sa gravite justifie une action immediate."

marques = []
debut = 0.0
PLAN = {}


def note(cle):
    marques.append({"key": cle, "t": round(time.monotonic() - debut, 2)})


def reste(cle):
    """Temps qu'il reste a tenir pour que la scene dure exactement sa voix off."""
    if cle not in PLAN:
        return 0.0
    depart = next(m["t"] for m in reversed(marques) if m["key"] == cle)
    return PLAN[cle] - (time.monotonic() - debut - depart)


def scroll_bottom(page):
    page.evaluate("""() => {
        const boxes = [...document.querySelectorAll('div')].filter(
            (e) => e.scrollHeight > e.clientHeight + 80 && e.clientHeight > 300);
        boxes.forEach((e) => { e.scrollTop = e.scrollHeight; });
        window.scrollTo(0, document.body.scrollHeight);
    }""")


def footers(page):
    return page.evaluate("() => document.body.innerText.split('micro-dollars').length - 1")


def attendre_reponse(page, avant, lecture=3000):
    page.wait_for_function(
        "n => document.body.innerText.split('micro-dollars').length - 1 > n",
        arg=avant, timeout=180000)
    page.wait_for_timeout(lecture)
    scroll_bottom(page)


def scene(page, cle, minimum):
    """Tient la scene le temps de sa voix off, jamais moins de minimum secondes."""
    attente = max(minimum, reste(cle))
    page.wait_for_timeout(int(attente * 1000))


def question(page, texte, cle, niveau):
    page.click(f"text={niveau}")
    page.wait_for_timeout(1200)
    avant = footers(page)
    note(cle)
    page.fill("#chat-input", texte)
    page.press("#chat-input", "Enter")
    attendre_reponse(page, avant)
    scene(page, cle, 2)


def main():
    global debut
    if TIMING.exists():
        PLAN.update(json.loads(TIMING.read_text(encoding="utf-8")))
    if RAW.exists():
        shutil.rmtree(RAW)
    RAW.mkdir(parents=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 720}, locale="fr-FR",
                                  record_video_dir=str(RAW), record_video_size={"width": 1280, "height": 720})
        page = ctx.new_page()
        debut = time.monotonic()
        page.goto((SLIDES / "titre.html").as_uri())
        note("titre")
        scene(page, "titre", 5)

        page.goto("http://localhost:8000", wait_until="networkidle")
        page.wait_for_timeout(2500)
        note("accueil")
        scene(page, "accueil", 6)

        question(page, Q1, "n1", "N1")
        question(page, Q1, "n0", "N0")
        question(page, Q1, "n3", "N3")

        page.click("text=N2")
        page.wait_for_timeout(1200)
        avant = footers(page)
        note("n2")
        page.fill("#chat-input", Q2)
        page.press("#chat-input", "Enter")
        page.wait_for_selector("text=Autoriser", timeout=120000)
        page.wait_for_timeout(3500)
        page.click("text=Refuser")
        attendre_reponse(page, avant)
        scene(page, "n2", 2)

        page.goto((SLIDES / "resultats.html").as_uri())
        note("resultats")
        scene(page, "resultats", 10)

        video = page.video
        path = video.path() if video else None
        ctx.close()
        browser.close()
    MARKS.write_text(json.dumps(marques, indent=2), encoding="utf-8")
    print("raw:", path)
    print("duree filmee: %.1f s" % marques[-1]["t"])


if __name__ == "__main__":
    main()
