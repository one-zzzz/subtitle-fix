"""Run with: python -m unittest discover tests"""
import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import srtfix as srt  # noqa: E402


def run(module, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main([str(a) for a in args])
    return code, out.getvalue() + err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name).resolve()

    def file(self, name, content="x"):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return path


class SkillFile(unittest.TestCase):
    def test_header_and_links(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        name, about = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text).groups()
        self.assertEqual(name, "subtitle-fix")
        self.assertLessEqual(len(about), 1024)
        self.assertNotRegex(about, r"[<>]|: ")
        for path in re.findall(r"\b(?:scripts|examples)/[\w.]+", text):
            self.assertTrue((ROOT / path).exists(), path)


SAMPLE = "1\n00:00:10,000 --> 00:00:12,000\nHello\n\n2\n00:00:11,500 --> 00:00:14,000\nTwo\nlines\n\n9\n00:01:40,000 --> 00:01:42,000\n42\n"


class Subtitles(Base):
    def fix(self, content, *args):
        source = self.file("in.srt", content)
        out = self.dir / "out.srt"
        code, said = run(srt, source, "-o", out, *args)
        return code, said, out.read_text(encoding="utf-8") if out.exists() else ""

    def test_shift_renumber_and_overlap(self):
        code, said, text = self.fix(SAMPLE, "--shift", "-2.5")
        self.assertEqual(code, 0, said)
        self.assertEqual(text, "1\n00:00:07,500 --> 00:00:08,999\nHello\n\n2\n00:00:09,000 --> 00:00:11,500\nTwo\nlines\n\n"
                               "3\n00:01:37,500 --> 00:01:39,500\n42\n")

    def test_two_points(self):
        _, said, text = self.fix(SAMPLE, "--sync", "00:00:10=00:00:11", "--sync", "00:01:40=00:01:45.5")
        self.assertIn("00:00:11,000 -->", text)
        self.assertIn("00:01:45,500 -->", text)
        self.assertIn("+5.000%", said)

    def test_one_point_and_bad_points(self):
        self.assertIn("00:00:12,250 -->", self.fix(SAMPLE, "--sync", "00:00:10=00:00:12.25")[2])
        (self.dir / "out.srt").unlink()
        code, said, _ = self.fix(SAMPLE, "--sync", "00:00:10=00:00:11", "--sync", "00:01:40=00:03:00")
        self.assertEqual(code, 1)
        self.assertIn("probably wrong", said)

    def test_number_as_dialogue_and_windows_lines(self):
        cues = srt.parse("1\r\n00:00:01,000 --> 00:00:02,000\r\n42\r\n\r\n2\r\n00:00:03,000 --> 00:00:04,000\r\nB\r\n")
        self.assertEqual([c[2] for c in cues], ["42", "B"])

    def test_missing_blank_line_and_short_times(self):
        cues = srt.parse("1\n00:01.5 --> 00:02.25\nA\nB\n00:00:03,000 --> 00:00:04,000 X1:0\nC")
        self.assertEqual(cues, [[1500, 2250, "A\nB"], [3000, 4000, "C"]])

    def test_old_encodings_ask_first(self):
        arabic = "1\n00:00:01,000 --> 00:00:02,000\n\u0645\u0631\u062d\u0628\u0627\n".encode("cp1256")
        code, said, text = self.fix(arabic)
        self.assertEqual((code, text), (1, ""))
        self.assertIn("\u0645\u0631\u062d\u0628\u0627", said)
        self.assertIn("\u0645\u0631\u062d\u0628\u0627", self.fix(arabic, "--from", "cp1256")[2])

    def test_utf16_and_bom(self):
        self.assertEqual(srt.decode("é".encode("utf-16"))[0], "é")
        self.assertEqual(srt.decode(b"\xef\xbb\xbfa")[0], "a")

    def test_keeps_the_original_and_other_files(self):
        source = self.file("in.srt", SAMPLE)
        self.assertEqual(run(srt, source, "-o", source)[0], 1)
        self.assertEqual(source.read_text(), SAMPLE)
        self.assertEqual(run(srt, self.file("no.srt", "nothing"))[0], 1)

    def test_all_moved_before_start(self):
        self.assertEqual(self.fix(SAMPLE, "--shift", "-500")[0], 1)


if __name__ == "__main__":
    unittest.main()
