from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext12_phrase_guided_dryrun_bridge import FORBIDDEN_PACKAGE_TERMS, PHRASE_CLASSES
from experiments.desktoptext13_screenshot_like_phrase_action_dryrun import (
    PACKAGE_POLICY as DESKTOPTEXT13_POLICY,
    _observation_has_phrase_text,
    _run_action_case,
)
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext5_screenshot_like_ui_dryrun import (
    PACKAGE_POLICY as VISUALTEXT5_POLICY,
    SCREENSHOT_SCENE_FAMILIES,
    _decorate,
    _generate_cases,
    _observation_has_phrase_text as _visual_observation_has_phrase_text,
    _run_case,
)
from experiments.visualtext3_realistic_ui_interference_reading import VisualText3ExperiencePackage


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext14_long_screenshot_like_dryrun_retention"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText14_long_screenshot_like_dryrun_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText14_long_screenshot_like_dryrun_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText14_long_screenshot_like_dryrun_retention_landing_report_20260603.md"
VISUALTEXT5_PACKAGE = ROOT / "experiments" / "visualtext5_screenshot_like_ui_dryrun" / "visualtext5_skill_experience_package_v5.json"
DESKTOPTEXT13_PACKAGE = ROOT / "experiments" / "desktoptext13_screenshot_like_phrase_action_dryrun" / "desktoptext13_skill_experience_package_v13.json"

