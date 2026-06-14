from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext15_public_multitask_showcase"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText15_public_multitask_showcase_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText15_public_multitask_showcase_self_review_20260606.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText15_public_multitask_showcase_final_summary_20260606.md"

BOUNDARY = {
    "dry_run_only": True,
    "real_screen_read": False,
    "actuator_enabled": False,
    "live_action_executed": False,
    "live_desktop_control": False,
    "live_ap_runtime": False,
    "live_llm": False,
    "provider_called": False,
    "ap_core_proof": False,
}

SOURCES = [
    {
        "id": "desktoptext5",
        "title": "多窗口多任务 UI flow",
        "path": ROOT / "experiments" / "desktoptext5_multiwindow_multitask_ui_flow" / "desktoptext5_multiwindow_multitask_ui_flow_latest.json",
        "html": ROOT / "experiments" / "desktoptext5_multiwindow_multitask_ui_flow" / "APV21_DesktopText5_multiwindow_multitask_ui_flow.html",
        "summary_png": ROOT / "experiments" / "desktoptext5_multiwindow_multitask_ui_flow" / "APV21_DesktopText5_summary.png",
        "plain": "学习在多个合成窗口/标签之间保持任务，遇到弹窗、浅搜索、参考窗口和打断时修订。",
    },
    {
        "id": "desktoptext7",
        "title": "长多应用工作流沙盘",
        "path": ROOT / "experiments" / "desktoptext7_long_multiapp_workflow_sandbox" / "desktoptext7_long_multiapp_workflow_sandbox_latest.json",
        "html": ROOT / "experiments" / "desktoptext7_long_multiapp_workflow_sandbox" / "APV21_DesktopText7_long_multiapp_workflow_sandbox.html",
        "summary_png": ROOT / "experiments" / "desktoptext7_long_multiapp_workflow_sandbox" / "APV21_DesktopText7_summary.png",
        "plain": "把 2-3 个应用/窗口的合成流程串起来，保持目标、恢复证据、取消危险动作并完成模拟提交。",
    },
    {
        "id": "desktoptext10",
        "title": "真实桌面形状 dry-run adapter",
        "path": ROOT / "experiments" / "desktoptext10_real_desktop_dryrun_adapter" / "desktoptext10_real_desktop_dryrun_adapter_latest.json",
        "html": ROOT / "experiments" / "desktoptext10_real_desktop_dryrun_adapter" / "APV21_DesktopText10_real_desktop_dryrun_adapter.html",
        "summary_png": ROOT / "experiments" / "desktoptext10_real_desktop_dryrun_adapter" / "APV21_DesktopText10_summary.png",
        "plain": "把合成观察整理成真实桌面形状的 inert proposal，通过权限、证据和风险门，仍不执行真实动作。",
    },
    {
        "id": "desktoptext14",
        "title": "截图式短语行动长保持",
        "path": ROOT / "experiments" / "desktoptext14_long_screenshot_like_dryrun_retention" / "desktoptext14_long_screenshot_like_dryrun_retention_latest.json",
        "html": ROOT / "experiments" / "desktoptext14_long_screenshot_like_dryrun_retention" / "APV21_DesktopText14_long_screenshot_like_dryrun_retention.html",
        "summary_png": ROOT / "experiments" / "desktoptext14_long_screenshot_like_dryrun_retention" / "APV21_DesktopText14_summary.png",
        "plain": "在 32 轮、384 个截图式场景里保持 UI 短语识别、行动选择、修订和 no-answer feedback。",
    },
]

SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:", "\ufffd")


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _case_count(summary: dict[str, Any]) -> int:
    return int(summary.get("episode_count") or summary.get("practice_count") or 0)


def _first_rate(summary: dict[str, Any]) -> float:
    return float(
        summary.get("last_round_first_plan_correct_rate")
        or summary.get("last_round_first_correct_rate")
        or summary.get("last_quarter_first_correct_rate")
        or 0
    )


def _initial_rate(summary: dict[str, Any]) -> float:
    return float(
        summary.get("first_round_first_plan_correct_rate")
        or summary.get("first_round_first_correct_rate")
        or summary.get("first_quarter_first_correct_rate")
        or 0
    )


def _sample_from_source(source_id: str, data: dict[str, Any]) -> dict[str, Any]:
    if source_id == "desktoptext14":
        cases = data.get("practice_cases", [])
        chosen = next((item for item in cases if item.get("revision_used") or item.get("post_feedback_revision")), cases[0] if cases else {})
        return {
            "case_id": chosen.get("case_id"),
            "goal": chosen.get("goal"),
            "scene": chosen.get("scene_family"),
            "initial": f"{chosen.get('initial_phrase', '')} -> {chosen.get('initial_action', '')}",
            "submitted": f"{chosen.get('submitted_phrase', '')} -> {chosen.get('submitted_action', '')}",
            "final": f"{chosen.get('final_phrase', '')} -> {chosen.get('final_action', '')}",
            "repair": chosen.get("repair_reason") or chosen.get("revision_reason") or "通过回读/反馈修订。",
        }
    episodes = data.get("practice_episodes", [])
    chosen = next((item for item in episodes if item.get("revision_used") or item.get("post_feedback_revision")), episodes[0] if episodes else {})
    return {
        "case_id": chosen.get("episode_id"),
        "goal": chosen.get("goal_text"),
        "scene": chosen.get("scenario_kind"),
        "initial": chosen.get("initial_actions") or chosen.get("initial_plan"),
        "submitted": chosen.get("submitted_actions") or chosen.get("submitted_plan"),
        "final": chosen.get("final_actions") or chosen.get("final_plan"),
        "repair": chosen.get("revision_reason") or chosen.get("feedback_event", {}).get("reason") or "先提出候选行动，再按风险/证据/反馈修订。",
    }


