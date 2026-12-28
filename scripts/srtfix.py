"""Check and repair .srt subtitles.

Usage: python srtfix.py IN.srt [-o OUT.srt] [--shift SECONDS] [--sync OLD=NEW (one or two)] [--from ENCODING]

Without -o it only looks. The original is never overwritten.
"""
import argparse
import re
import sys
from pathlib import Path

TIME = r"(?:(\d+):)?(\d{1,2}):(\d{1,2})(?:[,.](\d{1,3}))?"
CUE = re.compile(rf"^\s*{TIME}\s*-->\s*{TIME}(.*)$")
TRY = ("cp1256", "cp1252", "cp1250", "cp1251", "cp1253", "cp1254", "cp1255", "gb18030", "shift_jis", "euc_kr")
GAP = 1  # ms between two cues after trimming an overlap


class Stop(Exception):
    pass


def to_ms(hours, minutes, seconds, part):
    return (int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds)) * 1000 + int((part or "0").ljust(3, "0"))


def read_time(text):
    found = re.fullmatch(TIME, text.strip())
    if not found:
        raise Stop(f"Can't read the time '{text}'. Write it like 00:01:10 or 01:40:09.500")
    return to_ms(*found.groups())


def show_time(ms):
    seconds, part = divmod(int(ms), 1000)
    return f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02},{part:03}"


def decode(data, encoding=None):
    if encoding:
        try:
            return data.decode(encoding), encoding
        except (UnicodeDecodeError, LookupError) as problem:
            raise Stop(f"Can't read the file as {encoding}: {problem}")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16"), "utf-16"
    try:
        return data.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        lines = [l for l in data.splitlines() if any(b > 127 for b in l)]
        sample = max(lines[:200], key=lambda l: sum(b > 127 for b in l))
        options = []
        for name in TRY:
            try:
                options.append(f"  {name:10} {sample.decode(name)}")
            except UnicodeDecodeError:
                pass
        raise Stop("This file isn't UTF-8. Here is one line read in different ways. Pick the one that is\n"
                   "real words and run again with --from NAME:\n" + "\n".join(options))


def parse(text):
    """Return [start, end, text] for each cue."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    starts = [i for i, line in enumerate(lines) if CUE.match(line)]
    cues = []
    for here, after in zip(starts, starts[1:] + [None]):
        found = CUE.match(lines[here]).groups()
        body = lines[here + 1:after]
        # The next cue's number sits just above its time. Only drop it when a blank
        # line comes before it, so that dialogue such as "42" survives.
        if after is not None and body and body[-1].strip().isdigit() and (len(body) == 1 or not body[-2].strip()):
            body.pop()
        words = "\n".join(line.rstrip() for line in body if line.strip())
        cues.append([to_ms(*found[:4]), to_ms(*found[4:8]), words])
    return cues


def problems(cues):
    order = sum(b[0] < a[0] for a, b in zip(cues, cues[1:]))
    overlap = sum(a[0] <= b[0] < a[1] for a, b in zip(cues, cues[1:]))
    return {"empty": sum(not c[2] for c in cues), "out of order": order, "overlapping": overlap,
            "ending before they start": sum(c[1] <= c[0] for c in cues)}


def retime(cues, shift=0, points=()):
    if len(points) > 2:
        raise Stop("Give one or two --sync points.")
    scale, move = 1.0, shift
    if len(points) == 1:
        move = points[0][1] - points[0][0]
    elif points:
        (old1, new1), (old2, new2) = sorted(points)
        if old1 == old2 or new2 <= new1:
            raise Stop("The two --sync points must be at different times, in the same order.")
        scale = (new2 - new1) / (old2 - old1)
        move = new1 - old1 * scale
        if not 0.9 < scale < 1.1:
            raise Stop(f"Those points would change the speed by {abs(scale - 1):.0%}. One of the times is probably wrong.")
    return [[round(s * scale + move), round(e * scale + move), t] for s, e, t in cues], scale


def clean(cues):
    """Sort, drop empty cues and ones before the start, and trim overlaps."""
    kept = sorted(([max(0, s), e, t] for s, e, t in cues if t and e > 0), key=lambda c: c[0])
    for one, two in zip(kept, kept[1:]):
        if one[0] < two[0] < one[1] + GAP and two[0] - GAP > one[0]:
            one[1] = two[0] - GAP
    for cue in kept:
        if cue[1] <= cue[0]:
            cue[1] = cue[0] + 1000
    return kept


def write(cues):
    return "\n".join(f"{n}\n{show_time(s)} --> {show_time(e)}\n{t}\n" for n, (s, e, t) in enumerate(cues, 1))


def main(argv=None):
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("file")
    ask.add_argument("-o", "--out")
    ask.add_argument("--shift", type=float, default=0, metavar="SECONDS")
    ask.add_argument("--sync", action="append", default=[], metavar="OLD=NEW")
    ask.add_argument("--from", dest="encoding")
    args = ask.parse_args(argv)
    try:
        if args.shift and args.sync:
            raise Stop("Use --shift or --sync, not both.")
        source = Path(args.file)
        text, encoding = decode(source.read_bytes(), args.encoding)
        cues = parse(text)
        if not cues:
            raise Stop("No subtitles found in this file.")
        print(f"{len(cues)} subtitles, {show_time(cues[0][0])} to {show_time(cues[-1][1])}, {encoding}")
        for name, count in problems(cues).items():
            if count:
                print(f"  {count} {name}")
        if not args.out:
            if args.shift or args.sync:
                raise Stop("Add -o OUT.srt to save the result.")
            return 0
        target = Path(args.out)
        if target.exists():
            raise Stop(f"{target} already exists. Pick another name.")
        points = []
        for pair in args.sync:
            old, _, new = pair.partition("=")
            points.append((read_time(old), read_time(new)))
        moved, scale = retime(cues, round(args.shift * 1000), points)
        fixed = clean(moved)
        if not fixed:
            raise Stop("That would move every subtitle before the start of the film.")
        target.write_text(write(fixed), encoding="utf-8", newline="\n")
        print(f"Saved {len(fixed)} subtitles to {target}, {show_time(fixed[0][0])} to {show_time(fixed[-1][1])}"
              + (f", speed changed by {scale - 1:+.3%}" if scale != 1 else ""))
        if len(fixed) < len(cues):
            print(f"  {len(cues) - len(fixed)} empty or before the start were removed")
    except (Stop, OSError) as problem:
        print(f"Stopped: {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
