"""Genere la voix off de la video, un WAV par paragraphe de docs/narration.md.

Chaque paragraphe est decoupe en phrases synthetisees separement, avec une vitesse et
une hauteur legerement variables et une respiration entre les phrases : c'est ce qui
evite le debit monocorde d'une lecture continue.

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
import subprocess
import sys
import tempfile
import wave

sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent.parent
NARRATION = ROOT / "docs" / "narration.md"
OUT = ROOT / "docs" / "voice"
TIMING = ROOT / "docs" / "voice_timing.json"
MODEL = "tts_models/multilingual/multi-dataset/xtts_v2"

# L'ordre des paragraphes parles fixe l'ordre des scenes de la video.
KEYS = ["titre", "accueil", "n1", "n0", "n3", "n2", "resultats"]
ACRONYMES = {"RRF": "R R F", "NVD": "N V D", "CWE": "C W E", "NIST": "NIST"}

# Respiration entre deux phrases, selon la ponctuation qui ferme la precedente.
PAUSE = {":": 0.30, "?": 0.42, "!": 0.40, ".": 0.26}
# Variations appliquees phrase par phrase : vitesse, puis hauteur (rapport de frequence).
VITESSES = [1.0, 1.04, 0.98, 1.01, 0.96, 1.05, 0.99, 1.02]
HAUTEURS = [1.0, 1.012, 0.994, 1.006, 0.998]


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


def phrases(texte):
    """Decoupe en phrases gardant la ponctuation finale, pour placer les respirations."""
    morceaux = re.split(r"(?<=[.!?])\s+", texte.strip())
    return [m.strip() for m in morceaux if m.strip()]


def modele(gpu=True):
    from TTS.api import TTS

    return TTS(MODEL).to("cuda" if gpu else "cpu")


def duree(path):
    with wave.open(str(path), "rb") as f:
        return f.getnframes() / f.getframerate()


def lire(path):
    with wave.open(str(path), "rb") as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, 24000):
            raise SystemExit(f"{path.name}: format inattendu, attendu mono 16 bits 24 kHz")
        return f.readframes(f.getnframes())


def changer_hauteur(src, dst, rapport):
    """Deplace la hauteur d'un rapport donne sans changer la duree."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af",
                    f"asetrate=24000*{rapport},aresample=24000,atempo={1 / rapport:.6f}",
                    str(dst)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speaker")
    ap.add_argument("--speaker-wav")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--speakers", help="liste separee par des virgules pour --sample")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--speed", type=float, default=0.95)
    ap.add_argument("--plain", action="store_true", help="une synthese par paragraphe, sans respiration")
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
    temporaire = pathlib.Path(tempfile.mkdtemp(prefix="voix_"))
    for cle, texte in paragraphes().items():
        cible = OUT / f"{cle}.wav"
        if args.plain:
            tts.tts_to_file(text=parle(texte), language="fr", speaker=args.speaker,
                            speaker_wav=args.speaker_wav, speed=args.speed, file_path=str(cible))
        else:
            piste = bytearray(b"\x00\x00" * int(0.18 * 24000))  # entree en matiere
            for i, phrase in enumerate(phrases(parle(texte))):
                brut = temporaire / f"{cle}_{i}.wav"
                tts.tts_to_file(text=phrase, language="fr", speaker=args.speaker,
                                speaker_wav=args.speaker_wav,
                                speed=args.speed * VITESSES[i % len(VITESSES)],
                                file_path=str(brut))
                ajuste = temporaire / f"{cle}_{i}_h.wav"
                changer_hauteur(brut, ajuste, HAUTEURS[i % len(HAUTEURS)])
                piste += lire(ajuste)
                fin = phrase.rstrip()[-1]
                piste += b"\x00\x00" * int(PAUSE.get(fin, 0.26) * 24000)
            with wave.open(str(cible), "wb") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(24000)
                f.writeframes(bytes(piste))
        timing[cle] = round(duree(cible), 2)
        print(f"{cle:9} {timing[cle]:5.1f} s")

    TIMING.write_text(json.dumps(timing, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"total    {sum(timing.values()):5.1f} s  -> {TIMING.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
