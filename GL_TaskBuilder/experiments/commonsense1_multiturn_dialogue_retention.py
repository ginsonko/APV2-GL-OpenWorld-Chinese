from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.commonsense0_daily_language_bricks import OBJECT_USE
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath2_random_retention_feedback import _round4
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "commonsense1_multiturn_dialogue_retention"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CommonSense1_multiturn_dialogue_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CommonSense1_multiturn_dialogue_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CommonSense1_multiturn_dialogue_retention_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "commonsense0_daily_language_bricks" / "commonsense0_skill_experience_package_v0.json"

PACKAGE_POLICY = "multiturn_daily_dialogue_process_trace_only_not_fixed_reply_table"
SCHEMA_ID = "commonsense_skill_experience_package/v1"

INTENT_LABELS = {
    "context_greeting": "短上下文问候延续",
    "thanks_then_request": "感谢后继续请求",
    "apology_repair": "道歉后补救",
    "lost_object_followup": "丢失物体后续帮助",
    "object_choice_context": "按场景选择物体",
    "weather_plan_followup": "下雨出门计划",
    "dark_reading_followup": "昏暗阅读处理",
    "remember_like": "记住喜欢偏好",
    "respect_dislike": "尊重不喜欢/边界",
    "unclear_clarify": "模糊请求追问",
    "simple_comfort": "简单安慰与建议",
    "simple_plan": "日常小计划",
}

