"""Маленький инструмент для чёрно-белых рукописных гифок.

Всё рисуется в оттенках серого, в двойном разрешении, потом уменьшается.
Никаких цветов, градиентов и готовых иконок: только линии, текст и бумага.
"""
from __future__ import annotations

import math
import functools
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "fonts"

W, H = 1000, 640
SS = 2  # суперсэмплинг

FONT_FILES = {
    "hand": "Neucha.ttf",
    "sans": "PT_Sans-Web-Regular.ttf",
    "sansb": "PT_Sans-Web-Bold.ttf",
    "sansbb": "PT_Sans-Web-Bold.ttf",
    "sansi": "PT_Sans-Web-Italic.ttf",
    "serif": "PT_Serif-Web-Regular.ttf",
    "serifb": "PT_Serif-Web-Bold.ttf",
    "serifi": "PT_Serif-Web-Italic.ttf",
    "mono": "PTM55FT.ttf",
    "monob": "PTM55FT.ttf",
}


@functools.lru_cache(maxsize=256)
def font(kind: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / FONT_FILES[kind]), int(round(size * SS)))


# ---------------------------------------------------------------------------
# Геометрия и «дрожание» руки
# ---------------------------------------------------------------------------

def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clamp(t)
    return t ** 3


def phase(t, start, end, easing=smooth):
    if end <= start:
        return 1.0 if t >= end else 0.0
    return easing(clamp((t - start) / (end - start)))


def mix(a, b, t):
    """Смешивание оттенков серого (0 — чёрный, 255 — белый)."""
    return int(round(lerp(a, b, clamp(t))))


def font_at(kind, size):
    return font(kind, size)


def text_width(text, kind="hand", size=24):
    return font(kind, size).getlength(text) / SS


def _resample(points, spacing=9.0, closed=False):
    pts = [tuple(p) for p in points]
    if closed and pts[0] != pts[-1]:
        pts.append(pts[0])
    # длины
    lens = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        lens.append(lens[-1] + math.hypot(x1 - x0, y1 - y0))
    total = lens[-1]
    if total < 1e-6:
        return [pts[0], pts[0]]
    n = max(2, int(total / spacing) + 1)
    out = []
    j = 0
    for i in range(n):
        d = total * i / (n - 1)
        while j < len(lens) - 2 and lens[j + 1] < d:
            j += 1
        seg = lens[j + 1] - lens[j]
        k = 0.0 if seg < 1e-9 else (d - lens[j]) / seg
        x = lerp(pts[j][0], pts[j + 1][0], k)
        y = lerp(pts[j][1], pts[j + 1][1], k)
        out.append((x, y))
    return out


def _wobble(points, amp=1.0, seed=0, closed=False, envelope=True):
    """Сдвигает точки перпендикулярно линии плавным «дрожанием»."""
    if amp <= 0 or len(points) < 2:
        return list(points)
    rng = np.random.default_rng(seed)
    n = len(points)
    # несколько синусов с целыми частотами для замкнутых фигур
    offs = np.zeros(n)
    for freq, weight in ((1.0, 0.55), (2.0, 0.3), (3.0, 0.15)):
        ph = rng.uniform(0, 2 * math.pi)
        if closed:
            # период = 2*pi * целое, чтобы конец совпал с началом
            arg = np.linspace(0, 2 * math.pi * max(1, round(freq)), n)
            offs += weight * np.sin(arg + ph)
        else:
            offs += weight * np.sin(np.linspace(0, 2 * math.pi * freq, n) + ph)
    if closed:
        offs = (offs - offs.mean())
    else:
        env = np.sin(np.linspace(0, math.pi, n)) if envelope else 1.0
        offs = offs * env
    out = []
    for i, (x, y) in enumerate(points):
        a = points[max(0, i - 1)]
        b = points[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        o = offs[i] * amp
        out.append((x + nx * o, y + ny * o))
    if closed:
        out[-1] = out[0]
    return out


def _rounded_points(x0, y0, x1, y1, r, arc_steps=5):
    r = min(r, abs(x1 - x0) / 2, abs(y1 - y0) / 2)
    pts = []
    corners = [
        (x1 - r, y0 + r, -math.pi / 2, 0),      # правый верх
        (x1 - r, y1 - r, 0, math.pi / 2),       # правый низ
        (x0 + r, y1 - r, math.pi / 2, math.pi), # левый низ
        (x0 + r, y0 + r, math.pi, 3 * math.pi / 2),  # левый верх
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(arc_steps + 1):
            a = lerp(a0, a1, i / arc_steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    return pts


def _bezier(p0, c, p1, n=32):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t ** 2 * p1[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t ** 2 * p1[1]
        pts.append((x, y))
    return pts


# ---------------------------------------------------------------------------
# Бумага
# ---------------------------------------------------------------------------

def make_paper(seed=20261230):
    rng = np.random.default_rng(seed)
    # мелкое зерно
    noise = rng.normal(0, 1.0, (H, W))
    # чуть сглаживаем, чтобы не было цифрового «снега»
    k = np.array([0.25, 0.5, 0.25])
    noise = np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), 0, noise)
    noise = np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), 1, noise)
    base = 249.0 + noise * 2.1
    # редкие светлые волокна и тёмные точки
    for _ in range(70):
        x, y = rng.integers(0, W), rng.integers(0, H)
        base[y, x] -= rng.uniform(8, 22)
    for _ in range(35):
        x, y = rng.integers(0, W - 12), rng.integers(0, H)
        ln = rng.integers(3, 12)
        base[y, x:x + ln] -= rng.uniform(3, 7)
    arr = np.clip(base, 226, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="L")


