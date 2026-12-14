# CCTV Eye

Search CCTV footage without watching it. Upload a recording and CCTV Eye finds the people and
vehicles in it, groups them into events on a timeline, and saves a snapshot of each one. Click an
event to jump straight to that moment in the video.

![CCTV Eye results page](docs/screenshot.jpg)

## Features

- Detects people, cars, buses, trucks, motorcycles and bicycles (YOLOv8)
- Groups frame-by-frame detections into events with start and end times
- Removes duplicate detections of the same object, e.g. one SUV reported as both car and truck
- Snapshot of each event at its highest-confidence frame, with bounding boxes drawn
- Timeline with separate lanes for people and vehicles, synced to the video player
- Accepts MP4, MOV, AVI, MKV and WEBM; converts to H.264 only when the browser can't play the original
- JSON report for every analysis, and a simple REST endpoint
- Responsive UI that works on desktop, tablet and phone
- Runs on CPU. A 90-second 1080p clip takes about 25 seconds on a laptop

## How it works

```
upload ──> FFmpeg ──> YOLOv8 ──> dedup (IoU) ──> event aggregation ──> OpenCV snapshots
           2 fps,     people &    one box per     join detections      boxes drawn on
           640 px     vehicles    object          over time            the best frame
```

1. **Frame sampling:** FFmpeg decodes the video at 2 frames per second, scales it to 640 px wide,
   and streams raw BGR frames to Python over a pipe. Nothing is written to disk.
2. **Detection:** each frame goes through YOLOv8s (pretrained on COCO), keeping the 6 relevant
   classes above a confidence of 0.4.
3. **Deduplication:** boxes that overlap with IoU ≥ 0.7 are merged across classes, keeping the
   more confident one. YOLO's built-in NMS only works within a single class.
4. **Event aggregation:** detections of the same type are joined into one event while the gap
   between sightings stays under 1.5 s. Anything seen in only one frame is dropped as noise.
5. **Snapshots:** OpenCV seeks to each event's best frame, draws the boxes and saves a JPG.
6. **Playback:** OpenCV reads the codec. H.264 MP4 is served as is; anything else is re-encoded to
   720p H.264 with FFmpeg.

## Tech stack

| Part | Used for |
|---|---|
| [YOLOv8](https://github.com/ultralytics/ultralytics) (Ultralytics) | Object detection |
| [OpenCV](https://opencv.org/) | Reading video metadata, seeking, drawing boxes, saving images |
| [FFmpeg](https://ffmpeg.org/) (via `imageio-ffmpeg`) | Decoding and sampling frames, transcoding |
| [FastAPI](https://fastapi.tiangolo.com/) + Uvicorn | Web server and API |
| HTML, CSS, JavaScript | Front end (no framework or build step) |
| pytest | Tests |

## Getting started

### Requirements

- Python 3.10 or newer
- Git
- About 2 GB of free disk space (PyTorch is the largest dependency)

FFmpeg does **not** need to be installed separately: the `imageio-ffmpeg` package includes a
build for Windows, macOS and Linux. No GPU is needed.

### Installation

```bash
git clone https://github.com/Mihir-Yogi/cctveye.git
cd cctveye
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Linux, pip installs the CUDA build of PyTorch by default, which is several GB. If you don't
have an NVIDIA GPU, install the CPU build first to save space:

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

### Run

```bash
python -m uvicorn app:app --reload
```

Open <http://localhost:8000>, drop in a video and click **Analyze video**.

The first run downloads the YOLOv8s weights (`yolov8s.pt`, about 22 MB) automatically.
Results are stored in `outputs/<job-id>/`.

### Tests

```bash
python -m pytest
```

The end-to-end test builds a short video from the sample image that ships with Ultralytics and
checks that the pipeline finds the people and the bus in it. The other tests cover IoU,
deduplication and event aggregation.

## API

`POST /analyze` with the video as multipart form field `file`:

```bash
curl -F "file=@street.mp4" http://localhost:8000/analyze
```

```json
{
  "id": "3009a350",
  "video": "original.mp4",
  "duration": 89.1,
  "frames_checked": 178,
  "processing_seconds": 25.4,
  "events": [
    {
      "label": "bus",
      "start": 43.5,
      "end": 47.0,
      "frames_seen": 8,
      "max_count": 2,
      "best_confidence": 0.93,
      "best_time": 46.5,
      "snapshot": "event_1.jpg"
    }
  ]
}
```

The video, snapshots and `result.json` are then available under `/outputs/<id>/`.

## Configuration

| Setting | Default | File |
|---|---|---|
| Frames sampled per second | `2` | `pipeline/analyze.py` |
| Minimum confidence | `0.4` | `pipeline/analyze.py` |
| Frame width for detection | `640` | `pipeline/frames.py` |
| Classes to detect | person, bicycle, car, motorcycle, bus, truck | `pipeline/detector.py` |
| Model | `yolov8s.pt` | `pipeline/detector.py` |
| IoU threshold for duplicates | `0.7` | `pipeline/dedup.py` |
| Max gap inside one event | `1.5` s | `pipeline/events.py` |
| Minimum frames per event | `2` | `pipeline/events.py` |

Switching to `yolov8n.pt` roughly halves processing time at the cost of missing more distant
objects. On a 90-second street clip, the small model found about 20% more people and 40% more
cars than nano.

## Project structure

```
cctveye/
├── app.py               FastAPI app: upload endpoint, static files
├── pipeline/
│   ├── frames.py        video metadata, frame sampling, transcoding
│   ├── detector.py      YOLOv8 detection
│   ├── dedup.py         IoU and duplicate removal
│   ├── events.py        event aggregation over time
│   ├── annotate.py      drawing boxes, saving snapshots
│   └── analyze.py       runs the full pipeline
├── static/index.html    web UI
├── tests/               pytest suite
├── Dockerfile
└── start_online.bat     server + public demo link (Windows)
```

## Docker

```bash
docker build -t cctv-eye .
docker run -p 7860:7860 cctv-eye
```

Then open <http://localhost:7860>. The image uses CPU-only PyTorch and downloads the model
weights at build time.

## Sharing a demo link

`start_online.bat` (Windows) starts the server and opens a free
[Cloudflare quick tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/)
to it, printing a public `https://*.trycloudflare.com` address. It expects
`cloudflared.exe` in `%USERPROFILE%\tools\`
([download](https://github.com/cloudflare/cloudflared/releases)). The link stays up only while the
window is open, and each run gives a new address.

## Limitations

- Events are grouped by object type, not by individual. Several people passing one after another
  can merge into one long "person" event.
- Analysis runs inside the request, so very long videos keep the browser waiting.
- The COCO-trained model is weaker on night-time and infrared footage.

## Roadmap

- Object tracking (ByteTrack) to follow and count individual people and vehicles
- Background jobs with progress reporting for long recordings
- Region-of-interest zones, e.g. alert only when someone enters a doorway
- Live RTSP camera input
- GPU inference and larger models when available