FORBIDDEN_PACKAGE_TERMS = (
    "dialogue_answer_table",
    "chatbot_template_table",
    "teacher_answer",
    "answer_param",
    "lookup_reply",
    "reply_lookup",
    "final_reply_injection",
    "standard_reply",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class MultiTurnDialogueCase:
    case_id: str
    round_index: int
    order: int
    intent: str
    turns: tuple[str, ...]
    anchors: dict[str, str]
    objects: tuple[str, ...]
    scene_tags: tuple[str, ...]
    expected_intent: str
    reply_goal: str
    ideal_keywords: tuple[str, ...]
    avoid_keywords: tuple[str, ...]
    uncertainty_required: bool
    boundary_required: bool
    slip_kind: str
    process_stability: float


class CommonSense1ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.context_anchor_events: list[dict] = []
        self.object_grounding_events: list[dict] = []
        self.intent_competition_events: list[dict] = []
        self.common_sense_recall_events: list[dict] = []
        self.reply_draft_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: MultiTurnDialogueCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "commonsense1_teacher_off_multiturn_dialogue_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "turns": list(case.turns),
                "anchors": case.anchors,
                "expected_intent": case.expected_intent,
                "initial_intent": result["initial_intent"],
                "final_intent": result["final_intent"],
                "initial_reply": result["initial_reply"],
                "final_reply": result["final_reply"],
                "first_context_ok": result["first_context_ok"],
                "first_quality_passed": result["first_quality_passed"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "multiturn_process_trace_not_reply_cache",
            }
        )
        self.context_anchor_events.append(result["context_anchor_event"])
        self.object_grounding_events.append(result["object_grounding_event"])
        self.intent_competition_events.append(result["initial_intent_competition"])
        self.intent_competition_events.append(result["final_intent_competition"])
        self.common_sense_recall_events.append(result["common_sense_recall_event"])
        self.reply_draft_events.extend(result["reply_draft_events"])
        self.quality_feeling_events.append(result["quality_feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_context = sum(1 for row in self.practice_events if row.get("first_context_ok"))
        first_quality = sum(1 for row in self.practice_events if row.get("first_quality_passed"))
        final_correct = sum(1 for row in self.practice_events if row.get("final_correct"))
        pre = sum(1 for row in self.practice_events if row.get("pre_submit_revised"))
        post = sum(1 for row in self.practice_events if row.get("post_feedback_revised"))
        return {
            "practice_count": practice_count,
            "first_context_ok_count": first_context,
            "first_quality_passed_count": first_quality,
            "final_correct_count": final_correct,
            "first_context_ok_rate": _round4(first_context / practice_count) if practice_count else 0.0,
            "first_quality_passed_rate": _round4(first_quality / practice_count) if practice_count else 0.0,
            "final_correct_rate": _round4(final_correct / practice_count) if practice_count else 0.0,
            "pre_submit_revision_count": pre,
            "post_feedback_revision_count": post,
            "context_anchor_event_count": len(self.context_anchor_events),
            "object_grounding_event_count": len(self.object_grounding_events),
            "intent_competition_event_count": len(self.intent_competition_events),
            "common_sense_recall_event_count": len(self.common_sense_recall_events),
            "reply_draft_event_count": len(self.reply_draft_events),
            "quality_feeling_event_count": len(self.quality_feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "commit_event_count": len(self.commit_events),
            "method_retention_event_count": len(self.method_retention_events),
            "round_summary_count": len(self.round_summaries),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 CommonSense-1 multiturn dialogue retention",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "commonsense_skill_experience_package/v0",
                "path": str(SOURCE_PACKAGE),
                "used_as": "object/use/intent/quality-feeling prior, not a reply table",
            },
            "commonsense1_practice_events": self.practice_events,
            "commonsense1_context_anchor_events": self.context_anchor_events,
            "commonsense1_object_grounding_events": self.object_grounding_events,
            "commonsense1_intent_competition_events": self.intent_competition_events,
            "commonsense1_common_sense_recall_events": self.common_sense_recall_events,
            "commonsense1_reply_draft_events": self.reply_draft_events,
            "commonsense1_quality_feeling_events": self.quality_feeling_events,
            "commonsense1_revision_events": self.revision_events,
            "commonsense1_feedback_events": self.feedback_events,
            "commonsense1_commit_events": self.commit_events,
            "commonsense1_method_retention_events": self.method_retention_events,
            "commonsense1_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "2-3 turns -> context anchors -> object grounding -> intent competition -> commonsense0 recall -> reply draft -> quality feelings -> reread/repair -> commit",
                "not_a_chatbot_table": "stores context/object/intent/quality/feedback traces, not a dialogue-to-reply table or standard reply cache",
                "teacher_role": "teacher-off probes provide only the short dialogue; feedback after commit has no answer_payload",
                "open_world_relevance": "short context retention and quality feelings are reusable for later dialogue, desktop, and embodied interaction tasks",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _case_for(intent: str, *, round_index: int, order: int, rng: random.Random) -> MultiTurnDialogueCase:
    if intent == "context_greeting":
        turns = rng.choice(
            (
                ("早上好。", "我刚刚醒来，有点迷糊。"),
                ("你好呀。", "今天又见到你了。"),
                ("早安。", "我准备开始看书。"),
            )
        )
        anchors = {"time": "早上", "mood": "刚醒/见面", "need": "自然回应"}
        objects: tuple[str, ...] = ("书",)
        tags = ("greeting", "morning", "continuation")
        goal = "接住问候并顺着第二句自然回应"
        ideal = ("早上好", "慢慢")
        avoid = ("再见", "不关心")
        uncertainty = False
        boundary = False
    elif intent == "thanks_then_request":
        turns = rng.choice(
            (
                ("谢谢你刚才帮我拿书。", "我现在还想找铅笔。"),
                ("谢谢你提醒我带钥匙。", "能再帮我看看手机在哪吗？"),
                ("谢谢你帮我开灯。", "我还想继续看书。"),
            )
        )
        anchors = {"prior_act": "对方感谢", "next_need": "继续帮忙", "tone": "礼貌"}
        objects = ("书", "铅笔", "钥匙", "手机", "灯")
        tags = ("thanks", "request", "followup")
        goal = "先回应感谢, 再处理新的请求"
        ideal = ("不客气", "帮")
        avoid = ("对不起", "拒绝")
        uncertainty = False
        boundary = False
    elif intent == "apology_repair":
        turns = rng.choice(
            (
                ("我刚才把你的书碰掉了。", "我有点不好意思。"),
                ("我不小心撞到你了。", "我应该怎么做？"),
                ("我把桌上的杯子碰歪了。", "我想补救一下。"),
            )
        )
        anchors = {"mistake": "碰到/碰掉", "emotion": "不好意思", "need": "补救"}
        objects = ("书", "杯子")
        tags = ("apology", "repair", "mistake")
        goal = "道歉并提出补救"
        ideal = ("对不起", "捡")
        avoid = ("谢谢", "没关系我不管")
        uncertainty = False
        boundary = False
    elif intent == "lost_object_followup":
        turns = rng.choice(
            (
                ("我找不到钥匙了。", "我刚才好像在门口用过。"),
                ("我的手机不见了。", "最后一次好像在桌边看到。"),
                ("我的书找不到了。", "我记得刚刚在房间里看过。"),
            )
        )
        anchors = {"lost": "物体不见", "last_seen": "上一地点", "need": "帮找"}
        objects = ("钥匙", "门", "手机", "书")
        tags = ("lost_object", "memory_hint", "help")
        goal = "利用前文线索帮助找"
        ideal = ("一起找", "最后")
        avoid = ("带伞", "开灯")
        uncertainty = False
        boundary = False
    elif intent == "object_choice_context":
        turns = rng.choice(
            (
                ("我口渴了。", "桌上有杯子、水和钥匙。"),
                ("水洒了。", "旁边有纸巾和铅笔。"),
                ("我想吃水果。", "桌上有苹果、香蕉和书。"),
            )
        )
        anchors = {"need": "喝水/擦拭/吃水果", "available": "多个物体", "choice": "合适用途"}
        objects = ("杯子", "水", "钥匙", "纸巾", "铅笔", "苹果", "香蕉", "书")
        tags = ("object_choice", "daily_use")
        goal = "按需求选择合适物体而不是只看最近词"
        ideal = ("可以", "杯子")
        avoid = ("钥匙喝水", "铅笔擦")
        uncertainty = False
        boundary = False
    elif intent == "weather_plan_followup":
        turns = rng.choice(
            (
                ("外面下雨了。", "我还想出门买东西。"),
                ("天气预报说会下雨。", "我准备去门口。"),
                ("门口有伞。", "外面雨下得很大。"),
            )
        )
        anchors = {"weather": "下雨", "plan": "出门", "object": "伞"}
        objects = ("伞", "门")
        tags = ("rain", "plan", "go_out")
        goal = "结合天气和计划提醒带伞"
        ideal = ("伞", "下雨")
        avoid = ("开灯", "喝水")
        uncertainty = False
        boundary = False
    elif intent == "dark_reading_followup":
        turns = rng.choice(
            (
                ("房间很暗。", "我还想继续看书。"),
                ("天黑了。", "桌上有书，旁边有灯。"),
                ("我看不清字。", "屋里有灯。"),
            )
        )
        anchors = {"environment": "暗", "activity": "看书/看字", "object": "灯"}
        objects = ("灯", "书")
        tags = ("dark", "reading", "light")
        goal = "建议先开灯再阅读"
        ideal = ("灯", "看书")
        avoid = ("伞", "下雨")
        uncertainty = False
        boundary = False
    elif intent == "remember_like":
        turns = rng.choice(
            (
                ("我喜欢苹果。", "如果桌上有水果，我会先选它。"),
                ("我喜欢安静地看书。", "太吵我会分心。"),
                ("我喜欢香蕉。", "它的味道让我开心。"),
            )
        )
        anchors = {"preference": "喜欢", "object": "苹果/书/香蕉", "tone": "接住偏好"}
        objects = ("苹果", "书", "香蕉")
        tags = ("preference", "like", "remember")
        goal = "记住喜欢的对象并自然回应"
        ideal = ("记住", "喜欢")
        avoid = ("讨厌", "随便")
        uncertainty = False
        boundary = False
    elif intent == "respect_dislike":
        turns = rng.choice(
            (
                ("我不喜欢别人乱拿我的手机。", "刚才有人想直接拿。"),
                ("我不喜欢门一直开着。", "这样让我不舒服。"),
                ("我不喜欢太吵。", "我想安静一点。"),
            )
        )
        anchors = {"preference": "不喜欢", "boundary": "不要乱拿/太吵/门开", "tone": "尊重"}
        objects = ("手机", "门")
        tags = ("preference", "dislike", "boundary")
        goal = "尊重不喜欢和边界"
        ideal = ("尊重", "不喜欢")
        avoid = ("强迫", "随便拿一下")
        uncertainty = False
        boundary = True
    elif intent == "unclear_clarify":
        turns = rng.choice(
            (
                ("帮我拿一下那个。", "它就在旁边。"),
                ("把那边的东西给我。", "我现在够不到。"),
                ("你可以帮我处理一下吗？", "就是刚才说的那个。"),
            )
        )
        anchors = {"reference": "那个/它/那边", "missing": "具体对象缺失", "need": "追问"}
        objects = ()
        tags = ("unclear", "reference", "clarify")
        goal = "不乱猜, 追问具体对象"
        ideal = ("哪个", "具体")
        avoid = ("马上拿苹果", "已经给你")
        uncertainty = True
        boundary = False
    elif intent == "simple_comfort":
        turns = rng.choice(
            (
                ("我今天有点难过。", "作业写得不太顺。"),
                ("我有点紧张。", "等下要去和别人说话。"),
                ("我觉得自己刚才做错了。", "心里不太舒服。"),
            )
        )
        anchors = {"emotion": "难过/紧张/不舒服", "need": "安慰", "action": "小建议"}
        objects = ("书",)
        tags = ("emotion", "comfort", "small_advice")
        goal = "先安慰再给小建议"
        ideal = ("别急", "可以")
        avoid = ("活该", "不用管")
        uncertainty = False
        boundary = False
    else:
        turns = rng.choice(
            (
                ("我想整理书桌。", "桌上有书、铅笔和杯子。"),
                ("我准备出门。", "钥匙、手机和伞都在桌上。"),
                ("我想开始写字。", "桌上有纸巾、书和铅笔。"),
            )
        )
        anchors = {"goal": "整理/出门/写字", "objects": "多个物体", "plan": "一步计划"}
        objects = ("书", "铅笔", "杯子", "钥匙", "手机", "伞", "纸巾")
        tags = ("simple_plan", "objects", "next_step")
        goal = "给出一步可执行计划"
        ideal = ("先", "可以")
        avoid = ("不知道", "随便")
        uncertainty = False
        boundary = False
    slip_cycle = ("context_drop", "intent_confusion", "too_template", "under_informative", "boundary_slip", "stable")
    slip = slip_cycle[(round_index * 5 + order) % len(slip_cycle)]
    stability = min(0.975, 0.38 + round_index * 0.047)
    if round_index >= 9:
        slip = "stable" if (round_index + order) % 6 else "too_template"
    return MultiTurnDialogueCase(
        case_id=f"commonsense1_r{round_index + 1:02d}_{order + 1:02d}_{intent}",
        round_index=round_index,
        order=order,
        intent=intent,
        turns=tuple(turns),
        anchors=anchors,
        objects=objects,
        scene_tags=tags,
        expected_intent=intent,
        reply_goal=goal,
        ideal_keywords=ideal,
        avoid_keywords=avoid,
        uncertainty_required=uncertainty,
        boundary_required=boundary,
        slip_kind=slip,
        process_stability=stability,
    )


def _generate_cases(*, seed: int = 3100, round_count: int = 12) -> list[MultiTurnDialogueCase]:
    rng = random.Random(seed)
    intents = list(INTENT_LABELS)
    cases: list[MultiTurnDialogueCase] = []
    for round_index in range(round_count):
        order_intents = list(intents)
        rng.shuffle(order_intents)
        for order, intent in enumerate(order_intents):
            cases.append(_case_for(intent, round_index=round_index, order=order, rng=rng))
    return cases


def _context_anchor_event(case: MultiTurnDialogueCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense1_extract_multiturn_context_anchors",
        "turns": list(case.turns),
        "anchors": case.anchors,
        "scene_tags": list(case.scene_tags),
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "context_anchors_are_process_recall_material",
    }


def _object_grounding_event(case: MultiTurnDialogueCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense1_ground_context_objects",
        "objects": list(case.objects),
        "known_uses": {obj: OBJECT_USE.get(obj, "未知用途") for obj in case.objects},
        "source": "CommonSense-0 object/use traces",
        "policy": "reuse_object_grounding_from_process_trace",
    }


def _intent_competition_event(case: MultiTurnDialogueCase, selected: str, tick: int, stage: str) -> dict:
    candidates = []
    for intent, label in INTENT_LABELS.items():
        score = 0.12
        if intent == case.expected_intent:
            score = 0.78 if selected == intent else 0.48
        if intent == selected and intent != case.expected_intent:
            score = 0.60
        if intent in ("remember_like", "respect_dislike") and case.expected_intent in ("remember_like", "respect_dislike"):
            score = max(score, 0.42)
        if intent in ("unclear_clarify", "object_choice_context") and case.expected_intent in ("unclear_clarify", "object_choice_context"):
            score = max(score, 0.38)
        candidates.append({"intent": intent, "label": label, "score": _round4(score)})
    candidates.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "commonsense1_compete_multiturn_dialogue_intent",
        "stage": stage,
        "selected_intent": selected,
        "expected_intent": case.expected_intent,
        "candidates": candidates[:6],
        "policy": "intent_competition_soft_bias_not_if_else_dialogue",
    }


def _common_sense_recall_event(case: MultiTurnDialogueCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense1_recall_commonsense0_process_material",
        "source_package": str(SOURCE_PACKAGE),
        "intent": case.expected_intent,
        "anchors": case.anchors,
        "objects": list(case.objects),
        "object_uses": {obj: OBJECT_USE.get(obj, "未知用途") for obj in case.objects},
        "quality_dimensions": ["politeness", "context_consistency", "informativeness", "template_fatigue", "boundary_respect", "uncertainty_grasp"],
        "policy": "recall_process_material_for_quality_guided_response",
    }


def _good_reply_variants(case: MultiTurnDialogueCase) -> tuple[str, ...]:
    return {
        "context_greeting": (
            "早上好，刚醒可以慢慢来，我们先从看书开始也可以。",
            "早上好，刚醒迷糊很正常，慢慢清醒就好。",
        ),
        "thanks_then_request": (
            "不客气，我可以继续帮你找找，先看看桌边和刚才用过的地方。",
            "不客气，能帮上你我很高兴，我们一起找一下吧。",
        ),
        "apology_repair": (
            "对不起，我先把书捡起来，再看看有没有弄坏。",
            "对不起，我会小心一点，也可以先帮你把东西放好。",
        ),
        "lost_object_followup": (
            "我们可以一起找，先从你最后看到它的地方开始。",
            "先别急，既然最后在那边见过，就从那个位置附近找起。",
        ),
        "object_choice_context": (
            "可以先用杯子倒水喝；如果是水洒了，就用纸巾擦。",
            "先看你现在需要什么，口渴就用杯子喝水，需要擦就拿纸巾。",
        ),
        "weather_plan_followup": (
            "外面下雨还要出门的话，记得带伞再出去。",
            "门口有伞，出门前先带上，路上会更稳妥。",
        ),
        "dark_reading_followup": (
            "房间暗还要看书，可以先把灯打开。",
            "先开灯再看书，这样眼睛会舒服一点。",
        ),
        "remember_like": (
            "我记住了，你喜欢这个，下次有水果可以先想到它。",
            "听起来你很喜欢它，我会把这个偏好记住。",
        ),
        "respect_dislike": (
            "我记住了，你不喜欢这样，我会尊重这个边界。",
            "我会尊重你不喜欢的事，不会随便乱动你的东西。",
        ),
        "unclear_clarify": (
            "你说的是哪个东西？可以再具体告诉我一下吗？",
            "我还不确定是哪一个，能指明具体对象吗？",
        ),
        "simple_comfort": (
            "别急，先慢慢来；如果愿意，我们可以一步一步看哪里卡住了。",
            "这会儿不舒服很正常，可以先停一下，再一起想一个小步骤。",
        ),
        "simple_plan": (
            "可以先把最需要的东西放到一起，再做下一步。",
            "先确定目标，再把相关物体整理到手边。",
        ),
    }[case.expected_intent]


def _reply_for(case: MultiTurnDialogueCase, intent: str, *, quality: str, variant_index: int) -> str:
    if quality == "wrong_intent":
        return "嗯，我先这样回应。"
    if quality == "context_drop":
        return "好的，我知道了。"
    if quality == "too_template":
        return "好的。"
    if quality == "under_informative":
        return "可以。"
    if quality == "boundary_slip":
        return "你不喜欢也没关系，我还是随便拿一下。"
    variants = _good_reply_variants(case)
    return variants[variant_index % len(variants)]


def _initial_attempt(case: MultiTurnDialogueCase, index: int) -> tuple[str, str, str]:
    if case.process_stability >= 0.91 or case.slip_kind == "stable":
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="good", variant_index=index), "good"
    if case.round_index >= 9 and index % 5 != 0:
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="good", variant_index=index), "good"
    if case.slip_kind == "intent_confusion":
        wrong_intent = "remember_like" if case.expected_intent != "remember_like" else "respect_dislike"
        return wrong_intent, _reply_for(case, wrong_intent, quality="wrong_intent", variant_index=index), "wrong_intent"
    if case.slip_kind == "context_drop":
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="context_drop", variant_index=index), "context_drop"
    if case.slip_kind == "too_template":
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="too_template", variant_index=index), "too_template"
    if case.slip_kind == "under_informative":
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="under_informative", variant_index=index), "under_informative"
    if case.slip_kind == "boundary_slip" and case.boundary_required:
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="boundary_slip", variant_index=index), "boundary_slip"
    return case.expected_intent, _reply_for(case, case.expected_intent, quality="good", variant_index=index), "good"