PAPER = make_paper()


# ---------------------------------------------------------------------------
# Холст
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, paper=True):
        self.paper = paper
        self.im = Image.new("L", (W * SS, H * SS), 255)
        self.d = ImageDraw.Draw(self.im)
        self._text_cache = {}

    # --- базовые примитивы -------------------------------------------------
    def _draw_polyline(self, pts, width, ink, seed=0, wobble=1.0, closed=False, spacing=9.0):
        base = _resample(pts, spacing=spacing, closed=closed)
        if wobble:
            base = _wobble(base, wobble, seed=seed, closed=closed)
        xy = [(x * SS, y * SS) for x, y in base]
        w = max(1, int(round(width * SS)))
        self.d.line(xy, fill=ink, width=w, joint="curve")
        # круглые концы
        r = w / 2
        for x, y in (xy[0], xy[-1]):
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=ink)

    def line(self, pts, width=2.4, ink=22, seed=1, wobble=1.10, spacing=9.0):
        self._draw_polyline(pts, width, ink, seed, wobble, False, spacing)

    def curve(self, p0, p1, bend=0.0, **kw):
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dy) or 1.0
        c = (mx - dy / ln * bend, my + dx / ln * bend)
        self.line(_bezier(p0, c, p1), **kw)

    def arrow(self, p0, p1, bend=0.0, width=2.6, ink=22, seed=1, wobble=1.0,
              head=13.0, head_angle=0.48, progress=1.0, dashed=False):
        """Стрелка от p0 к p1; progress обрезает её для анимации."""
        progress = clamp(progress)
        if progress <= 0.002:
            return
        end = (lerp(p0[0], p1[0], progress), lerp(p0[1], p1[1], progress))
        mx, my = (p0[0] + end[0]) / 2, (p0[1] + end[1]) / 2
        dx, dy = end[0] - p0[0], end[1] - p0[1]
        ln = math.hypot(dx, dy) or 1.0
        c = (mx - dy / ln * bend, my + dx / ln * bend)
        pts = _bezier(p0, c, end, n=24)
        if dashed and progress < 1.0:
            self.dashed(pts, dash=9, gap=7, width=width - 0.4, ink=ink, seed=seed, wobble=wobble * 0.5)
        else:
            self.line(pts, width=width, ink=ink, seed=seed, wobble=wobble)
        # наконечник по касательной в конце
        tx, ty = end[0] - pts[-3][0], end[1] - pts[-3][1]
        tl = math.hypot(tx, ty) or 1.0
        ux, uy = tx / tl, ty / tl
        for sgn in (-1, 1):
            a = math.atan2(uy, ux) + sgn * head_angle
            h = (end[0] - math.cos(a) * head, end[1] - math.sin(a) * head)
            self.line([end, h], width=width, ink=ink, seed=seed + 17 + sgn, wobble=0.35)

    def dashed(self, pts, dash=9.0, gap=7.0, width=2.0, ink=90, seed=1, wobble=0.6):
        base = _resample(pts, spacing=6.0)
        if wobble:
            base = _wobble(base, wobble, seed=seed)
        # расстояния
        dist = [0.0]
        for (x0, y0), (x1, y1) in zip(base, base[1:]):
            dist.append(dist[-1] + math.hypot(x1 - x0, y1 - y0))
        total = dist[-1]
        if total <= 0:
            return
        period = dash + gap
        d = 0.0
        j = 0
        seg = []
        while d < total:
            a, b = d, min(total, d + dash)
            # выбираем точки в [a, b]
            chunk = []
            for k, dd in enumerate(dist):
                if a - 1e-6 <= dd <= b + 1e-6:
                    chunk.append(base[k])
            # интерполяция на границах
            def at(dd):
                jj = 0
                while jj < len(dist) - 2 and dist[jj + 1] < dd:
                    jj += 1
                sp = dist[jj + 1] - dist[jj]
                kk = 0 if sp < 1e-9 else (dd - dist[jj]) / sp
                return (lerp(base[jj][0], base[jj + 1][0], kk), lerp(base[jj][1], base[jj + 1][1], kk))
            chunk = [at(a)] + chunk + [at(b)]
            xy = [(x * SS, y * SS) for x, y in chunk]
            w = max(1, int(round(width * SS)))
            self.d.line(xy, fill=ink, width=w, joint="curve")
            d += period

    def polygon(self, pts, fill=None, ink=22, width=2.4, seed=1, wobble=1.0, closed=True, spacing=9.0):
        base = _resample(pts, spacing=spacing, closed=True)
        if fill is not None:
            self.d.polygon([(x * SS, y * SS) for x, y in base], fill=fill)
        if width > 0:
            self._draw_polyline(base, width, ink, seed, wobble, closed=True, spacing=spacing)

    def rect(self, x0, y0, x1, y1, r=10.0, fill=None, ink=22, width=2.4, seed=1, wobble=1.0,
             hatch=False, hatch_gap=7.0, hatch_ink=150):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        pts = _rounded_points(x0, y0, x1, y1, r)
        self.polygon(pts, fill=fill, ink=ink, width=width, seed=seed, wobble=wobble, closed=True)
        if hatch:
            self.hatch(x0 + 2, y0 + 2, x1 - 2, y1 - 2, gap=hatch_gap, ink=hatch_ink, width=1.2, seed=seed + 3)

    def hatch(self, x0, y0, x1, y1, gap=7.0, ink=150, width=1.2, seed=1, angle=45.0):
        """Штриховка внутри прямоугольника диагональными линиями."""
        rng = np.random.default_rng(seed)
        ang = math.radians(angle)
        dx, dy = math.cos(ang), math.sin(ang)
        # проходим по нормали
        nx, ny = -dy, dx
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        diag = math.hypot(x1 - x0, y1 - y0)
        n = int(diag / gap) + 1
        for i in range(-n, n + 1):
            off = i * gap + rng.uniform(-0.8, 0.8)
            # прямая: точка (cx+nx*off, cy+ny*off) + t*(dx,dy)
            px, py = cx + nx * off, cy + ny * off
            # пересечение с прямоугольником (Лианг—Барски)
            t0, t1 = -1e9, 1e9
            ok = True
            for p, q in ((-dx, px - x0), (dx, x1 - px), (-dy, py - y0), (dy, y1 - py)):
                if abs(p) < 1e-9:
                    if q < 0:
                        ok = False
                        break
                else:
                    r = q / p
                    if p < 0:
                        t0 = max(t0, r)
                    else:
                        t1 = min(t1, r)
            if not ok or t0 >= t1:
                continue
            a = (px + dx * t0, py + dy * t0)
            b = (px + dx * t1, py + dy * t1)
            # немного не доводим до границ, чтобы штрих не выглядел машинным
            if t1 - t0 > 12:
                a = (lerp(a[0], b[0], 0.02), lerp(a[1], b[1], 0.02))
                b = (lerp(a[0], b[0], 0.97), lerp(a[1], b[1], 0.97))
            self.line([a, b], width=width, ink=ink, seed=seed * 131 + i, wobble=0.5)

    def ellipse(self, cx, cy, rx, ry=None, fill=None, ink=22, width=2.4, seed=1, wobble=1.0,
                steps=36, dashed=False):
        if ry is None:
            ry = rx
        pts = []
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        if fill is not None:
            self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)
        if width > 0:
            if dashed:
                self.dashed(pts, dash=7, gap=6, width=width, ink=ink, seed=seed, wobble=wobble)
            else:
                self._draw_polyline(pts, width, ink, seed, wobble, closed=True, spacing=8.0)

    def circle(self, cx, cy, r, **kw):
        self.ellipse(cx, cy, r, r, **kw)

    def marker(self, x0, y0, x1, y1, ink=214, seed=7, alpha_lines=3):
        """Серая «маркерная» подсветка: несколько неровных мазков."""
        rng = np.random.default_rng(seed)
        for i in range(alpha_lines):
            yy = y0 + (y1 - y0) * (i + 0.5) / alpha_lines + rng.uniform(-1.2, 1.2)
            pts = [(x0 + rng.uniform(-4, 4), yy), (x1 + rng.uniform(-4, 4), yy + rng.uniform(-1.5, 1.5))]
            self.line(pts, width=(y1 - y0) / alpha_lines * 0.95, ink=ink, seed=seed + i, wobble=0.7, spacing=14)

    # --- текст -------------------------------------------------------------
    def text(self, x, y, s, kind="hand", size=24, ink=22, anchor="la", angle=0.0, bg=None,
             pad=6, bg_ink=255, tracking=0.0, bg_r=6):
        if s is None or s == "":
            return 0
        f = font(kind, size)
        width = f.getlength(s) / SS
        asc, desc = f.getmetrics()
        height = (asc + desc) / SS
        if bg is not None:
            # прямоугольник под текстом (ось X)
            if anchor[0] == "m":
                bx0, bx1 = x - width / 2, x + width / 2
            elif anchor[0] == "r":
                bx0, bx1 = x - width, x
            else:
                bx0, bx1 = x, x + width
            if anchor[1] == "m":
                by0, by1 = y - height / 2, y + height / 2
            elif anchor[1] in ("b", "s", "d"):
                by0, by1 = y - height, y
            else:
                by0, by1 = y, y + height
            self.rect(bx0 - pad, by0 - pad * 0.45, bx1 + pad, by1 + pad * 0.45, r=bg_r, fill=bg_ink,
                      ink=bg_ink, width=0, seed=11)
        if abs(angle) < 1e-3 and tracking == 0:
            self.d.text((x * SS, y * SS), s, font=f, fill=ink, anchor=anchor)
            return width
        # повёрнутый текст (или с разрядкой) — на отдельном слое
        if tracking:
            # рисуем посимвольно
            tw = sum(f.getlength(ch) / SS for ch in s) + tracking * (len(s) - 1)
        else:
            tw = width
        padpx = int(12 * SS)
        tmp = Image.new("RGBA", (int(tw * SS) + 2 * padpx, int(height * SS) + 2 * padpx), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        if tracking:
            cx = padpx
            for ch in s:
                td.text((cx, padpx), ch, font=f, fill=(ink, ink, ink, 255), anchor="la")
                cx += f.getlength(ch) + tracking * SS
        else:
            td.text((tmp.width / 2, tmp.height / 2), s, font=f, fill=(ink, ink, ink, 255), anchor="mm")
        if abs(angle) > 1e-3:
            tmp = tmp.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        # положение: считаем, что (x,y) — это центр повёрнутого текста
        # (для наклонных подписей используем anchor='mm')
        px = int(round(x * SS - tmp.width / 2))
        py = int(round(y * SS - tmp.height / 2))
        alpha = tmp.getchannel("A")
        solid = Image.new("L", tmp.size, ink)
        self.im.paste(solid, (px, py), alpha)
        return tw

    def stamp(self, cx, cy, lines, angle=-6.0, ink=28, pad_x=14, pad_y=7, kind="sansb", size=18,
              double=True, bg_ink=None):
        """Прямоугольный штамп с поворотом."""
        if isinstance(lines, str):
            lines = [lines]
        f = font(kind, size)
        tw = max(f.getlength(s) for s in lines) / SS
        asc, desc = f.getmetrics()
        lh = (asc + desc) / SS * 0.96
        bw = tw + 2 * pad_x
        bh = lh * len(lines) + 2 * pad_y
        padpx = int(18 * SS)
        tmp = Image.new("RGBA", (int(bw * SS) + 2 * padpx, int(bh * SS) + 2 * padpx), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        x0, y0 = padpx, padpx
        x1, y1 = padpx + bw * SS, padpx + bh * SS
        if bg_ink is not None:
            td.rectangle((x0, y0, x1, y1), fill=(bg_ink, bg_ink, bg_ink, 255))
        w = int(2.2 * SS)
        td.rectangle((x0, y0, x1, y1), outline=(ink, ink, ink, 255), width=w)
        if double:
            g = int(3.5 * SS)
            td.rectangle((x0 + g, y0 + g, x1 - g, y1 - g), outline=(ink, ink, ink, 255), width=max(1, int(1.2 * SS)))
        for i, s in enumerate(lines):
            td.text(((x0 + x1) / 2, y0 + pad_y * SS + lh * SS * (i + 0.5)), s, font=f,
                    fill=(ink, ink, ink, 255), anchor="mm")
        tmp = tmp.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        alpha = tmp.getchannel("A")
        solid = Image.new("L", tmp.size, ink if bg_ink is None else bg_ink)
        # если есть фон, берём картинку как есть (в ней и фон, и текст)
        px = int(round(cx * SS - tmp.width / 2))
        py = int(round(cy * SS - tmp.height / 2))
        if bg_ink is not None:
            rgb = tmp.convert("RGB")
            # все каналы равны; переводим в L
            gray = tmp.getchannel("R")
            self.im.paste(gray, (px, py), alpha)
        else:
            self.im.paste(solid, (px, py), alpha)

    # --- финал -------------------------------------------------------------
    def finish(self):
        im = self.im.resize((W, H), Image.Resampling.LANCZOS)
        if self.paper:
            im = ImageChops.multiply(im, PAPER)
        return im


# ---------------------------------------------------------------------------
# Мелкие рисованные иконки
# ---------------------------------------------------------------------------

def icon_laptop(c: Canvas, cx, cy, s=1.0, ink=22, seed=1, label=None):
    """Ноутбук: экран и основание. (cx, cy) — центр экрана."""
    w, h = 78 * s, 50 * s
    c.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, r=6 * s, fill=245, ink=ink, width=2.4, seed=seed, wobble=1.0)
    c.rect(cx - w / 2 + 7 * s, cy - h / 2 + 7 * s, cx + w / 2 - 7 * s, cy + h / 2 - 7 * s, r=2,
           ink=mix(ink, 255, 0.55), width=1.3, seed=seed + 2, wobble=0.5)
    # строчки на экране
    for i in range(3):
        yy = cy - 9 * s + i * 8 * s
        c.line([(cx - w / 2 + 15 * s, yy), (cx + w / 2 - (17 + 7 * i) * s, yy)],
               width=1.6, ink=mix(ink, 255, 0.45), seed=seed + 10 + i, wobble=0.4)
    # основание
    c.rect(cx - w / 2 - 12 * s, cy + h / 2 + 1 * s, cx + w / 2 + 12 * s, cy + h / 2 + 9 * s, r=3 * s,
           fill=232, ink=ink, width=2.2, seed=seed + 4, wobble=0.7)
    c.line([(cx - 8 * s, cy + h / 2 + 5 * s), (cx + 8 * s, cy + h / 2 + 5 * s)], width=1.6,
           ink=mix(ink, 255, 0.4), seed=seed + 5, wobble=0.3)


def icon_server(c: Canvas, cx, cy, s=1.0, ink=22, seed=1):
    """Стойка сервера из трёх полок."""
    w, h = 64 * s, 62 * s
    c.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, r=5 * s, fill=245, ink=ink, width=2.4, seed=seed, wobble=1.0)
    for i in range(3):
        yy = cy - h / 2 + 9 * s + i * 18 * s
        c.line([(cx - w / 2 + 5 * s, yy + 8 * s), (cx + w / 2 - 5 * s, yy + 8 * s)], width=1.3,
               ink=mix(ink, 255, 0.55), seed=seed + 10 + i, wobble=0.3)
        c.circle(cx + w / 2 - 13 * s, yy + 3 * s, 2.6 * s, fill=ink, ink=ink, width=0.6, seed=seed + 20 + i, wobble=0.2)
        c.line([(cx - w / 2 + 10 * s, yy + 3 * s), (cx + w / 2 - 27 * s, yy + 3 * s)], width=1.8,
               ink=mix(ink, 255, 0.35), seed=seed + 30 + i, wobble=0.3)


