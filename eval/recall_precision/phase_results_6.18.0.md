# Phase implementation results — `project_config_6.18.0`

**Date:** 2026-11-23 · **Spec:** `project_config_updates.md` (this directory)
**Scope:** config-only changes applied to `project_config_6.18.0/`. No Python source, no DB
schema, no write operations changed. `business_rules.yaml`, `relationships.yaml`,
`memory_policy.yaml` left untouched (verified identical to the pristine copy).

> **Important operational note.** The application and the benchmark both resolve config from
> `PROJECT_CONFIG_DIR` (default `project_config`). No override existed, so every validation
> and benchmark below was run with `PROJECT_CONFIG_DIR=project_config_6.18.0` so the edits are
> actually exercised. The pristine `project_config/` is left unmodified and serves as the
> baseline reference (this checkout is **not** a git repository, so there is no `git diff`; the
> per-file diff below was computed against that pristine copy).

## 1. Modified files (9)

| File | Δ (pristine → new) | What changed |
|---|---|---|
| `retrieval_hints.yaml` | −38 / +102 | Was the English template. Now: the 6 auction facts (fully qualified where ambiguous — `Auction_Fact.Contract`) as `fact_tables`; Persian `always_include` triggers for Contract/CustomerContract/Offer/Order/Date/Ring/Broker/Supplier/Customer/Symbol; generic market words (بازار/معامله/حجم/ارزش/قیمت/مجموع/میانگین/آمار) force-include the 3 core auction facts; Persian `fact_patterns`. |
| `system_prompt.md` | −34 / +56 | Removed the template's contradictory generic `## Schema` (`[sales]`/`[ref]`) and fake out-of-scope examples (the real schema is injected separately via `{schema}`). Added a Persian domain section: default-market rule (auction unless آتی/مشتقه/اختیار), metric mapping, ring full-name rule, futures out-of-scope, weekday use-resolved-value rule. Kept the valid T-SQL output rules (fixed the `[sales]` bracket example). |
| `datasources.yaml` | −1 / +7 | `Auction_DM` keywords 3 → 16 (added حراج, بازار, قرارداد, عرضه, سفارش, مشتری, مشتریان, کارگزار, تالار, رینگ, نماد, ارزش معامله, تطبیق سالن). `Future_DM` keywords **unchanged**. `default: Auction_DM` confirmed. |
| `schema.yaml` | +18 | Added `resolvable_columns`/`prefetchable_columns` to 7 small dims (OfferKind, OfferStatus, ContractKind, ContractStatus, ClearingKind, Currency, Symbol). `Auction_Dim.Customer`: `resolvable_columns: [TypeName]` only — deliberately **not** prefetchable (large table). |
| `examples.yaml` | −120 / +81 | Rebalanced 16 auction / 4 futures (futures all anchored "در بازار آتی"). Every `LIMIT` → T-SQL `TOP`. Added the 5 missed patterns: symbol group-by, active-customer count, offer-kind filter, currency filter, legal-customer filter. Added a **kind-filter JOIN example** (see §6) that fixed the RP-028 execution bug. |
| `metrics.yaml` | −18 / +28 | Replaced the `YourFactTable` template with 6 real auction metrics; every expression resolves to a real auction table; aliases carry auction-specific nouns so a generic futures question can't trigger them (verified). |
| `aliases.yaml` | +10 | Added 7 weekday tokens (شنبه…جمعه) mapping to `تاریخ`/`روز هفته` to force the `Date` table; seasons and all other aliases preserved. |
| `entities.yaml` | +12 | Extended value aliases: `Auction_Dim.Customer` (مشتری حقوقی/حقیقی, نوع مشتری, فعال/غیرفعال), `OfferKind` (عرضه صادراتی/داخلی, صادراتی/داخلی), `ContractKind` (نقدی/نسیه/سلف). Existing aliases preserved, no duplicates. |
| `session_policy.yaml` | −3 / +5 | `default_label` "All rings" → "همه رینگ‌ها" (and `options[0]` changed in lockstep — it is the no-filter sentinel), `clarification_prompt` → "رینگ موردنظرتان کدام است؟". Ring option list untouched (already all 21). |

## 2. Before / after benchmark (Layer B — full pipeline, 100 live cases)

| Metric | Baseline | New | Δ |
|---|---:|---:|---:|
| **Layer B Macro Recall** | 85.6% | **91.7%** | +6.1 |
| **Layer B Macro Precision** | 83.4% | **88.2%** | +4.8 |
| **Layer B Micro Recall** | 87.5% | **93.4%** | +5.9 |
| **Layer B Micro Precision** | 85.2% | **89.6%** | +4.4 |
| **Cross-warehouse mis-routing** | 14/100 | **0/100** | **−14 (100% fixed)** |
| Execution errors | 0 | **0** | flat |

### By category (Recall / Precision)

| Category | Baseline R/P | New R/P | Note |
|---|---|---|---|
| simple (20) | 92.3 / 90.8 | 92.8 / 93.8 | ~flat |
| multi (20) | 89.6 / 96.2 | 93.5 / 93.5 | recall ↑ (kind/status filters now resolve) |
| analytical (20) | 85.3 / 82.5 | 95.2 / 92.2 | **↑** (mis-routes gone) |
| **ambiguous (15)** | **57.8 / 43.7** | **75.1 / 58.4** | **↑↑ — the mis-route category** |
| date (10) | 94.7 / 91.0 | **100.0 / 95.5** | weekday now perfect |
| aggregation (10) | 92.3 / 92.3 | 96.0 / 96.0 | ↑ |
| negative (5) | 96.7 / 93.1 | 91.0 / 87.4 | −5.7 (see §6 — 1 true miss + 1 scoring-form artifact) |

