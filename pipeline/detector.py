"""Object detection with YOLOv8."""

from ultralytics import YOLO

# COCO class ids
CLASSES_WE_WANT = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}

# Small model: noticeably better recall than nano on street footage, ~2x slower.
model = YOLO("yolov8s.pt")


def detect(frame, min_confidence=0.4):
    """Returns [{"label", "confidence", "box": [x1, y1, x2, y2]}, ...]"""
    result = model(frame, classes=list(CLASSES_WE_WANT), conf=min_confidence, verbose=False)[0]

    detections = []
    for box in result.boxes:
        class_id = int(box.cls[0])
        detections.append({
            "label": CLASSES_WE_WANT[class_id],
            "confidence": round(float(box.conf[0]), 2),
            "box": [int(v) for v in box.xyxy[0]],
        })
    return detections
