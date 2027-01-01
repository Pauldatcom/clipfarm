"""Transform : segment ≤ 60 s recuté en 9:16, sous-titres FR (faster-whisper,
local), hook d'intro TTS FR (edge-tts — appelle le service Microsoft, assumé).

Sortie par source : ``outbox/<clip>.mp4`` + ``outbox/<clip>.json`` (manifest :
URL source, licence, timestamps du segment, hash, params de transformation).
"""

import asyncio
import subprocess
import tempfile
from pathlib import Path

import edge_tts
from faster_whisper import WhisperModel
from PIL import Image, ImageDraw, ImageFont

from clipfarm.config import Config
from clipfarm.manifest import read_json, sha256, write_json
from clipfarm.paths import DOWNLOADS_DIR, MODELS_DIR, OUTBOX_DIR

CANVAS_W, CANVAS_H = 1080, 1920
# ffmpeg 9 a retiré les filtres libass (subtitles/ass) : les sous-titres sont
# rendus en PNG (Pillow) puis superposés avec le filtre overlay.
FONT_PATH = next(
    path for path in (
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    ) if path.exists()
)


def process(config: Config, human_seconds: float = 0.0) -> int:
    """Transforme chaque manifest de ``downloads/`` en clip ; retourne le total."""
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    count = 0
    for manifest_path in sorted(DOWNLOADS_DIR.glob("*.manifest.json")):
        source = read_json(manifest_path)
        clip_id = source["id"]
        dest = OUTBOX_DIR / f"{clip_id}.mp4"
        # Symétrique de l'archive du scrape : un clip déjà produit n'est pas refait.
        if dest.exists() and dest.with_suffix(".json").exists():
            print(f"process: {clip_id} déjà produit, skip")
            continue
        print(f"process: {clip_id}")
        transform(source, config, dest, human_seconds)
        count += 1
    return count


def transform(source: dict, config: Config, dest: Path, human_seconds: float) -> None:
    src = DOWNLOADS_DIR / source["file"]
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        duration = probe_duration(src)
        start = pick_start(duration, config.segment_duration)
        seg_video = tmpdir / "seg.mp4"
        seg_audio = tmpdir / "seg.wav"
        cut_segment(src, seg_video, seg_audio, start, config.segment_duration)
        hook = tmpdir / "hook.mp3"
        asyncio.run(edge_tts.Communicate(config.tts_text, config.tts_voice).save(str(hook)))
        hook_seconds = probe_duration(hook)
        transcript = transcribe(seg_audio, config.whisper_model)
        subtitles = _render_subtitles(transcript, hook_seconds, tmpdir)
        # La vidéo du segment fait 30 s, l'audio fait hook + 30 s : on étend
        # la vidéo (clone du dernier frame) de la durée du hook.
        mux(seg_video, hook, seg_audio, subtitles, dest, pad=hook_seconds)
        write_json(dest.with_suffix(".json"), {
            "clip": dest.name,
            "source": {
                "url": source["url"],
                "license": source["license"],
                "id": source["id"],
                "title": source["title"],
                "sha256": source["sha256"],
            },
            "segment": {
                "start_seconds": round(start, 2),
                "duration_seconds": config.segment_duration,
            },
            "transform": {
                "canvas": f"{CANVAS_W}x{CANVAS_H}",
                "subtitles": config.whisper_model,
                "subtitle_offset_seconds": round(hook_seconds, 2),
                "tts_voice": config.tts_voice,
                "tts_text": config.tts_text,
            },
            "output": {"sha256": sha256(dest)},
            "human_seconds": human_seconds,
        })


def pick_start(duration: float, segment_duration: int) -> float:
    """Démarre à 10 % de la vidéo (évite le logo d'intro), borné à la fin."""
    start = duration * 0.1
    return min(start, max(duration - segment_duration, 0.0))


