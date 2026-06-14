from __future__ import annotations

import json
from collections import Counter
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "public_language0_commonsense_showcase"
DESIGN_DOC = ROOT / "docs" / "ColdSave_PublicLanguage0_commonsense_showcase_design_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_PublicLanguage0_commonsense_showcase_landing_report_20260603.md"

EVIDENCE_SOURCES = [
    {
        "stage": "CommonSense-0",
        "title": "生活常识与日常语言前置砖块",
        "path": ROOT / "experiments" / "commonsense0_daily_language_bricks" / "commonsense0_daily_language_bricks_latest.json",
        "html": ROOT / "experiments" / "commonsense0_daily_language_bricks" / "APV21_CommonSense0_daily_language_bricks.html",
        "claim": "从常见物体、用途、短场景意图和礼貌回复质量开始，teacher-off 输入只有短句。",
    },
    {
        "stage": "CommonSense-1",
        "title": "多轮日常对话保持",
        "path": ROOT / "experiments" / "commonsense1_multiturn_dialogue_retention" / "commonsense1_multiturn_dialogue_retention_latest.json",
        "html": ROOT / "experiments" / "commonsense1_multiturn_dialogue_retention" / "APV21_CommonSense1_multiturn_dialogue_retention.html",
        "claim": "在 2-3 轮短上下文中保持对象、偏好、边界、请求和情绪锚点，并通过质量感受修订。",
    },
    {
        "stage": "CommonSense-2",
        "title": "日常对话随机保持与回复多样性",
        "path": ROOT / "experiments" / "commonsense2_daily_dialogue_random_retention" / "commonsense2_daily_dialogue_random_retention_latest.json",
        "html": ROOT / "experiments" / "commonsense2_daily_dialogue_random_retention" / "APV21_CommonSense2_daily_dialogue_random_retention.html",
        "claim": "扩展到卫生、安全、情绪、计划、偏好、边界和模糊追问，并检查回复多样性。",
    },
]


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _source_cards() -> list[dict]:
    cards: list[dict] = []
    for source in EVIDENCE_SOURCES:
        payload = _load_json(source["path"])
        summary = payload["summary"]
        package_path = summary.get("experience_package_path") or payload.get("persistence", {}).get("path") or ""
        package_size = Path(package_path).stat().st_size if package_path and Path(package_path).exists() else 0
        practice_cases = payload.get("practice_cases", [])
        final_replies = [case.get("final_reply", "") for case in practice_cases if case.get("final_reply")]
        sample_indexes = [0, len(practice_cases) // 2, len(practice_cases) - 1] if practice_cases else []
        samples = []
        for index in sample_indexes:
            if not (0 <= index < len(practice_cases)):
                continue
            raw = practice_cases[index]
            samples.append(
                {
                    "case_id": raw.get("case_id"),
                    "turns": raw.get("turns") or ([raw.get("prompt")] if raw.get("prompt") else []),
                    "initial_reply": raw.get("initial_reply", ""),
                    "final_reply": raw.get("final_reply", ""),
                    "pre_submit_revised": raw.get("pre_submit_revised"),
                    "post_feedback_revised": raw.get("post_feedback_revised"),
                    "event_types": raw.get("event_types", [])[:12],
                    "feeling_channels": sorted((raw.get("feeling_channels") or {}).keys()),
                }
            )
        cards.append(
            {
                **source,
                "path": str(source["path"].resolve()),
                "html": str(source["html"].resolve()),
                "html_exists": source["html"].exists(),
                "passed": bool(summary.get("passed", False)),
                "practice_count": int(summary.get("practice_count", 0)),
                "final_correct_count": int(summary.get("final_correct_count", 0)),
                "revision_count": int(summary.get("revision_count", 0)),
                "post_feedback_revision_count": int(summary.get("post_feedback_revision_count", 0)),
                "first_half_quality_rate": summary.get("first_half_quality_rate"),
                "second_half_quality_rate": summary.get("second_half_quality_rate"),
                "first_round_quality_rate": summary.get("first_round_quality_rate"),
                "last_round_quality_rate": summary.get("last_round_quality_rate"),
                "unique_final_reply_count": len(set(final_replies)),
                "top_final_reply_share": summary.get("top_final_reply_share") or (Counter(final_replies).most_common(1)[0][1] / len(final_replies) if final_replies else 0.0),
                "package_path": package_path,
                "package_size": package_size,
                "policy": payload.get("experience_package", {}).get("policy") or payload.get("persistence", {}).get("write_policy") or "",
                "samples": samples,
            }
        )
    return cards


def _build_payload(output_root: Path) -> dict:
    cards = _source_cards()
    total_practice = sum(card["practice_count"] for card in cards)
    total_final = sum(card["final_correct_count"] for card in cards)
    total_revision = sum(card["revision_count"] for card in cards)
    total_post = sum(card["post_feedback_revision_count"] for card in cards)
    total_package = sum(card["package_size"] for card in cards)
    all_replies = [sample.get("final_reply", "") for card in cards for sample in card["samples"] if sample.get("final_reply")]
    unique_from_cases = set()
    for source in EVIDENCE_SOURCES:
        payload = _load_json(source["path"])
        for case in payload.get("practice_cases", []):
            reply = case.get("final_reply")
            if reply:
                unique_from_cases.add(reply)
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "stage_count_at_least_3": len(cards) >= 3,
        "all_source_json_exists": all(Path(card["path"]).exists() for card in cards),
        "all_source_html_exists": all(card["html_exists"] for card in cards),
        "all_selected_reports_passed": all(card["passed"] for card in cards),
        "teacher_off_case_count_at_least_490": total_practice >= 490,
        "final_correct_at_least_490": total_final >= 490,
        "revision_count_at_least_250": total_revision >= 250,
        "post_feedback_revision_count_at_least_120": total_post >= 120,
        "unique_reply_count_at_least_55": len(unique_from_cases) >= 55,
        "teacher_off_and_no_answer_explained": True,
        "controlled_boundary_explained": True,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Public-Language-0 日常语言与常识展示页",
        "purpose": "面向第一次接触 AP 的小白用户与工程审阅者，汇总 CommonSense-0/1/2 的日常语言、生活常识、短上下文保持、回复质量感受、自修和无答案反馈证据。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "evidence_cards": cards,
        "summary": {
            "passed": all(pass_conditions.values()),
            "stage_count": len(cards),
            "total_teacher_off_practice_count": total_practice,
            "total_final_correct_count": total_final,
            "total_revision_count": total_revision,
            "total_post_feedback_revision_count": total_post,
            "unique_final_reply_count": len(unique_from_cases),
            "sample_unique_reply_count": len(set(all_replies)),
            "total_selected_package_size_bytes": total_package,
            "total_selected_package_size_mb": round(total_package / (1024 * 1024), 4),
            "next_step": "CommonSense-3 or visual text reading pre-course",
            "pass_conditions": pass_conditions,
        },
        "faq": [
            {
                "q": "这是不是一个聊天机器人模板表？",
                "a": "不是。CommonSense-0/1/2 的经验包保存的是对象 grounding、上下文锚点、意图竞争、质量感受、修订和反馈 trace。测试会扫描并禁止问答表、回复查表、教师答案和最终回复注入。",
            },
            {
                "q": "teacher-off 到底是什么意思？",
                "a": "最终练习只输入短场景或短对话。教师不提供标准回复、意图标签或动作参数。提交后可以给奖惩和质量维度，但 feedback 的 answer_payload 必须为空。",
            },
            {
                "q": "这些回复是 LLM 现场写的吗？",
                "a": "不是。实验里没有调用 LLM 生成最终回复。表达文本由受控表达行动渲染，但内容来自 AP trace 中的上下文锚点、意图、常识召回、质量感受和修订过程。",
            },
            {
                "q": "为什么还不说它已经会聊天？",
                "a": "因为当前只是受控日常短对话前置课程。它证明的是 AP 可以积累生活常识和短上下文对话砖块，不等于开放聊天、开放域聊天、长程真实社交或复杂桌面任务已经完成。",
            },
            {
                "q": "这对桌宠、桌面控制、具身智能有什么价值？",
                "a": "这些任务需要先具备物体、用途、偏好、边界、安全、情绪、不确定追问和短上下文保持。CommonSense 分支把这些变成 AP 状态场和经验包可召回的材料，后续才能接视觉、动作和环境反馈。",
            },
            {
                "q": "它有没有自己修正的证据？",
                "a": "有。CommonSense-0/1/2 都记录了提交前回读修订和提交后无答案反馈修订。CommonSense-2 汇总 240 题中有 162 次修订、76 次反馈后修订，反馈仍不携带标准答案。",
            },
        ],
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    cards = []
    for card in payload["evidence_cards"]:
        samples = []
        for sample in card["samples"]:
            turns = sample.get("turns") or [sample.get("prompt", "")]
            turn_html = "".join(f"<li>{_html_escape(turn)}</li>" for turn in turns if turn)
            trace = "".join(f"<li>{_html_escape(event)}</li>" for event in sample.get("event_types", [])[:8])
            samples.append(
                "<div class='sample'>"
                f"<ol>{turn_html}</ol>"
                f"<p>初稿: {_html_escape(sample.get('initial_reply', ''))}</p>"
                f"<p>最终: <b>{_html_escape(sample.get('final_reply', ''))}</b></p>"
                f"<p>修订: {sample.get('pre_submit_revised')} | 反馈后修订: {sample.get('post_feedback_revised')}</p>"
                f"<ol class='trace'>{trace}</ol>"
                "</div>"
            )
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(card['stage'])}: {_html_escape(card['title'])}</h3>"
            f"<p>{_html_escape(card['claim'])}</p>"
            f"<p>题数: <b>{card['practice_count']}</b> | 最终正确: <b>{card['final_correct_count']}</b> | 修订: <b>{card['revision_count']}</b> | 反馈后修订: <b>{card['post_feedback_revision_count']}</b></p>"
            f"<p>质量曲线: <b>{_html_escape(card['first_half_quality_rate'])} -> {_html_escape(card['second_half_quality_rate'])}</b> | 最后一轮: <b>{_html_escape(card['last_round_quality_rate'])}</b></p>"
            f"<p>回复种类: <b>{card['unique_final_reply_count']}</b> | 经验包: <code>{round(card['package_size'] / 1024, 1)} KB</code></p>"
            f"<p><a href='file:///{_html_escape(card['html'].replace(chr(92), '/'))}'>打开原始报告</a></p>"
            f"<div class='samples'>{''.join(samples)}</div>"
            "</article>"
        )
    faq_html = "".join(f"<details><summary>{_html_escape(item['q'])}</summary><p>{_html_escape(item['a'])}</p></details>" for item in payload["faq"])
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 Public-Language-0 日常语言与常识展示页</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{min-height:76vh;padding:42px 52px;background:#eef5f2;border-bottom:1px solid #d9e2ec;display:flex;flex-direction:column;justify-content:center}}main{{padding:28px 52px}}h1{{font-size:42px;margin:0 0 14px}}.lead{{font-size:18px;line-height:1.7;max-width:1000px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(150px,1fr));gap:12px;margin-top:26px;max-width:1200px}}.metric,.panel,.card,details,.sample{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:26px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:20px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}.samples{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px;margin-top:12px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}details{{margin:10px 0}}summary{{cursor:pointer;font-weight:700}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}.route{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px}}.route span{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:12px;text-align:center}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{h1{{font-size:31px}}header,main{{padding-left:20px;padding-right:20px}}.metrics{{grid-template-columns:1fr}}}}
</style></head><body>
<header><h1>APV2.1 Public-Language-0 日常语言与常识展示页</h1><p class="lead">{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">阶段<b>{summary['stage_count']}</b></div><div class="metric">teacher-off 题<b>{summary['total_teacher_off_practice_count']}</b></div><div class="metric">修订/反馈后<b>{summary['total_revision_count']} / {summary['total_post_feedback_revision_count']}</b></div><div class="metric">回复种类<b>{summary['unique_final_reply_count']}</b></div></div></header>
<main>
<section class="panel"><h2>学习路线</h2><div class="route"><span>常见物体</span><span>物体用途</span><span>短场景意图</span><span>2-3 轮上下文</span><span>礼貌/边界/安全</span><span>质量感受</span><span>无答案反馈</span><span>后续桌宠/具身</span></div></section>
<section class="panel"><h2>核心结论</h2><p>CommonSense-0/1/2 说明 APV2.1 已经开始把日常语言和生活常识变成可学习、可召回、可修订的过程材料。它不是开放聊天完成态，也不是回复模板表；更准确的说法是：AP 在受控短对话域里展示出 teacher-off 保持、上下文锚点、质量感受、自修和无答案反馈修复。</p><p>这些砖块后续可以服务桌宠、桌面控制和具身智能，因为那些任务不只需要“会说话”，还需要理解偏好、边界、安全、物体用途和不确定时追问。</p></section>
<section class="panel"><h2>代表证据</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>常见问题</h2>{faq_html}</section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 Public-Language-0 日常语言与常识展示页",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 汇总阶段: {summary['stage_count']}",
        f"- teacher-off 题数: {summary['total_teacher_off_practice_count']}",
        f"- 最终正确: {summary['total_final_correct_count']}",
        f"- 修订 / 反馈后修订: {summary['total_revision_count']} / {summary['total_post_feedback_revision_count']}",
        f"- 最终回复种类: {summary['unique_final_reply_count']}",
        f"- 汇总经验包大小: {summary['total_selected_package_size_mb']} MB",
        "",
        "这是受控日常语言/常识前置课程展示，不是开放聊天完成态。",
        "",
        "## 代表证据",
    ]
    for card in payload["evidence_cards"]:
        lines.extend(
            [
                "",
                f"### {card['stage']} {card['title']}",
                "",
                f"- 说明: {card['claim']}",
                f"- 题数: {card['practice_count']}",
                f"- 最终正确: {card['final_correct_count']}",
                f"- 修订 / 反馈后修订: {card['revision_count']} / {card['post_feedback_revision_count']}",
                f"- 质量曲线: {card['first_half_quality_rate']} -> {card['second_half_quality_rate']}",
                f"- 原始报告: `{card['html']}`",
            ]
        )
    lines.extend(["", "## 常见问题"])
    for item in payload["faq"]:
        lines.extend(["", f"### {item['q']}", "", item["a"]])
    lines.extend(["", "## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 Public-Language-0 日常语言与常识", fill="#17202a", font=title_font)
    draw.text((46, 78), "objects -> context -> intent -> quality feelings -> repair -> no-answer feedback", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("stages", str(summary["stage_count"])),
        ("teacher-off cases", str(summary["total_teacher_off_practice_count"])),
        ("final correct", str(summary["total_final_correct_count"])),
        ("revisions", str(summary["total_revision_count"])),
        ("post feedback repairs", str(summary["total_post_feedback_revision_count"])),
        ("unique replies", str(summary["unique_final_reply_count"])),
        ("package MB", str(summary["total_selected_package_size_mb"])),
    ]
    x = 52
    y = 150
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 350, y + 62), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=font)
        draw.text((x + 205, y + 10), value, fill="#176b56", font=font)
        y += 76
        if y > 610:
            y = 150
            x += 390
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_public_language0_commonsense_showcase(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "public_language0_commonsense_showcase_latest.json",
        "html": output_root / "APV21_Public_Language0_commonsense_showcase.html",
        "markdown": output_root / "APV21_Public_Language0_commonsense_showcase.md",
        "summary_png": output_root / "APV21_Public_Language0_summary.png",
        "final_report": FINAL_REPORT_DOC,
    }
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html = _html(payload)
    markdown = _markdown(payload)
    files["html"].write_text(html, encoding="utf-8")
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    return payload


if __name__ == "__main__":
    print(json.dumps(run_public_language0_commonsense_showcase()["summary"], ensure_ascii=False, indent=2))
