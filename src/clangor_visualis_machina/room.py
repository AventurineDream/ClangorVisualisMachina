"""Local, asynchronous Studio Room for artists sharing a trusted CVM installation."""

import argparse
import json
import math
import os
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from uuid import uuid4

SCHEMA = """
CREATE TABLE IF NOT EXISTS desks(
    school TEXT, artist TEXT, key TEXT UNIQUE,
    help TEXT DEFAULT 'open', PRIMARY KEY(school, artist)
);
CREATE TABLE IF NOT EXISTS sessions(
    school TEXT, session TEXT, key TEXT UNIQUE, PRIMARY KEY(school, session)
);
CREATE TABLE IF NOT EXISTS posts(
    id INTEGER PRIMARY KEY, school TEXT, session TEXT, artist TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP, kind TEXT, parent INTEGER,
    message TEXT, recipient TEXT, cue REAL, tempo REAL
);
CREATE TABLE IF NOT EXISTS files(
    post INTEGER, name TEXT, content BLOB, UNIQUE(post, name)
);
CREATE TABLE IF NOT EXISTS memories(
    id INTEGER PRIMARY KEY AUTOINCREMENT, school TEXT, artist TEXT,
    session TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, topic TEXT, words TEXT
);
"""

GUIDANCE = {
    "open": "What would you love to try? Take your time. Share only what you choose.",
    "guided": "Want to offer a sketch, answer a player or explore alone? "
    "Ask for a cue, a paired audition or a second set of eyes whenever it helps.",
    "step": "Choose one small thing to hear or see. "
    "Ask the coordinator for just the matching card and one runnable example. "
    "Try it privately before choosing the next step.",
}


def parser():
    """Keep room and artist choices explicit or local to the calling process."""
    p = argparse.ArgumentParser(prog="cvm room", description=__doc__)
    identity = argparse.ArgumentParser(add_help=False)
    for flag, var, dest in (
        ("school", "CVM_SCHOOL", "school"),
        ("session", "CVM_SESSION", "session"),
        ("as", "CVM_ARTIST", "artist"),
    ):
        identity.add_argument(
            "--" + flag, dest=dest, default=os.getenv(var), help=f"defaults to {var}"
        )
    actions = p.add_subparsers(dest="action", required=True)

    def action(name, help_text):
        return actions.add_parser(name, parents=[identity], help=help_text)

    enter = action("enter", "open your private work directory and choose support")
    enter.add_argument("--support", choices=GUIDANCE)
    history = action("history", "list shared posts in this session")
    history.add_argument("--after", type=int, default=0, help="show posts newer than this ID")
    history.add_argument("--limit", type=int, help="read at most this many posts in order")
    action("guide", "ask for optional help with a post").add_argument("post", type=int)
    action("listen", "copy a post to your desk to hear or view").add_argument("post", type=int)
    action("fork", "start an editable private branch from a post").add_argument("post", type=int)
    invite = action("invite", "leave an invitation visible to the room")
    invite.add_argument("recipient")
    invite.add_argument("message")
    for name in ("share", "respond"):
        share = action(name, "post a message and optional file snapshots")
        if name == "respond":
            share.add_argument("post", type=int)
        share.add_argument("message")
        share.add_argument("files", nargs="*", type=Path)
        share.add_argument("--cue", type=float, help="time in seconds")
        share.add_argument("--tempo", type=float, help="beats per minute for a cue")
    jam = action("jam", "try a shared score privately with the Studio jam tool")
    jam.add_argument("post", type=int)
    jam.add_argument("--score", help="attachment name when there are multiple scores")
    jam.add_argument("--rig")
    jam.add_argument("--reply", action="append", default=[])
    jam.add_argument("--challenge")
    jam.add_argument("--start")
    jam.add_argument("--seconds")
    remember = action("remember", "save your own private recollection across sessions")
    remember.add_argument("words", help="use - to read privately from stdin")
    remember.add_argument("--topic", default="studio")
    action("recall", "read your own memories from this school").add_argument("--topic")
    action("forget", "remove a private memory by ID").add_argument("number", type=int)
    return p


def storage():
    """Keep unpublished material out of repository trees, including Git worktrees."""
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    root = (base / "clangor-visualis-machina" / "rooms").resolve()
    if any((p / ".git").exists() for p in (root, *root.parents)):
        raise ValueError("choose XDG_DATA_HOME outside the checkout")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return root


