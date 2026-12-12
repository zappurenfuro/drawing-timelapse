"""End-to-end regression test. Run with python -m unittest test_render."""

import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
import numpy as np
from PIL import Image

SKILL = Path(__file__).resolve().parent / "skills" / "drawing-timelapse"


class DrawingTests(unittest.TestCase):
    def test_portrait(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "proof"
            cmd = [
                sys.executable,
                str(SKILL / "scripts/render.py"),
                str(SKILL / "assets/radio.py"),
                "--out",
                str(target),
                "--film",
                "--duration",
                "6",
                "--fps",
                "10",
                "--height",
                "360",
            ]
            subprocess.run(cmd, check=True)
            with zipfile.ZipFile(target / "layers.ora") as z:
                self.assertEqual(z.read("mimetype"), b"image/openraster")
                stack = ET.fromstring(z.read("stack.xml")).find("stack")
                self.assertEqual(len(stack), 13)
                canvas = Image.new("RGBA", (800, 1000))
                for i, layer in enumerate(reversed(stack)):
                    plane = Image.open(io.BytesIO(z.read(layer.get("src")))).convert(
                        "RGBA"
                    )
                    self.assertTrue(plane.getbbox())
                    self.assertEqual(layer.get("visibility") == "hidden", i in (1, 2))
                    if i == 4:
                        # Catch inverted masks when many overlapping occluders are subtracted.
                        self.assertGreater(plane.getpixel((344, 518))[3], 200)
                        for xy in [
                            (238, 437),
                            (418, 399),
                            (350, 181),
                            (610, 377),
                            (472, 935),
                        ]:
                            self.assertEqual(plane.getpixel(xy)[3], 0)
                    if i not in (1, 2):
                        canvas.alpha_composite(plane)
                with Image.open(target / "portrait.png") as ref:
                    error = np.abs(
                        np.asarray(canvas, dtype=float)
                        - np.asarray(ref.convert("RGBA"))
                    ).mean()
                self.assertLess(error, 1)
            self.assertTrue((target / "review.png").is_file())
            self.assertTrue((target / "base-pass.png").is_file())
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
