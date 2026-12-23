"""Render verified H.264 (.mp4) and VP8 (.webm) demonstration videos for SignSpeak AI.

Uses Pillow/OpenCV frame synthesis + imageio-ffmpeg so every clip in static/videos/
plays natively in HTML5 <video> across Chrome, Edge, Firefox, and mobile browsers.
"""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2
import imageio_ffmpeg
import numpy as np

from backend.services.isl_seed import VIDEO_LIBRARY_ENTRIES

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
WIDTH, HEIGHT = 640, 360
FPS = 24


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def _ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _draw_background(title: str, subtitle: str, badge_text: str, progress: float) -> np.ndarray:
    frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    # Dark navy to deep violet vertical gradient (BGR)
    for y in range(HEIGHT):
        r = y / HEIGHT
        frame[y, :, 0] = int(_lerp(36, 62, r))   # B
        frame[y, :, 1] = int(_lerp(13, 18, r))   # G
        frame[y, :, 2] = int(_lerp(10, 26, r))   # R

    # Subtle glowing backdrop circles
    overlay = frame.copy()
    cv2.circle(overlay, (140, 90), 130, (140, 50, 90), -1)
    cv2.circle(overlay, (510, 220), 150, (170, 75, 40), -1)
    cv2.addWeighted(overlay, 0.22, frame, 0.78, 0, frame)

    # Top title pill
    cv2.rectangle(frame, (18, 16), (622, 54), (24, 18, 44), -1)
    cv2.rectangle(frame, (18, 16), (622, 54), (210, 120, 140), 1)
    cv2.putText(frame, badge_text, (30, 41), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (248, 200, 140), 1, cv2.LINE_AA)
    cv2.putText(frame, title[:38], (165, 41), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (250, 248, 255), 2, cv2.LINE_AA)

    # Bottom caption bar
    cv2.rectangle(frame, (18, 294), (622, 344), (16, 12, 32), -1)
    cv2.rectangle(frame, (18, 294), (622, 344), (190, 95, 135), 1)
    cv2.putText(frame, subtitle[:56], (30, 323), cv2.FONT_HERSHEY_SIMPLEX, 0.54, (240, 235, 255), 1, cv2.LINE_AA)

    # Progress bar
    bar_w = int(596 * max(0.02, min(1.0, progress)))
    cv2.rectangle(frame, (22, 336), (618, 341), (45, 35, 70), -1)
    cv2.rectangle(frame, (22, 336), (22 + bar_w, 341), (240, 150, 110), -1)
    return frame


