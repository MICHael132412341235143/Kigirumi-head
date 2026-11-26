"""Goat Kigurumi V1 - 2D concept sheet generator (front + side views).

Pure-Python SVG generator (no dependencies). Run:
    python make_concept.py          -> concept_sheet.svg
    node render.js                  -> concept_sheet.png

Design notes
- Hair locks and fur clumps are generated from one "lock" primitive
  (rounded root, curved body, tapered tip, strand groove), which mirrors how
  they will later be modelled and printed as separate removable pieces.
- The ram horns are built from a real 3D spiral centreline and projected
  into each view, so the horn reads consistently front and side.
"""
import math

# ---------------------------------------------------------------- palette
C = dict(
    skin="#fdf3e6", skin_sh="#efd9c2", skin_line="#8a6450",
    hair="#fbf7ef", hair_sh="#e3d7c3", hair_line="#8d7a63",
    fur="#fdf6ea", fur_sh="#e8dac3",
    horn="#fff3d8", horn_tip="#dcc08c", horn_line="#a3855a",
    ear_in="#f4c3c0", ear_line="#8d7a63",
    iris_hi="#ffd76a", iris="#f0a32a", iris_dk="#9a5414",
    pupil="#3b2416", lid="#3a2318", brow="#c09c74",
    nose="#e2a7a2", blush="#f39d98", mouth="#8c4646",
)

def P(pts):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

def smooth_path(pts, closed=True):
    """Catmull-Rom -> cubic bezier path through pts."""
    n = len(pts)
    d = f"M {pts[0][0]:.1f},{pts[0][1]:.1f} "
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f"C {c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} "
    return d + ("Z" if closed else "")

# ---------------------------------------------------------------- lock primitive
def lock(root, tip, w, bend=0.0, hook=0.0, fill="url(#hairG)", line=None, groove=None,
         lw=2.2, grooves=1, mirror=False):
    """Rounded-root, curved, tapered lock / fur clump."""
    line = line or C["hair_line"]
    groove = groove or C["hair_sh"]
    sx = -1 if mirror else 1
    rx, ry = root[0] * sx, root[1]
    tx, ty = tip[0] * sx, tip[1]
    bend *= sx; hook *= sx
    dx, dy = tx - rx, ty - ry
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L                      # perpendicular
    p0 = (rx, ry)
    p1 = (rx + dx * 0.35 + nx * bend, ry + dy * 0.35 + ny * bend)
    p2 = (rx + dx * 0.75 + nx * (bend * 0.9 + hook), ry + dy * 0.75 + ny * (bend * 0.9 + hook))
    p3 = (tx + nx * hook * 1.6, ty + ny * hook * 1.6)

    def bez(t):
        a = (1 - t) ** 3; b = 3 * (1 - t) ** 2 * t; c = 3 * (1 - t) * t * t; e = t ** 3
        return (a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0],
                a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1])

    def width(t):
        rootr = math.sqrt(max(0.0, 1 - (1 - min(t / 0.16, 1.0)) ** 2))   # rounded root
        return w * rootr * (1 - t) ** 0.85 * (0.78 + 0.65 * math.sin(math.pi * t * 0.9))

    N = 26
    left, right, cen = [], [], []
    for i in range(N + 1):
        t = i / N
        x, y = bez(t)
        x2, y2 = bez(min(t + 0.01, 1)); x1, y1 = bez(max(t - 0.01, 0))
        tdx, tdy = x2 - x1, y2 - y1
        l = math.hypot(tdx, tdy) or 1
        px, py = -tdy / l, tdx / l
        hw = width(t) / 2
        left.append((x + px * hw, y + py * hw))
        right.append((x - px * hw, y - py * hw))
        cen.append((x, y, px, py, hw))
    pts = left[1:-1] + [cen[-1][:2]] + right[::-1][1:-1] + [cen[0][:2]]
    out = f'<path d="{smooth_path(pts)}" fill="{fill}" stroke="{line}" stroke-width="{lw}" stroke-linejoin="round"/>'
    for g in range(grooves):
        off = (g - (grooves - 1) / 2) * 0.42
        gp = []
        for i in range(5, 19):
            x, y, px, py, hw = cen[i]
            gp.append((x + px * hw * off, y + py * hw * off))
        out += f'<path d="{smooth_path(gp, closed=False)}" fill="none" stroke="{groove}" stroke-width="2.6" stroke-linecap="round"/>'
    return out

