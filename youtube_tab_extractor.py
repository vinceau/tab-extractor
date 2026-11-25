
#!/usr/bin/env python3

import argparse
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path
from urllib.parse import urlparse


def parse_time(value: str) -> float:
    """Convert seconds, MM:SS, or HH:MM:SS into seconds."""
    try:
        parts = value.split(":")

        if len(parts) == 1:
            return float(parts[0])

        if len(parts) == 2:
            minutes, seconds = parts
            return int(minutes) * 60 + float(seconds)

        if len(parts) == 3:
            hours, minutes, seconds = parts
            return (
                int(hours) * 3600
                + int(minutes) * 60
                + float(seconds)
            )

        raise ValueError

    except ValueError:
        raise argparse.ArgumentTypeError(
            f"Invalid time format: {value}. "
            "Use seconds, MM:SS, or HH:MM:SS."
        )


def run(command, capture=False):
    """Run a subprocess and report errors."""
    result = subprocess.run(
        command,
        text=True,
        capture_output=capture,
    )

    if result.returncode != 0:
        if result.stderr:
            print("\nCommand failed:")
            print(" ".join(str(arg) for arg in command))
            print("\nError output:")
            print(result.stderr)

        raise RuntimeError(
            f"Command exited with status {result.returncode}"
        )

    return result


def check_dependencies(is_youtube: bool):
    """Check that required executables are installed."""
    required = ["ffmpeg"]

    if is_youtube:
        required.append("yt-dlp")

    missing = [
        executable
        for executable in required
        if shutil.which(executable) is None
    ]

    if missing:
        raise RuntimeError(
            "Missing required dependencies: "
            + ", ".join(missing)
            + "\nInstall them before running this script."
        )


def is_youtube_url(value: str) -> bool:
    """Determine whether the input is an HTTP(S) URL."""
    parsed = urlparse(value)
    return parsed.scheme in ("http", "https")


def download_video(
    url: str,
    work_dir: Path,
    resolution: int,
) -> Path:
    """Download a video-only stream at the requested maximum resolution."""
    output_template = str(work_dir / "source.%(ext)s")

    print(f"Downloading video (max {resolution}p, no audio)...")

    result = run(
        [
            "yt-dlp",
            "--no-warnings",
            "--no-progress",
            "--no-playlist",
            "-f",
            f"bv[height<={resolution}]",
            "-o",
            output_template,
            "--print",
            "after_move:filepath",
            url,
        ],
        capture=True,
    )

    output_path = result.stdout.strip().splitlines()[-1]
    video_path = Path(output_path)

    if not video_path.exists():
        raise RuntimeError(
            f"Downloaded video could not be found: {video_path}"
        )

    print(f"Downloaded: {video_path.name}")

    return video_path


def get_video_input(
    source: str,
    work_dir: Path,
    resolution: int,
) -> tuple[Path, bool]:
    """
    Resolve the input source.

    Returns:
        (video_path, is_temporary)

    YouTube downloads are temporary. Local files are never modified.
    """
    if is_youtube_url(source):
        video_path = download_video(
            source,
            work_dir,
            resolution,
        )
        return video_path, True

    video_path = Path(source).expanduser().resolve()

    if not video_path.exists():
        raise RuntimeError(
            f"Video file does not exist: {video_path}"
        )

    if not video_path.is_file():
        raise RuntimeError(
            f"Input is not a file: {video_path}"
        )

    print(f"Using local video: {video_path}")

    return video_path, False


def extract_frames(
    video_path: Path,
    frames_dir: Path,
    start: float,
    end: float,
    interval: float,
    crop_percentage: float,
    crop_position: str,
):
    """Extract frames at regular intervals, including the first frame."""
    duration = end - start

    frames_dir.mkdir(parents=True, exist_ok=True)

    crop_fraction = crop_percentage / 100

    if crop_position == "bottom":
        crop_y = f"ih-ih*{crop_fraction}"
    else:
        crop_y = "0"

    video_filter = (
        f"fps=1/{interval}:start_time=0,"
        f"crop=iw:ih*{crop_fraction}:0:{crop_y}"
    )

    output_pattern = str(frames_dir / "frame_%04d.jpg")

    print(
        f"Extracting frames every {interval} seconds "
        f"from {start}s to {end}s..."
    )

    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            str(start),
            "-i",
            str(video_path),
            "-t",
            str(duration),
            "-vf",
            video_filter,
            "-q:v",
            "2",
            output_pattern,
        ]
    )

    frames = sorted(frames_dir.glob("frame_*.jpg"))

    if not frames:
        raise RuntimeError(
            "No frames were extracted. Check the timestamps and video."
        )

    print(f"Extracted {len(frames)} frames.")

    return frames


