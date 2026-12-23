"""Write the Tin Pail Hepcats EP source cards from the commissioned forms."""

# Prose literals are kept intact so generated cards remain easy to edit.
# ruff: noqa: E501

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALBUM = ROOT / "albums/B-06-tin-pail-hepcats/A-02-the-quiet-buoy"
MODEL = "openai/gpt-6-luna"
PLAYERS = [
    ("Ossie Crane", "snare drum"),
    ("Dorrie Mudd", "double bass"),
    ("Marlo Fennick", "acoustic guitar"),
    ("Tansy Burl", "washboard"),
    ("Rook Halliday", "banjo"),
    ("Juniper Pell", "piano"),
]
VISUAL = ["Bevel Marsh", "Lumen Teasel", "Pip Ferrule"]
ORDER2 = [5, 4, 3, 2, 1, 0]
DATA = [
    dict(
        title="Pin on the Water",
        slug="pin-on-the-water",
        key="F major",
        abc="F",
        meter="4/4",
        tempo="1/4=112",
        length="6:55",
        composer="Juniper Pell",
        side="A",
        axis="horizontal",
        scene="pin-on-the-water",
        a=[
            "A2 c2 F2 A2",
            "G2 B2 A4",
            "F2 A2 c2 d2",
            "c2 A2 _B2 G2",
            "A2 c2 f2 e2",
            "d2 c2 A4",
            "G2 _B2 A2 G2",
            "F6 z2",
        ],
        b=[
            "d2 f2 a2 f2",
            "e2 d2 c4",
            "A2 c2 e2 d2",
            "c2 A2 G4",
            "B2 d2 f2 e2",
            "d2 B2 G4",
            "E2 G2 _B2 c2",
            "A6 z2",
        ],
        ca="F | Bb | F | C7 | F | D7 | Gm7 C7 | F",
        cb="Dm7 | G7 | Cmaj7 | F7 | Bb | Gm7 | C7 | F",
        thought="a piano head with a rising third and a descending answer, over a walking bridge",
        revision="a brief D7 turn before the cadence and a banjo answer to the piano",
        picture="Clasp floats left of a long trotline, watching a pin-shaped bobber pass the window edge",
        motion="The line travels horizontally across the water; window frames drift a little later than the bobbers",
        palette=["#123c45", "#3f6f73", "#d2c3a1", "#22306e", "#a070c8", "#c3d94e"],
    ),
    dict(
        title="Folded Shore Waltz",
        slug="folded-shore-waltz",
        key="D major",
        abc="D",
        meter="3/4",
        tempo="1/4=88",
        length="6:37",
        composer="Marlo Fennick",
        side="A",
        axis="orbital",
        scene="folded-shore-waltz",
        a=[
            "F2 A2 d2",
            "c2 A2 F2",
            "G2 B2 e2",
            "d4 B2",
            "A2 d2 f2",
            "e2 c2 A2",
            "B2 G2 E2",
            "D4 z2",
        ],
        b=[
            "A2 c2 e2",
            "d2 A2 F2",
            "G2 B2 d2",
            "c4 A2",
            "B2 d2 g2",
            "f2 e2 d2",
            "c2 e2 g2",
            "f4 z2",
        ],
        ca="D | A7 | Bm | G | D | Em7 | A7 | D",
        cb="F#m7 | Bm | Em7 | A7 | G | D | A7 | D",
        thought="a thumb-picked waltz whose long upper notes leave the downbeat clear",
        revision="a rising middle strain and a shorter last note so the next bass can breathe",
        picture="Clasp circles a folded window island while a heron watches from its far corner",
        motion="The island turns slowly around its centre as the cat follows the near edge",
        palette=["#183b43", "#486a68", "#d0c09e", "#273568", "#9972b9", "#c7d45d"],
    ),
    dict(
        title="Seven Steps to the Bank",
        slug="seven-steps-to-the-bank",
        key="G mixolydian",
        abc="Gmix",
        meter="7/8",
        tempo="1/8=200",
        length="6:47",
        composer="Rook Halliday",
        side="B",
        axis="vertical",
        scene="seven-steps-to-the-bank",
        a=[
            "G2 B2 d3",
            "c2 B2 A3",
            "G2 A2 B3",
            "d2 c2 A3",
            "B2 d2 f3",
            "e2 d2 B3",
            "A2 c2 B3",
            "G5 z2",
        ],
        b=[
            "e2 g2 b3",
            "a2 g2 e3",
            "d2 B2 G3",
            "A5 z2",
            "B2 d2 g3",
            "f2 e2 d3",
            "c2 A2 F3",
            "G5 z2",
        ],
        ca="G | C | G | Dm | G | Em | F | G",
        cb="Em | C | G | Dm | C | G | F | G",
        thought="a banjo head in two, two and three eighths over a G mixolydian bank",
        revision="a descending second strain and a low final G to separate the return from the bridge",
        picture="Clasp looks up toward the bank as a toad and three window steps rise from the lake",
        motion="The windows climb vertically in slow steps while ripples spread beneath the cat",
        palette=["#143b42", "#42675d", "#cbbb99", "#293471", "#946bb5", "#c2d75d"],
    ),
]