def fur(root, tip, w, bend=0.0, hook=0.0, mirror=False, grooves=1):
    return lock(root, tip, w, bend, hook, fill="url(#furG)", line=C["hair_line"],
                groove=C["fur_sh"], mirror=mirror, grooves=grooves)

# ---------------------------------------------------------------- horn 3D
HORN = dict(cz=-26.0, cy=-120.0, r0=104.0, r1=46.0, sweep=335.0, th0=-66.0,
            x0=104.0, xspread=118.0, yaw=-38.0, rad0=27.0, rad1=3.5)

def horn_centerline(n=60):
    """Right ram horn centreline. x right, y down, z forward (towards face)."""
    h = HORN
    pts = []
    th0, sweep = math.radians(h["th0"]), math.radians(h["sweep"])
    ya = math.radians(h["yaw"])
    for i in range(n + 1):
        t = i / n
        th = th0 - sweep * t
        r = h["r0"] - (h["r0"] - h["r1"]) * t
        z = h["cz"] + r * math.cos(th)
        y = h["cy"] + r * math.sin(th)
        x = h["x0"] + h["xspread"] * math.sin(math.pi * 0.72 * t)
        # yaw the spiral plane about a vertical axis through the spiral centre
        dx, dz = x - (h["x0"] + 60), z - h["cz"]
        x = (h["x0"] + 60) + dx * math.cos(ya) + dz * math.sin(ya)
        z = h["cz"] - dx * math.sin(ya) + dz * math.cos(ya)
        rad = h["rad0"] * (1 - t) ** 0.75 + h["rad1"]
        pts.append((x, y, z, rad, t))
    return pts

def ring(c, tan, rad, k=20):
    tx, ty, tz = tan
    L = math.sqrt(tx * tx + ty * ty + tz * tz) or 1
    tx, ty, tz = tx / L, ty / L, tz / L
    ax = (1, 0, 0) if abs(tx) < 0.8 else (0, 1, 0)
    ux = ty * ax[2] - tz * ax[1]; uy = tz * ax[0] - tx * ax[2]; uz = tx * ax[1] - ty * ax[0]
    L = math.sqrt(ux * ux + uy * uy + uz * uz); ux, uy, uz = ux / L, uy / L, uz / L
    vx = ty * uz - tz * uy; vy = tz * ux - tx * uz; vz = tx * uy - ty * ux
    out = []
    for j in range(k):
        a = 2 * math.pi * j / k
        ca, sa = math.cos(a), math.sin(a)
        out.append((c[0] + rad * (ca * ux + sa * vx),
                    c[1] + rad * (ca * uy + sa * vy),
                    c[2] + rad * (ca * uz + sa * vz)))
    return out

def hull(points):
    pts = sorted(set((round(a, 2), round(b, 2)) for a, b in points))
    if len(pts) < 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

def lerp_col(a, b, t):
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(a[i] + (b[i] - a[i]) * t):02x}" for i in range(3))

def horn_chunks(project, mirror=False, start=4):
    """Depth-sortable ridged chunks. project(x,y,z)->(sx,sy,depth)."""
    cl = horn_centerline()
    xs = -1 if mirror else 1
    rings = []
    for i, (x, y, z, rad, t) in enumerate(cl):
        a = cl[max(i - 1, 0)]; b = cl[min(i + 1, len(cl) - 1)]
        tan = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        rr = [(xs * p[0], p[1], p[2]) for p in ring((x, y, z), tan, rad)]
        hl = [(xs * p[0], p[1], p[2]) for p in ring((x, y - rad * 0.4, z + rad * 0.25), tan, rad * 0.38)]
        rings.append((rr, hl, t, (xs * x, y, z)))
    out = []
    for i in range(start, len(rings) - 1):
        r1, h1, t, c1 = rings[i]
        r2, h2, _, c2 = rings[i + 1]
        p2d = [project(*p)[:2] for p in r1 + r2]
        hp = [project(*p)[:2] for p in h1 + h2]
        depth = (project(*c1)[2] + project(*c2)[2]) / 2
        col = lerp_col(C["horn"], C["horn_tip"], t ** 1.2)
        svg = (f'<polygon points="{P(hull(p2d))}" fill="{col}" stroke="{C["horn_line"]}" '
               f'stroke-width="1.3" stroke-linejoin="round"/>'
               f'<polygon points="{P(hull(hp))}" fill="#ffffff" opacity="0.5"/>')
        out.append((depth, svg))
    out.sort(key=lambda d: d[0])
    return out

