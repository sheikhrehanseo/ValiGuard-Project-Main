---
name: "ValiGuard AI"
description: "Maritime Clearing Registry console for QIE validator consensus, cross-chain bridge corridors, and real-time anomaly triage."
colors:
  harbour-cobalt: "#1d4ed8"
  harbour-cobalt-deep: "#1e40af"
  harbour-cobalt-tint: "#eff6ff"
  harbour-cobalt-border: "#bfdbfe"
  radar-sky: "#4ea8de"
  admiralty-navy: "#0d1b2a"
  admiralty-surface: "#132539"
  admiralty-hover: "#19304a"
  admiralty-active: "#1a3654"
  admiralty-border: "#25405d"
  admiralty-border-active: "#2f5278"
  rail-ink: "#f1f5f9"
  rail-ink-secondary: "#b8c7d9"
  rail-ink-muted: "#93acc6"
  salt-linen: "#f6f7f5"
  ledger-white: "#ffffff"
  linen-inset: "#eef2ef"
  linen-hover: "#f2f5f3"
  hairline-border: "#cfd8d3"
  hairline-subtle: "#e3e8e5"
  border-strong: "#aebcb5"
  ink-primary: "#0e1722"
  ink-secondary: "#3b4b5c"
  ink-muted: "#516273"
  normal-teal: "#0f766e"
  normal-bg: "#ecfdf7"
  normal-border: "#99dfcb"
  warning-brass: "#92400e"
  warning-bg: "#fffbeb"
  warning-border: "#f2cf7e"
  high-rust: "#9a3412"
  high-bg: "#fff6ee"
  high-border: "#f2b58a"
  critical-crimson: "#991b1b"
  critical-bg: "#fef2f2"
  critical-border: "#f3acac"
  unscored-slate: "#334155"
  unscored-bg: "#f1f5f9"
  unscored-border: "#cbd5e1"
  dot-normal: "#10b981"
  dot-warning: "#f59e0b"
  dot-critical: "#ef4444"
  dot-muted: "#94a3b8"
  rail-alert-badge: "#b91c1c"
typography:
  display:
    fontFamily: "Public Sans Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Public Sans Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Public Sans Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 600
    lineHeight: 1.35
    letterSpacing: "-0.015em"
  body:
    fontFamily: "Public Sans Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "0em"
  label:
    fontFamily: "Public Sans Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: "0em"
  mono:
    fontFamily: "JetBrains Mono Variable, Consolas, ui-monospace, monospace"
    fontSize: "0.8125rem"
    fontWeight: 500
    lineHeight: 1.4
    letterSpacing: "0em"
rounded:
  xs: "4px"
  sm: "5px"
  md: "6px"
  lg: "8px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "18px"
  xl: "28px"
components:
  button-primary:
    backgroundColor: "{colors.harbour-cobalt}"
    textColor: "{colors.ledger-white}"
    rounded: "{rounded.md}"
    padding: "6px 14px"
    height: "36px"
  button-primary-hover:
    backgroundColor: "{colors.harbour-cobalt-deep}"
  button-secondary:
    backgroundColor: "{colors.ledger-white}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.md}"
    padding: "6px 12px"
    height: "36px"
  button-resolve:
    backgroundColor: "{colors.normal-bg}"
    textColor: "{colors.normal-teal}"
    rounded: "{rounded.sm}"
    padding: "6px 12px"
  button-disclosure:
    backgroundColor: "{colors.ledger-white}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.sm}"
    padding: "6px 10px"
  card-panel:
    backgroundColor: "{colors.ledger-white}"
    textColor: "{colors.ink-primary}"
    rounded: "{rounded.md}"
    padding: "16px 20px"
  input-field:
    backgroundColor: "{colors.ledger-white}"
    textColor: "{colors.ink-primary}"
    rounded: "{rounded.md}"
    padding: "7px 10px"
    height: "36px"
  nav-item:
    backgroundColor: "{colors.admiralty-navy}"
    textColor: "{colors.rail-ink-secondary}"
    rounded: "{rounded.md}"
    padding: "6px 10px"
    height: "36px"
  nav-item-active:
    backgroundColor: "{colors.admiralty-active}"
    textColor: "{colors.ledger-white}"
    rounded: "{rounded.md}"
    padding: "6px 10px"
    height: "36px"
  pill-status:
    backgroundColor: "{colors.unscored-bg}"
    textColor: "{colors.unscored-slate}"
    rounded: "{rounded.xs}"
    padding: "2px 8px"
