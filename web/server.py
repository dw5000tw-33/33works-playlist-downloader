"""Small, bounded playlist download service; suitable for a single persistent host."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).parent
MAX_ITEMS = int(os.getenv("MAX_ITEMS", "100"))
MAX_BYTES = int(os.getenv("MAX_BYTES", str(8 * 1024**3)))
TTL = int(os.getenv("JOB_TTL_SECONDS", "3600"))
MAX_DURATION = int(os.getenv("MAX_DURATION_SECONDS", "7200"))
JOBS: dict[str, dict] = {}
LOCK = threading.Lock()
app = FastAPI(title="系列影片下載器")


class Submission(BaseModel):
    url: str


def playlist_url(raw: str) -> str:
    parsed = urlparse(raw.strip())
    if parsed.scheme != "https" or parsed.hostname not in {"www.youtube.com", "youtube.com", "m.youtube.com"}:
        raise ValueError("請貼上 YouTube 播放清單網址。")
    ids = parse_qs(parsed.query).get("list", [])
    if len(ids) != 1 or not ids[0].replace("-", "").replace("_", "").isalnum():
        raise ValueError("網址缺少有效的 list= 播放清單 ID。")
    return "https://www.youtube.com/playlist?list=" + ids[0]


def cleanup() -> None:
    now = time.time()
    for key, job in list(JOBS.items()):
        if job["status"] != "running" and now - job["updated"] > TTL:
            shutil.rmtree(job["folder"], ignore_errors=True)
            del JOBS[key]


def work(key: str, url: str) -> None:
    job = JOBS[key]
    folder = job["folder"]
    media = folder / "videos"
    media.mkdir()
    started = time.monotonic()
    try:
        # Extract flat playlist metadata first to enforce the item limit.
        import yt_dlp

        with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": "in_playlist", "ignoreerrors": True, "skip_download": True}) as ydl:
            info = ydl.extract_info(url, download=False)
        entries = [item for item in (info or {}).get("entries", []) if item]
        if not entries or len(entries) > MAX_ITEMS:
            raise ValueError(f"清單需包含 1～{MAX_ITEMS} 部可讀取影片；目前讀到 {len(entries)} 部。")
        job["total"] = len(entries)
        job["status_text"] = "下載影片中"
        command = [
            "yt-dlp", "--yes-playlist", "--ignore-errors", "--no-overwrites", "--newline",
            "--max-filesize", str(MAX_BYTES), "--restrict-filenames", "--windows-filenames",
            "--write-info-json", "-P", str(media),
            "-o", "%(playlist_index|0)03d_%(title).100s_[%(id)s].%(ext)s",
            "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
            "--merge-output-format", "mp4", url,
        ]
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        assert process.stdout
        for line in process.stdout:
            if time.monotonic() - started > MAX_DURATION:
                process.terminate()
                raise ValueError("處理時間已超過上限，請稍後改用較小的清單。")
            job["last_line"] = line.strip()[:220]
            if line.startswith("[download] Destination:") or line.startswith("[download] 100%"):
                job["activity"] += 1
            # Check combined output size while the child is running.
            if sum(p.stat().st_size for p in media.rglob("*") if p.is_file()) > MAX_BYTES:
                process.terminate()
                raise ValueError("整批檔案超過網站的容量上限。")
        code = process.wait()
        files = [p for p in media.iterdir() if p.is_file() and p.suffix.lower() in {".mp4", ".mkv", ".webm"}]
        if not files:
            raise ValueError("沒有成功取得影片；請檢查播放清單狀態。")
        job["downloaded"] = len(files)
        job["status_text"] = "打包中"
        archive = folder / "playlist.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as z:
            for path in media.iterdir():
                if path.is_file() and path.suffix.lower() in {".mp4", ".mkv", ".webm", ".json"}:
                    z.write(path, arcname=path.name)
        job["status"] = "ready"
        job["status_text"] = "下載完成" if code == 0 else "部分影片下載失敗，已打包成功的影片"
    except Exception as exc:
        job["status"] = "failed"
        job["status_text"] = str(exc)[:200]
    finally:
        job["updated"] = time.time()
        shutil.rmtree(media, ignore_errors=True)


@app.post("/api/jobs")
def submit(data: Submission):
    try:
        url = playlist_url(data.url)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    with LOCK:
        cleanup()
        if any(job["status"] == "running" for job in JOBS.values()):
            raise HTTPException(429, "目前有其他清單正在處理，請稍後重試。")
        key = uuid.uuid4().hex
        folder = Path(tempfile.mkdtemp(prefix="playlist-"))
        JOBS[key] = {"status": "running", "status_text": "讀取播放清單中", "total": 0,
                     "downloaded": 0, "activity": 0, "last_line": "", "updated": time.time(), "folder": folder}
        threading.Thread(target=work, args=(key, url), daemon=True).start()
    return {"id": key}


@app.get("/api/jobs/{key}")
def status(key: str):
    with LOCK:
        cleanup()
        job = JOBS.get(key)
        if not job:
            raise HTTPException(404, "工作不存在或已過期。")
        return {name: job[name] for name in ("status", "status_text", "total", "downloaded", "activity", "last_line")}


@app.get("/api/jobs/{key}/download")
def download(key: str):
    with LOCK:
        cleanup()
        job = JOBS.get(key)
        if not job or job["status"] != "ready":
            raise HTTPException(404, "壓縮檔尚未準備好或已過期。")
        return FileResponse(job["folder"] / "playlist.zip", media_type="application/zip", filename="playlist.zip")


app.mount("/", StaticFiles(directory=ROOT / "public", html=True), name="public")
