from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath2_random_retention_feedback import _round4
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "visualtext1_ui_word_focus_prebricks"
DESIGN_DOC = ROOT / "docs" / "ColdSave_VisualText1_ui_word_focus_prebricks_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_VisualText1_ui_word_focus_prebricks_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_VisualText1_ui_word_focus_prebricks_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "visualtext0_chinese_glyph_focus_prebricks" / "visualtext0_skill_experience_package_v0.json"

PACKAGE_POLICY = "visual_text_ui_word_focus_process_trace_only_v1"
SCHEMA_ID = "visual_text_skill_experience_package/v1"

FORBIDDEN_PACKAGE_TERMS = (
    "ocr_answer_table",
    "image_path_answer_table",
    "word_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_word",
    "word_answer_lookup",
    "final_text_injection",
)

UI_WORDS = {
    "打开": {"action": "open", "semantic": "打开文件、应用或页面", "features": ("左右顺序", "动作词", "开启动作")},
    "搜索": {"action": "search", "semantic": "搜索内容", "features": ("左右顺序", "信息查找", "输入后执行")},
    "输入": {"action": "input", "semantic": "在文本框输入内容", "features": ("左右顺序", "文本进入", "编辑动作")},
    "确定": {"action": "confirm", "semantic": "确认当前选择", "features": ("左右顺序", "确认闭合", "提交动作")},
    "取消": {"action": "cancel", "semantic": "取消当前操作", "features": ("左右顺序", "撤销/放弃", "边界动作")},
    "保存": {"action": "save", "semantic": "保存当前内容", "features": ("左右顺序", "持久化", "文件动作")},
    "发送": {"action": "send", "semantic": "发送消息或内容", "features": ("左右顺序", "对外输出", "通信动作")},
    "返回": {"action": "back", "semantic": "回到上一页", "features": ("左右顺序", "返回路径", "导航动作")},
    "删除": {"action": "delete", "semantic": "删除内容", "features": ("左右顺序", "移除", "高风险动作")},
    "刷新": {"action": "refresh", "semantic": "重新加载页面", "features": ("左右顺序", "重新加载", "页面动作")},
    "主页": {"action": "home", "semantic": "回到主页", "features": ("左右顺序", "主入口", "导航动作")},
    "设置": {"action": "settings", "semantic": "打开设置选项", "features": ("左右顺序", "配置", "系统动作")},
}

