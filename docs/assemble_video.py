"""Recadre chaque scene de la video en zoom lent, puis recolle le tout.

Un ecran fixe pendant quarante secondes endort ; chaque scene est donc legerement
zoomee (entree sur les scenes paires, sortie sur les impaires) avant d'etre recollee.
Les marques de docs/video_marks.json donnent les points de coupe.
"""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARKS = ROOT / "docs" / "video_marks.json"
VIDEO = ROOT / "video.mp4"
ZOOM = 0.045


def duree(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def main():
    marques = json.loads(MARKS.read_text(encoding="utf-8"))
    source = next((ROOT / "data" / "video_raw").glob("*.webm"))
    total = duree(source)

    coupes = [(m["t"], marques[i + 1]["t"] if i + 1 < len(marques) else total)
              for i, m in enumerate(marques)]
    morceaux = []
    for i, (debut, fin) in enumerate(coupes):
        d = fin - debut
        if i % 2 == 0:
            echelle = f"1280*(1+{ZOOM}*min(t/{d:.2f},1))"
        else:
            echelle = f"1280*(1+{ZOOM}-{ZOOM}*min(t/{d:.2f},1))"
        morceaux.append(
            f"[0:v]trim=start={debut:.2f}:end={fin:.2f},setpts=PTS-STARTPTS,"
            f"scale=w='{echelle}':h=-2:eval=frame:flags=lanczos,"
            f"crop=1280:720:x='(iw-ow)/2':y='(ih-oh)/2',setsar=1,fps=30[v{i}]")
    filtres = ";".join(morceaux) + ";" + "".join(f"[v{i}]" for i in range(len(coupes))) \
        + f"concat=n={len(coupes)}:v=1:a=0[out]"

    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source),
                    "-filter_complex", filtres, "-map", "[out]",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "21",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(VIDEO)], check=True)
    print(f"{len(coupes)} scenes recollees -> {VIDEO.name} ({duree(VIDEO):5.1f} s)")


if __name__ == "__main__":
    main()