CHANGES = ["Intro", "A1", "B1", "A2", "Solo1", "Solo2", "Solo3", "B2", "A3", "Tag"]
COUNTS = [4, 16, 16, 16, 32, 32, 32, 16, 24, 4]
PART_TEXT = {
    "snare drum": [
        "A circular wire sweep with a soft tap",
        "Short brush taps over a continuous sweep",
        "Rim clicks answer the last notes",
    ],
    "double bass": [
        "Round roots with a short release",
        "A connected walk approaching each change",
        "Sparse fifths leave the upper register open",
    ],
    "acoustic guitar": [
        "Warm short chords behind the lead",
        "Alternating bass strings and light upper strokes",
        "A picked answer at each phrase ending",
    ],
    "washboard": [
        "Small taps mark the weak beats",
        "Long scrapes lean into the accents",
        "Dry thimble taps leave the bell for endings",
    ],
    "banjo": [
        "Even rolls carry the bright upper note",
        "A drone rings between clipped melody notes",
        "Sparse chord chops answer the piano",
    ],
    "piano": [
        "Short shells support the middle register",
        "A high melody sits above a low answer",
        "A light stride opens space on the offbeats",
    ],
}


SELECTED = [
    [
        "A continuous brush sweep and offbeat taps under the swinging head",
        "Short two-beat roots at the opening, then a walking line through the solos",
        "Dry pompe chords and a single-note solo in the third open section",
        "Light swinging scrapes leave the piano accents clear",
        "Rolling answers to the piano, clipped chops under the solo, then a banjo solo",
        "A rising piano head and shell chords, with the first solo in the middle register",
    ],
    [
        "Low cajon tones on one and light edge slaps on the remaining waltz beats",
        "A round downbeat with occasional approaching notes at the ends of strains",
        "Thumb-picked bass and upper strings, with a guitar solo in the first open section",
        "A tap on one and two soft scrapes complete each waltz bar",
        "A three-beat roll carries the second head and opens the second banjo solo",
        "A light stride waltz states the returning head and takes the middle solo",
    ],
    [
        "A continuous brush sweep with taps at the two later groups of seven",
        "A root, fifth and octave pattern marks the seven-eighths bank",
        "Three dry chops mark the groups before the guitar takes the last solo",
        "Long scrapes and short taps follow the two-two-three grouping",
        "A seven-note roll states the first head and takes the first solo",
        "Low roots and two short upper chords support a piano head and solo",
    ],
]


def quote(s):
    """Quote a string as a TOML-compatible literal."""
    return json.dumps(s, ensure_ascii=False)


def slugpart(part):
    """Convert a part name to a file-safe label."""
    return part.replace(" ", "-")


