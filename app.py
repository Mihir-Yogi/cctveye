"""CCTV Eye web server.

    GET  /          upload page
    POST /analyze   upload a video, returns detected events as JSON
    GET  /outputs/  processed video and event snapshots
"""

import json
import os
import shutil
import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from pipeline.analyze import analyze_video

OUTPUT_DIR = "outputs"
ALLOWED = {".mp4", ".avi", ".mov", ".mkv", ".webm"}

os.makedirs(OUTPUT_DIR, exist_ok=True)
app = FastAPI(title="CCTV Eye")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.post("/analyze")
def analyze(file: UploadFile = File(...)):
    # Sync handler on purpose: FastAPI runs it in a threadpool, so the event loop stays free.
    extension = os.path.splitext(file.filename or "")[1].lower()
    if extension not in ALLOWED:
        raise HTTPException(400, f"Please upload a video ({', '.join(sorted(ALLOWED))}).")

    job_id = uuid.uuid4().hex[:8]
    job_dir = os.path.join(OUTPUT_DIR, job_id)
    os.makedirs(job_dir)
    video_path = os.path.join(job_dir, "original" + extension)
    with open(video_path, "wb") as out:
        shutil.copyfileobj(file.file, out)

    try:
        result = analyze_video(video_path, job_dir)
    except Exception as error:
        raise HTTPException(500, f"Could not analyze this video: {error}")

    result["id"] = job_id
    with open(os.path.join(job_dir, "result.json"), "w") as f:
        json.dump(result, f, indent=2)
    return result
