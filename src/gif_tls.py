"""Гифка 1: TLS 1.3 — рукопожатие за один round-trip."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

from sketch import (  # noqa: E402
    Canvas, W, H, phase, clamp, mix, smooth, lerp, text_width,
    icon_laptop, icon_server, icon_lock, icon_check, icon_envelope,
    icon_cross, icon_key, rough_underline, caption, save_gif, save_frames,
    font,
)

DURATION = 9.6
FPS = 20

X_CLIENT = 122
X_SERVER = 878
Y_ACTOR = 158

Y1 = 250
Y2 = 304
Y2B = 382
Y3 = 442
Y4 = 500
Y5 = 542


def header(c: Canvas, t: float):
    c.text(48, 22, "БЛОКНОТ  /  РИСУНОК 01", kind="mono", size=16, ink=95)
    c.text(46, 42, "TLS 1.3: три стрелки и один замок", kind="hand", size=45, ink=18)
    c.line([(48, 101), (952, 102)], width=2.0, ink=28, seed=101, wobble=0.9)
    c.stamp(893, 61, "RFC 8446", angle=-5, ink=42, size=17, pad_x=12, pad_y=5)


def moving_note(c: Canvas, x, y, w=36, h=24, seed=1):
    """Маленький «пакет», который едет по стрелке."""
    c.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, r=4, fill=255, ink=22, width=2.0, seed=seed, wobble=0.5)
    c.line([(x - w / 2 + 6, y - 3), (x + w / 2 - 7, y - 3)], width=1.4, ink=95, seed=seed + 1, wobble=0.25)
    c.line([(x - w / 2 + 6, y + 3), (x + w / 2 - 13, y + 3)], width=1.4, ink=95, seed=seed + 2, wobble=0.25)


def moving_cipher(c: Canvas, x, y, alpha=1.0, seed=1):
    """Три серых блока шифртекста."""
    ink = mix(255, 28, alpha)
    fill = mix(255, 218, alpha)
    for i, lab in enumerate(("9f3a", "c17e", "4b01")):
        cx = x + (i - 1) * 46
        c.rect(cx - 20, y - 11, cx + 20, y + 11, r=4, fill=fill, ink=ink, width=1.9, seed=seed + i * 3, wobble=0.5)
        c.text(cx, y - 1, lab, kind="mono", size=13, ink=ink, anchor="mm")


def render(t: float) -> "Image.Image":
    c = Canvas()
    header(c, t)

    # --- действующие лица --------------------------------------------------
    icon_laptop(c, X_CLIENT, Y_ACTOR, s=0.95, seed=11)
    c.text(X_CLIENT, 201, "клиент", kind="hand", size=25, ink=22, anchor="mm")
    icon_server(c, X_SERVER, Y_ACTOR, s=0.98, seed=21)
    c.text(X_SERVER, 201, "сервер", kind="hand", size=25, ink=22, anchor="mm")

    # пунктирные линии жизни
    c.dashed([(X_CLIENT, 220), (X_CLIENT, 564)], dash=8, gap=7, width=1.5, ink=125, seed=31, wobble=0.4)
    c.dashed([(X_SERVER, 220), (X_SERVER, 564)], dash=8, gap=7, width=1.5, ink=125, seed=32, wobble=0.4)

    # --- замок в центре ----------------------------------------------------
    open_fly = 1.0 - phase(t, 5.25, 5.85, smooth)  # 1 — открыт, 0 — закрыт
    closed_alpha = phase(t, 5.65, 6.15, smooth)
    # лёгкие лучи-чёрточки, когда замок закрылся (обычные линии, не «неон»)
    if closed_alpha > 0.01:
        ray_ink = mix(255, 75, closed_alpha)
        for i, (dx0, dy0, dx1, dy1) in enumerate(((-52, -26, -64, -34), (52, -26, 64, -34), (-58, 4, -72, 4), (58, 4, 72, 4))):
            c.line([(500 + dx0, 158 + dy0), (500 + dx1, 158 + dy1)], width=2.3, ink=ray_ink, seed=70 + i, wobble=0.4)
    icon_lock(c, 500, 160, s=0.92, ink=22, open_amt=open_fly, seed=41)
    lab_open = "рукопожатие"
    lab_closed = "канал зашифрован"
    a1 = 1.0 - phase(t, 5.45, 5.8, smooth)
    a2 = phase(t, 5.75, 6.15, smooth)
    if a1 > 0.01:
        c.text(500, 204, lab_open, kind="hand", size=23, ink=mix(255, 35, a1), anchor="mm")
    if a2 > 0.01:
        c.text(500, 204, "1 RTT · зашифровано", kind="hand", size=23, ink=mix(255, 35, a2), anchor="mm")

    # --- полёт 1: ClientHello + key_share ---------------------------------
    p1 = phase(t, 0.95, 2.05, smooth)
    if p1 > 0:
        c.arrow((X_CLIENT + 30, Y1), (X_SERVER - 32, Y1), width=2.6, ink=22, seed=111, wobble=0.9, progress=p1)
        lab1 = "ClientHello + key_share"
        a = phase(t, 0.95, 1.25, smooth)
        c.text(500, Y1 - 24, lab1, kind="mono", size=19, ink=mix(255, 24, a), anchor="mm")
        if 0 < p1 < 1:
            px = lerp(X_CLIENT + 30, X_SERVER - 32, p1)
            moving_note(c, px, Y1, seed=121)

    # --- полёт 2a: ServerHello + key_share ---------------------------------
    p2 = phase(t, 2.55, 3.55, smooth)
    if p2 > 0:
        c.arrow((X_SERVER - 30, Y2), (X_CLIENT + 32, Y2), width=2.6, ink=22, seed=131, wobble=0.9, progress=p2)
        a = phase(t, 2.55, 2.88, smooth)
        c.text(500, Y2 - 24, "ServerHello + key_share", kind="mono", size=19, ink=mix(255, 24, a), anchor="mm")
        if 0 < p2 < 1:
            px = lerp(X_SERVER - 30, X_CLIENT + 32, p2)
            moving_note(c, px, Y2, seed=132)

    # --- полёт 2b: Certificate + CertificateVerify + Finished --------------
    p2b = phase(t, 2.55, 3.9, smooth)
    if p2b > 0:
        c.arrow((X_SERVER - 30, Y2B), (X_CLIENT + 32, Y2B), width=2.6, ink=22, seed=141, wobble=0.9, progress=p2b)
        a = phase(t, 2.55, 2.95, smooth)
        c.text(500, Y2B - 25, "Certificate + CertificateVerify + Finished", kind="mono", size=17.5,
               ink=mix(255, 24, a), anchor="mm")
        if 0 < p2b < 1:
            px = lerp(X_SERVER - 30, X_CLIENT + 32, p2b)
            icon_envelope(c, px, Y2B, 42, 27, ink=22, fill=255, seed=142, stroke=2.0)
            c.line([(px - 21, Y2B - 13), (px, Y2B + 1), (px + 21, Y2B - 13)], width=1.6, ink=80, seed=143, wobble=0.3)

    # --- проверка сертификата ----------------------------------------------
    a_check = phase(t, 3.95, 4.3, smooth)
    if a_check > 0.01:
        ink = mix(255, 24, a_check)
        icon_check(c, 164, 404, s=0.95, ink=ink, seed=151, width=3.0)
        c.text(181, 404, "сертификат и подпись — ок", kind="hand", size=22, ink=ink, anchor="lm")
        if t > 5.3:
            # после проверки — маленькая пометка про эфемерные ключи
            a_key = phase(t, 5.6, 6.0, smooth)
            if a_key > 0.01:
                c.text(820, 404, "секрет = ECDH(a, B) = ECDH(b, A)", kind="hand", size=20,
                       ink=mix(255, 55, a_key), anchor="rm")

    # --- полёт 3: Finished --------------------------------------------------
    p3 = phase(t, 4.55, 5.55, smooth)
    if p3 > 0:
        c.arrow((X_CLIENT + 30, Y3), (X_SERVER - 32, Y3), width=2.6, ink=22, seed=161, wobble=0.9, progress=p3)
        a = phase(t, 4.55, 4.88, smooth)
        c.text(500, Y3 - 24, "Finished", kind="mono", size=19, ink=mix(255, 24, a), anchor="mm")
        if 0 < p3 < 1:
            px = lerp(X_CLIENT + 30, X_SERVER - 32, p3)
            moving_note(c, px, Y3, seed=162)

    # --- полёт 4: данные туда-обратно --------------------------------------
    p4 = phase(t, 5.95, 6.85, smooth)
    if p4 > 0:
        c.arrow((X_CLIENT + 30, Y4), (X_SERVER - 32, Y4), width=2.6, ink=22, seed=171, wobble=0.9, progress=p4)
        a = phase(t, 5.95, 6.25, smooth)
        c.text(500, Y4 - 24, "GET / HTTP/1.1  →  шифртекст", kind="mono", size=18.5, ink=mix(255, 24, a), anchor="mm")
        if 0 < p4 < 1:
            px = lerp(X_CLIENT + 30, X_SERVER - 32, p4)
            moving_cipher(c, px, Y4, alpha=1.0, seed=172)

    p5 = phase(t, 6.95, 7.95, smooth)
    if p5 > 0:
        c.arrow((X_SERVER - 30, Y5), (X_CLIENT + 32, Y5), width=2.6, ink=22, seed=181, wobble=0.9, progress=p5)
        a = phase(t, 6.95, 7.25, smooth)
        c.text(500, Y5 - 24, "200 OK  ←  шифртекст", kind="mono", size=18.5, ink=mix(255, 24, a), anchor="mm")
        if 0 < p5 < 1:
            px = lerp(X_SERVER - 30, X_CLIENT + 32, p5)
            moving_cipher(c, px, Y5, alpha=1.0, seed=182)

    # рукописная сноска внизу сцены (над подписью)
    a_note = phase(t, 8.0, 8.4, smooth)
    if a_note > 0.01:
        c.text(500, 572, "сертификат удостоверяет, а шифрует — общий секрет из ECDHE", kind="hand", size=22,
               ink=mix(255, 50, a_note), anchor="mm")

    # --- подписи по фазам ---------------------------------------------------
    cap1 = phase(t, 0.0, 0.35, smooth) * (1 - phase(t, 0.75, 0.95, smooth))
    if cap1 > 0.01:
        c.text(W / 2, 609, "TLS 1.3: как за один круг по проводу договориться о шифре.",
               kind="hand", size=24, ink=mix(255, 22, cap1), anchor="mm")
    caption(c, "1. Клиент шлёт ClientHello и свой эфемерный публичный ключ.", t, 0.95, 2.1, y=609)
    caption(c, "2. Сервер отвечает своим ключом, сертификатом и подписью.", t, 2.1, 3.95, y=609)
    caption(c, "3. Клиент проверил, что это точно тот сайт. Шлёт Finished.", t, 3.95, 5.65, y=609)
    caption(c, "4. Замок закрыт. Дальше HTTP едет внутри шифрованных записей.", t, 5.65, 7.0, y=609)
    caption(c, "1 RTT. Эфемерные ключи выбрасываются — старые сессии не расшифровать.", t, 7.0, 9.55, y=609)

    return c.finish()


def main():
    frames = []
    n = int(round(DURATION * FPS))
    for i in range(n):
        t = i / FPS
        frames.append(render(t))
    out = Path(__file__).resolve().parent.parent / "gifs" / "tls.gif"
    save_gif(frames, out, fps=FPS)
    print("saved", out, out.stat().st_size)


if __name__ == "__main__":
    main()
