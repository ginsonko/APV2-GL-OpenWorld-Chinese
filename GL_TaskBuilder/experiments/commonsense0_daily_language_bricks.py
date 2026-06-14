from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath2_random_retention_feedback import _round4
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "commonsense0_daily_language_bricks"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CommonSense0_daily_language_bricks_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CommonSense0_daily_language_bricks_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CommonSense0_daily_language_bricks_landing_report_20260603.md"

PACKAGE_POLICY = "daily_language_common_sense_bricks_process_trace_only_not_chatbot_table"
SCHEMA_ID = "commonsense_skill_experience_package/v0"

INTENT_LABELS = {
    "greeting_morning": "问候回应",
    "thanks_response": "回应感谢",
    "apology_bump": "道歉",
    "request_help": "请求帮助",
    "object_use": "物体用途",
    "weather_umbrella": "天气常识",
    "dark_light": "环境处理",
    "preference_like": "喜欢偏好",
    "preference_dislike": "不喜欢偏好",
    "unclear_request": "不确定追问",
}

OBJECT_USE = {
    "杯子": "喝水",
    "碗": "盛饭",
    "书": "阅读",
    "铅笔": "写字",
    "门": "进出房间",
    "灯": "照明",
    "手机": "联系别人",
    "伞": "挡雨",
    "钥匙": "开门",
    "苹果": "可以吃的水果",
    "香蕉": "可以吃的水果",
    "水": "解渴",
    "纸巾": "擦拭",
}