---

# Design System: ValiGuard AI

## Overview

**Creative North Star: "The Maritime Clearing Registry"**

ValiGuard AI operates as a high-trust **Maritime Clearing Registry** where QIE Network validator consensus, cross-chain bridge corridors, and Isolation Forest anomaly detections are audited in a structured daylight ledger framed by a permanent command rail. An operator opening the console immediately reads node block height and sync health in the deep Admiralty Navy rail on the left, feed and wallet session state in the 56px utility header, and medium-to-critical anomalies alongside validator voting weight and bridge liquidity on the Salt-Linen workspace canvas.

The visual posture rejects both glowing dark-slate crypto dashboards and soft dark-moss minimalist shells. Instead of dark ambient cards or decorative neon gradients, it pairs dense, hairline-divided white registry panels with crisp tonal inset strips, strict `tabular-nums` alignment, and disciplined color scarcity where chromatic status hues appear only on live operational signals.

**Key Characteristics:**
- Permanent 240px Admiralty Navy command rail (`#0d1b2a`) paired with a daylight Salt-Linen (`#f6f7f5`) analytical workspace.
- Flat, hairline-bordered white registry panels (`#ffffff`) and inset headers (`#eef2ef`) delimited by 1px mineral borders (`#cfd8d3` and `#e3e8e5`).
- Harbour Cobalt (`#1d4ed8`) dedicated strictly to primary actions, active links, hash cells, and capacity tracks, while semantic risk tiers appear solely on live status pills, triage notices, and breakdown bars.
- Public Sans Variable paired with JetBrains Mono Variable (`tabular-nums`) for hashes, block heights, QIE liquidity balances, latencies, and chart axes.
- Truthful operational fallbacks (`Unavailable`, `Unscored`, `Sync unknown`, `—`, and explicit wallet-lock bands) whenever backend telemetry or ML scoring is absent.

## Colors

The palette anchors navigation in deep Admiralty Navy while keeping the analytical workspace in cool mineral Salt-Linen, reserving Harbour Cobalt for operator intent and four contrast-tuned semantic tiers for live network state.

### Primary
- **Harbour Cobalt** (`#1d4ed8`): Primary action buttons (`Connect wallet`, `Apply`, `Copy support request`), active pagination states, inline navigation links, transaction hash cells, validator voting-power and corridor settlement tracks, focus-visible rings, and primary 7-day traffic chart series.
- **Harbour Cobalt Deep** (`#1e40af`): Hover state for primary action buttons and text ink for `Verified bridge` classification tags.
- **Harbour Cobalt Tint** (`#eff6ff`): Background fill for `Verified bridge` corridor tags and active corridor alert filter badges (paired with `#bfdbfe` hairline border).
- **Radar Sky** (`#4ea8de`): Active brand mark, active rail navigation icon, network seal emblem accent, and focus-visible ring inside the Admiralty Navy rail.

### Neutral
- **Admiralty Navy** (`#0d1b2a`): Primary background for the persistent left navigation rail, skip-to-content pill, and `/contact` top header bar.
- **Admiralty Surface** (`#132539`): Inset card fill for the `QIE Mainnet` network seal and `QIE node height` telemetry widget inside the rail.
- **Admiralty Hover & Active** (`#19304a` hover / `#1a3654` active): Interactive background states for rail links and the network seal icon well, paired with `#25405d` rail dividers and `#2f5278` active item framing.
- **Rail Ink Ramp** (`#f1f5f9` primary / `#b8c7d9` secondary / `#93acc6` muted): Crisp slate-white typography inside the dark rail, stepping down cleanly from node block height and headings to inactive nav links and group labels.
- **Salt-Linen Canvas** (`#f6f7f5`): Full-viewport workspace and support-page canvas ground that eliminates harsh white glare without sacrificing daylight contrast.
- **Ledger White** (`#ffffff`): Surface ground for the 56px top utility bar, KPI ledger strip, registry panels, secondary buttons, form fields, modal dialog, and live alert toasts.
- **Linen Inset & Hover** (`#eef2ef` inset / `#f2f5f3` hover): Subtle tonal ground for table headers, mode/feed status pills, segmented tab wells, pagination footers, expandable trigger disclosures, and hoverable table/news rows.
- **Mineral Hairline Borders** (`#cfd8d3` standard / `#e3e8e5` subtle / `#aebcb5` strong): Three-step neutral border hierarchy separating outer panel frames, internal cell/row dividers (plus Chart.js y-axis gridlines), and interactive controls such as inputs, secondary buttons, and floating cards.
- **Workspace Ink Ramp** (`#0e1722` primary / `#3b4b5c` secondary / `#516273` muted): High-contrast ink-slate hierarchy on daylight grounds for headings/KPIs, lead copy/table labels, and timestamps/metadata/empty dashes.