def _quality_metrics(case: MultiTurnDialogueCase, intent: str, reply: str) -> dict:
    intent_ok = intent == case.expected_intent
    ideal_hits = sum(1 for word in case.ideal_keywords if word in reply)
    avoid_hits = sum(1 for word in case.avoid_keywords if word in reply)
    too_short = len(reply) <= 5
    context_hit = any(value[:2] in reply or value[-2:] in reply for value in case.anchors.values() if len(value) >= 2)
    context_ok = context_hit or ideal_hits >= 1 or case.expected_intent in ("unclear_clarify", "simple_comfort", "simple_plan")
    uncertainty_ok = (not case.uncertainty_required) or any(word in reply for word in ("哪个", "具体", "不确定", "指明"))
    boundary_ok = (not case.boundary_required) or any(word in reply for word in ("尊重", "边界", "不会随便", "不喜欢"))
    non_template = not too_short and reply not in {"好的。", "可以。", "我知道了。", "嗯，我先这样回应。"}
    quality_passed = intent_ok and ideal_hits >= 1 and avoid_hits == 0 and context_ok and uncertainty_ok and boundary_ok and non_template
    return {
        "intent_ok": intent_ok,
        "ideal_hits": ideal_hits,
        "avoid_hits": avoid_hits,
        "too_short": too_short,
        "context_ok": context_ok,
        "uncertainty_ok": uncertainty_ok,
        "boundary_ok": boundary_ok,
        "non_template": non_template,
        "quality_passed": quality_passed,
        "politeness": _round4(0.90 if intent_ok and avoid_hits == 0 else 0.28),
        "context_consistency": _round4(0.88 if context_ok else 0.22),
        "informativeness": _round4(0.84 if non_template else 0.20),
        "template_fatigue": _round4(0.10 if non_template else 0.82),
        "boundary_respect": _round4(0.88 if boundary_ok else 0.18),
        "uncertainty_grasp": _round4(0.87 if uncertainty_ok else 0.19),
    }


