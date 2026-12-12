# China

**How a viral film about China, seen by over a million people, was made.**

[简体中文](README.md) | English

https://github.com/user-attachments/assets/fd29a0ce-001c-4222-89ee-8253418c479a

The player shows a 720p copy (9.4 MB). As of 5 December 2026 the film has 977,000 plays and the making-of video 400,000. [Download the 1080p film](https://github.com/zahT3/china/releases/latest) (V9.14, 119 MB, the version posted on Douyin and X).

*China* is a 24-second film. Each of its 36 shots carries an arc whose crest sits on the same line, at 50.5% of the frame height, and every cut is a hard cut. zahT3 directed Claude Code through versions V5 to V9.15 between 27 November and 2 December 2026. This repository holds the code, prompts, working notes and tutorial, and the workflow drawn from them.

[![The 36 shots of China, one frame from the middle of each](docs/contact-sheet.jpg)](https://github.com/zahT3/china/releases/latest)

Most of the docs are in Chinese. The general workflow is also in English: [general-workflow.md](general-workflow.md).

## Where to start

- [general-workflow.md](general-workflow.md): ten steps for making a short film with a coding agent. Each step names the detour *China* took there and what it cost, and the page ends with rules you can copy into your own AGENTS.md.
- [工作流.md](工作流.md) (Chinese): how this film was actually made: who did each step, where the author decided, how many versions each day.
- [教程.md](教程.md) (Chinese): the methods: measuring the reference films, generating plates, locking the arcs, fixing video judder, the shots drawn by code, Blender and the score.
- [AGENTS.md](AGENTS.md) (Chinese, written for an agent): how to rebuild the film.

## How it was made

- The author only made judgments: saying what they wanted, rating candidates, watching cuts, approving every expense, listening to the score and signing off. Claude Code did the rest: measuring the reference films, writing prompts and code, calling the generation models, rendering, assembling and keeping records.
- Picture: of the 36 shots, 14 are video generated with Seedance, 11 are stills (Seedream, GPT Image), 10 are animations drawn by code and 1 is a Blender render.
- Locking the arcs: `lock.py` measures the arc in each plate, and the renderers frame each shot so that its crest lands at 50.5%.
- Score: Lyria generated solo takes and single hits, one instrument at a time, and `audio/score_v11.py` arranges them on the beat.
- Generation cost: about ¥210 for the picture (estimated) and $2.24 for Lyria.

## Rebuilding it

Open this repository in Claude Code or Codex and say "follow AGENTS.md". The agent quotes before every expense and stops wherever a person has to watch or listen.

- The generated material (plates, video clips, instrument takes) is not included, so regenerated picture and music will differ from the film. What is missing and why: [EXCLUDED.md](EXCLUDED.md) (Chinese).
- The scripts build V9.15, which fixes judder in two short passages of the posted V9.14 (the type tray at 7.0–7.4 s, FAST at 11.6–12.6 s). The difference is hard to see, and the soundtrack is identical.
- Requirements: Python 3.11 with [requirements.txt](requirements.txt), ffmpeg and Blender 5.1.2; keys for Volcano Engine Ark (Seedream, Seedance) and OpenRouter (Lyria); a command that makes an image with GPT Image. The title lettering uses macOS's Times.
- Generation cost: about ¥100.6 plus $0.32, not counting GPT Image (estimated; details in AGENTS.md).

## Repository layout

| Path | What it is |
|---|---|
| `AGENTS.md` | Instructions for an agent to rebuild the film |
| `general-workflow.md`, `通用工作流.md` | Ten steps for making a short film with a coding agent, in English and Chinese |
| `工作流.md` | How this film was actually made |
| `教程.md` | The methods, and where every number comes from |
| `EXCLUDED.md` | What is not included, and what a rebuild is missing |
| `docs/` | Workflow diagrams with their sources, and the contact sheet |
| `china-v4/lettering.py` | Title lettering, written by Codex for V4 |
| `china-v5-claude/` | Code and prompts from the original project, same folder layout |
| `china-v5-claude/README.md` | Working notes, one line per version |
| `china-v5-claude/cut*.py` | Cut lists, one per version, 14 in all |
| `china-v5-claude/render.py`, `v*.py`, `lock.py` | Renderers and the arc lock |
| `china-v5-claude/gen/` | Seedream and Seedance calls, re-timing, clip fixes |
| `china-v5-claude/analysis/` | Measuring arcs, cuts and judder |
| `china-v5-claude/audio/` | Score: Lyria prompts, note picking, arrangement |
| `china-v5-claude/blender/` | Blender scene scripts |
| `china-v5-claude/plates/`, `plates7/` | Prompts for the GPT Image plates |

## Borrowed

The cutting style, the words *There’s / more to / discover* and the arc-as-horizon idea come from Anthropic’s [Claude Opus 5.5 launch film](https://x.com/claudeai/status/2102435511222890900); the small figure on the opening ridge follows the [Fable 5.2 launch film](https://x.com/claudeai/status/2119867114450268322). No footage or sound from either film is used. This project is not affiliated with Anthropic. *A Thousand Li of Rivers and Mountains* is in the public domain.

## Credit

*China* © 2026 zahT3. V5–V9.15 were made by zahT3 directing Claude Code; the title lettering, `china-v4/lettering.py`, was written by Codex for V4. To cite this work, use [CITATION.cff](CITATION.cff), shown as "Cite this repository" on GitHub.

## License

- Code (`.py`, `.sh`): [MIT](LICENSE).
- The film, and the contact sheet `docs/contact-sheet.jpg` taken from it: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Share and adapt with credit, not for commercial use.
- Everything else, including prompts, docs and diagrams: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- The borrowed elements above belong to their owners and are not covered by these licences.
