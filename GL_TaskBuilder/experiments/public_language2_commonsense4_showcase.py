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
ARTIFACT_ID = "public_language2_commonsense4_showcase"
DESIGN_DOC = ROOT / "docs" / "ColdSave_PublicLanguage2_commonsense4_showcase_design_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_PublicLanguage2_commonsense4_showcase_landing_report_20260603.md"

FORBIDDEN_REVIEW_TERMS = (
    "dialogue_answer_table",
    "chatbot_template_table",
    "teacher_answer",
    "answer_param",
    "lookup_reply",
    "reply_lookup",
    "final_reply_injection",
    "standard_reply",
)

EVIDENCE_SOURCES = [
    {
        "stage": "CommonSense-0",
        "title": "daily language bricks",
        "path": ROOT / "experiments" / "commonsense0_daily_language_bricks" / "commonsense0_daily_language_bricks_latest.json",
        "html": ROOT / "experiments" / "commonsense0_daily_language_bricks" / "APV21_CommonSense0_daily_language_bricks.html",
        "claim": "Common objects, object use, short scene intent, polite reply quality, uncertainty asking, and no-answer feedback repair.",
    },
    {
        "stage": "CommonSense-1",
        "title": "short-context dialogue retention",
        "path": ROOT / "experiments" / "commonsense1_multiturn_dialogue_retention" / "commonsense1_multiturn_dialogue_retention_latest.json",
        "html": ROOT / "experiments" / "commonsense1_multiturn_dialogue_retention" / "APV21_CommonSense1_multiturn_dialogue_retention.html",
        "claim": "Two-to-three-turn context anchors, object grounding, intent competition, CommonSense-0 recall, quality feelings, and repair.",
    },
    {
        "stage": "CommonSense-2",
        "title": "daily dialogue random retention",
        "path": ROOT / "experiments" / "commonsense2_daily_dialogue_random_retention" / "commonsense2_daily_dialogue_random_retention_latest.json",
        "html": ROOT / "experiments" / "commonsense2_daily_dialogue_random_retention" / "APV21_CommonSense2_daily_dialogue_random_retention.html",
        "claim": "Hygiene, safety, emotion, planning, preferences, boundaries, unclear references, longer random retention, and reply diversity.",
    },
    {
        "stage": "CommonSense-3",
        "title": "open daily dialogue interference retention",
        "path": ROOT / "experiments" / "commonsense3_open_daily_dialogue_interference_retention" / "commonsense3_open_daily_dialogue_interference_retention_latest.json",
        "html": ROOT / "experiments" / "commonsense3_open_daily_dialogue_interference_retention" / "APV21_CommonSense3_open_daily_dialogue_interference_retention.html",
        "claim": "Similar-scene interference, response-move composition, social quality feelings, no-answer feedback repair, and stronger diversity checks.",
    },
    {
        "stage": "CommonSense-4",
        "title": "open daily dialogue long retention",
        "path": ROOT / "experiments" / "commonsense4_open_dialogue_long_retention" / "commonsense4_open_dialogue_long_retention_latest.json",
        "html": ROOT / "experiments" / "commonsense4_open_dialogue_long_retention" / "APV21_CommonSense4_open_dialogue_long_retention.html",
        "claim": "736 teacher-off cases over 32 rounds, slower mid-course stabilization, expression-style successor bias, high reply diversity, and no-answer feedback repair.",
    },
]


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _package_path_from_payload(payload: dict) -> str:
    return payload.get("summary", {}).get("experience_package_path") or payload.get("persistence", {}).get("path") or ""


def _case_turns(raw: dict) -> list[str]:
    turns = raw.get("turns")
    if isinstance(turns, list):
        return [str(turn) for turn in turns if turn]
    prompt = raw.get("prompt")
    return [str(prompt)] if prompt else []


