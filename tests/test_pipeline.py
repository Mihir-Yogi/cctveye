import os

import cv2
import ultralytics

from pipeline.analyze import analyze_video
from pipeline.dedup import iou, remove_duplicates
from pipeline.events import aggregate_events


def make_test_video(path, seconds=6, fps=10):
    """Still video built from the bus.jpg sample that ships with ultralytics."""
    photo = cv2.imread(os.path.join(os.path.dirname(ultralytics.__file__), "assets", "bus.jpg"))
    photo = cv2.resize(photo, (640, 480))
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (640, 480))
    for _ in range(seconds * fps):
        writer.write(photo)
    writer.release()


def test_finds_people_and_bus(tmp_path):
    video = str(tmp_path / "test.mp4")
    make_test_video(video)

    result = analyze_video(video, str(tmp_path))

    labels = {event["label"] for event in result["events"]}
    assert "person" in labels
    assert "bus" in labels
    assert result["frames_checked"] == 12
    person = next(e for e in result["events"] if e["label"] == "person")
    assert os.path.exists(tmp_path / person["snapshot"])


def test_events_join_nearby_frames():
    person = [{"label": "person", "confidence": 0.9, "box": [0, 0, 1, 1]}]
    timeline = [(0, person), (0.5, person), (1.0, person), (1.5, []), (10.0, person), (10.5, person)]
    events = aggregate_events(timeline)
    assert [(e["start"], e["end"]) for e in events] == [(0, 1.0), (10.0, 10.5)]


def test_single_frame_flicker_is_ignored():
    person = [{"label": "person", "confidence": 0.45, "box": [0, 0, 1, 1]}]
    assert aggregate_events([(0, []), (5.0, person), (5.5, [])]) == []


def test_iou():
    assert iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1.0
    assert iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0.0
    assert iou([0, 0, 10, 10], [5, 0, 15, 10]) == 50 / 150


def test_same_vehicle_labelled_twice_is_counted_once():
    car = {"label": "car", "confidence": 0.63, "box": [100, 100, 200, 160]}
    truck = {"label": "truck", "confidence": 0.42, "box": [102, 101, 201, 160]}
    other_car = {"label": "car", "confidence": 0.80, "box": [300, 100, 400, 160]}
    assert remove_duplicates([car, truck, other_car]) == [other_car, car]