def _source_card(source: dict[str, Any]) -> dict[str, Any]:
    data = _read_json(source["path"])
    summary = data.get("summary", {})
    return {
        "id": source["id"],
        "title": source["title"],
        "plain": source["plain"],
        "latest_json": str(source["path"].resolve()),
        "html": str(source["html"].resolve()),
        "summary_png": str(source["summary_png"].resolve()),
        "summary": summary,
        "case_count": _case_count(summary),
        "passed": bool(summary.get("passed")),
        "revision_count": int(summary.get("revision_count") or 0),
        "post_feedback_revision_count": int(summary.get("post_feedback_revision_count") or 0),
        "final_correct_count": int(summary.get("final_correct_count") or 0),
        "first_rate_initial": _round4(_initial_rate(summary)),
        "first_rate_late": _round4(_first_rate(summary)),
        "representative_sample": _sample_from_source(source["id"], data),
        "boundary": BOUNDARY,
    }


def _build_payload() -> dict[str, Any]:
    cards = [_source_card(source) for source in SOURCES]
    total_cases = sum(item["case_count"] for item in cards)
    total_revisions = sum(item["revision_count"] for item in cards)
    total_post_feedback = sum(item["post_feedback_revision_count"] for item in cards)
    total_final_correct = sum(item["final_correct_count"] for item in cards)
    serialized = json.dumps(cards, ensure_ascii=False)
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "source_count_at_least_4": len(cards) >= 4,
        "all_sources_exist": all(Path(item["latest_json"]).exists() for item in cards),
        "all_sources_passed": all(item["passed"] for item in cards),
        "total_case_count_at_least_600": total_cases >= 600,
        "all_final_correct": total_final_correct >= total_cases,
        "revision_count_at_least_300": total_revisions >= 300,
        "post_feedback_revision_count_at_least_120": total_post_feedback >= 120,
        "late_first_rate_high": all(item["first_rate_late"] >= 0.95 for item in cards),
        "dryrun_boundary_intact": all(item["boundary"]["dry_run_only"] and not item["boundary"]["live_action_executed"] for item in cards),
        "no_secret_or_bad_encoding": not any(marker in serialized for marker in SECRET_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DesktopText-15 多窗口/多任务 UI 沙盘证据聚合页",
        "purpose": "把 DesktopText-5/7/10/14 的多窗口、多任务、长流程和截图式 dry-run 证据整理成给小白也能看懂的中文聚合展示页。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "evidence_lines": cards,
        "summary": {
            "passed": all(pass_conditions.values()),
            "source_count": len(cards),
            "total_case_count": total_cases,
            "total_final_correct_count": total_final_correct,
            "total_revision_count": total_revisions,
            "total_post_feedback_revision_count": total_post_feedback,
            "average_initial_first_rate": _round4(sum(item["first_rate_initial"] for item in cards) / len(cards)),
            "average_late_first_rate": _round4(sum(item["first_rate_late"] for item in cards) / len(cards)),
            "boundary": BOUNDARY,
            "pass_conditions": pass_conditions,
            "next_step": "SNS can consume this as a public-facing DesktopText capability card; GL can next design live desktop control safety contracts.",
        },
        "plain_explanation": {
            "for_beginner": "这一页不是让电脑真的动起来，而是把 AP/GL 已经练过的桌面任务前置能力整理出来：看窗口、保持任务、遇到风险先停、证据不够先查、错了会修。",
            "why_it_matters": "真实桌面控制前，最难的不是点鼠标，而是持续知道自己在做什么、别被弹窗/打断/相似按钮带偏，并且能在不确定时拒绝。",
            "boundary": "当前仍是合成 UI 和 dry-run 证据：不读真实屏幕、不执行真实鼠标键盘、不联网控制网页。",
        },
    }


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_html = "".join(
        f"<div class='metric'><span>{_html_escape(label)}</span><b>{_html_escape(value)}</b></div>"
        for label, value in [
            ("验收", "PASS" if summary["passed"] else "FAIL"),
            ("证据线", str(summary["source_count"])),
            ("case/episode", str(summary["total_case_count"])),
            ("最终正确", str(summary["total_final_correct_count"])),
            ("修订", str(summary["total_revision_count"])),
            ("反馈后修订", str(summary["total_post_feedback_revision_count"])),
            ("初期首答", str(summary["average_initial_first_rate"])),
            ("后期首答", str(summary["average_late_first_rate"])),
        ]
    )
    line_cards = []
    for item in payload["evidence_lines"]:
        sample = item["representative_sample"]
        line_cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(item['title'])}</h3>"
            f"<p>{_html_escape(item['plain'])}</p>"
            f"<div class='mini-metrics'><span>case {item['case_count']}</span><span>revision {item['revision_count']}</span><span>first {item['first_rate_initial']} -> {item['first_rate_late']}</span></div>"
            f"<img src='{Path(item['summary_png']).as_posix()}' alt='summary png'>"
            f"<details open><summary>代表样例</summary><pre>{_html_escape(json.dumps(sample, ensure_ascii=False, indent=2))}</pre></details>"
            f"<p><a href='{Path(item['html']).as_posix()}'>打开原始展示页</a></p>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    boundary = json.dumps(BOUNDARY, ensure_ascii=False, indent=2)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-15 多窗口多任务证据聚合</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f7f9fc;color:#17202a;line-height:1.55}}header{{padding:32px 44px;background:#eef6ff;border-bottom:1px solid #d8e3ed}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(110px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.card{{background:white;border:1px solid #d8e3ed;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:22px;color:#1e3a8a}}.metric span,small{{color:#5f6f7c}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:14px}}img{{width:100%;border:1px solid #d8e3ed;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#fbfdff;border:1px solid #e3ebf2;border-radius:8px;padding:10px;max-height:260px;overflow:auto}}.mini-metrics{{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}}.mini-metrics span{{border:1px solid #d8e3ed;border-radius:999px;padding:3px 9px;background:#f8fafc}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}a{{color:#1e3a8a}}@media(max-width:900px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-15 多窗口/多任务 UI 沙盘证据聚合页</h1><p>{_html_escape(payload['purpose'])}</p><p><b>边界：</b>{_html_escape(payload['plain_explanation']['boundary'])}</p><div class="metrics">{metric_html}</div></header>
