"""Class-agnostic duplicate removal.

YOLO's NMS only works within a class, so the same vehicle can come back as both
"car" and "truck". Boxes overlapping more than SAME_OBJECT_IOU are treated as one object.
"""

SAME_OBJECT_IOU = 0.7


def iou(box_a, box_b):
    overlap_w = max(0, min(box_a[2], box_b[2]) - max(box_a[0], box_b[0]))
    overlap_h = max(0, min(box_a[3], box_b[3]) - max(box_a[1], box_b[1]))
    overlap = overlap_w * overlap_h

    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
    total = area_a + area_b - overlap
    return overlap / total if total > 0 else 0


def remove_duplicates(detections):
    kept = []
    for det in sorted(detections, key=lambda d: d["confidence"], reverse=True):
        if all(iou(det["box"], k["box"]) < SAME_OBJECT_IOU for k in kept):
            kept.append(det)
    return kept
