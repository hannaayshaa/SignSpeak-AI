"""Download licensed rigged 3D female GLB avatars, RPM animations, and verified ISL videos."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import imageio_ffmpeg
import requests

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
MODELS_DIR = PROJECT_ROOT / "static" / "models"
ANIMS_DIR = MODELS_DIR / "anims"
VIDEOS_DIR = PROJECT_ROOT / "static" / "videos"

GLB_ASSETS = {
    MODELS_DIR / "ai_assistant.glb": "https://raw.githubusercontent.com/met4citizen/TalkingHead/main/avatars/avaturn.glb",
    MODELS_DIR / "isl_signer.glb": "https://raw.githubusercontent.com/met4citizen/TalkingHead/main/avatars/brunette.glb",
    ANIMS_DIR / "F_Standing_Idle_001.glb": "https://raw.githubusercontent.com/readyplayerme/animation-library/master/feminine/glb/idle/F_Standing_Idle_001.glb",
    ANIMS_DIR / "F_Standing_Idle_Variations_002.glb": "https://raw.githubusercontent.com/readyplayerme/animation-library/master/feminine/glb/idle/F_Standing_Idle_Variations_002.glb",
    ANIMS_DIR / "F_Talking_Variations_001.glb": "https://raw.githubusercontent.com/readyplayerme/animation-library/master/feminine/glb/expression/F_Talking_Variations_001.glb",
    ANIMS_DIR / "F_Talking_Variations_002.glb": "https://raw.githubusercontent.com/readyplayerme/animation-library/master/feminine/glb/expression/F_Talking_Variations_002.glb",
}

VERIFIED_ISL_WORDS = [
    "hello", "thank_you", "please", "sorry", "help", "water", "home", "go",
    "food", "mother", "father", "school", "teacher", "hospital", "what",
    "where", "friend", "eat", "drink", "you", "me", "goodbye",
]


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)


def _transcode_h264(src: Path, mp4_dest: Path) -> None:
    """Ensure H.264 yuv420p MP4 compatibility for all browsers."""
    subprocess.run(
        [
            FFMPEG_EXE, "-y",
            "-i", str(src),
            "-vf", "scale='min(720,iw)':-2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-preset", "veryfast", "-an",
            str(mp4_dest),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )


def main() -> None:
    # 1. Download real rigged GLBs and Ready Player Me animations
    for dest, url in GLB_ASSETS.items():
        print("Downloading", dest.name, "...")
        _download(url, dest)
        print("  Saved", dest.name, f"({dest.stat().st_size:,} bytes)")

    # 2. Download verified INCLUDE / CISLR / ISLRTC ISL videos
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    raw_dir = VIDEOS_DIR / "_raw"
    raw_dir.mkdir(exist_ok=True)

    downloaded_isl: dict[str, str] = {}
    for word in VERIFIED_ISL_WORDS:
        tree_url = f"https://huggingface.co/api/datasets/Angirekula/isl-isolated-40words/tree/main/{word}"
        r = requests.get(tree_url, timeout=20)
        if r.status_code != 200:
            continue
        mp4s = sorted([x["path"] for x in r.json() if x["path"].endswith(".mp4")])
        if not mp4s:
            continue
        # Prefer INCLUDE or ISLRTC_dictionary first if present
        preferred = next((p for p in mp4s if "INCLUDE" in p or "ISLRTC" in p), mp4s[0])
        raw_path = raw_dir / f"{word}.mp4"
        out_mp4 = VIDEOS_DIR / f"{word}.mp4"
        dl_url = f"https://huggingface.co/datasets/Angirekula/isl-isolated-40words/resolve/main/{preferred}"
        print(f"Downloading verified ISL video [{word}] <- {preferred} ...")
        _download(dl_url, raw_path)
        _transcode_h264(raw_path, out_mp4)
        raw_path.unlink(missing_ok=True)
        downloaded_isl[word] = preferred
        print(f"  Transcoded {out_mp4.name} ({out_mp4.stat().st_size:,} bytes)")

    raw_dir.rmdir() if raw_dir.exists() and not any(raw_dir.iterdir()) else None
    print(f"Done! Downloaded {len(downloaded_isl)} verified ISL videos.")


if __name__ == "__main__":
    main()