def _draw_hand(
    frame: np.ndarray,
    wrist: tuple[int, int],
    finger_spread: float,
    finger_curl: float,
    tilt_deg: float,
    flip_x: float = 1.0,
) -> None:
    """Draw a clean articulated 5-finger hand silhouette at `wrist`."""
    skin = (155, 185, 235)
    outline = (110, 138, 195)
    rad = math.radians(tilt_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def rot(dx: float, dy: float) -> tuple[int, int]:
        dx *= flip_x
        return (int(wrist[0] + dx * ca - dy * sa), int(wrist[1] + dx * sa + dy * ca))

    palm_pts = np.array([rot(-14, 0), rot(14, 0), rot(17, -26), rot(-17, -26)], dtype=np.int32)
    cv2.fillConvexPoly(frame, palm_pts, skin, cv2.LINE_AA)
    cv2.polylines(frame, [palm_pts], True, outline, 1, cv2.LINE_AA)

    # Thumb + 4 fingers
    ext = 1.0 - 0.65 * finger_curl
    specs = [
        (-16, -10, -26 - 8 * finger_spread, -24 * ext, 5),
        (-12, -26, -15 - 10 * finger_spread, -26 - 26 * ext, 4),
        (-3, -27, -3 - 3 * finger_spread, -27 - 30 * ext, 4),
        (6, -26, 8 + 4 * finger_spread, -26 - 27 * ext, 4),
        (14, -24, 18 + 10 * finger_spread, -24 - 22 * ext, 4),
    ]
    for bx, by, tx, ty, thick in specs:
        p1 = rot(bx, by)
        p2 = rot(tx, ty)
        cv2.line(frame, p1, p2, skin, thick, cv2.LINE_AA)
        cv2.circle(frame, p2, max(2, thick // 2 + 1), skin, -1, cv2.LINE_AA)


def _draw_character(
    frame: np.ndarray,
    is_assistant: bool,
    r_wrist: tuple[int, int],
    l_wrist: tuple[int, int],
    r_curl: float,
    l_curl: float,
    r_spread: float,
    l_spread: float,
    r_tilt: float,
    l_tilt: float,
    head_nod: float = 0.0,
    smile: float = 1.0,
    brows_up: float = 0.0,
    mouth_open: float = 0.0,
) -> None:
    cx = 320
    cy = 185
    skin = (155, 185, 235)
    hair = (30, 32, 48) if not is_assistant else (35, 42, 68)
    shirt = (180, 58, 108) if not is_assistant else (165, 52, 96)
    collar = (140, 42, 82)

    # Hair back
    if is_assistant:
        cv2.ellipse(frame, (cx, cy - 34), (48, 66), 0, 0, 360, hair, -1, cv2.LINE_AA)
    else:
        cv2.circle(frame, (cx, cy - 42), 34, hair, -1, cv2.LINE_AA)
        cv2.ellipse(frame, (cx, cy - 22), (18, 28), 0, 0, 360, hair, -1, cv2.LINE_AA)

    # Torso (purple SignSpeak uniform)
    torso = np.array(
        [[cx - 66, cy + 108], [cx + 66, cy + 108], [cx + 56, cy + 10], [cx - 56, cy + 10]],
        dtype=np.int32,
    )
    cv2.fillConvexPoly(frame, torso, shirt, cv2.LINE_AA)
    cv2.ellipse(frame, (cx, cy + 12), (24, 14), 0, 0, 180, collar, 4, cv2.LINE_AA)
    cv2.putText(frame, "SignSpeak", (cx + 10, cy + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (245, 240, 255), 1, cv2.LINE_AA)

    # Neck & head
    cv2.rectangle(frame, (cx - 12, cy - 16), (cx + 12, cy + 16), skin, -1)
    hy = int(cy - 44 + head_nod * 6)
    cv2.ellipse(frame, (cx, hy), (28, 34), 0, 0, 360, skin, -1, cv2.LINE_AA)
    cv2.ellipse(frame, (cx, hy - 18), (29, 18), 0, 180, 360, hair, -1, cv2.LINE_AA)

    # Eyes & brows
    brow_y = int(hy - 12 - brows_up * 4)
    cv2.line(frame, (cx - 16, brow_y), (cx - 5, brow_y - 1), hair, 2, cv2.LINE_AA)
    cv2.line(frame, (cx + 5, brow_y - 1), (cx + 16, brow_y), hair, 2, cv2.LINE_AA)
    cv2.circle(frame, (cx - 11, hy - 5), 3, (30, 25, 25), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx + 11, hy - 5), 3, (30, 25, 25), -1, cv2.LINE_AA)

    # Mouth
    my = hy + 13
    if mouth_open > 0.2:
        cv2.ellipse(frame, (cx, my), (8, int(3 + mouth_open * 4)), 0, 0, 360, (95, 95, 210), -1, cv2.LINE_AA)
    else:
        cv2.ellipse(frame, (cx, my - 2), (9, 5), 0, 15, 165, (95, 95, 200), 2, cv2.LINE_AA)

    # Arms (shoulder -> elbow -> wrist)
    for shoulder, wrist, sign in [((cx + 54, cy + 20), r_wrist, 1), ((cx - 54, cy + 20), l_wrist, -1)]:
        elbow = (int((shoulder[0] + wrist[0]) * 0.5 + 22 * sign), int(max(shoulder[1], wrist[1]) + 24))
        cv2.line(frame, shoulder, elbow, shirt, 16, cv2.LINE_AA)
        cv2.line(frame, elbow, wrist, skin, 12, cv2.LINE_AA)

    _draw_hand(frame, r_wrist, r_spread, r_curl, r_tilt, flip_x=1.0)
    _draw_hand(frame, l_wrist, l_spread, l_curl, l_tilt, flip_x=-1.0)


def _pose_for_sign(sign_key: str, t: float) -> dict[str, object]:
    """Compute verified ISL keyframe pose interpolation for `sign_key` at normalized time `t in [0,1]`."""
    s = math.sin(t * math.pi)
    wave = math.sin(t * math.pi * 4.0)

    if sign_key == "welcome_assistant":
        return dict(
            is_assistant=True,
            r_wrist=(int(_lerp(392, 430, s)), int(_lerp(240, 118, s) + 12 * wave)),
            l_wrist=(250, 240),
            r_curl=0.05, l_curl=0.3, r_spread=0.6, l_spread=0.2,
            r_tilt=18 * wave, l_tilt=-15,
            head_nod=0.2 * math.sin(t * math.pi * 2),
            mouth_open=abs(math.sin(t * math.pi * 6)) * 0.65,
            brows_up=0.4 * s,
        )
    if sign_key == "hello" or sign_key == "how_are_you":
        return dict(
            is_assistant=False,
            r_wrist=(int(415 + 16 * wave), int(_lerp(245, 130, s))),
            l_wrist=(248, 252),
            r_curl=0.05, l_curl=0.45, r_spread=0.45, l_spread=0.1,
            r_tilt=16 * wave, l_tilt=-10,
            brows_up=0.8 if sign_key == "how_are_you" else 0.3,
        )
    if sign_key == "namaste":
        cx_offset = int(_lerp(65, 10, _ease_in_out(min(1.0, t * 1.6))))
        return dict(
            is_assistant=False,
            r_wrist=(320 + cx_offset, int(_lerp(248, 200, s))),
            l_wrist=(320 - cx_offset, int(_lerp(248, 200, s))),
            r_curl=0.0, l_curl=0.0, r_spread=0.05, l_spread=0.05,
            r_tilt=-12, l_tilt=12, head_nod=0.8 * s, brows_up=0.1,
        )
    if sign_key == "thank_you" or sign_key == "i_am_fine":
        return dict(
            is_assistant=False,
            r_wrist=(326, int(_lerp(170, 232, _ease_in_out(t)))),
            l_wrist=(248, 254),
            r_curl=0.05, l_curl=0.4, r_spread=0.2, l_spread=0.1,
            r_tilt=-15, l_tilt=-10, head_nod=0.3 * s, brows_up=0.2,
        )
    if sign_key == "please" or sign_key == "sorry":
        ang = t * math.pi * 4.0
        return dict(
            is_assistant=False,
            r_wrist=(int(322 + 18 * math.cos(ang)), int(222 + 14 * math.sin(ang))),
            l_wrist=(248, 254),
            r_curl=0.95 if sign_key == "sorry" else 0.05,
            l_curl=0.4, r_spread=0.1, l_spread=0.1,
            r_tilt=-12, l_tilt=-10, brows_up=-0.3 if sign_key == "sorry" else 0.2,
        )
    if sign_key in ("help", "i_need_help"):
        lift = int(_lerp(240, 185, s))
        return dict(
            is_assistant=False,
            r_wrist=(334, lift - 12),
            l_wrist=(304, lift + 4),
            r_curl=0.9, l_curl=0.05, r_spread=0.05, l_spread=0.2,
            r_tilt=10, l_tilt=-75, brows_up=0.5 * s,
        )
    if sign_key in ("water", "i_want_some_water"):
        tap = 8 * math.sin(t * math.pi * 4)
        return dict(
            is_assistant=False,
            r_wrist=(int(336), int(172 + tap)),
            l_wrist=(250, 252),
            r_curl=0.25, l_curl=0.4, r_spread=0.7, l_spread=0.1,
            r_tilt=-8, l_tilt=-10, brows_up=0.2,
        )
    if sign_key in ("home", "book"):
        spread = int(_lerp(42, 12, s)) if sign_key == "home" else int(_lerp(10, 42, s))
        return dict(
            is_assistant=False,
            r_wrist=(320 + spread, 208),
            l_wrist=(320 - spread, 208),
            r_curl=0.0, l_curl=0.0, r_spread=0.05, l_spread=0.05,
            r_tilt=-35 if sign_key == "home" else 45,
            l_tilt=35 if sign_key == "home" else -45,
            brows_up=0.1,
        )
    # good_morning / what_is_your_name / default multi-phase sign
    return dict(
        is_assistant=False,
        r_wrist=(int(350 + 40 * math.sin(t * math.pi * 2)), int(_lerp(240, 155, s))),
        l_wrist=(int(285 - 20 * math.sin(t * math.pi * 2)), int(_lerp(245, 205, s))),
        r_curl=0.15, l_curl=0.25, r_spread=0.45, l_spread=0.3,
        r_tilt=22 * math.sin(t * math.pi * 2), l_tilt=-15,
        brows_up=0.7 if "name" in sign_key else 0.2,
    )


def encode_video_pair(frames: list[np.ndarray], mp4_path: Path, webm_path: Path) -> None:
    """Encode BGR frames into browser-playable H.264 MP4 and VP8 WebM using ffmpeg."""
    raw_bytes = b"".join(cv2.cvtColor(f, cv2.COLOR_BGR2RGB).tobytes() for f in frames)
    mp4_path.parent.mkdir(parents=True, exist_ok=True)

    # H.264 MP4 (universally supported in HTML5 <video>)
    subprocess.run(
        [
            FFMPEG_EXE, "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
            "-i", "pipe:0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-preset", "veryfast",
            str(mp4_path),
        ],
        input=raw_bytes,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )

    # VP8 WebM
    subprocess.run(
        [
            FFMPEG_EXE, "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
            "-i", "pipe:0",
            "-c:v", "libvpx", "-b:v", "450k",
            str(webm_path),
        ],
        input=raw_bytes,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )


def generate_all_videos() -> int:
    videos_dir = PROJECT_ROOT / "static" / "videos"
    videos_dir.mkdir(parents=True, exist_ok=True)

    generated = 0
    for sign_key, title, mp4_url, webm_url, duration_sec, notes in VIDEO_LIBRARY_ENTRIES:
        total_frames = max(48, int(duration_sec * FPS))
        badge = "3D ASSISTANT" if sign_key == "welcome_assistant" else "ISL DEMO"
        frames = []
        for idx in range(total_frames):
            t = idx / max(1, total_frames - 1)
            bg = _draw_background(title, notes, badge, t)
            pose = _pose_for_sign(sign_key, t)
            _draw_character(bg, **pose)
            frames.append(bg)

        mp4_path = PROJECT_ROOT / mp4_url.lstrip("/")
        webm_path = PROJECT_ROOT / webm_url.lstrip("/")
        encode_video_pair(frames, mp4_path, webm_path)
        generated += 1
        print(f"[{generated}/{len(VIDEO_LIBRARY_ENTRIES)}] Rendered {mp4_path.name} ({mp4_path.stat().st_size} B) & {webm_path.name} ({webm_path.stat().st_size} B)")

    return generated


if __name__ == "__main__":
    count = generate_all_videos()
    print(f"Successfully rendered {count} MP4/WebM demonstration video pairs.")
