# Настройка GitHub Pages / GitHub Pages setup

- **Дата / Date:** 2026-12-29
- **Автор / Author:** Эли Кэт (Eli Cat)

## Публикация / Publishing

1. В репозитории: **Settings → Pages**.
2. **Build and deployment → Source: GitHub Actions**.
3. Workflow `.github/workflows/pages.yml` публикует папку `docs/website`
   при каждом push в `main`, если изменились `docs/website/**` или сам workflow.
4. Изменения появляются на сайте через 1–3 минуты.

## URL

- Документация: https://vibecatgirl.github.io/vibesound-mini/
- API health check: https://vibesound.duckdns.org/mini/health

## Структура / Structure

```
docs/website/
├── index.html          # Главная
├── api.html            # Справочник API
├── quickstart.html     # Быстрый старт
├── examples.html       # Примеры кода
├── deployment.html     # Деплой
├── faq.html            # FAQ
├── 404.html            # Страница 404
├── styles.css          # Один простой CSS-файл
├── favicon.ico
├── robots.txt
├── sitemap.xml
└── .nojekyll
```

## Принципы / Principles

- Только статический HTML + один CSS-файл.
- Без JavaScript, без сборщиков, без внешних CDN.
- Светлая/тёмная тема — через `prefers-color-scheme`.
- Внутренние ссылки и sitemap проверяются в `tests/test_website.py`.

## Локальная проверка / Local check

```bash
pytest tests/test_website.py -q
python -m http.server 8000 --directory docs/website
```

Откройте `http://127.0.0.1:8000/`.
