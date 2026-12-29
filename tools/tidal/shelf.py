"""Read local artwork, retain its colors and export editable, independent copies."""

import json
import re
import tomllib
from pathlib import Path

from PIL import ImageColor

with Path(__file__).with_name("lights.toml").open("rb") as stream:
    BANK = tomllib.load(stream)


def inks(data):
    """Resolve either explicit colors or one of the bundled palette names."""
    if "ink" in data and "palette" in data:
        raise ValueError("choose ink or palette once")
    if "ink" in data:
        colors = data["ink"]
    else:
        name = data.get("palette", "ion")
        if not isinstance(name, str) or name not in BANK["palette"]:
            raise ValueError(f"unknown palette {name!r}")
        colors = BANK["palette"][name]
    if (
        not isinstance(colors, list)
        or not 6 <= len(colors) <= 16
        or not all(isinstance(c, str) for c in colors)
    ):
        raise ValueError("choose 6 to 16 RGB inks")
    rgb = tuple(ImageColor.getrgb(c) for c in colors)
    if any(len(c) != 3 or min(c) < 0 or max(c) > 255 for c in rgb):
        raise ValueError("use RGB inks without opacity")
    return rgb


def read_local(base, name):
    """Restrict linked artwork to TOML inside this card's folder."""
    if not isinstance(name, str) or not name.endswith(".toml") or Path(name).is_absolute():
        raise ValueError("library needs a relative TOML path")
    try:
        file = (base / name).resolve()
    except (RuntimeError, OSError) as exc:
        raise ValueError(f"cannot resolve {name}") from exc
    if not file.is_relative_to(base) or not file.is_file() or file.stat().st_size > 524288:
        raise ValueError(f"{name} must be a local TOML file up to 512 KiB inside the card folder")
    with file.open("rb") as f:
        return tomllib.load(f)


def dependencies(symbols, roots):
    """Find the transitive set of local parts in their original drawing order."""
    if not isinstance(symbols, dict) or len(symbols) > 96:
        raise ValueError("symbols needs up to 96 entries")
    picked = set()

    def visit(name, parents):
        if not isinstance(name, str) or name not in symbols:
            raise ValueError(f"missing local symbol {name!r}")
        if name in parents or len(parents) >= 8:
            raise ValueError(f"circular or too deeply nested symbol {name!r}")
        if name in picked:
            return
        picked.add(name)
        if not isinstance(symbols[name], list):
            raise ValueError(f"{name} needs a list of drawing rows")
        for row in symbols[name]:
            if not isinstance(row, dict):
                raise ValueError(f"check drawing row in {name}")
            if "use" in row:
                visit(row["use"], (*parents, name))

    for name in roots:
        visit(name, ())
    return {k: v for k, v in symbols.items() if k in picked}


def resolve(data, path):
    """Import referenced parts under an alias. Never mutate another artist's card."""
    lib = data.pop("library", {})
    if not isinstance(lib, dict) or len(lib) > 12:
        raise ValueError("library needs up to 12 named sources")
    symbols = data.setdefault("symbols", {})
    if not isinstance(symbols, dict):
        raise ValueError("symbols needs a table")
    palettes = {}
    local = [data.get("layers", []), *symbols.values()]
    requests = [
        row["use"]
        for rows in local
        if isinstance(rows, list)
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("use"), str)
    ]
    for alias, entry in lib.items():
        if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]*", alias):
            raise ValueError(f"unusable library alias {alias}")
        spec = {"file": entry} if isinstance(entry, str) else entry
        if not isinstance(spec, dict) or set(spec) - {"file", "recolor"}:
            raise ValueError(f"library.{alias} expects file and optional recolor")
        src = read_local(path.resolve().parent, spec.get("file"))
        colors = list(inks(src))
        swaps = spec.get("recolor", {})
        if not isinstance(swaps, dict):
            raise ValueError(f"library.{alias}.recolor needs ink indices and RGB colors")
        for index, c in swaps.items():
            if index not in {str(i) for i in range(len(colors))} or not isinstance(c, str):
                raise ValueError(f"check {alias} ink {index}")
            colors[int(index)] = ImageColor.getrgb(c)
        if any(len(c) != 3 or min(c) < 0 or max(c) > 255 for c in colors):
            raise ValueError(f"check RGB colors in {alias}")
        prefix = alias + "."
        roots = [name[len(prefix) :] for name in requests if name.startswith(prefix)]
        selected = dependencies(src.get("symbols", {}), roots)
        for name, rows in selected.items():
            key = prefix + name
            if key in symbols:
                raise ValueError(f"duplicate symbol {key}")
            palettes[key] = tuple(colors)
            symbols[key] = [dict(r, use=prefix + r["use"]) if "use" in r else r for r in rows]
    return palettes


def literal(value):
    """Encode the narrow set of TOML values used in drawing rows."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)}={literal(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(literal(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def save_symbol(source, name, target, credit=None):
    """Save the selected symbol with its parts, inks and attribution to a fresh file."""
    data = tomllib.loads(source.read_text(encoding="utf-8"))
    if target.suffix != ".toml":
        raise ValueError("export to a new .toml file")
    selected = dependencies(data.get("symbols", {}), [name])
    colors = ["#{:02x}{:02x}{:02x}".format(*c) for c in inks(data)]
    credits = data.get("credits", [])
    if not isinstance(credits, list) or not all(isinstance(c, str) for c in credits):
        raise ValueError("credits needs a list of strings")
    if credit and credit not in credits:
        credits.append(credit)
    lines = [
        'scene = "canvas"',
        f"credits = {literal(credits)}",
        f"ink = {literal(colors)}",
        f"paper = {literal(data.get('paper', [0])[:1])}",
        "layers = [{use=" + literal(name) + ",x=320,y=180}]",
        "",
        "[symbols]",
    ]
    for part, rows in selected.items():
        lines.append(literal(part) + " = [")
        lines.extend("  " + literal(r) + "," for r in rows)
        lines.append("]")
    with target.open("x", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def inventory():
    """List all built-in names without starting the player."""
    for family in ("mandala", "fractal", "laser"):
        print(family, *[k for k, p in BANK["look"].items() if p["family"] == family])
    print("palette", *BANK["palette"])


def list_symbols(source):
    """Display the local names that can be used in another drawing."""
    data = tomllib.loads(source.read_text(encoding="utf-8"))
    for credit in data.get("credits", []):
        print("credit", credit)
    for name in data.get("symbols", {}):
        print(name)


def start_card(names, palette, target):
    """Write a playable starter with its default controls exposed for editing."""
    if target.suffix != ".toml" or not 1 <= len(names) <= 16:
        raise ValueError("use 1 to 16 lights and a new .toml file")
    inks({"palette": palette})
    lines = ['scene = "canvas"', f"palette = {literal(palette)}", "paper = [0, 1, 0]", "layers = ["]
    for name in names:
        if name not in BANK["look"]:
            raise ValueError(f"unknown light {name!r}, see --presets")
        spec = BANK["look"][name]
        row = {
            "light": name,
            "detail": spec["detail"],
            "rate": spec["rate"],
            "spread": spec["spread"],
            "gain": round(0.8 / len(names) ** 0.5, 2),
            "drive": "low",
            "amount": 0.32,
        }
        if spec["style"] not in ("julia", "mandelbrot"):
            row["depth"] = spec["depth"]
        lines.append("  " + literal(row) + ",")
    with target.open("x", encoding="utf-8") as out:
        out.write("\n".join([*lines, "]", ""]))
