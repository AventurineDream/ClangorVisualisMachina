"""Small, independently addressable drum parts for band presets and auditions."""

from __future__ import annotations

PIECES = {
    "kick": (35, 36),
    "snare": (37, 38, 40),
    "floor_low": (41,),
    "floor_high": (43,),
    "tom_low": (45,),
    "tom_mid": (47,),
    "tom_high": (48,),
    "tom_top": (50,),
    "hats": (42, 44, 46),
    "crash": (49, 57),
    "ride": (51, 53, 59),
}
BY_KEY = {key: piece for piece, keys in PIECES.items() for key in keys}
METALS = {"hats", "ride", "crash"}
# The size ranges are creative limits. They include deliberately unusual builds.
DIAMETER = {"kick": (14, 30), "snare": (8, 18), "hats": (8, 18), "ride": (14, 28), "crash": (8, 24)}
COMMON = {
    "kit": ("felt", "chrome"),
    "stick": ("felt", "wood", "nylon", "steel"),
    "position": (0, 1),
    "damping": (0, 1),
    "mic": (0, 1),
    "variation": (0, 1),
    "room_send": (0, 1),
    "level_db": (-36, 6),
}
SHELL = {
    "head": ("clear", "coated", "double-ply"),
    "muffle": (0, 1),
    "material": ("maple", "birch", "brass", "steel"),
    "depth": (2, 24),
    "tension": (0, 1),
}
METAL = {"alloy": ("brass", "b8", "b20"), "thickness": (0, 1), "shimmer": (0, 1)}
WIRES = {"wires": (0, 48), "wire_tension": (0, 1), "sympathy": (0, 1)}


def validate_parts(parts: dict) -> None:
    """Reject unsupported combinations, including knobs that would do nothing."""
    if not isinstance(parts, dict) or not parts:
        raise ValueError("parts must contain at least one drum or cymbal")
    for name, values in parts.items():
        if name not in PIECES or not isinstance(values, dict) or not values:
            raise ValueError(f"expected settings for one of {', '.join(PIECES)}")
        rules = COMMON | (METAL if name in METALS else SHELL)
        rules["diameter"] = DIAMETER.get(name, (6, 22))
        if name == "snare":
            rules.update(WIRES)
        for field, value in values.items():
            path = f"parts.{name}.{field}"
            if field not in rules:
                raise ValueError(f"{path}: choose from {', '.join(rules)}")
            bounds = rules[field]
            if isinstance(bounds[0], str):
                if value not in bounds:
                    raise ValueError(f"{path}: choose from {', '.join(bounds)}")
            elif (
                (field == "wires" and type(value) is not int)
                or type(value) not in (float, int)
                or not bounds[0] <= value <= bounds[1]
            ):
                kind = "integer" if field == "wires" else "number"
                raise ValueError(f"{path}: expected {kind} in {bounds}")


def edit_parts(original: dict | None, edits: dict) -> dict:
    """Apply just the named fields without modifying a saved preset."""
    result = dict(original or {})
    for piece, values in edits.items():
        result[piece] = result.get(piece, {}) | values
    return result


def parse_parts(items: list[str]) -> dict:
    """Accept repeatable piece.control=value arguments without shell quoting TOML strings."""
    parts = {}
    for item in items:
        path, sep, raw = item.partition("=")
        name, dot, field = path.partition(".")
        if not (sep and dot and raw and field):
            raise ValueError("expected --part piece.control=value")
        values = parts.setdefault(name, {})
        if field in values:
            raise ValueError(f"duplicate setting {path}")
        if field in {"kit", "stick", "material", "alloy", "head"}:
            values[field] = raw
        else:
            try:
                values[field] = int(raw) if field == "wires" else float(raw)
            except ValueError as exc:
                raise ValueError(f"{path}: expected a number") from exc
    validate_parts(parts)
    return parts
