import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk
from typing import Optional


DEFAULT_DOWNLOAD_DIR = Path.home() / "Music" / "YouTube MP3"


def find_ffmpeg() -> Optional[str]:
    return shutil.which("ffmpeg")


def find_ffprobe() -> Optional[str]:
    return shutil.which("ffprobe")


def find_deno() -> Optional[str]:
    return shutil.which("deno")


class YouTubeMP3App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.cancel_event = threading.Event()
        self.worker: Optional[threading.Thread] = None

        root.title("YouTube to MP3")
        root.geometry("720x520")
        root.minsize(620, 470)

        self.url_var = tk.StringVar()
        self.folder_var = tk.StringVar(value=str(DEFAULT_DOWNLOAD_DIR))
        self.mode_var = tk.StringVar(value="playlist")
        self.quality_var = tk.StringVar(value="320")
        self.embed_thumbnail_var = tk.BooleanVar(value=True)

        main = ttk.Frame(root, padding=20)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="YouTube Playlist or Video to MP3", font=("TkDefaultFont", 16, "bold")).pack(
            pady=(0, 16)
        )

        ttk.Label(main, text="YouTube URL").pack(anchor="w")
        url_frame = ttk.Frame(main)
        url_frame.pack(fill="x", pady=(4, 10))
        ttk.Entry(url_frame, textvariable=self.url_var).pack(side="left", fill="x", expand=True)
        ttk.Button(url_frame, text="Paste", command=self.paste).pack(side="left", padx=(8, 0))

        ttk.Label(main, text="Download folder").pack(anchor="w")
        folder_frame = ttk.Frame(main)
        folder_frame.pack(fill="x", pady=(4, 10))
        ttk.Entry(folder_frame, textvariable=self.folder_var).pack(side="left", fill="x", expand=True)
        ttk.Button(folder_frame, text="Browse", command=self.select_folder).pack(side="left", padx=(8, 0))

        options = ttk.Frame(main)
        options.pack(fill="x", pady=(4, 10))
        mode_frame = ttk.LabelFrame(options, text="Source", padding=10)
        mode_frame.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Radiobutton(mode_frame, text="Playlist", variable=self.mode_var, value="playlist").pack(side="left")
        ttk.Radiobutton(mode_frame, text="Single video", variable=self.mode_var, value="single").pack(
            side="left", padx=(12, 0)
        )

        quality_frame = ttk.LabelFrame(options, text="MP3 quality", padding=10)
        quality_frame.pack(side="right")
        ttk.Combobox(
            quality_frame,
            textvariable=self.quality_var,
            values=("320", "256", "192", "128"),
            state="readonly",
            width=8,
        ).pack()

        ttk.Checkbutton(
            main,
            text="Embed thumbnail as cover art",
            variable=self.embed_thumbnail_var,
        ).pack(anchor="w", pady=(0, 10))

        button_frame = ttk.Frame(main)
        button_frame.pack(pady=(4, 12))
        self.download_button = ttk.Button(button_frame, text="Download MP3", command=self.start_download)
        self.download_button.pack(side="left", padx=4)
        self.stop_button = ttk.Button(button_frame, text="Stop", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=4)
        ttk.Button(button_frame, text="Open Folder", command=self.open_folder).pack(side="left", padx=4)

        self.progress = ttk.Progressbar(main, length=500, mode="determeterminate")
        self.progress.pack(fill="x", pady=(8, 6))
        self.status = ttk.Label(main, text="Ready")
        self.status.pack(anchor="w")

    def select_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.folder_var.get())
        if folder:
            self.folder_var.set(folder)

    def paste(self) -> None:
        try:
            self.url_var.set(self.root.clipboard_get())
        except tk.TclError:
            self.set_status("Clipboard is empty or unavailable")

    def open_folder(self) -> None:
        folder = Path(self.folder_var.get()).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(folder)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(folder)])
        else:
            subprocess.Popen(["xdg-open", str(folder)])

    def set_status(self, message: str) -> None:
        self.root.after(0, lambda: self.status.config(text=message))

    def set_progress(self, value: float) -> None:
        self.root.after(0, lambda: self.progress.config(value=value))

    def set_running(self, running: bool) -> None:
        def update() -> None:
            self.download_button.configure(state="disabled" if running else "normal")
            self.stop_button.configure(state="normal" if running else "disabled")

        self.root.after(0, update)

    def stop(self) -> None:
        self.cancel_event.set()
        self.set_status("Stopping...")

    def progress_hook(self, data: dict) -> None:
        if self.cancel_event.is_set():
            raise DownloadCancelled()

        status = data.get("status")
        if status == "downloading":
            percent = data.get("_percent_str", "0%").replace("%", "").strip()
            try:
                value = min(100.0, max(0.0, float(percent)))
            except (TypeError, ValueError):
                value = 0.0
            self.set_progress(value)
            downloaded = data.get("_downloaded_bytes_str")
            speed = data.get("_speed_str")
            eta = data.get("_eta_str")
            parts = [p for p in (downloaded, speed, eta) if p]
            detail = " | ".join(parts)
            self.set_status(f"Downloading... {value:.1f}%{(' | ' + detail) if detail else ''}")
        elif status == "finished":
            self.set_progress(100)
            self.set_status("Converting to MP3...")

    def download(self, url: str) -> None:
        try:
            import yt_dlp
        except ImportError:
            self.set_status("yt-dlp is not installed. Run: python -m pip install -r requirements.txt")
            self.set_running(False)
            return

        ffmpeg = find_ffmpeg()
        ffprobe = find_ffprobe()
        if not ffmpeg or not ffprobe:
            self.set_status("FFmpeg and FFprobe are required. Install FFmpeg and restart the app.")
            self.set_running(False)
            return

        folder = Path(self.folder_var.get()).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        single = self.mode_var.get() == "single"
        quality = self.quality_var.get()
        filename_template = "%(playlist_index>03)s - %(uploader)s - %(title)s.%(ext)s"
        if single:
            filename_template = "%(uploader)s - %(title)s.%(ext)s"

        postprocessors = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": quality,
            },
            {"key": "FFmpegMetadata", "add_metadata": True, "add_chapters": True},
        ]
        if self.embed_thumbnail_var.get():
            postprocessors.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})

        options = {
            "format": "bestaudio/best",
            "ffmpeg_location": os.path.dirname(ffmpeg),
            "outtmpl": str(folder / filename_template),
            "progress_hooks": [self.progress_hook],
            "noplaylist": single,
            "overwrites": False,
            "continuedl": True,
            "restrictfilenames": False,
            "writethumbnail": self.embed_thumbnail_var.get(),
            "postprocessors": postprocessors,
            "quiet": True,
            "no_warnings": False,
        }

        deno = find_deno()
        if deno:
            options["js_runtimes"] = {"deno": {"path": deno}}

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])
            if not self.cancel_event.is_set():
                self.set_progress(100)
                self.set_status("Download complete")
        except DownloadCancelled:
            self.set_status("Stopped")
        except Exception as exc:
            message = str(exc).strip() or exc.__class__.__name__
            self.set_status(f"Error: {message}")
        finally:
            self.cancel_event.clear()
            self.set_running(False)

    def start_download(self) -> None:
        url = self.url_var.get().strip()
        if not url:
            self.set_status("Enter a YouTube playlist or video URL")
            return
        if not url.startswith(("http://", "https://")):
            self.set_status("Enter a valid http:// or https:// URL")
            return
        if not self.folder_var.get().strip():
            self.set_status("Choose a download folder")
            return
        if self.worker and self.worker.is_alive():
            return

        self.cancel_event.clear()
        self.set_progress(0)
        self.set_status("Starting...")
        self.set_running(True)
        self.worker = threading.Thread(target=self.download, args=(url,), daemon=True)
        self.worker.start()


class DownloadCancelled(Exception):
    pass


def main() -> None:
    root = tk.Tk()
    YouTubeMP3App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
