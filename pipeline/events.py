"""Groups per-frame detections into time-based events."""

MAX_GAP_SECONDS = 1.5  # tolerate short occlusions
MIN_FRAMES = 2  # drop single-frame detections (usually false positives)


def aggregate_events(frames_with_detections):
    """
    frames_with_detections: [(seconds, detections), ...] in time order.
    Returns events sorted by start time:
        {"label", "start", "end", "frames_seen", "max_count", "best_confidence", "best_time"}
    """
    open_events = {}
    finished = []

    for time, detections in frames_with_detections:
        labels_in_frame = {}
        for det in detections:
            labels_in_frame.setdefault(det["label"], []).append(det["confidence"])

        for label, confidences in labels_in_frame.items():
            event = open_events.get(label)
            if event and time - event["end"] <= MAX_GAP_SECONDS:
                event["end"] = time
            else:
                if event:
                    finished.append(event)
                event = {"label": label, "start": time, "end": time, "frames_seen": 0,
                         "max_count": 0, "best_confidence": 0, "best_time": time}
                open_events[label] = event

            event["frames_seen"] += 1
            event["max_count"] = max(event["max_count"], len(confidences))
            if max(confidences) > event["best_confidence"]:
                event["best_confidence"] = max(confidences)
                event["best_time"] = time

    finished.extend(open_events.values())
    confirmed = [e for e in finished if e["frames_seen"] >= MIN_FRAMES]
    return sorted(confirmed, key=lambda e: e["start"])
