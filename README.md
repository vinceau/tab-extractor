# Tab Frame Extractor

Turn [a YouTube guitar tutorial video](https://www.youtube.com/watch?v=2S2fVBcd9jY) like this:

![youtube video with tabs on the bottom](./docs/before.jpg)

Into this:

![html file with only the tabs](./docs/after.jpg)

---

Extract tablature frames from either a YouTube video or a local video
file and create a vertically scrollable HTML viewer.

For YouTube URLs, the tool downloads a video-only stream (no audio) at
up to the selected resolution. For local files, it uses the original
file directly without modifying or copying it. It then trims the
requested time range, extracts frames at a configurable interval, crops
each frame, and generates an HTML page.

No audio is extracted or included in the output.

## Features

-   Accepts either a YouTube URL or a path to a local video file.
-   Downloads video-only from YouTube, without audio.
-   Supports maximum download resolutions of **480p** and **720p**
    (default: **720p**).
-   Uses local video files directly; no download or re-encoding is
    performed.
-   Trims the video using start and end timestamps.
-   Extracts the first frame at the start of the selected range, then
    extracts frames at the configured interval.
-   Extracts frames at a configurable interval (default: every 2.5
    seconds).
-   Keeps a configurable percentage from either the **top** or
    **bottom** of each frame.
-   Generates an HTML viewer displaying the images vertically in
    chronological order.
-   Opens directly in a browser; no web server or additional Python
    packages are required.

## Requirements

-   Python 3.9 or later
-   [FFmpeg](https://ffmpeg.org/)
-   [yt-dlp](https://github.com/yt-dlp/yt-dlp) (only required when using
    a YouTube URL)

## Installation

### 1. Install FFmpeg

**macOS (Homebrew):**

``` bash
brew install ffmpeg
```

**Ubuntu / Debian:**

``` bash
sudo apt update
sudo apt install ffmpeg
```

**Windows:**

Download FFmpeg from [ffmpeg.org](https://ffmpeg.org/download.html) and
ensure `ffmpeg` is available on your `PATH`.

### 2. Install yt-dlp (YouTube input only)

**macOS (Homebrew):**

``` bash
brew install yt-dlp
```

Alternatively, install or update it with pip:

``` bash
python3 -m pip install --upgrade "yt-dlp[default]"
```

Keep yt-dlp up to date because YouTube changes can cause older versions
to fail when downloading videos.

### 3. Get the script

Save `youtube_tab_extractor.py` in your working directory.

No additional Python packages are required.

## Usage

``` bash
python3 youtube_tab_extractor.py SOURCE --start START --end END [OPTIONS]
```

`SOURCE` is either a YouTube URL or a path to a local video file. The
start and end timestamps are required.

### YouTube example

Extract frames from 1:20 to 3:45:

``` bash
python3 youtube_tab_extractor.py \
  "https://www.youtube.com/watch?v=VIDEO_ID" \
  --start 01:20 \
  --end 03:45
```

By default, this downloads up to 720p, extracts a frame every 2.5
seconds, and keeps the bottom 50% of each frame.

### Local video example

``` bash
python3 youtube_tab_extractor.py \
  "~/Videos/guitar-tutorial.mp4" \
  --start 01:20 \
  --end 03:45
```

The local file is used directly. It is not copied, modified, or
re-encoded. Audio in the local source file is ignored; no audio is
extracted or added to the output.

### Additional examples

#### Download at up to 480p

The resolution option only affects YouTube downloads. It has no effect
on local files.

``` bash
python3 youtube_tab_extractor.py \
  "https://www.youtube.com/watch?v=VIDEO_ID" \
  --start 01:20 \
  --end 03:45 \
  --resolution 480
```

#### Keep the bottom 40%

``` bash
python3 youtube_tab_extractor.py \
  "https://www.youtube.com/watch?v=VIDEO_ID" \
  --start 01:20 \
  --end 03:45 \
  --crop-percentage 40
```

#### Keep the top 30%

Useful when the tablature appears near the top of the video:

``` bash
python3 youtube_tab_extractor.py \
  "https://www.youtube.com/watch?v=VIDEO_ID" \
  --start 01:20 \
  --end 03:45 \
  --crop-percentage 30 \
  --crop-position top
```

#### Extract a frame every 8 seconds

``` bash
python3 youtube_tab_extractor.py \
  "~/Videos/guitar-tutorial.mp4" \
  --start 01:20 \
  --end 03:45 \
  --interval 8
```

#### Use a custom output directory

``` bash
python3 youtube_tab_extractor.py \
  "~/Videos/guitar-tutorial.mp4" \
  --start 80 \
  --end 225 \
  --interval 3 \
  --output my_song
```

## Options

  -------------------------------------------------------------------------------
  Option                            Required              Default Description
  --------------------- -------------------- -------------------- ---------------
  `source`                               Yes                  --- YouTube URL or
                                                                  path to a local
                                                                  video file

  `--start`                              Yes                  --- Start timestamp

  `--end`                                Yes                  --- End timestamp

  `--interval`                            No                `2.5` Seconds between
                                                                  extracted
                                                                  frames

  `--resolution`                          No                `720` Maximum YouTube
                                                                  download
                                                                  resolution:
                                                                  `480` or `720`.
                                                                  Ignored for
                                                                  local files

  `--crop-percentage`                     No                 `50` Percentage of
                                                                  each frame to
                                                                  retain (greater
                                                                  than 0 and up
                                                                  to 100)

  `--crop-position`                       No             `bottom` Which edge to
                                                                  retain: `top`
                                                                  or `bottom`

  `--output`                              No         `tab_output` Output
                                                                  directory
  -------------------------------------------------------------------------------

### Timestamp formats

Start and end times accept:

-   Seconds: `80`
-   Minutes and seconds: `01:20`
-   Hours, minutes and seconds: `00:01:20`

The end timestamp must be later than the start timestamp.

### Cropping behaviour

`--crop-percentage` specifies how much of the frame to **keep**, not how
much to remove.

  Command                                         Result
  ----------------------------------------------- -----------------------
  `--crop-percentage 50 --crop-position bottom`   Keep the bottom 50%
  `--crop-percentage 30 --crop-position bottom`   Keep the bottom 30%
  `--crop-percentage 30 --crop-position top`      Keep the top 30%
  `--crop-percentage 100`                         Keep the entire frame

## Output

By default, the tool creates:

``` text
tab_output/
├── index.html
└── frames/
    ├── frame_0001.jpg
    ├── frame_0002.jpg
    ├── frame_0003.jpg
    └── ...
```

Open `index.html` in your browser to view the extracted images. They are
displayed vertically in chronological order and can be scrolled through
like a long sheet of tablature.

The `_work/` directory is temporary. It is removed after successful
processing. For YouTube input, the downloaded source video is stored
there temporarily and deleted after extraction. For local input, the
original file remains in its original location and is never deleted or
changed.

Running the tool again with the same output directory replaces the
previous `frames/` directory and its extracted images.

## Notes and limitations

-   The selected YouTube resolution is a **maximum**. If the video does
    not provide that resolution, yt-dlp selects the best available
    video-only format at or below it.
-   `--resolution` only affects YouTube downloads. Local files are
    processed at their existing resolution.
-   The first frame is anchored to the beginning of the selected time
    range. Subsequent frames are extracted at the requested interval.
-   The extraction interval is fixed. This works best for tutorials
    where the tablature changes at regular intervals.
-   If the tab changes at irregular times, a fixed interval may capture
    a frame between changes or miss a tab position. Visual-change
    detection could be a future improvement.
-   The crop is applied identically to every extracted frame. Choose a
    percentage and position that consistently contain the tablature
    throughout the selected section.
-   No audio is downloaded, extracted, or included.
-   Use this tool only for videos you are permitted to download, and
    respect the creator's rights and YouTube's terms.

## Troubleshooting

### `ffmpeg` is missing or not in PATH

Install FFmpeg using the instructions above, then check that this
command works:

``` bash
ffmpeg -version
```

### `yt-dlp` is missing or not in PATH

This only matters when using a YouTube URL. Install yt-dlp, then check:

``` bash
yt-dlp --version
```

If YouTube downloads fail, update yt-dlp:

``` bash
python3 -m pip install --upgrade "yt-dlp[default]"
```

### YouTube download fails with HTTP 403

YouTube periodically changes how video streams are delivered. An
outdated yt-dlp version can stop working even when it can identify the
video and its formats. Update yt-dlp first, then retry:

``` bash
python3 -m pip install --upgrade "yt-dlp[default]"
```

If you have multiple Python installations, check which executable is
being used:

``` bash
which yt-dlp
yt-dlp --version
python3 -m yt_dlp --version
```

### No frames were extracted

Check that:

-   The start and end timestamps are within the video's duration.
-   The end timestamp is later than the start timestamp.
-   FFmpeg can read the input video.

You can inspect a local video's metadata and duration with:

``` bash
ffmpeg -i "/path/to/video.mp4"
```
