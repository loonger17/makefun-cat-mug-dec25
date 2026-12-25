import math
import os
import struct
import zlib


S = 3
W = H = 1024
SW = SH = W * S


class Canvas:
    def __init__(self):
        self.p = bytearray(SW * SH * 3)

    def dot(self, x, y, color):
        x, y = int(x), int(y)
        if 0 <= x < SW and 0 <= y < SH:
            i = (y * SW + x) * 3
            self.p[i:i + 3] = bytes(color)

    def ellipse(self, box, color):
        x0, y0, x1, y1 = (int(v * S) for v in box)
        rx, ry = max(1, (x1 - x0) // 2), max(1, (y1 - y0) // 2)
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        row = bytes(color)
        for y in range(max(0, cy - ry), min(SH, cy + ry + 1)):
            dy = (y - cy) / ry
            span = int(rx * math.sqrt(max(0, 1 - dy * dy)))
            a, b = max(0, cx - span), min(SW - 1, cx + span)
            if a <= b:
                start = (y * SW + a) * 3
                self.p[start:start + (b - a + 1) * 3] = row * (b - a + 1)

    def polygon(self, points, color):
        pts = [(int(x * S), int(y * S)) for x, y in points]
        lo, hi = max(0, min(y for x, y in pts)), min(SH - 1, max(y for x, y in pts))
        for y in range(lo, hi + 1):
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if y1 <= y < y2 or y2 <= y < y1:
                    xs.append(int(x1 + (y - y1) * (x2 - x1) / (y2 - y1)))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                a, b = max(0, a), min(SW - 1, b)
                if a <= b:
                    start = (y * SW + a) * 3
                    self.p[start:start + (b - a + 1) * 3] = bytes(color) * (b - a + 1)


def chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)