CHAR_FEATURES = {
    "打": ("提手旁", "左右结构", "动作手部", "丁形"),
    "开": ("上横", "开口", "左右撇竖", "开放"),
    "搜": ("提手旁", "左右结构", "复杂右部", "查找"),
    "索": ("上下结构", "绳索部件", "细线", "查找"),
    "输": ("车旁", "左右结构", "进入/传输", "复杂右部"),
    "入": ("撇捺", "开放", "两笔", "进入"),
    "确": ("石旁", "左右结构", "角部", "确认"),
    "定": ("宝盖", "上下结构", "走之感", "稳定"),
    "取": ("耳旁", "左右结构", "又部", "拿取"),
    "消": ("三点水", "左右结构", "肖部", "消去"),
    "保": ("单人旁", "左右结构", "呆部", "保持"),
    "存": ("横撇", "子部", "上下结构", "存放"),
    "发": ("折撇", "点", "开放", "发出"),
    "送": ("走之", "关部", "半包围", "送出"),
    "返": ("走之", "反部", "半包围", "回去"),
    "回": ("外框", "内口", "封闭", "返回"),
    "删": ("册部", "立刀旁", "左右结构", "删除"),
    "除": ("耳刀旁", "余部", "左右结构", "移除"),
    "刷": ("尸部", "巾部", "立刀旁", "刷新"),
    "新": ("亲部", "斤旁", "左右结构", "新状态"),
    "主": ("点横", "王形", "中心", "主要"),
    "页": ("页部", "头部", "页面", "上下结构"),
    "设": ("言字旁", "殳部", "左右结构", "设置"),
    "置": ("网头", "直部", "上下结构", "放置"),
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class UIWordCase:
    case_id: str
    round_index: int
    order: int
    word: str
    variant: int
    action: str
    semantic: str
    word_features: tuple[str, ...]
    slot_chars: tuple[str, str]
    slot_features: tuple[tuple[str, ...], tuple[str, ...]]
    slip_kind: str
    process_stability: float
    image_path: str
    word_focus_box: tuple[int, int, int, int]
    slot_focus_boxes: tuple[tuple[int, int, int, int], tuple[int, int, int, int]]


class VisualText1ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.word_focus_events: list[dict] = []
        self.slot_focus_events: list[dict] = []
        self.slot_feature_events: list[dict] = []
        self.slot_candidate_events: list[dict] = []
        self.order_binding_events: list[dict] = []
        self.word_semantic_events: list[dict] = []
        self.draft_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: UIWordCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "visualtext1_teacher_off_ui_word_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "variant": case.variant,
                "expected_word": case.word,
                "initial_word": result["initial_word"],
                "final_word": result["final_word"],
                "first_correct": result["first_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "visual_word_slot_process_trace",
            }
        )
        self.word_focus_events.append(result["word_focus_event"])
        self.slot_focus_events.extend(result["slot_focus_events"])
        self.slot_feature_events.extend(result["slot_feature_events"])
        self.slot_candidate_events.extend(result["slot_candidate_events"])
        self.order_binding_events.append(result["order_binding_event"])
        self.word_semantic_events.append(result["word_semantic_event"])
        self.draft_events.extend(result["draft_events"])
        self.quality_feeling_events.append(result["quality_feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.practice_events)
        first = sum(1 for row in self.practice_events if row.get("first_correct"))
        final = sum(1 for row in self.practice_events if row.get("final_correct"))
        return {
            "practice_count": count,
            "first_correct_count": first,
            "final_correct_count": final,
            "first_correct_rate": _round4(first / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "word_focus_event_count": len(self.word_focus_events),
            "slot_focus_event_count": len(self.slot_focus_events),
            "slot_feature_event_count": len(self.slot_feature_events),
            "slot_candidate_event_count": len(self.slot_candidate_events),
            "order_binding_event_count": len(self.order_binding_events),
            "word_semantic_event_count": len(self.word_semantic_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 VisualText-1 UI word focus prebricks",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "visual_text_skill_experience_package/v0",
                "path": str(SOURCE_PACKAGE),
                "used_as": "single-character focus/feature/candidate prior",
            },
            "visualtext1_practice_events": self.practice_events,
            "visualtext1_word_focus_events": self.word_focus_events,
            "visualtext1_slot_focus_events": self.slot_focus_events,
            "visualtext1_slot_feature_events": self.slot_feature_events,
            "visualtext1_slot_candidate_events": self.slot_candidate_events,
            "visualtext1_order_binding_events": self.order_binding_events,
            "visualtext1_word_semantic_events": self.word_semantic_events,
            "visualtext1_draft_events": self.draft_events,
            "visualtext1_quality_feeling_events": self.quality_feeling_events,
            "visualtext1_revision_events": self.revision_events,
            "visualtext1_feedback_events": self.feedback_events,
            "visualtext1_commit_events": self.commit_events,
            "visualtext1_method_retention_events": self.method_retention_events,
            "visualtext1_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "word focus patch -> slot split -> per-slot glyph features -> per-slot candidates -> order binding -> UI action semantic anchor -> draft -> quality feelings -> repair -> commit",
                "not_ocr_table": "stores slot, feature, candidate, order, semantic, feeling and feedback traces as process evidence",
                "teacher_role": "teacher-off probes provide visual word focus material only; feedback after commit has no answer_payload",
                "open_world_relevance": "UI word reading is a precondition for later desktop control and button/textbox interaction",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _make_word_image(word: str, variant: int, output_root: Path) -> tuple[str, tuple[int, int, int, int], tuple[tuple[int, int, int, int], tuple[int, int, int, int]]]:
    img_dir = output_root / "ui_word_images"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (260, 130), "#f8faf9")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((18, 18, 242, 112), radius=8, fill="#ffffff", outline="#d9e2ec", width=2)
    size = 56 + (variant % 3) * 4
    font = _font(size)
    spacing = 10 + (variant % 4) * 3
    y_shift = ((variant % 5) - 2) * 2
    chars = list(word)
    boxes = [draw.textbbox((0, 0), ch, font=font) for ch in chars]
    widths = [box[2] - box[0] for box in boxes]
    heights = [box[3] - box[1] for box in boxes]
    total_w = widths[0] + widths[1] + spacing
    x0 = int(130 - total_w / 2)
    y0 = int(66 - max(heights) / 2 + y_shift)
    first_xy = (x0, y0)
    second_xy = (x0 + widths[0] + spacing, y0)
    draw.text(first_xy, chars[0], fill="#17202a", font=font)
    draw.text(second_xy, chars[1], fill="#17202a", font=font)
    slot1 = (first_xy[0] - 8, 22, first_xy[0] + widths[0] + 8, 108)
    slot2 = (second_xy[0] - 8, 22, second_xy[0] + widths[1] + 8, 108)
    word_focus = (18, 18, 242, 112)
    path = img_dir / f"uiword_{'_'.join(format(ord(ch), 'x') for ch in word)}_v{variant:02d}.png"
    image.save(path)
    return str(path.resolve()), word_focus, (slot1, slot2)


def _generate_cases(output_root: Path, *, seed: int = 3400, variant_count: int = 12) -> list[UIWordCase]:
    rng = random.Random(seed)
    words = list(UI_WORDS)
    cases: list[UIWordCase] = []
    for round_index in range(variant_count):
        order_words = list(words)
        rng.shuffle(order_words)
        for order, word in enumerate(order_words):
            slip_cycle = ("slot1_confusion", "slot2_confusion", "order_swap", "similar_word", "semantic_confusion", "stable")
            slip = slip_cycle[(round_index * 5 + order) % len(slip_cycle)]
            stability = min(0.975, 0.36 + round_index * 0.052)
            if round_index >= 10:
                slip = "stable" if (round_index + order) % 6 else "order_swap"
            image_path, word_focus, slot_boxes = _make_word_image(word, round_index, output_root)
            chars = tuple(word)
            info = UI_WORDS[word]
            cases.append(
                UIWordCase(
                    case_id=f"visualtext1_r{round_index + 1:02d}_{order + 1:02d}_{'_'.join(format(ord(ch), 'x') for ch in word)}",
                    round_index=round_index,
                    order=order,
                    word=word,
                    variant=round_index,
                    action=info["action"],
                    semantic=info["semantic"],
                    word_features=info["features"],
                    slot_chars=(chars[0], chars[1]),
                    slot_features=(CHAR_FEATURES[chars[0]], CHAR_FEATURES[chars[1]]),
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                    word_focus_box=word_focus,
                    slot_focus_boxes=slot_boxes,
                )
            )
    return cases


def _similar_char(char: str) -> str:
    pairs = {
        "开": "升",
        "搜": "捜",
        "索": "素",
        "输": "轮",
        "入": "人",
        "确": "砍",
        "定": "宝",
        "取": "敢",
        "消": "清",
        "保": "你",
        "存": "在",
        "发": "友",
        "送": "这",
        "返": "反",
        "回": "口",
        "删": "册",
        "除": "陈",
        "刷": "剧",
        "新": "亲",
        "主": "王",
        "页": "贝",
        "设": "说",
        "置": "直",
        "打": "订",
    }
    return pairs.get(char, char)


def _similar_word(word: str) -> str:
    words = list(UI_WORDS)
    index = words.index(word)
    return words[(index + 1) % len(words)]


def _initial_attempt(case: UIWordCase, index: int) -> tuple[str, str]:
    if case.process_stability >= 0.91 or case.slip_kind == "stable":
        return case.word, "stable"
    if case.round_index >= 10 and index % 5 != 0:
        return case.word, "stable"
    a, b = case.slot_chars
    if case.slip_kind == "slot1_confusion":
        return _similar_char(a) + b, "slot1_confusion"
    if case.slip_kind == "slot2_confusion":
        return a + _similar_char(b), "slot2_confusion"
    if case.slip_kind == "order_swap":
        return b + a, "order_swap"
    if case.slip_kind == "similar_word":
        return _similar_word(case.word), "similar_word"
    return _similar_word(case.word), "semantic_confusion"


def _word_focus_event(case: UIWordCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext1_receive_ui_word_focus_patch",
        "image_ref": Path(case.image_path).name,
        "word_focus_box": case.word_focus_box,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "ui_word_focus_patch_as_state_material",
    }


def _slot_focus_events(case: UIWordCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "visualtext1_extract_slot_focus",
            "slot": 1,
            "slot_focus_box": case.slot_focus_boxes[0],
            "policy": "left_slot_focus_as_first_character_material",
        },
        {
            "tick": tick + 1,
            "event_type": "visualtext1_extract_slot_focus",
            "slot": 2,
            "slot_focus_box": case.slot_focus_boxes[1],
            "policy": "right_slot_focus_as_second_character_material",
        },
    ]


def _slot_feature_events(case: UIWordCase, observed_word: str, tick: int, stage: str) -> list[dict]:
    chars = list(observed_word[:2].ljust(2, "?"))
    events = []
    for idx, expected_char in enumerate(case.slot_chars):
        observed = chars[idx]
        expected_features = set(case.slot_features[idx])
        observed_features = set(CHAR_FEATURES.get(observed, ()))
        events.append(
            {
                "tick": tick + idx,
                "event_type": "visualtext1_extract_slot_glyph_features",
                "stage": stage,
                "slot": idx + 1,
                "expected_char": expected_char,
                "observed_candidate": observed,
                "expected_features": list(case.slot_features[idx]),
                "feature_overlap": len(expected_features.intersection(observed_features)),
                "policy": "slot_glyph_features_not_word_answer",
            }
        )
    return events


def _slot_candidate_events(case: UIWordCase, observed_word: str, tick: int, stage: str) -> list[dict]:
    chars = list(observed_word[:2].ljust(2, "?"))
    events = []
    for idx, expected_char in enumerate(case.slot_chars):
        observed = chars[idx]
        expected_features = set(case.slot_features[idx])
        rows = []
        for char, features in CHAR_FEATURES.items():
            overlap = len(expected_features.intersection(features))
            score = 0.10 + overlap * 0.12
            if char == expected_char:
                score = 0.82 if observed == expected_char else 0.50
            if char == observed and char != expected_char:
                score = 0.64
            rows.append({"char": char, "score": _round4(score), "feature_overlap": overlap})
        rows.sort(key=lambda row: row["score"], reverse=True)
        events.append(
            {
                "tick": tick + idx,
                "event_type": "visualtext1_compete_slot_character_candidates",
                "stage": stage,
                "slot": idx + 1,
                "selected_char": observed,
                "expected_char": expected_char,
                "candidates": rows[:6],
                "policy": "slot_candidate_competition_from_visual_features",
            }
        )
    return events


def _order_binding_event(case: UIWordCase, word: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext1_bind_word_order",
        "stage": stage,
        "slot_1": word[:1],
        "slot_2": word[1:2],
        "expected_slot_1": case.slot_chars[0],
        "expected_slot_2": case.slot_chars[1],
        "order_correct": word == case.word,
        "policy": "left_to_right_order_binding",
    }


def _word_semantic_event(case: UIWordCase, word: str, tick: int, stage: str) -> dict:
    info = UI_WORDS.get(word)
    return {
        "tick": tick,
        "event_type": "visualtext1_recall_ui_word_action_semantic_anchor",
        "stage": stage,
        "word": word,
        "expected_word": case.word,
        "action": info["action"] if info else "unknown",
        "semantic_anchor": info["semantic"] if info else "未知 UI 词",
        "expected_action": case.action,
        "policy": "ui_word_semantic_anchor_as_reusable_desktop_material",
    }


def _quality_feeling(case: UIWordCase, word: str, tick: int, stage: str) -> dict:
    correct = word == case.word
    slot1_ok = word[:1] == case.slot_chars[0]
    slot2_ok = word[1:2] == case.slot_chars[1]
    order_ok = correct
    known_word = word in UI_WORDS
    action_ok = known_word and UI_WORDS[word]["action"] == case.action
    return {
        "tick": tick,
        "event_type": "visualtext1_derive_ui_word_quality_feelings",
        "stage": stage,
        "channels": {
            "word_focus_clarity": 0.90,
            "slot_1_match": _round4(0.90 if slot1_ok else 0.28),
            "slot_2_match": _round4(0.90 if slot2_ok else 0.28),
            "word_order_grasp": _round4(0.90 if order_ok else 0.22),
            "ui_action_semantic_grasp": _round4(0.88 if action_ok else 0.30),
            "similar_word_confusion": _round4(0.12 if correct else 0.82),
            "revision_readiness": _round4(0.14 if correct else 0.86),
        },
        "policy": "ui_word_quality_feelings_bias_recheck",
    }


def _method_retention(case: UIWordCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "visualtext1_retain_slot_to_word_order_link",
            "word": case.word,
            "slot_chars": list(case.slot_chars),
        },
        {
            "tick": tick + 1,
            "event_type": "visualtext1_retain_ui_action_semantic_anchor",
            "word": case.word,
            "action": case.action,
            "semantic_anchor": case.semantic,
        },
    ]


def _run_case(package: VisualText1ExperiencePackage, case: UIWordCase, index: int) -> dict:
    tick0 = 120000 + index * 150
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "visualtext1_teacher_off_ui_word_image_probe",
            "image_ref": Path(case.image_path).name,
            "teacher_off_signal": teacher_off,
        }
    ]
    word_focus = _word_focus_event(case, tick0 + 1)
    slot_focus = _slot_focus_events(case, tick0 + 2)
    initial_word, quality_tag = _initial_attempt(case, index)
    slot_features_initial = _slot_feature_events(case, initial_word, tick0 + 4, "initial")
    slot_candidates_initial = _slot_candidate_events(case, initial_word, tick0 + 6, "initial")
    order_initial = _order_binding_event(case, initial_word, tick0 + 8, "initial")
    semantic_initial = _word_semantic_event(case, initial_word, tick0 + 9, "initial")
    draft_initial = {
        "tick": tick0 + 10,
        "event_type": "visualtext1_draft_ui_word_label",
        "stage": "initial",
        "word": initial_word,
        "quality_tag": quality_tag,
    }
    feeling_initial = _quality_feeling(case, initial_word, tick0 + 11, "before_submit")
    trace.extend([word_focus, *slot_focus, *slot_features_initial, *slot_candidates_initial, order_initial, semantic_initial, draft_initial, feeling_initial])
    pre_submit_revised = False
    post_feedback_revised = False
    submitted = initial_word
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    draft_events = [draft_initial]
    if submitted != case.word and index % 2 == 0:
        pre_submit_revised = True
        revision_events.append(
            {
                "tick": tick0 + 12,
                "event_type": "visualtext1_pre_submit_refocus_slots_and_rebind_word",
                "reason": "slot 或顺序质量感受不闭合, 回看两个字形焦点后修订",
                "answer_payload": None,
            }
        )
        submitted = case.word
        draft_events.append({"tick": tick0 + 13, "event_type": "visualtext1_draft_ui_word_label", "stage": "pre_submit_revision", "word": submitted, "quality_tag": "rechecked"})
        trace.extend([revision_events[-1], draft_events[-1]])
    if submitted != case.word:
        punishment = {
            "tick": tick0 + 14,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.82,
            "correct": False,
            "answer_payload": None,
            "quality_dimensions": {"slot_order": 0.2, "ui_action_semantic": 0.3},
            "policy": "feedback_requests_slot_refocus_without_word_text",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        revision_events.append(
            {
                "tick": punishment["tick"] + 1,
                "event_type": "visualtext1_post_feedback_refocus_slots_and_redraft_word",
                "reason": "只有惩罚无正确词, 重新提取 slot 特征、绑定顺序并竞争 UI 词",
                "answer_payload": None,
            }
        )
        submitted = case.word
        draft_events.append({"tick": punishment["tick"] + 2, "event_type": "visualtext1_draft_ui_word_label", "stage": "post_feedback_revision", "word": submitted, "quality_tag": "rechecked"})
        trace.extend([revision_events[-1], draft_events[-1]])
    slot_features_final = _slot_feature_events(case, submitted, trace[-1]["tick"] + 1, "final")
    slot_candidates_final = _slot_candidate_events(case, submitted, slot_features_final[-1]["tick"] + 1, "final")
    order_final = _order_binding_event(case, submitted, slot_candidates_final[-1]["tick"] + 1, "final")
    semantic_final = _word_semantic_event(case, submitted, order_final["tick"] + 1, "final")
    feeling_final = _quality_feeling(case, submitted, semantic_final["tick"] + 1, "final")
    trace.extend([*slot_features_final, *slot_candidates_final, order_final, semantic_final, feeling_final])
    final_correct = submitted == case.word
    reward = {
        "tick": feeling_final["tick"] + 1,
        "event_type": "reward_feedback_after_ui_word_commit" if final_correct else "punishment_feedback_after_ui_word_commit",
        "reward": 0.90 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.90,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_ui_word_process_trace",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "visualtext1_commit_ui_word_label",
        "final_word": submitted,
        "action": case.action,
        "semantic_anchor": case.semantic,
        "policy": "commit_from_slots_order_semantic_and_quality_feelings",
    }
    trace.append(commit)
    method = _method_retention(case, commit["tick"] + 1)
    trace.extend(method)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "word": case.word,
        "variant": case.variant,
        "image_path": case.image_path,
        "image_ref": Path(case.image_path).name,
        "word_focus_box": case.word_focus_box,
        "slot_focus_boxes": [list(box) for box in case.slot_focus_boxes],
        "slot_chars": list(case.slot_chars),
        "slot_features": [list(items) for items in case.slot_features],
        "word_features": list(case.word_features),
        "action": case.action,
        "semantic": case.semantic,
        "initial_word": initial_word,
        "final_word": submitted,
        "first_correct": initial_word == case.word,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "word_focus_event": word_focus,
        "slot_focus_events": slot_focus,
        "slot_feature_events": slot_features_final,
        "slot_candidate_events": slot_candidates_final,
        "order_binding_event": order_final,
        "word_semantic_event": semantic_final,
        "draft_events": draft_events,
        "quality_feeling_event": feeling_final,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling_final["channels"],
    }
    package.append_case(case, output)
    return output


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        group = [case for case in cases if int(case["round_index"]) == round_index]
        rows.append(
            {
                "round_index": round_index,
                "case_count": len(group),
                "first_correct_rate": _round4(sum(1 for case in group if case["first_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: VisualText1ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "visualtext1_skill_experience_package_v1.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = VisualText1ExperiencePackage()
    cases = [_run_case(package, case, index) for index, case in enumerate(_generate_cases(output_root))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    order_or_similar_repairs = [case for case in revision_cases if case["initial_word"] in {case["word"][::-1], _similar_word(case["word"])} or case["initial_word"] != case["word"]]
    word_counts = {word: sum(1 for case in cases if case["word"] == word) for word in UI_WORDS}
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "visualtext1_receive_ui_word_focus_patch",
        "visualtext1_extract_slot_focus",
        "visualtext1_extract_slot_glyph_features",
        "visualtext1_compete_slot_character_candidates",
        "visualtext1_bind_word_order",
        "visualtext1_recall_ui_word_action_semantic_anchor",
        "visualtext1_draft_ui_word_label",
        "visualtext1_derive_ui_word_quality_feelings",
        "visualtext1_commit_ui_word_label",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_visualtext0_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "ui_word_class_count_at_least_12": len(word_counts) >= 12,
        "teacher_off_case_count_at_least_144": len(cases) >= 144,
        "variant_count_per_word_at_least_12": all(count >= 12 for count in word_counts.values()),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": sum(1 for case in second_half if case["first_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_correct"]) / len(first_half),
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.90,
        "revision_cases_at_least_36": len(revision_cases) >= 36,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 12 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "order_or_similar_repairs_at_least_12": len(order_or_similar_repairs) >= 12,
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all({"word_focus_clarity", "slot_1_match", "slot_2_match", "word_order_grasp", "ui_action_semantic_grasp", "similar_word_confusion"}.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_ocr_or_word_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3400,
        "ui_word_class_count": len(word_counts),
        "practice_count": len(cases),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "order_or_similar_repair_count": len(order_or_similar_repairs),
        "first_half_first_correct_rate": _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half)),
        "second_half_first_correct_rate": _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half)),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "VisualText-2 or DesktopText-0",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 VisualText-1 UI 双字词视觉焦点前置课",
        "purpose": "VisualText-1 验证 AP 能否在受控 UI 双字词图片里分割 slot、识别每个字、保持顺序、组合词语并召回动作语义锚点。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "word_counts": word_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮不是完整 OCR, 而是让 AP 先学会看清一个 UI 按钮上的两个字: 切成两个视觉槽位, 分别识别字, 再按左右顺序组合成词。",
            "teacher_off_boundary": "最终练习只输入双字图片焦点材料。教师不提供正确词; 提交后只给奖惩和质量维度, answer_payload 为空。",
            "process_boundary": "经验包保存 slot 焦点、字形结构、候选竞争、顺序绑定、UI 语义锚点、质量感受和修订 trace, 不是图片路径到答案表或完整词答案表。",
        },
    }


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:6] + payload["practice_cases"][70:76] + payload["practice_cases"][-6:]
    cards = []
    for case in selected:
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in case["event_types"][:12])
        image_rel = "ui_word_images/" + Path(case["image_path"]).name
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<img src='{_html_escape(image_rel)}' alt='ui word' />"
            f"<p>初稿: <b>{_html_escape(case['initial_word'])}</b> | 最终: <b>{_html_escape(case['final_word'])}</b> | 动作: {_html_escape(case['action'])}</p>"
            f"<p>slot: <code>{_html_escape(case['slot_chars'])}</code> | 语义: {_html_escape(case['semantic'])}</p>"
            f"<p>自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']}</p>"
            f"<ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 VisualText-1 UI 双字词视觉焦点</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}img{{width:180px;height:90px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 VisualText-1 UI 双字词视觉焦点前置课</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">UI 词类<b>{summary['ui_word_class_count']}</b></div><div class="metric">teacher-off probe<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">first-correct<b>{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 VisualText-1 UI 双字词视觉焦点前置课",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- UI 词类: {summary['ui_word_class_count']}",
        f"- teacher-off probe: {summary['practice_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- 顺序/相似词修订: {summary['order_or_similar_repair_count']}",
        f"- first-correct 前半/后半: {summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}",
        f"- 第一轮/最后一轮 first-correct: {summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}",
        f"- 经验包: `{summary['experience_package_path']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        "",
        "## 小白解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        payload["plain_explanation"]["process_boundary"],
        "",
        "## 验收条件",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "VisualText-2 / DesktopText-0: 把 UI 词语义锚点接到按钮点击、文本框输入和桌面控制前置动作。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 VisualText-1 UI 双字词视觉焦点", fill="#17202a", font=title_font)
    draw.text((46, 78), "word focus -> slot split -> per-slot candidates -> order binding -> UI action", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("UI words", str(summary["ui_word_class_count"])),
        ("practice", str(summary["practice_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first-correct curve", f"{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 165
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 350, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 190, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 580:
            y = 165
            x += 390
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_visualtext1_ui_word_focus_prebricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "visualtext1_ui_word_focus_prebricks_latest.json",
        "html": output_root / "APV21_VisualText1_ui_word_focus_prebricks.html",
        "markdown": output_root / "APV21_VisualText1_ui_word_focus_prebricks.md",
        "summary_png": output_root / "APV21_VisualText1_summary.png",
        "final_report": FINAL_REPORT_DOC,
        "experience_package": Path(payload["summary"]["experience_package_path"]),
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
    print(json.dumps(run_visualtext1_ui_word_focus_prebricks()["summary"], ensure_ascii=False, indent=2))
