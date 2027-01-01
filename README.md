# subtitle-fix

[![Tests](https://github.com/one-zzzz/subtitle-fix/actions/workflows/tests.yml/badge.svg)](https://github.com/one-zzzz/subtitle-fix/actions/workflows/tests.yml)

A skill for [Claude](https://claude.com). Fix .srt subtitles that are late, drifting, overlapping or full of broken letters.

> "These subtitles are 2 seconds late"

Subtitles go wrong in two ways. Some are off by the same amount everywhere. Others start fine and get worse, because they were made for another version of the film. The fix for one makes the other worse, so this skill works out which one you have.

## Example

```
$ python scripts/srtfix.py film.srt
3 subtitles, 00:01:10,000 to 01:40:02,500, utf-8
  1 overlapping

$ python scripts/srtfix.py film.srt -o fixed.srt --sync 00:01:10=00:01:12.5 --sync 01:40:00=01:40:09
3 subtitles, 00:01:10,000 to 01:40:02,500, utf-8
  1 overlapping
Saved 3 subtitles to fixed.srt, 00:01:12,500 to 01:40:11,503, speed changed by +0.110%
```

## What it fixes

- The same delay everywhere, with one shift
- Drift, with two points you know
- Broken letters from old encodings, such as Arabic or Greek files. It shows you the options and you pick
- Overlaps, wrong order and messy numbers

The original file is never changed.

## Install

**Claude Code:** run this, then start a new session.

```
git clone https://github.com/one-zzzz/subtitle-fix "$HOME/.claude/skills/subtitle-fix"
```

**Claude app:** download [subtitle-fix.zip](https://github.com/one-zzzz/subtitle-fix/releases/latest/download/subtitle-fix.zip) and upload it where you manage your skills.

It needs Python 3.10 or newer, and no other packages.

## More skills

- [tidy-folder](https://github.com/one-zzzz/tidy-folder): sort a messy folder, with a plan first and an undo
- [repo-privacy-check](https://github.com/one-zzzz/repo-privacy-check): find leaked keys and emails in a git repository
- [pixel-avatar](https://github.com/one-zzzz/pixel-avatar): draw pixel-art profile pictures
- [find-an-issue](https://github.com/one-zzzz/find-an-issue): find open source issues nobody has taken

## Tests

```
python -m unittest discover tests
```

## License

[MIT](LICENSE)
