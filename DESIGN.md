# CloudVault Design System (`DESIGN.md`)

## Visual Direction
**Classic-Modern Cloud Infrastructure ("Paper & Graphite")** — an Operate-first interface vocabulary modeled after authoritative engineering documentation and cloud control planes. Restraint, typographic hierarchy, tabular numerals, and hairline structural dividers replace decorative cards, gradients, and badges.

## Core Tokens
- **Typography:**
  - `--font-sans`: `'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif`
  - `--font-mono`: `'JetBrains Mono', ui-monospace, 'SFMono-Regular', Consolas, monospace` (strictly reserved for URLs, endpoints, cryptographic digests, latencies, ARNs, and JSON payloads).
  - Fixed modular scale: `1.75rem` page title, `1.125rem` section title, `0.9375rem` body, `0.8125rem` labels and table headers (sentence case, untracked).
- **Light Mode (Default — Paper & Slate Ink):**
  - `--bg`: `#f8fafc` · `--surface`: `#ffffff` · `--surface-subtle`: `#f1f5f9`
  - `--border`: `#e2e8f0` · `--border-strong`: `#cbd5e1`
  - `--ink`: `#0f172a` · `--ink-secondary`: `#475569` · `--ink-muted`: `#64748b`
  - `--accent`: `#1d4ed8` · `--accent-hover`: `#1e40af`
- **Dark Mode (Graphite Terminal):**
  - `--bg`: `#0b0f17` · `--surface`: `#111723` · `--surface-subtle`: `#172030`
  - `--border`: `#233047` · `--border-strong`: `#334463`
  - `--ink`: `#f1f5f9` · `--ink-secondary`: `#94a3b8` · `--ink-muted`: `#64748b`
  - `--accent`: `#3b82f6` · `--accent-hover`: `#60a5fa`
- **Provider & State Tokens:**
  - AWS (`--aws`), Cloudflare (`--cf`), Terraform (`--tf`), Healthy (`--ok`), Danger (`--err`).

## Craft Invariants
1. **Zero nested cards:** Sections sit directly on the canvas or in a single bordered workbench split by 1px seams.
2. **No tracked uppercase eyebrows, middle-dot meta strings, or emoji icons:** Labels use sentence case; icons use 1.5px-stroke monochrome inline SVG.
3. **Tabular numerals (`font-variant-numeric: tabular-nums`)** on all metrics, latencies, costs, sizes, and IDs; numeric table columns align right.
4. **Compositor-only motion:** Only `transform` and `opacity` animate (`160ms cubic-bezier(0.16, 1, 0.3, 1)`), with `@media (prefers-reduced-motion: reduce)` fallback.
5. **Accessible controls:** Explicit `<label for>`, instant `:focus-visible` ring, inline loading/error states, two-step destructive confirmation, and `<dialog>` instead of `window.alert()`.
