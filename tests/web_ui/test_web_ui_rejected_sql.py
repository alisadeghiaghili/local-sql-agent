# SPDX-License-Identifier: BUSL-1.1
# Copyright (c) 2024-2026 Ali Sadeghi Aghili
"""Regression test for the "See the SQL" guard-rejection action.

``docs/design/DESIGN-INVARIANTS.md`` §8's failure-anatomy table names
"Rephrase · See the SQL" as the next action for a "Guard: forbidden
statement" rejection. Before this change, ``web/js/render/turn.js`` had
nothing to show for it: ``session.models.GuardVerdict`` carried no refused
statement, so the SQL section printed a flat "not retained" sentence
regardless of how the guard actually failed.

This drives the REAL ``web/js/render/turn.js`` (and its full real render
dependency chain, same staging as ``test_web_ui_sql_highlight.py``) under
Node (see ``run_rejected_sql.mjs``) and asserts:

* a guard-rejected turn carrying ``guard.rejected_sql`` renders a «دیدن
  SQL» control;
* the refused statement is nowhere in the DOM until that control is
  activated (collapsed by default means genuinely absent, not merely
  visually hidden), and appears afterward labelled unmistakably as never
  having run;
* the reveal is rendered through the SAME safe display path
  (``sql-display.js``'s ``highlightSql``) the normal SQL box uses: a
  refused statement containing ``<img src=x onerror=alert(1)>`` renders as
  plain TEXT, both with and without a highlighting library present -- no
  ``<img>`` element is ever created;
* a turn with ``guard.rejected_sql: null`` (an older persisted turn) falls
  back to the pre-existing "not retained" message, with no «دیدن SQL»
  control at all;
* ``guard.rejected_sql_display`` (the server's laid-out form), when present,
  is what the reveal shows, ``rejected_sql`` is left as it was, and a null,
  empty or absent display form falls back to the client formatter over
  ``rejected_sql``;
* an ordinary allowed turn is entirely unaffected.
"""

from __future__ import annotations
from tests.web_ui import NODE_TIMEOUT_SECONDS

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_WEB_JS = _REPO_ROOT / "web" / "js"
_NUM_JS = _WEB_JS / "num.js"
_SQL_DISPLAY_JS = _WEB_JS / "sql-display.js"
_ICONS_JS = _WEB_JS / "icons.js"
_TURN_JS = _WEB_JS / "render" / "turn.js"
_PIPELINE_JS = _WEB_JS / "render" / "pipeline.js"
_ASSUMPTIONS_JS = _WEB_JS / "render" / "assumptions.js"
_TABLE_JS = _WEB_JS / "render" / "table.js"
_CHART_JS = _WEB_JS / "render" / "chart.js"
_EXPORT_JS = _WEB_JS / "export.js"
_LLM_STATUS_JS = _WEB_JS / "render" / "llm-status.js"
_FEEDBACK_JS = _WEB_JS / "render" / "feedback.js"
_HARNESS = Path(__file__).resolve().parent / "run_rejected_sql.mjs"

_NODE = shutil.which("node")

# Same rewrite set as test_web_ui_sql_highlight.py's -- see that module for
# why each one is asserted (`_subn_or_fail`) rather than a silent
# str.replace: a future reshape of any of these imports must fail loudly
# here, not stage a module Node cannot resolve.
_SQL_DISPLAY_IMPORT_IN_TURN = re.compile(
    r'^import \{ copySourceOfTruth, displaySqlForTurn, formatSqlForDisplay, highlightSql \} from "\.\./sql-display\.js";$',
    re.MULTILINE,
)
_ICONS_IMPORT_IN_ASSUMPTIONS = re.compile(
    r'^import \{ icon \} from "\.\./icons\.js";$', re.MULTILINE,
)
_ICONS_IMPORT_ALIASED = re.compile(
    r'^import \{ icon as svgIcon \} from "\.\./icons\.js";$', re.MULTILINE,
)
# turn.js draws the guard verdict's shield with the same icon helper, so the
# staged copy must resolve it too -- an unrewritten "../icons.js" points ABOVE
# the temp directory and Node refuses to load the module.
_ICONS_IMPORT_IN_TURN = _ICONS_IMPORT_IN_ASSUMPTIONS
_PIPELINE_IMPORT = re.compile(
    r'^import \{ renderPipeline, renderStageStrip \} from "\./pipeline\.js";$', re.MULTILINE
)
_ASSUMPTIONS_IMPORT_IN_TURN = re.compile(
    r'^import \{ renderBasis, renderAssumptions, renderClarifications \} from "\./assumptions\.js";$', re.MULTILINE,
)
_TABLE_IMPORT_IN_TURN = re.compile(r'^import \{ renderResult, renderWarnings \} from "\./table\.js";$', re.MULTILINE)
_LLM_STATUS_IMPORT = re.compile(
    r'^import \{ renderLlmStatus, answerWasTruncated, renderTruncationQualifier \} from "\./llm-status\.js";$',
    re.MULTILINE,
)
_FEEDBACK_IMPORT_IN_TURN = re.compile(
    r'^import \{ renderFeedbackControl \} from "\./feedback\.js";$', re.MULTILINE,
)
_CHART_IMPORT_IN_TABLE = re.compile(r'^import \{ renderChartAndTable \} from "\./chart\.js";$', re.MULTILINE)
_EXPORT_IMPORT_IN_TABLE = re.compile(r'^import \{ downloadResultAsCsv \} from "\.\./export\.js";$', re.MULTILINE)
_ASSUMPTIONS_IMPORT_IN_TABLE = re.compile(r'^import \{ SOURCE_LABELS \} from "\./assumptions\.js";$', re.MULTILINE)
_TABLE_IMPORT_IN_CHART = re.compile(
    r'^import \{ renderTableOnly, renderExportRow, fmtCell \} from "\./table\.js";$', re.MULTILINE,
)


