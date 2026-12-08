"""Open the 33 Works playlist downloader in a local browser, with local downloads."""
from __future__ import annotations

import json
import re
import secrets
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from datetime import datetime
from urllib.parse import parse_qs, urlparse


def asset_dir() -> Path:
    return Path(__file__).parent / "web" / "public"


def playlist_url(raw: str) -> str:
    parsed = urlparse(raw.strip())
    if parsed.scheme != "https" or parsed.hostname not in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        raise ValueError("請貼上 YouTube 播放清單網址。")
    ids = parse_qs(parsed.query).get("list", [])
    if len(ids) != 1 or not re.fullmatch(r"[A-Za-z0-9_-]+", ids[0]):
        raise ValueError("網址需要包含有效的 list= 播放清單 ID。")
    return "https://www.youtube.com/playlist?list=" + ids[0]


def extraction_error(output: str) -> str:
    """Give the user the actual extractor failure instead of blaming the URL."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    errors = [line for line in lines if "ERROR:" in line]
    detail = (errors[-1] if errors else (lines[-1] if lines else "yt-dlp 沒有回傳原因"))[:350]
    return ("讀取播放清單失敗：" + detail
            + "\n若影片可在瀏覽器播放，請在專案資料夾執行 py -3 -m pip install -U yt-dlp 後重開工具。")


DEFAULT_FOLDER = Path.home() / "Videos" / "33Works Playlists"
DATA_DIR = (Path.home() / "AppData" / "Local" / "33WorksPlaylistDownloader") if sys.platform == "win32" else (Path.home() / ".local" / "share" / "33WorksPlaylistDownloader")
DATA_FILE = DATA_DIR / "state.json"


def load_saved() -> dict:
    try:
        saved = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return saved if isinstance(saved, dict) else {}
    except (OSError, ValueError):
        return {}


saved = load_saved()
secret = secrets.token_urlsafe(32)
state = {"status": "idle", "folder": saved.get("folder", str(DEFAULT_FOLDER)), "total": 0,
         "downloaded": 0, "activity": 0, "last_line": "", "status_text": ""}
history = saved.get("history", []) if isinstance(saved.get("history", []), list) else []
preview_titles: dict[str, str] = {}
lock = threading.Lock()


def save_history() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = DATA_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps({"folder": state["folder"], "history": history[:20]}, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(DATA_FILE)


def do_download(url: str, folder: Path, media_format: str) -> None:
    try:
        folder.mkdir(parents=True, exist_ok=True)
        import imageio_ffmpeg
        command = [sys.executable, "-m", "yt_dlp",
            "--ignore-config", "--yes-playlist", "--ignore-errors", "--continue", "--no-overwrites", "--newline",
            "--download-archive", str(folder / ("downloaded-mp3.txt" if media_format == "mp3" else "downloaded.txt")), "--write-info-json",
            "--restrict-filenames", "--windows-filenames",
            "--ffmpeg-location", imageio_ffmpeg.get_ffmpeg_exe(),
            "-P", str(folder),
            "-o", "%(playlist_title|Playlist)s/%(playlist_index|0)03d_%(title).100s_[%(id)s].%(ext)s",
        ]
        if media_format == "mp3":
            command += ["-f", "bestaudio/best", "-x", "--audio-format", "mp3", "--audio-quality", "0"]
        else:
            command += ["-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
                        "--merge-output-format", "mp4"]
        command.append(url)
        with lock:
            state.update(status_text="下載中", last_line="正在讀取播放清單…")
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace",
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        assert process.stdout is not None
        last_error = ""
        for line in process.stdout:
            line = line.strip()
            if "ERROR:" in line:
                last_error = line[:350]
            with lock:
                state["last_line"] = line[:250]
                if "Downloading item " in line:
                    match = re.search(r"Downloading item (\d+) of (\d+)", line)
                    if match:
                        state["activity"], state["total"] = map(int, match.groups())
        code = process.wait()
        extensions = {".mp3"} if media_format == "mp3" else {".mp4", ".mkv", ".webm"}
        videos = sum(1 for p in folder.rglob("*") if p.suffix.lower() in extensions)
        with lock:
            state.update(status="done" if videos else "failed", downloaded=videos,
                         status_text=("下載完成" if code == 0 else "部分影片未能下載；已完成的檔案仍在資料夾") if videos else extraction_error(last_error))
    except ModuleNotFoundError as exc:
        module = exc.name or str(exc)
        with lock:
            state.update(status="failed", status_text=(
                f"缺少必要套件 {module}。請在專案資料夾開啟 PowerShell，執行 "
                "py -3 -m pip install -r requirements.txt，再用 py -3 local_app.py 重新啟動工具。"
            ))
    except Exception as exc:
        with lock:
            state.update(status="failed", status_text=f"下載失敗：{str(exc)[:150]}")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args) -> None:
        pass

    def reply(self, code: int, data: dict) -> None:
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def authorized(self) -> bool:
        # Requests from a different website cannot supply this per-launch key.
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin", "")
        return (host == f"127.0.0.1:{self.server.server_port}"
                and (not origin or origin == f"http://{host}")
                and self.headers.get("X-33Works-Key") == secret)

    def do_GET(self) -> None:
        if self.path == "/":
            html = (asset_dir() / "index.html").read_text(encoding="utf-8")
            html = html.replace("__LOCAL_KEY__", secret)
            data = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/assets/logo.webp":
            data = (asset_dir() / "logo.webp").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/webp")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/api/jobs" and self.authorized():
            with lock:
                self.reply(200, state.copy())
        elif self.path == "/api/history" and self.authorized():
            with lock:
                self.reply(200, {"items": history[:10]})
        else:
            self.reply(404, {"detail": "找不到頁面"})

    def do_POST(self) -> None:
        if not self.authorized():
            self.reply(403, {"detail": "未授權的本機請求"})
            return
        if self.path == "/api/folder":
            if state["status"] == "running":
                self.reply(409, {"detail": "下載期間無法切換儲存資料夾。"})
                return
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            try:
                choice = filedialog.askdirectory(title="選擇影片儲存資料夾", initialdir=str(Path.home()))
            finally:
                root.destroy()
            if choice:
                with lock:
                    state["folder"] = choice
                    save_history()
            self.reply(200, {"folder": state["folder"]})
            return
        if self.path == "/api/preview":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 2 <= length <= 4096:
                    raise ValueError("連結過長或內容為空。")
                url = playlist_url(json.loads(self.rfile.read(length))["url"])
                result = subprocess.run(
                    [sys.executable, "-m", "yt_dlp", "--ignore-config", "--flat-playlist", "--playlist-end", "100",
                     "--dump-single-json", "--no-warnings", url],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if result.returncode:
                    raise ValueError(extraction_error(result.stderr))
                info = json.loads(result.stdout)
                preview_titles[url] = str(info.get("title") or "Playlist")[:180]
                entries = [{"title": str(item.get("title") or item.get("id") or "Video")[:180],
                            "duration": item.get("duration")}
                           for item in info.get("entries", []) if item]
                self.reply(200, {"title": str(info.get("title") or "Playlist")[:180], "entries": entries})
            except (ValueError, KeyError, TypeError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
                self.reply(400, {"detail": str(exc) or "播放清單讀取逾時"})
            return
        if self.path == "/api/quit":
            if state["status"] == "running":
                self.reply(409, {"detail": "請等待清單下載完成後再結束工具。"})
                return
            self.reply(200, {"status": "closing"})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path == "/api/open-folder":
            folder = Path(state["folder"])
            folder.mkdir(parents=True, exist_ok=True)
            if sys.platform == "win32":
                subprocess.Popen(["explorer", str(folder)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
            self.reply(200, {"folder": str(folder)})
            return
        if self.path != "/api/jobs":
            self.reply(404, {"detail": "找不到頁面"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 4096 or length < 2:
                raise ValueError("連結過長或內容為空。")
            request = json.loads(self.rfile.read(length))
            url = playlist_url(request["url"])
            media_format = request.get("format", "mp4")
            if media_format not in {"mp4", "mp3"}:
                raise ValueError("請選擇 MP4 影片或 MP3 音樂格式。")
            with lock:
                if state["status"] == "running":
                    self.reply(409, {"detail": "已有清單下載中，請等待完成。"})
                    return
                folder = Path(state["folder"])
                entry = {"title": preview_titles.get(url, "Playlist"), "url": url, "format": media_format,
                         "folder": str(folder), "date": datetime.now().strftime("%Y-%m-%d %H:%M")}
                history[:] = [entry] + [item for item in history if (item.get("url"), item.get("format", "mp4")) != (url, media_format)][:19]
                save_history()
                state.update(status="running", format=media_format, status_text="準備下載", total=0,
                             activity=0, downloaded=0, last_line="")
            threading.Thread(target=do_download, args=(url, folder, media_format), daemon=True).start()
            self.reply(200, {"status": "running"})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            self.reply(400, {"detail": str(exc)})


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}/"
    threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