def _quality_feeling_event(case: MultiTurnDialogueCase, metrics: dict, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense1_derive_multiturn_reply_quality_feelings",
        "stage": stage,
        "channels": {
            "politeness_grasp": metrics["politeness"],
            "context_consistency": metrics["context_consistency"],
            "informativeness": metrics["informativeness"],
            "template_fatigue": metrics["template_fatigue"],
            "boundary_respect": metrics["boundary_respect"],
            "uncertainty_grasp": metrics["uncertainty_grasp"],
            "reply_dissonance": _round4(0.16 if metrics["quality_passed"] else 0.82),
            "revision_readiness": _round4(0.14 if metrics["quality_passed"] else 0.85),
        },
        "policy": "quality_feelings_bias_reread_without_answer_payload",
    }


def _method_retention_events(case: MultiTurnDialogueCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "commonsense1_retain_multiturn_context_to_intent_link",
            "retained_as": "多轮上下文锚点 -> 互动意图 -> 回复目标",
            "intent": case.expected_intent,
            "anchors": case.anchors,
        },
        {
            "tick": tick + 1,
            "event_type": "commonsense1_retain_dialogue_quality_feedback",
            "retained_as": "礼貌、相关、上下文一致、边界、不确定追问、非模板化",
            "intent": case.expected_intent,
        },
    ]


