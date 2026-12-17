# The edit

How the no-voice tutorial video was cut, so you can change it and render it again.

- `edl.py` is the cut list: which clip, which seconds, how fast, and the caption on screen. Change a caption or a cut here.
- `make_edit.py` renders it. Run `python3 make_edit.py` and the video lands in `edit/out/tutorial_no_voice.mp4` (18:29, silent, ready for a voiceover). It needs ffmpeg with libass and the Inter font. `ONLY=12 python3 make_edit.py` renders just segment 12, and `KEEP=1` reuses segments that are already rendered.
- `voiceover_script.md` is the narration, timed to this cut.
- `youtube_metadata.md` has the title, description, chapters and pinned comment.
- `thumbnail.png` is the thumbnail (1280x720).

The source clips are in `../recordings/clips`, and the step files that recorded them are in `../recordings/specs`.
