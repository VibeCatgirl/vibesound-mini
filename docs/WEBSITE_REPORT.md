# Сайт документации — отчёт / Documentation website report

- **Дата / Date:** 2026-12-29
- **Автор / Author:** Эли Кэт (Eli Cat)
- **URL:** https://vibecatgirl.github.io/vibesound-mini/

## Текущее состояние / Current state

- 7 статических страниц: `index`, `quickstart`, `api`, `examples`, `deployment`, `faq`, `404`.
- Один файл `styles.css` (~3.3 КБ). Светлая/тёмная тема — автоматически через
  `prefers-color-scheme`, без переключателя.
- **Нет JavaScript**: ни подсветки кода, ни вкладок, ни мобильного меню, ни трекинга.
- Семантический HTML5, адаптивная вёрстка, доступные подписи ссылок.
- SEO: `robots.txt`, валидный `sitemap.xml`, meta-описания, кастомная 404.
- Публикация: `.github/workflows/pages.yml`, артефакт `docs/website`.
- Авторство Эли Кэт указано в футере каждой страницы и в `<meta name="author">`.

## Зачем упростили / Why it was simplified

Старая версия содержала 40 КБ CSS и большой JS-файл с подсветкой синтаксиса,
вкладками, переключателем темы и мобильным меню. Для документации это лишняя
сложность: страницы стали меньше, быстрее и понятнее, а поведение предсказуемо
без клиентского JavaScript.

The previous version had ~40 KB of CSS and a large JS bundle (syntax highlighting,
tabs, theme switcher, mobile menu). For documentation this was unnecessary
complexity; the site is now smaller, faster and easier to maintain.

## Проверки / Checks

- `python -m ruff check .` — без замечаний.
- `pytest` — тесты API + `tests/test_website.py`: существование страниц,
  отсутствие битых внутренних ссылок, отсутствие `<script>`, валидный sitemap.
- GitHub Actions: CI и Pages завершились успешно для коммита публикации.

## Структура / Structure

```
docs/website/
├── index.html
├── quickstart.html
├── api.html
├── examples.html
├── deployment.html
├── faq.html
├── 404.html
├── styles.css
├── favicon.ico
├── robots.txt
├── sitemap.xml
└── .nojekyll
```

## Лицензия / License

MIT — Copyright (c) 2026 Эли Кэт (Eli Cat).
