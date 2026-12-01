"""Assemble la voix off sur les marques reelles du tournage, puis remuxe la video.

Le tournage ecrit docs/video_marks.json (instant de chaque scene) et la synthese
ecrit docs/voice_timing.json (duree de chaque WAV). On place chaque WAV a sa
marque, on complete en silence, puis ffmpeg remplace la piste son de video.mp4.
"""
import json
import pathlib
import subprocess
import wave

ROOT = pathlib.Path(__file__).resolve().parent.parent
VOICE = ROOT / "docs" / "voice"
MARKS = ROOT / "docs" / "video_marks.json"
TIMING = ROOT / "docs" / "voice_timing.json"
TRACK = ROOT / "data" / "voice_track.wav"
VIDEO = ROOT / "video.mp4"


def lire(path):
    with wave.open(str(path), "rb") as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, 24000):
            raise SystemExit(f"{path.name}: format inattendu, attendu mono 16 bits 24 kHz")
        return f.readframes(f.getnframes())


def duree_video():
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(VIDEO)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def main():
    marks = json.loads(MARKS.read_text(encoding="utf-8"))
    timing = json.loads(TIMING.read_text(encoding="utf-8"))
    total = duree_video()
    silence = b"\x00\x00" * int(24000 * total)
    piste = bytearray(silence)

    for mark in marks:
        cle = mark["key"]
        if cle not in timing:
            continue
        audio = lire(VOICE / f"{cle}.wav")
        debut = int(mark["t"] * 24000) * 2
        if debut + len(audio) > len(piste):
            piste.extend(b"\x00\x00" * (debut + len(audio) - len(piste)))
        piste[debut:debut + len(audio)] = audio
        print(f"{cle:9} a {mark['t']:6.1f} s  ({timing[cle]:5.1f} s)")

    with wave.open(str(TRACK), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(24000)
        f.writeframes(bytes(piste))

    muet = VIDEO.with_name("video_muet.mp4")
    VIDEO.replace(muet)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(muet), "-i", str(TRACK),
        "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", str(VIDEO)], check=True)
    print(f"video: {duree_video():5.1f} s -> {VIDEO.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