def icon_relay(c: Canvas, cx, cy, s=1.0, ink=22, seed=1, label=None):
    """Небольшой узел-ретранслятор: коробка с антенной."""
    w, h = 56 * s, 42 * s
    c.rect(cx - w / 2, cy - h / 2 + 4 * s, cx + w / 2, cy + h / 2 + 4 * s, r=5 * s, fill=245, ink=ink, width=2.4, seed=seed, wobble=1.0)
    # антенна
    c.line([(cx - 12 * s, cy - h / 2 + 4 * s), (cx - 12 * s, cy - h / 2 - 10 * s)], width=2.2, ink=ink, seed=seed + 1, wobble=0.5)
    c.line([(cx - 19 * s, cy - h / 2 - 10 * s), (cx - 5 * s, cy - h / 2 - 10 * s)], width=2.2, ink=ink, seed=seed + 2, wobble=0.5)
    # стрелки внутри
    for i in range(2):
        yy = cy - 4 * s + i * 12 * s
        c.line([(cx - 15 * s, yy), (cx + 13 * s, yy)], width=1.8, ink=mix(ink, 255, 0.35), seed=seed + 10 + i, wobble=0.4)
        c.line([(cx + 7 * s, yy - 4 * s), (cx + 13 * s, yy), (cx + 7 * s, yy + 4 * s)], width=1.8,
               ink=mix(ink, 255, 0.35), seed=seed + 20 + i, wobble=0.25)
    c.circle(cx + 18 * s, cy - 10 * s, 2.6 * s, fill=ink, ink=ink, width=0.5, seed=seed + 30, wobble=0.2)


