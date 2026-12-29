# Created by: Эли Кэт (Eli Cat)
# Date: 2026-12-29

# Настройка GitHub Pages для документации

## Инструкция

1. **Настройка в репозитории:**
   - Перейдите в Settings → Pages
   - Source: `/docs/website`
   - Branch: `main`
   - Сохраните настройки

2. **Автоматический деплой:**
   - Workflow `.github/workflows/docs.yml` автоматически деплоит документацию при каждом изменении в `docs/website/`
   - Изменения появляются на GitHub Pages в течение нескольких минут

3. **Проверка:**
   - Документация доступна по адресу: `https://vibecatgirl.github.io/vibesound-mini/`
   - Health check: `https://vibecatgirl.github.io/vibesound-mini/health`

## Структура сайта

```
docs/website/
├── index.html          # Главная страница
├── api.html            # Документация API
├── quickstart.html      # Быстрый старт
├── examples.html        # Примеры кода
├── deployment.html      # Деплоймент
├── faq.html            # FAQ
├── 404.html            # Страница 404
├── robots.txt          # Для SEO
├── sitemap.xml         # Карта сайта
├── .nojekyll           # Для GitHub Pages
├── favicon.ico        # Иконка
├── styles.css          # Стили
└── js/
    └── main.js        # JavaScript
```

## Функциональность

- ✅ Адаптивный дизайн (mobile-first)
- ✅ Темная/светлая тема
- ✅ Плавная навигация
- ✅ Поиск по документации
- ✅ Копирование кода
- ✅ Анимации при скролле
- ✅ SEO оптимизация
- ✅ Карта сайта
