"""Обложка статьи в стиле гифок: бумага, тушь, рукописный шрифт.

Размер — 1200×630 (обложка для Хабра и превью сайта).
Движок тот же, что и у GIF: двойной суперсэмплинг, только серые оттенки.

Компоновка: бумажный лист в рамке, крупный заголовок с чёрной плашкой,
подпись «TLS 1.3 · WireGuard · Tor» и три карточки-кадра в ряд:
TLS (замок и сертификат), WireGuard (два пира и туннель), Tor (три узла).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sketch  # noqa: E402
from sketch import (  # noqa: E402
    Canvas, text_width, font, icon_lock, icon_laptop, icon_server, icon_relay, icon_tag,
)

# Переключаем холст на размер обложки до создания Canvas и бумаги.
sketch.W, sketch.H = 1200, 630
sketch.PAPER = sketch.make_paper()

OUT = Path(__file__).resolve().parent.parent / "cover.png"


def card_frame(c: Canvas, x0: float, y0: float, x1: float, y1: float, seed: int):
    """Карточка-кадр: серая жёсткая тень, белый лист, рамка от руки."""
    c.rect(x0 + 6, y0 + 6, x1 + 6, y1 + 6, r=10, fill=198, ink=198, width=0, seed=seed, wobble=1.1)
    c.rect(x0, y0, x1, y1, r=10, fill=252, ink=26, width=2.4, seed=seed + 1, wobble=0.9)


def build() -> "object":
    c = Canvas()

    # --- рамка листа -------------------------------------------------------
    c.rect(26, 22, 1174, 608, r=16, fill=None, ink=26, width=2.6, seed=900, wobble=1.1)
    c.rect(36, 32, 1164, 598, r=10, fill=None, ink=175, width=1.2, seed=901, wobble=0.7)

    # --- верхняя строка и штамп -------------------------------------------
    c.text(58, 46, "БЛОКНОТ  /  ОБЛОЖКА СТАТЬИ  ·  № 3", kind="mono", size=15, ink=120)
    c.stamp(1094, 56, "0 ЦВЕТА", angle=5, ink=42, size=16, pad_x=11, pad_y=5)

    # --- заголовок в две строки, по центру ---------------------------------
    size = 96
    w_sp = text_width("спрятать", "hand", size)
    w_tr = text_width("трафик", "hand", size)
    gap = 26
    x_block = (1200 + 12 - w_sp - gap - w_tr) / 2  # 12 — левый выступ плашки

    y1 = 74
    y2 = y1 + round(size * 1.27)  # 196

    c.text(600, y1, "Три способа", kind="hand", size=size, ink=20, anchor="ma")
    # «спрятать» — белым на чёрной плашке, как mark на странице
    c.text(x_block, y2, "спрятать", kind="hand", size=size, ink=246,
           bg=26, bg_ink=26, pad=12)
    c.text(x_block + w_sp + gap, y2, "трафик", kind="hand", size=size, ink=20)

    asc, desc = font("hand", size).getmetrics()
    fh = (asc + desc) / sketch.SS
    block_bottom = y2 + fh + 12 * 0.45

    # --- подпись под заголовком -------------------------------------------
    sub_y = block_bottom + 30
    c.text(600, sub_y, "TLS 1.3  ·  WireGuard  ·  Tor", kind="mono", size=22, ink=58, anchor="mm")

    # --- три карточки-кадра в ряд -----------------------------------------
    card_top = 356
    card_bottom = 568
    card_w = 344
    gap_x = 22
    margin = (1200 - (3 * card_w + 2 * gap_x)) / 2  # 62
    xs = [(margin + i * (card_w + gap_x), margin + i * (card_w + gap_x) + card_w) for i in range(3)]
    cy = card_top + 108   # центр сцены
    cap_y = card_top + 178

    # ===== 01. TLS =========================================================
    x0, x1 = xs[0]
    cx = (x0 + x1) / 2
    card_frame(c, x0, card_top, x1, card_bottom, seed=950)
    c.text(x0 + 16, card_top + 12, "01 / TLS 1.3", kind="mono", size=13, ink=120)
    c.stamp(x1 - 46, card_top + 28, "1 RTT", angle=-4, ink=58, size=12, pad_x=7, pad_y=4)
    icon_laptop(c, x0 + 72, cy, s=0.6, seed=951)
    icon_server(c, x1 - 72, cy, s=0.62, seed=952)
    icon_lock(c, cx, cy + 2, s=0.8, seed=953)
    c.arrow((x0 + 102, cy - 4), (cx - 30, cy - 4), width=2.2, ink=34, seed=954, wobble=0.5, head=9)
    c.arrow((cx + 30, cy - 4), (x1 - 102, cy - 4), width=2.2, ink=34, seed=955, wobble=0.5, head=9)
    c.text(cx, cap_y, "замок и сертификат", kind="hand", size=24, ink=24, anchor="mm")

    # ===== 02. WireGuard ====================================================
    x0, x1 = xs[1]
    cx = (x0 + x1) / 2
    card_frame(c, x0, card_top, x1, card_bottom, seed=960)
    c.text(x0 + 16, card_top + 12, "02 / WireGuard", kind="mono", size=13, ink=120)
    c.stamp(x1 - 42, card_top + 28, "UDP", angle=-4, ink=58, size=12, pad_x=8, pad_y=4)
    icon_laptop(c, x0 + 72, cy, s=0.6, seed=961)
    icon_server(c, x1 - 72, cy, s=0.62, seed=962)
    c.arrow((x0 + 102, cy), (x1 - 102, cy), width=2.3, ink=30, seed=963, wobble=0.5, head=10)
    icon_tag(c, cx, cy - 26, "UDP 51820", kind="mono", size=12.5, pad_x=6, pad_y=3,
             ink=30, fill=252, anchor="mm", seed=964, stroke=1.6)
    c.text(cx, cap_y, "два пира, один круг", kind="hand", size=24, ink=24, anchor="mm")

    # ===== 03. Tor ==========================================================
    x0, x1 = xs[2]
    cx = (x0 + x1) / 2
    card_frame(c, x0, card_top, x1, card_bottom, seed=970)
    c.text(x0 + 16, card_top + 12, "03 / Tor", kind="mono", size=13, ink=120)
    c.stamp(x1 - 50, card_top + 28, "3 HOPS", angle=-4, ink=58, size=12, pad_x=7, pad_y=4)
    nodes = [(x0 + 74, "Guard"), (cx, "Middle"), (x1 - 74, "Exit")]
    for i, (nx, name) in enumerate(nodes):
        icon_relay(c, nx, cy, s=0.6, seed=971 + i * 3)
        c.text(nx, cy + 27, name, kind="mono", size=10.5, ink=105, anchor="mm")
    c.arrow((x0 + 95, cy), (cx - 22, cy), width=2.2, ink=32, seed=980, wobble=0.4, head=8)
    c.arrow((cx + 22, cy), (x1 - 95, cy), width=2.2, ink=32, seed=981, wobble=0.4, head=8)
    c.text(cx, cap_y, "три узла, три слоя", kind="hand", size=24, ink=24, anchor="mm")

    return c.finish()


def main():
    im = build()
    im.save(OUT)
    print("saved", OUT, im.size, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
