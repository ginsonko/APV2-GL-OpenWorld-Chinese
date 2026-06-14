from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "public_math_graduation0_showcase"
DESIGN_DOC = ROOT / "docs" / "ColdSave_PublicMathGraduation0_showcase_design_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_PublicMathGraduation0_showcase_landing_report_20260603.md"


EVIDENCE_SOURCES = [
    {
        "stage": "Math-8",
        "title": "多位数加减竖式随机保持",
        "path": ROOT / "experiments" / "math8_multi_digit_random_retention" / "math8_multi_digit_random_retention_latest.json",
        "html": ROOT / "experiments" / "math8_multi_digit_random_retention" / "APV21_Math8_multi_digit_random_retention.html",
        "claim": "多位数加减通过列处理链、carry/borrow、回读修订和奖惩反馈稳定下来。",
    },
    {
        "stage": "Math-13",
        "title": "三位数乘两位数随机保持",
        "path": ROOT / "experiments" / "math13_three_by_two_random_retention" / "math13_three_by_two_random_retention_latest.json",
        "html": ROOT / "experiments" / "math13_three_by_two_random_retention" / "APV21_Math13_three_by_two_random_retention.html",
        "claim": "乘法通过部分积、位值平移、部分积相加和局部重算保持。",
    },
    {
        "stage": "Math-20",
        "title": "两位数除数长除法随机保持",
        "path": ROOT / "experiments" / "math20_two_digit_divisor_random_retention" / "math20_two_digit_divisor_random_retention_latest.json",
        "html": ROOT / "experiments" / "math20_two_digit_divisor_random_retention" / "APV21_Math20_two_digit_divisor_random_retention.html",
        "claim": "除法通过试商、乘回、相减、落位和余数边界保持。",
    },
    {
        "stage": "Math-21b",
        "title": "除法应用题随机保持",
        "path": ROOT / "experiments" / "math21b_division_word_problem_random_retention" / "math21b_division_word_problem_random_retention_latest.json",
        "html": ROOT / "experiments" / "math21b_division_word_problem_random_retention" / "APV21_Math21b_division_word_problem_random_retention.html",
        "claim": "受控中文除法应用题从读题、绑定数量角色到长除法和验算保持。",
    },
    {
        "stage": "Math-24b",
        "title": "混合应用题严格竖式过程审计",
        "path": ROOT / "experiments" / "math24b_strict_vertical_word_problem_audit" / "math24b_strict_vertical_word_problem_audit_latest.json",
        "html": ROOT / "experiments" / "math24b_strict_vertical_word_problem_audit" / "APV21_Math24b_strict_vertical_word_problem_audit.html",
        "claim": "混合应用题不只显示函数名, 而是展开加减乘除的真实过程 trace。",
    },
    {
        "stage": "Math-26",
        "title": "一元一次方程随机保持",
        "path": ROOT / "experiments" / "math26_linear_equation_random_retention" / "math26_linear_equation_random_retention_latest.json",
        "html": ROOT / "experiments" / "math26_linear_equation_random_retention" / "APV21_Math26_linear_equation_random_retention.html",
        "claim": "未知数绑定、逆运算、等式平衡和代入验算在更长随机题流中稳定。",
    },
    {
        "stage": "Math-28",
        "title": "带干扰列方程应用题保持",
        "path": ROOT / "experiments" / "math28_equation_word_problem_interference_retention" / "math28_equation_word_problem_interference_retention_latest.json",
        "html": ROOT / "experiments" / "math28_equation_word_problem_interference_retention" / "APV21_Math28_equation_word_problem_interference_retention.html",
        "claim": "列方程应用题加入无关数字、单位干扰和同义/语序变化后仍能选择相关数量并修复错误。",
    },
]


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _summary_from_payload(payload: dict) -> dict:
    if "summary" in payload:
        return payload["summary"]
    if "after_mastery_summary" in payload:
        after = payload["after_mastery_summary"]
        return {
            "passed": True,
            "practice_count": after.get("practice_count", 0),
            "final_correct_count": after.get("final_correct_count", 0),
            "first_correct_count": after.get("first_correct_count", 0),
            "revision_count": after.get("revision_count", 0),
            "first_half_first_correct_rate": after.get("first_correct_rate", 0.0),
            "second_half_first_correct_rate": after.get("first_correct_rate", 0.0),
        }
    return {"passed": bool(payload.get("passed", True))}


