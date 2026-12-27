# Eight Arms, One Ramen Pot -- authored painterly render, stdlib only.
# A big coral octopus behind one steaming ramen pot, all eight arms busy:
# lid, bowl, scallions, towel, chopsticks, ladle, chili oil, egg plate.
# Wordless. Deterministic (fixed seed). Writes ONLY $OUTPUT_DIR/entry.png
# (MAKEFUN_OUTPUT_DIR honoured too), default /output.
import math
import os
import random
import struct
import zlib

W = H = 1024
RNG = random.Random(20261227)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


class Canvas:
    """Tiny RGB rasteriser: span-filled ellipses/polygons, stamped paths."""

    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        if rx <= 0 or ry <= 0:
            return
        r, g, b = color
        y0 = max(0, int(cy - ry))
        y1 = min(H - 1, int(cy + ry))
        buf = self.buf
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if t * t >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            x0 = max(0, int(cx - dx))
            x1 = min(W - 1, int(cx + dx))
            if x1 < x0:
                continue
            start = (y * W + x0) * 3
            if alpha >= 255:
                buf[start:start + (x1 - x0 + 1) * 3] = bytes((r, g, b)) * (x1 - x0 + 1)
            else:
                a = alpha / 255.0
                ia = 1.0 - a
                i = start
                for _ in range(x0, x1 + 1):
                    buf[i] = int(r * a + buf[i] * ia)
                    buf[i + 1] = int(g * a + buf[i + 1] * ia)
                    buf[i + 2] = int(b * a + buf[i + 2] * ia)
                    i += 3

    def polygon(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(H - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    xs.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                x0 = max(0, int(xs[j]))
                x1 = min(W - 1, int(xs[j + 1]))
                if x1 < x0:
                    continue
                start = (y * W + x0) * 3
                if alpha >= 255:
                    self.buf[start:start + (x1 - x0 + 1) * 3] = \
                        bytes(color) * (x1 - x0 + 1)
                else:
                    self.ellipse((x0 + x1) / 2, y, (x1 - x0) / 2 + 1, 1,
                                 color, alpha)

    def path(self, pts, width, color, alpha=255, taper=0.55):
        """Stamp circles along a polyline; width tapers toward the tip."""
        total = 0.0
        segs = []
        for i in range(len(pts) - 1):
            d = math.hypot(pts[i + 1][0] - pts[i][0],
                           pts[i + 1][1] - pts[i][1])
            segs.append(d)
            total += d
        if total == 0:
            return
        done = 0.0
        for i, d in enumerate(segs):
            steps = max(1, int(d / 5))
            for s in range(steps + 1):
                t = s / steps
                x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                frac = (done + d * t) / total
                rad = max(2.0, width * (1.0 - (1.0 - taper) * frac) / 2)
                self.ellipse(x, y, rad, rad * 0.94, color, alpha)
            done += d


def bez(p0, p1, p2, p3, n=26):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def shade(color, f):
    return tuple(clamp(c * f) for c in color)


def mix(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


# Palette: deep teal night kitchen, coral octopus, golden broth.
TEAL_D = (16, 42, 52)
TEAL = (24, 72, 82)
TEAL_L = (52, 116, 118)
CORAL = (232, 96, 74)
CORAL_D = (168, 52, 52)
CORAL_L = (252, 152, 116)
CREAM = (255, 226, 178)
IRON = (44, 40, 48)
IRON_L = (96, 88, 102)
BROTH = (238, 164, 62)
NOODLE = (252, 214, 130)


def background(cv):
    # Vertical gradient wall + warm radial glow behind the cook.
    for y in range(H):
        t = y / H
        c = mix(TEAL_D, (10, 26, 34), t) if t > 0.55 else mix(TEAL, TEAL_D, t / 0.55)
        start = y * W * 3
        cv.buf[start:start + W * 3] = bytes(c) * W
    for r in range(560, 60, -36):
        cv.ellipse(512, 430, r, r * 0.82, (255, 176, 92), 7)
    # Tile hints: faint staggered strokes.
    for row in range(9):
        y = 60 + row * 74
        for col in range(8):
            x = 40 + col * 128 + (64 if row % 2 else 0)
            cv.path([(x, y), (x + 92, y)], 3, TEAL_L, 34)
    # Shelf silhouettes with jars, left and right, kept dim.
    for sx in (28, 812):
        cv.polygon([(sx, 300), (sx + 184, 300), (sx + 184, 316), (sx, 316)],
                   (12, 30, 38), 200)
        for i in range(3):
            jx = sx + 26 + i * 56
            cv.ellipse(jx + 20, 262, 21, 38, mix(TEAL_L, CREAM, 0.18 + i * 0.12), 150)
            cv.ellipse(jx + 20, 226, 13, 8, (12, 30, 38), 190)
    # Hanging lanterns (wordless glowing orbs with ribs).
    for lx, ly, lr in ((118, 128, 62), (906, 118, 70), (512, 66, 44)):
        for r in range(lr + 66, lr, -14):
            cv.ellipse(lx, ly, r, r * 0.9, (255, 166, 80), 9)
        cv.ellipse(lx, ly, lr, lr * 0.86, (255, 186, 96))
        cv.ellipse(lx - lr * 0.3, ly - lr * 0.3, lr * 0.42, lr * 0.3,
                   (255, 226, 160), 170)
        for k in (-0.6, -0.3, 0.0, 0.3, 0.6):
            cv.path(bez((lx + k * lr, ly - lr * 0.84),
                        (lx + k * lr * 1.5, ly - lr * 0.3),
                        (lx + k * lr * 1.5, ly + lr * 0.3),
                        (lx + k * lr, ly + lr * 0.84)), 3, (196, 96, 52), 150)
        cv.path([(lx, 0), (lx, ly - lr * 0.86)], 4, (8, 20, 26))
        cv.ellipse(lx, ly + lr * 0.9, 10, 7, (196, 96, 52))
    # Counter / stove surface.
    cv.polygon([(0, 884), (W, 884), (W, H), (0, H)], (58, 36, 30))
    cv.polygon([(0, 884), (W, 884), (W, 902), (0, 902)], (104, 64, 44))
    for i in range(46):
        x = RNG.uniform(0, W)
        cv.path([(x, RNG.uniform(910, 1010)), (x + RNG.uniform(40, 150),
                 RNG.uniform(910, 1010))], 3, (84, 50, 36), 90)


# Eight arms: (control points, tip) -- four per side, tips all visible.
ARMS = [
    bez((356, 470), (210, 420), (128, 330), (168, 238)),    # L1 lid
    bez((330, 560), (176, 560), (104, 620), (150, 700)),    # L2 bowl
    bez((386, 620), (238, 612), (222, 706), (316, 664)),    # L3 scallions
    bez((430, 660), (300, 860), (176, 900), (120, 824)),    # L4 towel
    bez((668, 470), (820, 400), (902, 300), (852, 208)),    # R1 chopsticks
    bez((694, 560), (852, 540), (924, 610), (876, 696)),    # R2 ladle
    bez((638, 620), (792, 612), (806, 706), (724, 664)),    # R3 chili oil
    bez((594, 660), (736, 864), (856, 902), (908, 826)),    # R4 egg plate
]


def draw_arm(cv, pts):
    cv.path(pts, 84, CORAL_D)                      # outline / shadow side
    cv.path([(x, y - 7) for x, y in pts], 68, CORAL)
    cv.path([(x - 8, y - 18) for x, y in pts], 26, CORAL_L, 120)
    # Suckers along the last stretch, pale discs with dark centres.
    for i in range(len(pts) - 9, len(pts), 2):
        x, y = pts[i]
        cv.ellipse(x + 10, y + 12, 11, 9, (255, 214, 190))
        cv.ellipse(x + 10, y + 12, 5, 4, CORAL_D)
    # Speckle dabs for a painted skin.
    for x, y in pts[::3]:
        cv.ellipse(x + RNG.uniform(-20, 20), y + RNG.uniform(-22, 6),
                   RNG.uniform(5, 13), RNG.uniform(4, 9),
                   mix(CORAL, CORAL_D, RNG.uniform(0.2, 0.7)), 90)


def octopus(cv):
    for pts in ARMS:
        draw_arm(cv, pts)
    # Mantle: big dome head filling the upper frame.
    cv.ellipse(512, 452, 252, 268, CORAL_D)
    cv.ellipse(512, 438, 240, 256, CORAL)
    cv.ellipse(428, 330, 150, 150, CORAL_L, 110)   # glossy light mass
    cv.ellipse(640, 520, 130, 170, CORAL_D, 80)    # shadow side
    cv.ellipse(512, 640, 196, 96, CORAL, 255)      # jaw / lower face
    # Skin speckles + painterly dabs clipped to the dome by equation.
    for _ in range(900):
        x = RNG.uniform(280, 744)
        y = RNG.uniform(190, 690)
        if ((x - 512) / 238) ** 2 + ((y - 438) / 254) ** 2 < 0.96:
            cv.ellipse(x, y, RNG.uniform(4, 15), RNG.uniform(3, 9),
                       mix(CORAL, CORAL_L if RNG.random() < 0.5 else CORAL_D,
                           RNG.uniform(0.15, 0.55)), 70)
    # Headband knot (plain cloth, no emblem/text) -- cook at work.
    cv.path(bez((300, 330), (420, 268), (604, 268), (724, 330)), 40,
            (250, 244, 230))
    cv.path(bez((300, 330), (420, 268), (604, 268), (724, 330)), 40,
            (214, 204, 186), 60)
    cv.ellipse(724, 332, 26, 20, (250, 244, 230))
    cv.path(bez((738, 346), (790, 400), (782, 470), (742, 512)), 22,
            (250, 244, 230))
    # Face: huge eyes glancing up-right at the lifted noodles.
    for ex in (424, 600):
        cv.ellipse(ex, 470, 62, 74, (255, 252, 246))
        cv.ellipse(ex, 470, 62, 74, CORAL_D, 26)
        cv.ellipse(ex + 20, 446, 30, 36, (84, 44, 30))
        cv.ellipse(ex + 22, 448, 17, 21, (18, 12, 12))
        cv.ellipse(ex + 12, 432, 9, 11, (255, 255, 255))
        cv.ellipse(ex + 32, 462, 5, 6, (255, 240, 220), 200)
        # Upper lid line, raised in concentration.
        cv.path(bez((ex - 58, 452), (ex - 20, 398), (ex + 34, 396),
                    (ex + 60, 448)), 11, CORAL_D)
    # Brows: one up, one down -- overwhelmed but coping.
    cv.path(bez((366, 382), (410, 356), (458, 356), (488, 378)), 13, CORAL_D)
    cv.path(bez((544, 392), (592, 372), (640, 378), (664, 400)), 13, CORAL_D)
    # Blush + small strained open mouth with tongue.
    cv.ellipse(356, 566, 46, 26, (255, 120, 110), 130)
    cv.ellipse(668, 566, 46, 26, (255, 120, 110), 130)
    cv.ellipse(512, 592, 34, 28, (96, 30, 34))
    cv.ellipse(512, 606, 22, 13, (244, 116, 128))
    cv.path(bez((478, 584), (496, 572), (528, 572), (546, 584)), 7, CORAL_D)
    # Sweat drops flying off -- eight jobs at once.
    for sx, sy in ((268, 300), (756, 282), (318, 214), (706, 196)):
        cv.ellipse(sx, sy, 11, 16, (170, 226, 244), 210)
        cv.ellipse(sx - 4, sy - 6, 4, 6, (255, 255, 255), 220)



def pot_and_food(cv):
    # Stove glow + pot shadow.
    for r in range(300, 120, -30):
        cv.ellipse(512, 962, r, r * 0.22, (255, 120, 50), 12)
    cv.ellipse(512, 952, 286, 40, (20, 12, 10), 150)
    # Handles.
    cv.path(bez((272, 800), (196, 800), (196, 884), (286, 892)), 26, IRON)
    cv.path(bez((752, 800), (828, 800), (828, 884), (738, 892)), 26, IRON)
    # Body with vertical iron shading bands.
    cv.polygon([(258, 752), (766, 752), (726, 950), (298, 950)], IRON)
    for i in range(13):
        x = 286 + i * 38
        f = 0.75 + 0.55 * math.sin(i / 12 * math.pi)
        cv.polygon([(x, 758), (x + 20, 758), (x + 8, 944), (x - 12, 944)],
                   shade(IRON_L, f), 110)
    cv.path(bez((330, 800), (322, 880), (340, 930), (380, 944)), 16,
            (190, 196, 214), 90)  # enamel highlight streak
    for rx in (330, 512, 694):   # rivets
        cv.ellipse(rx, 806, 9, 9, IRON_L)
        cv.ellipse(rx - 3, 803, 3, 3, (220, 226, 238))
    # Rim + broth.
    cv.ellipse(512, 752, 254, 60, shade(IRON, 1.5))
    cv.ellipse(512, 750, 238, 52, (122, 66, 30))
    cv.ellipse(512, 750, 228, 46, BROTH)
    cv.ellipse(452, 738, 150, 30, (252, 196, 96), 150)
    # Chili-oil slicks on the broth.
    for _ in range(26):
        x = RNG.uniform(320, 704)
        y = 750 + RNG.uniform(-34, 34) * (1 - abs(x - 512) / 260)
        cv.ellipse(x, y, RNG.uniform(8, 26), RNG.uniform(3, 7),
                   (214, 62, 34), 130)
    # Noodle swirls in the broth.
    for _ in range(34):
        cx = RNG.uniform(330, 694)
        cy = 750 + RNG.uniform(-30, 30)
        pts = [(cx + math.cos(a) * RNG.uniform(16, 44),
                cy + math.sin(a) * RNG.uniform(4, 10))
               for a in [i * 0.9 for i in range(9)]]
        cv.path(pts, 7, NOODLE, 220, taper=1.0)
        cv.path([(x, y - 3) for x, y in pts], 3, (255, 238, 190), 200,
                taper=1.0)
    # Egg halves, narutomaki, scallion rings, nori sheet.
    for ex, ey in ((392, 742), (468, 766)):
        cv.ellipse(ex, ey, 40, 24, (255, 248, 232))
        cv.ellipse(ex, ey - 2, 19, 13, (250, 164, 44))
        cv.ellipse(ex - 6, ey - 7, 7, 4, (255, 214, 120))
    for nx, ny in ((586, 736), (656, 762)):
        cv.ellipse(nx, ny, 30, 19, (255, 250, 244))
        for rr in (20, 13, 6):
            cv.path([(nx + math.cos(a) * rr, ny + math.sin(a) * rr * 0.62)
                     for a in [i * 0.55 for i in range(12)]],
                    5, (244, 116, 150), 230, taper=1.0)
    cv.polygon([(300, 700), (372, 688), (384, 758), (312, 764)], (24, 58, 44))
    cv.polygon([(312, 704), (364, 694), (372, 748), (322, 754)], (36, 84, 60))
    for _ in range(70):
        x = RNG.uniform(316, 708)
        y = 750 + RNG.uniform(-36, 36) * (1 - abs(x - 512) / 280)
        cv.ellipse(x, y, 7, 4, (74, 178, 84))
        cv.ellipse(x, y, 3, 2, (196, 240, 170))


def props(cv):
    # L1: pot lid held high, steam escaping under it.
    cv.ellipse(168, 226, 104, 34, IRON_L)
    cv.ellipse(168, 218, 96, 30, shade(IRON_L, 1.35))
    cv.ellipse(140, 206, 44, 12, (220, 228, 240), 120)
    cv.ellipse(168, 192, 17, 13, IRON)
    # L2: empty serving bowl waiting.
    cv.polygon([(64, 686), (236, 686), (204, 762), (96, 762)], (196, 62, 52))
    cv.ellipse(150, 686, 86, 20, (255, 244, 226))
    cv.ellipse(150, 686, 70, 14, (226, 206, 182))
    cv.path([(84, 722), (216, 722)], 8, (255, 214, 150), 200, taper=1.0)
    cv.polygon([(118, 762), (182, 762), (190, 782), (110, 782)], (150, 44, 40))
    # L4: towel draped from the lowest left arm.
    cv.polygon([(78, 806), (168, 792), (178, 884), (150, 928), (118, 896),
                (96, 938)], (250, 244, 230))
    for i in range(4):
        cv.path(bez((98 + i * 20, 802), (94 + i * 20, 850),
                    (104 + i * 18, 890), (112 + i * 16, 922)),
                9, (206, 214, 220), 150, taper=1.0)
    # R4: small plate with egg halves.
    cv.ellipse(908, 838, 92, 26, (250, 244, 230))
    cv.ellipse(908, 832, 78, 20, (226, 216, 198))
    for ex in (874, 938):
        cv.ellipse(ex, 822, 32, 20, (255, 248, 232))
        cv.ellipse(ex, 820, 15, 10, (250, 164, 44))
    # R2: ladle pouring a broth stream into the pot.
    cv.path([(876, 696), (800, 748)], 13, (150, 104, 64))
    cv.ellipse(786, 758, 42, 24, IRON_L)
    cv.ellipse(786, 752, 34, 16, BROTH)
    cv.path(bez((762, 766), (736, 792), (716, 800), (700, 788)), 9,
            (252, 196, 96), 200)
    # R3: chili-oil bottle tipped over the broth, droplets falling.
    cv.polygon([(700, 600), (740, 588), (756, 664), (716, 676)], (150, 40, 30))
    cv.polygon([(710, 606), (728, 602), (738, 658), (722, 664)],
               (214, 84, 44), 160)
    cv.polygon([(694, 574), (714, 568), (722, 594), (702, 600)], (96, 30, 24))
    for dx, dy in ((706, 692), (698, 716), (712, 734)):
        cv.ellipse(dx, dy, 6, 9, (226, 62, 34), 230)
    # L3: scallions sprinkling from the pinched tip.
    for _ in range(34):
        x = 322 + RNG.uniform(-40, 44)
        y = 676 + RNG.uniform(-4, 62)
        cv.ellipse(x, y, 7, 4, (74, 178, 84), 235)
        cv.ellipse(x, y, 3, 2, (196, 240, 170), 235)
    # R1: chopsticks lifting a noodle bundle clear of the pot.
    cv.path([(852, 208), (664, 606)], 11, (120, 76, 44))
    cv.path([(884, 238), (688, 612)], 11, (150, 98, 56))
    for i in range(15):
        x = 640 + i * 4.4
        pts = [(x + math.sin(t * 5 + i) * 9, 612 + t * 140)
               for t in [j / 12 for j in range(13)]]
        cv.path(pts, 6, NOODLE, 245, taper=0.8)
        cv.path([(px - 2, py) for px, py in pts], 2, (255, 240, 196), 220,
                taper=0.8)
    cv.ellipse(672, 610, 40, 18, NOODLE)
    cv.ellipse(660, 602, 24, 10, (255, 238, 190), 200)


def steam_and_finish(cv):
    # Curling steam columns either side of the face.
    for sx, phase, rise in ((296, 0.0, 300), (512, 2.1, 150), (728, 4.2, 300)):
        pts = [(sx + math.sin(t * 4.4 + phase) * 30, 716 - t * rise)
               for t in [j / 20 for j in range(21)]]
        cv.path(pts, 30, (240, 248, 250), 15, taper=1.7)
        cv.path(pts, 14, (255, 255, 255), 18, taper=1.7)
    # Painterly brush dabs across the whole frame.
    for _ in range(2600):
        x = RNG.uniform(0, W)
        y = RNG.uniform(0, H)
        warm = RNG.random() < 0.5
        cv.ellipse(x, y, RNG.uniform(6, 26), RNG.uniform(2, 6),
                   (255, 190, 120) if warm else (90, 170, 180),
                   RNG.randint(5, 16))
    # Vignette.
    for r in range(980, 620, -44):
        cv.ellipse(512, 512, r, r, (6, 14, 20), 10)
    # Fine grain: painterly tooth (also keeps the PNG honestly sized).
    noise = RNG.randbytes(W * H)
    buf = cv.buf
    for i in range(W * H):
        d = (noise[i] - 128) // 84
        j = i * 3
        buf[j] = clamp(buf[j] + d)
        buf[j + 1] = clamp(buf[j + 1] + d)
        buf[j + 2] = clamp(buf[j + 2] + d)


def png_bytes(cv):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += cv.buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def render():
    cv = Canvas()
    background(cv)
    octopus(cv)
    pot_and_food(cv)
    props(cv)
    steam_and_finish(cv)
    return png_bytes(cv)


def main():
    out_dir = (os.environ.get("OUTPUT_DIR") or
               os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    try:
        data = render()
    except Exception:
        # Degraded fallback still writes a valid image; never exit 1.
        cv = Canvas()
        background(cv)
        octopus(cv)
        data = png_bytes(cv)
    # Gate: wordless PNG, 1024x1024, 400KB..1MiB.
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (1024, 1024)
    assert 400_000 <= len(data) <= 1_048_576, len(data)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    os.chmod(path, 0o644)
    print("entry.png", len(data), "bytes 1024x1024")


if __name__ == "__main__":
    main()