def clean(text):
    """Reject blank routing keys and empty contributions."""
    if not text or not text.strip():
        raise ValueError("supply nonempty --school, --session, --as and message values")
    return text.strip()


def post(db, args, scope):
    """Commit the entire exchange together, with an exact copy of every file."""
    parent = getattr(args, "post", None)
    if parent is not None:
        lookup(db, scope, parent)
    cue = getattr(args, "cue", None)
    tempo = getattr(args, "tempo", None)
    if cue is not None and (not math.isfinite(cue) or cue < 0):
        raise ValueError("--cue needs finite nonnegative seconds")
    if tempo is not None and (
        cue is None or not math.isfinite(tempo) or tempo <= 0 or not math.isfinite(cue * tempo)
    ):
        raise ValueError("--tempo needs a cue and a positive finite tempo")
    recipient = clean(args.recipient) if args.action == "invite" else None
    number = db.execute(
        """INSERT INTO posts(school,session,artist,kind,parent,message,recipient,cue,tempo)
            VALUES(?,?,?,?,?,?,?,?,?)""",
        (*scope, args.artist, args.action, parent, clean(args.message), recipient, cue, tempo),
    ).lastrowid
    seen = set()
    for path in getattr(args, "files", ()):
        if path.is_symlink() or not path.is_file() or path.name.casefold() in seen:
            raise ValueError(f"choose distinct regular files, check {path}")
        seen.add(path.name.casefold())
        with path.open("rb") as src:
            size = os.fstat(src.fileno()).st_size
            row = db.execute("INSERT INTO files VALUES(?,?,zeroblob(?))", (number, path.name, size))
            with db.blobopen("files", "content", row.lastrowid) as dest:
                shutil.copyfileobj(src, dest)
                if dest.tell() != size:
                    raise ValueError(f"file changed while sharing {path}")
    return lookup(db, scope, number)


def lookup(db, scope, number):
    """Read metadata and cue timing without loading any attachment bytes."""
    row = db.execute(
        "SELECT * FROM posts WHERE school=? AND session=? AND id=?", (*scope, number)
    ).fetchone()
    if not row:
        raise ValueError("unknown post in this session")
    item = dict(row)
    item["files"] = [
        r[0] for r in db.execute("SELECT name FROM files WHERE post=? ORDER BY rowid", (number,))
    ]
    if item["tempo"]:
        item["beat"] = item["cue"] * item["tempo"] / 60
    return item


def guide(item, level):
    """Offer a small next move without opening files or generating a reply."""
    if level == "open":
        return GUIDANCE[level]
    suffixes = {Path(f).suffix.lower() for f in item["files"]}
    at = f" at {item['cue']:g}s" if item["cue"] is not None else ""
    if suffixes & {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".svg", ".gif", ".mov", ".webm"}:
        question = f"What do you hear in the picture{at}?"
        choices = "Try scoring a movement or give a still image a rhythm."
    elif ".toml" in suffixes:
        question = f"Would you leave room{at} for another voice?"
        choices = f"Fork the score or use cvm room jam {item['id']} with the matching rig."
    elif suffixes & {".wav", ".mp3", ".flac", ".m4a", ".ogg"}:
        question = f"What catches your ear{at}?"
        choices = "Try moving a shape to it or answering on an instrument."
    else:
        question = "Is there anything here you want to take up?"
        choices = "You can ask for a sketch, suggest another direction or pass."
    if level == "guided":
        return f"{question} {choices}"
    if item["files"]:
        return f"Run cvm room listen {item['id']} and open one file you choose. {question}"
    return question


def checkout(db, desk, item, action):
    """A fresh private copy each time prevents edits from changing the shared take."""
    folder = Path(tempfile.mkdtemp(dir=desk, prefix=f"{action}-{item['id']}-"))
    try:
        for row in db.execute("SELECT rowid,name FROM files WHERE post=?", (item["id"],)):
            name = row["name"]
            if Path(name).name != name or name in {"", ".", ".."}:
                raise ValueError("invalid attachment name")
            with (
                db.blobopen("files", "content", row["rowid"], readonly=True) as src,
                (folder / name).open("xb") as dst,
            ):
                shutil.copyfileobj(src, dst)
    except Exception:
        shutil.rmtree(folder)
        raise
    return folder


