# Making a short film with a coding agent

This is the general version, worked back from *China*, a 24-second film by zahT3. The steps are ordered the way that would have cost least in hindsight, not the order they actually happened in. Each step ends with the detour *China* took there and what it cost; the examples and numbers all come from that film. For how it actually went, see [工作流.md](工作流.md) (Chinese only). This page is a translation of [通用工作流.md](通用工作流.md).

It comes from a single 24-second film: one author, one agent (Claude Code), with the stills, video and instrument takes all made by generation models. For another film, add or drop steps as needed.

![Making a short film with a coding agent: ten steps, with the detour China took at each step on the right](docs/workflow-general-en.png)

## Who does what

- **The author** only makes judgments, six in all: say (what they like in the reference film), pick (rate the candidates), watch (watch the cut and pass on comments), approve (every expense), listen (to the score) and sign off (on the final cut).
- **The agent** (Claude Code, Codex) does everything else: measures the reference films and its own film, writes prompts and code, calls the models, renders and assembles, reviews comments and lists fixes, quotes costs, and keeps records. It can't watch a film at normal speed with sound, and it can't hear, so watching and listening stay with a person.
- **Generation models** make the stills, video and instrument takes. For *China* these were Seedream and Seedance (ByteDance), GPT Image and Lyria (Google).

## Ten steps

### Set the standard (once, at the start)

**1. Say what you like in the reference film, and measure it into rules.** The author's call: say.

The author describes a feeling. The agent goes to the reference film, measures how it achieves that, writes it down as numbers, and builds a checking tool to measure every later version with.

*China*'s detour: in V5, the first draft, the arc crests were lined up by eye, and the line jumped about 45 pixels on average at each cut. Only after measuring the reference film was the rule set, "every arc crest locks at 50.5% of the frame height", and built into `lock.py`; the interquartile range of the crest heights across shots fell from 5.2% to 0.4% (the reference film: 1.7%). The music went the same way. The author asked for "the heartbeat starting to race"; Claude took it literally, added a heartbeat layer and a hard cut 0.28 s after the title, and both were rejected. Measuring the reference films afterwards showed they do it with music that itself gets denser and brighter, and on the title frame all the busy voices stop together. Cost: an extra version (V5b), and one wasted round of music (score15).

**2. Make a batch of cheap candidates first, and let the author rate them.** The author's call: pick.

The agent builds a rating page, the author rates, and the agent sums up the author's taste from the ratings before building the full cut.

*China*'s detour: V6.1 and V7 added motion to the shots on Claude's own reading (camera moves, changing light, a separate action in each shot), and the rating page came only afterwards. The author rated 206 candidates: of the 78 rejected, 94% moved; of the 63 liked, only 48% moved. Most rejects were flat pictures warped about, or fake things drawn onto photos. The taste was "real", not "moving". Cost: shots were only re-picked from the ratings at V8.

**3. Prompt for the subject itself.**

If you need a shape or a composition, pick a subject that already looks like that, rather than asking the model to force it in the prompt. Check both ends every time: does it look real, and does it fit the rule.

*China*'s detour: every shot in this film carries an arc that hands over to the next shot at the cut. The prompts required the subject to have a convex arc spanning the full width, highest in the middle, and the model squeezed the handscroll, Huangshan and the rice terraces all into the same dome; viewers said it looked fake. V9 went the other way and let the line follow the terrain, which turned into zigzags and slopes that couldn't hand over at the cuts. V9.2 switched to subjects that already are that arc: a rounded green hill that really is in *A Thousand Li of Rivers and Mountains*, a granite peak with a rounded crown of trees, a hill wrapped all round by terraces. Cost: the match cuts were broken for two versions (V9, V9.1).

### One loop per version

**4. Make a version, and measure it before the author watches.** The author's call: watch.

The agent first measures it with the tools from step 1, then asks the author to watch it at normal speed with sound and to pass on other people's comments. Pace, and whether it looks good, can only be judged by a person watching.

**5. Judge each comment, and look for a common cause.**

Decide whether each comment holds, attach the evidence (screenshots, numbers), then list fixes.

*China*'s example: on 28 Nov the author passed on 6 viewer comments. Claude judged 4 valid (one with a condition) and 2 partly valid. Three of the places called "fake" traced back to one cause: the composition rule written into the prompts, from step 3.

**6. Quote before spending, and generate after the author approves.** The author's call: approve.

A quote states the model, resolution, number of images or seconds, unit price, total and retry cap, and defaults to the cheapest tier that will do. Fixes that cost nothing go ahead directly.

