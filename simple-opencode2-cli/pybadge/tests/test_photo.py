import os
import pathlib
import subprocess
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "pybadge-photo"


class PhotoTest(unittest.TestCase):
    def test_missing_device_is_reported(self):
        result = subprocess.run([str(SCRIPT), "out.jpg", "/missing-camera"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Camera device not found", result.stderr)

    def test_camera_and_output_are_passed_to_ffmpeg(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = pathlib.Path(directory)
            fake = folder / "ffmpeg"
            fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$ARG_LOG"\n')
            fake.chmod(0o755)
            log = folder / "arguments"
            output = folder / "image with spaces.jpg"
            env = dict(os.environ, PATH=str(folder) + os.pathsep + os.environ.get("PATH", ""), ARG_LOG=str(log))
            subprocess.run([str(SCRIPT), str(output), "/dev/null"], env=env, check=True)
            args = log.read_text().splitlines()
            self.assertEqual(args[args.index("-i") + 1], "/dev/null")
            self.assertEqual(args[-1], str(output))
            self.assertIn("video4linux2", args)


if __name__ == "__main__":
    unittest.main()