### Sub-metric spot checks (baseline → new)

| Case | What | Baseline | New |
|---|---|---|---|
| RP-073 | "حجم بازار" (generic, was misroute) | 0.0 | 0.5 (no longer mis-routed) |
| RP-066 | "میانگین قیمت" (generic, was misroute) | 0.0 | 0.5 (no longer mis-routed) |
| RP-033 | offerkind=صادراتی (was misroute) | misroute | 0.875 |
| RP-022 | حقوقی + ring + year multi-filter | 0.75 | **1.0** |
| RP-015 | weekday شنبه (off-by-one) | 0.5 | **1.0** |
| RP-079 | season/period date | 1.0 | 1.0 |
| RP-028 | نسیه kind filter (was **execution error**) | error | **1.0** |
| RP-047 | symbol group-by | 0.889 | 0.889 (**unchanged**) |

**Futures routing preserved:** explicit futures questions (آتی / مشتقه / اختیار معامله / گواهی
سپرده) all still route to `Future_DM` (verified via `ContextRetriever` → `select_source`), so
legitimate futures queries are unaffected.

## 3. Tests executed and results

- **Config loads end-to-end** (real startup path): schema, examples, metrics, entities,
  `retrieval_hints`, `datasources`, system prompt all load clean under
  `PROJECT_CONFIG_DIR=project_config_6.18.0`. The system prompt no longer contains the fake
  `[sales]`/`[ref]` schema.
- **YAML validity:** all 8 YAML files parse with no duplicate keys.
- **Routing matrix (no-LLM):** 8 generic questions → `Auction_DM`; 5 explicit-futures →
  `Future_DM`. All correct.
- **`resolve_table_ref`:** all 12 `retrieval_hints` table refs resolve to exactly one key.
- **Metric expressions:** all 6 resolve to the intended auction tables.
- **Examples:** all 21 parse as T-SQL; zero `LIMIT`.
- **`pytest`** (run with the default `project_config`, i.e. unmodified):
  - Pre-existing / environmental failures, **not** caused by these changes (they target the
    unmodified default config, not `_6.18.0`): `tests/test_config.py::TestSettings` (3,
    `SQL_DIALECT`/`nolock` in this shell), `tests/test_routing.py` (8, example-schema source
    mapping).
  - `tests/test_filter_values.py` + `tests/test_dimension_vocabulary.py` **pass under
    `PROJECT_CONFIG_DIR=project_config.example` (142 passed)** — their docstring and fixtures
    are written for the *example* schema (they seed example values like `تالار علی‌آباد`,
    `ref.Ring.Name`). They fail under any custom config whose resolvable columns differ from
    the example's, which is expected; the authoritative validation for this deployment is the
    live benchmark above.

## 4. Recommendations applied vs. adapted

All 5 phases of `project_config_updates.md` were applied, with these evidence-driven
adaptations (the report was written from the *baseline* config; the implementation
re-verified each claim against the live code):
- The report's `retrieval_hints` list is used, but bare names that are ambiguous in this
  schema (`Contract` → also `Future_Dim.Contract`, `Broker`, `Customer`) are written
  fully-qualified.
- The report's `examples.yaml` note ("remove futures examples") was **refined**: prompts are
  source-scoped, so the futures examples are already hidden from auction-routed questions;
  the real example fixes are the balance + the `LIMIT`→`TOP` bug + a new kind-filter JOIN
  example (which the report did not anticipate — see §6).
- The report suggested pruning English alias tokens; **not done** (they are harmless once the
  futures examples are source-scoped, and removing them risks TF-IDF regressions).

## 5. Remaining known issues

1. **Symbol grouping (RP-047, 0.889)** did not improve despite a symbol-grouping example —
   top-N commodity questions still sometimes group by contract/customer. This is a model
   behavior, not a config signal issue; a stronger lever would be a dedicated example the
   retriever surfaces for "نماد + پرتقاضا + به تفکیک".
2. **negative category dip (−5.7):** RP-098 missed the inactive-customer exclusion join
   (real model miss); RP-100 used a scalar subquery for the status filter that executed
   correctly (ContractStatus.Name is unique) but is scored as "missing the direct filter" —
   a known scoring-form limitation (report §11). Net ≈1 case in a 5-case category, within LLM
   variance.
3. **RP-066 / RP-073 at 0.5:** no longer mis-routed (the win), but these ultra-generic
   questions ("حجم بازار", "میانگین قیمت") are genuinely under-specified — the model still
   drops an entity the ground truth expects. Further gains here need clarification, not config.
4. **Mechanism constraint:** this deployment uses the static-prefix prompt path (the auction
   prefix ≈10k tokens ≪ the 100k retrieval budget), so the model sees the *entire* routed
   source's schema. That is what makes correct **source routing** the dominant factor — and
   why Phase 1 (routing) delivered almost all the improvement.

## 6. Bug found and fixed during validation (not in the original report)

**RP-028 — kind filter as a broken scalar subquery.** The model generated
`… WHERE c.ContractKind_ID = (SELECT ID FROM ContractKind WHERE PersianName='نسیه')`.
`ContractKind.PersianName` is **not unique** (versioned rows), so the subquery returns >1
value and SQL Server rejects it (error 512), which `database/executor.py` surfaces with the
generic "database is currently unavailable" message (misleading — it is a SQL semantic error,
not an outage). Fixed by adding a `examples.yaml` entry demonstrating the JOIN form:
`… JOIN ContractKind ck ON c.ContractKind_ID = ck.ID WHERE ck.PersianName = 'نسیه'`. RP-028
scored 0 (execution error) before → **1.0** after. **General lesson:** whenever a dimension
display column is non-unique, the few-shot set must show the JOIN filter form, or the model
will pick a broken scalar subquery.