*China*'s detour: on 27 Nov nothing was quoted. Seedance 2.5 at 1080p generated 7 video clips and Seedream pro at 2560×1440 made 21 images, about ¥122 (Chinese yuan); of the 29 seconds of video generated, the version at the time used only 11. Later, Seedance 2.0 mini at 720p, about ¥2 per 4-second clip, was good enough. Video is billed from 4 seconds up, so on short shots most of it is wasted. From then on every expense was quoted first: ¥18 for V9 (retry cap ¥32), ¥7.2 for V9.8 (cap ¥13.2).

**7. Check structure and judder frame by frame after generating.**

Check structure against photos of the real thing. For video, measure the movement between neighbouring frames and look for a jump every few frames. If the structure is wrong, fix the first frame first (stills are cheap), then regenerate the video from it.

*China*'s detour: the FAST radio telescope generated in V9.8 had only two cables and no towers, with the feed cabin lying in the dish. V9.10 first used Seedream to redo the first frame with six towers and six cables holding up the feed cabin, then generated the video. In some Seedance clips, one step in every 4 frames moves about twice as far as usual; in slow shots the eye can't see it, only measurement can. Cost: FAST was redone once.

Then back to step 4 for the next version.

### Music (alongside the picture)

**8. Arrange solo takes with code, and start with only a few layers.** The author's call: listen.

First measure how the reference score works: how often the bass changes, how many layers play at once, how dense the attacks are. Generate a solo take for each instrument on its own, then cut the notes and arrange them on the beat with code, keeping the versions the author has approved for comparison. You can have a few AI models listen to a round first, as reference only; in the end the author listens and decides.

*China*'s detour: Lyria prompts describing an ensemble or a texture gave 8 takes and none was usable; what came back was a Western orchestra, a drum kit and a soprano. Solo prompts worked about one take in three, at $0.04 a take. On 1 Dec, score18 added the first version's orchestra, guqin, guzheng and more drums on top of the Peking opera version, and the author said it was "too much of a jumble, noisy and messy instead; it lost what it meant to begin with". Cost: back to the Peking opera version to strip it down, settled only at score23.

### Finishing

**9. Measure the whole film again after the mix; the author signs off.** The author's call: sign off.

Measure arcs, cuts, judder and loudness across the whole film, then hand it to the author to sign off. Measure any clip again after it has been fixed.

*China*'s detour: when frames were re-timed in V9.10 and V9.11, the phase passed to the re-timing script was off by one frame, so the two clips came out "fast-fast-slow-slow". Nobody measured again after the fix, and it shipped with V9.14; it was only found on 2 Dec, when the whole film was measured for the making-of film. Cost: a patch version after release (V9.15).

**10. Keep a record of every version, and save manual steps as scripts.**

Save the cut list as a new file for each version, and log one line per version: what changed and what it cost. Switching agents, starting a new session and making the making-of film all pick up from these. Steps done by hand in a session should also be saved as scripts, or at least have their parameters written down.

*China*'s detour: 14 cut lists were saved and every version got a line in the README, so that part was done; Codex also wrote a handover document when it handed the film over to Claude. What wasn't done: three hand-adjusted plates and the framing of some video first frames were made with one-off commands and never saved as scripts. Cost: when this package was put together, the parameters had to be worked back from the finished film and the plates, and written into [AGENTS.md](AGENTS.md).

## Rules to copy into your AGENTS.md

These can go straight into the instructions you give an agent in your own project:

- Quote before spending: model, resolution, number of images or seconds, unit price, total, retry cap. Wait for the author's explicit yes. Default to the cheapest tier that will do.
- When the author describes a feeling, first measure how the reference film achieves it and explain the mechanism before changing anything. Don't add the effect literally.
- If you need a shape or a composition, pick a subject that already looks like that. Don't make the model force it through the prompt.
- Measure every version against the rules taken from the reference film before the author watches it.
- Judge each comment on whether it holds, with evidence, and look for a common cause.
- Check every generated clip frame by frame for structure and judder; measure again after each fix.
- Leave watching and listening to the author: you can't watch at normal speed with sound, and you can't hear. Stop at those points and wait for an answer.
- Save the cut list per version and log one line per version; save manual steps as scripts.

## Sources

The examples and numbers come from this repository's [working notes](china-v5-claude/README.md) and [tutorial](教程.md), both in Chinese, and from two round-by-round records that are not in this repository. The diagram's source is [docs/workflow-general-en.html](docs/workflow-general-en.html), rendered with `docs/render.sh workflow-general-en`.
