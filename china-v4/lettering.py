# Written by Codex (OpenAI) for V4 of "China" by zahT3.
# The V5–V9.15 renderers in ../china-v5-claude, made with Claude Code, import it from
# this folder as is. Only these three comment lines were added.
"""V4 titles for 1920 × 1080 RGB plates. All spatial measurements are output pixels."""
from functools import lru_cache
from math import isfinite

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Start/end ink widths and flat cap-to-foot height as a fraction of width.
_SIZE = {
    "There’s": (218, 334, .222),
    "more to": (368, 455, .167),
    "discover": (565, 826, .186),
    "China": (254, 254, .245),
}
_LUMA = np.array([.2126, .7152, .0722], np.float32)
_FONT = "/System/Library/Fonts/Times.ttc" if __import__("os").path.exists("/System/Library/Fonts/Times.ttc") else r"C:\Windows\Fonts\times.ttf"
_X = np.linspace(-1, 1, 65)
# Test smooth edges across 1152 px. sag is measured at ±576 px from centre.
_SHIFT, _TILT, _SAG = np.meshgrid(
    np.arange(-44, 45, 4), np.arange(-18, 19, 6), np.arange(-24, 121, 6),
    indexing="ij",
)
_TRACK = _SHIFT[..., None] + _TILT[..., None] * _X + _SAG[..., None] * _X**2
_ROWS = np.rint((84 + _TRACK - 1) / 3).astype(np.intp).clip(1, 86)
_COLS = np.rint((_X + 1) * 192).astype(np.intp)


def _rim(im, anchor):
    """Return centre height, tilt and sag across half the search span."""
    strip = im.crop((383, anchor-84, 1538, anchor+180)).resize(
        (385, 88), Image.Resampling.BILINEAR
    ).filter(ImageFilter.GaussianBlur(1.5))
    rgb = np.asarray(strip, dtype=np.float32)
    # Chromatic rims can have almost no luminance step.
    strength = np.linalg.norm(rgb[2:] - rgb[:-2], axis=2)
    strength = np.pad(strength, ((1, 1), (0, 0)), mode="edge")
    responses = strength[_ROWS, _COLS]
    scale = np.maximum(strength.max(axis=0)[_COLS], 6)
    support = np.mean(responses / scale, axis=-1)
    # An isolated specular highlight should not steer the entire line.
    score = support - abs(_SHIFT)*.0008 - _SHIFT*.0008 - abs(_TILT)*.001 - abs(_SAG)*.0002
    i = np.unravel_index(np.argmax(score), score.shape)
    trust = np.clip((support[i]-.24)/.48, 0, 1)
    return anchor + trust*_SHIFT[i], trust*_TILT[i], 12 + trust*(_SAG[i]-12)


@lru_cache(maxsize=4)
def _master(text):
    font = ImageFont.truetype(_FONT, 400)
    stroke = 0 if text == "China" else 4
    box = font.getbbox(text, stroke_width=stroke)
    mask = Image.new("L", (box[2]-box[0]+8, box[3]-box[1]+8))
    ImageDraw.Draw(mask).text((4-box[0], 4-box[1]), text, font=font,
                              fill=255, stroke_width=stroke)
    return mask.crop(mask.getbbox())


def _coverage(text, w, h, drop):
    # Subpixel vertical displacement of a single kerned line preserves the counters.
    flat = _master(text).resize((w, h), Image.Resampling.LANCZOS)
    pad = int(np.ceil(np.abs(drop).max())) + 4
    row = np.arange(h + 2*pad)[:, None] - pad - drop
    first = np.floor(row).astype(np.intp)
    frac = row - first
    src = np.pad(np.asarray(flat), ((1, 1), (0, 0)))
    col = np.arange(w)
    warped = ((1-frac)*src[(first+1).clip(0, h+1), col]
              + frac*src[(first+2).clip(0, h+1), col])
    mask = Image.fromarray(np.rint(warped).astype("uint8"))
    return mask.filter(ImageFilter.GaussianBlur(.72)), pad


def draw_title(im: Image.Image, text: str, progress: float, frame: int,
               crest_y: float = .51) -> Image.Image:
    """Return a new RGB image. progress is the fraction through the whole phrase.

    crest_y is the normalized centre crest height on this clean plate. The three
    phrases follow a nearby coherent edge. China uses the supplied anchor only.
    An empty title returns a copy. frame is the timeline index, reserved so that
    identical inputs have identical ink even when called out of sequence.
    """
    if im.mode != "RGB" or im.size != (1920, 1080):
        raise ValueError("draw_title expects a 1920x1080 RGB image")
    if not isfinite(crest_y) or not 0 <= crest_y <= 1 or not isfinite(progress):
        raise ValueError("expected normalized crest_y and finite progress")
    out = im.copy()
    if not text:
        return out
    text = text.replace("'", "’")
    if text not in _SIZE:
        raise ValueError(f"unsupported title {text!r}")
    start, end, aspect = _SIZE[text]
    w = round(start + (end-start)*min(1, max(0, progress)))
    h = round(w*aspect)
    anchor = round(crest_y*1080)
    if text == "China":
        # The terrace walker passes through centre. Leave a fixed corridor above the ridge.
        baseline, drop = anchor-130, np.zeros(w)
    else:
        center, tilt, sag = _rim(im, anchor)
        u = (np.arange(w) - (w-1)/2)/576
        # The ink follows only a fraction of the surface rotation. Limit the end
        # drop itself, so increasing word size never turns the title into an arch.
        edge = (w-1)/1152
        bend = np.clip(.48*sag*edge**2, -.012*w, .017*w)
        drop = .46*tilt*u + bend*(u/edge)**2
        baseline = center - 13 - .012*w

    mask, pad = _coverage(text, w, h, drop)
    x = (1920-w)//2
    y = int(np.clip(round(baseline)-h-pad, 0, 1080-mask.height))
    box = (x, y, x+w, y+mask.height)
    paper = np.asarray(im.crop(box), dtype=np.float32)
    cover = np.asarray(mask, dtype=np.float32)/255
    core = paper[cover > .75]
    ambient = np.median(core, axis=0)
    # Choose a single pigment per word; retain the plate's colour and texture
    # inside the strokes. On mixed plates, compare both lower-quartile contrasts.
    lo, hi = np.percentile(core @ _LUMA, [25, 75])
    light = 236-hi > lo-12
    if light:
        pigment = np.clip(np.array([249, 245, 235]) + .16*(ambient-ambient@_LUMA), 0, 255)
        # Saturated warm light bleeds into pale strokes, particularly on red ground.
        red_cast = max(0., ambient[0]-max(ambient[1], ambient[2]))
        opacity = .91 - .14*min(1., (ambient@_LUMA)/110) - .20*min(1., red_cast/140)
        if text == "China":
            opacity = .91
    else:
        pigment = .96*np.array([8, 8, 10]) + .04*ambient
        opacity = .89 if text != "China" else .93
    alpha = (opacity*cover)[..., None]
    mixed = paper + alpha*(pigment-paper)
    out.paste(Image.fromarray(np.rint(mixed).astype("uint8")), (x, y))
    return out
