"""Pipeline: sample frames -> detect -> dedup -> aggregate into events -> snapshots."""

import os
import time

import cv2

from pipeline.annotate import save_snapshot
from pipeline.detector import detect
from pipeline.dedup import remove_duplicates
from pipeline.events import aggregate_events
from pipeline.frames import browser_can_play, make_browser_friendly, read_frames, video_info


def grab_frame(path, seconds, width, height):
    cap = cv2.VideoCapture(path)
    cap.set(cv2.CAP_PROP_POS_MSEC, seconds * 1000)
    ok, frame = cap.read()
    cap.release()
    # match the size the detector saw so box coordinates line up
    return cv2.resize(frame, (width, height)) if ok else None


def analyze_video(video_path, output_dir, frames_per_second=2, min_confidence=0.4):
    started = time.time()
    info = video_info(video_path)

    timeline = []
    frame_size = None
    for seconds, frame in read_frames(video_path, frames_per_second):
        frame_size = (frame.shape[1], frame.shape[0])
        timeline.append((seconds, remove_duplicates(detect(frame, min_confidence))))

    events = aggregate_events(timeline)

    detections_at = dict(timeline)
    for i, event in enumerate(events):
        frame = grab_frame(video_path, event["best_time"], *frame_size)
        if frame is not None:
            name = f"event_{i}.jpg"
            boxes = [d for d in detections_at[event["best_time"]] if d["label"] == event["label"]]
            save_snapshot(frame, boxes, os.path.join(output_dir, name))
            event["snapshot"] = name

    # Only transcode when the browser can't play the original.
    playable = os.path.basename(video_path)
    if not browser_can_play(video_path):
        if make_browser_friendly(video_path, os.path.join(output_dir, "playable.mp4")):
            playable = "playable.mp4"

    return {
        "video": playable,
        "duration": round(info["duration"], 1),
        "frames_checked": len(timeline),
        "processing_seconds": round(time.time() - started, 1),
        "events": events,
    }
