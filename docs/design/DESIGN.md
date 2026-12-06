# Design Policy — Local SQL Agent UI

> **Status:** implemented in 5.0.0 (kept as the record of the decisions; the log in §13 continues after it) · **Owner:** product + engineering  
> **Supersedes:** ad-hoc styling in `web/`, `webapp/`, `site/` as three independent surfaces  
> **Does not supersede:** `docs/admin-panel-architecture.md` (ops contract), API contract v2

This document is the single source of truth for every pixel this project ships.
It is written the way the rest of the repository is written: decisions and the
reasons behind them, not a style gallery.

---

## 1. Why this exists

Three front-ends currently share one engine and no identity:

| Surface | Role today | Problem |
|---|---|---|
| `web/` | Conversational analyst UI + admin | Strong tokens, weak IA, demo chrome in production |
| `webapp/` | Flask single-shot with auth | Parallel product model, foreign palette, full page reload |
| `site/` | Marketing / landing | Foreign palette, CDN fonts, minified CSS, wrong hero SQL |

A product that cannot be recognised across surfaces is not a product. This
policy freezes **one** design language and **one** ship vehicle.

---

## 2. Service design frame

The service is not "a chat box over SQL". It is a **governed analysis loop**:

```
ask → clarify → generate → guard → execute → interpret → remember → audit
```

Every UI decision must make one of those eight steps clearer, safer, or faster.
Anything that does not is decoration and is removed.

### Actors

| Actor | Primary surface | Job to be done |
|---|---|---|
| Analyst | `web/` (product) | Get a trustworthy number or table, fast, in Persian or English |
| Operator / admin | `web/` `/admin` | Know if the deployment is healthy; fix keys, cache, feedback |
| Visitor / buyer | `site/` | Understand the pitch in under 60 seconds; reach the repo |
| Future: API client | none | Out of scope for this policy |

### Moments that matter

1. **First open** — health is visible; identity state is obvious; no mode switch.
2. **Ask** — one primary action; sample stories only in demo.
3. **Doubt** — assumptions, guard verdict, and truncation are first-class, not footnotes.
4. **Failure** — honest empty/error, with a next action.
5. **Return** — session list restores context without re-asking.
6. **Ops firefight** — admin leads with what is broken, not with equal cards.

---

## 3. Product surfaces (after 5.0)

| Path | Status | Decision |
|---|---|---|
| `web/` | **Canonical product UI** | Analyst + admin. Owns tokens, icons, components. |
| `webapp/` | **Frozen → removed** | Auth moves to the API (`/v2` + API keys already exist). Flask UI is not extended. |
| `site/` | **Marketing only** | Same brand hues, same type voice, self-hosted fonts, unminified CSS. |
| `docs/design/` | **New** | This policy + token reference + mockups. |

There is one product UI. Auth is an API concern, not a second frontend.

### 3.1 Auth dependency (blocker for retiring `webapp/`)

`webapp/` authenticates with username/password sessions. `web/` authenticates
with an API key in `localStorage`. Those are different models.

`webapp/` is therefore **frozen** immediately (no new features; security
fixes only), and **not deleted** until one of these is true:

- Operators already issue per-analyst API keys via the admin panel and
  `web/` is the production entry point, **or**
- FastAPI gains a session/login path that replaces Flask's, with tests.

Deleting a live login surface without a replacement is an outage, not a
cleanup.

---

## 4. Design tokens