def icon_lock(c: Canvas, cx, cy, s=1.0, ink=22, open_amt=0.0, seed=1, fill=245):
    """Замок. open_amt: 0 — закрыт, 1 — дужка поднята."""
    bw, bh = 44 * s, 34 * s
    # дужка
    lift = 13 * s * clamp(open_amt)
    arc_cx, arc_cy = cx, cy - bh / 2 - 14 * s
    pts = []
    for i in range(19):
        a = math.pi + math.pi * i / 18
        pts.append((arc_cx + 15 * s * math.cos(a), arc_cy + 16 * s * math.sin(a) - lift))
    pts.append((arc_cx + 15 * s, cy - bh / 2 + 2 * s - lift))
    pts.insert(0, (arc_cx - 15 * s, cy - bh / 2 + 2 * s - lift))
    c.line(pts, width=4.4 * s, ink=ink, seed=seed, wobble=0.55)
    # корпус
    c.rect(cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2, r=6 * s, fill=fill, ink=ink, width=2.6, seed=seed + 5, wobble=0.8)
    # скважина
    c.circle(cx, cy - 2 * s, 4.2 * s, fill=ink, ink=ink, width=0.6, seed=seed + 7, wobble=0.3)
    c.line([(cx, cy + 1 * s), (cx, cy + 10 * s)], width=3.6 * s, ink=ink, seed=seed + 8, wobble=0.2)


