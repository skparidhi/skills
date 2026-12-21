---
name: blender-city-intro
description: Build a 60-second clockwork-miniature title sequence for a real city in Blender, in the style of a fantasy-epic map intro, entirely from a Python script run headless. Use this when the user asks for a "Game of Thrones style" intro, a city intro, a miniature or clockwork map film, a landmark fly-through from OpenStreetMap data, or wants to continue, re-time or render such a film. Covers the route and landmarks, map data, code-built models, a route line on real roads, camera paths, titles, an animated creature, timing to a music track, stills-first review, and a 1080p master that can resume.
---

# Clockwork city intro in Blender

A one-minute film: a city's landmarks assemble themselves as gilt miniatures on a map
while a glowing line runs the real roads between them, timed to a music track.
Everything is geometry made by one Python script and path-traced with Cycles. No video
model is involved.

This skill is what was learned making one finished film (Thanjavur). The complete
project is at https://github.com/skparidhi/got-intro-thanjavur and its script is the
worked example for everything below.

## Requirements

- Blender 5.x (run headless: `blender -b -P build.py`), FFmpeg with libx264, Python 3.9+.
- Pillow for contact sheets.
- The starter kit the film was built with: clone
  https://github.com/skparidhi/got-intro-thanjavur (a fork of
  SaiSubhashYeniganti/got-intro-for-your-city). Its `film.py` runs previews and the
  master, and its `AGENTS.md` sets the review checkpoints. Read `AGENTS.md` first and
  follow it; this skill adds the craft, not the process.
- Optional: Inkscape, for lettering in scripts Blender's text object cannot shape.

A GPU with 4 GB is enough. Expect about 2 s a frame at 480×270 with 10 samples, and
many hours for a 1080p master.

## The one rule that saves the project

**Show stills, then wait.** After any requested change, render a handful of chosen
frames, tile them with `scripts/contact_sheet.py`, look at them yourself, fix what you
see, and only then show the person. Render video only when they say so, and treat that
go as covering one render. A full preview costs close to an hour and a master most of a
day; a still costs seconds.

Give the script a switch for this from the first day:

```python
only = [int(v) for v in os.environ.get('TJ_ONLY', '').split(',') if v.strip()]
for frame in (only or range(first, last+1)):
    ...
```

Run it outside the runner (`TJ_ONLY="1,37,73" blender -b -P build.py -- OUT 1 1440 preview`)
so the runner's approval records are not touched. Add an inspection-camera switch too,
for close views of a detail that the film camera never gets near.

Order of quality: stills → rough excerpt (a few seconds) → rough full preview with the
final sound → the person approves that preview → master. Never render a high-resolution
frame before that approval.

## Workflow

### 1. Places and route

Propose four to six landmarks with a reason to travel between each pair, and one
alternative. Verify coordinates against a real map. Let the person change the list
before you model anything. Record the confirmed list.

### 2. Map data

```
python scripts/fetch_osm.py SOUTH WEST NORTH EAST data/
```

writes buildings and water, and roads, rail, waterways and parks, for the box. Ask
before downloading if the person has not already agreed. Credit OpenStreetMap
contributors (ODbL) in the sources file and wherever the film is shown.

Use the footprints for the city fabric, and for laying out each landmark: the map knows
which way a station faces and where a palace's courts are. Models built from memory
get this wrong.

### 3. Build in code

Read `references/patterns.md`. It has the working code for:

- a mesh builder that makes one mesh per group from thousands of boxes and lathes;
- one scale and one origin for every coordinate;
- a route that follows real roads (shortest path on the highway graph) and draws itself;
- lettering in its own scene, laid over the picture;
- a per-frame camera path, smoothed, with impact shake added afterwards;
- gears whose teeth really mesh;
- a rigged, animated asset driven by an NLA strip;
- a master render that resumes after an interruption.

Model each landmark from several reference photographs and write down what each
photograph established. Say which heights and positions are estimates. Anything
invented for staging (a backdrop, a decorative far city) must be labelled as invented.

Give every part that assembles a rise from below with a small overshoot and settle.
Clear the city blocks from each landmark's footprint and from the route.

### 4. Camera