# ---------------------------------------------------------------- defs
DEFS = f"""
<defs>
  <radialGradient id="irisG" cx="50%" cy="64%" r="60%">
    <stop offset="0%" stop-color="{C['iris_hi']}"/>
    <stop offset="55%" stop-color="{C['iris']}"/>
    <stop offset="100%" stop-color="{C['iris_dk']}"/>
  </radialGradient>
  <linearGradient id="irisTop" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#5a2e0c" stop-opacity="0.8"/>
    <stop offset="45%" stop-color="#5a2e0c" stop-opacity="0"/>
  </linearGradient>
  <radialGradient id="faceG" cx="50%" cy="38%" r="68%">
    <stop offset="0%" stop-color="#fffaf2"/>
    <stop offset="72%" stop-color="{C['skin']}"/>
    <stop offset="100%" stop-color="{C['skin_sh']}"/>
  </radialGradient>
  <radialGradient id="blushG">
    <stop offset="0%" stop-color="{C['blush']}" stop-opacity="0.6"/>
    <stop offset="100%" stop-color="{C['blush']}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="hairG" x1="0" y1="0" x2="0.25" y2="1">
    <stop offset="0%" stop-color="#ffffff"/>
    <stop offset="100%" stop-color="#ede4d4"/>
  </linearGradient>
  <linearGradient id="furG" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#fffdf8"/>
    <stop offset="100%" stop-color="#efe3cf"/>
  </linearGradient>
  <linearGradient id="backHairG" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#f1e9dc"/>
    <stop offset="100%" stop-color="#ddcfb8"/>
  </linearGradient>
  <linearGradient id="earSideG" x1="0" y1="0" x2="0.4" y2="1">
    <stop offset="0%" stop-color="#fbf3e6"/>
    <stop offset="100%" stop-color="#e9dbc4"/>
  </linearGradient>
  <linearGradient id="bgG" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#f4f0ea"/>
    <stop offset="100%" stop-color="#e2dbd1"/>
  </linearGradient>
  <clipPath id="eyeClip">
    <path d="M -50,-14 C -40,-54 34,-62 52,-22 C 58,-4 52,32 38,50 C 20,66 -26,66 -40,46 C -52,28 -56,4 -50,-14 Z"/>
  </clipPath>
  <clipPath id="eyeClipSide">
    <path d="M -166,-26 C -154,-36 -136,-36 -126,-24 C -122,2 -124,28 -132,44 C -146,48 -158,42 -164,30 C -168,10 -168,-10 -166,-26 Z"/>
  </clipPath>
</defs>
"""

def groove(d, w=3.0, col=None):
    return f'<path d="{d}" fill="none" stroke="{col or C["hair_sh"]}" stroke-width="{w}" stroke-linecap="round"/>'