def save_png(path, c):
    # Box-filter 3x3 supersamples into RGB scanlines.
    raw = bytearray()
    src = c.p
    for y in range(H):
        raw.append(0)
        sy = y * S
        for x in range(W):
            sx = x * S
            sums = [0, 0, 0]
            for yy in range(S):
                base = ((sy + yy) * SW + sx) * 3
                for xx in range(S):
                    i = base + xx * 3
                    sums[0] += src[i]
                    sums[1] += src[i + 1]
                    sums[2] += src[i + 2]
            raw.extend(v // (S * S) for v in sums)
    data = (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)


def draw():
    c = Canvas()
    # Pale blue kitchen wall and tabletop, with a quiet horizon.
    c.polygon([(0, 0), (1024, 0), (1024, 650), (0, 650)], (208, 230, 239))
    c.polygon([(0, 650), (1024, 650), (1024, 1024), (0, 1024)], (164, 203, 218))
    c.ellipse((72, 678, 957, 812), (143, 179, 195))
    c.ellipse((86, 667, 943, 790), (185, 216, 226))

    # Tail curls around the feet; body and white bib.
    c.ellipse((169, 454, 494, 815), (24, 30, 39))
    c.ellipse((194, 482, 461, 790), (31, 37, 45))
    c.ellipse((230, 573, 420, 825), (239, 239, 231))
    c.ellipse((157, 744, 405, 845), (29, 35, 43))
    c.ellipse((182, 760, 363, 823), (176, 193, 198))
    c.ellipse((190, 756, 352, 804), (29, 35, 43))
    # Ears and face.
    c.polygon([(194, 265), (207, 142), (304, 239)], (27, 33, 41))
    c.polygon([(379, 237), (477, 145), (485, 280)], (27, 33, 41))
    c.polygon([(220, 222), (231, 174), (274, 226)], (190, 126, 134))
    c.polygon([(406, 226), (459, 177), (462, 241)], (190, 126, 134))
    c.ellipse((193, 195, 488, 486), (26, 32, 40))
    # White blaze and cheeks make the tuxedo markings read clearly.
    c.polygon([(328, 205), (359, 211), (370, 324), (349, 365), (326, 321)], (238, 238, 231))
    c.ellipse((227, 338, 347, 418), (238, 238, 231))
    c.ellipse((348, 337, 464, 417), (238, 238, 231))
    # Huge innocent eyes, deliberately glancing away to the upper right.
    c.ellipse((241, 272, 309, 347), (246, 246, 236))
    c.ellipse((371, 266, 442, 341), (246, 246, 236))
    c.ellipse((274, 287, 299, 332), (79, 151, 151))
    c.ellipse((403, 281, 429, 327), (79, 151, 151))
    c.ellipse((282, 290, 291, 306), (255, 255, 249))
    c.ellipse((411, 284, 420, 300), (255, 255, 249))
    c.polygon([(331, 358), (351, 358), (341, 370)], (203, 129, 140))
    c.ellipse((319, 372, 342, 389), (250, 249, 241))
    c.ellipse((342, 372, 365, 389), (250, 249, 241))
    # Dark, short whiskers stay readable against the white muzzle.
    for y, dy in [(365, -17), (380, 0), (394, 14)]:
        c.polygon([(245, y), (318, y + dy), (319, y + dy + 2), (245, y + 2)], (100, 112, 116))
        c.polygon([(365, y + dy), (447, y), (447, y + 2), (365, y + dy + 2)], (100, 112, 116))
    # Front legs and paws, one visibly damp with coffee.
    c.ellipse((219, 677, 292, 820), (238, 238, 231))
    c.ellipse((326, 674, 402, 819), (238, 238, 231))
    c.ellipse((204, 789, 300, 837), (245, 243, 233))
    c.ellipse((314, 788, 410, 837), (245, 243, 233))
    c.ellipse((370, 809, 398, 824), (123, 78, 53))
    c.ellipse((382, 804, 394, 815), (123, 78, 53))

    # The broad tabletop shadow disappears beneath the coffee.
    c.ellipse((687, 735, 936, 780), (131, 166, 182))
    # Glossy irregular coffee pool and little splash beads.
    c.ellipse((539, 744, 931, 907), (91, 57, 43))
    c.ellipse((554, 752, 915, 882), (105, 64, 45))
    c.ellipse((603, 763, 837, 803), (145, 94, 64))
    c.ellipse((582, 770, 729, 783), (192, 142, 99))
    for x, y, r in [(563, 738, 15), (601, 722, 9), (855, 736, 14), (897, 750, 8)]:
        c.ellipse((x-r, y-r, x+r, y+r), (110, 68, 47))
    # Coffee paw prints form a direct trail from spill to cat.
    for x, y, k in [(547, 781, 1.0), (493, 756, .88), (447, 723, .78), (404, 700, .68)]:
        c.ellipse((x-12*k, y-2*k, x+12*k, y+13*k), (119, 75, 51))
        for dx, dy in [(-10, -10), (0, -15), (10, -10)]:
            c.ellipse((x+(dx-3)*k, y+(dy-3)*k, x+(dx+3)*k, y+(dy+3)*k), (119, 75, 51))

    # Mug lies on its side on the table, with the mouth turned toward the spill.
    # Contact shadow follows the lower edge across the spill.
    c.polygon([(708, 758), (895, 747), (889, 756), (751, 776), (714, 767)], (69, 43, 37))
    # Tuck the handle roots behind the body, showing tabletop through the loop.
    c.ellipse((853, 665, 937, 746), (155, 42, 49))
    c.ellipse((873, 681, 920, 728), (164, 203, 218))
    c.polygon([(731, 643), (881, 648), (900, 751), (740, 771)], (194, 47, 54))
    c.polygon([(744, 651), (874, 656), (889, 740), (749, 756)], (222, 61, 65))
    # Side-facing opening and the remaining coffee inside.
    c.ellipse((683, 653, 758, 766), (123, 39, 45))
    c.ellipse((694, 664, 748, 754), (66, 42, 37))
    c.ellipse((699, 685, 744, 735), (135, 85, 57))
    c.polygon([(750, 657), (757, 659), (775, 746), (769, 750)], (255, 158, 136))
    c.polygon([(813, 657), (819, 658), (838, 746), (832, 747)], (245, 117, 103))
    # A visible stream joins the tipped mouth to the puddle touching the mug.
    c.polygon([(696, 742), (707, 744), (716, 775), (708, 788), (699, 777)], (192, 126, 83))
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    save_png(os.path.join(out_dir, "entry.png"), draw())


if __name__ == "__main__":
    main()