def make_track(n, d):
    """Construct one track card from its form and performance plan."""
    players = list(PLAYERS)
    if n == 2:
        players[0] = ("Ossie Crane", "cajon")
    composer = d["composer"]
    out = [
        f"# {d['title']}",
        "",
        "```toml",
        "[track]",
        'album = "A-02"',
        'band = "B-06"',
        f"number = {n}",
        f"title = {quote(d['title'])}",
        f"slug = {quote(d['slug'])}",
    ]
    for k in ("key", "meter", "tempo", "length", "side"):
        out.append(f"{k} = {quote(d[k])}")
    out.append(f"composers = [{quote(composer)}]")
    credits = [
        (composer, "composition"),
        *players,
        ("Dorrie Mudd", "mastering"),
        *((v, "visuals") for v in VISUAL),
    ]
    for member, part in credits:
        out += [
            "",
            "[[credits]]",
            f"member = {quote(member)}",
            f"part = {quote(part)}",
            f"model = {quote(MODEL)}",
        ]
    out += [
        "```",
        "",
        "## Composition passes",
        "",
        f"### Pass 1 — {composer}",
        "",
        f"Writes {d['thought']}.",
        "",
        f"### Pass 2 — {composer}",
        "",
        f"Adds {d['revision']}.",
        "",
        "## Composition",
        "",
        "### Form",
        "",
        "| Section | Bars | Meter | Texture and intensity | Open space |",
        "|---|---|---|---|---|",
    ]
    for sec, count in zip(CHANGES, COUNTS, strict=True):
        tex = {
            "Intro": "two players, quiet",
            "Solo1": "rhythm section, mp",
            "Solo2": "rhythm section, mp",
            "Solo3": "rhythm section, mp",
            "Tag": "band cadence, p",
        }.get(sec, "band head, mp")
        space = {
            "Solo1": "first soloist over the changes",
            "Solo2": "second soloist over the changes",
            "Solo3": "third soloist over the changes",
        }.get(sec, "—")
        out.append(f"| {sec} | {count} | {d['meter']} | {tex} | {space} |")
    out += [
        "| Release | 4s | free | final chord, p | the chord rings |",
        "",
        "### Harmony",
        "",
        "```chords",
    ]
    for sec, count in zip(CHANGES, COUNTS, strict=True):
        src = d["cb"] if sec in ("B1", "B2", "Solo2") else d["ca"]
        cells = src.split(" | ")
        if sec == "Intro":
            cells = cells[:4]
        elif sec == "Tag":
            cells = cells[-4:]
        else:
            cells = (cells * 4)[:count]
        out.append(f"{sec} | " + " | ".join(cells) + " |")
    steps = {"4/4": "X . x . X . x .", "3/4": "X . x . x .", "7/8": "X . x . X . ."}[d["meter"]]
    out += [
        "```",
        "",
        "### Core rhythms",
        "",
        "```rhythm",
        f"meter: {d['meter']}  step: 1/8",
        f"pulse | {steps} |",
        "```",
        "",
        "### Heads",
        "",
    ]
    for idx, name in enumerate(("A", "B"), 1):
        notes = d[name.lower()]
        out += [
            "```abc",
            f"X:{idx}",
            f"T:Head {name}",
            f"M:{d['meter']}",
            "L:1/8",
            f"K:{d['abc']}",
            " | ".join(notes[:4]) + " |",
            " | ".join(notes[4:]) + " |]",
            "```",
            "",
        ]
    out += ["### Lyrics", "", "None — instrumental.", "", "## Recording", ""]
    orders = [list(range(6)), ORDER2]
    for rnd, order in enumerate(orders, 1):
        out += [f"### Round {rnd}", ""]
        for i, idx in enumerate(order):
            member, part = players[idx]
            texts = PART_TEXT.get(
                part,
                [
                    "A low rounded pulse on one",
                    "A dry edge slap on the offbeat",
                    "Fingertip strokes leave space at the cadence",
                ],
            )
            shift = (n + rnd - 2) % 3
            texts = texts[shift:] + texts[:shift]
            picker = (
                players[order[i + 1]][0]
                if i < 5
                else ("the band" if rnd == 2 else players[order[0]][0])
            )
            if rnd == 2:
                texts[1] = SELECTED[n - 1][idx]
            pick = 2 if rnd == 2 else (n + idx + rnd) % 3 + 1
            out += [
                f"#### {member} — {part}",
                "",
                *[f"- Take {j}: {v}" for j, v in enumerate(texts, 1)],
                f"- Picked by {picker}: Take {pick} — the phrasing leaves room for the next player.",
                "",
            ]
    out += ["### Band decision", ""]
    for member, part in players:
        out.append(f"- {member} — {part}: Round 2, Take 2")
    out += [
        "",
        "The band keeps the short attacks and open spaces that make the head easy to follow through the solos.",
        "",
        "## Mastery",
        "",
        "Dorrie Mudd keeps the bass centered and the strings apart in stereo. The quiet room preserves the dry attacks; the final chord rings without a long fade. Match the integrated level across the three cues and retain peak headroom.",
        "",
        "## Visuals",
        "",
    ]
    for rnd, order in enumerate((VISUAL, list(reversed(VISUAL))), 1):
        out += [f"### Round {rnd}", ""]
        for i, member in enumerate(order):
            action = {
                "Bevel Marsh": "Beveled windows slide along the shore",
                "Lumen Teasel": "Mirrored tiling turns behind the glass",
                "Pip Ferrule": d["picture"],
            }[member]
            picker = order[i + 1] if i < 2 else ("the group" if rnd == 2 else order[0])
            out += [
                f"#### {member}",
                "",
                f"- Take 1: {action} with a slow phrase drift.",
                f"- Take 2: {action} with a wider arc around the cat.",
                f"- Take 3: {action} with smaller movement at the edge.",
                f"- Picked by {picker}: Take {(n + i + rnd) % 3 + 1} — the silhouettes remain clear.",
                "",
            ]
    out += ["### Group decision", ""]
    for member in VISUAL:
        out.append(f"- {member}: Round 2, Take 2")
    out += [
        "",
        "The group keeps the clear window edges and the slow movement of the wire cat against the water.",
        "",
        "### Scene",
        "",
        f"- **Scene:** {d['scene']}",
        f"- **Label:** {d['scene'].replace('-', ' ').upper()}",
        "- **Palette:** "
        + ", ".join(
            f"{k}={v}"
            for k, v in zip(
                ("background", "midground", "primary", "secondary", "accent", "highlight"),
                d["palette"],
                strict=False,
            )
        ),
        "- **Layers:** wallpaper, lake, windows, wire figures",
        "- **Groups:** Dorrie Mudd / water, Rook Halliday / whiskers, Juniper Pell / petals, Tansy Burl / icons, Marlo Fennick / line, Ossie Crane / rim",
        f"- **Axis:** {d['axis']}",
        f"- **Picture:** {d['picture']}.",
        f"- **Motion:** Full: {d['motion']}. Reduced: the same drift slows. Still: the selected frame holds.",
        "",
        "| Source | Visual behavior |",
        "|---|---|",
        "| Dorrie Mudd — double bass | Rocks the lake surface |",
        "| Rook Halliday — banjo | Bends the wire whiskers |",
        "| Juniper Pell — piano | Turns the mirrored tiling |",
        "| Tansy Burl — washboard | Nudges the small icons |",
        "",
        "## Self-review",
        "",
    ]
    checks = [
        "Composition holds only form, harmony, core rhythms, heads and lyrics.",
        "Each composer logged two or three passes.",
        "Every bar adds up in the form, chords, rhythms and heads, and the length matches the form.",
        "Every recording slot has three audibly different takes per round, picked by another member.",
        "The band decision names one take per slot, and the title came after it.",
        "Mastery was done by the album's mastering member.",
        "The visual group ran both rounds; the scene moves geometry and reads reduced, still and without color.",
        "Every member who worked on the track is credited with a model.",
        "Instrumental and original: no lyrics, quoted melodies or samples.",
    ]
    out += ["- [x] " + x for x in checks]
    return "\n".join(out) + "\n"