# ---------------------------------------------------------------- FRONT VIEW
def front_view():
    s = []
    proj = lambda x, y, z: (x, y, z)
    R = horn_chunks(proj) + horn_chunks(proj, mirror=True)
    R.sort(key=lambda d: d[0])
    SPLIT = -45
    horn_back = "".join(v for d, v in R if d < SPLIT)
    horn_front = "".join(v for d, v in R if d >= SPLIT)

    # ---- neck mane: back row then front row of rounded clumps
    back_row = [((160, 110), (252, 204), 112, -20), ((100, 136), (172, 262), 118, -18),
                ((36, 146), (64, 284), 118, -12)]
    front_row = [((186, 96), (258, 158), 84, -18), ((124, 136), (204, 238), 96, -16),
                 ((64, 148), (110, 274), 100, -14), ((0, 150), (0, 290), 100, 0)]
    for (r, t, w, b) in back_row:
        s.append(fur(r, t, w, b, b * 0.9)); s.append(fur(r, t, w, b, b * 0.9, mirror=True))
    for (r, t, w, b) in front_row:
        s.append(fur(r, t, w, b, b * 0.6))
        if r[0] != 0:
            s.append(fur(r, t, w, b, b * 0.6, mirror=True))

    s.append(horn_back)

    # ---- back hair mass (rounded silhouette with soft clumps at the sides)
    back = ("M 0,-294 C 134,-294 228,-222 232,-110 C 236,-40 226,20 210,62 "
            "C 200,50 192,44 184,46 L 0,40 L -184,46 C -192,44 -200,50 -210,62 "
            "C -226,20 -236,-40 -232,-110 C -228,-222 -134,-294 0,-294 Z")
    s.append(f'<path d="{back}" fill="url(#backHairG)" stroke="{C["hair_line"]}" stroke-width="2.4"/>')

    # ---- ears (right, mirrored for left)
    ear = ("M 170,-86 C 232,-108 308,-70 342,2 C 358,40 354,86 334,108 "
           "C 300,98 260,58 224,26 C 196,2 176,-36 170,-86 Z")
    ear_in = ("M 194,-66 C 242,-76 296,-44 322,12 C 332,40 330,68 324,82 "
              "C 300,68 266,38 238,12 C 216,-8 200,-38 194,-66 Z")
    ear_g = (f'<path d="{ear}" fill="url(#furG)" stroke="{C["ear_line"]}" stroke-width="2.4"/>'
             f'<path d="{ear_in}" fill="{C["ear_in"]}" opacity="0.9"/>'
             f'<path d="M 216,-42 C 252,-38 288,-8 308,38" fill="none" stroke="#e3a4a2" stroke-width="3" stroke-linecap="round"/>')
    s.append(f'<g>{ear_g}</g><g transform="scale(-1,1)">{ear_g}</g>')

    # ---- face
    face = ("M 0,-206 C 112,-206 180,-142 182,-40 C 184,40 164,102 114,142 "
            "C 78,170 36,184 0,186 C -36,184 -78,170 -114,142 C -164,102 -184,40 -182,-40 "
            "C -180,-142 -112,-206 0,-206 Z")
    s.append(f'<path d="{face}" fill="url(#faceG)" stroke="{C["skin_line"]}" stroke-width="2.6"/>')

    # muzzle (subtle)
    s.append('<ellipse cx="0" cy="96" rx="60" ry="42" fill="#fffaf4" opacity="0.95"/>')
    s.append(f'<path d="M -52,114 C -36,138 36,138 52,114" fill="none" stroke="{C["skin_sh"]}" stroke-width="4" stroke-linecap="round"/>')

    # blush
    for sx in (1, -1):
        s.append(f'<ellipse cx="{sx*112}" cy="56" rx="40" ry="19" fill="url(#blushG)"/>')
        for k in range(3):
            x0 = sx * (97 + k * 13)
            s.append(f'<line x1="{x0}" y1="62" x2="{x0 + sx*6}" y2="49" stroke="#e98884" stroke-width="2.4" stroke-linecap="round"/>')

    # nose + mouth
    s.append(f'<path d="M -17,70 C -17,61 17,61 17,70 C 17,81 7,88 0,90 C -7,88 -17,81 -17,70 Z" fill="{C["nose"]}" stroke="{C["skin_line"]}" stroke-width="1.8"/>')
    s.append('<ellipse cx="-7" cy="76" rx="2.6" ry="4.2" fill="#7a4a46" transform="rotate(-25 -7 76)"/>')
    s.append('<ellipse cx="7" cy="76" rx="2.6" ry="4.2" fill="#7a4a46" transform="rotate(25 7 76)"/>')
    s.append('<ellipse cx="-5" cy="66" rx="5" ry="2.4" fill="#fff" opacity="0.7"/>')
    s.append(f'<path d="M -10,106 Q 0,119 10,106 Q 0,110 -10,106 Z" fill="{C["mouth"]}"/>')
    s.append(f'<path d="M 0,90 L 0,100 M -19,101 C -12,111 -4,109 0,100 C 4,109 12,111 19,101" fill="none" stroke="{C["skin_line"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')

    # eyes
    def eye(cx, flip):
        tf = f'translate({cx},4) scale({-1 if flip else 1},1)'
        return "".join([
            f'<g transform="{tf}">',
            '<path d="M -50,-14 C -40,-54 34,-62 52,-22 C 58,-4 52,32 38,50 C 20,66 -26,66 -40,46 C -52,28 -56,4 -50,-14 Z" fill="#ffffff"/>',
            '<g clip-path="url(#eyeClip)">',
            '<ellipse cx="-2" cy="10" rx="40" ry="50" fill="url(#irisG)" stroke="#6b3a12" stroke-width="2.5"/>',
            '<ellipse cx="-2" cy="10" rx="40" ry="50" fill="url(#irisTop)"/>',
            f'<rect x="-25" y="3" width="46" height="14" rx="7" fill="{C["pupil"]}"/>',
            '<path d="M -32,36 C -18,50 14,50 28,36" fill="none" stroke="#ffe7a0" stroke-width="5" stroke-linecap="round" opacity="0.85"/>',
            '<path d="M -60,-60 L 60,-60 L 60,-16 C 30,-40 -30,-36 -60,-14 Z" fill="#c9a68a" opacity="0.28"/>',
            '</g>',
            f'<path d="M -54,-12 C -44,-56 36,-66 56,-22" fill="none" stroke="{C["lid"]}" stroke-width="8.5" stroke-linecap="round"/>',
            f'<path d="M 53,-26 L 65,-32" stroke="{C["lid"]}" stroke-width="5.5" stroke-linecap="round"/>',
            '<path d="M -38,50 C -16,66 20,66 36,50" fill="none" stroke="#a7745a" stroke-width="2.4" stroke-linecap="round"/>',
            '</g>'])
    s.append(eye(82, False)); s.append(eye(-82, True))
    for cx in (82, -82):  # highlights (same light direction for both eyes)
        s.append(f'<ellipse cx="{cx-16}" cy="-12" rx="12" ry="9" fill="#fff"/>')
        s.append(f'<circle cx="{cx+17}" cy="32" r="4.5" fill="#fff"/>')
        s.append(f'<circle cx="{cx-24}" cy="22" r="2.5" fill="#fff" opacity="0.85"/>')

    # ---- cheek / jaw fur clumps (large printed clumps)
    for m in (False, True):
        s.append(fur((146, 100), (204, 158), 70, 14, 12, mirror=m))
        s.append(fur((156, 56), (236, 102), 70, 16, 14, mirror=m))
        s.append(fur((160, 12), (232, 38), 62, 14, 12, mirror=m))
    # small chin beard
    s.append(fur((0, 168), (6, 236), 40, -6, -6))

    # ---- temple locks / sideburns
    for m in (False, True):
        s.append(lock((166, -150), (190, 66), 58, 14, -10, mirror=m))

    # ---- fringe locks (roots get hidden under the crown mass drawn next)
    back_fringe = [((165, -196), (200, -36), 80, 16, -12),
                   ((104, -210), (140, -60), 100, 12, -12),
                   ((36, -216), (58, -54), 104, 10, -10),
                   ((-34, -216), (-44, -58), 104, -10, 10),
                   ((-102, -210), (-132, -62), 100, -12, 12),
                   ((-164, -196), (-198, -38), 80, -16, 12)]
    front_fringe = [((134, -200), (168, -98), 64, 8, -10),
                    ((70, -212), (100, -92), 72, 8, -12),
                    ((2, -216), (12, -84), 72, 6, -10),
                    ((-68, -212), (-92, -94), 72, -8, 12),
                    ((-132, -200), (-164, -98), 64, -8, 10)]
    for (r, t, w, b, h) in back_fringe:
        s.append(lock(r, t, w, b, h))
    for (r, t, w, b, h) in front_fringe:
        s.append(lock(r, t, w, b, h))

    # ---- crown mass: soft scalloped hairline hides the lock roots
    top = "M -214,-110 C -222,-224 -124,-286 0,-286 C 124,-286 222,-224 214,-110"
    hairline = (" C 200,-140 186,-160 168,-168 C 150,-160 134,-176 120,-180"
                " C 104,-176 86,-190 66,-190 C 48,-184 30,-196 10,-196"
                " C -10,-192 -30,-198 -50,-194 C -70,-186 -88,-192 -104,-182"
                " C -120,-180 -136,-166 -152,-170 C -172,-164 -196,-146 -214,-110 Z")
    s.append(f'<path d="{top + hairline}" fill="url(#hairG)"/>')
    s.append(f'<path d="{top}" fill="none" stroke="{C["hair_line"]}" stroke-width="2.6"/>')
    s.append(groove("M 120,-262 C 160,-236 186,-206 196,-170"))
    s.append(groove("M -120,-262 C -160,-236 -186,-206 -196,-170"))
    s.append(groove("M 40,-280 C 70,-266 92,-240 100,-204"))
    s.append(groove("M -40,-280 C -70,-266 -92,-240 -100,-204"))
    s.append(groove("M 0,-270 C 8,-250 12,-230 10,-210"))
    # ahoge
    s.append(lock((0, -270), (30, -340), 30, -26, 16, grooves=0))
    s.append('<path d="M -110,-262 C -60,-284 60,-284 110,-262" fill="none" stroke="#ffffff" stroke-width="9" stroke-linecap="round" opacity="0.85"/>')

    # brows drawn through hair (anime convention) - straighter + thicker = masculine
    for sx in (1, -1):
        s.append(f'<path d="M {sx*42},-86 C {sx*64},-93 {sx*98},-91 {sx*120},-80" fill="none" stroke="{C["brow"]}" stroke-width="10" stroke-linecap="round" opacity="0.95"/>')

    s.append(horn_front)
    return "".join(s)