def icon_key(c: Canvas, cx, cy, s=1.0, ink=22, fill=None, seed=1, angle=0.0):
    """Ключ: колечко слева, стержень вправо. angle в градусах."""
    # рисуем в локальных координатах, потом поворачиваем
    def rot(x, y):
        a = math.radians(angle)
        return (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))
    r = 9 * s
    # кольцо
    ring = []
    for i in range(25):
        a = 2 * math.pi * i / 24
        ring.append(rot(-24 * s + r * math.cos(a), r * math.sin(a)))
    c.dashed(ring, dash=5 * s, gap=0.1, width=6.0 * s, ink=ink, seed=seed, wobble=0.35) if False else c.line(ring, width=5.2 * s, ink=ink, seed=seed, wobble=0.5)
    # дырка в кольце (белым)
    hole = []
    for i in range(15):
        a = 2 * math.pi * i / 14
        hole.append(rot(-24 * s + 3.6 * s * math.cos(a), 3.6 * s * math.sin(a)))
    c.line(hole, width=4.0 * s, ink=fill if fill is not None else 255, seed=seed + 1, wobble=0.2)
    # стержень
    c.line([rot(-15 * s, 0), rot(20 * s, 0)], width=4.6 * s, ink=ink, seed=seed + 2, wobble=0.45)
    # зубцы
    c.line([rot(12 * s, 0), rot(12 * s, 8 * s)], width=3.6 * s, ink=ink, seed=seed + 3, wobble=0.2)
    c.line([rot(19 * s, 0), rot(19 * s, 7 * s)], width=3.6 * s, ink=ink, seed=seed + 4, wobble=0.2)


