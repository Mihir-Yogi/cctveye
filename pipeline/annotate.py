import cv2

# BGR
COLORS = {
    "person": (80, 200, 255),
    "bicycle": (255, 180, 80),
    "car": (80, 220, 120),
    "motorcycle": (255, 120, 200),
    "bus": (60, 160, 255),
    "truck": (200, 200, 80),
}


def draw_boxes(frame, detections):
    image = frame.copy()
    for det in detections:
        x1, y1, x2, y2 = det["box"]
        color = COLORS.get(det["label"], (255, 255, 255))
        text = f'{det["label"]} {det["confidence"]:.0%}'

        cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
        (text_w, text_h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(image, (x1, y1 - text_h - 8), (x1 + text_w + 6, y1), color, -1)
        cv2.putText(image, text, (x1 + 3, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    return image


def save_snapshot(frame, detections, path):
    cv2.imwrite(path, draw_boxes(frame, detections))
