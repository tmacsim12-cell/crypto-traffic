# Три способа спрятать трафик

Чёрно-белая заметка о TLS 1.3, WireGuard и Tor: сначала на пальцах, потом — с техническими подробностями. Три самодельные рисованные гифки, без цвета, без неона.

**Открыть страницу:** https://tmacsim12-cell.github.io/crypto-traffic/

- `index.html` + `style.css` — статья в виде страницы
- `article.md` — текст статьи в Markdown
- `gifs/` — три гифки и постеры к ним
- `src/` — Python-скрипты, которыми гифки нарисованы (Pillow)
- `fonts/` — локальные шрифты (OFL): PT Serif, PT Sans, PT Mono, Neucha

Собрать гифки заново: `python3 src/gif_tls.py`, `python3 src/gif_wireguard.py`, `python3 src/gif_tor.py`.
