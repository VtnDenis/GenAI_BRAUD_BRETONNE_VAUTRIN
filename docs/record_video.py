"""Filme la demonstration et note l'instant de chaque scene.

Les durees de docs/voice_timing.json fixent combien de temps l'ecran reste sur chaque
scene, et docs/video_marks.json garde les instants reels du tournage (la generation
prend 2 s ou 30 s selon la question, un calcul theorique derive). Des incrustations
(bandeau bas, badge de niveau) et une frappe visible rendent la demo moins statique.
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

STYLE = """
<style id="ovstyle">
@keyframes ov{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes ovb{from{opacity:0;transform:translateX(-10px)}to{opacity:1;transform:none}}
</style>
"""


def note(cle):
    marques.append({"key": cle, "t": round(time.monotonic() - debut, 2)})


def reste(cle):
    """Temps qu'il reste a tenir pour que la scene dure exactement sa voix off."""
    if cle not in PLAN:
        return 0.0
    depart = next(m["t"] for m in reversed(marques) if m["key"] == cle)
    return PLAN[cle] - (time.monotonic() - debut - depart)


def scene(page, cle, minimum, jalons=()):
    """Tient la scene le temps de sa voix off, jamais moins de minimum secondes.

    jalons : liste (secondes depuis le debut de la scene, nouvelle legende), pour que
    l'image bouge pendant une phrase longue au lieu de rester figee.
    """
    duree = max(minimum, reste(cle))
    depart = time.monotonic()
    for apres, texte in jalons:
        attendre = apres - (time.monotonic() - depart)
        if attendre > 0:
            page.wait_for_timeout(int(attendre * 1000))
        legende(page, texte)
    restant = duree - (time.monotonic() - depart)
    if restant > 0:
        page.wait_for_timeout(int(restant * 1000))


def incruste(page):
    """Ajoute le calque d'incrustations (badge de niveau et bandeau bas)."""
    page.add_style_tag(content=STYLE)
    page.evaluate("""() => {
        if (document.getElementById('ovlay')) return;
        const lay = document.createElement('div');
        lay.id = 'ovlay';
        lay.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:99999';
        document.body.appendChild(lay);
    }""")


def badge(page, texte):
    page.evaluate("""(t) => {
        const old = document.getElementById('ovbadge');
        if (old) old.remove();
        const b = document.createElement('div');
        b.id = 'ovbadge';
        b.textContent = t;
        b.style.cssText = 'position:fixed;top:30px;left:26px;z-index:100000;pointer-events:none;'
            + 'background:rgba(15,22,32,.88);border:1px solid #2a3a4d;border-radius:8px;'
            + 'padding:9px 16px;font:600 17px Segoe UI,sans-serif;color:#9ec9ef;'
            + 'letter-spacing:.02em;animation:ovb .5s ease both';
        document.body.appendChild(b);
    }""", texte)


def legende(page, texte):
    page.evaluate("""(t) => {
        const old = document.getElementById('ovcap');
        if (old) old.remove();
        const d = document.createElement('div');
        d.id = 'ovcap';
        d.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:100000;pointer-events:none;'
            + 'background:linear-gradient(180deg,rgba(15,22,32,0),rgba(15,22,32,.94) 45%);'
            + 'padding:60px 44px 26px;font:400 21px/1.4 Segoe UI,sans-serif;color:#dbe6f2';
        d.innerHTML = '<span style="display:inline-block;border-left:4px solid #5aa9e6;'
            + 'padding-left:15px;animation:ov .6s ease both">' + t + '</span>';
        document.body.appendChild(d);
    }""", texte)


def effacer(page):
    page.evaluate("""() => {
        for (const id of ['ovbadge', 'ovcap']) {
            const e = document.getElementById(id);
            if (e) e.remove();
        }
    }""")


def glisser(page):
    """Descend en douceur jusqu'au dernier message, plutot qu'un saut sec."""
    for _ in range(5):
        page.mouse.wheel(0, 260)
        page.wait_for_timeout(120)


def footers(page):
    return page.evaluate("() => document.body.innerText.split('micro-dollars').length - 1")


def attendre_reponse(page, avant, lecture=2200):
    page.wait_for_function(
        "n => document.body.innerText.split('micro-dollars').length - 1 > n",
        arg=avant, timeout=180000)
    page.wait_for_timeout(lecture)
    glisser(page)


def pose_question(page, texte, niveau):
    page.click(f"text={niveau}")
    page.wait_for_timeout(900)
    page.click("#chat-input")
    page.type("#chat-input", texte, delay=26)
    page.wait_for_timeout(400)


def scene_chat(page, texte, cle, niveau, chap, cap, jalons=()):
    badge(page, chap)
    legende(page, cap)
    avant = footers(page)
    note(cle)
    pose_question(page, texte, niveau)
    page.press("#chat-input", "Enter")
    attendre_reponse(page, avant)
    scene(page, cle, 2, jalons)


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

        page.goto((SLIDES / "accueil.html").as_uri())
        note("accueil")
        scene(page, "accueil", 6)

        page.goto("http://localhost:8000", wait_until="networkidle")
        page.wait_for_timeout(2000)
        incruste(page)

        scene_chat(page, Q1, "n1", "N1", "N1 · recherche hybride",
                   "BM25 pour les mots, vecteurs pour le sens, fusion RRF : cinq fiches, une réponse citée",
                   [(19, "Chaque affirmation renvoie à sa fiche : [CVE-2024-26297] se vérifie en trois secondes"),
                    (34, "Gravité 7,2, corrigée à partir de 6.9.13 : la réponse est checkable, pas seulement plausible")])
        scene_chat(page, Q1, "n0", "N0", "N0 · modèle seul",
                   "Aucune fiche, aucune recherche : le modèle répond de mémoire",
                   [(9, "Il refuse plutôt que d'inventer un score : le bon réflexe, mais aucune réponse")])
        scene_chat(page, Q1, "n3", "N3", "N3 · reclassement",
                   "Dix fiches relues par un second modèle, trois gardées, aucune question de plus",
                   [(14, "Même réponse, même coût de lecture : 67 % plus cher pour zéro point de plus")])

        badge(page, "N2 · agent à outils")
        legende(page, "L'agent enchaîne lui-même les outils, une action par tour")
        avant = footers(page)
        note("n2")
        page.click("text=N2")
        page.wait_for_timeout(900)
        page.click("#chat-input")
        page.type("#chat-input", Q2, delay=26)
        page.wait_for_timeout(400)
        page.press("#chat-input", "Enter")
        page.wait_for_selector("text=Autoriser", timeout=120000)
        legende(page, "Action irréversible : le système s'arrête et demande l'autorisation")
        # La boite reste ouverte jusqu'a la phrase « Autoriser, ou refuser ? » de la voix.
        ecoule = time.monotonic() - debut - marques[-1]["t"]
        page.wait_for_timeout(int(max(3.0, 0.86 * PLAN["n2"] - ecoule) * 1000))
        page.click("text=Refuser")
        attendre_reponse(page, avant)
        legende(page, "Rien n'est envoyé sans ce clic : le garde-fou est dans le code, pas dans le prompt")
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
    print("marques:", [(m["key"], m["t"]) for m in marques])


if __name__ == "__main__":
    main()
