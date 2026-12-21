# skills

Skills for Claude. Each skill is a folder with a `SKILL.md` of instructions, plus any
scripts it needs. Blender skills are grouped under `Blender/`.

| Skill | What it does |
| --- | --- |
| [face-lock-video](face-lock-video/) | "Locked head" / face-tracking video edit: one person's head stays pinned to a fixed spot on screen while everything else moves around it. Handles multi-shot clips, small faces, and 9:16 reframes, with no border fill. |
| [blender-city-intro](Blender/blender-city-intro/) | A 60-second clockwork-miniature title sequence for a real city, in the style of a fantasy-epic map intro, built in Blender from OpenStreetMap data by one Python script: landmarks, a route on real roads, camera, titles, timing to music, stills-first review and a 1080p master that can resume. |

## Installing a skill

Copy the skill's folder into your Claude skills directory, for example
`~/.claude/skills/face-lock-video/` for Claude Code, then ask for the edit in plain words
("do a head lock on this video").

## face-lock-video requirements

- `ffmpeg` and `ffprobe` on PATH
- Python 3 with `opencv-contrib-python` and `numpy`

## blender-city-intro requirements

- Blender 5.x, `ffmpeg` with libx264 and Python 3.9+
- Pillow, for contact sheets
- The starter kit and worked example: [got-intro-thanjavur](https://github.com/skparidhi/got-intro-thanjavur)

Install it by copying `Blender/blender-city-intro/` into your Claude skills directory.