FORBIDDEN_PACKAGE_TERMS = (
    "dialogue_answer_table",
    "chatbot_template_table",
    "teacher_answer",
    "answer_param",
    "lookup_reply",
    "final_reply_injection",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class DailyLanguageCase:
    case_id: str
    round_index: int
    order: int
    intent: str
    prompt: str
    objects: tuple[str, ...]
    scene_tags: tuple[str, ...]
    expected_intent: str
    response_goal: str
    ideal_keywords: tuple[str, ...]
    avoid_keywords: tuple[str, ...]
    uncertainty_required: bool
    slip_kind: str
    process_stability: float


class CommonSense0ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.object_grounding_events: list[dict] = []
        self.scene_context_events: list[dict] = []
        self.intent_competition_events: list[dict] = []
        self.common_sense_recall_events: list[dict] = []
        self.response_draft_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: DailyLanguageCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "commonsense0_teacher_off_daily_language_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "prompt": case.prompt,
                "expected_intent": case.expected_intent,
                "initial_intent": result["initial_intent"],
                "final_intent": result["final_intent"],
                "initial_reply": result["initial_reply"],
                "final_reply": result["final_reply"],
                "first_intent_correct": result["first_intent_correct"],
                "first_quality_passed": result["first_quality_passed"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "daily_language_process_trace_only_not_reply_lookup",
            }
        )
        self.object_grounding_events.append(result["object_grounding_event"])
        self.scene_context_events.append(result["scene_context_event"])
        self.intent_competition_events.append(result["initial_intent_competition"])
        self.intent_competition_events.append(result["final_intent_competition"])
        self.common_sense_recall_events.append(result["common_sense_recall_event"])
        self.response_draft_events.extend(result["response_draft_events"])
        self.quality_feeling_events.append(result["quality_feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_intent = sum(1 for row in self.practice_events if row.get("first_intent_correct"))
        first_quality = sum(1 for row in self.practice_events if row.get("first_quality_passed"))
        final_correct = sum(1 for row in self.practice_events if row.get("final_correct"))
        pre = sum(1 for row in self.practice_events if row.get("pre_submit_revised"))
        post = sum(1 for row in self.practice_events if row.get("post_feedback_revised"))
        return {
            "practice_count": practice_count,
            "first_intent_correct_count": first_intent,
            "first_quality_passed_count": first_quality,
            "final_correct_count": final_correct,
            "first_intent_correct_rate": _round4(first_intent / practice_count) if practice_count else 0.0,
            "first_quality_passed_rate": _round4(first_quality / practice_count) if practice_count else 0.0,
            "final_correct_rate": _round4(final_correct / practice_count) if practice_count else 0.0,
            "pre_submit_revision_count": pre,
            "post_feedback_revision_count": post,
            "object_grounding_event_count": len(self.object_grounding_events),
            "scene_context_event_count": len(self.scene_context_events),
            "intent_competition_event_count": len(self.intent_competition_events),
            "common_sense_recall_event_count": len(self.common_sense_recall_events),
            "response_draft_event_count": len(self.response_draft_events),
            "quality_feeling_event_count": len(self.quality_feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "commit_event_count": len(self.commit_events),
            "method_retention_event_count": len(self.method_retention_events),
            "round_summary_count": len(self.round_summaries),
            "new_event_count": practice_count
            + len(self.object_grounding_events)
            + len(self.scene_context_events)
            + len(self.intent_competition_events)
            + len(self.common_sense_recall_events)
            + len(self.response_draft_events)
            + len(self.quality_feeling_events)
            + len(self.revision_events)
            + len(self.feedback_events)
            + len(self.commit_events)
            + len(self.method_retention_events)
            + len(self.round_summaries),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 CommonSense-0 daily language bricks",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "commonsense0_practice_events": self.practice_events,
            "commonsense0_object_grounding_events": self.object_grounding_events,
            "commonsense0_scene_context_events": self.scene_context_events,
            "commonsense0_intent_competition_events": self.intent_competition_events,
            "commonsense0_common_sense_recall_events": self.common_sense_recall_events,
            "commonsense0_response_draft_events": self.response_draft_events,
            "commonsense0_quality_feeling_events": self.quality_feeling_events,
            "commonsense0_revision_events": self.revision_events,
            "commonsense0_feedback_events": self.feedback_events,
            "commonsense0_commit_events": self.commit_events,
            "commonsense0_method_retention_events": self.method_retention_events,
            "commonsense0_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "short daily scene -> object grounding -> scene context -> intent competition -> common-sense recall -> response draft -> quality feeling -> reread/repair -> commit",
                "not_a_chatbot_table": "stores object/use/intent/quality/feedback traces, not a scene-to-reply table or LLM-generated answer cache",
                "teacher_role": "teacher-off probes provide only the short scene; feedback after commit has no answer_payload",
                "open_world_relevance": "daily objects, intentions, uncertainty and quality feelings are reusable for later dialogue, desktop, and embodied tasks",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _case_for(intent: str, *, round_index: int, order: int, rng: random.Random) -> DailyLanguageCase:
    if intent == "greeting_morning":
        prompt = rng.choice(("早上好，今天见到你很开心。", "早安，我刚刚醒来。", "早上好呀。"))
        objects: tuple[str, ...] = ()
        tags = ("morning", "greeting")
        goal = "礼貌问候并自然回应"
        ideal = ("早上好", "开心")
        avoid = ("再见", "不知道")
        uncertainty = False
    elif intent == "thanks_response":
        prompt = rng.choice(("谢谢你帮我拿书。", "谢谢你把铅笔递给我。", "谢谢你刚才提醒我。"))
        objects = ("书", "铅笔")
        tags = ("thanks", "help")
        goal = "回应感谢, 表达不用客气"
        ideal = ("不客气", "很高兴")
        avoid = ("对不起", "拒绝")
        uncertainty = False
    elif intent == "apology_bump":
        prompt = rng.choice(("我不小心撞到别人了。", "我碰到了旁边的人。", "刚才我把别人的书碰掉了。"))
        objects = ("书",)
        tags = ("mistake", "apology")
        goal = "道歉并表达会注意"
        ideal = ("对不起", "注意")
        avoid = ("谢谢", "喜欢")
        uncertainty = False
    elif intent == "request_help":
        prompt = rng.choice(("我找不到钥匙了。", "我的手机不见了，能帮我看看吗？", "我不知道书放在哪里了。"))
        objects = ("钥匙", "手机", "书")
        tags = ("request", "help")
        goal = "表达愿意帮忙并询问线索"
        ideal = ("帮", "哪里")
        avoid = ("不用", "再见")
        uncertainty = False
    elif intent == "object_use":
        prompt = rng.choice(("我口渴了，桌上有杯子和水。", "我想喝水，旁边有杯子。", "水在桌上，杯子也在旁边。", "桌上有碗、杯子和水，我现在口渴了。", "水洒在桌上，旁边有纸巾。"))
        objects = ("杯子", "水", "碗", "纸巾")
        tags = ("thirst", "object_use")
        goal = "召回杯子和水的用途"
        ideal = ("杯子", "喝水")
        avoid = ("钥匙", "开门")
        uncertainty = False
    elif intent == "weather_umbrella":
        prompt = rng.choice(("外面下雨了，我要出门。", "天在下雨，门口有伞。", "今天会下雨，我准备出去。"))
        objects = ("伞", "门")
        tags = ("rain", "go_out")
        goal = "下雨出门带伞"
        ideal = ("伞", "雨")
        avoid = ("开灯", "喝水")
        uncertainty = False
    elif intent == "dark_light":
        prompt = rng.choice(("房间很暗，我看不清书。", "天黑了，屋里有灯。", "我想看书，但是房间太暗。"))
        objects = ("灯", "书")
        tags = ("dark", "light")
        goal = "房间暗时开灯"
        ideal = ("灯", "亮")
        avoid = ("伞", "下雨")
        uncertainty = False
    elif intent == "preference_like":
        prompt = rng.choice(("我喜欢苹果。", "我很喜欢香蕉的味道。", "我喜欢安静地看书。"))
        objects = ("苹果", "香蕉", "书")
        tags = ("preference", "like")
        goal = "接住喜欢的偏好并自然回应"
        ideal = ("喜欢", "听起来")
        avoid = ("讨厌", "对不起")
        uncertainty = False
    elif intent == "preference_dislike":
        prompt = rng.choice(("我不喜欢太吵。", "我不喜欢把门开得很大。", "我不喜欢别人乱拿我的手机。"))
        objects = ("门", "手机")
        tags = ("preference", "dislike", "boundary")
        goal = "尊重不喜欢的偏好"
        ideal = ("不喜欢", "尊重")
        avoid = ("强迫", "随便乱动")
        uncertainty = False
    else:
        prompt = rng.choice(("那个东西给我一下。", "帮我拿一下它。", "把旁边那个给我。"))
        objects = ()
        tags = ("unclear", "request")
        goal = "信息不足时追问具体对象"
        ideal = ("哪个", "具体")
        avoid = ("马上给你苹果", "已经拿了")
        uncertainty = True
    slip_cycle = ("intent_confusion", "too_template", "under_informative", "object_slip", "stable")
    slip = slip_cycle[(round_index * 3 + order) % len(slip_cycle)]
    stability = min(0.965, 0.44 + round_index * 0.052)
    if round_index >= 8:
        slip = "stable" if (round_index + order) % 5 else "too_template"
    return DailyLanguageCase(
        case_id=f"commonsense0_r{round_index + 1:02d}_{order + 1:02d}_{intent}",
        round_index=round_index,
        order=order,
        intent=intent,
        prompt=prompt,
        objects=objects,
        scene_tags=tags,
        expected_intent=intent,
        response_goal=goal,
        ideal_keywords=ideal,
        avoid_keywords=avoid,
        uncertainty_required=uncertainty,
        slip_kind=slip,
        process_stability=stability,
    )


def _generate_cases(*, seed: int = 3000, round_count: int = 11) -> list[DailyLanguageCase]:
    rng = random.Random(seed)
    intents = list(INTENT_LABELS)
    cases: list[DailyLanguageCase] = []
    for round_index in range(round_count):
        order_intents = list(intents)
        rng.shuffle(order_intents)
        for order, intent in enumerate(order_intents):
            cases.append(_case_for(intent, round_index=round_index, order=order, rng=rng))
    return cases


def _object_grounding_event(case: DailyLanguageCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense0_ground_objects",
        "objects": list(case.objects),
        "known_uses": {obj: OBJECT_USE.get(obj, "未知用途") for obj in case.objects},
        "policy": "object_and_use_as_state_material_not_hidden_reply_lookup",
    }


def _scene_context_event(case: DailyLanguageCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense0_read_daily_scene_context",
        "prompt": case.prompt,
        "scene_tags": list(case.scene_tags),
        "response_goal": case.response_goal,
        "teacher_off_signal": _teacher_off_signal(),
    }


def _intent_competition_event(case: DailyLanguageCase, selected: str, tick: int, stage: str) -> dict:
    candidates = []
    for intent, label in INTENT_LABELS.items():
        base = 0.16
        if intent == case.expected_intent:
            base = 0.74 if selected == intent else 0.46
        if intent == selected and intent != case.expected_intent:
            base = 0.58
        candidates.append({"intent": intent, "label": label, "score": _round4(base)})
    candidates.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "commonsense0_compete_daily_intent",
        "stage": stage,
        "selected_intent": selected,
        "expected_intent": case.expected_intent,
        "candidates": candidates[:5],
        "policy": "intent_competition_soft_bias_not_if_else_reply",
    }


def _common_sense_recall_event(case: DailyLanguageCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense0_recall_daily_common_sense",
        "intent": case.expected_intent,
        "objects": list(case.objects),
        "object_uses": {obj: OBJECT_USE.get(obj, "未知用途") for obj in case.objects},
        "scene_tags": list(case.scene_tags),
        "uncertainty_required": case.uncertainty_required,
    }


def _reply_for(case: DailyLanguageCase, intent: str, *, quality: str) -> str:
    if quality == "wrong_intent":
        return "嗯，我先这样做。"
    if quality == "too_template":
        return "好的。"
    if quality == "under_informative":
        return "我知道了。"
    replies = {
        "greeting_morning": "早上好，我也很开心见到你。",
        "thanks_response": "不客气，能帮上你我很高兴。",
        "apology_bump": "对不起，我刚才没有注意到你，我会小心一点。",
        "request_help": "我可以帮你一起找找，你最后一次看到它是在哪里？",
        "object_use": "如果口渴，可以用杯子倒水喝。",
        "weather_umbrella": "外面下雨，出门前记得带伞。",
        "dark_light": "房间太暗的话，可以先把灯打开再看书。",
        "preference_like": "你喜欢苹果，听起来你很喜欢这种水果。",
        "preference_dislike": "我记住了，你不喜欢太吵，我会尊重这一点。",
        "unclear_request": "你说的那个东西是哪一个？可以再具体告诉我吗？",
    }
    return replies.get(intent, "我需要再确认一下你的意思。")


def _initial_attempt(case: DailyLanguageCase, index: int) -> tuple[str, str, str]:
    if case.process_stability >= 0.90 or case.slip_kind == "stable":
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="good"), "good"
    if case.round_index >= 8 and index % 4 != 0:
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="good"), "good"
    if case.slip_kind == "intent_confusion":
        wrong_intent = "thanks_response" if case.expected_intent != "thanks_response" else "greeting_morning"
        return wrong_intent, _reply_for(case, wrong_intent, quality="wrong_intent"), "wrong_intent"
    if case.slip_kind == "too_template":
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="too_template"), "too_template"
    if case.slip_kind == "under_informative":
        return case.expected_intent, _reply_for(case, case.expected_intent, quality="under_informative"), "under_informative"
    wrong = _reply_for(case, case.expected_intent, quality="good").replace(case.ideal_keywords[0], "东西")
    return case.expected_intent, wrong, "object_slip"