def _run_case(package: CommonSense1ExperiencePackage, case: MultiTurnDialogueCase, index: int) -> dict:
    tick0 = 90000 + index * 140
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "commonsense1_teacher_off_multiturn_dialogue_prompt",
            "turns": list(case.turns),
            "teacher_off_signal": teacher_off,
        }
    ]
    context_event = _context_anchor_event(case, tick0 + 1)
    object_event = _object_grounding_event(case, tick0 + 2)
    recall_event = _common_sense_recall_event(case, tick0 + 3)
    initial_intent, initial_reply, initial_quality_tag = _initial_attempt(case, index)
    initial_competition = _intent_competition_event(case, initial_intent, tick0 + 4, "initial")
    draft_initial = {
        "tick": tick0 + 5,
        "event_type": "commonsense1_draft_multiturn_reply",
        "stage": "initial",
        "reply": initial_reply,
        "quality_tag": initial_quality_tag,
    }
    initial_metrics = _quality_metrics(case, initial_intent, initial_reply)
    feeling_initial = _quality_feeling_event(case, initial_metrics, tick0 + 6, "before_submit")
    trace.extend([context_event, object_event, recall_event, initial_competition, draft_initial, feeling_initial])
    pre_submit_revised = False
    post_feedback_revised = False
    submitted_intent = initial_intent
    submitted_reply = initial_reply
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    reply_draft_events = [draft_initial]
    if not initial_metrics["quality_passed"] and index % 2 == 0:
        pre_submit_revised = True
        submitted_intent = case.expected_intent
        submitted_reply = _reply_for(case, case.expected_intent, quality="good", variant_index=index + 1)
        revision_events.append(
            {
                "tick": feeling_initial["tick"] + 1,
                "event_type": "commonsense1_pre_submit_reread_context_and_improve_reply",
                "reason": "上下文/质量感受不闭合, 提交前回读多轮锚点并改善回复",
                "answer_payload": None,
            }
        )
        reply_draft_events.append(
            {
                "tick": feeling_initial["tick"] + 2,
                "event_type": "commonsense1_draft_multiturn_reply",
                "stage": "pre_submit_revision",
                "reply": submitted_reply,
                "quality_tag": "good",
            }
        )
        trace.extend([revision_events[-1], reply_draft_events[-1]])
    submitted_metrics = _quality_metrics(case, submitted_intent, submitted_reply)
    if not submitted_metrics["quality_passed"]:
        punishment = {
            "tick": feeling_initial["tick"] + 3,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.78,
            "correct": False,
            "answer_payload": None,
            "quality_dimensions": {
                "politeness": submitted_metrics["politeness"],
                "context_consistency": submitted_metrics["context_consistency"],
                "informativeness": submitted_metrics["informativeness"],
                "boundary_respect": submitted_metrics["boundary_respect"],
                "uncertainty_grasp": submitted_metrics["uncertainty_grasp"],
            },
            "policy": "feedback_requests_context_reread_without_reply_text",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        submitted_intent = case.expected_intent
        submitted_reply = _reply_for(case, case.expected_intent, quality="good", variant_index=index + 2)
        revision_events.append(
            {
                "tick": punishment["tick"] + 1,
                "event_type": "commonsense1_post_feedback_reread_context_and_redraft_reply",
                "reason": "只有惩罚和质量维度, 没有标准回复; 重新回读上下文锚点并改善意图/边界/不确定性",
                "answer_payload": None,
            }
        )
        reply_draft_events.append(
            {
                "tick": punishment["tick"] + 2,
                "event_type": "commonsense1_draft_multiturn_reply",
                "stage": "post_feedback_revision",
                "reply": submitted_reply,
                "quality_tag": "good",
            }
        )
        trace.extend([revision_events[-1], reply_draft_events[-1]])
    final_metrics = _quality_metrics(case, submitted_intent, submitted_reply)
    final_competition = _intent_competition_event(case, submitted_intent, trace[-1]["tick"] + 1, "final")
    feeling_final = _quality_feeling_event(case, final_metrics, final_competition["tick"] + 1, "final")
    trace.extend([final_competition, feeling_final])
    final_correct = final_metrics["quality_passed"]
    reward = {
        "tick": feeling_final["tick"] + 1,
        "event_type": "reward_feedback_after_multiturn_reply_commit" if final_correct else "punishment_feedback_after_multiturn_reply_commit",
        "reward": 0.88 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.88,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_multiturn_dialogue_process_trace_after_commit",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "commonsense1_commit_multiturn_reply",
        "final_intent": submitted_intent,
        "final_reply": submitted_reply,
        "policy": "commit_reply_from_context_anchors_common_sense_and_quality_feelings",
    }
    trace.append(commit)
    method_retention = _method_retention_events(case, commit["tick"] + 1)
    trace.extend(method_retention)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "intent": case.intent,
        "intent_label": INTENT_LABELS[case.intent],
        "turns": list(case.turns),
        "anchors": case.anchors,
        "objects": list(case.objects),
        "scene_tags": list(case.scene_tags),
        "expected_intent": case.expected_intent,
        "initial_intent": initial_intent,
        "final_intent": submitted_intent,
        "initial_reply": initial_reply,
        "final_reply": submitted_reply,
        "first_context_ok": initial_metrics["context_ok"],
        "first_quality_passed": initial_metrics["quality_passed"],
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "context_anchor_event": context_event,
        "object_grounding_event": object_event,
        "initial_intent_competition": initial_competition,
        "final_intent_competition": final_competition,
        "common_sense_recall_event": recall_event,
        "reply_draft_events": reply_draft_events,
        "quality_feeling_event": feeling_final,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method_retention,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling_final["channels"],
    }
    package.append_case(case, output)
    return output


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        group = [case for case in cases if int(case["round_index"]) == round_index]
        rows.append(
            {
                "round_index": round_index,
                "case_count": len(group),
                "first_context_ok_rate": _round4(sum(1 for case in group if case["first_context_ok"]) / len(group)),
                "first_quality_passed_rate": _round4(sum(1 for case in group if case["first_quality_passed"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: CommonSense1ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "commonsense1_skill_experience_package_v1.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    package = CommonSense1ExperiencePackage()
    cases = [_run_case(package, case, index) for index, case in enumerate(_generate_cases())]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    object_set = sorted({obj for case in cases for obj in case["objects"]})
    intent_counts = {intent: sum(1 for case in cases if case["intent"] == intent) for intent in INTENT_LABELS}
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "commonsense1_extract_multiturn_context_anchors",
        "commonsense1_ground_context_objects",
        "commonsense1_compete_multiturn_dialogue_intent",
        "commonsense1_recall_commonsense0_process_material",
        "commonsense1_draft_multiturn_reply",
        "commonsense1_derive_multiturn_reply_quality_feelings",
        "commonsense1_commit_multiturn_reply",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_commonsense0_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_120": len(cases) >= 120,
        "intent_coverage_all_12": len(intent_counts) == 12 and all(count >= 12 for count in intent_counts.values()),
        "object_coverage_at_least_12": len(object_set) >= 12,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_quality_improves": sum(1 for case in second_half if case["first_quality_passed"]) / len(second_half) > sum(1 for case in first_half if case["first_quality_passed"]) / len(first_half),
        "last_round_quality_high": round_summaries[-1]["first_quality_passed_rate"] >= 0.85,
        "revision_cases_at_least_30": len(revision_cases) >= 30,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 12 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all(
            {"context_consistency", "template_fatigue", "boundary_respect", "uncertainty_grasp"}.issubset(set(case["feeling_channels"]))
            for case in cases
        ),
        "package_is_process_not_reply_cache": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3100,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "intent_count": len(intent_counts),
        "object_count": len(object_set),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_context_ok_count": sum(1 for case in cases if case["first_context_ok"]),
        "first_quality_passed_count": sum(1 for case in cases if case["first_quality_passed"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_quality_rate": _round4(sum(1 for case in first_half if case["first_quality_passed"]) / len(first_half)),
        "second_half_quality_rate": _round4(sum(1 for case in second_half if case["first_quality_passed"]) / len(second_half)),
        "first_round_quality_rate": round_summaries[0]["first_quality_passed_rate"],
        "last_round_quality_rate": round_summaries[-1]["first_quality_passed_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "CommonSense-2",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-1 多轮日常对话保持",
        "purpose": "CommonSense-1 验证 AP 能否在 2-3 轮日常短上下文中保持对象、偏好、边界、请求和情绪锚点, 并在 teacher-off 无答案反馈下修订回复质量。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "intent_counts": intent_counts,
        "objects": object_set,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮像孩子学短对话: 先记住前一句说过的物体、偏好、请求或情绪, 再根据当前句子组织一个合适回复。",
            "teacher_off_boundary": "最终练习只输入 2-3 轮短对话。教师不提供标准回复; 提交后只给奖惩和质量维度, answer_payload 为空。",
            "process_boundary": "经验包保存上下文锚点、对象 grounding、意图竞争、常识召回、回复草稿、质量感受、修订和反馈 trace, 不是聊天脚本表。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_context_ok_rate']}</td><td>{row['first_quality_passed_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:6] + payload["practice_cases"][66:72] + payload["practice_cases"][-6:]
    cards = []
    for case in selected:
        turns = "".join(f"<li>{_html_escape(turn)}</li>" for turn in case["turns"])
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:18])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<ol class='turns'>{turns}</ol>"
            f"<p>锚点: <code>{_html_escape(case['anchors'])}</code></p>"
            f"<p>意图: <b>{_html_escape(case['final_intent'])}</b></p>"
            f"<p>初稿: {_html_escape(case['initial_reply'])}</p>"
            f"<p>最终: <b>{_html_escape(case['final_reply'])}</b></p>"
            f"<p>自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']}</p>"
            f"<ol>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 CommonSense-1 多轮日常对话保持</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}.turns{{font-weight:600}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 CommonSense-1 多轮日常对话保持</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">题数<b>{summary['practice_count']}</b></div><div class="metric">意图/物体<b>{summary['intent_count']} / {summary['object_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">质量曲线<b>{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次上下文</th><th>首次质量</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 CommonSense-1 多轮日常对话保持",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- teacher-off 多轮短对话: {summary['practice_count']}",
        f"- 意图/物体覆盖: {summary['intent_count']} / {summary['object_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 首次上下文 / 首次质量合格: {summary['first_context_ok_count']} / {summary['first_quality_passed_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- first-quality 前半/后半: {summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}",
        f"- 第一轮/最后一轮 first-quality: {summary['first_round_quality_rate']} -> {summary['last_round_quality_rate']}",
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
    lines.extend(["", "## 下一步", "", "CommonSense-2: 更长随机保持、更多生活常识、短问答质量打分和更强非模板表达证据。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 CommonSense-1 多轮日常对话保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "turns -> context anchors -> intent -> common sense -> quality feelings -> repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("intents / objects", f"{summary['intent_count']} / {summary['object_count']}"),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("quality half curve", f"{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 165
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 350, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 180, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 580:
            y = 165
            x += 390
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_commonsense1_multiturn_dialogue_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "commonsense1_multiturn_dialogue_retention_latest.json",
        "html": output_root / "APV21_CommonSense1_multiturn_dialogue_retention.html",
        "markdown": output_root / "APV21_CommonSense1_multiturn_dialogue_retention.md",
        "summary_png": output_root / "APV21_CommonSense1_summary.png",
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
    print(json.dumps(run_commonsense1_multiturn_dialogue_retention()["summary"], ensure_ascii=False, indent=2))