def rehearse(args, folder, item, desk):
    """Reuse the jam renderer and keep its output private until explicitly shared."""
    from .studio.jam import command as jam

    scores = [name for name in item["files"] if name.lower().endswith(".toml")]
    name = args.score or (scores[0] if len(scores) == 1 else None)
    if name not in scores:
        raise ValueError("choose a shared TOML with --score NAME")
    output = desk / f"jam-{item['id']}-{uuid4().hex}"
    flags = [str(folder / name), "--output", str(output)]
    for opt in ("rig", "challenge", "start", "seconds"):
        if (value := getattr(args, opt)) is not None:
            flags.extend(["--" + opt, value])
    for path in args.reply:
        flags.extend(["--reply", path])
    return jam(flags)


def run(db, root, args):
    """Scope public posts to one session and private memory to artist and school."""
    scope = (clean(args.school), clean(args.session))
    args.artist = clean(args.artist)
    owner = (scope[0], args.artist)
    if args.action == "enter":
        db.execute("INSERT OR IGNORE INTO sessions VALUES(?,?,?)", (*scope, uuid4().hex))
        db.execute(
            "INSERT OR IGNORE INTO desks(school,artist,key) VALUES(?,?,?)", (*owner, uuid4().hex)
        )
        if args.support:
            db.execute(
                "UPDATE desks SET help=? WHERE school=? AND artist=?", (args.support, *owner)
            )
    session = db.execute("SELECT key FROM sessions WHERE school=? AND session=?", scope).fetchone()
    artist = db.execute("SELECT key,help FROM desks WHERE school=? AND artist=?", owner).fetchone()
    if not session or not artist:
        raise ValueError("run cvm room enter first")
    desk = root / artist["key"] / session["key"]
    action = args.action
    if action != "enter" and not desk.is_dir():
        raise ValueError("run cvm room enter for this session first")
    if action == "enter":
        desk.mkdir(mode=0o700, parents=True, exist_ok=True)
        return dict(private=str(desk), support=artist["help"], invitation=GUIDANCE[artist["help"]])
    if action in ("share", "invite", "respond"):
        return post(db, args, scope)
    if action == "history":
        if args.limit is not None and args.limit < 1:
            raise ValueError("choose a positive --limit")
        ids = db.execute(
            "SELECT id FROM posts WHERE school=? AND session=? AND id>? ORDER BY id LIMIT ?",
            (*scope, args.after, args.limit or -1),
        )
        return [lookup(db, scope, r[0]) for r in ids]
    if action == "guide":
        item = lookup(db, scope, args.post)
        return dict(post=args.post, support=artist["help"], suggestion=guide(item, artist["help"]))
    if action in ("listen", "fork", "jam"):
        item = lookup(db, scope, args.post)
        folder = checkout(db, desk, item, action)
        if action == "jam":
            return rehearse(args, folder, item, desk)
        if action == "listen":
            for path in folder.iterdir():
                path.chmod(0o400)
        return dict(private=str(folder), source=item)
    if action == "remember":
        words = sys.stdin.read() if args.words == "-" else args.words
        row = db.execute(
            "INSERT INTO memories(school,artist,session,topic,words) VALUES(?,?,?,?,?)",
            (*owner, scope[1], clean(args.topic), clean(words)),
        )
        return dict(remembered=row.lastrowid)
    if action == "forget":
        if not db.execute(
            "DELETE FROM memories WHERE school=? AND artist=? AND id=?", (*owner, args.number)
        ).rowcount:
            raise ValueError("no such memory for this artist")
        return dict(forgotten=args.number)
    rows = db.execute("SELECT * FROM memories WHERE school=? AND artist=? ORDER BY id", owner)
    return [dict(r) for r in rows if not args.topic or r["topic"] == args.topic]


def command(argv: list[str]) -> int:
    """Run one offline operation. No network delivery or automatic publication."""
    args = parser().parse_args(argv)
    try:
        root = storage()
        with closing(sqlite3.connect(root / "room.sqlite3", timeout=15)) as db, db:
            db.row_factory = sqlite3.Row
            db.executescript(SCHEMA)
            result = run(db, root, args)
        if isinstance(result, int):
            return result
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, sqlite3.Error, ValueError, OverflowError) as exc:
        print(f"cvm room: {exc}", file=sys.stderr)
        return 2