# ---------------------------------------------------------------- SIDE VIEW
def side_view():
    s = []
    # Character faces screen-left; we see his right side. screen x = -z.
    proj = lambda x, y, z: (-z, y, x)
    horn = "".join(v for d, v in horn_chunks(proj))

    # ---- neck mane clumps
    for (r, t, w, b) in [((140, 90), (226, 196), 74, 14), ((90, 130), (150, 268), 80, 12),
                         ((20, 150), (50, 290), 82, 8), ((-50, 160), (-70, 292), 80, -6),
                         ((-120, 166), (-170, 268), 74, -10)]:
        s.append(fur(r, t, w, b, b * 0.6))
    for (r, t, w, b) in [((110, 130), (196, 236), 62, 10), ((50, 150), (100, 286), 66, 8),
                         ((-14, 160), (-12, 298), 66, 0), ((-84, 166), (-124, 286), 62, -8)]:
        s.append(fur(r, t, w, b, b * 0.6))

    # ---- face / skull profile
    skin = ("M -150,-206 C -168,-160 -178,-110 -176,-62 C -174,-30 -172,-8 -174,22 "
            "C -178,46 -190,60 -198,72 C -201,84 -194,92 -186,94 C -184,98 -185,102 -186,106 "
            "C -182,112 -180,120 -176,132 C -170,156 -152,176 -124,180 C -82,182 -42,170 -12,150 "
            "C 18,130 40,100 50,60 L 60,-206 Z")
    s.append(f'<path d="{skin}" fill="url(#faceG)" stroke="{C["skin_line"]}" stroke-width="2.6" stroke-linejoin="round"/>')

    # ---- hair mass
    hair = ("M -178,-150 C -186,-226 -110,-298 2,-296 C 118,-294 204,-222 214,-108 "
            "C 220,-40 208,20 190,70 L 100,40 L 30,-44 "
            "C -10,-36 -54,-38 -84,-56 L -120,-60 C -150,-70 -170,-100 -178,-150 Z")
    s.append(f'<path d="{hair}" fill="url(#backHairG)" stroke="{C["hair_line"]}" stroke-width="2.6" stroke-linejoin="round"/>')
    # rear hair locks (nape), back to front
    for (r, t, w, b, h) in [((170, -180), (222, 40), 80, 18, 8), ((150, -120), (196, 96), 84, 14, 10),
                            ((100, -100), (130, 104), 76, 10, 10), ((60, -110), (70, 70), 64, 6, 8)]:
        s.append(lock(r, t, w, b, h))
    # crown locks sweeping back
    for (r, t, w, b, h) in [((-40, -270), (120, -250), 70, -24, 8), ((30, -280), (196, -200), 72, -22, 10),
                            ((-110, -250), (60, -200), 64, -18, 8)]:
        s.append(lock(r, t, w, b, h))
    # fringe locks falling forward over the forehead
    for (r, t, w, b, h) in [((-90, -250), (-190, -60), 70, 22, 10), ((-40, -240), (-150, -76), 66, 18, 8),
                            ((-120, -220), (-182, -110), 46, 10, 6)]:
        s.append(lock(r, t, w, b, h))
    # sideburn / temple lock in front of the ear
    s.append(lock((-60, -120), (-104, 70), 58, 14, -8))
    s.append(lock((0, -270), (34, -342), 30, -26, 16, grooves=0))
    s.append('<path d="M -100,-268 C -40,-292 60,-288 130,-250" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" opacity="0.85"/>')

    # ---- ear (outer side visible, long & drooping back/down)
    ear = ("M -16,-74 C 40,-96 88,-50 112,22 C 130,76 136,130 122,164 "
           "C 94,146 66,108 40,62 C 14,16 -22,-28 -16,-74 Z")
    s.append(f'<path d="{ear}" fill="url(#earSideG)" stroke="{C["ear_line"]}" stroke-width="2.6"/>')
    s.append(f'<path d="M 118,146 C 104,116 84,82 62,40" fill="none" stroke="{C["ear_in"]}" stroke-width="7" stroke-linecap="round"/>')
    s.append(groove("M 10,-48 C 46,-28 74,24 92,96", 3.5, "#e2d2b8"))

    s.append(horn)
    s.append(lock((-20, -236), (40, -222), 40, 8, 6, grooves=0))

    # ---- cheek / jaw clumps
    s.append(fur((-118, 96), (-40, 150), 50, -8, -6))
    s.append(fur((-122, 54), (-44, 92), 50, -10, -6))
    s.append(fur((-112, 140), (-70, 196), 46, -6, -4))
    # beard
    s.append(fur((-142, 170), (-138, 236), 36, 6, 6, grooves=0))

    # ---- blush, nose, mouth
    s.append('<ellipse cx="-132" cy="50" rx="30" ry="15" fill="url(#blushG)"/>')
    for k in range(3):
        x0 = -146 + k * 12
        s.append(f'<line x1="{x0}" y1="56" x2="{x0+5}" y2="44" stroke="#e98884" stroke-width="2.4" stroke-linecap="round"/>')
    s.append(f'<path d="M -199,68 C -201,60 -190,58 -184,64 C -182,74 -186,82 -192,86 C -198,82 -200,76 -199,68 Z" fill="{C["nose"]}" stroke="{C["skin_line"]}" stroke-width="1.6"/>')
    s.append('<path d="M -194,78 C -190,80 -188,82 -187,85" stroke="#7a4a46" stroke-width="2.2" fill="none" stroke-linecap="round"/>')
    s.append(f'<path d="M -186,106 C -180,110 -174,112 -166,110" fill="none" stroke="{C["skin_line"]}" stroke-width="2.4" stroke-linecap="round"/>')

    # ---- eye (profile)
    s.append('<path d="M -166,-26 C -154,-36 -136,-36 -126,-24 C -122,2 -124,28 -132,44 C -146,48 -158,42 -164,30 C -168,10 -168,-10 -166,-26 Z" fill="#fff"/>')
    s.append('<g clip-path="url(#eyeClipSide)">'
             '<ellipse cx="-157" cy="10" rx="17" ry="44" fill="url(#irisG)" stroke="#6b3a12" stroke-width="2"/>'
             '<ellipse cx="-157" cy="10" rx="17" ry="44" fill="url(#irisTop)"/>'
             f'<rect x="-170" y="4" width="20" height="13" rx="6" fill="{C["pupil"]}"/></g>')
    s.append(f'<path d="M -170,-24 C -156,-40 -134,-40 -122,-26 L -112,-32" fill="none" stroke="{C["lid"]}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    s.append('<path d="M -162,40 C -150,48 -140,48 -132,44" fill="none" stroke="#a7745a" stroke-width="2.2" stroke-linecap="round"/>')
    s.append('<ellipse cx="-162" cy="-10" rx="5" ry="7" fill="#fff"/>')
    s.append(f'<path d="M -176,-84 C -158,-90 -138,-90 -120,-82" fill="none" stroke="{C["brow"]}" stroke-width="9" stroke-linecap="round" opacity="0.95"/>')
    return "".join(s)

# ---------------------------------------------------------------- SHEET
FONT = "Inter, DejaVu Sans, sans-serif"

def label(x, y, txt, size=22, weight=600, fill="#4a3f35", anchor="middle"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{txt}</text>')

def callout(px, py, tx, ty, txt, anchor="end"):
    off = -12 if anchor == "end" else 12
    return (f'<circle cx="{px:.0f}" cy="{py:.0f}" r="5" fill="#b0563a"/>'
            f'<polyline points="{px:.0f},{py:.0f} {tx},{ty}" fill="none" stroke="#b0563a" stroke-width="1.5"/>'
            + label(tx + off, ty + 6, txt, 17, 500, "#5b4a3d", anchor))

W, H = 2100, 1300
FX, FY, FS = 900, 700, 1.25   # front view placement
SX, SY, SS = 1680, 730, 1.08  # side view placement

def build():
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS,
           f'<rect width="{W}" height="{H}" fill="url(#bgG)"/>']
    out.append(label(60, 72, "GOAT KIGURUMI V1 — Character Concept A", 38, 700, "#3b3028", "start"))
    out.append(label(60, 106, "Original cute male anime goat-boy · every visible part 3D printed · 2D concept for approval (not yet a 3D model)", 19, 400, "#6e6155", "start"))

    out.append(f'<g transform="translate({FX},{FY}) scale({FS})">{front_view()}</g>')
    out.append(label(FX, 1250, "FRONT", 24, 700))
    out.append(f'<g transform="translate({SX},{SY}) scale({SS})">{side_view()}</g>')
    out.append(label(SX, 1250, "SIDE (right profile)", 24, 700))

    f = lambda x, y: (FX + x * FS, FY + y * FS)
    cx = 400
    items = [((-20, -320), 220, "Ahoge (cowlick) on crown"),
             ((-100, -150), 320, "Layered fringe — separate locks"),
             ((-300, -120), 420, "Curled ivory ram horns, ridged"),
             ((-100, 10), 520, "Amber eyes, horizontal goat pupils"),
             ((-320, 70), 620, "Long drooping ears, pink inner insert"),
             ((-220, 85), 720, "Cheek + jaw fur clumps"),
             ((0, 112), 820, "Subtle muzzle, small goat nose"),
             ((-2, 220), 920, "Small optional chin beard"),
             ((-200, 225), 1020, "Neck mane — rounded printed clumps")]
    for (pt, ty, txt) in items:
        px, py = f(*pt)
        out.append(callout(px, py, cx, ty, txt))

    # palette + design notes (top right)
    px, py = 1280, 70
    out.append(label(px, py - 8, "Palette", 20, 700, "#3b3028", "start"))
    sw = [("Hair / fur", C["hair"]), ("Fur shade", C["hair_sh"]), ("Skin", C["skin"]),
          ("Horn ivory", C["horn"]), ("Horn tip", C["horn_tip"]), ("Iris amber", C["iris"]),
          ("Pupil", C["pupil"]), ("Inner ear", C["ear_in"])]
    for i, (n, col) in enumerate(sw):
        x = px + (i % 4) * 190
        y = py + 10 + (i // 4) * 48
        out.append(f'<rect x="{x}" y="{y}" width="34" height="34" rx="6" fill="{col}" stroke="#8d7a63" stroke-width="1.5"/>')
        out.append(label(x + 44, y + 23, n, 16, 500, "#5b4a3d", "start"))
    notes = ["Male cues: short boy cut, straighter thicker brows, minimal lashes,",
             "  slightly broader jaw, no lip colour.",
             "Cute cues: big round eyes, soft blush, round cheeks, small chin, shy brow tilt."]
    for i, n in enumerate(notes):
        out.append(label(px, 210 + i * 26, n, 15, 400, "#6e6155", "start"))
    out.append("</svg>")
    return "".join(out)

if __name__ == "__main__":
    with open("concept_sheet.svg", "w") as fh:
        fh.write(build())
    print("wrote concept_sheet.svg")