def transcribe(audio: Path, model_name: str) -> list[tuple[float, float, str]]:
    model = WhisperModel(model_name, device="cpu", compute_type="int8",
                         download_root=str(MODELS_DIR))
    segments, _info = model.transcribe(str(audio), vad_filter=True)
    return [(seg.start, seg.end, seg.text.strip())
            for seg in segments if seg.text.strip()]


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path.resolve())],
        check=True, capture_output=True, text=True,
    )
    return float(out.stdout.strip())


def cut_segment(src: Path, video: Path, audio: Path, start: float,
                duration: int) -> None:
    """Recut du segment : crop/pad 9:16 (vidéo séparée, audio WAV pour whisper)."""
    vf = (f"scale={CANVAS_W}:{CANVAS_H}:force_original_aspect_ratio=decrease,"
          f"pad={CANVAS_W}:{CANVAS_H}:(ow-iw)/2:(oh-ih)/2")
    run_ffmpeg([
        "-ss", f"{start:.2f}", "-i", str(src.resolve()), "-t", str(duration),
        "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "23", str(video.resolve()),
    ])
    run_ffmpeg([
        "-ss", f"{start:.2f}", "-i", str(src.resolve()), "-t", str(duration),
        "-vn", "-c:a", "pcm_s16le", str(audio.resolve()),
    ])


def _render_subtitles(transcript: list[tuple[float, float, str]], offset: float,
                      tmpdir: Path) -> list[tuple[float, float, Path]]:
    """PNG par sous-titre, décalés du hook TTS qui ouvre le clip."""
    font = ImageFont.truetype(str(FONT_PATH), 56)
    entries = []
    for i, (start, end, text) in enumerate(transcript):
        png = tmpdir / f"sub{i}.png"
        _render_png(text, font, png)
        entries.append((start + offset, end + offset, png))
    return entries


def _render_png(text: str, font: ImageFont.FreeTypeFont, path: Path) -> None:
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    max_width = CANVAS_W - 120
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if probe.textlength(candidate, font=font) <= max_width or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)

    line_height = int(font.size) + 16
    img = Image.new("RGBA", (CANVAS_W, line_height * len(lines) + 16), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    y = 8
    for content in lines:
        x = (CANVAS_W - draw.textlength(content, font=font)) / 2
        draw.text((x, y), content, font=font, fill="white",
                  stroke_width=3, stroke_fill="black")
        y += line_height
    img.save(path)


def mux(video: Path, hook: Path, speech: Path,
        subtitles: list[tuple[float, float, Path]], dest: Path,
        pad: float) -> None:
    """Passe finale : hook TTS puis audio source, sous-titres PNG superposés.

    ``pad`` étend la vidéo (clone du dernier frame) de sa durée en secondes
    (le hook TTS ouvre le clip).
    """
    # cwd = répertoire des intermédiaires (PNG) pour des chemins simples.
    args = ["-i", str(video.resolve()), "-i", str(hook.resolve()),
            "-i", str(speech.resolve())]
    for _start, _end, png in subtitles:
        args += ["-i", str(png.resolve())]

    graph = [f"[0:v]tpad=stop_mode=clone:stop_duration={pad:.2f}[base]"]
    overlay_in = "base"
    for index, (start, end, _png) in enumerate(subtitles, 3):
        label = f"v{index}"
        graph.append(
            f"[{overlay_in}][{index}:v]overlay=(W-w)/2:H-h-60:"
            f"enable='between(t,{start:.2f},{end:.2f})'[{label}]")
        overlay_in = label
    graph.append(
        "[1:a]aresample=44100,aformat=channel_layouts=stereo[h];"
        "[2:a]aresample=44100,aformat=channel_layouts=stereo[s];"
        "[h][s]concat=n=2:v=0:a=1[a]")

    args += [
        "-filter_complex", ";".join(graph),
        "-map", f"[{overlay_in}]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        str(dest.resolve()),
    ]
    run_ffmpeg(args, cwd=video.parent)


def run_ffmpeg(args: list[str], cwd: Path | None = None) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", *args],
                   check=True, cwd=cwd)