def generate_html(
    frames: list[Path],
    output_dir: Path,
    source: str,
    start: float,
    end: float,
    interval: float,
):
    """Generate a standalone HTML viewer for the extracted frames."""
    image_elements = []

    for index, frame in enumerate(frames):
        filename = escape(frame.name)
        loading = "eager" if index == 0 else "lazy"

        image_elements.append(
            f"""
            <img
                src="frames/{filename}"
                alt="Tab frame {index + 1}"
                loading="{loading}"
            >
            """
        )

    images_html = "\n".join(image_elements)

    source_display = escape(source)

    if is_youtube_url(source):
        source_html = (
            f'<a href="{escape(source, quote=True)}" target="_blank">'
            "YouTube video</a>"
        )
    else:
        source_html = source_display

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>YouTube Tab Extractor</title>

    <style>
        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            padding: 20px;
            background: #181818;
            color: #eee;
            font-family: Arial, sans-serif;
        }}

        header {{
            max-width: 1000px;
            margin: 0 auto 20px;
        }}

        h1 {{
            font-size: 22px;
            margin-bottom: 8px;
        }}

        .info {{
            color: #aaa;
            font-size: 13px;
            line-height: 1.6;
            overflow-wrap: anywhere;
        }}

        .frames {{
            max-width: 1000px;
            margin: 0 auto;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }}

        .frames img {{
            display: block;
            width: 100%;
            height: auto;
            border-radius: 4px;
            background: #222;
        }}

        a {{
            color: #8ab4f8;
        }}
    </style>
</head>

<body>
    <header>
        <h1>Tab Extractor</h1>

        <div class="info">
            <div>Frames: {len(frames)}</div>
            <div>Interval: {interval} seconds</div>
            <div>Time range: {start}–{end} seconds</div>
            <div>Source: {source_html}</div>
        </div>
    </header>

    <main class="frames">
        {images_html}
    </main>
</body>
</html>
"""

    html_path = output_dir / "index.html"
    html_path.write_text(html, encoding="utf-8")

    print(f"Generated: {html_path}")


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Extract tablature frames from a YouTube video "
            "or local video file into a vertically scrollable HTML viewer."
        )
    )

    parser.add_argument(
        "source",
        help="YouTube URL or path to a local video file",
    )

    parser.add_argument(
        "--start",
        type=parse_time,
        required=True,
        help="Start timestamp (seconds, MM:SS, or HH:MM:SS)",
    )

    parser.add_argument(
        "--end",
        type=parse_time,
        required=True,
        help="End timestamp (seconds, MM:SS, or HH:MM:SS)",
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=2.5,
        help="Seconds between extracted frames (default: 2.5)",
    )

    parser.add_argument(
        "--resolution",
        type=int,
        choices=[480, 720],
        default=720,
        help="Maximum YouTube download resolution (default: 720)",
    )

    parser.add_argument(
        "--crop-percentage",
        type=float,
        default=50,
        help="Percentage of video height to retain (default: 50)",
    )

    parser.add_argument(
        "--crop-position",
        choices=["top", "bottom"],
        default="bottom",
        help="Which part of the video to retain (default: bottom)",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("tab_output"),
        help="Output directory (default: tab_output)",
    )

    args = parser.parse_args()

    if args.start < 0:
        parser.error("--start cannot be negative")

    if args.end <= args.start:
        parser.error("--end must be greater than --start")

    if args.interval <= 0:
        parser.error("--interval must be greater than zero")

    if not 0 < args.crop_percentage <= 100:
        parser.error("--crop-percentage must be between 0 and 100")

    output_dir = args.output.expanduser()
    frames_dir = output_dir / "frames"
    work_dir = output_dir / "_work"

    try:
        youtube_input = is_youtube_url(args.source)
        check_dependencies(youtube_input)

        output_dir.mkdir(parents=True, exist_ok=True)

        # Remove frames and temporary files from previous runs.
        if frames_dir.exists():
            shutil.rmtree(frames_dir)

        if work_dir.exists():
            shutil.rmtree(work_dir)

        work_dir.mkdir(parents=True)

        video_path, is_temporary = get_video_input(
            args.source,
            work_dir,
            args.resolution,
        )

        frames = extract_frames(
            video_path=video_path,
            frames_dir=frames_dir,
            start=args.start,
            end=args.end,
            interval=args.interval,
            crop_percentage=args.crop_percentage,
            crop_position=args.crop_position,
        )

        generate_html(
            frames=frames,
            output_dir=output_dir,
            source=args.source,
            start=args.start,
            end=args.end,
            interval=args.interval,
        )

        # Only downloaded videos are temporary.
        if is_temporary:
            shutil.rmtree(work_dir)
        else:
            work_dir.rmdir()

        print("\nDone!")
        print(f"Open: {output_dir / 'index.html'}")

    except (RuntimeError, OSError) as error:
        print(f"\nError: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
