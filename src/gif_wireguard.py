"""Гифка 2: WireGuard — один round-trip и UDP-туннель."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sketch import (  # noqa: E402
    Canvas, W, phase, clamp, mix, smooth, lerp, text_width,
    icon_laptop, icon_server, icon_key, icon_check, icon_tag, caption,
    save_gif, font,
)

DURATION = 9.6
FPS = 20

CX_A, CX_B = 110, 890
Y_PIPE_TOP, Y_PIPE_BOT = 266, 370
Y_PIPE = 318


def header(c: Canvas, t: float):
    c.text(48, 22, "БЛОКНОТ  /  РИСУНОК 02", kind="mono", size=16, ink=95)
    c.text(46, 42, "WireGuard: один круг — и туннель готов", kind="hand", size=45, ink=18)
    c.line([(48, 101), (952, 102)], width=2.0, ink=28, seed=201, wobble=0.9)
    c.stamp(898, 61, "1 RTT", angle=-4, ink=42, size=17, pad_x=14, pad_y=5)


def pipe(c: Canvas):
    top = [(195, Y_PIPE_TOP), (500, Y_PIPE_TOP - 1), (805, Y_PIPE_TOP + 1)]
    bot = [(195, Y_PIPE_BOT + 1), (500, Y_PIPE_BOT), (805, Y_PIPE_BOT - 1)]
    c.line(top, width=2.8, ink=24, seed=211, wobble=1.0)
    c.line(bot, width=2.8, ink=24, seed=212, wobble=1.0)
    # торцы трубы — короткие штрихи
    c.line([(195, Y_PIPE_TOP), (195, Y_PIPE_BOT + 1)], width=2.8, ink=24, seed=213, wobble=0.6)
    c.line([(805, Y_PIPE_TOP + 1), (805, Y_PIPE_BOT - 1)], width=2.8, ink=24, seed=214, wobble=0.6)
    # лёгкая штриховка у нижней стенки, чтобы труба читалась как труба
    c.hatch(230, Y_PIPE_BOT - 9, 770, Y_PIPE_BOT - 3, gap=11, ink=205, width=1.1, seed=215)
    # подпись на верхней стенке
    c.text(500, Y_PIPE_TOP, "UDP 51820", kind="hand", size=22, ink=22, anchor="mm", bg=255, pad=8)


def packet_card(c: Canvas, cx, cy, w, lines, seed=1, h=48, fill=253, ink=22, alpha=1.0):
    """Карточка пакета: верхняя строка мелкая, нижняя крупнее."""
    ink = mix(255, ink, alpha)
    fill = mix(255, fill, alpha)
    c.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, r=6, fill=fill, ink=ink, width=2.2, seed=seed, wobble=0.7)
    # «окошко» получателя/отправителя слева
    if isinstance(lines, str):
        lines = [(lines, "mono", 18.5)]
    total = len(lines)
    for i, (txt, kind, size) in enumerate(lines):
        yy = cy - (10 if total > 1 else 0) + i * 21 + (3 if total > 1 else 0)
        c.text(cx, yy, txt, kind=kind, size=size, ink=ink, anchor="mm")


def draw_endpoint_tags(c: Canvas, t: float):
    # левый пир: Wi-Fi → LTE
    a_old = 1 - phase(t, 6.28, 6.48, smooth)
    a_new = phase(t, 6.45, 6.68, smooth)
    if a_old > 0.01:
        icon_tag(c, CX_A, 242, "Wi-Fi · 203.0.113.5:4433", kind="mono", size=12.5, pad_x=7, pad_y=3.5,
                 ink=mix(255, 24, a_old), fill=mix(255, 247, a_old), anchor="mm", seed=301)
    if a_new > 0.01:
        icon_tag(c, CX_A, 242, "LTE · 198.51.100.7:61002", kind="mono", size=12.5, pad_x=7, pad_y=3.5,
                 ink=mix(255, 24, a_new), fill=mix(255, 247, a_new), anchor="mm", seed=302)

    # правый пир: какой адрес A он сейчас знает
    b_initial = 1 - phase(t, 1.90, 2.02, smooth)
    b_wifi = phase(t, 1.92, 2.08, smooth) * (1 - phase(t, 7.42, 7.62, smooth))
    b_lte = phase(t, 7.48, 7.70, smooth)
    if b_initial > 0.01:
        icon_tag(c, CX_B, 242, "адрес A: —", kind="mono", size=12.5, pad_x=7, pad_y=3.5,
                 ink=mix(255, 24, b_initial), fill=mix(255, 247, b_initial), anchor="mm", seed=303)
    if b_wifi > 0.01:
        icon_tag(c, CX_B, 242, "адрес A: 203.0.113.5:4433", kind="mono", size=12.5, pad_x=7, pad_y=3.5,
                 ink=mix(255, 24, b_wifi), fill=mix(255, 247, b_wifi), anchor="mm", seed=304)
    if b_lte > 0.01:
        icon_tag(c, CX_B, 242, "адрес A: 198.51.100.7:61002", kind="mono", size=12.5, pad_x=7, pad_y=3.5,
                 ink=mix(255, 24, b_lte), fill=mix(255, 247, b_lte), anchor="mm", seed=305)
        # галочка «endpoint обновлён»
        a_chk = phase(t, 7.62, 7.85, smooth)
        if a_chk > 0.01:
            wtag = text_width("адрес A: 198.51.100.7:61002", "mono", 12.5) + 14
            gx = CX_B - wtag / 2 - 14
            icon_check(c, gx, 242, s=0.8, ink=mix(255, 24, a_chk), seed=306, width=2.7)


def status_line(c: Canvas, t: float):
    # 1) сервер проверил метку времени
    a = phase(t, 1.93, 2.10, smooth) * (1 - phase(t, 2.30, 2.48, smooth))
    if a > 0.01:
        ink = mix(255, 24, a)
        icon_check(c, 330, 397, s=0.85, ink=ink, seed=311, width=2.7)
        c.text(348, 397, "метка времени новее прошлой", kind="hand", size=23, ink=ink, anchor="lm")
    # 2) ключи готовы
    a = phase(t, 3.38, 3.56, smooth) * (1 - phase(t, 3.95, 4.10, smooth))
    if a > 0.01:
        ink = mix(255, 24, a)
        icon_check(c, 258, 397, s=0.85, ink=ink, seed=312, width=2.7)
        c.text(276, 397, "оба вывели одинаковые ключи — можно слать данные", kind="hand", size=23, ink=ink, anchor="lm")
        # два ключа в центре трубы
        kink = mix(255, 26, a)
        icon_key(c, 432, Y_PIPE, s=0.85, ink=kink, seed=313, angle=0)
        c.text(478, Y_PIPE, "K↑", kind="mono", size=19, ink=kink, anchor="lm")
        icon_key(c, 545, Y_PIPE, s=0.85, ink=kink, seed=314, angle=0)
        c.text(591, Y_PIPE, "K↓", kind="mono", size=19, ink=kink, anchor="lm")
    # 3) постоянная техническая строка
    a = phase(t, 4.28, 4.60, smooth)
    if a > 0.01:
        c.text(500, 397, "Noise_IKpsk2  ·  X25519  ·  BLAKE2s  ·  ChaCha20-Poly1305", kind="mono", size=16.5,
               ink=mix(255, 78, a), anchor="mm")


def kdf_block(c: Canvas, t: float):
    a = phase(t, 4.40, 4.80, smooth)
    if a <= 0.01:
        return
    ink = mix(255, 24, a)
    sub = mix(255, 58, a)
    frame = mix(255, 46, a)
    c.rect(132, 430, 868, 506, r=8, fill=251, ink=frame, width=1.8, seed=321, wobble=1.0)
    c.text(500, 444, "если совсем упростить:", kind="hand", size=21, ink=sub, anchor="mm")
    c.text(500, 469, "K = KDF( ee, es, se, ss, PSK )", kind="mono", size=19.5, ink=ink, anchor="mm")
    c.text(500, 493, "ee = DH(e_A,e_B)  ·  es = DH(e_A,s_B)  ·  se = DH(s_A,e_B)  ·  ss = DH(s_A,s_B)",
           kind="hand", size=19.0, ink=sub, anchor="mm")


def draw_notes(c: Canvas, t: float):
    # правая заметка: AllowedIPs (стрелку рисуем сами — в рукописном шрифте нет «→»)
    a = phase(t, 4.75, 5.05, smooth)
    if a > 0.01:
        ink = mix(255, 24, a)
        left_txt = "AllowedIPs: 10.0.0.2/32"
        right_txt = "пир A"
        w1 = text_width(left_txt, "hand", 22)
        w2 = text_width(right_txt, "hand", 22)
        arrow_w, gap = 27, 9
        total = w1 + gap + arrow_w + gap + w2
        x0 = 935 - total
        c.text(x0, 536, left_txt, kind="hand", size=22, ink=ink, anchor="lm")
        ax0 = x0 + w1 + gap
        ax1 = ax0 + arrow_w
        c.arrow((ax0, 533), (ax1, 533), width=2.2, ink=ink, seed=330, wobble=0.35, head=7.5)
        c.text(ax1 + gap, 536, right_txt, kind="hand", size=22, ink=ink, anchor="lm")
        icon_check(c, x0 - 18, 535, s=0.85, ink=ink, seed=331, width=2.8)
    # левая заметка: ре-ключ
    a = phase(t, 5.15, 5.45, smooth)
    if a > 0.01:
        ink = mix(255, 24, a)
        icon_key(c, 70, 536, s=0.72, ink=ink, seed=332, angle=-22)
        c.text(118, 536, "ре-key примерно каждые 2 минуты", kind="hand", size=22, ink=ink, anchor="lm")


def render(t: float) -> Image.Image:
    c = Canvas()
    header(c, t)

    # --- пиры и их ключи ----------------------------------------------------
    icon_laptop(c, CX_A, 146, s=0.9, seed=401)
    c.text(CX_A, 193, "пир A · ноутбук", kind="hand", size=24, ink=22, anchor="mm")
    icon_server(c, CX_B, 146, s=0.9, seed=402)
    c.text(CX_B, 193, "пир B · VPS", kind="hand", size=24, ink=22, anchor="mm")

    c.text(CX_A, 222, "pub A: 3xQ7…", kind="mono", size=15.5, ink=58, anchor="mm")
    c.text(CX_B, 222, "pub B: 9kLm…", kind="mono", size=15.5, ink=58, anchor="mm")
    draw_endpoint_tags(c, t)

    # --- труба --------------------------------------------------------------
    pipe(c)

    # --- msg1 ---------------------------------------------------------------
    p1 = phase(t, 0.85, 1.85, smooth)
    draw1 = t >= 0.82
    if draw1:
        # карточка стартует у левого пира, едет до правого
        x = lerp(192, 808, p1)
        alpha = 1.0
        if t > 1.80:
            alpha = 1 - phase(t, 1.84, 1.98, smooth)
        if alpha > 0.01:
            packet_card(c, x, Y_PIPE, 352, [("msg1 · 148 Б", "mono", 14.0), ("e_A, [s_A], [t]", "mono", 19.0)],
                        seed=411, alpha=alpha, h=52)

    # --- msg2 ---------------------------------------------------------------
    p2 = phase(t, 2.18, 3.30, smooth)
    if 2.18 <= t <= 3.42:
        x = lerp(808, 192, p2)
        alpha = 1.0 if t < 3.30 else 1 - phase(t, 3.30, 3.42, smooth)
        if alpha > 0.01:
            packet_card(c, x, Y_PIPE, 300, [("msg2 · 92 Б", "mono", 14.0), ("e_B, [пусто]", "mono", 19.0)],
                        seed=421, alpha=alpha, h=52)

    # --- данные -------------------------------------------------------------
    # (время старта, счётчик, пометка нового адреса)
    schedule = [
        (4.10, 0, False),
        (4.98, 1, False),
        (5.86, 2, False),
        (6.78, 3, True),
        (7.66, 4, True),
        (8.54, 5, True),
    ]
    TRAVEL = 0.82
    for start, ctr, new_addr in schedule:
        if start <= t <= start + TRAVEL + 0.12:
            prog = phase(t, start, start + TRAVEL, smooth)
            x = lerp(192, 808, prog)
            alpha = 1.0
            if t > start + TRAVEL:
                alpha = 1 - phase(t, start + TRAVEL, start + TRAVEL + 0.12, smooth)
            if alpha > 0.01:
                top = f"UDP · counter {ctr} · ChaCha20-Poly1305 + tag"
                if new_addr:
                    top = f"UDP · counter {ctr} · с нового адреса"
                packet_card(c, x, Y_PIPE, 380, [(top, "mono", 13.0), ("10.0.0.2  →  10.0.0.1", "mono", 19.0)],
                            seed=430 + ctr, alpha=alpha, h=50)

    status_line(c, t)
    kdf_block(c, t)
    draw_notes(c, t)

    # --- подписи -------------------------------------------------------------
    a = phase(t, 0.0, 0.35, smooth) * (1 - phase(t, 0.75, 0.95, smooth))
    if a > 0.01:
        c.text(W / 2, 609, "WireGuard: два пира, один UDP-туннель и никаких сертификатов.",
               kind="hand", size=24, ink=mix(255, 22, a), anchor="mm")
    caption(c, "1. Инициатор шлёт msg1: эфемерный ключ, статический ключ и метку времени.", t, 0.95, 2.20, y=609)
    caption(c, "2. Сервер отвечает msg2. Один круг — и транспортные ключи готовы.", t, 2.20, 4.12, y=609)
    caption(c, "3. Внутренний IP-пакет: ChaCha20-Poly1305, счётчик и 16 байт тега.", t, 4.12, 6.30, y=609)
    caption(c, "4. Тот же ключ пришёл с нового адреса — endpoint обновлён, сессия жива.", t, 6.30, 8.02, y=609)
    caption(c, "Ключи меняются примерно каждые 2 минуты, счётчики не дают повторять пакеты.", t, 8.02, 9.55, y=609)

    return c.finish()


def main():
    n = int(round(DURATION * FPS))
    frames = [render(i / FPS) for i in range(n)]
    out = Path(__file__).resolve().parent.parent / "gifs" / "wireguard.gif"
    save_gif(frames, out, fps=FPS)
    print("saved", out, out.stat().st_size)


if __name__ == "__main__":
    main()
