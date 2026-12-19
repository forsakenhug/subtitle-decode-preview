import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("subtitle_decode_preview.py")


class PreviewCLI(unittest.TestCase):
    def run_cli(self, name, data, *options):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / name
            path.write_bytes(data)
            run = subprocess.run([sys.executable, CLI, path, *options],
                                 capture_output=True, text=True, check=False)
            self.assertEqual(path.read_bytes(), data)
            return run

    def test_default_czech_readings_are_both_valid_but_different(self):
        data = "1\n00:00:01,000 --> 00:00:02,000\nPříští vlak\n".encode("cp1250")
        run = self.run_cli("czech.srt", data, "--encoding", "cp1250", "--encoding", "cp1252")
        self.assertEqual(run.returncode, 0)
        parsed = json.loads(run.stdout)
        self.assertEqual(parsed["candidates"]["utf-8"]["status"], "invalid")
        self.assertEqual(parsed["differences"][0]["readings"],
                         {"cp1250": "Příští vlak", "cp1252": "Pøíští vlak"})

    def test_ascii_is_compatible_but_has_no_differences(self):
        run = self.run_cli("ascii.srt", b"Hello\n")
        self.assertEqual(run.returncode, 0)
        parsed = json.loads(run.stdout)
        self.assertEqual(len(parsed["candidates"]), 5)
        self.assertEqual(parsed["differences"], [])

    def test_decode_whole_file_before_reporting_success(self):
        run = self.run_cli("late.srt", b"Hello\n" * 200 + b"\x82", "--encoding", "cp932")
        self.assertEqual(run.returncode, 1)
        self.assertEqual(json.loads(run.stdout)["candidates"]["cp932"]["byte_offset"], 1200)

    def test_webvtt_never_falls_back_to_legacy(self):
        run = self.run_cli("old.vtt", b"WEBVTT\n\xe9")
        self.assertEqual(run.returncode, 1)
        self.assertEqual(list(json.loads(run.stdout)["candidates"]), ["utf-8"])
        self.assertEqual(self.run_cli("old.vtt", b"WEBVTT\n", "--encoding", "cp1252").returncode, 2)

    def test_bom_and_bound(self):
        run = self.run_cli("bom.vtt", b"\xef\xbb\xbfWEBVTT\n")
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout)["bom"], "utf-8-sig")
        self.assertEqual(self.run_cli("big.srt", b"x" * (2 * 1024 * 1024 + 1)).returncode, 2)


if __name__ == "__main__":
    unittest.main()