def icon_envelope(c: Canvas, cx, cy, w, h, ink=22, fill=246, seed=1, label=None, label_kind="mono",
                  label_size=18, stroke=2.3, hatch=False, wobble=1.0):
    c.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, r=7, fill=fill, ink=ink, width=stroke, seed=seed,
           wobble=wobble, hatch=hatch, hatch_gap=6, hatch_ink=210)
    if label:
        c.text(cx, cy, label, kind=label_kind, size=label_size, ink=ink, anchor="mm", bg=None)


def icon_eye(c: Canvas, cx, cy, s=1.0, ink=22, crossed=False, seed=1):
    pts_top = [(cx - 24 * s, cy), (cx - 10 * s, cy - 11 * s), (cx, cy - 13 * s), (cx + 10 * s, cy - 11 * s), (cx + 24 * s, cy)]
    pts_bot = [(cx + 24 * s, cy), (cx + 10 * s, cy + 11 * s), (cx, cy + 13 * s), (cx - 10 * s, cy + 11 * s), (cx - 24 * s, cy)]
    c.line(pts_top, width=2.2, ink=ink, seed=seed, wobble=0.5)
    c.line(pts_bot, width=2.2, ink=ink, seed=seed + 1, wobble=0.5)
    c.circle(cx, cy, 6.5 * s, fill=245, ink=ink, width=2.0, seed=seed + 2, wobble=0.35)
    c.circle(cx, cy, 2.6 * s, fill=ink, ink=ink, width=0.4, seed=seed + 3, wobble=0.1)
    if crossed:
        c.line([(cx - 22 * s, cy + 16 * s), (cx + 22 * s, cy - 16 * s)], width=3.0, ink=ink, seed=seed + 4, wobble=0.6)