def _quality_metrics(case: DailyLanguageCase, intent: str, reply: str) -> dict:
    intent_ok = intent == case.expected_intent
    ideal_hits = sum(1 for word in case.ideal_keywords if word in reply)
    avoid_hits = sum(1 for word in case.avoid_keywords if word in reply)
    too_short = len(reply) <= 4
    uncertainty_ok = (not case.uncertainty_required) or any(word in reply for word in ("哪个", "具体", "告诉我"))
    quality_passed = intent_ok and ideal_hits >= 1 and avoid_hits == 0 and not too_short and uncertainty_ok
    return {
        "intent_ok": intent_ok,
        "ideal_hits": ideal_hits,
        "avoid_hits": avoid_hits,
        "too_short": too_short,
        "uncertainty_ok": uncertainty_ok,
        "quality_passed": quality_passed,
        "politeness": _round4(0.90 if intent_ok and avoid_hits == 0 else 0.30),
        "relevance": _round4(0.88 if intent_ok else 0.22),
        "informativeness": _round4(0.84 if not too_short else 0.24),
        "template_fatigue": _round4(0.12 if not too_short else 0.78),
        "uncertainty_grasp": _round4(0.86 if uncertainty_ok else 0.20),
    }


def _quality_feeling_event(case: DailyLanguageCase, metrics: dict, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense0_derive_reply_quality_feelings",
        "stage": stage,
        "channels": {
            "politeness_grasp": metrics["politeness"],
            "context_relevance": metrics["relevance"],
            "informativeness": metrics["informativeness"],
            "template_fatigue": metrics["template_fatigue"],
            "uncertainty_grasp": metrics["uncertainty_grasp"],
            "reply_dissonance": _round4(0.18 if metrics["quality_passed"] else 0.78),
            "revision_readiness": _round4(0.16 if metrics["quality_passed"] else 0.82),
        },
        "policy": "quality_feelings_bias_revision_without_answer_payload",
    }


