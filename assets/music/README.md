# Your music folder

Drop free **instrumental** tracks in this folder and every video uses them. Nothing else to do.

- Formats: `.mp3`, `.wav`, `.m4a`, `.ogg`, `.flac`. Any length; they loop and fade.
- **No singing.** Sung words fight the narrator and make the story hard to follow.
- Free, safe sources: the YouTube Audio Library (studio.youtube.com -> Audio library) and pixabay.com/music.
- Listen to every track on the dashboard (`python make_video.py dashboard` -> Assets -> Music). Claude can't hear
  them, so skim each one there before it lands on a real video.
- `assets/music2/` is **not** read by the mixer: it's a parking spot for tracks you want to keep but not use. The
  dashboard lists it as "parked, not used".
- Your tracks stay on your computer: everything here except this README is gitignored, so you can't redistribute
  someone else's music by accident. The engine ships no tracks. With an empty folder, videos get the built-in synth
  bed (see below).

## How a track is chosen

1. `bounce/clips/<name>/audio/music.*` - a track saved for one video only. Always wins.
2. `"music"` in that video's `plan.json`, else `"music"` in `settings.json` (dashboard: Settings -> Music):
   - `"library"` (the default): a track from this folder, picked by the video's name (rule 3 below);
   - `"bed"`: always the soft built-in synth bed (quiet marimba, bass and shaker);
   - `"upbeat"`: an energetic synth track (drums, bass, arpeggio, a breakdown, a hit at the end) made for each
     video to its length by `audio_tools/music_gen.py`. Each video gets its own tune, the same every time; it's
     kept as `audio/_music_upbeat.wav` and made again only if the video's length changes;
   - `"musicbox"`: a creepy wind-up music box (a minor arpeggio with echo and a slow wobble), made on the spot to
     the video's length, for spooky stories (from yashhhh200's fork);
   - `"off"`: no music;
   - a path such as `"assets/music/upbeat.mp3"`: that one track for every video (see below).
3. Any track in this folder - picked by the video's name, so the same video always gets the same track.
4. Nothing here? The soft synth bed, so videos always have music.

That's the music a video starts with. A beat in `plan.json` can change it from there on with its own `"music"`
(any of the values above, e.g. `"musicbox"` once the rule is broken, `"off"` for the scare, `"upbeat"` for the
escape), with a crossfade or a hard cut. Ask Claude, or see `bounce/STORY_PIPELINE.md` "Sound in the story".

With several tracks in here, different videos get different songs. Re-rendering a video keeps its song **only
while the folder stays the same**: the pick is a checksum of the video's name (CRC-32) modulo the number of tracks,
so adding or removing a track reshuffles which song each video gets. To lock a finished video's song, copy the
track into that video's folder as `bounce/clips/<name>/audio/music.mp3` (rule 1 always wins).

## Changing the song of a finished video

The mix is redone by `python make_video.py post <name>` (sound only, a minute or so), **but `post` needs the
video's rendered frames**. Once a video's render leftovers are cleaned up (dashboard History page, or
`python make_video.py cleanup <name>`), a new song means a full `python make_video.py final <name>` (5-30+ min).

Every `post` / `final` keeps the old `out.mp4` as `out_prev.mp4`: the dashboard's "Compare with the previous
version" plays old and new side by side, so you can hear the song change.

## Want the same song on everything?

Ask Claude, or add this line to `settings.json` at the top level:

```json
"music": "assets/music/your_track.mp3"
```

Then re-render any video already made (`post`, or `final` if its leftovers were cleaned up; see above).

## Level

The music sits 21 dB under the voice and ducks further while the narrator speaks (`--music-db` on the render,
`MUSIC_DB` for the mixer). Raise it for a punchier video, lower it if the voice is hard to hear.

## Keep a note of where each track came from

Most free libraries ask for credit, not payment, and a track with no known source can get a video a Content ID
claim. A small `assets/music/SOURCES.md` (file, track, source, licence) is enough; like the tracks, it stays on your
computer. Avoid copyrighted game or film music.
