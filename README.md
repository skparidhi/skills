# skills

Skills for Claude. Each folder is one skill: a `SKILL.md` with instructions, plus any
scripts it needs.

| Skill | What it does |
| --- | --- |
| [face-lock-video](face-lock-video/) | "Locked head" / face-tracking video edit: one person's head stays pinned to a fixed spot on screen while everything else moves around it. Handles multi-shot clips, small faces, and 9:16 reframes, with no border fill. |

## Installing a skill

Copy the skill's folder into your Claude skills directory, for example
`~/.claude/skills/face-lock-video/` for Claude Code, then ask for the edit in plain words
("do a head lock on this video").

## face-lock-video requirements

- `ffmpeg` and `ffprobe` on PATH
- Python 3 with `opencv-contrib-python` and `numpy`
