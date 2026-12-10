# WordPress Core Web Vitals playbook

Thresholds (75th percentile of real visits, mobile and desktop separately):

| Metric | Good | Needs improvement | Poor |
|---|---|---|---|
| LCP (Largest Contentful Paint) | 2.5 s or less | up to 4 s | over 4 s |
| INP (Interaction to Next Paint) | 200 ms or less | up to 500 ms | over 500 ms |
| CLS (Cumulative Layout Shift) | 0.1 or less | up to 0.25 | over 0.25 |

Field data (Chrome UX Report) is a 28-day rolling window: a fix shows up in field data over
the following weeks, in lab data immediately.

## LCP, in order of usual impact

1. **Server response (TTFB).** Full-page cache for anonymous visitors, PHP 8.2+, an object
   cache for logged-in and shop pages, a CDN close to visitors. Check slow plugins with Query Monitor.
2. **The LCP element itself.** Usually the hero image or the H1. Make it a normal `<img>` in
   the HTML (not a slider, not a CSS background), sized correctly, WebP/AVIF, with
   `fetchpriority="high"`, and excluded from lazy loading.
3. **Render-blocking CSS and JS.** Defer scripts, remove unused CSS per page, preload the main
   font with `font-display: swap`.

## INP

- Most WordPress INP problems are JavaScript: page builders, sliders, chat widgets, pixels
  and tag managers. Delay third-party scripts until the first interaction.
- Long menus and filters: avoid heavy DOM (thousands of nodes) and synchronous AJAX on click.
- Test with real devices or Chrome DevTools CPU throttling (4x slowdown).

## CLS

- Width and height on every image and iframe (WordPress adds them for content images; theme
  and builder images may not have them).
- Reserve space for ads, embeds, cookie banners and "announcement bars".
- Fonts: `font-display: swap` plus a fallback font with similar metrics (`size-adjust`).

## Safe order of changes

1. Measure (save the PSI JSON for 3-5 key templates: home, post, product, category, landing page)
2. Caching and image fixes (low risk)
3. Defer/delay JS (medium risk: test menus, forms, checkout, consent banners)
4. Remove or replace heavy plugins (higher risk: content may depend on them)
5. Measure again with the same URLs and strategy

Never "fix" scores by hiding content from Lighthouse or by serving different pages to bots.