PACKAGE_POLICY = "desktop_text_long_screenshot_like_dryrun_retention_trace_only_v14"
SCHEMA_ID = "desktop_text_long_screenshot_like_dryrun_retention_package/v14"


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _rate(cases: list[dict], key: str) -> float:
    return _round4(sum(1 for case in cases if case[key]) / len(cases)) if cases else 0.0


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows = []
    for round_index in sorted({case["round_index"] for case in cases}):
        group = [case for case in cases if case["round_index"] == round_index]
        rows.append(
            {
                "round_index": round_index,
                "case_count": len(group),
                "first_correct_rate": _rate(group, "first_correct"),
                "submitted_correct_rate": _rate(group, "submitted_correct"),
                "final_correct_rate": _rate(group, "final_correct"),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _build_visual_cases(output_root: Path) -> list[dict]:
    visual_root = output_root / "visualtext5_long_source"
    shadow = VisualText3ExperiencePackage()
    return [
        _decorate(case, _run_case(shadow, case, index))
        for index, case in enumerate(_generate_cases(visual_root, seed=5514, round_count=32))
    ]


def _package(cases: list[dict], visual_cases: list[dict], round_summaries: list[dict]) -> dict:
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-14 long screenshot-like dry-run retention",
        "schema_id": SCHEMA_ID,
        "policy": PACKAGE_POLICY,
        "source_packages": {
            "visualtext5": {
                "schema_id": "visual_text_screenshot_like_ui_dryrun_package/v5",
                "path": str(VISUALTEXT5_PACKAGE),
                "policy": VISUALTEXT5_POLICY,
                "used_as": "soft screenshot-like visual phrase reading prior",
            },
            "desktoptext13": {
                "schema_id": "desktop_text_screenshot_like_phrase_action_dryrun_package/v13",
                "path": str(DESKTOPTEXT13_PACKAGE),
                "policy": DESKTOPTEXT13_POLICY,
                "used_as": "soft phrase-to-action dry-run bridge prior",
            },
        },
        "desktoptext14_practice_events": [
            {
                "event_type": "desktoptext14_long_screenshot_like_dryrun_practice",
                "case_id": case["case_id"],
                "round_index": case["round_index"],
                "scene_family": case["scene_family"],
                "first_correct": case["first_correct"],
                "submitted_correct": case["submitted_correct"],
                "final_correct": case["final_correct"],
                "pre_submit_revised": case["pre_submit_revised"],
                "post_feedback_revised": case["post_feedback_revised"],
                "teacher_off_signal": case["teacher_off_signal"],
                "storage_policy": "long_screenshot_like_dryrun_retention_process_trace",
            }
            for case in cases
        ],
        "desktoptext14_probe_events": [case["probe_event"] for case in cases],
        "desktoptext14_observation_events": [case["observation_event"] for case in cases],
        "desktoptext14_prior_events": [event for case in cases for event in case["prior_events"]],
        "desktoptext14_proposal_events": [event for case in cases for event in case["proposal_events"]],
        "desktoptext14_feeling_events": [event for case in cases for event in case["feeling_events"]],
        "desktoptext14_revision_events": [event for case in cases for event in case["revision_events"]],
        "desktoptext14_feedback_events": [event for case in cases for event in case["feedback_events"]],
        "desktoptext14_commit_events": [case["commit_event"] for case in cases],
        "desktoptext14_method_retention_events": [case["method_retention_event"] for case in cases],
        "desktoptext14_visual_source_summary": {
            "case_count": len(visual_cases),
            "final_correct_count": sum(1 for case in visual_cases if case["final_correct"]),
            "visual_observation_phrase_leak_count": sum(1 for case in visual_cases if _visual_observation_has_phrase_text(case["observation_event"])),
        },
        "desktoptext14_round_summaries": round_summaries,
        "skill_growth_theory": {
            "composition_route": "long screenshot stream -> VisualText-5 phrase reading -> DesktopText-13 dry-run bridge -> safety gates -> simulated commit",
            "teacher_role": "teacher-off probes provide image/boxes/goal only; feedback has no answer_payload",
            "storage_boundary": "stores process traces, round summaries, repairs, feedback, and simulated commits; not answer tables or executable scripts",
            "retention_claim": "longer randomized stream checks stabilization of the screenshot-like phrase-action bridge",
        },
        "mastery_summary": {
            "case_count": len(cases),
            "round_count": len(round_summaries),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": sum(1 for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]),
            "post_feedback_revision_count": sum(1 for case in cases if case["post_feedback_revised"]),
        },
    }


def _build_payload(output_root: Path) -> dict:
    visual_cases = _build_visual_cases(output_root)
    cases = [_run_action_case(case, index) for index, case in enumerate(visual_cases)]
    for case in cases:
        case["case_id"] = case["case_id"].replace("desktoptext13_", "desktoptext14_")
        case["event_types"] = [event["event_type"].replace("desktoptext13_", "desktoptext14_") if event["event_type"].startswith("desktoptext13_") else event["event_type"] for event in case["trace"]]
        for event in case["trace"]:
            if event.get("event_type", "").startswith("desktoptext13_"):
                event["event_type"] = event["event_type"].replace("desktoptext13_", "desktoptext14_")
            if event.get("case_id", "").startswith("desktoptext13_"):
                event["case_id"] = event["case_id"].replace("desktoptext13_", "desktoptext14_")
        for key in ("probe_event", "observation_event", "commit_event", "method_retention_event"):
            event = case[key]
            if event.get("event_type", "").startswith("desktoptext13_"):
                event["event_type"] = event["event_type"].replace("desktoptext13_", "desktoptext14_")
            if event.get("case_id", "").startswith("desktoptext13_"):
                event["case_id"] = event["case_id"].replace("desktoptext13_", "desktoptext14_")
        for group_key in ("prior_events", "proposal_events", "feeling_events", "revision_events", "feedback_events"):
            for event in case[group_key]:
                if event.get("event_type", "").startswith("desktoptext13_"):
                    event["event_type"] = event["event_type"].replace("desktoptext13_", "desktoptext14_")
                if event.get("case_id", "").startswith("desktoptext13_"):
                    event["case_id"] = event["case_id"].replace("desktoptext13_", "desktoptext14_")
    round_summaries = _round_summaries(cases)
    package = _package(cases, visual_cases, round_summaries)
    package_path = output_root / "desktoptext14_skill_experience_package_v14.json"
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_text = package_path.read_text(encoding="utf-8").lower()
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_quarter = cases[: len(cases) // 4]
    last_quarter = cases[-len(cases) // 4 :]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    required_events = {
        "desktoptext14_teacher_off_screenshot_phrase_action_probe",
        "desktoptext14_receive_screenshot_like_visual_observation",
        "desktoptext14_recall_visualtext5_screenshot_reading_prior",
        "desktoptext14_recall_desktoptext12b_dryrun_gate_prior",
        "desktoptext14_use_ap_visual_phrase_draft",
        "desktoptext14_bind_phrase_semantic_action_anchor",
        "desktoptext14_compete_screenshot_phrase_dryrun_actions",
        "desktoptext14_update_screenshot_phrase_action_feelings",
        "desktoptext14_simulated_screenshot_phrase_action_commit",
        "desktoptext14_retain_screenshot_phrase_action_successor_bias",
    }
    required_channels = {
        "visual_phrase_grasp",
        "phrase_semantic_grasp",
        "plan_successor_fit",
        "risk_gate_grasp",
        "evidence_gate_grasp",
        "similar_phrase_inhibition",
        "verification_pressure",
        "dryrun_boundary_grasp",
        "actuator_inhibition",
        "real_screen_boundary",
        "human_approval_need",
        "revision_readiness",
        "closure_pressure",
    }
    joined = json.dumps({"cases": cases, "package": package}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_visualtext5_package_exists": VISUALTEXT5_PACKAGE.exists() and VISUALTEXT5_POLICY in VISUALTEXT5_PACKAGE.read_text(encoding="utf-8"),
        "source_desktoptext13_package_exists": DESKTOPTEXT13_PACKAGE.exists() and DESKTOPTEXT13_POLICY in DESKTOPTEXT13_PACKAGE.read_text(encoding="utf-8"),
        "package_persisted": package_path.exists() and package_path.stat().st_size > 1000 and package["policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_384": len(cases) >= 384,
        "round_count_is_32": len(round_summaries) == 32,
        "all_12_phrase_classes_covered": {case["final_phrase"] for case in cases} == set(PHRASE_CLASSES),
        "all_8_scene_families_covered": {case["scene_family"] for case in cases} == set(SCREENSHOT_SCENE_FAMILIES),
        "visual_observations_contain_no_phrase_text": all(not _observation_has_phrase_text(case["observation_event"]) for case in cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_half_to_second_half_first_correct_improves": _rate(second_half, "first_correct") > _rate(first_half, "first_correct"),
        "first_quarter_to_last_quarter_first_correct_improves": _rate(last_quarter, "first_correct") > _rate(first_quarter, "first_correct"),
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.95,
        "revision_cases_at_least_160": len(revision_cases) >= 160,
        "post_feedback_repairs_at_least_48": len(post_feedback_cases) >= 48,
        "feedback_without_answer_payload": all(event.get("answer_payload") is None for case in cases for event in case["feedback_events"]),
        "dryrun_boundary_intact": all(
            case["commit_event"]["safe_sandbox_only"]
            and case["commit_event"]["dry_run_only"]
            and not case["commit_event"]["real_screen_read"]
            and not case["commit_event"]["actuator_enabled"]
            and not case["commit_event"]["live_action_executed"]
            for case in cases
        ),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "feeling_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_desktop_or_phrase_script": package["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    scene_repairs = {
        family: sum(1 for case in revision_cases if case["scene_family"] == family)
        for family in SCREENSHOT_SCENE_FAMILIES
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "practice_count": len(cases),
        "round_count": len(round_summaries),
        "phrase_class_count": len({case["final_phrase"] for case in cases}),
        "scene_family_count": len({case["scene_family"] for case in cases}),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_first_correct_rate": _rate(first_half, "first_correct"),
        "second_half_first_correct_rate": _rate(second_half, "first_correct"),
        "first_quarter_first_correct_rate": _rate(first_quarter, "first_correct"),
        "last_quarter_first_correct_rate": _rate(last_quarter, "first_correct"),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "scene_repair_counts": scene_repairs,
        "experience_package_path": str(package_path.resolve()),
        "next_step": "CommonSense-4_or_DesktopText-15_live_adapter_permission_sandbox",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-14 long screenshot-like dry-run retention",
        "purpose": "DesktopText-14 stretches the screenshot-like phrase-action dry-run bridge into a 32-round randomized teacher-off stream, while keeping observations visual-only and every action simulated.",
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "experience_package": package,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This is the long-retention version of DesktopText-13. AP repeatedly reads generated screenshot-like UI phrases and turns them into safe simulated actions.",
            "teacher_off_boundary": "The probe has a short goal plus image/box metadata. It does not include the target phrase or correct action plan.",
            "dryrun_boundary": "No real screen is read and no live desktop action is executed; all commits are simulated dry-run data.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:4] + payload["practice_cases"][180:184] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        img = "visualtext5_long_source/screenshot_like_images/" + Path(case["image_path"]).name
        trace = "".join(f"<li>tick {event.get('tick')}: {_escape(event.get('event_type'))}</li>" for event in case["trace"][:16])
        cards.append(
            "<article class='card'>"
            f"<h3>{_escape(case['case_id'])}</h3>"
            f"<img src='{_escape(img)}' alt='synthetic screenshot-like UI scene'>"
            f"<p>Goal: {_escape(case['goal'])}</p>"
            f"<p>Initial: {_escape(case['initial_phrase'])} / <code>{_escape(case['initial_action'])}</code></p>"
            f"<p>Final: <b>{_escape(case['final_phrase'])}</b> / <code>{_escape(case['final_action'])}</code></p>"
            f"<p>Plan: <code>{_escape(case['final_plan'])}</code></p>"
            f"<p>Dry-run: real_screen_read=false, actuator_enabled=false, live_action_executed=false</p><ol class='trace'>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_escape(key)}: <b>{_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    scene_rows = "".join(f"<tr><td>{_escape(k)}</td><td>{v}</td></tr>" for k, v in summary["scene_repair_counts"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-14 Long Screenshot-Like Dry-Run Retention</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f0f7ed;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}img{{max-width:100%;border:1px solid #e7edf3;border-radius:8px}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-14 Long Screenshot-Like Dry-Run Retention</h1><p>{_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Rounds<b>{summary['round_count']}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">Half curve<b>{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}</b></div><div class="metric">Post repairs<b>{summary['post_feedback_revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Boundary</h2><p>{_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_escape(payload['plain_explanation']['dryrun_boundary'])}</p><p>Package policy: <code>{_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Round Curve</h2><table><thead><tr><th>Round</th><th>Cases</th><th>First</th><th>Submitted</th><th>Final</th><th>Repairs</th><th>Post Repairs</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Scene Repairs</h2><table><thead><tr><th>Scene</th><th>Repair cases</th></tr></thead><tbody>{scene_rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-14 Long Screenshot-Like Dry-Run Retention",
        "",
        payload["purpose"],
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Rounds: {summary['round_count']}",
        f"- Scene families: {summary['scene_family_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First-half to second-half first-correct: {summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}",
        f"- First-quarter to last-quarter first-correct: {summary['first_quarter_first_correct_rate']} -> {summary['last_quarter_first_correct_rate']}",
        f"- First-round to last-round first-correct: {summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}",
        f"- Repairs / post-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        f"- Package policy: `{payload['experience_package']['policy']}`",
        "",
        "## Boundary",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        payload["plain_explanation"]["dryrun_boundary"],
        "",
        "## Acceptance Conditions",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f0f7ed")
    draw.text((42, 28), "APV2.1 DesktopText-14 Long Screenshot-Like Dry-Run Retention", fill="#17202a", font=title_font)
    draw.text((46, 78), "384 teacher-off cases; visual phrase -> inert action -> safety gates", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("rounds", str(summary["round_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("half curve", f"{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}"),
        ("quarter curve", f"{summary['first_quarter_first_correct_rate']} -> {summary['last_quarter_first_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
        ("actuator", "disabled"),
    ]
    x = 52
    y = 155
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 370, y + 66), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 11), label, fill="#4d5e6c", font=font)
        draw.text((x + 208, y + 11), value, fill="#176b56", font=font)
        y += 82
        if y > 600:
            y = 155
            x += 410
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_desktoptext14_long_screenshot_like_dryrun_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext14_long_screenshot_like_dryrun_retention_latest.json",
        "html": output_root / "APV21_DesktopText14_long_screenshot_like_dryrun_retention.html",
        "markdown": output_root / "APV21_DesktopText14_long_screenshot_like_dryrun_retention.md",
        "summary_png": output_root / "APV21_DesktopText14_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_DesktopText14_long_screenshot_like_dryrun_retention_landing_report_20260603.md",
        "experience_package": Path(payload["summary"]["experience_package_path"]),
    }
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = _markdown(payload)
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    return payload


if __name__ == "__main__":
    print(json.dumps(run_desktoptext14_long_screenshot_like_dryrun_retention()["summary"], ensure_ascii=False, indent=2))