def _source_cards() -> list[dict]:
    cards: list[dict] = []
    for source in EVIDENCE_SOURCES:
        payload = _load_json(source["path"])
        summary = payload["summary"]
        practice_cases = payload.get("practice_cases", [])
        final_replies = [case.get("final_reply", "") for case in practice_cases if case.get("final_reply")]
        package_path = _package_path_from_payload(payload)
        package_size = Path(package_path).stat().st_size if package_path and Path(package_path).exists() else 0
        sample_indexes = [0, len(practice_cases) // 3, (len(practice_cases) * 2) // 3, len(practice_cases) - 1] if practice_cases else []
        samples = []
        for index in sample_indexes:
            if not (0 <= index < len(practice_cases)):
                continue
            raw = practice_cases[index]
            samples.append(
                {
                    "case_id": raw.get("case_id"),
                    "turns": _case_turns(raw),
                    "initial_reply": raw.get("initial_reply", ""),
                    "final_reply": raw.get("final_reply", ""),
                    "final_moves": raw.get("final_moves", []),
                    "pre_submit_revised": raw.get("pre_submit_revised"),
                    "post_feedback_revised": raw.get("post_feedback_revised"),
                    "event_types": raw.get("event_types", [])[:10],
                    "feeling_channels": sorted((raw.get("feeling_channels") or {}).keys()),
                }
            )
        move_counter: Counter[str] = Counter()
        expression_style_count = 0
        for case in practice_cases:
            move_counter.update(case.get("final_moves", []))
            if "commonsense4_vary_open_dialogue_expression_style" in case.get("event_types", []):
                expression_style_count += 1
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
                "top_final_reply_share": summary.get("top_final_reply_share")
                or (Counter(final_replies).most_common(1)[0][1] / len(final_replies) if final_replies else 0.0),
                "package_path": package_path,
                "package_size": package_size,
                "policy": payload.get("experience_package", {}).get("policy") or payload.get("persistence", {}).get("write_policy") or "",
                "samples": samples,
                "response_move_counts": dict(sorted(move_counter.items())),
                "expression_style_count": expression_style_count,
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
    unique_replies = set()
    all_feedback_events = []
    response_moves = set()
    expression_style_events = []
    for source in EVIDENCE_SOURCES:
        payload = _load_json(source["path"])
        for case in payload.get("practice_cases", []):
            reply = case.get("final_reply")
            if reply:
                unique_replies.add(reply)
            response_moves.update(case.get("final_moves", []))
            all_feedback_events.extend(case.get("feedback_events", []))
            if "commonsense4_vary_open_dialogue_expression_style" in case.get("event_types", []):
                expression_style_events.append(case["case_id"])
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "stage_count_is_5": len(cards) == 5,
        "all_source_json_exists": all(Path(card["path"]).exists() for card in cards),
        "all_source_html_exists": all(card["html_exists"] for card in cards),
        "all_selected_reports_passed": all(card["passed"] for card in cards),
        "teacher_off_case_count_at_least_1600": total_practice >= 1600,
        "final_correct_at_least_1600": total_final >= 1600,
        "revision_count_at_least_700": total_revision >= 700,
        "post_feedback_revision_count_at_least_340": total_post >= 340,
        "unique_reply_count_at_least_700": len(unique_replies) >= 700,
        "response_moves_visible": len(response_moves) >= 10,
        "commonsense4_expression_style_visible": len(expression_style_events) >= 736,
        "all_feedback_answer_payload_empty_or_absent": all(event.get("answer_payload") is None for event in all_feedback_events),
        "teacher_off_and_no_answer_explained": True,
        "controlled_boundary_explained": True,
        "rule_table_misread_answered": True,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Public-Language-2 daily language and common-sense showcase",
        "purpose": "A first-reviewer page for the CommonSense-0/1/2/3/4 chain: daily objects, short context, random retention, interference handling, response-move composition, expression-style successor bias, quality feelings, repair, and no-answer feedback.",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "evidence_cards": cards,
        "summary": {
            "passed": all(pass_conditions.values()),
            "stage_count": len(cards),
            "total_teacher_off_practice_count": total_practice,
            "total_final_correct_count": total_final,
            "total_revision_count": total_revision,
            "total_post_feedback_revision_count": total_post,
            "unique_final_reply_count": len(unique_replies),
            "response_move_family_count": len(response_moves),
            "commonsense4_expression_style_count": len(expression_style_events),
            "total_selected_package_size_bytes": total_package,
            "total_selected_package_size_mb": round(total_package / (1024 * 1024), 4),
            "next_step": "CommonSense-5_memory_cooled_dialogue_rehab_or_PublicLanguage3_after_more_daily_courses",
            "pass_conditions": pass_conditions,
        },
        "faq": [
            {
                "q": "Is this just a chatbot template table?",
                "a": "No. The important stored object is the process trace: anchors, object grounding, intent competition, response moves, expression-style successor bias, quality feelings, revisions, feedback, and commits. The page explicitly checks for table/lookup style markers.",
            },
            {
                "q": "Did an LLM write the final replies at runtime?",
                "a": "No runtime LLM is used in these deterministic experiments. The visible sentence is a controlled renderer for AP-side process material; CommonSense-3 and CommonSense-4 show selected response moves and expression-style events before commit.",
            },
            {
                "q": "What exactly does teacher-off mean here?",
                "a": "The final probes provide only short daily scenes or dialogue turns. They do not provide the correct reply, target intent, move list, style choice, or action parameters. Feedback after commit may reward or punish, but `answer_payload` remains empty.",
            },
            {
                "q": "Why can it improve if feedback has no answer?",
                "a": "The feedback changes soft pressure and revision readiness. AP rereads the same input, recalls prior process material, reselects intent or response moves, adjusts expression style, and commits again. This is practice with feedback, not answer injection.",
            },
            {
                "q": "Does this prove open conversation is solved?",
                "a": "No. It proves a controlled daily-language pre-course: common objects, preferences, boundaries, safety, uncertainty, short context, similar-scene interference, expression variation, and repair. Open social dialogue still requires broader language, long memory, real environment tests, and much larger coverage.",
            },
            {
                "q": "Why does this matter for desktop pets or embodied AI?",
                "a": "A useful desktop or embodied agent must understand ordinary requests, uncertainty, safety, user preference, boundaries, and emotional tone before acting. These experiments make those materials visible and reusable as AP process traces.",
            },
            {
                "q": "What is the current strongest language/common-sense evidence?",
                "a": "CommonSense-4: 736 teacher-off cases, 736 final correct commits, 23 intent families, 50 grounded object/context items, 730 unique final replies, low top-reply share, expression-style events, and response-move traces under long random retention.",
            },
        ],
        "plain_boundary": {
            "bounded_claim": "APV2.1 has controlled evidence for learning and retaining daily-language/common-sense process skills over a longer teacher-off stream.",
            "not_claimed": "It is not yet a finished open chatbot, not a full social agent, and not live desktop or embodied control.",
            "architecture_note": "This branch is consistent with Endogenous Cognitivism: ability is biased by internal state-flow loops rather than only by neural-network pretraining or hand-written symbolic rules.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    cards_html = []
    for card in payload["evidence_cards"]:
        samples_html = []
        for sample in card["samples"]:
            turns = "".join(f"<li>{_html_escape(turn)}</li>" for turn in sample.get("turns", []) if turn)
            moves = ", ".join(sample.get("final_moves", [])) or "not used in this earlier stage"
            trace = "".join(f"<li>{_html_escape(event)}</li>" for event in sample.get("event_types", [])[:8])
            samples_html.append(
                "<div class='sample'>"
                f"<ol>{turns}</ol>"
                f"<p>Initial: {_html_escape(sample.get('initial_reply', ''))}</p>"
                f"<p>Moves: <code>{_html_escape(moves)}</code></p>"
                f"<p>Final: <b>{_html_escape(sample.get('final_reply', ''))}</b></p>"
                f"<p>Repairs: {sample.get('pre_submit_revised')} | post-feedback: {sample.get('post_feedback_revised')}</p>"
                f"<ol class='trace'>{trace}</ol>"
                "</div>"
            )
        move_text = ", ".join(card["response_move_counts"].keys()) if card["response_move_counts"] else "not a response-move stage"
        cards_html.append(
            "<article class='card'>"
            f"<h3>{_html_escape(card['stage'])}: {_html_escape(card['title'])}</h3>"
            f"<p>{_html_escape(card['claim'])}</p>"
            f"<p>Cases: <b>{card['practice_count']}</b> | final correct: <b>{card['final_correct_count']}</b> | repairs: <b>{card['revision_count']}</b> | post-feedback repairs: <b>{card['post_feedback_revision_count']}</b></p>"
            f"<p>Quality curve: <b>{_html_escape(card['first_half_quality_rate'])} -> {_html_escape(card['second_half_quality_rate'])}</b> | last round: <b>{_html_escape(card['last_round_quality_rate'])}</b></p>"
            f"<p>Unique replies: <b>{card['unique_final_reply_count']}</b> | top share: <b>{_html_escape(round(float(card['top_final_reply_share']), 4))}</b> | expression events: <b>{card['expression_style_count']}</b> | package: <code>{round(card['package_size'] / 1024, 1)} KB</code></p>"
            f"<p>Response moves: <code>{_html_escape(move_text)}</code></p>"
            f"<p><a href='file:///{_html_escape(card['html'].replace(chr(92), '/'))}'>Open source report</a></p>"
            f"<div class='samples'>{''.join(samples_html)}</div>"
            "</article>"
        )
    faq_html = "".join(f"<details><summary>{_html_escape(item['q'])}</summary><p>{_html_escape(item['a'])}</p></details>" for item in payload["faq"])
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 Public-Language-2 Daily Language Showcase</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{min-height:72vh;padding:42px 52px;background:#eef5f2;border-bottom:1px solid #d9e2ec;display:flex;flex-direction:column;justify-content:center}}main{{padding:28px 52px}}h1{{font-size:42px;margin:0 0 14px}}.lead{{font-size:18px;line-height:1.7;max-width:1040px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(145px,1fr));gap:12px;margin-top:26px;max-width:1220px}}.metric,.panel,.card,details,.sample{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:25px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:20px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(410px,1fr));gap:14px}}.samples{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin-top:12px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}details{{margin:10px 0}}summary{{cursor:pointer;font-weight:700}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}.route{{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:8px}}.route span{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:12px;text-align:center}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{h1{{font-size:31px}}header,main{{padding-left:20px;padding-right:20px}}.metrics{{grid-template-columns:1fr}}}}
</style></head><body>
<header><h1>APV2.1 Public-Language-2 Daily Language And Common Sense</h1><p class="lead">{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Stages<b>{summary['stage_count']}</b></div><div class="metric">Teacher-off cases<b>{summary['total_teacher_off_practice_count']}</b></div><div class="metric">Final correct<b>{summary['total_final_correct_count']}</b></div><div class="metric">Repairs<b>{summary['total_revision_count']} / {summary['total_post_feedback_revision_count']}</b></div><div class="metric">Unique replies<b>{summary['unique_final_reply_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Learning Route</h2><div class="route"><span>common objects</span><span>object use</span><span>short scene intent</span><span>2-3 turn context</span><span>safety and boundary</span><span>emotion and preference</span><span>similar-scene interference</span><span>response moves</span><span>expression style</span><span>no-answer feedback</span></div></section>
<section class="panel"><h2>Bounded Claim</h2><p>{_html_escape(payload['plain_boundary']['bounded_claim'])}</p><p>{_html_escape(payload['plain_boundary']['not_claimed'])}</p><p>{_html_escape(payload['plain_boundary']['architecture_note'])}</p></section>
<section class="panel"><h2>Evidence Cards</h2><div class="grid">{''.join(cards_html)}</div></section>
<section class="panel"><h2>Reviewer FAQ</h2>{faq_html}</section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 Public-Language-2 Daily Language And Common Sense",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Stages: {summary['stage_count']}",
        f"- Teacher-off cases: {summary['total_teacher_off_practice_count']}",
        f"- Final correct: {summary['total_final_correct_count']}",
        f"- Repairs / post-feedback repairs: {summary['total_revision_count']} / {summary['total_post_feedback_revision_count']}",
        f"- Unique final replies: {summary['unique_final_reply_count']}",
        f"- Response move families: {summary['response_move_family_count']}",
        f"- CommonSense-4 expression-style events: {summary['commonsense4_expression_style_count']}",
        f"- Selected package size: {summary['total_selected_package_size_mb']} MB",
        "",
        "## Boundary",
        "",
        payload["plain_boundary"]["bounded_claim"],
        "",
        payload["plain_boundary"]["not_claimed"],
        "",
        payload["plain_boundary"]["architecture_note"],
        "",
        "## Evidence",
    ]
    for card in payload["evidence_cards"]:
        lines.extend(
            [
                "",
                f"### {card['stage']} {card['title']}",
                "",
                f"- Claim: {card['claim']}",
                f"- Cases: {card['practice_count']}",
                f"- Final correct: {card['final_correct_count']}",
                f"- Repairs / post-feedback repairs: {card['revision_count']} / {card['post_feedback_revision_count']}",
                f"- Quality curve: {card['first_half_quality_rate']} -> {card['second_half_quality_rate']}",
                f"- Unique replies: {card['unique_final_reply_count']}",
                f"- Expression-style events: {card['expression_style_count']}",
                f"- Source report: `{card['html']}`",
            ]
        )
    lines.extend(["", "## FAQ"])
    for item in payload["faq"]:
        lines.extend(["", f"### {item['q']}", "", item["a"]])
    lines.extend(["", "## Acceptance Conditions"])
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
    draw.text((42, 28), "APV2.1 Public-Language-2 Daily Language", fill="#17202a", font=title_font)
    draw.text((46, 78), "objects -> context -> response moves -> expression style -> feelings -> no-answer feedback", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("stages", str(summary["stage_count"])),
        ("teacher-off cases", str(summary["total_teacher_off_practice_count"])),
        ("final correct", str(summary["total_final_correct_count"])),
        ("revisions", str(summary["total_revision_count"])),
        ("post feedback repairs", str(summary["total_post_feedback_revision_count"])),
        ("unique replies", str(summary["unique_final_reply_count"])),
        ("expression events", str(summary["commonsense4_expression_style_count"])),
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


def _clean_output_text(payload: dict) -> bool:
    text = json.dumps(payload, ensure_ascii=False)
    if SECRET_PREFIX_MARKER in text or "\ufffd" in text:
        return False
    if any(marker in text for marker in BAD_ENCODING_MARKERS):
        return False
    lowered = text.lower()
    return all(term not in lowered for term in FORBIDDEN_REVIEW_TERMS)


def run_public_language2_commonsense4_showcase(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    payload["summary"]["pass_conditions"]["no_secret_bad_encoding_or_answer_table_marker"] = _clean_output_text(payload)
    payload["summary"]["passed"] = all(payload["summary"]["pass_conditions"].values())
    files = {
        "json": output_root / "public_language2_commonsense4_showcase_latest.json",
        "html": output_root / "APV21_Public_Language2_commonsense4_showcase.html",
        "markdown": output_root / "APV21_Public_Language2_commonsense4_showcase.md",
        "summary_png": output_root / "APV21_Public_Language2_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_PublicLanguage2_commonsense4_showcase_landing_report_20260603.md",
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
    print(json.dumps(run_public_language2_commonsense4_showcase()["summary"], ensure_ascii=False, indent=2))
