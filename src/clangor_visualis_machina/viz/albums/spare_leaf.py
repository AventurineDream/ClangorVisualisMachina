"""Loose Rivet's six movable prints. A pin can make a tool look back."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw

from ..color import linear
from ..scene import Scene

_INKS = ("#101c2b", "#33475b", "#df6543", "#55aca5", "#f5b944", "#fff1ce")
_PLATES = ("kettle-bill", "shell-game", "scissor-jaws", "lamp-neck", "fan-tail", "chair-hare")


class _Print:
    """Cut indexed ink shapes on a 320 by 200 board, letterboxed to preserve circles."""

    def __init__(self, surface):
        self.image = Image.new("L", (surface.w * 2, surface.h * 2))
        self.pen = ImageDraw.Draw(self.image)
        scale = surface.h / 100 * min(1, surface.half_w / 1.6)
        self.sy = scale
        self.sx = scale * surface.dy / surface.dx
        self.pad = surface.w - 160 * self.sx
        self.top = surface.h - 100 * self.sy

    def points(self, coords):
        """Transform alternating x and y values into sample positions."""
        return [
            (self.pad + x * self.sx, self.top + y * self.sy)
            for x, y in zip(coords[::2], coords[1::2], strict=True)
        ]

    def oval(self, c, x, y, w, h):
        """Print an ellipse from its centre and radii."""
        self.pen.ellipse(self.points((x - w, y - h, x + w, y + h)), fill=c)

    def cut(self, c, *coords):
        """Lay a solid polygon over the last plate."""
        self.pen.polygon(self.points(coords), fill=c)

    def line(self, c, width, *coords):
        """Carve a groove along a polyline."""
        self.pen.line(self.points(coords), fill=c, width=max(1, round(width * self.sy)))

    def eye(self, x, y, side, bass, kit):
        """Keep the pin inside its washer, with three short cuts beyond it."""
        self.oval(0, x, y, 18, 18)
        self.oval(5, x, y, 15, 15)
        self.oval(0, x + side * (1 + 8 * bass), y - 1 - 3 * bass, 7, 7)
        for angle in (-1.3, -1, -0.7):
            a, b = side * cos(angle), sin(angle)
            r = 27 + 10 * kit
            self.line(4, 3, x + a * 22, y + b * 22, x + a * r, y + b * r)

    def kettle(self, joint, plate):
        """A loop handle, fluted wing and long hinged spout."""
        self.oval(3, 73, 105, 53, 51)
        self.oval(0, 73, 105, 39, 37)
        self.cut(2, 170, 107, 242, 72, 296, 42, 279, 78, 215, 139)
        self.cut(4, 210, 121, 287 + joint * 0.6, 77 + joint, 265, 107 + joint, 203, 144)
        self.oval(2, 148, 115, 85, 66)
        self.cut(3, 75, 102, 181, 108, 135, 156, 94, 139)
        for i in range(3):
            self.line(0, 4, 95 + 16 * i, 113, 108 + 16 * i, 131)
        self.cut(4, 87, 166, 207, 166, 219, 180, 76, 180)
        self.oval(4, 143, 31 - plate, 15, 10)
        self.cut(3, 72, 62 - plate, 116, 39 - plate, 166, 39 - plate, 202, 62 - plate)
        self.line(0, 4, 76, 66 - plate, 199, 66 - plate)
        return 199, 91, 1

    def shell(self, joint, plate):
        """A clock face with winding hands climbs a slant."""
        self.line(3, 5, 9, 190, 309, 138)
        x, y = 244 + plate, 87 - joint
        self.cut(2, 31, 176, 180 + plate, 135, x - 19, y - 6, x + 20, y + 2, 243 + plate, 146)
        self.oval(2, x, y, 27, 27)
        self.oval(4, 131, 93, 75, 75)
        self.oval(0, 131, 93, 65, 65)
        for i in range(12):
            a = i * pi / 6
            self.line(
                5, 4, 131 + 54 * cos(a), 93 + 54 * sin(a), 131 + 61 * cos(a), 93 + 61 * sin(a)
            )
        pts = []
        for i in range(65):
            a = i * 0.16
            pts.extend((131 + (0.65 * i) * cos(a), 93 + (0.65 * i) * sin(a)))
        self.line(3, 6, *pts)
        self.line(2, 6, 109, 57, 131, 93, 164, 76)
        self.oval(4, 131, 93, 6, 6)
        return x, y, 1

    def scissors(self, joint, plate):
        """The two cut edges meet at the pin between the handles."""
        for side, offset, ink in ((1, -plate, 3), (-1, joint, 2)):
            tip = 100 + side * (33 + offset)
            handle = 100 - side * (42 - offset if side == 1 else 42 + plate)
            self.oval(ink, 248, handle, 52, 34)
            self.oval(0, 248, handle, 36, 20)
            self.cut(
                ink,
                17,
                tip,
                61,
                tip + side * 13,
                175,
                100 + side * 18,
                227,
                handle + side * 20,
                208,
                handle - side * 6,
                160,
                100 - side * 11,
            )
            for i in range(4):
                x = 42 + i * 24
                y = 100 + side * (33 + offset) * (165 - x) / 148
                self.cut(5, x, y + side * 4, x + 9, y - side * 10, x + 17, y)
        return 166, 100, -1

    def lamp(self, joint, plate):
        """A spotted angle lamp stretches up from its weighted foot."""
        self.cut(3, 90, 63, 17, 157, 133, 157, 156, 93)
        self.cut(4, 170, 161, 231, 104, 121, 49, 139, 23, 279, 100, 215, 164)
        for x, y in ((173, 56), (206, 73), (239, 88), (245, 113), (215, 136)):
            self.oval(2, x, y, 10, 10)
        self.oval(0, 255, 103, 13, 13)
        self.oval(5, 255, 103, 7, 7)
        self.cut(2, 134 + plate, 179, 154 + plate, 153, 247 + plate, 153, 268 + plate, 179)
        self.line(0, 4, 149 + plate, 171, 249 + plate, 171)
        self.oval(5, 101, 79 - joint, 21, 20)
        self.cut(
            2, 42, 57 - joint, 113, 14 - joint * 0.55, 152, 30 - joint * 0.55, 160, 100 - joint
        )
        self.line(0, 4, 44, 57 - joint, 159, 100 - joint)
        return 109, 46 - joint * 0.55, -1

    def fan(self, joint, plate):
        """Fan ribs share one pivot with the folded wing in front."""
        for i in range(-5, 6):
            a = -0.65 + i * (0.16 + joint * 0.003)
            x, y = 160 + 134 * sin(a), 159 - 134 * cos(a)
            self.cut(
                3 if i % 2 else 4,
                160,
                159,
                x - 14 * cos(a),
                y - 14 * sin(a),
                x + 14 * cos(a),
                y + 14 * sin(a),
            )
            self.oval(0, x, y, 10, 10)
            self.oval(3, x, y, 6, 6)
        self.line(4, 5, 180, 148, 165, 184, 180, 184)
        self.line(4, 5, 198, 148, 192, 184, 208, 184)
        self.cut(4, 238, 69, 291, 86, 243, 93)
        self.oval(2, 232, 75, 29, 28)
        self.cut(2, 137, 143, 212, 108, 206, 70, 251, 78, 230, 147, 184, 164)
        self.cut(3, 109, 157 - plate, 190, 112, 211, 131, 176, 153)
        for i in range(3):
            self.line(0, 3, 148 + i * 14, 144 - plate * 0.4, 162 + i * 14, 136 - plate * 0.4)
        return 233, 74, 1

    def chair(self, joint, plate):
        """Two long slats do double duty as a hare's ears."""
        self.oval(5, 257, 116, 23, 23)
        self.cut(3, 190, 113, 239, 113, 264, 173, 211, 173)
        self.cut(
            2,
            105,
            127,
            113,
            160 - plate,
            57,
            160 - plate,
            41,
            178 - plate,
            148,
            178 - plate,
            135,
            122,
        )
        self.cut(2, 95, 105, 96, 23, 115, 23, 129, 113)
        self.oval(2, 105, 24, 10, 10)
        self.cut(4, 127, 99, 155, 39 - joint, 176, 39 - joint, 156, 108)
        self.oval(4, 165, 40 - joint, 11, 11)
        self.line(0, 4, 163, 43 - joint, 149, 76)
        self.cut(3, 78, 61, 153, 61, 158, 112, 51, 112, 51, 99)
        self.oval(0, 54, 100, 7, 7)
        self.cut(4, 73, 109, 238, 109, 247, 131, 78, 131)
        for x in range(98, 218, 22):
            self.line(2, 4, x, 114, x + 8, 126)
        return 99, 85, -1


