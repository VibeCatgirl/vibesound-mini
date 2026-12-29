/* ========================================
   VibeSound Mini Documentation JavaScript
   Created by: Эли Кэт (Eli Cat)
   Date: 2026-12-29
   ======================================== */

(() => {
    const html = document.documentElement;
    const savedTheme = localStorage.getItem('theme') || 'light';
    html.setAttribute('data-theme', savedTheme);

    function initThemeToggle() {
        const nav = document.querySelector('header nav');
        if (!nav || nav.querySelector('.theme-toggle')) return;

        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'theme-toggle';
        btn.setAttribute('aria-label', 'Переключить тему');
        btn.setAttribute('title', 'Переключить светлую/тёмную тему');

        const updateIcon = () => {
            btn.textContent = html.getAttribute('data-theme') === 'dark' ? '☀️' : '🌙';
        };
        updateIcon();

        btn.addEventListener('click', () => {
            const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
            html.setAttribute('data-theme', next);
            localStorage.setItem('theme', next);
            updateIcon();
        });

        nav.appendChild(btn);
    }

    function initCopyButtons() {
        document.querySelectorAll('pre').forEach((pre) => {
            if (pre.parentElement && pre.parentElement.classList.contains('code-wrap')) return;
            const codeEl = pre.querySelector('code');
            if (!codeEl) return;

            const wrap = document.createElement('div');
            wrap.className = 'code-wrap';
            pre.parentNode.insertBefore(wrap, pre);
            wrap.appendChild(pre);

            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'copy-btn';
            btn.textContent = 'Копировать';
            btn.addEventListener('click', async () => {
                try {
                    await navigator.clipboard.writeText(codeEl.textContent || '');
                    btn.textContent = '✓ Скопировано';
                    btn.classList.add('copied');
                    setTimeout(() => {
                        btn.textContent = 'Копировать';
                        btn.classList.remove('copied');
                    }, 1800);
                } catch {
                    btn.textContent = 'Ошибка';
                    setTimeout(() => {
                        btn.textContent = 'Копировать';
                    }, 1800);
                }
            });
            wrap.appendChild(btn);
        });
    }

    function initMobileMenu() {
        const nav = document.querySelector('header nav');
        const navLinks = document.querySelector('.nav-links');
        if (!nav || !navLinks || nav.querySelector('.mobile-menu-btn')) return;

        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'mobile-menu-btn';
        btn.textContent = '☰';
        btn.setAttribute('aria-label', 'Меню');
        btn.addEventListener('click', () => {
            navLinks.classList.toggle('open');
        });

        navLinks.querySelectorAll('a').forEach((link) => {
            link.addEventListener('click', () => navLinks.classList.remove('open'));
        });

        nav.appendChild(btn);
    }

    function initActiveLinks() {
        const currentPage = window.location.pathname.split('/').pop() || 'index.html';
        document.querySelectorAll('.nav-links a').forEach((link) => {
            const href = link.getAttribute('href') || '';
            if (href === currentPage || (currentPage === 'index.html' && href === 'index.html')) {
                link.classList.add('active');
            }
        });
    }

    function initSmoothScroll() {
        document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
            anchor.addEventListener('click', (e) => {
                const href = anchor.getAttribute('href');
                if (!href || href === '#') return;
                const target = document.querySelector(href);
                if (target) {
                    e.preventDefault();
                    target.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            });
        });
    }

    function initHeaderShadow() {
        const header = document.querySelector('header');
        if (!header) return;
        const onScroll = () => {
            header.style.boxShadow =
                window.scrollY > 40 ? '0 2px 12px rgba(0,0,0,0.12)' : 'var(--shadow)';
        };
        window.addEventListener('scroll', onScroll, { passive: true });
    }

    document.addEventListener('DOMContentLoaded', () => {
        initThemeToggle();
        initMobileMenu();
        initCopyButtons();
        initActiveLinks();
        initSmoothScroll();
        initHeaderShadow();
    });
})();
