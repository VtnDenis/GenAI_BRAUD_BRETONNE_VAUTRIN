"""Genere la voix off de la video, un WAV par paragraphe de docs/narration.md.

Usage:
    python docs/voiceover.py --list                 # liste les voix integrees
    python docs/voiceover.py --sample               # courts extraits de chaque voix
    python docs/voiceover.py --speaker "Damien Black"
    python docs/voiceover.py --speaker-wav ref.wav  # clone une voix de reference
"""
import argparse
import json
import pathlib
import re
import sys
import wave

sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent.parent
NARRATION = ROOT / "docs" / "narration.md"
OUT = ROOT / "docs" / "voice"
TIMING = ROOT / "docs" / "voice_timing.json"
MODEL = "tts_models/multilingual/multi-dataset/xtts_v2"

# L'ordre des paragraphes parlés fixe l'ordre des scènes de la vidéo.
KEYS = ["titre", "accueil", "n1", "n0", "n3", "n2", "resultats"]
ACRONYMES = {"RRF": "R R F", "NVD": "N V D", "CWE": "C W E", "NIST": "NIST"}


def paragraphes():
    spoken = re.findall(r'^"(.*)"$', NARRATION.read_text(encoding="utf-8"), re.M)
    if len(spoken) != len(KEYS):
        raise SystemExit(f"{len(spoken)} paragraphes pour {len(KEYS)} scenes attendues")
    return dict(zip(KEYS, spoken))


def parle(texte):
    """Reecrit ce que la synthese lirait mal a l'oral."""
    texte = texte.replace("CVE-", "CVE ")
    texte = re.sub(r"\b(\d+)\.(\d+)\.(\d+)\b", r"\1 point \2 point \3", texte)
    texte = texte.replace("\u202f", " ").replace("\u00a0", " ")
    texte = re.sub(r"\b(\d{1,3}) (\d{3})\b", r"\1\2", texte)
    for sigle, dit in ACRONYMES.items():
        texte = re.sub(rf"\b{sigle}\b", dit, texte)
    return texte


def modele(gpu=True):
    from TTS.api import TTS

    return TTS(MODEL).to("cuda" if gpu else "cpu")


def duree(path):
    with wave.open(str(path), "rb") as f:
        return f.getnframes() / f.getframerate()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speaker")
    ap.add_argument("--speaker-wav")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--speakers", help="liste separee par des virgules pour --sample")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--speed", type=float, default=0.9)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    tts = modele(not args.cpu)

    if args.list:
        for name in tts.speakers:
            print(name)
        return

    if args.sample:
        phrase = parle("Niveau 2 : un agent qui lit la fiche, vérifie les versions, "
                       "puis demande l'autorisation avant d'envoyer une alerte.")
        dossier = OUT / "samples"
        dossier.mkdir(exist_ok=True)
        choisis = args.speakers.split(",") if args.speakers else tts.speakers
        for name in choisis:
            cible = dossier / (name.replace(" ", "_") + ".wav")
            tts.tts_to_file(text=phrase, language="fr", speaker=name, file_path=str(cible))
            print(f"{duree(cible):5.1f} s  {name}")
        return

    if not (args.speaker or args.speaker_wav):
        raise SystemExit("indique --speaker ou --speaker-wav (ou --list, ou --sample)")

    timing = {}
    for cle, texte in paragraphes().items():
        cible = OUT / f"{cle}.wav"
        tts.tts_to_file(text=parle(texte), language="fr", speaker=args.speaker,
                        speaker_wav=args.speaker_wav, speed=args.speed, file_path=str(cible))
        timing[cle] = round(duree(cible), 2)
        print(f"{cle:9} {timing[cle]:5.1f} s")

    TIMING.write_text(json.dumps(timing, indent=2, ensure_ascii=False), encoding="utf-8")
    total = sum(timing.values())
    print(f"total    {total:5.1f} s  -> {TIMING.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
