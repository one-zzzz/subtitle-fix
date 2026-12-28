---
name: subtitle-fix
description: Repair .srt subtitle files that are out of sync, drift further off as the film goes on, show broken letters, overlap or have messy numbering. Use this whenever someone says subtitles are early, late, delayed, out of sync or showing strange symbols, or wants an .srt shifted, resynced, cleaned or converted to UTF-8.
---

# Subtitle fix

There are two different sync problems, and the fix for one makes the other worse. Find out which it is first.

- **Off by the same amount everywhere**: the video starts at another point. Shift it.
- **Fine at the start, worse later**: the subtitles were made for another frame rate or cut. Stretch it with two points.

Ask for one line of dialogue near the start and one near the end, with the time each is really spoken. Two points settle the question. If the person can only say "about 2 seconds late", shift by that and let them check.

## Fix it

```
python scripts/srtfix.py IN.srt                          # look only: count, length, problems, encoding
python scripts/srtfix.py IN.srt -o OUT.srt --shift -2.5  # show everything 2.5 seconds earlier
python scripts/srtfix.py IN.srt -o OUT.srt --sync 00:01:10=00:01:12.5 --sync 01:40:00=01:40:09
```

In `--sync A=B`, A is the time in the file now and B is when it is really spoken. Subtitles that show too late need a negative shift.

Every write also renumbers the lines, sorts them, trims overlaps and saves as UTF-8. The original is never overwritten.

If a jump appears partway through, the video has a scene the subtitles don't, or the other way round. One shift or stretch can't fix that. Say so, and look for subtitles made for that version.

## Broken letters

If the file isn't UTF-8, the script stops and shows the same line read in several encodings. Pick the one that is real words in the expected language, then run it again:

```
python scripts/srtfix.py IN.srt -o OUT.srt --from cp1256
```

Don't guess when none of them read properly. The file may have been damaged earlier, and a wrong choice makes that permanent.

## Check it

Run the script on the new file without `-o`, and compare two or three times with what the person told you. Then say what was wrong and what you changed, in one or two lines.