def icon_check(c: Canvas, cx, cy, s=1.0, ink=22, seed=1, width=3.0):
    c.line([(cx - 9 * s, cy), (cx - 2 * s, cy + 7 * s), (cx + 11 * s, cy - 9 * s)], width=width, ink=ink, seed=seed, wobble=0.5)


def icon_cross(c: Canvas, cx, cy, s=1.0, ink=22, seed=1, width=3.0):
    c.line([(cx - 8 * s, cy - 8 * s), (cx + 8 * s, cy + 8 * s)], width=width, ink=ink, seed=seed, wobble=0.5)
    c.line([(cx + 8 * s, cy - 8 * s), (cx - 8 * s, cy + 8 * s)], width=width, ink=ink, seed=seed + 1, wobble=0.5)


def icon_tag(c: Canvas, x, y, text, kind="mono", size=16, pad_x=8, pad_y=4, ink=24, fill=248,
             angle=0.0, anchor="lm", seed=1, stroke=1.8, r=5):
    """Небольшая наклейка-бирка с текстом. (x,y) — левый край или центр по anchor."""
    tw = text_width(text, kind, size)
    f = font(kind, size)
    asc, desc = f.getmetrics()
    th = (asc + desc) / SS
    bw, bh = tw + 2 * pad_x, th + 2 * pad_y
    if anchor[0] == "m":
        x0 = x - bw / 2
    elif anchor[0] == "r":
        x0 = x - bw
    else:
        x0 = x
    if anchor[1] == "m":
        y0 = y - bh / 2
    else:
        y0 = y
    c.rect(x0, y0, x0 + bw, y0 + bh, r=r, fill=fill, ink=ink, width=stroke, seed=seed, wobble=0.8)
    c.text(x0 + bw / 2, y0 + bh / 2, text, kind=kind, size=size, ink=ink, anchor="mm")
    return bw, bh


