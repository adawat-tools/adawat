# Adawat Tools — أدوات عربية مفتوحة المصدر

A collection of small, dependency-free, browser-based tools for Arabic-speaking
users: text cleanup and normalisation helpers, converters, calculators, and
practical utilities that run entirely in the browser — no account, no server,
no tracking.

**Live site:** https://adawat-tools.github.io/adawat/
**License:** MIT (see `LICENSE`)

## Why

Most utility sites for Arabic speakers are either ad-heavy, require an account,
or send your text to a server. These tools do the work locally in the page:
you can read the code, host it yourself, or fork it.

## What's inside

- `index.html` — the tool directory
- `tools/*.html` — one self-contained page per tool (HTML + inline CSS/JS)
- `assets/style.css` — shared styling
- `calculators/`, `portfolio/`, `shop/` — small companion pages

Everything is static. To run locally, open `index.html`, or serve the folder:

```bash
python3 -m http.server 8000
```

## Contributing

Issues and pull requests are welcome. Please keep tools dependency-free and
client-side, and disclose AI assistance in your commits (see `AI-USAGE.md`).

## AI usage

This codebase was largely generated with AI assistance. See `AI-USAGE.md` for
the full transparency statement.