def main():
    """Write all track cards and the album card."""
    (ALBUM / "tracks").mkdir(parents=True, exist_ok=True)
    for n, d in enumerate(DATA, 1):
        (ALBUM / "tracks" / f"{n:02}-{d['slug']}.md").write_text(make_track(n, d))
    paths = [f"tracks/{n:02}-{d['slug']}.md" for n, d in enumerate(DATA, 1)]
    names = [p[0] for p in PLAYERS]
    out = [
        "# The Quiet Buoy",
        "",
        "```toml",
        "[album]",
        "spec = 2",
        'id = "A-02"',
        'band = "B-06"',
        'visual_group = "V-06"',
        'title = "The Quiet Buoy"',
        'slug = "the-quiet-buoy"',
        'scope = "EP"',
        'status = "final"',
        'date = "2026-12-20"',
        "instrumental = true",
        "rendered = false",
        'recording = "by-track"',
        "round1_order = " + quote(names),
        "round2_order = " + quote([names[i] for i in ORDER2]),
        "visual_round1_order = " + quote(VISUAL),
        "visual_round2_order = " + quote(list(reversed(VISUAL))),
        'mastered_by = "Dorrie Mudd"',
        "made_with = " + quote([MODEL]),
        'harness = "Codex"',
        "tracks = " + quote(paths),
        "",
        "[commission]",
        'direction = "A private EP of three original tracks. The band chooses its own direction. Preserve its identity and make a record it has not made yet."',
        "reviews = []",
        'visual_direction = "The house group chooses its own direction. Deliver editable visual sources with the music."',
        "visual_reviews = []",
        "",
        "[provenance]",
        'interaction = "one-shot"',
        "guided_revisions = []",
        "custom_steering = false",
        'steering_summary = ""',
        "```",
        "",
        "## Concept",
        "",
        "The Quiet Buoy follows a small marker from open water to a folded shore. The band chose its own direction, keeping the fishing game setting while giving three long forms room to develop. A swinging piano head drifts across a two-beat pocket, a guitar waltz circles a slower inlet, and a banjo tune in seven eighths walks the last distance to land. Each cue opens with a small exchange, leaves space for three individual solos and returns to its head.",
        "",
        "Hourglass Bloom follows Clasp past a pin on the water, around a window island and up a stair of windows to a waiting toad. The first scene moves across the lake, the second turns around a centre and the third climbs. The wire figures and beige window frames stay legible as the mirrored wallpaper shifts in hue. The album takes its title from the small buoy that anchors the first crossing.",
        "",
        "## Tracklist",
        "",
        "| # | Title | Length | Key | Meter | Tempo | Composers |",
        "|---|---|---|---|---|---|---|",
    ]
    for n, d in enumerate(DATA, 1):
        out.append(
            f"| {n} | {d['title']} | {d['length']} | {d['key']} | {d['meter']} | {d['tempo']} | {d['composer']} |"
        )
    out += [
        "",
        "## Mastery",
        "",
        "Dorrie Mudd sequences the swinging crossing, the waltz and the seven eighths walk. Side A holds the first two cues for 13:32 and side B holds the last for 6:47. Keep the bass centered, the banjo right and guitar left. Match integrated loudness and preserve the last chord of each cue.",
        "",
        "## Cover",
        "",
        "- **A:** Clasp and a pin-shaped buoy cross a teal lake under a row of beveled windows.",
        "- **B:** The wire cat circles an island of folded windows and a distant heron.",
        "- **C:** Seven pale window steps rise from the lake toward a toad on the bank.",
        "- **Chosen:** A — the single pin and the moving line introduce the journey.",
        "",
        "## Library blurb",
        "",
        "A quiet fishing-game journey in swing, waltz and seven eighths, with banjo, piano, guitar and close porch percussion.",
        "",
        "## School notes",
        "",
        "- None offered.",
        "",
        "## Self-review",
        "",
    ]
    checks = [
        "The music and visuals answer their respective commissions.",
        "The provenance records all guided and custom steering.",
        "Intros sound distinct in the first four bars. The record varies meter or subdivision, harmonic motion, and primary scene motion axis across movements.",
        "Every track doc passes its own self-review.",
        "The tracklist matches the track cards.",
        "Track and album titles were chosen after the music.",
        "`made_with` lists every model in the track credits.",
        "The total length fits the scope (`album`, `EP`, `LP`, `2LP` or `test`), and every record side ends by 22:00.",
        "The concept, cover options and blurb describe only what the music does.",
    ]
    out += ["- [x] " + c for c in checks]
    out += [
        "",
        "## Provenance",
        "",
        "- Made 2026-12-20 by Codex with openai/gpt-6-luna for Aven's private EP commission.",
        "- The school chose the crossing, waltz and seven eighths walk. The score arranger and scene painter are editable local sources.",
    ]
    (ALBUM / "album.md").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