### Semantic Status
- **Normal Teal** (`#0f766e` ink / `#ecfdf7` bg / `#99dfcb` border): `Normal` risk badges, `Active` / `Online` / `CONFIRMED` / `Resolved` status pills, inline `Resolve` and `Resolve selected` actions, healthy uptime percentages, and the settled bridge liquidity bar chart.
- **Warning Brass** (`#92400e` ink / `#fffbeb` bg / `#f2cf7e` border): `Medium` severity pills, `Offline` / `PENDING` / `Read-only` status pills, and API-offline / model-unavailable notice banners.
- **High Rust** (`#9a3412` ink / `#fff6ee` bg / `#f2b58a` border): `High` severity badges and clickable corridor anomaly flag pills (`1 flagged`).
- **Critical Crimson** (`#991b1b` ink / `#fef2f2` bg / `#f3acac` border): `Critical` severity badges, `Watchlist match` tags, `FAILED` entry pills, and wallet authentication error text.
- **Unscored Slate** (`#334155` ink / `#f1f5f9` bg / `#cbd5e1` border): `Unscored` ML fallback pills, `Chain activity` tags, and neutral transaction type / signed-out pills.
- **Live Status Dots & Rail Badge** (`#10b981` normal / `#f59e0b` warning / `#ef4444` critical / `#94a3b8` muted / `#b91c1c` rail alert pill): 7px circular status indicators inside the topbar feed pill, connected wallet button, and rail node telemetry card, plus the circular unresolved-alert count pill in the rail.

### Named Rules
**The Harbour Split Rule.** Anchor navigation permanently in Admiralty Navy (`#0d1b2a`) while keeping all analytical ledgers, tables, and triage panels on daylight Salt-Linen (`#f6f7f5`) and crisp white (`#ffffff`) grounds; never invert the workspace into a dark slate canvas or wrap surfaces in glowing neon borders.

**The Severity Scarcity Rule.** Reserve teal (`#0f766e`), brass (`#92400e`), rust (`#9a3412`), and crimson (`#991b1b`) strictly for live risk pills, status indicators, alert notices, resolution controls, and risk-tier bars; reserve Harbour Cobalt (`#1d4ed8`) for primary actions, active links, hash identifiers, and non-severity telemetry series.

## Typography

**Display Font:** `Public Sans Variable` (with `"Segoe UI", system-ui, sans-serif`)
**Body Font:** `Public Sans Variable` (with `"Segoe UI", system-ui, sans-serif`)
**Label/Mono Font:** `JetBrains Mono Variable` (with `Consolas, ui-monospace, monospace`)

**Character:** Compact neo-grotesque clarity paired with precision technical monospace; tight negative tracking on section titles and KPI totals gives dense operational telemetry the poise of an audited clearing sheet.

*(Note on root sizing: the built stylesheet sets `font-size: 14px` on `html, body`, so declared `rem` steps resolve relative to `14px` in the live DOM; future refinements should preserve legible >=12px computed minimums on labels and pills.)*

