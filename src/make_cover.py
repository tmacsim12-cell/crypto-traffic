"""Обложка статьи в стиле гифок: бумага, тушь, рукописный шрифт.

Размер — 1200×630 (рекомендуемый размер обложки Хабра), но движок тот же,
что и у GIF: двойной суперсэмплинг, только серые оттенки.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sketch  # noqa: E402
from sketch import Canvas, text_width, icon_lock, rough_underline  # noqa: E402

# Переключаем холст на размер обложки до создания Canvas и бумаги.
sketch.W, sketch.H = 1200, 630
sketch.PAPER = sketch.make_paper()

OUT = Path(__file__).resolve().parent.parent / "cover.png"


def build() -> "object":
    c = Canvas()

    # --- рамки листа -------------------------------------------------------
    c.rect(30, 26, 1170, 604, r=16, fill=None, ink=26, width=2.6, seed=900, wobble=1.1)
    c.rect(42, 38, 1158, 592, r=10, fill=None, ink=175, width=1.2, seed=901, wobble=0.7)

    # --- верхняя строка ----------------------------------------------------
    c.text(66, 52, "БЛОКНОТ  /  ОБЛОЖКА СТАТЬИ  ·  № 3", kind="mono", size=16, ink=120)
    c.stamp(1098, 64, "0 ЦВЕТА", angle=5, ink=42, size=17, pad_x=12, pad_y=5)

    # --- заголовок (подгоняем размер под левую колонку) --------------------
    lines = ["Три способа", "спрятать", "трафик"]
    size = 92
    while max(text_width(s, "hand", size) for s in lines) > 560 and size > 60:
        size -= 2

    # Явные координаты строк: между рукописными строками нужен воздух
    # из-за выносных элементов (р, ф).
    y1, y2, y3 = 102, 222, 340

    c.text(66, y1, lines[0], kind="hand", size=size, ink=20)
    # средняя строка — тёмная плашка с белыми буквами, как mark на странице
    c.text(66, y2, lines[1], kind="hand", size=size, ink=246,
           bg=26, bg_ink=26, pad=13)
    c.text(66, y3, lines[2], kind="hand", size=size, ink=20)

    # --- подзаголовок ------------------------------------------------------
    sy = 446
    c.text(70, sy, "замок, туннель и луковица:", kind="hand", size=28, ink=66)
    c.text(70, sy + 37, "сначала на пальцах — потом глубже", kind="hand", size=28, ink=66)
    rough_underline(c, 70, 470, sy + 80, ink=150, seed=905, width=2.0, double=True)

    # --- нижняя служебная строка ------------------------------------------
    c.text(70, 556, "TLS 1.3   ·   WIREGUARD   ·   TOR   ·   3 ГИФКИ   ·   20 FPS",
           kind="mono", size=15, ink=125)

    # --- карточка «три системы» -------------------------------------------
    # жёсткая серая тень
    c.rect(674, 118, 1148, 508, r=14, fill=196, ink=196, width=0, seed=910, wobble=1.2)
    c.rect(664, 108, 1138, 498, r=14, fill=252, ink=28, width=2.6, seed=911, wobble=1.0)

    c.text(688, 130, "ТРИ СИСТЕМЫ — КОРОТКО", kind="mono", size=14, ink=140)
    c.stamp(1088, 133, "3 В 1", angle=-4, ink=70, size=14, pad_x=9, pad_y=4)

    # разделители строк
    for yy in (262, 372):
        c.dashed([(688, yy), (1114, yy)], dash=8, gap=7, width=1.4, ink=205, seed=912 + yy)

    # строка 1: TLS
    icon_lock(c, 724, 210, s=1.15, seed=920)
    c.text(782, 178, "TLS 1.3", kind="hand", size=35, ink=22)
    c.text(784, 222, "замок и сертификат · полёт за 1-RTT", kind="mono", size=14.5, ink=105)

    # строка 2: WireGuard — два пира и стрелка
    wy = 318
    c.circle(704, wy, 12, fill=252, ink=28, width=2.4, seed=930)
    c.circle(746, wy, 12, fill=252, ink=28, width=2.4, seed=931)
    c.text(704, wy + 1, "A", kind="mono", size=12, ink=28, anchor="mm")
    c.text(746, wy + 1, "B", kind="mono", size=12, ink=28, anchor="mm")
    c.arrow((717, wy), (733, wy), width=2.4, head=9, seed=932, wobble=0.4)
    c.text(782, 286, "WireGuard", kind="hand", size=35, ink=22)
    c.text(784, 330, "туннель · UDP 51820 · один круг", kind="mono", size=14.5, ink=105)

    # строка 3: Tor — три узла
    ty = 428
    tor_xs = (696, 724, 752)
    for i, xx in enumerate(tor_xs):
        c.circle(xx, ty, 11, fill=252, ink=28, width=2.4, seed=940 + i)
    c.arrow((708, ty), (712, ty), width=2.0, head=7, seed=947, wobble=0.3)
    c.arrow((736, ty), (740, ty), width=2.0, head=7, seed=948, wobble=0.3)
    c.text(782, 396, "Tor", kind="hand", size=35, ink=22)
    c.text(784, 440, "3 хопа: Guard – Middle – Exit", kind="mono", size=14.5, ink=105)

    return c.finish()


def main():
    im = build()
    im.save(OUT)
    print("saved", OUT, im.size, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
