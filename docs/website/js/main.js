/* ==========================================================================
   VibeSound Mini — Documentation JavaScript
   Created by: Эли Кэт (Eli Cat)
   Date: 2026-12-29
   Features: dark/light theme toggle, mobile navigation, code highlighting,
   copy buttons, request/response tabs, active TOC tracking.
   ========================================================================== */

(() => {
    'use strict';

    const ESCAPE_MAP = { '&': '&amp;', '<': '&lt;', '>': '&gt;' };

    function escapeHtml(value) {
        return value.replace(/[&<>]/g, (ch) => ESCAPE_MAP[ch]);
    }

    const COPY_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';

    const LANG_LABELS = {
        bash: 'Bash',
        python: 'Python',
        json: 'JSON',
        http: 'HTTP',
        env: 'ENV',
        url: 'URL',
        text: 'Text',
    };

    /* ---------- Syntax highlighter ---------- */
    const RULES = {
        json: [
            ['key', /"(?:\\.|[^"\\])*"(?=\s*:)/y],
            ['str', /"(?:\\.|[^"\\])*"/y],
            ['num', /-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b/y],
            ['lit', /\b(?:true|false|null)\b/y],
            ['punct', /[{}[\],:]/y],
        ],
        python: [
            ['comment', /#[^\n]*/y],
            ['str', /(?:[rRbBuUfF]{0,2})(?:"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')/y],
            ['kw', /\b(?:import|from|as|def|class|return|if|elif|else|for|while|in|not|and|or|is|None|True|False|try|except|finally|with|async|await|pass|break|continue|raise|lambda|yield|global|nonlocal)\b/y],
            ['num', /\b\d+(?:\.\d+)?\b/y],
            ['fn', /\b[A-Za-z_]\w*(?=\s*\()/y],
            ['punct', /[{}()[\],.:;=+\-*/%<>!&|^~@]+/y],
        ],
        bash: [
            ['comment', /#[^\n]*/y],
            ['str', /"(?:\\.|[^"\\])*"|'[^']*'/y],
            ['kw', /\b(?:curl|wget|pip|pip3|docker|python|python3|git|cd|cp|copy|export|set|sudo|apt|systemctl|uvicorn)\b/y],
            ['var', /\$\{?[A-Za-z_]\w*\}?/y],
            ['num', /\b\d+(?:\.\d+)?\b/y],
            ['punct', /[|&;<>()[\],.:=+\-*/\\]/y],
        ],
        http: [
            ['kw', /\b(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS|HTTP\/[\d.]+)\b/y],
            ['str', /"(?:\\.|[^"\\])*"/y],
            ['num', /\b\d+(?:\.\d+)?\b/y],
            ['key', /[A-Za-z][A-Za-z0-9-]*(?=:)/y],
            ['punct', /[{}[\],:]/y],
        ],
        env: [
            ['comment', /#[^\n]*/y],
            ['key', /[A-Za-z_][A-Za-z0-9_]*(?==)/y],
            ['str', /"(?:\\.|[^"\\])*"|'[^']*'/y],
            ['num', /\b\d+(?:\.\d+)?\b/y],
            ['punct', /=/y],
        ],
    };

    function highlight(code, lang) {
        const rules = RULES[lang];
        if (!rules) return escapeHtml(code);

        let out = '';
        let i = 0;
        const length = code.length;

        while (i < length) {
            const rest = code.slice(i);

            const whitespace = /^\s+/.exec(rest);
            if (whitespace) {
                out += escapeHtml(whitespace[0]);
                i += whitespace[0].length;
                continue;
            }

            if (lang === 'bash' && rest[0] === '-' && (i === 0 || /\s/.test(code[i - 1]))) {
                const flag = /^--?[A-Za-z][\w-]*/.exec(rest);
                if (flag) {
                    out += `<span class="tok-key">${escapeHtml(flag[0])}</span>`;
                    i += flag[0].length;
                    continue;
                }
            }

            let matched = false;
            for (const [type, pattern] of rules) {
                pattern.lastIndex = i;
                const match = pattern.exec(code);
                if (match && match[0]) {
                    const tokenClass = type === 'var' ? 'key' : type;
                    out += `<span class="tok-${tokenClass}">${escapeHtml(match[0])}</span>`;
                    i += match[0].length;
                    matched = true;
                    break;
                }
            }
            if (matched) continue;

            const word = /^[A-Za-z_$@][\w$]*/.exec(rest);
            if (word) {
                out += escapeHtml(word[0]);
                i += word[0].length;
                continue;
            }

            out += escapeHtml(code[i]);
            i += 1;
        }

        return out;
    }

    /* ---------- Clipboard ---------- */
    async function copyText(text) {
        if (navigator.clipboard && window.isSecureContext) {
            await navigator.clipboard.writeText(text);
            return;
        }
        const textarea = document.createElement('textarea');
        textarea.value = text;
        textarea.setAttribute('readonly', '');
        textarea.style.position = 'fixed';
        textarea.style.top = '-9999px';
        textarea.style.opacity = '0';
        document.body.appendChild(textarea);
        textarea.select();
        const copied = document.execCommand('copy');
        textarea.remove();
        if (!copied) throw new Error('Clipboard is unavailable');
    }

    /* ---------- Code blocks, highlighting & copy buttons ---------- */
    function initCodeBlocks() {
        document.querySelectorAll('pre').forEach((pre) => {
            if (pre.closest('.code-wrap')) return;

            const codeEl = pre.querySelector('code');
            const raw = codeEl ? codeEl.textContent : pre.textContent;
            const lang = (pre.dataset.lang || (codeEl && codeEl.dataset.lang) || 'text').toLowerCase();

            if (codeEl) {
                codeEl.innerHTML = highlight(raw.replace(/^[\r\n]+|[\r\n]+$/g, ''), lang);
            }

            const wrap = document.createElement('div');
            wrap.className = 'code-wrap';

            const head = document.createElement('div');
            head.className = 'code-head';

            const label = document.createElement('span');
            label.className = 'code-lang';
            label.textContent = LANG_LABELS[lang] || lang;

            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'copy-btn';
            button.setAttribute('aria-label', 'Копировать код');
            button.innerHTML = `${COPY_ICON}<span>Копировать</span>`;

            const textSpan = button.querySelector('span');
            let resetTimer = null;

            button.addEventListener('click', async () => {
                try {
                    await copyText(raw.replace(/^[\r\n]+|[\r\n]+$/g, ''));
                    button.classList.add('copied');
                    textSpan.textContent = 'Скопировано';
                    window.clearTimeout(resetTimer);
                    resetTimer = window.setTimeout(() => {
                        button.classList.remove('copied');
                        textSpan.textContent = 'Копировать';
                    }, 1800);
                } catch {
                    textSpan.textContent = 'Ошибка';
                    window.clearTimeout(resetTimer);
                    resetTimer = window.setTimeout(() => {
                        textSpan.textContent = 'Копировать';
                    }, 1800);
                }
            });

            head.appendChild(label);
            head.appendChild(button);
            wrap.appendChild(head);

            pre.parentNode.insertBefore(wrap, pre);
            wrap.appendChild(pre);
        });
    }

    /* ---------- Request / response tabs ---------- */
    function initTabs() {
        document.querySelectorAll('[data-tabs]').forEach((root) => {
            const buttons = Array.from(root.querySelectorAll('[data-tab]'));
            const panels = Array.from(root.querySelectorAll('[data-tab-panel]'));
            if (!buttons.length || !panels.length) return;

            buttons.forEach((button) => {
                button.addEventListener('click', () => {
                    const target = button.getAttribute('data-tab');
                    buttons.forEach((item) => {
                        const active = item === button;
                        item.classList.toggle('active', active);
                        item.setAttribute('aria-selected', active ? 'true' : 'false');
                    });
                    panels.forEach((panel) => {
                        panel.hidden = panel.getAttribute('data-tab-panel') !== target;
                    });
                });
            });
        });
    }

    /* ---------- Theme toggle ---------- */
    function initThemeToggle() {
        const button = document.querySelector('.theme-toggle');
        if (!button) return;
        const meta = document.querySelector('meta[name="theme-color"]');

        const sync = () => {
            const isDark = document.documentElement.getAttribute('data-theme') !== 'light';
            const label = isDark ? 'Включить светлую тему' : 'Включить тёмную тему';
            button.setAttribute('aria-label', label);
            button.setAttribute('title', label);
            if (meta) meta.setAttribute('content', isDark ? '#07080c' : '#f7f8fb');
        };

        sync();

        button.addEventListener('click', () => {
            const next = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
            document.documentElement.setAttribute('data-theme', next);
            try {
                localStorage.setItem('theme', next);
            } catch {
                /* Storage can be unavailable in private mode — theme still switches for the session. */
            }
            sync();
        });
    }

    /* ---------- Mobile navigation ---------- */
    function initMobileMenu() {
        const button = document.querySelector('.mobile-menu-btn');
        const links = document.querySelector('.nav-links');
        if (!button || !links) return;

        const close = () => {
            links.classList.remove('open');
            button.setAttribute('aria-expanded', 'false');
        };

        button.addEventListener('click', (event) => {
            event.stopPropagation();
            const opened = links.classList.toggle('open');
            button.setAttribute('aria-expanded', opened ? 'true' : 'false');
        });

        links.querySelectorAll('a').forEach((link) => {
            link.addEventListener('click', close);
        });

        document.addEventListener('click', (event) => {
            if (!links.classList.contains('open')) return;
            if (links.contains(event.target) || button.contains(event.target)) return;
            close();
        });

        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape') close();
        });

        window.addEventListener('resize', () => {
            if (window.innerWidth > 960) close();
        });
    }

    /* ---------- Active navigation item ---------- */
    function initActiveNav() {
        let page = window.location.pathname.split('/').pop();
        if (!page) page = 'index.html';
        document.querySelectorAll('.nav-links a').forEach((link) => {
            const href = (link.getAttribute('href') || '').split('#')[0];
            if (href === page) link.classList.add('active');
        });
    }

    /* ---------- Header scroll state ---------- */
    function initHeaderScroll() {
        const header = document.querySelector('.site-header');
        if (!header) return;
        const sync = () => {
            header.classList.toggle('scrolled', window.scrollY > 8);
        };
        sync();
        window.addEventListener('scroll', sync, { passive: true });
    }

    /* ---------- Sidebar table-of-contents tracking ---------- */
    function initTocSpy() {
        const links = Array.from(document.querySelectorAll('.sidebar .toc a[href^="#"]'));
        if (!links.length) return;

        const items = links
            .map((link) => {
                const id = decodeURIComponent((link.getAttribute('href') || '').slice(1));
                return { link, section: id ? document.getElementById(id) : null };
            })
            .filter((item) => item.section);
        if (!items.length) return;

        let ticking = false;

        const update = () => {
            ticking = false;
            let active = items[0];

            for (const item of items) {
                if (item.section.getBoundingClientRect().top <= 120) {
                    active = item;
                }
            }

            if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) {
                active = items[items.length - 1];
            }

            items.forEach((item) => {
                item.link.classList.toggle('active', item === active);
            });
        };

        const onScroll = () => {
            if (ticking) return;
            ticking = true;
            window.requestAnimationFrame(update);
        };

        window.addEventListener('scroll', onScroll, { passive: true });
        window.addEventListener('resize', onScroll);
        update();
    }

    document.addEventListener('DOMContentLoaded', () => {
        initThemeToggle();
        initMobileMenu();
        initActiveNav();
        initHeaderScroll();
        initCodeBlocks();
        initTabs();
        initTocSpy();
    });
})();