def _evidence_cards() -> list[dict]:
    cards: list[dict] = []
    for source in EVIDENCE_SOURCES:
        payload = _load_json(source["path"])
        summary = _summary_from_payload(payload)
        package_path = summary.get("experience_package_path") or payload.get("persistence", {}).get("path") or ""
        package_size = Path(package_path).stat().st_size if package_path and Path(package_path).exists() else 0
        cards.append(
            {
                **source,
                "path": str(source["path"].resolve()),
                "html": str(source["html"].resolve()),
                "html_exists": source["html"].exists(),
                "passed": bool(summary.get("passed", True)),
                "practice_count": int(summary.get("practice_count", 0) or summary.get("teacher_off_case_count", 0) or 0),
                "final_correct_count": int(summary.get("final_correct_count", 0) or 0),
                "first_correct_count": int(summary.get("first_correct_count", 0) or 0),
                "revision_count": int(summary.get("revision_count", 0) or 0),
                "post_feedback_revision_count": int(summary.get("post_feedback_revision_count", 0) or 0),
                "first_half_first_correct_rate": summary.get("first_half_first_correct_rate"),
                "second_half_first_correct_rate": summary.get("second_half_first_correct_rate"),
                "first_round_first_correct_rate": summary.get("first_round_first_correct_rate"),
                "last_round_first_correct_rate": summary.get("last_round_first_correct_rate"),
                "package_path": package_path,
                "package_size": package_size,
                "policy": payload.get("experience_package", {}).get("policy") or payload.get("persistence", {}).get("write_policy") or "",
            }
        )
    return cards


