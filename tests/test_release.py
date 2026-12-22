import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

import winter_tree_trace as tree

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def cli(self, cwd, *args, **env):
        return subprocess.run(
            [sys.executable, str(ROOT / 'winter_tree_trace.py'), *args],
            cwd=cwd, env={**{k: v for k, v in os.environ.items() if k != 'WINTER_FONT'}, **env},
            capture_output=True, text=True, timeout=30,
        )

    def test_existing_mp4_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / 'my tree.mp4'
            video.write_bytes(b'keep me')
            result = self.cli(tmp, '--output', video.name)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('--overwrite', result.stderr)
            self.assertEqual(video.read_bytes(), b'keep me')

    def test_preview_uses_requested_directory_without_ffmpeg(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'my frames'
            result = self.cli(tmp, '--preview', '--preview-dir', folder.name, PATH='')
            self.assertEqual(result.returncode, 0, result.stderr)
            frames = sorted(folder.glob('*.png'))
            self.assertEqual(len(frames), 7)
            with Image.open(frames[-1]) as image:
                self.assertEqual(image.size, (1080, 1920))
                image.verify()
            before = frames[-1].read_bytes()
            result = self.cli(tmp, '--preview', '--preview-dir', folder.name)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('--overwrite', result.stderr)
            self.assertEqual(frames[-1].read_bytes(), before)

    def test_missing_ffmpeg_has_actionable_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.cli(tmp, PATH='')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('FFmpeg with libx264', result.stderr)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_preview_overwrite_preserves_separate_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            original = folder / 'keep.txt'
            original.write_bytes(b'keep me')
            frame = folder / 'trace-preview-0.png'
            try:
                frame.symlink_to(original)
            except (OSError, NotImplementedError):
                self.skipTest('symbolic links are unavailable here')
            result = self.cli(tmp, '--preview', '--overwrite')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(original.read_bytes(), b'keep me')
            self.assertFalse(frame.is_symlink())
            with Image.open(frame) as image:
                image.verify()

    def test_highlighted_lines_were_executed_in_all_stages(self):
        observed = {}
        def audit(name, line, actual_lines):
            self.assertIn(line, actual_lines)
            observed.setdefault(name, set()).add(line)
        for start, stage in tree.STAGES:
            for offset in (.05, .26, .47, .68):
                tree.scene(start + offset, audit)
            self.assertGreater(len(observed[stage.__name__]), 1)
