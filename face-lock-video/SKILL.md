---
name: face-lock-video
description: Make a "locked head" / face-lock / face-tracking edit of a video, where one person's head stays pinned to a fixed spot on screen while the camera, background and everyone else move around it. Use this whenever the user asks for a head lock, face lock, locked-on face, face tracking or head tracking effect, "keep his face in the same place", stabilise a video on a face, a subject-locked crop, or a vertical 9:16 / Reels / Shorts / TikTok reframe that follows one person. Works on multi-shot clips with cuts, small faces, and subjects who turn away from the camera. Also use it to redo or adjust such an edit (different subject, aspect ratio, watermark, no borders).
---

# Face-lock video edit

The effect: pick one person, and re-frame every frame so their head lands on the same
screen pixel for the whole shot. The world appears to swing around a motionless head.

It is a virtual-camera job, not a filter. Four bundled scripts do the mechanical work;
your part is the judgment a script cannot do: which person is the subject in each shot,
where their head is, and whether the tracker stayed on it.

## Requirements

- `ffmpeg` and `ffprobe` on PATH.
- Python with `opencv-contrib-python` (for the CSRT tracker) and `numpy`.
  Check with `python -c "import cv2; cv2.TrackerCSRT_create()"`. If it is missing,
  `pip install opencv-contrib-python numpy`, and tell the user you installed it.
- No face-detection model is needed. Detectors fail exactly where this effect is hard
  (20 px faces in wide shots, the back of a head), and their model files are a download
  the user did not ask for. Hand-placed keyframes plus a tracker are more reliable.

Keep all intermediate files in a scratch work folder, write the result as a new file
next to the source, and never overwrite the user's original.

## Workflow

### 1. Find the shots

```
python scripts/find_shots.py VIDEO WORK
```

This writes `WORK/config.json` with the shot list, contact sheets (`sheet_N.jpg`, a tile
every 15 frames) and the first frame of each shot with a pixel grid (`first_N.jpg`).

Look at the contact sheets before trusting the shot list. A missed cut makes the tracker
jump between two different framings; a false cut costs nothing but a keyframe. Fix the
`shots` array by hand if needed (`[start, end)` frame ranges, contiguous, covering the
whole clip). A fade to black is not a cut.

### 2. Decide the subject, shot by shot

From the contact sheets, work out for every shot:

- **Who is locked.** Usually the person the clip is about. If the lead changes during
  the clip, switch at a cut, never mid-shot: a mid-shot switch makes the frame lurch.
- **Whether the head is in frame at all.** A shot of only legs, hands or scenery cannot
  be locked. Put its index in `nolock` rather than inventing a position; it is rendered
  with a static crop instead. Optionally give it a gentle pan with
  `"pan": {"3": [x_start, x_end]}` (window centre in source pixels) so the subject stays
  in view in a narrow output.

If it is unclear who the subject should be, and the choice changes the result, ask.

### 3. Place keyframes

Read the head centre and head height off `first_N.jpg` (grid labels are source pixels)
and add one keyframe per locked shot, at the shot's first frame:

```json
{
 "shots": [[0, 247], [247, 368], [368, 495]],
 "nolock": [2],
 "kf": {"0": [524, 314, 30], "247": [436, 164, 120]},
 "hold_from": 1790
}
```

`kf` maps a frame number to `[x, y, head_size_px]`. `hold_from` is optional: the frame
from which to freeze the position, for a fade to black where there is nothing to track.

### 4. Track, then look at the result

```
python scripts/track_head.py VIDEO WORK
```

This writes `WORK/track.npy` and one `overlay_<shot>.jpg` per shot: a crop around the
tracked point every 6 frames with a crosshair. **Open every overlay sheet.** The
crosshair must sit on the right person's head in every tile. Look hardest where:

- the subject passes in front of or behind another head (the tracker can hop to it),
- they turn their back, crouch, or an arm crosses the face,
- the shot is long.

Where it has slipped, add a keyframe at that frame (read the position from a frame
grab), and re-run just that shot: `python scripts/track_head.py VIDEO WORK 4`. Between
two keyframes the tracker runs forward from one and backward from the other and blends
them, so a keyframe is an exact fix and drift on both sides of it shrinks.

A crosshair that wanders a few pixels within the head is fine. A crosshair on the wrong
person, or on a shoulder, is not.

### 5. Render

```
python scripts/render_lock.py VIDEO WORK OUT.mp4                      # same aspect as source
python scripts/render_lock.py VIDEO WORK OUT.mp4 --aspect 9:16 --sharpen 0.5
```

Useful options: `--height PX`, `--anchor natural|center`, `--watermark logo.png`,
`--wm-margin X:Y`, `--crf N`, `--preset NAME`.

What the renderer guarantees, and why it is built this way:

- **No borders or blur bands.** Each shot is zoomed in by exactly as much as the head
  travels in that shot, so the moving crop window never leaves the source frame. People
  read filled edges as a mistake. The price is a little zoom (typically 3 to 30%).
- **The lock is never clamped.** Clamping the window at the frame edge would be the
  simple way to avoid borders, but it lets the head slide, which defeats the effect.
- **The head is not forced to the centre** in the source aspect; it stays where it
  naturally sits in each shot (`--anchor natural`). For a different aspect such as 9:16
  it is centred horizontally as far as the frame allows, because a narrow crop has to
  choose and the subject is the point.
- **Repeated frames are handled.** Footage converted between frame rates repeats frames.
  The transform is held on a repeat and smoothing skips it; otherwise the picture
  shimmers several times a second.
- **Audio is stream-copied**, so any sync the user already has is untouched.
- **The watermark is composited last**, so it stays fixed in its corner while the picture
  moves. Any PNG with transparency works.

On resolution: a 9:16 crop of 16:9 footage contains less than a third of the source
pixels. The default 1080x1920 output is an upscale of that. It loses nothing, and it
cannot be sharper than the source. Say so plainly if the user asks for "no quality loss".

### 6. Check before you hand it over

```
python scripts/check_lock.py OUT.mp4 WORK
```

Open the `check_N.jpg` sheets: tiles through every shot and on both sides of every cut,
with a crosshair on that shot's lock point. The head should be on the crosshair in every
locked tile, and no tile near a cut should show the previous shot's framing. The script
also prints frame-to-frame movement at the lock point in source pixels; about 1 px
median is steady. Occasional large values where an arm crosses the face or the head turns
are the measurement failing, not the lock.

Stills and numbers show that the lock is correct. They do not show how it feels in
motion, so tell the user what you checked and that playback is theirs to judge.

## Reporting to the user

Lead with the output file. Then say, briefly:

- who is locked, and where the lock switches person if it does,
- which shots are not locked and why,
- how much zoom was needed, and that there are no filled edges,
- for a changed aspect, the true resolution situation,
- anything you installed.

## Common adjustments

- **"The head should be in the same place across the whole video."** Use
  `--anchor center`. Expect more zoom on shots where the head sits near a frame edge.
- **"Less zoom."** Zoom comes from how far the head travels in a shot. Splitting a long
  shot in two in `shots` lowers it, at the cost of a small jump in framing at the split.
- **"Lock on someone else."** Change the keyframes and re-run from step 4.
- **Wobble at one moment.** Add a keyframe there. If the wobble is regular, check for a
  missed cut or a wrong `head_size`.
- **Tracker box / crosshair graphic on the face.** That is a different effect (an overlay
  that follows the face in an unlocked frame). Ask before adding one; people who ask for
  a "face lock" usually do not want it drawn on the picture.