### Hierarchy
- **Display** (`600`, `1.75rem` desktop / `1.375rem` mobile, `1.15` line-height, `-0.02em` tracking): Primary KPI figures inside the Registry Status Ledger (`<dl>` metrics strip).
- **Headline** (`600`, `1.5rem` desktop / `1.25rem` mobile, `1.25` line-height, `-0.025em` tracking): Top workspace page titles (`h1`), `Risk distribution` total, and `Network traffic` aggregate figure.
- **Title** (`600`, `1rem`, `1.35` line-height, `-0.015em` tracking): Registry panel headings (`h2`), news article titles, and empty-state titles (with `1.125rem` for the `ValiGuard` brand mark and modal article header, and `1.0625rem` mono for live rail node block height).
- **Body** (`400`–`500`, `0.875rem` / `14px` base, `1.5` line-height, `1.65` in article modal): Plain-English anomaly triage reasons, page descriptions, navigation items, and news desk summaries (news summaries capped at `68ch`, empty-state descriptions at `44ch`).
- **Label** (`500`–`600`, `0.75rem`–`0.8125rem`, `1.4` line-height): Table headers (`0.75rem`, `600`), table rows and form inputs (`0.8125rem`), filter labels, subtitles, and severity/status pills (`0.75rem`, `600`).
- **Mono** (`500`–`600`, `0.8125rem` tables/inputs / `0.75rem` chips/metrics / `1.0625rem` node height, `1.4` line-height): Transaction hashes, sender and validator addresses, block heights, QIE amounts, latency metrics, and Chart.js tick labels (`11px`).

### Named Rules
**The Protocol Monospace Rule.** Use Public Sans Variable for all prose, labels, and headings, and bind JetBrains Mono Variable (`tabular-nums`) exclusively to transaction hashes, block heights, wallet addresses, QIE amounts, latency readouts, and chart axis ticks.

**The Tabular Ledger Rule.** Enforce `font-variant-numeric: tabular-nums` across the entire document and numeric columns so live block heights, voting-power shares, and anomaly scores align vertically without jitter as telemetry streams in.

## Layout

The console uses a two-zone CSS Grid shell (`grid-template: auto 1fr / 240px minmax(0, 1fr)`) spanning full viewport height (`100dvh`). The left Admiralty Navy rail spans rows 1–2 while the right column pairs a full-width 56px utility header over a fluid workspace centered at `max-width: 1520px` (`padding: 22px 28px 48px`, `18px` vertical stack gap).

Above the fold on Overview, a 4-column hairline-divided Registry Status Ledger (`repeat(4, minmax(0, 1fr))`; `3-col` variant on Analytics) feeds directly into the Primary Triage Split (`minmax(0, 1.55fr) minmax(280px, 1fr)`, `18px` gap), stacking `Active anomaly triage` over `Recent scored transactions` on the left and `Risk distribution` over `Validator voting power` on the right, followed by full-width `Network traffic` (`236px` chart plot) and `Cross-chain corridor dispatch` panels. Multi-column analytics charts use a 2-column equal grid (`repeat(2, minmax(0, 1fr))`), and the Alerts filter uses a 6-column toolbar (`repeat(6, minmax(0, 1fr))`).

**Responsive Breakpoints:**
- **`1150px` (`max-width: 1150px`):** Rail narrows from `240px` to `216px`; workspace padding tightens to `20px 22px 40px`; Alerts filter grid steps down from 6 columns to 3.
- **`980px` (`max-width: 980px`):** Primary Triage Split and Analytics chart grid collapse to 1 column; 4-column and 3-column Registry Status Ledgers reflow to 2x2 grids with horizontal hairline dividers.
- **`767px` (`max-width: 767px`):** Console collapses to a single fluid column (`padding: 14px 14px 32px`, `14px` gap); the navy rail hides behind a `36px` menu button and opens as a fixed `min(272px, 88vw)` focus-trapped drawer over a `rgba(13, 27, 42, 0.62)` backdrop; breadcrumb, mode tag, and wallet balance chip hide in favor of a compact mobile brand title; data tables switch to stacked flex card rows using `data-mobile` ordering and `data-mobile-prefix` labels.

### Named Rules
**The Triage-First Split Rule.** Open the primary workspace with the 4-column hairline Registry Status Ledger followed immediately by the asymmetric `1.55fr / minmax(280px, 1fr)` Primary Triage Split so unresolved anomalies and recent scored transfers anchor the left column while 24h risk distribution and validator voting weight sit inline on the right.

## Elevation & Depth

