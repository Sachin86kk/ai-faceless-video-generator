"""Off-screen 3D studio. Instanced meshes, soft key shadows and a defocused set."""

from functools import lru_cache
from math import cos, sin, pi
from pathlib import Path
import os
import random

import animals
import moderngl as gl
import numpy as np
from PIL import Image, ImageFilter

SHADERS = Path(__file__).with_name("shaders")


def shader(file):
    return (SHADERS / file).read_text()


@lru_cache(maxsize=256)
def rgb(hex_color):
    return tuple(x / 255 for x in bytes.fromhex(hex_color))


def rotation(x=0, y=0, z=0):
    cx, sx, cy, sy, cz, sz = cos(x), sin(x), cos(y), sin(y), cos(z), sin(z)
    return np.array(
        [
            [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
            [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
            [-sy, cy * sx, cy * cx],
        ]
    )


class Rig:
    def __init__(self, instances, pivot=(0, 0, 0), matrix=None):
        self.items = instances
        self.pos = np.asarray(pivot)
        self.axes = np.eye(3) if matrix is None else matrix

    def joint(self, center, angles=(0, 0, 0), scale=1.0):
        return Rig(self.items, self.pos + self.axes @ center, self.axes @ rotation(*angles) * scale)

    def ball(self, center, size, color, angles=None, power=1.0, material=0):
        axes = self.axes if angles is None else self.axes @ rotation(*angles)
        m = (axes * size).T
        self.items.append((*self.pos + self.axes @ center, *m.flat, *rgb(color), power, material))

    def link(self, a, b, r, color, material=0):
        d = np.subtract(b, a)
        length = np.linalg.norm(d)
        if length < 1e-5:
            return
        x, y, z = d / length
        angles = (0, np.arctan2(x, z), 0)
        joint = self.joint(np.add(a, b) * 0.5, angles)
        joint.ball(
            (0, 0, 0),
            (r, r, length * 0.5 + 0.36 * r),
            color,
            (-np.arcsin(np.clip(y, -1, 1)), 0, 0),
            0.76,
            material,
        )


def unit(p):
    return p / np.linalg.norm(p)


def view(origin, target):
    z = unit(np.subtract(origin, target))
    x = unit(np.cross([0, 1, 0], z))
    mat = np.eye(4)
    mat[:3, :3] = [x, np.cross(z, x), z]
    mat[:3, 3] = -mat[:3, :3] @ origin
    return mat


def sphere(n):
    a, b = np.meshgrid(np.linspace(-pi / 2, pi / 2, n + 1), np.arange(n * 2) * pi / n, indexing="ij")
    pos = np.stack([np.sin(b) * np.cos(a), np.sin(a), np.cos(b) * np.cos(a)], axis=-1)
    i = np.arange(2 * n * n)
    k = i + 1 - ((i + 1) % (2 * n) == 0) * 2 * n
    idx = np.stack([i, k, k + 2 * n, i, k + 2 * n, i + 2 * n], axis=1)
    return pos.astype("f").tobytes(), idx.astype("i").tobytes()


def matrix(uniform, m):
    uniform.write(m.T.astype("f").tobytes())


class Stage:
    def __init__(self, w, h, preview=False):
        self.detail = 11 if preview else 24
        self.w, self.h, self.aspect = w, h, w / h
        try:
            self.ctx = gl.create_standalone_context(
                require=330, backend=os.environ.get("TOONFORGE_GL", "egl")
            )
        except Exception as e:
            raise ValueError(
                "3D needs OpenGL 3.3 and EGL. Use the Docker image with Mesa or select 2D."
            ) from e
        c = self.ctx
        self.glass = c.program(vertex_shader=shader("stage.vert"), fragment_shader=shader("stage.frag"))
        self.sun = c.program(
            vertex_shader=shader("stage.vert"), fragment_shader="#version 330\nvoid main(){}"
        )
        self.sky = c.program(vertex_shader=shader("sky.vert"), fragment_shader=shader("sky.frag"))
        self.quad = c.vertex_array(self.sky, [])
        self.buf = c.buffer(reserve=17 * 4 * 3000, dynamic=True)
        self.mesh = {}
        for n in (8, self.detail):
            vertices, indices = sphere(n)
            v, i = c.buffer(vertices), c.buffer(indices)
            for p in (self.glass, self.sun):
                self.mesh[n, p] = c.vertex_array(
                    p,
                    [(v, "3f", "vertex"), (self.buf, "3f 9f 3f 2f /i", "center", "basis", "paint", "params")],
                    i,
                    skip_errors=True,
                )
        self.depth = c.depth_texture((384, 384) if preview else (1024, 1024))
        self.depth.repeat_x = self.depth.repeat_y = False
        self.shadow = c.framebuffer(depth_attachment=self.depth)
        self.screen = c.simple_framebuffer((w, h), components=4, samples=0 if preview else 4)
        self.out = c.simple_framebuffer((w, h), components=4)
        self.set = c.simple_framebuffer((w // 2, h // 2), components=4)
        self.plate = c.texture(self.set.size, 3)
        self.plate.repeat_x = self.plate.repeat_y = False
        self.glass["depthMap"] = 1
        self.sky["plate"] = 0
        self.sky["aspect"] = self.aspect
        self.light = np.diag([1 / 3.4, 1 / 3.4, -1 / 10, 1.0]) @ view([-5.2, 7.0, 6.64], [0, -1, 0])
        self.light[2, 3] -= 1.1
        matrix(self.glass["light"], self.light)
        self.key = None

    def close(self):
        self.ctx.release()

    def project(self, target, span, dx=0):
        self.eye = (target[0] + dx, target[1] + 0.28, 9.0)
        k = 18.0 / span
        return np.array(
            [[k / self.aspect, 0, 0, 0], [0, k, 0, 0], [0, 0, -1.004, -0.2], [0, 0, -1, 0]]
        ) @ view(self.eye, target)

    def paint(self, items, n, cam, background=False):
        c, p = self.ctx, self.glass
        self.buf.write(np.array(items, dtype="f").tobytes())
        c.enable(gl.DEPTH_TEST | gl.CULL_FACE)
        if not background:
            self.shadow.use()
            self.shadow.clear()
            matrix(self.sun["camera"], self.light)
            self.mesh[n, self.sun].render(instances=len(items))
            self.screen.use()
        matrix(p["camera"], cam)
        p["backdrop"] = background
        p["eye"] = self.eye
        self.depth.use(1)
        self.mesh[n, p].render(instances=len(items))

    def background(self, location, style):
        night = style == "night" or location == "space"
        sky, horizon = (
            (("131739", "b77188") if location != "space" else ("080e29", "433771"))
            if night
            else (("e78b59", "ffedaf") if style == "comic" else ("429fdf", "ffe9bc"))
        )
        self.glass["night"] = float(night)
        self.set.use()
        self.set.clear()
        self.ctx.disable(gl.DEPTH_TEST | gl.CULL_FACE)
        self.sky["sky"].value = rgb(sky)
        self.sky["horizon"].value = rgb(horizon)
        self.sky["skyOnly"] = True
        self.quad.render(vertices=3)
        items = []
        scenery(Rig(items), location, night)
        self.paint(items, 8, self.project((0, -0.9, 0), 5.4), True)
        plate = Image.frombytes("RGB", self.set.size, self.set.read(components=3, alignment=1))
        self.plate.write(plate.filter(ImageFilter.GaussianBlur(max(1.6, self.h * 0.00245))).tobytes())
        self.key = (location, style)

    def draw(self, scene, style, t, elapsed, pose, speaker, hero, index):
        if self.key != (scene["theme"], style):
            self.background(scene["theme"], style)
        self.screen.use()
        self.screen.clear()
        self.ctx.disable(gl.DEPTH_TEST | gl.CULL_FACE)
        self.plate.use(0)
        self.sky["skyOnly"] = False
        self.sky["shift"] = (0.016 * sin(0.48 * elapsed), 0.009 * cos(0.66 * elapsed))
        self.quad.render(vertices=3)
        items = []
        stage = Rig(items)
        mouth = tuple(float(x) for x in pose[:4])
        loud, beat = map(float, pose[4:])
        self.glass["lips"].value = mouth
        self.glass["pulse"] = loud
        self.glass["speaker"] = int(speaker == "robot")
        cam = perform(self, stage, scene, style, t, elapsed, beat, loud, speaker, hero, index)
        self.paint(items, self.detail, cam)
        self.ctx.copy_framebuffer(self.out, self.screen)
        return Image.frombytes("RGB", (self.w, self.h), self.out.read(components=3, alignment=1)).transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        )


def scenery(s, location, night):
    rng = random.Random(73)
    if night:
        for _ in range(140):
            s.ball(
                (rng.uniform(-16, 16), rng.uniform(-2, 8), -12),
                rng.uniform(0.01, 0.045),
                "fff5bd",
                material=5,
            )
    s.ball((3, 2.55, -10), 0.89, "fff2b5" if night else "fff4ca", material=5)
    if location == "space":
        s.ball((-2.6, 1.9, -8), 1.2, "926add")
        for i in range(72):
            a = i * pi / 36
            s.ball(
                (-2.6 + 1.99 * cos(a), 1.9 + 0.4 * cos(a) + 0.24 * sin(a), -8 + 1.8 * sin(a)), 0.102, "ffad76"
            )
        return
    s.ball(
        (0, -5, -7),
        (30, 1.21, 16),
        "248eaf" if location == "ocean" else "ad7957" if location in ("city", "village") else "4f955a",
        power=0.24,
    )
    for i in range(-9, 10):
        x = i * 2.3
        y = rng.uniform(-2.8, -1.3)
        s.ball((x, y, -11), (3.3, 2.7, 3), rng.choice(["39607c", "55878f", "547a9b"]))
        if location == "mountain":
            s.ball((x, y + 1.38, -11), (1.88, 1.77, 2.43), "e1f4ff")
        if not night:
            for k in range(3):
                s.ball((x + 0.5 * k, 3.32 + sin(i) + 0.15 * (k % 2), -12), (0.8, 0.34, 0.45), "fff2e2")
    if location == "ocean":
        for i in range(70):
            s.ball((rng.uniform(-10, 10), -3.78, rng.uniform(-7, 3)), (0.36, 0.048, 0.13), "a3ffff")
        return
    if location in ("city", "village"):
        # Shop windows, textiles, scalloped awnings and a row of warm marquee lamps.
        for side in (-1, 1):
            for j in range(3):
                shop = s.joint((side * (3.95 - j * 0.47), -1.32, -2.6 - j * 3.6), (0, -side * 0.75, 0))
                shop.ball((0, 0, -0.4), (2.1, 4, 0.55), "db9166" if j % 2 else "9a5e49", power=0.12)
                shop.ball((0, 0.08, 0.15), (1.87, 2.59, 0.25), "493344", power=0.1)
                shop.ball((0, 0, 0.37), (1.70, 2.37, 0.1), "f6b967", power=0.1)
                for k in range(11):
                    x = -1.68 + 0.335 * k
                    shop.ball(
                        (x, 0.19, 0.55),
                        (0.17, 1.77 - 0.11 * (k % 3), 0.09),
                        ("cd4a50", "3c8996", "f3b343", "aa3764", "327080")[k % 5],
                        power=0.28,
                    )
                    col = "d5373e" if k % 2 else "fff0bb"
                    shop.ball((x, 2.1, 0.8), (0.19, 0.15, 0.85), col, (0.3, 0, 0), 0.25)
                    shop.ball((x, 1.74, 1.56), (0.19, 0.21, 0.08), col, power=0.62)
                    shop.ball((x, 1.66, 0.68), 0.065, "fff1ab", material=5)
        for i in range(-11, 12):
            s.ball((i * 0.49, 1.6 + i * i * 0.013, -4), 0.098, "ffe5a2", material=5)
        return
    for i in range(36):
        x = rng.uniform(-11, 11)
        z = rng.uniform(-9, -3)
        if abs(x) < 1.65:
            continue
        height = rng.uniform(2.2, 6.8) if location == "forest" else rng.uniform(1.1, 2.7)
        s.ball((x, -3.8 + height / 2, z), (0.15, height * 0.65, 0.18), "6d4043", power=0.52)
        for j in range(5):
            s.ball(
                (x + rng.uniform(-0.71, 0.71), -4.2 + height + rng.random(), z + rng.random()),
                (0.95, 1.12, 0.93),
                rng.choice(["19695e", "398953", "6d9947", "256960"]),
            )
    for i in range(90):
        x, z = rng.uniform(-6, 6), rng.uniform(-4, 1.4)
        if abs(x) < 1.45:
            continue
        s.ball((x, -3.7, z), (0.38, 0.36, 0.44), rng.choice(["3f9050", "539827", "719957"]))
        s.ball((x, -3.37, z), 0.06, rng.choice(["ffd840", "f3876a", "fff1cf"]), material=5)


GOLD = "ffba43"
HAIR = "301e29"
FUR = "49445a"
SKIN = "ec945e"


def arc(rig, center, radius, color, thick, angles=(0, 0, 0), count=14):
    pivot = rig.joint(center, angles)
    for k in range(count):
        a, b = k * 2 * pi / count, (k + 1) * 2 * pi / count
        pivot.link(
            (radius * cos(a), radius * sin(a), 0), (radius * cos(b), radius * sin(b), 0), thick, color, 3
        )


def eyes(face, buffalo, blink, beat, worried):
    for side in (-1, 1):
        eye = face.joint((side * 0.307, 0.086 if buffalo else 0.012, 0.703), (0, 0.135 * side, 0))
        wide = 0.93 + 0.16 * beat + 0.11 * worried
        o = max(0.025, 1 - blink) * wide
        # Moving lids, irises, lashes and individually articulated eyebrows.
        if o > 0.1:
            eye.ball((0, 0.017, 0), (0.246, 0.265 * o, 0.132 * o + 0.01), "31172a")
            eye.ball((0, -0.004, 0.009), (0.239, 0.252 * o, 0.132 * o + 0.023), "fff3d1", material=2)
        else:
            eye.ball((0, 0, 0.015), (0.233, 0.017, 0.042), "331b2a")
        if buffalo:
            for i in range(3):
                y = (0.083 + i * 0.048) * o
                x = (0.216 - i * 0.022) * side
                eye.link((x, y, 0.05), (x + side * 0.083, y + 0.054 + i * 0.022, 0.044), 0.016, "271327")
        brow = eye.joint(
            (0, 0.349 + 0.052 * beat + 0.038 * worried, 0.002),
            (0.0, 0.04 * side, side * (-0.135 - 0.31 * worried + 0.074 * beat)),
        )
        brow.ball((0, 0, -0.051), (0.245, 0.042 if buffalo else 0.054, 0.058), HAIR, power=0.78)


def buffalo_head(face, blink, beat, worried):
    face.ball((0, 0.02, 0), (0.824, 0.902, 0.763), FUR, power=0.92, material=9)
    face.ball((0, -0.295, 0.519), (0.524, 0.439, 0.387), FUR)
    for d in (-1, 1):
        ear = face.joint((0.844 * d, 0.08, -0.032), (0, 0.135 * d, -d * (0.38 + 0.09 * beat)))
        ear.ball((0.137 * d, 0, 0), (0.426, 0.185, 0.124), FUR)
        ear.ball((0.16 * d, -0.007, 0.047), (0.341, 0.13, 0.104), "c4726c")
        ear.ball((0.082 * d, -0.115, 0.114), 0.043, GOLD, material=3)
        arc(ear, (0.13 * d, -0.25, 0.112), 0.125, GOLD, 0.021, count=10)
        # Swept horns, tapered toward the tip.
        horn = face.joint((0.555 * d, 0.542, -0.107), (0, 0.13 * d, 0))
        for k in range(28):
            t = k / 27
            a = -1.95 + t * 2.78
            r = 0.163 - 0.143 * t
            horn.ball(
                (d * (0.14 + 0.36 * cos(a)), 0.293 + 0.36 * sin(a), -0.062 + 0.11 * t),
                (r, r + 0.02, r),
                ("985837", "bb7846", "e1a357", "ffcb7e", "ffe3a6")[min(4, k // 6)],
            )
        face.ball((d * 0.35, 0.693, 0.321), (0.48, 0.25, 0.373), "34253b", (0, 0, -0.45 * d), material=11)
    face.ball((0, 0.93, -0.24), (0.478, 0.355, 0.405), "302335")
    face.ball((0, 0.824, 0.054), (0.367, 0.112, 0.222), GOLD, material=3)
    for i in range(5):
        a = i * 2 * pi / 5
        face.ball((0.51 + cos(a) * 0.103, 0.766 + sin(a) * 0.103, 0.592), (0.085, 0.087, 0.058), "f75950")
    face.ball((0.51, 0.766, 0.637), 0.071, GOLD, material=3)
    eyes(face, True, blink, beat, worried)
    face.ball((0, 0.416, 0.726), (0.046, 0.063, 0.026), "d12538", material=3)
    face.ball((0, -0.371, 0.78), (0.548, 0.345, 0.364), "fb9e86", power=0.85, material=7)
    for d in (-1, 1):
        nostril = face.joint((0.194 * d, -0.265, 1.107), (-0.18, 0.35 * d, 0.42 * d))
        nostril.ball((0, 0, 0), (0.092, 0.071, 0.023), "d96d62")
        nostril.ball((0, 0, 0.011), (0.072, 0.05, 0.024), "55222b")


def human_head(face, blink, beat, worried, male, watching):
    face.ball((0, 0, 0), (0.829, 0.932, 0.792), SKIN, power=0.93, material=8 if watching else 1)
    face.ball((0, 0.239, -0.293), (0.822, 0.813, 0.706), HAIR)
    for d in (-1, 1):
        face.ball((d * 0.80, -0.08, 0.025), (0.161, 0.217, 0.123), SKIN)
        face.ball((d * 0.849, -0.081, 0.096), (0.076, 0.117, 0.067), "b95d47")
        face.ball((d * 0.747, 0.292, 0.122), (0.139, 0.386, 0.308), HAIR, (0, 0, d * 0.09))
        if not male:
            face.ball((d * 0.836, -0.249, 0.132), 0.066, GOLD, material=3)
    for i in range(5):
        face.ball(
            (-0.38 + 0.12 * i, 0.748 + 0.048 * i, 0.414 - 0.077 * i),
            (0.487, 0.201, 0.313),
            ("34222b", "38232a", "3e2429", "36202a", "291d26")[i],
            (0, 0.05, 0.42),
        )
    face.ball((0.524, 0.673, 0.351), (0.361, 0.243, 0.32), HAIR, (0, 0, -0.72))
    if not male:
        face.ball((-0.589, 0.854, -0.39), (0.421, 0.417, 0.51), "342330")
        face.ball((-0.656, 0.706, -0.116), (0.247, 0.159, 0.24), "e93e62")
        face.ball((0, 0.329, 0.761), 0.039, "d32a3a")
    eyes(face, False, blink, beat, worried)
    face.ball((0, -0.156, 0.784), (0.13, 0.109, 0.125), "ee8d5d")
    if male:
        for d in (-1, 1):
            face.ball((d * 0.167, -0.246, 0.774), (0.201, 0.055, 0.063), HAIR, (0, d * 0.186, -d * 0.29))


def clothes(root, kind, beat, t, walk, still, point):
    buffalo = kind == "buffalo"
    animal = animals.ANIMALS.get(kind)
    skin = animal.fur if animal else SKIN
    coat = {"buffalo": "039ca0", "guide": "f2c37d", "explorer": "fa7c29"}.get(kind, animals.costume(kind))
    root.ball((0, -0.944, 0), (0.344, 0.57, 0.331), skin)
    root.ball((0, -1.725, 0), (0.689, 0.76, 0.422), coat, power=0.83, material=12)
    root.ball((0, -2.156, 0), (0.61, 0.098, 0.446), "573454" if buffalo else "243054", power=0.56)
    if buffalo:
        root.ball((0, -2.60, 0), (0.80, 0.571, 0.509), coat, power=0.73, material=12)
        root.ball((0, -2.93, 0), (0.805, 0.162, 0.509), "087178")
        root.ball((0, -2.997, 0), (0.779, 0.12, 0.5), GOLD)
        root.ball((0.097, -1.637, 0.361), (0.19, 0.833, 0.125), "e73652", (0, 0, -0.691), 0.65, 10)
        for d in (-1, 1):
            root.ball((d * 0.41, -2.60, 0.404), (0.03, 0.235, 0.035), "32b7ab", (0, 0.08, -0.195 * d))
        for k in range(-8, 9):
            a = k * 0.14
            root.ball((0.55 * sin(a), -1.015 - 0.334 * cos(a), 0.46 * cos(a)), 0.046, GOLD, material=3)
        root.ball((0, -1.425, 0.48), (0.102, 0.119, 0.054), GOLD, material=3)
        root.ball((0, -1.425, 0.517), (0.06, 0.074, 0.032), "ae1455", material=3)
    elif animal and kind in (
        "panda",
        "bear",
        "koala",
        "rabbit",
        "squirrel",
        "beaver",
        "kitten",
        "cat",
        "puppy",
        "lion",
        "fox",
    ):
        # Dungarees with brass buttons, shoulder straps and a contrast patch.
        denim = "234d83" if kind in ("panda", "bear", "koala", "lion", "fox") else "b3385b"
        root.ball((0, -2.148, 0), (0.675, 0.356, 0.458), denim, power=0.77)
        root.ball((0, -1.85, 0.333), (0.433, 0.45, 0.168), denim, power=0.51)
        for d in (-1, 1):
            root.link((0.43 * d, -1.157, 0.193), (0.347 * d, -1.62, 0.474), 0.086, denim)
            root.ball((0.347 * d, -1.596, 0.539), (0.061, 0.064, 0.027), GOLD, material=3)
        root.ball(
            (0, -1.933, 0.478), (0.224, 0.156, 0.053), "396d99" if denim == "234d83" else "e76a78", power=0.49
        )
        root.ball((0, -1.895, 0.539), (0.062, 0.052, 0.021), "ffeecc")
    elif animal and animal.group in ("Jungle", "Safari", "Woodland"):
        root.ball((0, -1.675, 0.333), (0.375, 0.528, 0.115), "ffe8bc")
        root.ball((0, -1.082, 0.021), (0.55, 0.158, 0.469), "cb2841", material=12)
        root.ball((-0.249, -1.326, 0.396), (0.125, 0.354, 0.087), "de3d42", (0, 0, -0.394))
        root.ball((-0.399, -1.106, 0.368), 0.129, "ae1a3f")
        for y in (-1.54, -1.803, -2.036):
            root.ball((0, y, 0.437), (0.046, 0.049, 0.033), "8d4737")
    else:
        root.ball((0, -1.25, 0), (0.538, 0.17, 0.35), "9e4142" if kind == "guide" else "f69a33")
        for d in (-1, 1):
            root.ball(
                (0.298 * d, -1.183, 0.102),
                (0.395, 0.206, 0.32),
                "94313b" if kind == "guide" else "f69a33",
                (0, 0, d * 0.32),
            )
            root.ball((0.11 * d, -1.531, 0.419), (0.021, 0.203, 0.018), "ffedca")
            root.ball((0.11 * d, -1.715, 0.428), 0.036, "feeff2")
        root.ball(
            (0, -1.886, 0.386), (0.35, 0.149, 0.075), "bc4f2b" if kind == "explorer" else "855536", power=0.52
        )
    for d in (-1, 1):
        stride = d * sin(t * 6.6) * walk
        shoe = (0.292 * d, -3.451 + 0.17 * max(0, d * cos(t * 6.6)) * walk, 0.379 * stride)
        knee = (0.307 * d, -2.884 + 0.093 * abs(stride), 0.147 + 0.21 * stride)
        root.link((d * 0.24, -2.22, 0), knee, 0.211, "273451")
        root.link(knee, shoe, 0.181, "2d385b")
        root.ball(shoe, (0.229, 0.165, 0.353), "853c38" if buffalo else "843224", power=0.66)
        root.ball((shoe[0], shoe[1] - 0.117, shoe[2]), (0.24, 0.065, 0.36), "ffe3ad", power=0.54)
        shoulder = (d * 0.495, -1.36, 0.009)
        # Forward kinematics, with fixed upper and forearm lengths.
        lift = (
            0
            if still or walk
            else (0.34 + 0.23 * sin(t * 2.8 + d) + 0.39 * beat + (0.59 if d == 1 and point else 0))
        )
        elbow = (d * (0.705 + lift * 0.086), -1.902 + 0.103 * lift, -0.156 * stride + 0.064)
        direction = unit(np.array([d * (0.075 + 0.41 * lift), -0.96 + 1.59 * lift, 0.5 - 0.43 * stride]))
        hand = elbow + 0.583 * direction
        root.link(shoulder, elbow, 0.168, skin)
        root.link(shoulder, np.add(shoulder, elbow) / 2, 0.213, coat)
        root.ball(shoulder, 0.224, coat)
        root.ball(elbow, 0.163, skin)
        root.link(elbow, hand, 0.137, skin)
        if buffalo:
            for k in (0.68, 0.78):
                root.link(elbow + direction * 0.58 * k, elbow + direction * 0.58 * (k + 0.04), 0.147, GOLD, 3)
        if animal and not buffalo:
            root.link(elbow + 0.415 * direction, elbow + 0.474 * direction, 0.146, coat)
        palm = root.joint(hand, (0, 0, -d * (2.52 - 1.87 * lift)))
        palm.ball((0, 0.043, 0), (0.158, 0.18, 0.119), skin)
        for k in (-1, 0, 1):
            length = 0.15 if k else 0.183
            if d == 1 and point and k < 0:
                length += 0.107
            palm.ball(
                (k * 0.088, 0.128 + length * 0.37, 0), (0.057, length * 0.8, 0.078), skin, (0, 0, -0.12 * k)
            )
        palm.ball((-0.135 * d, 0.075, 0.062), (0.065, 0.122, 0.068), skin, (0, 0, d * 0.584))


def robot(bot, t, beat, loud):
    bot.ball((0, 0, 0), (0.61, 0.488, 0.442), "ffe8c7", power=0.55, material=3)
    bot.ball((0, 0, 0.256), (0.527, 0.398, 0.26), "121937", power=0.56, material=4)
    for d in (-1, 1):
        bot.ball((d * 0.59, 0, 0), (0.123, 0.24, 0.231), "f95a24", power=0.74, material=3)
        bot.ball((d * 0.686, 0, 0), (0.054, 0.146, 0.126), GOLD, material=3)
        bot.link(
            (d * 0.332, -0.589, 0),
            (d * 0.603, -0.599 + 0.18 * sin(t * 5 + d) + 0.14 * beat, 0.14),
            0.09,
            "fa6e21",
        )
        bot.ball((d * 0.624, -0.599 + 0.18 * sin(t * 5 + d) + 0.14 * beat, 0.14), 0.117, "fff6e8")
    bot.ball((0, -0.67, 0), (0.386, 0.288, 0.319), "fa702d", power=0.73)
    bot.ball((0, -0.729, 0.298), (0.165, 0.087, 0.035), "54ffed", material=6)
    bot.link((0, 0.404, 0), (0.088, 0.639, 0), 0.032, "643345")
    bot.ball((0.088, 0.664, 0), 0.094 + 0.028 * loud, "ffb642", material=6)
    bot.ball((0, -0.98, 0), (0.195, 0.128 + 0.178 * loud, 0.22), "6ee2fb", material=6)


def perform(stage, world, scene, style, t, clock, beat, loud, speaker, hero, index):
    text = scene["text"].lower()
    action = scene.get("action", "auto")
    walk = action == "walk" or (
        action == "auto" and any(x in text for x in ("walk", "went", "चल", "गया", "गई"))
    )
    still = action == "still"
    point = any(w in text for w in ("look", "देख", "वहाँ", "there", "जलाओ", "point"))
    dance = any(w in text for w in ("नाच", "dance", "खुशी"))
    worried = float("?" in text or "डर" in text)
    lead = speaker == "robot"
    portrait = stage.aspect < 0.8
    show_bot = lead or hero == "robot" or any(w in text for w in ("robot", "bot", "रोबोट", "बत्ती", "नाच"))
    partner = not show_bot and (hero == "buffalo" and scene["theme"] in ("city", "village"))
    companion = scene.get("companion", "auto")
    if lead and companion not in ("auto", "solo", "robot"):
        hero = companion
    if companion != "auto" and not lead:
        show_bot = companion == "robot"
        partner = companion not in ("robot", "solo")
    pair = (show_bot or partner) and companion != "solo"
    wide = walk or scene.get("shot") == "wide"
    if scene.get("shot") == "pair" and companion != "solo":
        pair = True
        if not show_bot:
            partner = True
    span = 6.22 if wide else (4.64 if pair else 4.38) if portrait else 3.88
    if scene.get("shot") == "close" and not walk:
        span = 3.28 if not portrait else 3.95
        pair = show_bot = partner = False
    if hero in animals.ANIMALS and not lead:
        if animals.ANIMALS[hero].ear == "tall" or hero == "peacock":
            span = max(span, 4.56)
    span += 0.126 * cos(t * 1.35 + index)
    anchor = -1.075 if wide else -0.37 if scene.get("shot") == "close" else -0.38 if portrait else -0.391
    cam = stage.project((0, anchor, 0), span, 0.485 * sin(0.61 * clock))
    weight = 0 if still else 1
    head_y = 0.036 * sin(clock * 2.45) + weight * (0.054 * beat + 0.091 * walk * abs(sin(t * 6.6)))
    turn = weight * (0.069 * sin(2.2 * clock) + 0.12 * sin(clock * 1.04))
    glance = (0.5 + 0.5 * sin(2.92 * t - 2)) * pair
    hero_x = (-0.322 if portrait else -0.77) if pair else 0
    if lead:
        hero_x = -0.859 if portrait else -1.39
    if walk:
        hero_x += 0.15 * sin(t * 1.7)
    if scene.get("shot") == "close" and not walk:
        hero_x = 0.04 * sin(clock)
    blink = max(0, 1 - abs((clock + 0.42) % 2.93 - 1.61) / 0.117)
    stage.glass["gaze"] = (0.106 * glance - 0.21 * turn, -0.015 - 0.101 * glance)

    def actor(kind, root, watching):
        face = root.joint(
            (0, 0, 0),
            (
                0.007 + 0.104 * beat + 0.06 * sin(3.11 * clock),
                -0.48 if watching else turn + 0.38 * glance,
                0.07 * sin(clock * 2.46) + 0.048 * worried,
            ),
        )
        # The listener has an independent blink cycle and softer reactions.
        blink_now = max(0, 1 - abs((clock + 0.98) % 3.49 - 1.83) / 0.125) if watching else blink
        start = len(world.items)
        if kind in ("cup","kettle"):
            enamel = "eeb65e" if kind == "cup" else "47a799"
            face.ball((0,-.14,0),(.78,.84,.70),enamel,power=.70)
            face.ball((0,.58,0),(.76,.08,.65),"ffdda1")
            if kind == "cup":
                face.ball((0,.61,0),(.65,.06,.55),"61392c")
            else:
                face.ball((0,.64,0),(.68,.17,.57),enamel)
                face.ball((0,.84,0),.12,"553d38")
                face.link((-.51,-.21,0),(-1.12,.32,0),.18,enamel)
            for i in range(12):
                a,b=(i*pi/12,(i+1)*pi/12)
                face.link((.65+.51*sin(a),.39*cos(a),0),(.65+.51*sin(b),.39*cos(b),0),.093,enamel)
            eyes(face,False,blink_now,beat,worried)
            face.ball((0,-.38,.65),(.37,.22,.13),enamel,material=14 if watching else 13)
            for side in (-1,1):
                root.link((side*.42,-.89,0),(side*.46,-1.26,0),.076,"684c45")
                root.ball((side*.46,-1.32,.10),(.18,.10,.25),"684c45")
            return
        if kind == "buffalo":
            buffalo_head(face, blink_now, beat, 1 if watching else worried)
        elif kind in animals.ANIMALS:
            animals.head(face, kind, blink_now, beat, 1 if watching else worried, clock, eyes)
        else:
            human_head(face, blink_now, beat, 1 if watching else worried, kind == "guide", watching)
        if watching:
            # Passive animal muzzles retain a smile, including Tara's shader.
            for i in range(start, len(world.items)):
                if world.items[i][-1] in (7, 13):
                    world.items[i] = (*world.items[i][:-1], 14)
        if kind not in animals.ANIMALS or kind == "buffalo" or animals.body(root, kind, clock, beat):
            clothes(
                root,
                kind,
                0.28 * beat if watching else beat,
                clock + 0.72 if watching else clock,
                walk,
                still,
                point and not watching,
            )

    if not lead or pair:
        who = hero if hero != "robot" else "explorer"
        actor(
            who,
            world.joint(
                (hero_x, head_y, -0.8 if lead else 0),
                (0, 0.058 * pair, 0.018 * sin(clock * 2.8)),
                0.72 if lead else 0.92 if portrait and pair else 1.0,
            ),
            lead,
        )
    if partner:
        other = (
            companion
            if companion not in ("auto", "solo", "robot")
            else ("explorer" if hero == "guide" else "guide")
        )
        actor(
            other, world.joint((0.823 if portrait else 1.43, -0.866, -1.26), (0, -0.17, 0.056), 0.694), True
        )
    if show_bot or lead:
        cue = scene.get("_cue", 0.0)
        if not lead:
            stage.glass["pulse"] = 0.12 * loud
        response = max(0.0, min(1.0, (t - cue) * 4.0))
        if "बत्ती" in text or "light" in text:
            stage.glass["pulse"] = min(1.0, loud * 0.2 + response)
        elif dance:
            stage.glass["pulse"] = min(1.0, 0.62 + loud * 0.38)
        x = (0.288 if portrait else 0.45) if lead and pair else 0 if lead else (0.642 if portrait else 1.037)
        y = (0.05 if lead else -0.859) + 0.088 * sin(clock * 3.32) + 0.095 * beat
        if dance:
            y += 0.254 * sin((t - cue) * 7.14) * response
            x += 0.09 * cos((t - cue) * 7.14) * response
        if "बत्ती" in text or "light" in text:
            for k in range(7):
                a = k * 2 * pi / 7 + clock
                r = 0.16 + 0.062 * sin(10 * clock + k)
                if response > 0.01:
                    world.ball(
                        (x + r * cos(a), y + 0.47 + r * sin(a), 0.78),
                        (0.009 * response, 0.031 * response, 0.009 * response),
                        "ffff99",
                        (0, 0, a - pi / 2),
                        material=5,
                    )
        bot = world.joint(
            (x, y, 0.69),
            (
                0.074 * sin(clock * 2) + 0.083 * beat,
                -0.34 + 0.175 * cos(clock * 2),
                (0.12 + 0.39 * response if dance else 0.104) * sin(clock * 5.32),
            ),
            1.19 if lead else 0.652,
        )
        robot(bot, clock, beat, loud)
    if wide:
        world.ball((0, -3.696, 0), (4.8, 0.068, 2.7), "c2976c" if scene["theme"] == "city" else "6a9f61")
        world.ball((hero_x, -3.651, 0), (1.08, 0.045, 0.546), "475653")
        if partner:
            world.ball((0.823 if portrait else 1.43, -3.617, -1.26), (0.84, 0.052, 0.382), "475653")
    for k in range(26):
        angle = clock * 0.49 + k * 4.21
        pos = (2.42 * sin(angle), ((k * 1.37 + 0.13 * clock) % 5.69) - 3.88, -0.96 + cos(angle))
        if "rain" in text or "बारिश" in text:
            world.ball(
                (pos[0], (k * 1.35 - 4.1 * t) % 6 - 4, -0.51),
                (0.006, 0.084, 0.006),
                "b8d9f9",
                (0.0, 0, -0.25),
            )
        elif style == "night" or dance or "magic" in text or "जादू" in text:
            world.ball(pos, 0.014 + 0.006 * sin(clock * 3 + k), "ffe897", material=5)
    return cam
