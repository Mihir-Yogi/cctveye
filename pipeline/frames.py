"""Video decoding and conversion (FFmpeg + OpenCV)."""

import subprocess

import cv2
import imageio_ffmpeg
import numpy as np

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FRAME_WIDTH = 640


def video_info(path):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError("Could not open the video file.")
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
    codec = "".join(chr((fourcc >> 8 * i) & 0xFF) for i in range(4)).lower()
    cap.release()
    return {"width": width, "height": height, "fps": fps,
            "duration": frame_count / fps, "codec": codec}


def browser_can_play(path):
    return path.lower().endswith(".mp4") and video_info(path)["codec"] in ("h264", "avc1")


def read_frames(path, frames_per_second=2):
    """Yield (seconds, frame) pairs sampled at `frames_per_second`, resized to FRAME_WIDTH."""
    info = video_info(path)
    width = FRAME_WIDTH
    height = int(info["height"] * width / info["width"]) // 2 * 2

    command = [
        FFMPEG, "-loglevel", "error",
        "-i", path,
        "-vf", f"fps={frames_per_second},scale={width}:{height}",
        "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-",
    ]
    process = subprocess.Popen(command, stdout=subprocess.PIPE)

    frame_size = width * height * 3
    index = 0
    while True:
        raw = process.stdout.read(frame_size)
        if len(raw) < frame_size:
            break
        frame = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 3))
        yield index / frames_per_second, frame
        index += 1
    process.wait()


def make_browser_friendly(input_path, output_path):
    """Re-encode to 720p H.264 MP4. Returns True on success."""
    command = [
        FFMPEG, "-loglevel", "error", "-y",
        "-i", input_path,
        "-vf", "scale=-2:'min(720,ih)'",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
        "-pix_fmt", "yuv420p",
        "-an",
        "-movflags", "+faststart",
        output_path,
    ]
    return subprocess.run(command).returncode == 0