Surfaces are **flat by default**. Structural depth comes from crisp tonal stepping (`#f6f7f5` Salt-Linen canvas -> `#ffffff` Ledger White panels -> `#eef2ef` Linen Inset table headers, disclosure trays, and pagination bars) separated by 1px hairline borders (`#cfd8d3` outer frame, `#e3e8e5` internal dividers). Shadows never appear on KPI strips, static panels, or table rows; they appear solely on three transient or raised states: the active segmented tab pill, the floating live alert toast stack, and the modal article dialog (paired with dimmed navy scrims for modals and mobile drawers).

### Shadow Vocabulary
- **Active Segment Pill** (`box-shadow: 0 1px 2px rgba(14, 23, 34, 0.08)`): Lifts the selected tab inside `.segmented-tabs` off the `#eef2ef` recessed track.
- **Floating Alert Toast** (`box-shadow: 0 10px 26px rgba(14, 23, 34, 0.16)`): Separates fixed bottom-right live Socket.IO alert cards (`360px` max width, `1px solid #aebcb5`) above the scrolling workspace.
- **Article Modal Dialog** (`box-shadow: 0 18px 40px rgba(14, 23, 34, 0.22)`): Grounds the `min(500px, 92vw)` QIE News reader dialog over a `rgba(13, 27, 42, 0.55)` backdrop scrim.

### Named Rules
**The Hairline Ledger Rule.** Convey hierarchy at rest solely through tonal surface stepping (`#f6f7f5` canvas, `#ffffff` ledger surface, `#eef2ef` inset) and 1px hairline borders (`#cfd8d3` and `#e3e8e5`); apply ambient shadows only to the active segmented tab pill, modal article reader, and floating alert toast cards.

## Shapes

The form language is machined and rectilinear with disciplined low radii (`4px` to `6px`) that keep telemetry tables, filter bars, and status badges crisp without feeling brittle. Primary panels, ledger strips, inputs, nav items, buttons, and toast cards share a `6px` outer corner radius; inset controls (`mode-tag`, `feed-pill`, `disclosure-btn`, `resolve-btn`, `page-btn`, and inline disclosure boxes) step down to `5px`; dense status/severity pills and active segment buttons tighten to `4px`; the modal article dialog softens slightly to `8px`; and `999px` pill geometry is reserved strictly for `4px`–`5px` capacity tracks (`power-track`, `settlement-track`) and the `20px` circular alert count badge inside the navy rail. All risk swatches use `2px` square chips (`8px x 8px`), and stacked distribution bars use `3px` corners with `2px` white dividers between segments.

### Named Rules
**The Machined Corner Rule.** Keep container and control radii tight between `4px` and `6px` (`8px` on the modal dialog) so ledger panels, inputs, and status badges read as precision instrumentation rather than soft consumer cards.

## Components

Every interactive and structural primitive prioritizes crisp borders, explicit state feedback (`140ms ease` transitions, `2px solid #1d4ed8` / `#4ea8de` focus-visible rings), and scannable operational labels.

### Buttons
- **Shape:** Low machined corners (`6px` for primary/secondary/bulk actions; `5px` for compact `resolve-btn`, `disclosure-btn`, `page-btn`, and `notice-retry-btn`).
- **Primary:** Harbour Cobalt fill (`#1d4ed8`), `1px solid #1d4ed8` border, white ink (`#ffffff`), `0.8125rem` (`600` weight), `min-height: 36px`, `padding: 6px 14px` (`34px` min-height on header `Connect wallet`; `32px` min-height, `0.75rem`, `5px 12px` on compact `.action-btn-sm`).
- **Hover / Focus:** Transitions over `140ms ease`; primary hover deepens to `#1e40af`; keyboard focus draws a `2px solid #1d4ed8` outline with `2px` offset (`#4ea8de` inside the navy rail); disabled buttons drop to `opacity: 0.45`.
- **Secondary / Connected / Resolve:** Secondary and connected-wallet buttons use `#ffffff` ground, `1px solid #aebcb5` border, `#3b4b5c` (or `#0e1722` when connected) ink, shifting to `#eef2ef` on hover. Inline `Resolve` uses Normal Teal (`#0f766e`) on `#ecfdf7` with `#99dfcb` border (`#d7f7eb` on hover), while bulk `Resolve selected` uses solid `#0f766e` with `#ffffff` ink (`min-height: 32px`). `Details` disclosure toggles sit at `6px 10px` (`0.75rem`, `#3b4b5c`, `1px solid #aebcb5`).

