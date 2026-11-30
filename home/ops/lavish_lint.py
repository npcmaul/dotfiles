#!/usr/bin/env python3
"""Deterministic static HTML contract linter for Layer 2 Lavish Editor artifacts.

Enforces Kun Chen's upstream `lavish-axi` design, input, revision, and Grilling-on-Lavish contracts
before serving an HTML artifact in the browser:
  - Starts with `<!doctype html>` (prevents quirks-mode table/theme inheritance bugs)
  - Zero root-prefixed (`/`) local asset paths (Lavish Express server resolves relative paths only)
  - In `--mode decision`: requires at least one `[data-lavish-question]` wrapper and at least one
    `window.lavish.queuePrompt(` control (optional `--require-elaborate` checks section triggers)
  - In `--mode grilling`: enforces the 3-zone Grilling-on-Lavish contract:
      * Explicit styling/design system (`<link rel="stylesheet">`, `<style>`, or Tailwind/DaisyUI CDN)
      * `<section id="grilling-frontier">` present AND positioned as the LAST `<section>` in document order
      * Inside `#grilling-frontier`: at least one `<form data-lavish-question="...">` with selectable option
        controls (`radio`, `checkbox`, or `<select>`) unless marked as terminal approval gate
        (`data-lavish-approval-gate`)
      * At least one `window.lavish.queuePrompt(` handler and per-section elaboration trigger
  - With `--revision`: requires `<script type="application/json" data-lavish-revisions>` containing
    1..6 valid revision records (`id`, `label`, `summary`) and at least one matching
    `data-lavish-revision="<id>"` element in the DOM

Exit codes:
  0 -> PASS (all contract assertions satisfied)
  2 -> FAIL (contract violation or unreadable artifact)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
from html.parser import HTMLParser
from typing import Any

MAX_REVISIONS = 6
ROOT_ASSET_ATTRS = ("src", "href")


class _LavishArtifactParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.question_ids: list[str] = []
        self.frontier_question_ids: list[str] = []
        self.frontier_option_controls: int = 0
        self.has_approval_gate: bool = False
        self.root_slash_assets: list[str] = []
        self.revision_block_ids: list[str] = []
        self.revision_scripts: list[str] = []
        self.section_ids: list[str] = []
        self.html_annotate_attr: str | None = None
        self.has_design_style: bool = False
        self.has_svg_diagram: bool = False
        self._in_revision_script: bool = False
        self._rev_buf: list[str] = []
        self._frontier_depth: int = 0
        self._tag_stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        self._tag_stack.append(tag_l)

        if tag_l == "html" and "data-lavish-annotate" in attr_map:
            self.html_annotate_attr = attr_map["data-lavish-annotate"].strip()

        if tag_l == "style" or (tag_l == "link" and "stylesheet" in attr_map.get("rel", "").lower()):
            self.has_design_style = True
        if tag_l == "script" and "tailwind" in attr_map.get("src", "").lower():
            self.has_design_style = True
        if tag_l == "svg":
            self.has_svg_diagram = True

        if tag_l == "section":
            sec_id = attr_map.get("id", "").strip()
            self.section_ids.append(sec_id)
            if sec_id == "grilling-frontier":
                self._frontier_depth = len(self._tag_stack)

        in_frontier = self._frontier_depth > 0
        if in_frontier and "data-lavish-approval-gate" in attr_map:
            self.has_approval_gate = True

        if "data-lavish-question" in attr_map:
            q_val = attr_map["data-lavish-question"].strip()
            self.question_ids.append(q_val)
            if in_frontier:
                self.frontier_question_ids.append(q_val)

        if in_frontier:
            if tag_l == "select":
                self.frontier_option_controls += 1
            elif tag_l == "input" and attr_map.get("type", "").strip().lower() in {"radio", "checkbox"}:
                self.frontier_option_controls += 1

        if "data-lavish-revision" in attr_map:
            rev_id = attr_map["data-lavish-revision"].strip()
            if rev_id:
                self.revision_block_ids.append(rev_id)

        for attr_name in ROOT_ASSET_ATTRS:
            val = attr_map.get(attr_name, "").strip()
            if not val:
                continue
            if val.startswith("/") and not val.startswith("//"):
                self.root_slash_assets.append(f'<{tag_l} {attr_name}="{val}">')

        if (
            tag_l == "script"
            and "data-lavish-revisions" in attr_map
            and attr_map.get("type", "").strip().lower() == "application/json"
        ):
            self._in_revision_script = True
            self._rev_buf = []

    def handle_data(self, data: str) -> None:
        if self._in_revision_script:
            self._rev_buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l == "script" and self._in_revision_script:
            self.revision_scripts.append("".join(self._rev_buf).strip())
            self._in_revision_script = False
            self._rev_buf = []
        if self._tag_stack and self._tag_stack[-1] == tag_l:
            if self._frontier_depth == len(self._tag_stack):
                self._frontier_depth = 0
            self._tag_stack.pop()
        elif tag_l == "section" and self._frontier_depth > 0:
            self._frontier_depth = 0


def lint_artifact(
    html_path: pathlib.Path,
    mode: str = "decision",
    require_revision: bool = False,
    require_elaborate: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []
    if not html_path.is_file():
        return {
            "passed": False,
            "file": str(html_path),
            "mode": mode,
            "errors": [f"Artifact file not found: {html_path}"],
        }

    text = html_path.read_text(encoding="utf-8", errors="ignore")
    has_doctype = bool(re.match(r"^\s*<!doctype\s+html\b", text, flags=re.IGNORECASE))
    if not has_doctype:
        errors.append("Missing leading `<!doctype html>` declaration (required to avoid quirks mode).")

    parser = _LavishArtifactParser()
    parser.feed(text)

    if parser.root_slash_assets:
        sample = ", ".join(parser.root_slash_assets[:5])
        errors.append(
            f"Found root-prefixed local asset path(s) ({len(parser.root_slash_assets)}): {sample}. "
            "Use relative paths from the HTML artifact directory."
        )

    queue_prompt_calls = len(re.findall(r"window\.lavish(?:\?)?\.queuePrompt\s*\(", text))
    has_elaborate_trigger = bool(
        re.search(r"tag\s*:\s*['\"]elaborate['\"]|queueKey\s*:\s*['\"]elab-", text)
    )
    frontier_is_last = bool(parser.section_ids) and parser.section_ids[-1] == "grilling-frontier"

    if mode in ("decision", "grilling"):
        if not parser.question_ids and not parser.has_approval_gate:
            errors.append(
                "Decision/grilling artifact missing `<form data-lavish-question=\"...\">` controls "
                "(open `lavish-axi playbook input` before writing HTML)."
            )
        elif any(not q for q in parser.question_ids):
            errors.append("Found empty `data-lavish-question` attribute; give each question a stable ID.")
        if queue_prompt_calls == 0:
            errors.append(
                "Decision/grilling artifact missing `window.lavish.queuePrompt(...)` submission handler "
                "(required so reviewer choices queue back to the agent)."
            )
        if (require_elaborate or mode == "grilling") and not has_elaborate_trigger:
            errors.append(
                "Artifact missing per-section elaboration trigger (`tag: 'elaborate'` or `queueKey: 'elab-...'`)."
            )

    if mode == "grilling":
        if not parser.has_design_style:
            errors.append(
                "Grilling artifact missing explicit styling/design system (DaisyUI/Tailwind CDN or `<style>`)."
            )
        if "grilling-frontier" not in parser.section_ids:
            errors.append("Grilling artifact missing bottom `<section id=\"grilling-frontier\">` choice zone.")
        elif not frontier_is_last:
            errors.append(
                f"`#grilling-frontier` must be the LAST `<section>` at the bottom of the page "
                f"(found trailing section `{parser.section_ids[-1]}`)."
            )
        if not parser.has_approval_gate:
            if not parser.frontier_question_ids:
                errors.append(
                    "`#grilling-frontier` has no `<form data-lavish-question=\"...\">` questions "
                    "(or set `data-lavish-approval-gate` when Frontier = 0)."
                )
            if parser.frontier_option_controls == 0:
                errors.append(
                    "`#grilling-frontier` must present selectable native options (`radio`, `checkbox`, or `select`)."
                )

    declared_rev_ids: list[str] = []
    if require_revision or parser.revision_scripts:
        if not parser.revision_scripts:
            errors.append(
                "Revision artifact missing `<script type=\"application/json\" data-lavish-revisions>` registry."
            )
        else:
            try:
                parsed_revs = json.loads(parser.revision_scripts[0])
                if not isinstance(parsed_revs, list) or not parsed_revs:
                    errors.append("`data-lavish-revisions` must be a non-empty JSON array.")
                elif len(parsed_revs) > MAX_REVISIONS:
                    errors.append(
                        f"`data-lavish-revisions` has {len(parsed_revs)} entries (upstream max is {MAX_REVISIONS})."
                    )
                else:
                    for idx, item in enumerate(parsed_revs):
                        if not isinstance(item, dict):
                            errors.append(f"Revision entry #{idx} must be a JSON object.")
                            continue
                        for req_key in ("id", "label", "summary"):
                            if not str(item.get(req_key, "")).strip():
                                errors.append(f"Revision entry #{idx} missing required field `{req_key}`.")
                        rid = str(item.get("id", "")).strip()
                        if rid:
                            declared_rev_ids.append(rid)
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid JSON inside `data-lavish-revisions`: {exc}")

        if require_revision:
            if not parser.revision_block_ids:
                errors.append("Revision artifact has no DOM blocks marked with `data-lavish-revision=\"<id>\"`.")
            elif declared_rev_ids and not (set(parser.revision_block_ids) & set(declared_rev_ids)):
                errors.append(
                    f"`data-lavish-revision` IDs ({sorted(set(parser.revision_block_ids))}) "
                    f"do not match declared registry IDs ({declared_rev_ids})."
                )

    return {
        "passed": len(errors) == 0,
        "file": str(html_path),
        "mode": mode,
        "checks": {
            "has_doctype": has_doctype,
            "has_design_style": parser.has_design_style,
            "has_svg_diagram": parser.has_svg_diagram,
            "root_slash_assets": len(parser.root_slash_assets),
            "question_count": len(parser.question_ids),
            "frontier_question_count": len(parser.frontier_question_ids),
            "frontier_option_controls": parser.frontier_option_controls,
            "frontier_is_last_section": frontier_is_last,
            "has_approval_gate": parser.has_approval_gate,
            "queue_prompt_calls": queue_prompt_calls,
            "has_elaborate_trigger": has_elaborate_trigger,
            "section_count": len(parser.section_ids),
            "html_annotate_attr": parser.html_annotate_attr,
            "declared_revisions": declared_rev_ids,
            "marked_revision_blocks": len(parser.revision_block_ids),
        },
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html_file", help="Path to Lavish HTML artifact")
    parser.add_argument(
        "--mode",
        choices=("decision", "grilling", "visual"),
        default="decision",
        help="Validation mode: `decision` requires input controls; `grilling` enforces bottom `#grilling-frontier` options; `visual` checks portable HTML hygiene",
    )
    parser.add_argument(
        "--revision",
        action="store_true",
        help="Require valid `data-lavish-revisions` registry and matching `data-lavish-revision` blocks (r2+)",
    )
    parser.add_argument(
        "--require-elaborate",
        action="store_true",
        help="In `decision` mode, also require at least one per-section elaboration trigger",
    )
    args = parser.parse_args(argv)

    result = lint_artifact(
        pathlib.Path(args.html_file),
        mode=args.mode,
        require_revision=args.revision,
        require_elaborate=args.require_elaborate,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