One continuous move, no cuts. At each stop: arrive low and close, hold while the
building assembles, leave in the direction of the next stop. Between stops, climb to a
map view while the route line runs ahead, then dive. Check that the subject stays in
frame through every transition on stills before believing the path.

### 5. Time it to the music

Use only a recording the person has the right to use; they supply the file. Then:

```
python scripts/bar_grid.py mix.wav
python scripts/bar_grid.py mix.wav --bar 1.0525 --first 0.22 --cues cues.csv
```

The first form estimates the bar length and the first downbeat. The second checks that
the grid holds across the whole track (it reports drift per section) and lists each
event in the cue sheet with its distance from the nearest bar line.

Put arrivals, departures and every "lock" (a cap landing, a tower reaching full height,
a title landing) on bar lines. Derive frames from the grid in the script
(`B = lambda n: 1+round(fps*(first+bar*n))`) instead of typing frame numbers.

Two cautions:

- **Check the keyframes, not your notes.** A cue sheet you typed can be stale. When a
  check says an event is off, find the keyframe in the script before moving anything.
- **You cannot hear.** The script shows that events sit on measured attacks. Whether
  they feel right is for the person to judge; say so.

For sound effects, pick by description and waveform, lay them into a short listening
test over an existing clip, and let the person decide by ear before they go into the
mix. Use only sounds whose licence allows it.

### 6. An animated creature or vehicle

Do not model a lifelike animal from boxes. Ask the person for a rigged, animated model
(glTF imports most cleanly), check its licence and required credit, and inspect it
before use: list its actions, render the cycle as thumbnails, measure which way it
faces and where its feet are. Treat a downloaded archive as untrusted: extract it into
its own empty folder and only read it.

If a figure must end as a flat emblem, build the hand-over so the last frame of one is
the first frame of the other, and cover the swap with a two-frame flash.

### 7. The master

Choose the sample count by measurement. Time a few representative frames at preview
size at three sample counts; a frame costs a fixed part plus a part per sample, and the
sampling part scales with the pixel count. Compare the images: past the point where
doubling the samples changes them by under one percent, more samples buy only time.
Tell the person the hours before starting.

Before the full preview that the master depends on:

- freeze every file the runner hashes (script, cue sheet, notes): a change afterwards
  voids the approval;
- make the master ignore every test switch;
- add the resume cache from `references/patterns.md`;
- check free disk space (a minute at 1080p is several gigabytes of frames).

Ask the system to stay awake, and watch the first frames for time, black output and
out-of-memory before leaving it.

## Things that went wrong, so you can skip them

- **Titles were garbled.** All titles sat at the same spot, so the transparent ones cut
  holes in the visible one. Separate scene, separate depths.
- **The camera lost the building mid-shot.** Euler rotation flipped. Use TRACK_TO.
- **A station faced the wrong way** and the route ran through it. Take orientation from
  the mapped footprint and the nearest rail line.
- **The map's own block for a landmark** showed through the model of that landmark.
  Clear footprints by overlap, not by distance from a centre point.
- **A gear cut into a wall.** Check clearances of anything that moves: a spinning
  object sweeps a sphere, not a disc.
- **Gears overlapped as they turned.** Right ratio, wrong phase. See patterns.
- **The final title landed 0.4 s after the last chord,** because the chord's time had
  been guessed. Measure the strongest late onset.
- **A full preview was thrown away** because a project file changed while it rendered.
  Edit nothing but the decision log during a render.
- **"Better" render settings made no visible difference** at preview size, and
  photographed textures read flatter than stylised ones at miniature scale. Test a
  look on three frames, side by side, before adopting it.
- **A brighter reflection environment washed out the night.** Keep the mood the person
  approved; show any look change as a comparison.
- **ffmpeg's drawtext crashed on Windows.** Label sheets with Pillow.

## What never goes into a public repository

The music, sound-effect files, rendered video, images whose licence you do not know,
official emblems, and the log of the conversation. Publish the script, the map data
with its attribution, assets whose licence allows it with their licence files, and a
sources list. Ask before publishing anything.

## Reporting

Say what you checked and how (stills, sampled frames, measurement), and what you could
not check (motion, anything heard). Name estimates as estimates. When the person
compares the film with a reference and finds it weaker, agree where it is true and
separate what is preview quality from what is a real gap in modelling.
