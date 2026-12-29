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
        let btn = document.querySelector('.theme-toggle');
        if (!btn) {
            const nav = document.querySelector('header nav');
            if (!nav) return;
            btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'theme-toggle';
            btn.setAttribute('aria-label', 'Переключить тему');
            nav.appendChild(btn);
        }

        const updateIcon = () => {
            btn.textContent = html.getAttribute('data-theme') === 'dark' ? '☀' : '◐';
        };
        updateIcon();

        btn.addEventListener('click', () => {
            const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
            html.setAttribute('data-theme', next);
            localStorage.setItem('theme', next);
            updateIcon();
        });
    }

    function initCopyButtons() {
        document.querySelectorAll('pre').forEach((pre) => {
            if (pre.parentElement &&
                (pre.parentElement.classList.contains('code-wrap') ||
                 pre.parentElement.classList.contains('code-panel'))) return;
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
        const btn = document.querySelector('.mobile-menu-btn');
        const sidebar = document.querySelector('.sidebar');
        if (btn && sidebar) {
            btn.addEventListener('click', () => {
                sidebar.classList.toggle('open');
                btn.setAttribute('aria-expanded', sidebar.classList.contains('open') ? 'true' : 'false');
            });
            sidebar.querySelectorAll('a').forEach((link) => {
                link.addEventListener('click', () => sidebar.classList.remove('open'));
            });
            return;
        }

        const legacyBtn = document.querySelector('.mobile-menu-btn');
        const navLinks = document.querySelector('.nav-links');
        if (!navLinks) return;
        let menuBtn = legacyBtn;
        if (!menuBtn) {
            menuBtn = document.createElement('button');
            menuBtn.type = 'button';
            menuBtn.className = 'mobile-menu-btn';
            menuBtn.textContent = '☰';
            menuBtn.setAttribute('aria-label', 'Меню');
            document.querySelector('header nav')?.appendChild(menuBtn);
        }
        menuBtn.addEventListener('click', () => navLinks.classList.toggle('open'));
    }

    function initActiveLinks() {
        const currentPage = window.location.pathname.split('/').pop() || 'index.html';
        document.querySelectorAll('.topnav a, .sidebar-nav a').forEach((link) => {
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

    function initCodePanels() {
        document.querySelectorAll('.code-panel').forEach((panel) => {
            const code = panel.querySelector('pre code');
            const copy = panel.querySelector('.copy-btn');
            if (copy) {
                copy.addEventListener('click', async () => {
                    const text = copy.dataset.copy || code?.textContent || '';
                    try {
                        await navigator.clipboard.writeText(text);
                        copy.textContent = 'Скопировано';
                        copy.classList.add('copied');
                        setTimeout(() => {
                            copy.textContent = 'Копировать';
                            copy.classList.remove('copied');
                        }, 1800);
                    } catch {
                        copy.textContent = 'Ошибка';
                    }
                });
            }

            const tabs = panel.querySelectorAll('.code-tab');
            if (!tabs.length || !code) return;
            const samples = {
                'cURL': 'curl "https://vibesound.duckdns.org/mini/api/search?q=queen&limit=5"',
                'Python': 'import httpx\n\nr = httpx.get(\n    "https://vibesound.duckdns.org/mini/api/search",\n    params={"q": "queen", "limit": 5},\n)\nprint(r.json())',
                'JavaScript': 'const base = "https://vibesound.duckdns.org/mini";\nconst res = await fetch(`${base}/api/search?q=queen&limit=5`);\nconsole.log(await res.json());'
            };
            tabs.forEach((tab) => {
                tab.addEventListener('click', () => {
                    tabs.forEach((item) => item.classList.remove('active'));
                    tab.classList.add('active');
                    code.textContent = samples[tab.textContent.trim()] || '';
                });
            });
        });
    }

    function initSearch() {
        const input = document.querySelector('#docs-search');
        if (!input) return;
        document.addEventListener('keydown', (event) => {
            if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
                event.preventDefault();
                input.focus();
            }
        });
        input.addEventListener('keydown', (event) => {
            if (event.key !== 'Enter') return;
            const query = input.value.trim().toLowerCase().replace(/\s+/g, ' ');
            if (!query) return;
            const page = query.includes('start') || query.includes('старт') ? 'quickstart.html'
                : query.includes('example') || query.includes('пример') ? 'examples.html'
                : query.includes('deploy') || query.includes('docker') || query.includes('депл') ? 'deployment.html'
                : 'api.html';
            window.location.href = page;
        });
    }

    document.addEventListener('DOMContentLoaded', () => {
        initThemeToggle();
        initMobileMenu();
        initCopyButtons();
        initCodePanels();
        initSearch();
        initActiveLinks();
        initSmoothScroll();
        initHeaderShadow();
    });
})();