class PaperScene(Scene):
    """Drive separate paper parts from four scored voices without storing playback state."""

    def __init__(self, movement, colors=None):
        super().__init__(movement)
        own = movement.scene in _PLATES
        self.index = _PLATES.index(movement.scene) if own else movement.index % 6
        self.inks = np.asarray(tuple(map(linear, _INKS)) if own or colors is None else colors)

    def render(self, surface, frame):
        """Proof four sub-samples per pixel before the terminal's tone map."""
        board = _Print(surface)

        def pull(member, voice):
            if frame.score is None or voice not in frame.score.voices:
                return 0.0
            notes = frame.score.recent(member, frame.t, 1.15)
            hits = notes[notes["voice"] == frame.score.voices.index(voice)]
            age = (frame.t - hits["onset"]) / 1.15
            return np.tanh(np.sum(hits["vel"] * np.sin(np.pi * age) ** 2))

        bass = pull("Orri Fenn", "bass")
        kit = pull("drums", "kit")
        reed = pull("Kit Vell", "reed")
        piano = pull("Kit Vell", "piano")
        # A slow sway of the support remains when the score is missing.
        drift = sin(frame.tau * 0.37 + self.index) * frame.energy
        board.oval(
            1, 160 + drift * 8, 103 + 5 * cos(frame.tau * 0.37 + self.index) * frame.energy, 132, 82
        )
        reach = 12 + 7 * frame.levels.slow_loud
        draw = (board.kettle, board.shell, board.scissors, board.lamp, board.fan, board.chair)[
            self.index
        ]
        board.eye(*draw(reed * reach, piano * reach * 0.7), bass, kit)
        ink = self.inks[np.asarray(board.image)]
        surface.rgb[:] = (ink[::2, ::2] + ink[1::2, ::2] + ink[::2, 1::2] + ink[1::2, 1::2]) * 0.25


def build_scene(movement):
    """Select the native Loose Rivet print for an album cue."""
    if movement.scene not in _PLATES:
        raise ValueError(f"Unknown spare leaf scene: {movement.scene}")
    return PaperScene(movement)
