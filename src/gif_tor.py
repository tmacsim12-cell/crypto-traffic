"""Гифка 3: Tor — цепь из трёх узлов и три слоя шифрования."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sketch import (  # noqa: E402
    Canvas, W, phase, clamp, mix, smooth, lerp, text_width,
    icon_laptop, icon_relay, icon_server, icon_key, icon_eye, icon_check, icon_tag,
    caption, save_gif,
)

DURATION = 10.9
FPS = 20

ROUTE_Y = 333
X_START = 150
X_GUARD = 300
X_MIDDLE = 500
X_EXIT = 700
X_SITE = 892
PLAIN = "GET /"
PLAIN_BACK = "200 OK"


def header(c: Canvas, t: float):
    c.text(48, 22, "БЛОКНОТ  /  РИСУНОК 03", kind="mono", size=16, ink=95)
    c.text(46, 42, "Tor: три узла, три слоя, один маршрут", kind="hand", size=45, ink=18)
    c.line([(48, 101), (952, 102)], width=2.0, ink=28, seed=501, wobble=0.9)
    c.stamp(901, 61, "3 HOPS", angle=-4, ink=42, size=17, pad_x=12, pad_y=5)


# ---------------------------------------------------------------------------
# Луковичный пакет
# ---------------------------------------------------------------------------

def layer_w(count: int, rank: int) -> float:
    """rank=0 — самый внутренний слой, rank=count-1 — внешний."""
    return 126 + 36 * rank


def layer_h(count: int, rank: int) -> float:
    return 60 + 18 * rank


def tab_x(cx: float, count: int, rank: int) -> float:
    if count <= 1:
        return cx
    rel = -1.0 + 2.0 * rank / (count - 1)  # внутренний — справа, внешний — слева
    return cx + rel * 36.0


def draw_layer(c: Canvas, cx: float, cy: float, count: int, rank: int, label: str, alpha: float = 1.0):
    if alpha <= 0.005:
        return
    w, h = layer_w(count, rank), layer_h(count, rank)
    ink = mix(255, 22, alpha)
    c.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, r=9, fill=255, ink=ink, width=2.6,
           seed=600 + int(rank) * 7 + count, wobble=1.0)


def draw_tab(c: Canvas, cx: float, cy: float, count: int, rank: int, label: str, alpha: float = 1.0):
    if alpha <= 0.005:
        return
    w, h = layer_w(count, rank), layer_h(count, rank)
    tx = tab_x(cx, count, rank)
    ty = cy - h / 2
    ink = mix(255, 22, alpha)
    fill = mix(255, 247, alpha)
    tw = text_width(label, "mono", 14.5) + 14
    th = 21
    c.rect(tx - tw / 2, ty - th / 2, tx + tw / 2, ty + th / 2, r=4, fill=fill, ink=ink, width=1.8,
           seed=640 + int(rank) * 3 + count, wobble=0.45)
    c.text(tx, ty - 0.5, label, kind="mono", size=14.5, ink=ink, anchor="mm")


def draw_plain(c: Canvas, cx: float, cy: float, text: str, alpha: float = 1.0, w: float = 90, h: float = 42):
    if alpha <= 0.005:
        return
    ink = mix(255, 22, alpha)
    fill = mix(255, 255, alpha) if alpha > 0.99 else 255
    c.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, r=7, fill=fill, ink=ink, width=2.3,
           seed=670 + len(text), wobble=0.8)
    c.text(cx, cy - 1, text, kind="mono", size=19, ink=ink, anchor="mm")


def draw_packet(c: Canvas, cx: float, cy: float, labels: tuple[int, ...], plain: str = PLAIN, alpha: float = 1.0):
    """labels — от внутреннего слоя к внешнему, например (1,2,3)."""
    n = len(labels)
    # слои снаружи внутрь
    for rank in range(n - 1, -1, -1):
        draw_layer(c, cx, cy, n, rank, f"K{labels[rank]}", alpha)
    # открытый текст в центре
    draw_plain(c, cx, cy, plain, alpha)
    # ярлычки слоёв
    for rank in range(n):
        draw_tab(c, cx, cy, n, rank, f"K{labels[rank]}", alpha)


def draw_packet_peel(c: Canvas, cx: float, cy: float, labels: tuple[int, ...], p: float,
                     plain: str = PLAIN, drop: float = 48.0, full_alpha: float = 1.0):
    """Внешний слой (labels[-1]) сползает вниз и тает; внутренности остаются."""
    p = clamp(p)
    n = len(labels)
    outer = labels[-1]
    # снятый слой — позади, чуть ниже и бледнее
    a_out = (1 - p) ** 1.25
    oy = cy + drop * p
    draw_layer(c, cx, oy, n, n - 1, f"K{outer}", a_out)
    draw_tab(c, cx, oy, n, n - 1, f"K{outer}", a_out)
    # то, что осталось внутри
    draw_packet(c, cx, cy, labels[:-1], plain=plain, alpha=full_alpha)


def draw_packet_add(c: Canvas, cx: float, cy: float, labels: tuple[int, ...], p: float,
                    plain: str = PLAIN, rise: float = 34.0):
    """Снаружи появляется новый слой (labels[-1]); p от 0 до 1."""
    p = clamp(p)
    n = len(labels)
    # новый слой едет сверху и проявляется
    oy = cy - rise * (1 - p)
    draw_layer(c, cx, oy, n, n - 1, f"K{labels[-1]}", p)
    draw_tab(c, cx, oy, n, n - 1, f"K{labels[-1]}", p)
    # старое содержимое на месте
    draw_packet(c, cx, cy, labels[:-1], plain=plain, alpha=1.0)


# ---------------------------------------------------------------------------
# Сцена
# ---------------------------------------------------------------------------

def draw_track(c: Canvas):
    # Две тонкие линии «рельсов» по всей длине маршрута
    c.line([(112, ROUTE_Y - 4), (500, ROUTE_Y - 5), (884, ROUTE_Y - 3)], width=1.7, ink=130, seed=511, wobble=0.8)
    c.line([(112, ROUTE_Y + 4), (500, ROUTE_Y + 5), (884, ROUTE_Y + 3)], width=1.7, ink=130, seed=512, wobble=0.8)


def draw_build(c: Canvas, t: float):
    # появление цепи: три стрелки, идущие слева направо
    fade = 1 - phase(t, 2.02, 2.32, smooth)
    if fade <= 0.01:
        return
    p1 = phase(t, 0.78, 1.14, smooth)
    p2 = phase(t, 1.14, 1.50, smooth)
    p3 = phase(t, 1.50, 1.88, smooth)
    ink = mix(255, 44, fade)
    if p1 > 0:
        c.arrow((120, ROUTE_Y), (X_GUARD, ROUTE_Y), width=2.5, ink=ink, seed=521, wobble=0.6, head=11, progress=p1)
    if p2 > 0:
        c.arrow((X_GUARD + 6, ROUTE_Y), (X_MIDDLE, ROUTE_Y), width=2.5, ink=ink, seed=522, wobble=0.6, head=11, progress=p2)
    if p3 > 0:
        c.arrow((X_MIDDLE + 6, ROUTE_Y), (X_EXIT, ROUTE_Y), width=2.5, ink=ink, seed=523, wobble=0.6, head=11, progress=p3)


def draw_key_badge(c: Canvas, x: float, y: float, label: str, alpha: float, seed: int):
    if alpha <= 0.01:
        return
    ink = mix(255, 22, alpha)
    fill = mix(255, 248, alpha)
    icon_key(c, x - 32, y, s=0.64, ink=ink, seed=seed, angle=0)
    icon_tag(c, x + 19, y, label, kind="mono", size=15, pad_x=7, pad_y=3.5, ink=ink, fill=fill,
             anchor="mm", seed=seed + 1, stroke=1.8)


def draw_key_badges(c: Canvas, t: float):
    fade_out = 1 - phase(t, 2.10, 2.38, smooth)
    if fade_out <= 0.01:
        return
    for x, label, start, seed in (
        (X_GUARD, "K1", 1.12, 531),
        (X_MIDDLE, "K2", 1.48, 534),
        (X_EXIT, "K3", 1.86, 537),
    ):
        a = phase(t, start, start + 0.20, smooth) * fade_out
        draw_key_badge(c, x, 252, label, a, seed)


def draw_state(c: Canvas, t: float):
    """Где пакет и что с ним в данный момент. Кортеж labels — от внутреннего слоя к внешнему."""
    # 1. перед стартом: три слоя у клиента
    if t < 2.08:
        if t >= 2.00:
            draw_packet(c, X_START, ROUTE_Y, (3, 2, 1))
        return

    # 2. клиент → Guard
    if t < 2.90:
        p = phase(t, 2.08, 2.86, smooth)
        x = lerp(X_START, X_GUARD, p)
        draw_packet(c, x, ROUTE_Y, (3, 2, 1))
        return
    # 3. Guard снимает K1
    if t < 3.20:
        p = phase(t, 2.90, 3.20, smooth)
        draw_packet_peel(c, X_GUARD, ROUTE_Y, (3, 2, 1), p)
        return
    # 4. Guard → Middle (остались K2, K3)
    if t < 3.98:
        p = phase(t, 3.24, 3.94, smooth)
        x = lerp(X_GUARD, X_MIDDLE, p)
        draw_packet(c, x, ROUTE_Y, (3, 2))
        return
    # 5. Middle снимает K2
    if t < 4.28:
        p = phase(t, 3.98, 4.28, smooth)
        draw_packet_peel(c, X_MIDDLE, ROUTE_Y, (3, 2), p)
        return
    # 6. Middle → Exit (остался K3)
    if t < 5.06:
        p = phase(t, 4.32, 5.02, smooth)
        x = lerp(X_MIDDLE, X_EXIT, p)
        draw_packet(c, x, ROUTE_Y, (3,))
        return
    # 7. Exit снимает K3 — внутри открытый GET /
    if t < 5.40:
        p = phase(t, 5.06, 5.36, smooth)
        draw_packet_peel(c, X_EXIT, ROUTE_Y, (3,), p, plain=PLAIN)
        return
    # 8. GET / идёт на сайт
    if t < 5.82:
        p = phase(t, 5.40, 5.82, smooth)
        x = lerp(X_EXIT, X_SITE, p)
        draw_plain(c, x, ROUTE_Y, PLAIN)
        return
    # 9. сайт отвечает 200 OK (маленькая пауза в 5.82–6.02)
    if t < 6.42:
        if t < 6.02:
            x = X_SITE
        else:
            x = lerp(X_SITE, X_EXIT, phase(t, 6.02, 6.42, smooth))
        draw_plain(c, x, ROUTE_Y, PLAIN_BACK)
        return
    # 10. Exit заворачивает ответ в K3
    if t < 6.70:
        p = phase(t, 6.44, 6.70, smooth)
        draw_packet_add(c, X_EXIT, ROUTE_Y, (3,), p, plain=PLAIN_BACK)
        return
    # 11. Exit → Middle (K3)
    if t < 7.18:
        p = phase(t, 6.74, 7.16, smooth)
        x = lerp(X_EXIT, X_MIDDLE, p)
        draw_packet(c, x, ROUTE_Y, (3,), plain=PLAIN_BACK)
        return
    # 12. Middle добавляет K2
    if t < 7.44:
        p = phase(t, 7.18, 7.44, smooth)
        draw_packet_add(c, X_MIDDLE, ROUTE_Y, (3, 2), p, plain=PLAIN_BACK)
        return
    # 13. Middle → Guard (K2, K3)
    if t < 7.92:
        p = phase(t, 7.48, 7.90, smooth)
        x = lerp(X_MIDDLE, X_GUARD, p)
        draw_packet(c, x, ROUTE_Y, (3, 2), plain=PLAIN_BACK)
        return
    # 14. Guard добавляет K1
    if t < 8.18:
        p = phase(t, 7.92, 8.18, smooth)
        draw_packet_add(c, X_GUARD, ROUTE_Y, (3, 2, 1), p, plain=PLAIN_BACK)
        return
    # 15. Guard → клиент
    if t < 8.78:
        p = phase(t, 8.22, 8.72, smooth)
        x = lerp(X_GUARD, X_START, p)
        draw_packet(c, x, ROUTE_Y, (3, 2, 1), plain=PLAIN_BACK)
        return
    # 16. клиент быстро снимает K1, K2, K3
    if t < 9.30:
        if t < 8.95:
            p = phase(t, 8.78, 8.95, smooth)
            draw_packet_peel(c, X_START, ROUTE_Y, (3, 2, 1), p, plain=PLAIN_BACK, drop=34)
        elif t < 9.12:
            p = phase(t, 8.95, 9.12, smooth)
            draw_packet_peel(c, X_START, ROUTE_Y, (3, 2), p, plain=PLAIN_BACK, drop=34)
        else:
            p = phase(t, 9.12, 9.29, smooth)
            draw_packet_peel(c, X_START, ROUTE_Y, (3,), p, plain=PLAIN_BACK, drop=34)
        return
    # 17. открытый ответ у клиента
    draw_plain(c, X_START, ROUTE_Y, PLAIN_BACK, w=104)


def draw_eyes_notes(c: Canvas, t: float):
    a = phase(t, 9.34, 9.72, smooth)
    if a <= 0.01:
        return
    ink = mix(255, 24, a)
    frame = mix(255, 165, a)
    fill = mix(255, 251, a)
    # три колонки: кто что видит
    cols = [
        (X_GUARD, "видит: твой IP", "не видит: куда", False, 20.5),
        (X_MIDDLE, "видит: только", "соседей по цепи", True, 20.5),
        (X_EXIT, "видит: сайт и GET /", "если это не HTTPS", False, 20.5),
    ]
    for i, (x, l1, l2, crossed, size) in enumerate(cols):
        c.rect(x - 93, 468, x + 93, 560, r=9, fill=fill, ink=frame, width=1.6, seed=700 + i, wobble=0.9)
        icon_eye(c, x, 491, s=0.72, ink=ink, crossed=crossed, seed=710 + i * 5)
        c.text(x, 519, l1, kind="hand", size=size, ink=ink, anchor="mm")
        c.text(x, 542, l2, kind="hand", size=size, ink=ink, anchor="mm")


def draw_ruler_note(c: Canvas, t: float):
    a = phase(t, 0.55, 1.0, smooth)
    if a <= 0.01:
        return
    ink = mix(255, 52, a)
    c.text(48, 524, "ячейки по 514 Б", kind="hand", size=21, ink=ink, anchor="lm")
    # пять клеток, как маленькая линейка
    for i in range(5):
        x0 = 48 + i * 27
        c.rect(x0, 541, x0 + 25, 561, r=3, fill=250, ink=mix(255, 70, a), width=1.6, seed=730 + i, wobble=0.5)
        if i % 2 == 0:
            c.line([(x0 + 6, 551), (x0 + 19, 551)], width=1.3, ink=mix(255, 130, a), seed=740 + i, wobble=0.3)
    c.text(48, 575, "лишнее — в паддинг", kind="hand", size=18, ink=mix(255, 72, a), anchor="lm")


def render(t: float) -> Image.Image:
    c = Canvas()
    header(c, t)

    # --- узлы ---------------------------------------------------------------
    icon_laptop(c, 92, 153, s=0.85, seed=551)
    c.text(92, 203, "клиент", kind="hand", size=24, ink=22, anchor="mm")

    icon_relay(c, X_GUARD, 153, s=0.9, seed=552)
    c.text(X_GUARD, 203, "Guard · вход", kind="hand", size=23, ink=22, anchor="mm")

    icon_relay(c, X_MIDDLE, 153, s=0.9, seed=553)
    c.text(X_MIDDLE, 203, "Middle", kind="hand", size=24, ink=22, anchor="mm")

    icon_relay(c, X_EXIT, 153, s=0.9, seed=554)
    c.text(X_EXIT, 203, "Exit · выход", kind="hand", size=23, ink=22, anchor="mm")

    icon_server(c, X_SITE, 153, s=0.9, seed=555)
    c.text(X_SITE, 203, "сайт", kind="hand", size=24, ink=22, anchor="mm")

    # --- маршрут, сборка цепи, ключи ---------------------------------------
    draw_track(c)
    draw_build(c, t)
    draw_key_badges(c, t)
    draw_ruler_note(c, t)

    # --- пакет --------------------------------------------------------------
    draw_state(c, t)

    # --- кто что видит ------------------------------------------------------
    draw_eyes_notes(c, t)

    # --- подписи ------------------------------------------------------------
    a = phase(t, 0.0, 0.35, smooth) * (1 - phase(t, 0.70, 0.90, smooth))
    if a > 0.01:
        c.text(W / 2, 609, "Tor: три узла, три слоя и ни одного, кто знал бы всё.",
               kind="hand", size=24, ink=mix(255, 22, a), anchor="mm")
    caption(c, "1. Клиент строит цепь: Guard — Middle — Exit. С каждым узлом свой ключ.", t, 0.90, 2.05, y=609)
    caption(c, "2. Пакет завёрнут трижды: K3 внутри, K2 посередине, K1 снаружи.", t, 2.05, 3.42, y=609)
    caption(c, "3. Guard снимает K1, Middle — K2, Exit — K3. Каждый видит только соседей.", t, 2.88, 5.82, y=609)
    caption(c, "4. Ответ сайта заворачивается обратно: сначала K3, потом K2 и K1.", t, 5.82, 8.76, y=609)
    caption(c, "5. Клиент снимает все три слоя. Целиком маршрут не знает ни один узел.", t, 8.76, 10.85, y=609)

    return c.finish()


def main():
    n = int(round(DURATION * FPS))
    frames = [render(i / FPS) for i in range(n)]
    out = Path(__file__).resolve().parent.parent / "gifs" / "tor.gif"
    save_gif(frames, out, fps=FPS)
    print("saved", out, out.stat().st_size)


if __name__ == "__main__":
    main()