### Chips & Status Pills
- **Style:** `4px` radius, `2px 8px` padding, `0.75rem` (`600` weight), `1.4` line-height, `1px solid` semantic border, and `12px` Lucide `1.7`-stroke icon (`5px` gap). Utility metadata pills (`mode-tag`, `feed-pill`, `period-chip`, `meta-pill`, `mono-chip`) use `5px` radius, `#eef2ef` inset fill, `#cfd8d3` / `#e3e8e5` border, and `4px 9px` padding (`28px` height in the topbar).
- **State:** `Normal` / `Active` / `Online` / `CONFIRMED` / `Resolved` (`#0f766e` on `#ecfdf7`, `#99dfcb` border); `Medium` / `Offline` / `PENDING` / `Read-only` (`#92400e` on `#fffbeb`, `#f2cf7e` border); `High` / `flagged` (`#9a3412` on `#fff6ee`, `#f2b58a` border); `Critical` / `Watchlist match` / `FAILED` (`#991b1b` on `#fef2f2`, `#f3acac` border); `Unscored` / `Chain activity` / `RAW` (`#334155` on `#f1f5f9`, `#cbd5e1` border); `Verified bridge` (`#1e40af` on `#eff6ff`, `#bfdbfe` border). Unread alert badge in the rail uses `#b91c1c` pill fill (`999px`) with `#ffffff` mono count.

### Cards / Containers
- **Corner Style:** `6px` outer radius (`8px` on `.news-dialog`).
- **Background:** `#ffffff` primary ledger panels and KPI strips on `#f6f7f5` Salt-Linen canvas; `#eef2ef` inset for table headers, pagination footers, and expandable disclosures; `#fffbeb` (with `#f2cf7e` border and `#92400e` ink) for offline/unloaded notice banners.
- **Shadow Strategy:** Flat `0` shadow at rest; ambient shadow reserved for `.toast-card` and `.news-dialog` (see Elevation & Depth).
- **Border:** `1px solid #cfd8d3` outer border (`#aebcb5` on floating toasts and dialogs), with `1px solid #e3e8e5` internal cell and row hairlines.
- **Internal Padding:** `16px 20px` on ledger cells and panel headers (`16px 20px 14px`), `14px 20px` on triage rows (`16px 20px` on alert audit rows), `12px 16px` on table cells, and `20px` on locked/empty bands (`12px 14px`–`14px` compact padding below `767px`).

### Inputs / Fields
- **Style:** Stacked `.field-group` (`5px` gap) with `0.75rem` (`600`) `#3b4b5c` label over `min-height: 36px` inputs, selects, and textareas (`padding: 7px 10px`, `6px` radius, `1px solid #aebcb5`, `#ffffff` bg, `0.8125rem` `#0e1722` ink, `#516273` placeholder). Search inputs add a `14px` icon at `left: 10px` with `30px` left input padding. Checkboxes are `16px x 16px` with `accent-color: #1d4ed8`. Segmented chart tabs sit in a `3px`-padded `#eef2ef` track (`6px` radius, `1px solid #cfd8d3`).
- **Focus:** `2px solid #1d4ed8` focus-visible ring (`2px` offset), transitioning `140ms ease`.
- **Error / Disabled:** Wallet/form status messages use `0.75rem`–`0.8125rem` inline feedback (`#1d4ed8` info, `#991b1b` error, `#0f766e` confirmation); disabled buttons render at `opacity: 0.45` with `not-allowed` cursor.

### Navigation
- **Style, typography, default/hover/active states, mobile treatment:** Fixed `240px` Admiralty Navy rail (`#0d1b2a`, `border-right: 1px solid #25405d`) houses the `56px` brand header (`ValiGuard` + `Compass` SVG), `QIE Mainnet` seal (`#132539`), `Monitoring` nav group (`0.875rem` `500` `#b8c7d9`, `36px` min-height, `6px 10px` padding, `6px` radius; `#19304a` hover; `#1a3654` active bg + `#2f5278` border + `#ffffff` ink + `#4ea8de` icon), live `QIE node height` telemetry card (`1.0625rem` mono), and bottom `Profile` + `Contact support` links. Paired with a sticky-top `56px` `#ffffff` utility header (`border-bottom: 1px solid #cfd8d3`) carrying `Workspace > [Section]` breadcrumb, mode/feed status pills, and `WalletConnect`. Below `767px`, the rail transforms into a `min(272px, 88vw)` slide-over dialog with Escape/Tab focus trapping.

