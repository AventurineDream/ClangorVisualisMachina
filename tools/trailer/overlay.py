"""Write the trailer's on-screen text: ASS for burning in, SRT and VTT sidecars.

Each format gets its own layout rather than a crop of the other: in landscape
the title stamps sit low on the left above the captions and the rolls run down
the right; in vertical the stamps and labels take the band above the picture's
centre, the captions sit above the platform controls, and the end card stacks
the name over three lines. Text is set in Inter Display Black Italic for the
comp-ad stamps and Inter for the captions.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from plan import Plan, Text

_STAMP_FONT = "Inter Display Black"
_CAPTION_FONT = "Inter"
# (accent, outline) pairs in ASS &HBBGGRR order: yellow/magenta, cyan/purple, lime/blue, orange/red.
_SCHEMES = (
    ("&H00E6FF&", "&H7E00E6&"),
    ("&HFFE500&", "&H862A5B&"),
    ("&H00FFB6&", "&HFF3B1F&"),
    ("&H008AFF&", "&H30009B&"),
)
_WHITE, _BLACK = "&HFFFFFF&", "&H000000&"


@dataclass(frozen=True)
class Layout:
    """Where text goes in one format.

    Attributes:
        width: Canvas width in pixels.
        height: Canvas height in pixels.
    """

    width: int
    height: int

    @property
    def portrait(self) -> bool:
        """Whether the canvas is taller than wide."""
        return self.height > self.width

    def scale(self, size: float) -> int:
        """Scale a landscape size to this canvas's width, never below 70%."""
        return round(size * max(0.7, min(self.width, self.height) / 1080))