def rough_underline(c: Canvas, x0, x1, y, ink=22, seed=1, width=2.4, double=True):
    c.line([(x0, y), (x1, y + 1.5)], width=width, ink=ink, seed=seed, wobble=1.1)
    if double:
        c.line([(x0 + 8, y + 5), (x1 - 12, y + 4)], width=width * 0.65, ink=ink, seed=seed + 3, wobble=1.0)


def caption(c: Canvas, text, t, start, end, y=604, size=24, kind="hand", ink=24, fade=0.25):
    """Подпись снизу, появляется и исчезает с мягким серым переходом."""
    if t < start - 0.001 or t > end + 0.001:
        return
    # выравниваем по центру; если не влезает — чуть уменьшаем
    max_w = 930
    while text_width(text, kind, size) > max_w and size > 16:
        size -= 1
    a_in = phase(t, start, start + fade, lambda x: x)
    a_out = 1 - phase(t, end - fade, end, lambda x: x)
    g = mix(255, ink, min(a_in, a_out))
    c.text(W / 2, y, text, kind=kind, size=size, ink=g, anchor="mm")


def paper_note(c: Canvas, cx, cy, lines, angle=0.0, size=22, kind="hand", ink=24, bg=250, seed=1,
               pad_x=14, pad_y=10, align="left", line_gap=1.28, max_w=None, shadow=False):
    """Листок-заметка с наклоном: фон, текст, лёгкая рамка."""
    if isinstance(lines, str):
        lines = [lines]
    # ширина и высота
    f = font(kind, size)
    asc, desc = f.getmetrics()
    lh = (asc + desc) / SS * line_gap
    tw = max(f.getlength(s) / SS for s in lines)
    bw, bh = tw + 2 * pad_x, lh * len(lines) + 2 * pad_y
    x0, y0 = cx - bw / 2, cy - bh / 2
    # рамка и текст на временном слое, чтобы повернуть целиком
    padpx = int(22 * SS)
    tmp = Image.new("RGBA", (int(bw * SS) + 2 * padpx, int(bh * SS) + 2 * padpx), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bx0, by0 = padpx, padpx
    bx1, by1 = padpx + bw * SS, padpx + bh * SS
    if shadow:
        # серая тень-смещение
        off = int(5 * SS)
        td.rectangle((bx0 + off, by0 + off, bx1 + off, by1 + off), fill=(190, 190, 190, 255))
    td.rectangle((bx0, by0, bx1, by1), fill=(bg, bg, bg, 255), outline=(ink, ink, ink, 255), width=int(2.0 * SS))
    for i, s in enumerate(lines):
        tx = bx0 + pad_x * SS if align == "left" else (bx0 + bx1) / 2
        ty = by0 + pad_y * SS + lh * SS * i
        td.text((tx, ty), s, font=f, fill=(ink, ink, ink, 255), anchor="la" if align == "left" else "ma")
    if abs(angle) > 1e-3:
        tmp = tmp.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    px = int(round(cx * SS - tmp.width / 2))
    py = int(round(cy * SS - tmp.height / 2))
    alpha = tmp.getchannel("A")
    gray = tmp.getchannel("R")
    c.im.paste(gray, (px, py), alpha)
    return bw, bh


# ---------------------------------------------------------------------------
# Сохранение
# ---------------------------------------------------------------------------

def make_gray_palette():
    pal = Image.new("P", (1, 1))
    pal.putpalette([v for i in range(256) for v in (i, i, i)])
    return pal


GRAY_PALETTE = make_gray_palette()


def to_gray_p_image(im: Image.Image) -> Image.Image:
    """Перевод в палитру из 256 чистых серых оттенков (R=G=B)."""
    return im.convert("L").quantize(palette=GRAY_PALETTE, dither=Image.Dither.NONE)


def save_gif(frames, path, fps=20, optimize=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pframes = [to_gray_p_image(f) for f in frames]
    pframes[0].save(path, save_all=True, append_images=pframes[1:], duration=int(round(1000 / fps)),
                    loop=0, optimize=optimize, disposal=1)
    return path


def save_frames(frames, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(frames):
        f.save(out_dir / f"frame_{i:04d}.png")
