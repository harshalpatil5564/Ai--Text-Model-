import io
import os
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel

load_dotenv()  # must run before extract reads the environment

import extract  # noqa: E402
import render_menu  # noqa: E402

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

ALLOWED_EXT = {".jpg", ".jpeg", ".png"}
JOBS: dict = {}

app = FastAPI(title="MannVahan Menu Editor (Prototype)")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")


class SaveBody(BaseModel):
    menu: dict


def _job(job_id: str) -> dict:
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Unknown job_id")
    return job


@app.get("/")
def index():
    return FileResponse(os.path.join(BASE_DIR, "templates", "index.html"))


@app.post("/api/upload")
def upload(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, "Please upload a .jpg or .png image")
    job_id = uuid.uuid4().hex[:8]
    path = os.path.join(UPLOAD_DIR, f"{job_id}{ext}")
    with open(path, "wb") as f:
        f.write(file.file.read())
    JOBS[job_id] = {"path": path, "menu": None}
    return {"job_id": job_id, "image_url": f"/uploads/{job_id}{ext}"}


@app.post("/api/extract/{job_id}")
def extract_route(job_id: str):
    job = _job(job_id)
    try:
        job["menu"] = extract.extract_menu(job["path"])
    except Exception as e:  # surface a readable error to the UI
        raise HTTPException(500, f"Extraction failed: {e}")
    return {"menu": job["menu"]}


@app.post("/api/save/{job_id}")
def save(job_id: str, body: SaveBody):
    _job(job_id)["menu"] = body.menu
    return {"ok": True}


@app.post("/api/render/{job_id}")
def render_route(job_id: str):
    job = _job(job_id)
    if not job["menu"]:
        raise HTTPException(400, "No menu to render yet")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}.png")
    render_menu.render(job["menu"], out_path)
    return {"render_url": f"/outputs/{job_id}.png"}


@app.get("/api/crop/{job_id}")
def crop(job_id: str, x: float, y: float, w: float, h: float):
    job = _job(job_id)
    img = ImageOps.exif_transpose(Image.open(job["path"])).convert("RGB")
    W, H = img.size
    clamp = lambda v: min(max(v, 0.0), 1.0)
    left, top = int(clamp(x) * W), int(clamp(y) * H)
    right = max(int(clamp(x + w) * W), left + 1)
    bottom = max(int(clamp(y + h) * H), top + 1)
    out = img.crop((left, top, right, bottom)).resize((140, 140))
    buf = io.BytesIO()
    out.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")
