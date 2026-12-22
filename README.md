[![한국어](https://img.shields.io/badge/Language-한국어-blue)](README.ko.md) [![English](https://img.shields.io/badge/Language-English-red)](README.md)

# Winter in Type — 3D ASCII Christmas Tree

A procedural **3D ASCII Christmas tree** that grows, lights up, and renders to a vertical MP4. The on-screen code panel highlights lines actually executed by the Python renderer, replayed at a readable pace.

<a href="media/preview.png"><img src="media/demo.gif" width="288" alt="An ASCII Christmas tree grows, lights up and scrolls through the Python lines that draw it"></a>

**[Download the 15-second silent demo](https://github.com/YOONPYOGitHub/winter-in-type/releases/download/v1.0.0/winter-in-type-trace-silent.mp4)** · [Full-resolution still](media/preview.png)

## What it renders

- A seeded 3D glyph point cloud with depth-based visibility and rotating branches.
- Falling snow, a snow-covered ground, gold spiral tinsel, ornaments, bouncing gifts, and a star reveal.
- Real Python line tracing for the featured drawing function, rendered into a scrolling code panel.
- Silent 1080 × 1920 MP4, 30 fps. No external images, soundtracks, or network calls during rendering.

## Quick start

Install Python 3.10+. Install FFmpeg with `libx264` and add it to your `PATH` for MP4 rendering; PNG previews don't need FFmpeg. Use a virtual environment:

```sh
git clone https://github.com/YOONPYOGitHub/winter-in-type.git
cd winter-in-type
python -m venv .venv
# Activate: source .venv/bin/activate (macOS/Linux)
# PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python winter_tree_trace.py --preview --preview-dir frames
python winter_tree_trace.py --output winter-in-type-trace-silent.mp4
```

The repository bundles Roboto Mono, so no system font is required. Set `WINTER_FONT` to a compatible monospaced font file if you want to experiment. Tested on macOS with Python 3.12.

Paths are relative to the current directory. Existing files are protected unless you pass `--overwrite`. For protected writes, choose a local destination that supports hard links. Run the smoke tests with `python -m unittest discover -s tests -v`.

To customize the scene, edit `BULB` and `ORN_COLOR` for colors or the effect functions for their timing. If you change a cue, update the corresponding `STAGES` timestamp as well so the code panel follows it.

## Licenses

Project code: [MIT](LICENSE). Bundled Roboto Mono: [SIL Open Font License 1.1](fonts/OFL.txt).

If you make your own variation, feel free to share it in [Issues](https://github.com/YOONPYOGitHub/winter-in-type/issues).
