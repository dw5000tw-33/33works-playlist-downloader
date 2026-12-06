"""Windows desktop UI for downloading approved YouTube playlists locally."""

from __future__ import annotations

import queue
import re
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import parse_qs, urlparse


EXAMPLE = "https://www.youtube.com/playlist?list=PLIj_LnxugHQ6HhUwjavneA7aKOzUGvLlS"


def parse_playlists(text: str) -> list[str]:
    """Normalize playlist and watch URLs, retaining the first occurrence of each list ID."""
    found: dict[str, str] = {}
    for value in text.splitlines():
        value = value.strip()
        if not value or value.startswith("#"):
            continue
        url = urlparse(value)
        host = (url.hostname or "").lower()
        if url.scheme not in {"http", "https"} or host not in {
            "youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"
        }:
            raise ValueError(f"不是 YouTube 播放清單網址：{value}")
        ids = parse_qs(url.query).get("list", [])
        if not ids or not re.fullmatch(r"[A-Za-z0-9_-]+", ids[0]):
            raise ValueError(f"網址缺少有效的 list= 播放清單 ID：{value}")
        found[ids[0]] = f"https://www.youtube.com/playlist?list={ids[0]}"
    if not found:
        raise ValueError("請每行貼上一個播放清單網址。")
    return list(found.values())


def downloader_command() -> list[str]:
    executable = shutil.which("yt-dlp")
    if executable:
        return [executable]
    local = Path(__file__).with_name("yt-dlp.exe")
    if local.is_file():
        return [str(local)]
    # pip-installed dependency, including a packaged Python environment.
    try:
        import yt_dlp  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("找不到 yt-dlp。請先執行 install.bat 安裝。") from exc
    return [sys.executable, "-m", "yt_dlp"]


def build_command(url: str, destination: Path, base: list[str]) -> list[str]:
    return base + [
        "--yes-playlist", "--ignore-errors", "--continue", "--no-overwrites",
        "--download-archive", str(destination / "downloaded.txt"),
        "--write-info-json", "--no-write-comments", "--restrict-filenames",
        "--windows-filenames", "-P", str(destination),
        "-o", "%(playlist_title|Playlist)s/%(playlist_index|0)03d_%(title).120s_[%(id)s].%(ext)s",
        "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "--merge-output-format", "mp4", url,
    ]


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("見證影片播放清單下載器")
        self.geometry("780x570")
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self.process: subprocess.Popen[str] | None = None
        self.running = False
        self.destination = tk.StringVar(value=str(Path.home() / "Videos" / "見證影片素材"))
        ttk.Label(self, text="每行貼上一個 YouTube 播放清單網址（影片網址含 list= 也可以）").pack(anchor="w", padx=14, pady=(14, 4))
        self.urls = tk.Text(self, height=7)
        self.urls.pack(fill="x", padx=14)
        self.urls.insert("1.0", EXAMPLE)
        row = ttk.Frame(self)
        row.pack(fill="x", padx=14, pady=10)
        ttk.Entry(row, textvariable=self.destination).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="選擇儲存資料夾", command=self.choose_folder).pack(side="left", padx=6)
        buttons = ttk.Frame(self)
        buttons.pack(fill="x", padx=14)
        self.start_button = ttk.Button(buttons, text="開始批次下載", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(buttons, text="停止", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=6)
        ttk.Label(self, text="下載紀錄保存在儲存資料夾；再次執行會略過已完成影片。影片檔不會上傳 GitHub。", wraplength=740).pack(anchor="w", padx=14, pady=8)
        self.log = tk.Text(self, state="disabled", height=17)
        self.log.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self.after(100, self.drain)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def choose_folder(self) -> None:
        folder = filedialog.askdirectory()
        if folder:
            self.destination.set(folder)

    def start(self) -> None:
        try:
            urls = parse_playlists(self.urls.get("1.0", "end"))
            base = downloader_command()
            destination = Path(self.destination.get()).expanduser()
            destination.mkdir(parents=True, exist_ok=True)
        except (ValueError, RuntimeError, OSError) as exc:
            messagebox.showerror("無法開始", str(exc))
            return
        self.running = True
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        threading.Thread(target=self.worker, args=(urls, destination, base), daemon=True).start()

    def worker(self, urls: list[str], destination: Path, base: list[str]) -> None:
        for number, url in enumerate(urls, 1):
            if not self.running:
                break
            self.events.put(("log", f"\n[{number}/{len(urls)}] {url}\n"))
            try:
                self.process = subprocess.Popen(
                    build_command(url, destination, base), stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                assert self.process.stdout is not None
                for line in self.process.stdout:
                    self.events.put(("log", line))
                result = self.process.wait()
                if result:
                    self.events.put(("log", f"清單結束，程式回傳代碼 {result}；請查看上方訊息。\n"))
            except OSError as exc:
                self.events.put(("log", f"下載失敗：{exc}\n"))
            finally:
                self.process = None
        self.events.put(("done", "下載流程已結束。"))

    def stop(self) -> None:
        self.running = False
        if self.process and self.process.poll() is None:
            self.process.terminate()
        self.stop_button.config(state="disabled")

    def drain(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                self.log.config(state="normal")
                self.log.insert("end", value)
                self.log.see("end")
                self.log.config(state="disabled")
                if kind == "done":
                    self.running = False
                    self.start_button.config(state="normal")
                    self.stop_button.config(state="disabled")
        except queue.Empty:
            pass
        self.after(100, self.drain)

    def close(self) -> None:
        if self.running:
            self.stop()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