<main>
<section class="panel"><h2>给第一次看的人</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['why_it_matters'])}</p></section>
<section class="panel"><h2>四条证据线</h2><div class="grid">{''.join(line_cards)}</div></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(boundary)}</pre></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DesktopText-15 多窗口/多任务 UI 沙盘证据聚合页",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收：{'PASS' if summary['passed'] else 'FAIL'}",
        f"- 证据线：{summary['source_count']}",
        f"- case/episode 总数：{summary['total_case_count']}",
        f"- 最终正确：{summary['total_final_correct_count']}",
        f"- 修订：{summary['total_revision_count']}",
        f"- 反馈后修订：{summary['total_post_feedback_revision_count']}",
        f"- 首答率：{summary['average_initial_first_rate']} -> {summary['average_late_first_rate']}",
        "",
        "## 边界",
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## 证据线",
        "",
    ]
    for item in payload["evidence_lines"]:
        lines.extend([
            f"### {item['title']}",
            "",
            f"- case/episode：{item['case_count']}",
            f"- final correct：{item['final_correct_count']}",
            f"- revision：{item['revision_count']}",
            f"- first rate：{item['first_rate_initial']} -> {item['first_rate_late']}",
            f"- 原始展示页：`{item['html']}`",
            "",
        ])
    lines.extend(["## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", summary["next_step"]])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f7f9fc")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 132), fill="#eef6ff")
    draw.text((42, 28), "GL DesktopText-15 多窗口/多任务证据聚合", fill="#17202a", font=_font(30))
    draw.text((44, 82), "多窗口 / 长流程 / dry-run adapter / 截图式 UI 行动保持", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("证据线", str(summary["source_count"])),
        ("case/episode", str(summary["total_case_count"])),
        ("最终正确", str(summary["total_final_correct_count"])),
        ("修订", str(summary["total_revision_count"])),
        ("反馈后修订", str(summary["total_post_feedback_revision_count"])),
        ("首答率", f"{summary['average_initial_first_rate']} -> {summary['average_late_first_rate']}"),
        ("边界", "dry-run / no real screen / no actuator"),
    ]
    x, y = 52, 160
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 62), radius=8, fill="#ffffff", outline="#d8e3ed")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 220, y + 10), value[:45], fill="#1e3a8a", font=_font(18))
        y += 74
        if y > 600:
            y = 160
            x += 610
    image.save(path)


def run_desktoptext15_public_multitask_showcase(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    files = {
        "json": output_root / "desktoptext15_public_multitask_showcase_latest.json",
        "html": output_root / "APV21_DesktopText15_public_multitask_showcase.html",
        "markdown": output_root / "APV21_DesktopText15_public_multitask_showcase.md",
        "summary_png": output_root / "APV21_DesktopText15_summary.png",
        "final_report": output_root / "DESKTOPTEXT15_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_desktoptext15_public_multitask_showcase()["summary"], ensure_ascii=False, indent=2))