def _time(seconds: float) -> str:
    """Format ASS time ``h:mm:ss.cc``."""
    centis = max(0, round(seconds * 100))
    hours, centis = divmod(centis, 360000)
    minutes, centis = divmod(centis, 6000)
    secs, centis = divmod(centis, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"


def _clock(seconds: float, separator: str) -> str:
    """Format SRT (``,``) or VTT (``.``) time ``hh:mm:ss<sep>mmm``."""
    millis = max(0, round(seconds * 1000))
    hours, millis = divmod(millis, 3600000)
    minutes, millis = divmod(millis, 60000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{separator}{millis:03d}"


def _escape(text: str) -> str:
    """Keep ASS from reading text as override tags."""
    return text.replace("\\", "/").replace("{", "(").replace("}", ")")


def _event(start: float, end: float, style: str, text: str, layer: int = 0) -> str:
    """Return one ASS dialogue line."""
    return f"Dialogue: {layer},{_time(start)},{_time(end)},{style},,0,0,0,,{text}"


def _fit(size: int, text: str, room: int) -> int:
    """Shrink a font size until `text` fits `room` pixels (Black Italic is ~0.6 em a glyph)."""
    return min(size, int(room / max(1, len(text) * 0.6)))


def caption_spans(plan: Plan) -> list[tuple[float, float, str]]:
    """Return each caption's start, end and text.

    A caption stays a quarter second past its slot, never into the next line.
    """
    spans = []
    lines = list(plan.lines)
    cap = float(plan.config["trailer"]["duration"])
    for index, line in enumerate(lines):
        nxt = lines[index + 1].start if index + 1 < len(lines) else cap
        spans.append((line.start, min(line.end + 0.25, nxt - 0.02, cap), line.caption))
    return spans


def srt(plan: Plan) -> str:
    """Return the captions as SubRip."""
    blocks = []
    for number, (start, end, text) in enumerate(caption_spans(plan), start=1):
        blocks.append(f"{number}\n{_clock(start, ',')} --> {_clock(end, ',')}\n{text}\n")
    return "\n".join(blocks)


def vtt(plan: Plan) -> str:
    """Return the captions as WebVTT."""
    cues = [
        f"{_clock(start, '.')} --> {_clock(end, '.')}\n{text}\n"
        for start, end, text in caption_spans(plan)
    ]
    return "WEBVTT\n\n" + "\n".join(cues)


def _styles(layout: Layout) -> list[str]:
    """Return the ASS styles for one format."""
    caption = layout.scale(56) if not layout.portrait else 60
    margin_v = 250 if layout.portrait else 34
    side = 70 if layout.portrait else 160
    fields = (
        "Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, "
        "Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"
    )
    return [
        "[V4+ Styles]",
        f"Format: {fields}",
        f"Style: Caption,{_CAPTION_FONT},{caption},&H00FFFFFF,&H000000FF,&H30000000,&H00000000,"
        f"-1,0,0,0,100,100,0,0,3,14,0,2,{side},{side},{margin_v},1",
        f"Style: Stamp,{_STAMP_FONT},80,&H00FFFFFF,&H000000FF,&H00000000,&H90000000,"
        "0,-1,0,0,100,100,0,0,1,6,5,1,60,60,60,1",
        f"Style: Box,{_STAMP_FONT},60,&H00FFFFFF,&H000000FF,&H007E00E6,&H90000000,"
        "0,-1,0,0,100,100,1,0,3,16,6,5,60,60,60,1",
        f"Style: Plain,{_CAPTION_FONT},40,&H00FFFFFF,&H000000FF,&H00000000,&H90000000,"
        "-1,0,0,0,100,100,0,0,1,3,2,5,60,60,60,1",
        "",
    ]


def _stamp(text: Text, scheme: int, layout: Layout) -> list[str]:
    """A comp-ad title stamp: band, track title and credit slamming in from the left."""
    band, title, detail = text.lines
    accent, outline = _SCHEMES[scheme % len(_SCHEMES)]
    if layout.portrait:
        x, y, align, room = 60, 250, 7, layout.width - 120
        sizes = (50, _fit(104, title, room * 2), 34)
    else:
        x, y, align, room = 80, 880, 1, layout.width - 160
        sizes = (46, _fit(100, title, room), 32)
    body = (
        rf"{{\fs{sizes[0]}\c{accent}\3c{_BLACK}\bord5}}{_escape(band.upper())}\N"
        rf"{{\fs{sizes[1]}\c{_WHITE}\3c{outline}\bord8}}{_escape(title)}\N"
        rf"{{\fs{sizes[2]}\c{accent}\3c{_BLACK}\bord4\i0}}{_escape(detail)}"
    )
    tags = rf"{{\an{align}\move({x - layout.width},{y},{x},{y},0,170)\fad(0,90)\frz4}}"
    return [_event(text.start, text.end, "Stamp", tags + body, layer=2)]


def _roll(text: Text, layout: Layout) -> list[str]:
    """Names flying in one after another, stacked, then leaving together."""
    events = []
    longest = max(text.lines, key=len)
    if layout.portrait:
        size = _fit(72, longest, layout.width - 120)
        x, top, align, step = layout.width // 2, 700, 8, size + 22
    else:
        size = _fit(64, longest, 860)
        x, top, align, step = layout.width - 70, 90, 9, size + 20
    for index, name in enumerate(text.lines):
        accent, outline = _SCHEMES[index % len(_SCHEMES)]
        y = top + index * step
        appear = text.start + 0.11 * index
        start_x = x + layout.width if not layout.portrait else x
        motion = (
            rf"\move({start_x},{y},{x},{y},0,140)"
            if not layout.portrait
            else rf"\pos({x},{y})\fscx40\fscy40\t(0,140,\fscx100\fscy100)"
        )
        tags = rf"{{\an{align}{motion}\fad(0,120)\fs{size}\c{accent}\3c{outline}\bord6\frz3}}"
        events.append(_event(appear, text.end, "Stamp", tags + _escape(name), layer=3))
    return events


def _label(text: Text, layout: Layout) -> list[str]:
    """A boxed feature label stuck on at a tilt."""
    (words,) = text.lines
    if layout.portrait:
        x, y, size = layout.width // 2, 190, _fit(78, words, layout.width - 140)
    else:
        x, y, size = layout.width - 330, 70, _fit(64, words, 900)
    tags = (
        rf"{{\an5\pos({x},{y})\fs{size}\frz5\fscx130\fscy130\t(0,120,\fscx100\fscy100)"
        rf"\fad(40,90)\c{_WHITE}\3c&H7E00E6&\4c{_BLACK}}}"
    )
    return [_event(text.start, text.end, "Box", tags + _escape(words), layer=4)]


def _endcard(text: Text, layout: Layout, placeholder: bool) -> list[str]:
    """The end card: name, pitch, live counts, where to get it, fine print."""
    title, pitch, badge, get, community, fine = text.lines
    t = text.start
    end = text.end
    events = []
    yellow, magenta = _SCHEMES[0]
    if layout.portrait:
        cx = layout.width // 2
        name = (
            r"Clangor\NVisualis\NMachina" if title == "ClangorVisualisMachina" else _escape(title)
        )
        rows = {"title": 640, "pitch": 1040, "badge": 1190, "get": 1330, "community": 1420}
        rows["fine"] = 1500
        title_size, body, badge_size = 176, 46, 38
        get_pos, community_pos = (cx, rows["get"]), (cx, rows["community"])
    else:
        cx = layout.width // 2
        name = _escape(title)
        rows = {"title": 330, "pitch": 480, "badge": 575, "get": 690, "fine": 800}
        title_size, body, badge_size = 150, 46, 38
        get_pos, community_pos = (cx - 300, rows["get"]), (cx + 300, rows["get"])
    events.append(
        _event(
            t,
            end,
            "Stamp",
            rf"{{\an5\pos({cx},{rows['title']})\fs{title_size}\c{yellow}\3c{magenta}\bord10"
            rf"\shad8\fscx170\fscy170\t(0,180,\fscx100\fscy100)\frz3}}{name}",
            layer=5,
        )
    )
    events.append(
        _event(
            t + 0.35,
            end,
            "Plain",
            rf"{{\an5\pos({cx},{rows['pitch']})\fs{body}\q0\fad(150,0)}}{_escape(pitch)}",
            layer=5,
        )
    )
    events.append(
        _event(
            t + 0.6,
            end,
            "Box",
            rf"{{\an5\pos({cx},{rows['badge']})\fs{badge_size}\i0\c{_BLACK}\3c&HFFE500&"
            rf"\shad0\fad(100,0)}}{_escape(badge)}",
            layer=5,
        )
    )
    # Packaging is not final: the link and the community are boxed and marked as placeholders.
    for at, (x, y), words in ((0.9, get_pos, get), (1.05, community_pos, community)):
        box = r"\3c&H00E6FF&\c&H000000&" if placeholder else r"\3c&H7E00E6&\c&HFFFFFF&"
        events.append(
            _event(
                t + at,
                end,
                "Box",
                rf"{{\an5\pos({x},{y})\fs{body}\i0{box}\shad0\fad(100,0)}}{_escape(words)}",
                layer=5,
            )
        )
    if placeholder:
        y = (get_pos[1] - 52) if not layout.portrait else rows["get"] - 58
        events.append(
            _event(
                t + 0.9,
                end,
                "Plain",
                rf"{{\an5\pos({cx},{y})\fs26\c&H00E6FF&\fad(100,0)}}PLACEHOLDER · NOT FINAL",
                layer=5,
            )
        )
    events.append(
        _event(
            t + 1.2,
            end,
            "Plain",
            rf"{{\an5\pos({cx},{rows['fine']})\fs28\b0\c&HCCCCCC&\fad(150,0)}}{_escape(fine)}",
            layer=5,
        )
    )
    return events


def ass(plan: Plan, layout: Layout) -> str:
    """Return the burned-in text for one format as an ASS script.

    Args:
        plan: The edit.
        layout: The format's canvas.

    Returns:
        A complete ASS file.
    """
    head = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {layout.width}",
        f"PlayResY: {layout.height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
    ]
    events = [
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    placeholder = bool(plan.config["endcard"].get("placeholder", True))
    stamps = 0
    for text in plan.texts:
        if text.kind == "stamp":
            events += _stamp(text, stamps, layout)
            stamps += 1
        elif text.kind == "roll":
            events += _roll(text, layout)
        elif text.kind == "label":
            events += _label(text, layout)
        elif text.kind == "endcard":
            events += _endcard(text, layout, placeholder)
    for start, end, words in caption_spans(plan):
        events.append(_event(start, end, "Caption", _escape(words), layer=9))
    return "\n".join(head + _styles(layout) + events) + "\n"


def write(plan: Plan, layout: Layout, folder: Path, stem: str) -> dict[str, Path]:
    """Write the ASS script and both sidecars for one format.

    Returns:
        Paths keyed ``ass``, ``srt`` and ``vtt``.
    """
    paths = {kind: folder / f"{stem}.{kind}" for kind in ("ass", "srt", "vtt")}
    paths["ass"].write_text(ass(plan, layout), encoding="utf-8")
    paths["srt"].write_text(srt(plan), encoding="utf-8")
    paths["vtt"].write_text(vtt(plan), encoding="utf-8")
    return paths