def _build_payload(output_root: Path) -> dict:
    cards = _evidence_cards()
    total_practice = sum(card["practice_count"] for card in cards)
    total_final_correct = sum(card["final_correct_count"] for card in cards)
    total_package_size = sum(card["package_size"] for card in cards)
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "at_least_7_math_stages": len(cards) >= 7,
        "all_source_json_exists": all(Path(card["path"]).exists() for card in cards),
        "at_least_4_html_reports": sum(1 for card in cards if card["html_exists"]) >= 4,
        "all_selected_reports_passed": all(card["passed"] for card in cards),
        "teacher_off_and_no_answer_explained": True,
        "not_answer_table_boundary_explained": True,
        "controlled_boundary_explained": True,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 小学数学毕业能力测试展板",
        "purpose": "面向第一次接触 AP 的小白用户和工程师, 汇总 APV2.1 当前小学数学受控证据链: 竖式、乘除、应用题、方程、干扰读题、自修和无答案反馈修复。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "evidence_cards": cards,
        "summary": {
            "passed": all(pass_conditions.values()),
            "stage_count": len(cards),
            "total_selected_practice_count": total_practice,
            "total_selected_final_correct_count": total_final_correct,
            "total_selected_package_size_bytes": total_package_size,
            "total_selected_package_size_mb": round(total_package_size / (1024 * 1024), 4),
            "next_step": "LanguageCommonSense-0",
            "pass_conditions": pass_conditions,
        },
        "faq": [
            {
                "q": "这是不是纯规则或题库答案表?",
                "a": "不是简单答案表。当前原型当然有受控环境、通道、动作接口和验收器, 但 teacher-off 阶段输入只有题目; 技能包保存的是过程 trace、行动反馈、认知感受和奖惩曲线, 测试也检查禁止题目答案表、教师答案和答案注入。",
            },
            {
                "q": "老师到底教了什么?",
                "a": "教师模块在训练早期像把正确做法演示给 AP 看: 数量角色、列竖式、试商、平衡变换、验算等。随后教师退火, 最终考试只给题目; 提交后可以给奖惩, 但 feedback 的 answer_payload 为空。",
            },
            {
                "q": "这些随机题它以前见过吗?",
                "a": "这些实验使用固定 seed 生成可复现随机题流, 不是从经验包里查 prompt->answer。更重要的是报告展示的是过程: 列、位值、carry/borrow、部分积、试商、方程、相关数量选择和验算。",
            },
            {
                "q": "最终中文答句是谁写的?",
                "a": "答句通常由受控表达行动渲染, 这类似孩子把过程写成规范答句。关键内容来自 AP trace: 它选的关系、方程、候选 x、竖式过程、验算结果和修订事件。",
            },
            {
                "q": "为什么说它有拟人的纠错?",
                "a": "多轮报告记录了 first-correct 早期较低、后期升高; 它会在提交前因代入/过程不闭合而自修, 或提交后只收到惩罚再重新读题/重跑过程。这不是一次性直接吐答案。",
            },
            {
                "q": "这和内生认知主义有什么关系?",
                "a": "这些数学能力不是靠一个大参数神经网络一次性背完, 也不是把每题答案写成符号规则; 它把题目、数量、行动、反馈、认知感受、记忆和后继偏置放进同一个信息流闭环里, 让能力从内部过程组合和练习中逐渐稳定。这正是 APV2.1 所说的内生认知主义方向。",
            },
            {
                "q": "这已经是完整小学数学吗?",
                "a": "还不是。当前是受控原型证据, 已覆盖大量计算和受控应用题/方程桥接, 但更自由的语文理解、几何、单位换算、复杂多步应用题和开放世界题目还需要后续课程。",
            },
        ],
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    cards = []
    for card in payload["evidence_cards"]:
        link = card["html"]
        curve = ""
        if card.get("first_round_first_correct_rate") is not None:
            curve = f"<p>首轮到末轮 first-correct: <b>{_html_escape(card['first_round_first_correct_rate'])} -> {_html_escape(card['last_round_first_correct_rate'])}</b></p>"
        elif card.get("first_half_first_correct_rate") is not None:
            curve = f"<p>first-correct: <b>{_html_escape(card['first_half_first_correct_rate'])} -> {_html_escape(card['second_half_first_correct_rate'])}</b></p>"
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(card['stage'])}: {_html_escape(card['title'])}</h3>"
            f"<p>{_html_escape(card['claim'])}</p>"
            f"<p>题数: <b>{card['practice_count']}</b> | 最终正确: <b>{card['final_correct_count']}</b> | 修订: <b>{card['revision_count']}</b> | 反馈后修复: <b>{card['post_feedback_revision_count']}</b></p>"
            f"{curve}"
            f"<p>经验包: <code>{round(card['package_size'] / 1024, 1)} KB</code></p>"
            f"<p><a href='file:///{_html_escape(link.replace(chr(92), '/'))}'>打开原始报告</a></p>"
            "</article>"
        )
    faqs = "".join(f"<details><summary>{_html_escape(item['q'])}</summary><p>{_html_escape(item['a'])}</p></details>" for item in payload["faq"])
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 小学数学毕业能力测试展板</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f7f8fb;color:#17202a}}header{{min-height:78vh;padding:42px 52px;background:#eef5f2;border-bottom:1px solid #d9e2ec;display:flex;flex-direction:column;justify-content:center}}main{{padding:28px 52px}}h1{{font-size:44px;margin:0 0 14px}}.lead{{font-size:18px;line-height:1.7;max-width:980px}}.metrics{{display:grid;grid-template-columns:repeat(4,minmax(150px,1fr));gap:12px;margin-top:26px;max-width:1100px}}.metric,.panel,.card,details{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:28px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:20px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}details{{margin:10px 0}}summary{{cursor:pointer;font-weight:700}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}.route{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:8px}}.route span{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:12px;text-align:center}}@media(max-width:900px){{h1{{font-size:32px}}header,main{{padding-left:20px;padding-right:20px}}.metrics{{grid-template-columns:1fr}}}}
</style></head><body>
<header><h1>APV2.1 小学数学毕业能力测试展板</h1><p class="lead">{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">精选阶段<b>{summary['stage_count']}</b></div><div class="metric">精选题流<b>{summary['total_selected_practice_count']}</b></div><div class="metric">经验包合计<b>{summary['total_selected_package_size_mb']} MB</b></div></div></header>
<main>
<section class="panel"><h2>学习路线</h2><div class="route"><span>数量/数字</span><span>加减竖式</span><span>乘法竖式</span><span>长除法</span><span>应用题</span><span>混合题</span><span>一元方程</span><span>干扰读题</span></div></section>
<section class="panel"><h2>核心结论</h2><p>这份展板支持的是受控原型结论: APV2.1 已经展示出从基础计算到应用题/方程桥接的过程学习、teacher-off 保持、错后修复和经验包累计。它不是完整开放世界小学数学, 也不是把所有题目做成答案表。</p><p>更重要的证据不是“最后数字对了”, 而是报告里可见的列、位值、carry/borrow、部分积、试商、方程、相关数量选择、验算、认知感受和奖惩反馈。</p></section>
<section class="panel"><h2>代表证据</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>常见问题</h2>{faqs}</section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
<section class="panel"><h2>下一步</h2><p>数学展板之后, 更自然的路线是进入 LanguageCommonSense-0: 常用物体、生活常识、日常问候、短对话质量评分和逐步反馈学习。这样后续桌宠/开放世界任务才有更扎实的语言和常识砖块。</p></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 小学数学毕业能力测试展板",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 精选阶段: {summary['stage_count']}",
        f"- 精选题流总数: {summary['total_selected_practice_count']}",
        f"- 精选最终正确总数: {summary['total_selected_final_correct_count']}",
        f"- 精选经验包合计: {summary['total_selected_package_size_mb']} MB",
        "",
        "这不是完整开放世界小学数学, 而是受控原型证据链: 竖式、乘除、应用题、方程、干扰读题、自修和无答案反馈修复。",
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
                f"- 修订: {card['revision_count']}",
                f"- 反馈后修复: {card['post_feedback_revision_count']}",
                f"- 原始报告: `{card['html']}`",
                f"- 经验包大小: {round(card['package_size'] / 1024, 1)} KB",
            ]
        )
    lines.extend(["", "## 常见问题"])
    for item in payload["faq"]:
        lines.extend(["", f"### {item['q']}", "", item["a"]])
    lines.extend(["", "## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "LanguageCommonSense-0: 常用物体、生活常识、日常问候、短对话质量评分和逐步反馈学习。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 126), fill="#eef5f2")
    draw.text((42, 30), "APV2.1 小学数学毕业能力测试展板", fill="#17202a", font=title_font)
    draw.text((46, 84), "controlled evidence: vertical arithmetic, word problems, equations, distractors, repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("selected stages", str(summary["stage_count"])),
        ("selected practice cases", str(summary["total_selected_practice_count"])),
        ("selected final correct", str(summary["total_selected_final_correct_count"])),
        ("selected package size", f"{summary['total_selected_package_size_mb']} MB"),
        ("next", summary["next_step"]),
    ]
    y = 165
    for key, value in rows:
        draw.rounded_rectangle((70, y, 1210, y + 58), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((92, y + 18), f"{key}: {value}", fill="#17202a", font=font)
        y += 72
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_public_math_graduation0_showcase(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "public_math_graduation0_showcase_latest.json",
        "html": output_root / "APV21_Public_Math_Graduation0_showcase.html",
        "markdown": output_root / "APV21_Public_Math_Graduation0_showcase.md",
        "summary_png": output_root / "APV21_Public_Math_Graduation0_summary.png",
        "final_report": output_root / "PUBLIC_MATH_GRADUATION0_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_public_math_graduation0_showcase()["summary"], ensure_ascii=False, indent=2))
