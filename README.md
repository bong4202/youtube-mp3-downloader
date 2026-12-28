# youtube-mp3-downloader
Cross-platform YouTube playlist and video downloader that exports MP3 audio.
# YouTube to MP3 Downloader

A small cross-platform desktop app that downloads YouTube playlists or individual videos and converts their audio to MP3.

> **Spotify note:** Spotify links may work through yt-dlp, but Spotify support has not been tested or verified.

## Features

- Playlist and single-video modes
- 128–320 kbps MP3 output
- Optional cover-art embedding
- Playlist index numbering
- Configurable download folder
- Download progress, stop control, and clear error messages

## Requirements

- Python 3.9 or newer
- FFmpeg and FFprobe available on `PATH`
- Internet access

FFmpeg installation:

- Windows: install FFmpeg and add its `bin` directory to `PATH`
- macOS: `brew install ffmpeg`
- Linux: use your distribution package manager, for example `sudo apt install ffmpeg`

## Run

```bash
python -m pip install -r requirements.txt
python youtube_playlist_to_mp3.py
```

On macOS or Linux, if the `python` command is unavailable, use `python3`.

## Development

```bash
python -m compileall -q youtube_playlist_to_mp3.py
python -m unittest discover -s tests
```

## Responsible use

Only download content you are authorized to download and use. Respect YouTube's Terms of Service and applicable copyright law.

## License

MIT