def _rewrite_num_import(src: str) -> str:
    return src.replace('from "../num.js"', 'from "./num.mjs"').replace(
        'from "./num.js"', 'from "./num.mjs"'
    )


def _subn_or_fail(pattern: re.Pattern[str], replacement: str, text: str, what: str) -> str:
    fixed, n = pattern.subn(replacement, text)
    assert n == 1, (
        f"web/js source no longer matches the import this test expects ({what}) -- "
        "update the regex in test_web_ui_rejected_sql.py to match the real source "
        "instead of silently testing stale code."
    )
    return fixed


def _prepare_copies(tmp_path: Path) -> Path:
    """Copy turn.js and its full real render dependency chain into
    *tmp_path* as ESM (``.mjs``), import paths fixed up. Returns the path
    to the copied ``turn.mjs``. Mirrors
    ``test_web_ui_sql_highlight.py``'s ``_prepare_copies`` -- kept as its
    own copy (not a shared import) because that is this test directory's
    existing convention, one staging helper per harness."""
    turn_src = _TURN_JS.read_text(encoding="utf-8")
    pipeline_src = _PIPELINE_JS.read_text(encoding="utf-8")
    assumptions_src = _ASSUMPTIONS_JS.read_text(encoding="utf-8")
    table_src = _TABLE_JS.read_text(encoding="utf-8")
    chart_src = _CHART_JS.read_text(encoding="utf-8")
    export_src = _EXPORT_JS.read_text(encoding="utf-8")
    llm_status_src = _LLM_STATUS_JS.read_text(encoding="utf-8")
    feedback_src = _FEEDBACK_JS.read_text(encoding="utf-8")
    sql_display_src = _SQL_DISPLAY_JS.read_text(encoding="utf-8")
    icons_src = _ICONS_JS.read_text(encoding="utf-8")

    turn_src = _subn_or_fail(
        _SQL_DISPLAY_IMPORT_IN_TURN,
        'import { copySourceOfTruth, displaySqlForTurn, formatSqlForDisplay, highlightSql } from "./sql-display.mjs";',
        turn_src, "turn.js -> sql-display.js",
    )
    turn_src = _subn_or_fail(
        _ICONS_IMPORT_IN_TURN,
        'import { icon } from "./icons.mjs";',
        turn_src, "turn.js -> icons.js",
    )
    assumptions_src = _subn_or_fail(
        _ICONS_IMPORT_IN_ASSUMPTIONS,
        'import { icon } from "./icons.mjs";',
        assumptions_src, "assumptions.js -> icons.js",
    )
    table_src = _subn_or_fail(
        _ICONS_IMPORT_ALIASED,
        'import { icon as svgIcon } from "./icons.mjs";',
        table_src, "table.js -> icons.js",
    )
    llm_status_src = _subn_or_fail(
        _ICONS_IMPORT_ALIASED,
        'import { icon as svgIcon } from "./icons.mjs";',
        llm_status_src, "llm-status.js -> icons.js",
    )
    turn_src = _subn_or_fail(
        _PIPELINE_IMPORT,
        'import { renderPipeline, renderStageStrip } from "./pipeline.mjs";',
        turn_src, "turn.js -> pipeline.js",
    )
    turn_src = _subn_or_fail(
        _ASSUMPTIONS_IMPORT_IN_TURN,
        'import { renderBasis, renderAssumptions, renderClarifications } from "./assumptions.mjs";',
        turn_src, "turn.js -> assumptions.js",
    )
    turn_src = _subn_or_fail(_TABLE_IMPORT_IN_TURN, 'import { renderResult, renderWarnings } from "./table.mjs";', turn_src, "turn.js -> table.js")
    turn_src = _subn_or_fail(
        _LLM_STATUS_IMPORT,
        'import { renderLlmStatus, answerWasTruncated, renderTruncationQualifier } from "./llm-status.mjs";',
        turn_src, "turn.js -> llm-status.js",
    )
    turn_src = _subn_or_fail(
        _FEEDBACK_IMPORT_IN_TURN,
        'import { renderFeedbackControl } from "./feedback.mjs";',
        turn_src, "turn.js -> feedback.js",
    )
    table_src = _subn_or_fail(_CHART_IMPORT_IN_TABLE, 'import { renderChartAndTable } from "./chart.mjs";', table_src, "table.js -> chart.js")
    table_src = _subn_or_fail(_EXPORT_IMPORT_IN_TABLE, 'import { downloadResultAsCsv } from "./export.mjs";', table_src, "table.js -> export.js")
    table_src = _subn_or_fail(_ASSUMPTIONS_IMPORT_IN_TABLE, 'import { SOURCE_LABELS } from "./assumptions.mjs";', table_src, "table.js -> assumptions.js")
    chart_src = _subn_or_fail(_TABLE_IMPORT_IN_CHART, 'import { renderTableOnly, renderExportRow, fmtCell } from "./table.mjs";', chart_src, "chart.js -> table.js")

    turn_src = _rewrite_num_import(turn_src)
    assumptions_src = _rewrite_num_import(assumptions_src)
    table_src = _rewrite_num_import(table_src)
    chart_src = _rewrite_num_import(chart_src)
    export_src = _rewrite_num_import(export_src)
    llm_status_src = _rewrite_num_import(llm_status_src)
    feedback_src = _rewrite_num_import(feedback_src)
    sql_display_src = _rewrite_num_import(sql_display_src)

    (tmp_path / "turn.mjs").write_text(turn_src, encoding="utf-8")
    (tmp_path / "pipeline.mjs").write_text(pipeline_src, encoding="utf-8")
    (tmp_path / "assumptions.mjs").write_text(assumptions_src, encoding="utf-8")
    (tmp_path / "table.mjs").write_text(table_src, encoding="utf-8")
    (tmp_path / "chart.mjs").write_text(chart_src, encoding="utf-8")
    (tmp_path / "export.mjs").write_text(export_src, encoding="utf-8")
    (tmp_path / "llm-status.mjs").write_text(llm_status_src, encoding="utf-8")
    (tmp_path / "feedback.mjs").write_text(feedback_src, encoding="utf-8")
    (tmp_path / "sql-display.mjs").write_text(sql_display_src, encoding="utf-8")
    (tmp_path / "icons.mjs").write_text(icons_src, encoding="utf-8")
    (tmp_path / "num.mjs").write_text(_NUM_JS.read_text(encoding="utf-8"), encoding="utf-8")
    return tmp_path / "turn.mjs"


@pytest.mark.skipif(_NODE is None, reason="node is not on PATH -- cannot execute web/js/*.js under test")
def test_see_the_sql_reveal_is_collapsed_safe_and_falls_back_on_null() -> None:
    for p in (
        _TURN_JS, _SQL_DISPLAY_JS, _PIPELINE_JS, _ASSUMPTIONS_JS, _TABLE_JS, _CHART_JS, _EXPORT_JS,
        _LLM_STATUS_JS, _FEEDBACK_JS,
    ):
        assert p.exists(), f"expected {p} to exist"

    with tempfile.TemporaryDirectory() as tmp:
        turn_mjs = _prepare_copies(Path(tmp))
        result = subprocess.run(
            [_NODE, str(_HARNESS), str(turn_mjs)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=NODE_TIMEOUT_SECONDS,
        )

    assert result.returncode == 0, (
        f"See-the-SQL reveal check failed.\n"
        f"--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}"
    )
    assert "ALL_SCENARIOS_PASSED" in result.stdout, (
        f"harness did not report completion (partial run?).\n"
        f"--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}"
    )


if __name__ == "__main__":  # pragma: no cover
    sys.exit(pytest.main([__file__, "-v"]))