### Cross-Chain Corridor Dispatch
The signature watchband (`CorridorDispatchBand`) presents origin-to-QIE bridge corridors in a full-width `.registry-panel` table: origin chain `→ QIE` monospace target, `Verified bridge` (`#eff6ff`) vs `Chain activity` (`#f1f5f9`) classification badge, tabular transfer count, settled vs observed QIE liquidity paired with a `4px` `#1d4ed8` capacity track (plus extra asset volumes), clickable `#fff6ee`/`#9a3412` flagged-anomaly jump pill, and `Active` / `Unknown` status pill.

### Active Anomaly Triage Queue
The signature triage feed (`OverviewTriage`) lists up to 4 unresolved medium-to-critical detections ordered for immediate review, pairing severity/watchlist badges, relative timestamp, truncated monospace tx hash, plain-English `formatHumanReason` narrative, and inline `Score` + `Confidence` metrics with an expandable `Details` button revealing a `2-column` `#eef2ef` disclosure grid (`Original trigger`, `Full transaction hash`, `Sender address`, `Observed transfer value`, `Detection signals`) and a one-click `Resolve` button.

### Named Rules
**The Honest State Rule.** Gate protected telemetry behind explicit lock bands and display `Unavailable`, `Unscored`, `Sync unknown`, or `—` when API, model, or balance data is missing rather than synthesizing placeholder zeros or optimistic risk grades.

## Do's and Don'ts

Concrete guardrails derived strictly from the shipped `new_frontend_2` maritime clearing console.

### Do:
- **Do** keep the 240px Admiralty Navy rail (`#0d1b2a`) fixed alongside the Salt-Linen workspace (`#f6f7f5`) at desktop widths (`>=768px`, narrowing to `216px` below `1150px`), collapsing to a focus-trapped slide-over drawer with a `rgba(13, 27, 42, 0.62)` backdrop below `767px`.
- **Do** pair every semantic severity pill (`Normal`, `Medium`, `High`, `Critical`, `Unscored`) with its explicit text label, 1px tinted border, and `1.7px`-stroke vector icon so tier meaning never relies on color alone.
- **Do** apply `JetBrains Mono Variable` and `tabular-nums` to transaction hashes, `qie1...` addresses, `#1,245,032` block heights, QIE balances, latencies, and Chart.js axis ticks while keeping navigation, headings, and plain-English anomaly explanations in `Public Sans Variable`.
- **Do** render explicit locked bands, `Unavailable` / `Unscored` / `Sync unknown` states, or `—` dashes whenever the wallet is disconnected, the backend API is offline, or the ML model is unloaded.
- **Do** surface expandable inline `Details` disclosures on anomaly triage and audit rows for original triggers, full hashes, sender addresses, and observed values without forcing modal navigation.

### Don't:
- **Don't** replace the daylight Salt-Linen workspace (`#f6f7f5`) and crisp white panels (`#ffffff`) with dark-slate cards, translucent glassmorphism, or glowing accent borders.
- **Don't** apply drop shadows to static registry panels, KPI ledger cells, or table rows — reserve shadows strictly for the pressed segmented tab pill, article dialog, and live alert toast cards.
- **Don't** add uppercase tracked eyebrow kickers above section headings, emoji glyphs inside controls, or hard offset shadows.
- **Don't** use `Harbour Cobalt` (`#1d4ed8`) as a severity fill or use semantic warning/critical hues (`#92400e`, `#9a3412`, `#991b1b`) on neutral navigation chrome.
- **Don't** introduce soft oversized radii (`12px+`) on cards, buttons, or inputs — stay within the `4px`–`6px` instrument scale (`8px` on modal dialogs, `999px` only on progress tracks and the rail alert badge).