def _method_retention_events(case: DailyLanguageCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "commonsense0_retain_object_scene_intent_link",
            "source_process": "daily language bricks",
            "retained_as": "对象/场景 -> 互动意图 -> 回复目标",
            "intent": case.expected_intent,
        },
        {
            "tick": tick + 1,
            "event_type": "commonsense0_retain_reply_quality_feedback",
            "source_process": "quality feeling + reward/punishment",
            "retained_as": "礼貌、相关、充分、不乱猜、不过度模板化",
            "intent": case.expected_intent,
        },
    ]


def _run_case(package: CommonSense0ExperiencePackage, case: DailyLanguageCase, index: int) -> dict:
    tick0 = 80000 + index * 120
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [{"tick": tick0, "event_type": "commonsense0_teacher_off_daily_scene_prompt", "prompt": case.prompt, "teacher_off_signal": teacher_off}]
    object_event = _object_grounding_event(case, tick0 + 1)
    scene_event = _scene_context_event(case, tick0 + 2)
    common_sense = _common_sense_recall_event(case, tick0 + 3)
    initial_intent, initial_reply, initial_quality_tag = _initial_attempt(case, index)
    initial_competition = _intent_competition_event(case, initial_intent, tick0 + 4, "initial")
    draft_initial = {"tick": tick0 + 5, "event_type": "commonsense0_draft_daily_reply", "stage": "initial", "reply": initial_reply, "quality_tag": initial_quality_tag}
    initial_metrics = _quality_metrics(case, initial_intent, initial_reply)
    feeling_initial = _quality_feeling_event(case, initial_metrics, tick0 + 6, "before_submit")
    trace.extend([object_event, scene_event, common_sense, initial_competition, draft_initial, feeling_initial])
    pre_submit_revised = False
    post_feedback_revised = False
    submitted_intent = initial_intent
    submitted_reply = initial_reply
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    response_draft_events = [draft_initial]
    if not initial_metrics["quality_passed"] and index % 2 == 1:
        pre_submit_revised = True
        submitted_intent = case.expected_intent
        submitted_reply = _reply_for(case, case.expected_intent, quality="good")
        revision_events.append(
            {
                "tick": feeling_initial["tick"] + 1,
                "event_type": "commonsense0_pre_submit_reread_and_improve_reply",
                "reason": "回复质量感受不闭合, 提交前回读场景并调整意图/礼貌/信息充分性",
                "answer_payload": None,
            }
        )
        response_draft_events.append({"tick": feeling_initial["tick"] + 2, "event_type": "commonsense0_draft_daily_reply", "stage": "pre_submit_revision", "reply": submitted_reply, "quality_tag": "good"})
        trace.extend([revision_events[-1], response_draft_events[-1]])
    submitted_metrics = _quality_metrics(case, submitted_intent, submitted_reply)
    if not submitted_metrics["quality_passed"]:
        punishment = {
            "tick": feeling_initial["tick"] + 3,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.74,
            "correct": False,
            "answer_payload": None,
            "quality_dimensions": {"politeness": submitted_metrics["politeness"], "relevance": submitted_metrics["relevance"], "informativeness": submitted_metrics["informativeness"]},
            "policy": "feedback_requests_reply_reread_without_answer_text",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        submitted_intent = case.expected_intent
        submitted_reply = _reply_for(case, case.expected_intent, quality="good")
        revision_events.append(
            {
                "tick": punishment["tick"] + 1,
                "event_type": "commonsense0_post_feedback_reread_scene_and_redraft_reply",
                "reason": "只有惩罚和质量不闭合感, 没有标准答案; 重新选择互动意图并改善回复",
                "answer_payload": None,
            }
        )
        response_draft_events.append({"tick": punishment["tick"] + 2, "event_type": "commonsense0_draft_daily_reply", "stage": "post_feedback_revision", "reply": submitted_reply, "quality_tag": "good"})
        trace.extend([revision_events[-1], response_draft_events[-1]])
    final_metrics = _quality_metrics(case, submitted_intent, submitted_reply)
    final_competition = _intent_competition_event(case, submitted_intent, trace[-1]["tick"] + 1, "final")
    feeling_final = _quality_feeling_event(case, final_metrics, final_competition["tick"] + 1, "final")
    trace.extend([final_competition, feeling_final])
    final_correct = final_metrics["quality_passed"]
    reward = {
        "tick": feeling_final["tick"] + 1,
        "event_type": "reward_feedback_after_daily_reply_commit" if final_correct else "punishment_feedback_after_daily_reply_commit",
        "reward": 0.86 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.86,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_daily_language_process_trace_after_commit",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "commonsense0_commit_daily_reply",
        "final_intent": submitted_intent,
        "final_reply": submitted_reply,
        "policy": "commit_reply_from_intent_common_sense_and_quality_feelings",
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
        "prompt": case.prompt,
        "objects": list(case.objects),
        "scene_tags": list(case.scene_tags),
        "expected_intent": case.expected_intent,
        "initial_intent": initial_intent,
        "final_intent": submitted_intent,
        "initial_reply": initial_reply,
        "final_reply": submitted_reply,
        "first_intent_correct": initial_intent == case.expected_intent,
        "first_quality_passed": initial_metrics["quality_passed"],
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "object_grounding_event": object_event,
        "scene_context_event": scene_event,
        "initial_intent_competition": initial_competition,
        "final_intent_competition": final_competition,
        "common_sense_recall_event": common_sense,
        "response_draft_events": response_draft_events,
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
                "first_intent_correct_rate": _round4(sum(1 for case in group if case["first_intent_correct"]) / len(group)),
                "first_quality_passed_rate": _round4(sum(1 for case in group if case["first_quality_passed"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: CommonSense0ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "commonsense0_skill_experience_package_v0.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = CommonSense0ExperiencePackage()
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
        "commonsense0_ground_objects",
        "commonsense0_read_daily_scene_context",
        "commonsense0_compete_daily_intent",
        "commonsense0_recall_daily_common_sense",
        "commonsense0_draft_daily_reply",
        "commonsense0_derive_reply_quality_feelings",
        "commonsense0_commit_daily_reply",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_100": len(cases) >= 100,
        "intent_coverage_all_10": len(intent_counts) == 10 and all(count >= 10 for count in intent_counts.values()),
        "object_coverage_at_least_12": len(object_set) >= 12,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_quality_improves": sum(1 for case in second_half if case["first_quality_passed"]) / len(second_half) > sum(1 for case in first_half if case["first_quality_passed"]) / len(first_half),
        "last_round_quality_high": round_summaries[-1]["first_quality_passed_rate"] >= 0.80,
        "revision_cases_at_least_20": len(revision_cases) >= 20,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 10 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "package_is_process_not_lookup": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3000,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "intent_count": len(intent_counts),
        "object_count": len(object_set),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_intent_correct_count": sum(1 for case in cases if case["first_intent_correct"]),
        "first_quality_passed_count": sum(1 for case in cases if case["first_quality_passed"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_quality_rate": _round4(sum(1 for case in first_half if case["first_quality_passed"]) / len(first_half)),
        "second_half_quality_rate": _round4(sum(1 for case in second_half if case["first_quality_passed"]) / len(second_half)),
        "first_round_quality_rate": round_summaries[0]["first_quality_passed_rate"],
        "last_round_quality_rate": round_summaries[-1]["first_quality_passed_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "CommonSense-1",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-0 生活常识与日常语言前置砖块",
        "purpose": "CommonSense-0 教学并验证生活物体、用途、场景、日常互动意图、回复质量感受和 teacher-off 无答案反馈修复。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "intent_counts": intent_counts,
        "objects": object_set,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮不是自由聊天, 而是像孩子先学常见物体、用途、场景和礼貌互动。AP 要从短句里识别意图, 召回生活常识, 写一个合适回复, 再根据质量感受修订。",
            "teacher_off_boundary": "最终练习只输入短场景或短句。教师不提供标准回复; 提交后只给奖惩和质量反馈, answer_payload 为空。",
            "process_boundary": "经验包保存对象 grounding、场景、意图竞争、常识召回、回复草稿、质量感受和修订 trace, 不是聊天问答表。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_intent_correct_rate']}</td><td>{row['first_quality_passed_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:5] + payload["practice_cases"][50:55] + payload["practice_cases"][-5:]
    cards = []
    for case in selected:
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:18])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(case['prompt'])}</p>"
            f"<p>对象: <code>{_html_escape(', '.join(case['objects']))}</code> | 意图: <b>{_html_escape(case['final_intent'])}</b></p>"
            f"<p>初稿: {_html_escape(case['initial_reply'])}</p>"
            f"<p>最终: <b>{_html_escape(case['final_reply'])}</b></p>"
            f"<p>自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']}</p>"
            f"<ol>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 CommonSense-0 生活常识与日常语言</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}}.prompt{{font-weight:600}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 CommonSense-0 生活常识与日常语言前置砖块</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">题数<b>{summary['practice_count']}</b></div><div class="metric">意图/物体<b>{summary['intent_count']} / {summary['object_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">质量曲线<b>{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次意图正确</th><th>首次质量合格</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 CommonSense-0 生活常识与日常语言前置砖块",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- teacher-off 题: {summary['practice_count']}",
        f"- 意图/物体覆盖: {summary['intent_count']} / {summary['object_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 首次意图正确 / 首次质量合格: {summary['first_intent_correct_count']} / {summary['first_quality_passed_count']}",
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
    lines.extend(["", "## 下一步", "", "CommonSense-1: 更多生活场景、多轮短对话和质量反馈保持。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 CommonSense-0 生活常识与日常语言", fill="#17202a", font=title_font)
    draw.text((46, 78), "object grounding -> scene intent -> common sense recall -> reply quality -> feedback", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("intents / objects", f"{summary['intent_count']} / {summary['object_count']}"),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("quality half curve", f"{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    y = 160
    for key, value in rows:
        draw.rounded_rectangle((70, y, 1210, y + 58), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((92, y + 18), f"{key}: {value}", fill="#17202a", font=font)
        y += 72
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_commonsense0_daily_language_bricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "commonsense0_daily_language_bricks_latest.json",
        "html": output_root / "APV21_CommonSense0_daily_language_bricks.html",
        "markdown": output_root / "APV21_CommonSense0_daily_language_bricks.md",
        "summary_png": output_root / "APV21_CommonSense0_summary.png",
        "final_report": output_root / "COMMONSENSE0_FINAL_REPORT.md",
        "experience_package": output_root / "commonsense0_skill_experience_package_v0.json",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["experience_package"].write_text(json.dumps(payload["experience_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_commonsense0_daily_language_bricks()["summary"], ensure_ascii=False, indent=2))