Tokens live in `web/styles/tokens.css` and are the only place colours, radii,
shadows, and type sizes are defined. Light and dark redefine the **same**
custom properties — never invent a colour that exists only inside a media
query (already true in `web/styles/style.css`; that file's header is law).

### 4.1 Brand vs status

Two colour axes, never mixed:

- **Brand** — chrome, primary actions, focus, identity of the product.
- **Status** — a fact about the system right now (good / warn / critical / neutral).

Source-of-assumption colours remain a **third** axis (question / session /
policy / memory / default). Chart focus-vs-context is a **fourth**, narrow axis.

### 4.2 Palette (light)

| Token | Hex | Role |
|---|---|---|
| `--navy` | `#0b1526` | Deep chrome, question bubbles, admin mark |
| `--navy-2` | `#16233a` | Elevated navy |
| `--navy-3` | `#22334e` | Navy interactive |
| `--teal` | `#2563eb` | Primary brand, primary action |
| `--teal-d` | `#1d4ed8` | Brand hover / emphasis |
| `--teal-l` | `#e8f0ff` | Brand soft fill |
| `--bg` | `#f5f7fb` | Page ground |
| `--card` | `#ffffff` | Surface |
| `--card-2` | `#f6f8fc` | Nested surface |
| `--border` | `#e2e8f2` | Hairline |
| `--ink` | `#0b1526` | Body text |
| `--muted` | `#52627a` | Secondary text |

The teal ramp and `--muted` are **contrast-derived, not aesthetic**. The
original brand teal `#0d9488` measures 3.74:1 on `--card` and 3.46:1 on
`--bg`; `--muted`'s earlier `#64748b` reached only 4.40:1 on `--bg`. All
three sit under WCAG 1.4.3's 4.5:1 floor for body text. The shipped values
move lightness only — hue and saturation are unchanged — and clear the bar
at 5.21, 6.74 and 5.02 respectively. Restoring the brighter teal because it
reads as more vivid reintroduces a failure that
`tests/web_ui/test_web_ui_contrast_and_failure.py` will catch, and this
table listed the pre-fix values for long enough that anyone implementing
from it would have rebuilt the defect by hand.

Status and source tokens stay as they are in `web/styles/tokens.css` (they
are already correct), as do dark-mode values — copy from that file.

### 4.3 Type

| Role | Family | Notes |
|---|---|---|
| UI / body | `Vazirmatn`, `Segoe UI`, Tahoma, sans-serif | Persian-first; self-hosted in `web/styles/fonts.css` |
| Mono / SQL / ids | `Consolas`, `Cascadia Code`, monospace | Always `dir="ltr"` islands |
| Marketing display | same stack as product | Site may keep a Latin display face **only** if it falls back cleanly and is self-hosted |

No Google Fonts. No third-party CDN. The product's pitch is "no cloud
dependency"; a font request to Google is a brand lie.

### 4.4 Scale

| Token | Size |
|---|---|
| `--fs-xs` | 11.5px |
| `--fs-sm` | 13px |
| `--fs-md` | 14px |
| `--fs-lg` | 15px |
| `--fs-xl` | 19px |
| `--fs-2xl` | 24px |
| `--radius` | 18px |
| `--radius-sm` | 12px |
| `--radius-pill` | 999px |

Spacing uses an 4px base: 4 / 8 / 12 / 16 / 20 / 24 / 32.

### 4.5 SQL code surface

The generated-SQL block is an **always-dark editor surface** in both UI
themes. Its colours are **not** chrome brand aliases — brand teal is wrong
for reading a SELECT list against near-black.

| Token | Hex | Role |
|---|---|---|
| `--sql-bg` | `#f7f9fd` | Code ground |
| `--sql-text` | `#1c2740` | Base text / identifiers |
| `--sql-keyword` | `#1d4ed8` | SELECT, FROM, WHERE, TOP, AS, DESC |
| `--sql-number` | `#8a5a00` | Literals |
| `--sql-function` | `#6d28d9` | SUM, COUNT, … |
| `--sql-string` | `#0f766e` | Quoted strings |
| `--sql-operator` | `#64748b` | `=`, `<`, punctuation |
| `--sql-comment` | `#5b6b82` | Comments (italic) |

**Prettify + highlight pipeline (display only) — `web/js/sql-display.js`:**

1. Copy always uses `Turn.sql_display || Turn.sql` from the Turn object.
2. Display: multi-line strings (the server's `sql_display`, laid out by
   `pretty_sql` in the house style of `security/sql_format.py`; scenario SQL)
   stay as-is; one-liners are prettified with vendored sql-formatter
   (`tsql`, upper keywords, tabWidth 2). The server-side layout is decision
   D13.
3. Prism + T-SQL patch colours the block (`[Bracketed]` ids, `N'…'`).
4. Any formatter/highlighter failure falls back to the previous layer's
   text; the SQL never disappears.

Covered by `tests/web_ui/test_web_ui_sql_highlight.py` /
`run_sql_highlight.mjs`.

---

## 5. Information architecture

### 5.1 Analyst chrome

**Top bar (fixed height ~56px):**

```
[ brand-mark ] [ product name          ]     [ health · one control ] [ user menu ]
```

| In top bar | Out of top bar |
|---|---|
| Brand | Mode switch (simulated) — URL param / debug only |
| One health control (opens details) | Three always-on pills |
| User menu: API key, theme, memory, about | Inline password field |
| | Backend base URL (already moved to config.js — stays) |

**Body:**

```
┌──────────┬──────────────────────────────────────┐
│ sessions │  transcript (scrolls)                │
│ (260px)  │                                      │
│          │                                      │
│          ├──────────────────────────────────────┤
│          │  composer (bottom, not sticky-top)   │
└──────────┴──────────────────────────────────────┘
```

Composer moves to the **bottom**. Sticky-top composer fights a multi-turn
transcript after turn two.

**Empty transcript (6.17.0).** A conversation with no turns shows one hint
line and, in live mode with a key, up to six one-click start questions: the
deployment's own `examples.yaml` questions, from `GET /v2/examples`. The server
offers a question only when its SQL passes the guard for the caller's
`denied_columns` and returns question text only, never SQL. The chips are
hidden until they arrive, so with no examples, an older server or an error the
empty state is the hint alone. The demo mode's sample stories are a separate,
demo-only affordance.

### 5.2 Turn anatomy (production default)

**Contract first.** `docs/api-contract-v2.md` §5 and §7 are not optional:

- `resolved_question` is "the system showing its work" — visible when present.
- Assumption chips appear **before the result** so a misunderstanding is
  caught *before* the number is trusted.
- SSE `stage` events exist to drive a live pipeline strip; `resolved` and
  `assumptions` arrive in the first few hundred ms precisely so the analyst
  can correct course before generation finishes.
- Clarifications are one-click offers, not a modal gate.
- Guard verdict belongs next to the SQL it applies to.

A successful turn renders, in order:

1. **Question bubble** (navy) — always.
2. **Resolved question** — only when present **and different from the
   question** (spacing aside; 6.17.0): teal-bordered, labelled «برداشت سامانه
   از پرسش». A resolved question that only repeats the question bubble is the
   same sentence twice and is left out. Never buried.
3. **Basis line** — when this turn refines an earlier one (jump link).
4. **Assumption chips** (editable + pin) + **clarification offers** — when
   `ambiguity` is non-empty. Visible, not in a drawer.
5. **Stage strip** — slim five-step progress while streaming; collapses to
   a one-line summary (`۵/۵ · ۱٫۲ ثانیه`) on `done`. Not five cards.
6. **Outcome line** — `N ردیف · گارد ✓/✕ · TOP n` — always after done.
7. **SQL** — expanded on first turn, on failure, and while streaming;
   collapsible afterwards. Guard pill + rule live in the SQL header.
8. **Result** — table, chart, scalar, zero-rows, or omitted-rows — always
   when rows exist or when "no rows" is itself the answer. Under it, a
   **rating footer**: «پاسخ درست است» (a one-click toggle) and «پاسخ نادرست
   است» (6.16.4), which opens the flag form in the drawer and focuses it; the
   report itself is still sent from that form. A sent report shows on the
   button as «✓ گزارش شد». The two ratings undo each other: the later one
   wins.
9. **Interpretation** — when the analyst asked for it, in the main flow
   after the result, with its truncation qualifier above it
   (`DESIGN-INVARIANTS.md` §9: what a user switches on is never hidden).
10. **Details drawer** (collapsed) — full pipeline timings, LLM status strip,
   warnings, the flag form («این عدد درست نیست؟», category and note), export
   options beyond the primary action.

**What stays out of the default turn chrome:** five equal nested cards,
LLM status strip on every turn, sample-story buttons, mode switch.

**What never goes in the drawer:** assumptions, clarifications, resolved
question, guard verdict. Those are the product's trust surface. Hiding them
is a product regression dressed as IA cleanup.

### 5.3 Admin

```
┌ sticky nav ─────────────────────────────────────────────────────────┐
│ (status│quality & use│access & keys│data & config│all)  links of view │
└─────────────────────────────────────────────────────────────────────┘
  [ health summary rail — always first, in every view ]
  [ the sections of the chosen view … ]
```

- **Grouped views** (`web/admin/views.js`): the sticky nav opens with a
  segmented control, one button per view; only the chosen view's sections
  are shown and the jump links after the control list only those. Views:
  status (maintenance, checks), quality and use (audit, feedback, quality,
  usage), access and keys (access requests, keys, failed authentication),
  data and configuration (cache, config, schema drift, vocabulary), and
  «همه», the whole page. Every section is in exactly one named view.
- The default view is status; the last one chosen is remembered per
  browser. A `#sec-*` link opens the view that holds it, so bookmarks and
  the summary rail's items (each opens its section) keep working. A view
  that needs attention (a failed check, maintenance on, open feedback) has
  a dot on its button plus screen-reader text.
- Sections are hidden, never moved or unloaded: every card loads and
  auto-refreshes as before, so switching views never shows a stale card.
  If setting the views up fails, every section stays shown.
- Sticky nav: one line, horizontal scroll on narrow.
- **Health summary rail** at top: N failed checks · open feedback · maintenance on/off · last refresh.
- Per-section refresh replaced by **global auto-refresh (30s) + last-updated**; manual ↻ only on the rail.
- Severity stripes stay.

### 5.4 Site

- Same brand hues (teal/navy), not acid-green as primary identity.
- Optional night register for marketing **may** stay, but accent must be
  product teal, not a foreign neon.
- EN | FA as segmented control; other locales behind a menu.
- Hero SQL must be syntactically valid (every alias joined).
- Self-host fonts. Unminify CSS into `site/styles/` modules.

---

## 6. Interaction rules

| Rule | Rationale |
|---|---|
| One primary action per view | Ask. Issue key. Save. Not three equal buttons. |
| Destructive actions use status-critical, never brand | Revoke, clear cache, delete session |
| Focus-visible ring on every interactive element | `--focus-ring`; never `outline: none` without replacement |
| `prefers-reduced-motion` kills all animation | Already true — keep |
| Disabled sample stories only in simulated mode | Production does not advertise demo scripts |
| Copy always copies source of truth (Turn.sql), never highlighted DOM | Already true — keep |
| Keyboard: Enter submits, Shift+Enter newline, IME-safe | Already true in webapp — port to `web/` |

---

## 7. Icons

- **No emoji in UI chrome.** Render variance and contrast are not acceptable
  at this engineering level.
- Inline SVG, 16×16, 1.5px stroke, `currentColor`.
- Initial set: menu, close, sun/moon, brain/memory, refresh, copy, download,
  chevron, check, alert, database, shield.
- Lives in `web/assets/icons/` as a sprite or a small `icons.js` module
  (no build step — keep the static-file contract).

---

## 8. Accessibility bar

| Requirement | Standard |
|---|---|
| Body text contrast | ≥ 4.5:1 |
| Large / display | ≥ 3:1 |
| Status never colour-only | Stripe + word (already true on admin checks) |
| Dialogs | `role="dialog"`, `aria-modal`, focus trap, Esc closes |
| Live regions | Transcript `aria-live="polite"`; health `role="status"` |
| Tap targets | ≥ 44×44 on touch viewports |
| RTL | Logical properties only; identifiers isolated LTR |

---

## 9. Engineering constraints

1. **No build step** for `web/`. Static files, ES modules, vendored Prism.
2. **CSP:** `script-src 'self'` — no inline handlers. New icons ship as files or
   DOM-created nodes, not string HTML with handlers.
3. **Tokens in one file.** Surfaces import tokens; they do not redefine hex.
4. **Tests:** `tests/web_ui/` already asserts direction, XSS, structure.
   Every IA change lands with a corresponding test (markup contract, not
   pixel snapshots).
5. **Python surfaces** (if any remain) do not invent a second palette.
6. **Documentation:** this file + CHANGELOG + `web/README.md` update together.

---

## 10. Naming

| Kind | Convention | Example |
|---|---|---|
| CSS custom property | `--kebab-case` | `--status-good` |
| CSS class | `kebab-case`, block/element | `turn-outcome`, `admin-check` |
| JS module file | `kebab-case.js` | `render/turn.js` |
| JS function | `camelCase` | `createTurnCard` |
| JS constant | `SCREAMING_SNAKE` | `DEFAULT_BASE_URL` |
| Test file | `test_<area>_<behaviour>.py` | `test_web_ui_turn_anatomy.py` |
| Branch | `feature/`, `fix/`, `docs/`, `chore/` + short noun | `feature/ui-design-system` |
| Commit | Conventional Commits | `feat(web): collapse turn cards to outcome-first anatomy` |
| PR title | same as commit subject | |

---

## 11. Versioning and release

| Change | Version bump |
|---|---|
| Token extraction only, no IA change | minor (4.13.0) |
| Turn anatomy / topbar / admin nav — **breaking for muscle memory** | **major (5.0.0)** |
| Site rebrand + self-host fonts | minor, ships with 5.0 |
| `webapp/` removal | major, same 5.0 train |

Release checklist (each train):

1. Design + tests + docs land on `feature/…`
2. PR into `main`, human-week scope max
3. CI green, coverage gate holds (`web/` remains omitted from coverage)
4. CHANGELOG entry matches `core/version.py` (`tests/test_version.py`)
5. Tag `vX.Y.Z`
6. Close merged branches

---

## 12. Non-goals (5.0)

- New framework (React/Vue/Svelte). Out. Static ES modules stay.
- Pixel-perfect Figma parity process. Mockups are HTML in `docs/design/mockups/`.
- Full i18n of product chrome (product stays Persian-first; site keeps EN/FA+).
- Real-time collaboration, theming marketplace, plugin system.

---

## 13. Decision log

| # | Decision | Why |
|---|---|---|
| D1 | `web/` is the only product UI | Two product models cannot share one engine claim |
| D2 | Mode switch leaves chrome | Synthetic data next to live is an integrity hazard |
| D3 | Composer: **bottom is default, top is under review** | Transcript-first after turn two; but this is an ask-tool, not a chat app — A/B the first week of 5.0 pilot before freezing |
| D4 | Turn is outcome-first **but trust UI stays visible** | Contract §5/§7: assumptions and resolved question before the result |
| D5 | Pipeline becomes a **slim stage strip**, not five cards, not hidden | SSE `stage` events exist for progressive feedback; cards were the problem, progress was not |
| D6 | Admin gets sticky nav + health rail | Ten equal sections is not ops design |
| D7 | No emoji icons | Uncontrolled rendering; no a11y story |
| D8 | Self-host all fonts | Offline / privacy pitch is a lie otherwise |
| D9 | `webapp/` frozen **only after auth path is proven** | API keys ≠ Flask passwords; see §3.1 |
| D10 | 5.0.0 major | Analyst muscle memory breaks; call it out |
| D11 | User menu owns theme + language + API key | Topbar stays readable; identity and prefs in one place |
| D12 | Chrome i18n fa/en via `web/js/i18n.js` | Engine is bilingual; shell must not be Persian-only forever |
| D13 | The SQL an analyst reads is laid out by the server in one house style, **for display only**, and only when the layout parses back to the same statement | See "D13 in full" below |
| D14 | A `denied_columns` entry can be scoped to a table and/or data source, and then makes the column **join-only** | See "D14 in full" below |
| D15 | Both ratings sit on the answer: «پاسخ درست است» and «پاسخ نادرست است» side by side under the result (6.16.4); the flag form stays in the drawer | The flag hidden in the drawer was not found next to the confirmation (#223). The shortcut opens the existing form, so there is still one flag path, one set of categories and one endpoint |
| D16 | The admin panel shows one **view** at a time — «وضعیت», «کیفیت و استفاده», «دسترسی و کلیدها», «داده و پیکربندی», «همه» — by hiding sections, never moving or unloading them (6.17.0) | Thirteen sections were 6,800 px tall. Hiding changes no data flow, keeps every `#sec-*` link working and keeps «همه» as the old page; see §5.3 |
| D17 | An empty conversation offers `examples.yaml` questions the guard accepts **for that caller**, as text only (6.17.0) | A new analyst had nothing to ask. Offering a question the caller's key would refuse is a broken promise and reveals that a restricted column exists |
| D18 | Server timestamps on the admin panel are Persian calendar dates with the ISO string as the title (6.17.0) | Raw `2026-10-27T10:46:31.435668` is unreadable for the operators the panel serves; the exact value stays one hover away |

### D13 in full — the house SQL layout (6.5)

*Context.* The SQL a client shows is whatever the model happened to emit, and
models are inconsistent: the same deployment gives a clean multi-line
statement for one question and a single 300-character line for the next. The
reader cannot tell that this says nothing about the query; it looks as if the
system formats sometimes and not others. A client-side formatter cannot fix
it alone, because the stream's first paint and a refused statement's reveal
would still differ from what the server later reports.

*Decision.* The server lays the statement out (`security/sql_format.format_sql`,
reached through `security.sql_guard.pretty_sql`): `SELECT` alone on its line,
one item per line with a leading comma, aliases and join conditions in aligned
columns, `AND` / `OR` right-aligned under `WHERE`, `HAVING` and `ON`. It is for
T-SQL; any other dialect gets sqlglot's printer under the same check. Four
rules keep it honest:

1. **Display only.** `Turn.sql` is the text that was validated, executed and
   audited and is never touched; `Turn.sql_display` is what the UI renders and
   the copy button copies. Re-rendering the executed SQL would make the audit
   trail record a statement nobody ran. A refused statement gets
   `rejected_sql_display` the same way, and the streamed `sql` event carries
   `sql_display` so the first paint is the final text.
2. **Equivalence is checked, not assumed.** After laying a statement out, the
   result is parsed again and compared with the parse of the input; a layout
   whose tree differs is thrown away. The expression text itself still comes
   from sqlglot's T-SQL generator.
3. **A fixed fallback order.** A statement with a comment, a non-`SELECT`,
   or a clause the layout does not handle (`PIVOT`, `OPTION`, `INTO`,
   `ROLLUP`, comma joins, ...) goes to sqlglot's pretty printer, used only
   when its output parses back to the same tree (it rewrites some
   expressions: `DATEDIFF(day, a, b)` gains `CAST` calls, `dbo.fn(1)` becomes
   `dbo.FN(1)`); otherwise the input comes back unchanged, as several
   statements in one string always do.
4. **It never raises.** Nothing about presentation is worth failing a
   successful query over.

*Alternatives.* Formatting only in the browser leaves two formatters
disagreeing and cannot cover the first paint or a refused statement; sqlglot's
default layout alone is rejected because it neither matches how the
maintainers write T-SQL nor leaves function names alone.

*Consequences.* The web client needs no change: it shows a multi-line
`sql_display` as it is, in a `white-space: pre` block, and runs its own
formatter only on one-liners. `/query` and the CLI return the validated SQL
unchanged: the layout belongs to conversation turns. The API fields are in
`docs/api-contract-v2.md` §4 and §7.

### D14 in full — scoped, join-only column restrictions (6.8)

*Context.* `denied_columns` matched a column by bare name across every table
and every data source, and refused every reference. A warehouse where every
table has an `ID` could not hide one table's `ID` without breaking almost
every join, and a date dimension replicated into two data sources could not
be restricted in one of them only.

*Decision.* Entries of the same `denied_columns` array may be scoped:

| Entry | Meaning |
|---|---|
| `Col` | Unchanged: denied everywhere, every reference. |
| `schema.Table.Col` | Join-only on that table, in every source that holds it. |
| `Source:schema.Table.Col` | Join-only on that table, only when the query runs on `Source`. |
| `Source:Col` | Join-only on every table of `Source` that has `Col`. |

A join-only column may appear in exactly one place: as one side of an equality
between two columns inside a `JOIN ... ON` (directly or under `AND` / parentheses).
Everywhere else (select list, `WHERE`, `GROUP BY`, `ORDER BY`, `HAVING`, a
function argument, `ON` against a literal, `USING (...)`, a comma join's `WHERE`
predicate, a `*` that expands to it) the guard refuses with the correctable
reason `join_only_column`, whose `subject` is the whole entry. It is correctable
where a full denial is not, because a rewrite can still answer the question.
Rules that keep it honest:

1. **Checked when written, not guessed.** `security/column_policy.py` parses
   entries into a frozen `ColumnPolicy`. At key load and in the admin ACL
   writer every scoped entry is checked against `schema.yaml` and
   `datasources.yaml` (the source exists, the table exists and is in it, the
   column exists), so a typo stops start-up instead of restricting nothing.
   If the schema cannot be loaded at that moment the check is deferred and the
   guard repeats it on every query, refusing on failure.
2. **The source is the executor's.** The guard asks
   `database.routing.choose_datasource` which source the query runs on (the
   default source when it is a candidate, else the first in
   `datasources.yaml`), and only entries for that source (or for none) apply.
3. **Resolution follows scope.** A qualified reference resolves through the
   nearest enclosing select that defines the alias. A CTE or derived-table alias
   is not a restricted table: its body is checked where it is written, so outer
   references to its output are fine. An unqualified reference counts as
   restricted when any table in its own `SELECT` is restricted for that name.
4. **`*` cannot read around it.** `*` and `alias.*` are expanded against their
   tables; `COUNT(*)` reads no value and is allowed.
5. **The model is told up front.** One line naming the principal's join-only
   columns goes in the per-question part of the prompt (never the cached static
   prefix, which stays byte-identical across principals).
6. **Cache and access requests.** `scope_key` hashes the entries as JSON (they
   now contain `:`); "Request access" removes exactly the entry that blocked
   the query.
7. **Values too.** The value resolver and the dimension vocabulary do not read
   distinct values of a join-only column into the prompt.

*Limits, stated plainly.*

- Join-only hides a value from the **output**, not its **existence**: a join on
  a filtered foreign key can still probe it.
- If the foreign key that points at a hidden primary key is visible elsewhere,
  hiding the primary key is cosmetic. Restrict the foreign key too.
- Unqualified references are treated conservatively, so a valid query may be
  refused once; the message tells the model to qualify the column.
- A name containing `.` or `:` cannot be written in an entry.

*Alternatives.* Making scoped entries full denials would keep every join broken.
A policy block beside `denied_columns` would need a second storage format for
keys in the admin database; reusing the array keeps storage, admin API and
access requests as they were.

---

## 14. Mockups

Interactive HTML (open in a browser, no server):

- [`mockups/analyst.html`](mockups/analyst.html) — production analyst shell + one turn
- [`mockups/admin.html`](mockups/admin.html) — admin with summary rail + jump nav
- [`mockups/tokens.html`](mockups/tokens.html) — palette, type, components

These are **approval artefacts**. Implementation starts only after they are
accepted or explicitly revised.

Still missing before 5.0 freeze (see §14b): dark mode, 375px, health/user
overlays, export flow, empty/loading states.

---

## 14b. Self-audit (post-draft)

The first draft of this policy made three product errors. They are recorded
here so the same shortcut is not retaken:

| Error | Why it was wrong | Correction |
|---|---|---|
| Assumptions/clarifications in the details drawer | Violates api-contract §5/§7; burying the trust surface | Chips stay above the result |
| Pipeline fully hidden on production turns | SSE `stage` events and "show your work" thesis depend on it | Slim strip → collapse to summary line |
| `webapp/` removal treated as pure UI debt | Flask login may be the only production auth | Freeze first; remove only after auth path (§3.1) |

Also still open (not blocking mockup approval, blocking 5.0 DoD):

- Dark-mode mockup (policy claims dark is first-class; mockups are light-only).
- 375px mockup.
- Health popover, user menu, memory drawer, API-key entry — specified in §5.1,
  not drawn.
- Excel/export full flow (format, large result, truncated rows).
- Empty session / first-run / loading skeletons.
- Whether product chrome ships an English locale (engine is bilingual; UI is
  Persian-only today).
- Inventory of `tests/web_ui/*` assertions that the new markup will break —
  Train B must extend them, not delete them.

---

## 15. Next after approval

See [IMPLEMENTATION.md](IMPLEMENTATION.md) for the sequenced TDD plan, branch
train, and 5.0.0 checklist.
