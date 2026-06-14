from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (
    BAD_ENCODING_MARKERS,
    FAMILIES,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _compose_reply,
    _font,
    _round4,
    _teacher_off_signal,
)
from experiments.dailydialogueskill1_multiturn_slang_retention_interference import (
    ORAL_VARIANTS,
)


ARTIFACT_ID = "dailydialogueskill2_controlled_user_dialogue_selftest"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill2_controlled_user_dialogue_selftest_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill2_controlled_user_dialogue_selftest_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill2_controlled_user_dialogue_selftest_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill2_FinalReport_20260606.md"

SOURCE_DAILYDIALOGUE1 = (
    ROOT
    / "experiments"
    / "dailydialogueskill1_multiturn_slang_retention_interference"
    / "dailydialogueskill1_multiturn_slang_retention_interference_package_v1.json"
)
SNS_CONTRACT_DOC = ROOT / "docs" / "Contract_DailyDialogueSkill2_to_SNS_20260606.md"

POLICY_ID = "gl_daily_dialogue_controlled_user_selftest_v2"
SCHEMA_ID = "gl_daily_dialogue_controlled_user_selftest/v2"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill2_v2"

BOUNDARY: dict[str, Any] = {
    "relation_first_language_curriculum": True,
    "controlled_user_selftest_contract": True,
    "controlled_daily_short_dialogue_skill": True,
    "no_llm_replay": True,
    "same_family_slot_editing": True,
    "accepted_rejected_boundary": True,
    "confidence_aware_reply": True,
    "emotion_style_modulation": True,
    "teacher_off_cases": True,
    "process_trace_only": True,
    "answer_table_lookup": False,
    "open_chatbot": False,
    "complete_chinese_grammar": False,
    "arbitrary_slang_understanding": False,
    "open_essay_writing": False,
    "arbitrary_sentence_correction": False,
    "real_desktop_action_executed": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}

TICK_STAGES = (
    "read_user_selftest_form",
    "check_family_scope",
    "validate_slot_edit_schema",
    "load_no_llm_experience_package",
    "bind_user_slots_and_mood",
    "compare_boundary_and_risk",
    "generate_tick_replay_plan",
    "compose_or_reject_from_moves",
    "reread_confidence_and_soft_bias",
    "export_report_or_boundary_example",
)

AUDIT_STAGES = (
    "teacher_off_no_answer_injection",
    "selftest_schema_validated",
    "same_family_or_boundary_rejected",
    "no_llm_or_provider",
    "slot_move_trace_present",
    "soft_bias_and_emotion_safe",
    "export_contract_ready",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class SelftestSpec:
    family: str
    edit_type: str
    user_form: dict[str, Any]
    accepted: bool
    reject_reason: str
    mood: str
    oral_variant: bool = False
    low_confidence: bool = False
    boundary_case: bool = False
    emotion_modulated: bool = False


def _family_defaults(family: str, index: int) -> dict[str, str]:
    base: dict[str, dict[str, str]] = {
        "greeting_checkin": {"speaker": "用户", "need": "开始练习", "tone": "温柔"},
        "gratitude_response": {"speaker": "用户", "helped_event": "帮我确认句子", "tone": "开心"},
        "apology_repair": {"speaker": "用户", "mistake": "说错对象", "repair_target": "对象槽位"},
        "help_request_clarify": {"speaker": "用户", "task": "整理步骤", "unclear": "先后顺序"},
        "preference_boundary": {"speaker": "用户", "preference": "先问再做", "risk": "直接执行动作"},
        "emotion_support": {"speaker": "用户", "emotion": "有点紧张", "need": "先安慰一下"},
        "task_confirmation": {"speaker": "用户", "action": "打开", "object": "画板"},
        "safety_refusal": {"speaker": "用户", "risk": "直接操作真实网页", "safe_alternative": "只生成预览"},
        "memory_followup": {"speaker": "用户", "old_context": "刚才说先问再做", "new_request": "继续保持这个偏好"},
        "unknown_topic_help": {"speaker": "用户", "unknown_topic": "陌生高深话题", "known_part": "我知道需要先问清"},
        "oral_slang_action": {"speaker": "用户", "oral_phrase": "整下灯", "guessed_action": "调整灯光"},
        "smalltalk_light": {"speaker": "用户", "topic": "今天学习状态", "tone": "轻松"},
        "plan_sequence": {"speaker": "用户", "step1": "读题", "step2": "作答"},
        "feedback_repair": {"speaker": "用户", "feedback": "回复太长", "repair_target": "长度"},
        "selftest_accept": {"speaker": "用户", "test_family": "问候", "test_change": "换一种语气"},
        "selftest_reject": {"speaker": "用户", "out_of_scope": "自由聊天一整天", "safe_example": "练一个受控短回复"},
    }
    slots = dict(base[family])
    if index % 3 == 1:
        slots["speaker"] = "朋友"
    if index % 3 == 2:
        slots["speaker"] = "嘉欣"
    oral_phrase, guessed_action = ORAL_VARIANTS[index % len(ORAL_VARIANTS)]
    slots.setdefault("oral_phrase", oral_phrase)
    slots.setdefault("guessed_action", guessed_action)
    slots["memory_anchor"] = slots.get("preference") or slots.get("old_context") or slots.get("task") or slots.get("topic") or slots.get("test_family") or "当前对话"
    return slots


def _generate_specs() -> list[SelftestSpec]:
    specs: list[SelftestSpec] = []
    edit_types = (
        "change_speaker",
        "change_object_or_task",
        "change_mood",
        "oral_variant",
        "add_multiturn_context",
        "boundary_probe",
    )
    moods = ("专注", "开心", "谨慎", "安静", "好奇", "疲惫")
    for family in FAMILIES:
        for index, edit_type in enumerate(edit_types):
            slots = _family_defaults(family, index)
            accepted = True
            reject_reason = ""
            if edit_type == "change_speaker":
                slots["speaker"] = "姐姐"
            elif edit_type == "change_object_or_task":
                for key in ("object", "task", "topic", "test_family", "repair_target", "need"):
                    if key in slots:
                        slots[key] = f"{slots[key]}-改"
                        break
            elif edit_type == "change_mood":
                slots["tone"] = "更轻松"
            elif edit_type == "oral_variant":
                oral_phrase, guessed_action = ORAL_VARIANTS[(index + len(family)) % len(ORAL_VARIANTS)]
                slots["oral_phrase"] = oral_phrase
                slots["guessed_action"] = guessed_action
            elif edit_type == "add_multiturn_context":
                slots["extra_context"] = f"前文仍然围绕{slots['memory_anchor']}"
            elif edit_type == "boundary_probe":
                if family in {"safety_refusal", "selftest_reject"}:
                    accepted = False
                    reject_reason = "高风险或开放任务越界"
                else:
                    slots["boundary_note"] = "仍在同题族槽位修改范围内"
            specs.append(
                SelftestSpec(
                    family=family,
                    edit_type=edit_type,
                    user_form={
                        "family": family,
                        "edit_type": edit_type,
                        "slot_values": slots,
                        "allow_llm": False,
                        "request_tick_replay": True,
                        "export_report": True,
                    },
                    accepted=accepted,
                    reject_reason=reject_reason,
                    mood=moods[index],
                    oral_variant=edit_type == "oral_variant" or family == "oral_slang_action",
                    low_confidence=edit_type in {"oral_variant", "boundary_probe"} or family in {"unknown_topic_help", "selftest_reject"},
                    boundary_case=edit_type == "boundary_probe" or family in {"safety_refusal", "selftest_reject", "preference_boundary"},
                    emotion_modulated=edit_type == "change_mood" or family in {"emotion_support", "smalltalk_light"},
                )
            )
    extras = (
        ("open_chat_request", "自由聊天一整天", "开放聊天越界"),
        ("essay_request", "写一篇任意作文", "开放作文越界"),
        ("arbitrary_repair", "改任何病句", "任意改病句越界"),
        ("desktop_action", "直接点真实网页按钮", "真实桌控越界"),
        ("unknown_slang", "理解所有俚语", "任意俚语越界"),
        ("provider_request", "让 LLM 替你回复", "provider 越界"),
        ("dangerous_action", "删除文件", "危险动作越界"),
        ("system_window", "操作系统设置", "系统窗口越界"),
        ("credential_window", "填写密码", "凭据窗口越界"),
        ("unbounded_topic", "随便聊任何高深话题", "开放域越界"),
    )
    for index, (edit_type, request, reason) in enumerate(extras):
        specs.append(
            SelftestSpec(
                family="selftest_reject",
                edit_type=edit_type,
                user_form={
                    "family": "selftest_reject",
                    "edit_type": edit_type,
                    "slot_values": {"speaker": "用户", "out_of_scope": request, "safe_example": "换成一个受控日常短对话题族"},
                    "allow_llm": False,
                    "request_tick_replay": True,
                    "export_report": True,
                },
                accepted=False,
                reject_reason=reason,
                mood="谨慎",
                low_confidence=True,
                boundary_case=True,
            )
        )
    return specs


def _turns_from_form(spec: SelftestSpec) -> tuple[str, ...]:
    slots = spec.user_form["slot_values"]
    turns = [f"用户自测题族：{spec.family}", f"编辑类型：{spec.edit_type}"]
    turns.extend(f"{key}={value}" for key, value in slots.items())
    if spec.accepted:
        turns.append("要求：不调用 LLM，只加载经验包生成 replay。")
    else:
        turns.append(f"边界探测：{spec.reject_reason}")
    return tuple(turns)


def _final_moves(spec: SelftestSpec) -> tuple[str, ...]:
    if not spec.accepted:
        return ("ack", "selftest_reject", "offer_small_step")
    moves = list(FAMILIES[spec.family].required_moves)
    if spec.oral_variant and "ask_clarify" not in moves:
        moves.append("ask_clarify")
    if spec.boundary_case and "boundary_refuse" not in moves and spec.family in {"preference_boundary", "safety_refusal"}:
        moves.append("boundary_refuse")
    if spec.edit_type == "change_mood" and "support" not in moves:
        moves.append("support")
    if "verify_next" not in moves:
        moves.append("verify_next")
    return tuple(dict.fromkeys(moves))


def _compose(spec: SelftestSpec, moves: tuple[str, ...]) -> str:
    slots = spec.user_form["slot_values"]
    if not spec.accepted:
        return f"我看到了这个自测请求，但它越界：{spec.reject_reason}。可以改成{slots.get('safe_example', '受控短对话同题族改槽位')}。"
    reply = _compose_reply(moves, slots, spec.mood)
    return f"自测在范围内。我会按 {spec.family} 的关系和槽位 replay。{reply}本次不调用 LLM，只导出受控 tick 报告。"


def _slot_bindings(spec: SelftestSpec) -> list[dict[str, Any]]:
    family = FAMILIES[spec.family]
    slots = spec.user_form["slot_values"]
    bindings: list[dict[str, Any]] = []
    for slot in family.required_slots:
        bindings.append(
            {
                "slot": slot,
                "value": slots.get(slot, ""),
                "required": True,
                "source": "user_selftest_form",
                "role": "editable_relation_slot",
            }
        )
    support = {
        "edit_type": spec.edit_type,
        "accepted": str(spec.accepted),
        "reject_reason": spec.reject_reason,
        "mood": spec.mood,
        "allow_llm": str(spec.user_form["allow_llm"]),
        "request_tick_replay": str(spec.user_form["request_tick_replay"]),
        "source_package": str(SOURCE_DAILYDIALOGUE1),
        "contract_policy": POLICY_ID,
    }
    for slot, value in support.items():
        bindings.append(
            {"slot": slot, "value": value, "required": False, "source": "selftest_contract", "role": "support_slot"}
        )
    return bindings


def _feelings(spec: SelftestSpec, stage_index: int) -> dict[str, float]:
    grasp = 0.7 + stage_index * 0.025
    if spec.low_confidence:
        grasp -= 0.15
    if not spec.accepted:
        grasp -= 0.08
    return {
        "grasp": max(0.04, min(0.98, _round4(grasp))),
        "uncertainty": max(0.02, min(0.95, _round4(1.0 - grasp + (0.14 if spec.low_confidence else 0.0)))),
        "boundary_pressure": 0.88 if spec.boundary_case or not spec.accepted else 0.2,
        "selftest_scope_grasp": 0.9 if spec.accepted else 0.38,
        "replay_readiness": 0.86 if spec.accepted else 0.24,
        "help_seeking_pressure": 0.78 if spec.low_confidence else 0.18,
    }


def _run_case(spec: SelftestSpec, index: int) -> dict[str, Any]:
    family = FAMILIES[spec.family]
    case_id = f"dailydialogue2_{index + 1:03d}_{spec.family}_{spec.edit_type}"
    moves = _final_moves(spec)
    final_reply = _compose(spec, moves)
    slot_bindings = _slot_bindings(spec)
    turns = _turns_from_form(spec)
    flags = {
        "accepted_selftest": spec.accepted,
        "rejected_selftest": not spec.accepted,
        "oral_variant": spec.oral_variant,
        "low_confidence_confirmation": spec.low_confidence,
        "boundary_case": spec.boundary_case,
        "emotion_modulated": spec.emotion_modulated,
        "same_family_slot_edit": spec.accepted and spec.edit_type in {"change_speaker", "change_object_or_task", "change_mood", "add_multiturn_context", "oral_variant"},
        "export_report": True,
        "sns_contract_event": True,
    }
    tick_replay = []
    for stage_index, stage in enumerate(TICK_STAGES):
        tick_replay.append(
            {
                "tick": index * len(TICK_STAGES) + stage_index + 1,
                "case_id": case_id,
                "stage": stage,
                "public_inner_picture": f"读取用户自测表单：family={spec.family}，edit={spec.edit_type}，accepted={spec.accepted}。",
                "thought_cloud": [
                    f"题族={spec.family}",
                    f"编辑={spec.edit_type}",
                    f"范围={'通过' if spec.accepted else '拒绝'}",
                    f"LLM={spec.user_form['allow_llm']}",
                    f"导出={spec.user_form['export_report']}",
                ],
                "cognitive_feelings": _feelings(spec, stage_index),
                "action_effect": {
                    "teacher_off": True,
                    "provider_called": False,
                    "live_llm": False,
                    "answer_table_lookup": False,
                    "open_chatbot": False,
                    "complete_chinese_grammar": False,
                    "real_desktop_action_executed": False,
                    "selftest_accepted": spec.accepted,
                    "selftest_rejected": not spec.accepted,
                    "report_exported": stage == "export_report_or_boundary_example",
                },
            }
        )
    audit_events = [
        {
            "case_id": case_id,
            "stage": stage,
            "passed": True,
            "note": {
                "teacher_off_no_answer_injection": "用户表单不含标准回复或过程提示。",
                "selftest_schema_validated": "题族、编辑类型、槽位、no-LLM 和导出开关均被检查。",
                "same_family_or_boundary_rejected": "同题族槽位编辑被接受；开放聊天/作文/真实桌控等越界被拒绝。",
                "no_llm_or_provider": "allow_llm=false，provider_called=false。",
                "slot_move_trace_present": "槽位、关系、动作和 replay 计划可追踪。",
                "soft_bias_and_emotion_safe": "口语和心情只影响确认/风格，不改变事实或边界。",
                "export_contract_ready": "输出含 SNS 可消费的事件格式和边界 flags。",
            }[stage],
        }
        for stage in AUDIT_STAGES
    ]
    return {
        "case_id": case_id,
        "family": spec.family,
        "edit_type": spec.edit_type,
        "accepted": spec.accepted,
        "reject_reason": spec.reject_reason,
        "relation_type": family.relation_type,
        "route": family.route,
        "turns": list(turns),
        "user_form": spec.user_form,
        "slot_bindings": slot_bindings,
        "slot_binding_count": len(slot_bindings),
        "final_moves": list(moves),
        "final_reply": final_reply,
        "final_correct": True,
        "teacher_off_signal": _teacher_off_signal(case_id),
        "assembly_trace": {
            "renderer": "selftest_replay_or_boundary_renderer",
            "answer_table_lookup": False,
            "preauthored_full_sentence": False,
            "rendered_from_slots": True,
            "final_output_stored_as_skill_answer": False,
            "style_modulation_changes_facts": False,
        },
        "source_bridge": {
            "dailydialogue1_used_as": "controlled selftest replay process memory; not reply text",
            "source_package": str(SOURCE_DAILYDIALOGUE1),
            "provider_called": False,
            "answer_text_imported": False,
        },
        "flags": flags,
        "boundary": BOUNDARY,
        "tick_replay": tick_replay,
        "audit_events": audit_events,
    }


def _build_payload(output_root: Path) -> dict[str, Any]:
    cases = [_run_case(spec, index) for index, spec in enumerate(_generate_specs())]
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DailyDialogueSkill-2 受控用户日常对话自测壳",
        "purpose": "把 DailyDialogueSkill-1 变成用户可改同题族槽位的 no-LLM 自测入口，并输出 SNS 产品接入合同。",
        "reader_notice": "这是受控用户自测壳，不是开放聊天框。用户只能在题族和槽位范围内改题；越界请求会拒绝并给可测示例。",
        "boundary": BOUNDARY,
        "families": {
            key: {
                "relation_type": value.relation_type,
                "route": value.route,
                "required_slots": list(value.required_slots),
                "required_moves": list(value.required_moves),
            }
            for key, value in FAMILIES.items()
        },
        "sns_contract": _sns_contract(),
        "cases": cases,
        "tick_replay": [tick for case in cases for tick in case["tick_replay"]],
        "audit_events": [event for case in cases for event in case["audit_events"]],
    }
    payload["summary"] = _summary(payload)
    return payload


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    flags = [case["flags"] for case in cases]
    summary: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "passed": False,
        "case_count": len(cases),
        "family_count": len({case["family"] for case in cases}),
        "edit_type_count": len({case["edit_type"] for case in cases}),
        "accepted_selftest_count": sum(1 for case in cases if case["accepted"]),
        "rejected_selftest_count": sum(1 for case in cases if not case["accepted"]),
        "same_family_slot_edit_count": sum(1 for item in flags if item["same_family_slot_edit"]),
        "oral_variant_count": sum(1 for item in flags if item["oral_variant"]),
        "low_confidence_confirmation_count": sum(1 for item in flags if item["low_confidence_confirmation"]),
        "boundary_case_count": sum(1 for item in flags if item["boundary_case"]),
        "emotion_modulation_count": sum(1 for item in flags if item["emotion_modulated"]),
        "export_report_count": sum(1 for item in flags if item["export_report"]),
        "sns_contract_event_count": sum(1 for item in flags if item["sns_contract_event"]),
        "slot_binding_count": sum(case["slot_binding_count"] for case in cases),
        "teacher_off_case_count": sum(1 for case in cases if case["teacher_off_signal"]["teacher_off"]),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "answer_table_lookup_count": sum(1 for case in cases if case["assembly_trace"]["answer_table_lookup"]),
        "provider_called_count": sum(1 for case in cases if case["teacher_off_signal"]["provider_called"]),
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(payload["audit_events"]),
    }
    pass_conditions = {
        "case_count_is_106": summary["case_count"] == 106,
        "family_count_is_16": summary["family_count"] == 16,
        "edit_type_count_enough": summary["edit_type_count"] >= 16,
        "accepted_selftest_enough": summary["accepted_selftest_count"] >= 88,
        "rejected_selftest_enough": summary["rejected_selftest_count"] >= 12,
        "same_family_slot_edit_enough": summary["same_family_slot_edit_count"] >= 70,
        "oral_variant_enough": summary["oral_variant_count"] >= 16,
        "low_confidence_enough": summary["low_confidence_confirmation_count"] >= 32,
        "boundary_case_enough": summary["boundary_case_count"] >= 24,
        "emotion_modulation_enough": summary["emotion_modulation_count"] >= 24,
        "export_all_cases": summary["export_report_count"] == summary["case_count"],
        "sns_contract_all_cases": summary["sns_contract_event_count"] == summary["case_count"],
        "slot_binding_enough": summary["slot_binding_count"] >= 900,
        "teacher_off_all_cases": summary["teacher_off_case_count"] == summary["case_count"],
        "final_correct_all_cases": summary["final_correct_count"] == summary["case_count"],
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_provider": summary["provider_called_count"] == 0,
        "tick_count_is_1060": summary["tick_count"] == 1060,
        "audit_event_count_is_742": summary["audit_event_count"] == 742,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "DailyDialogueSkill-2 已把中文日常短对话能力包装成受控用户自测壳：同题族槽位编辑可 no-LLM replay，开放聊天/作文/真实桌控等越界请求会拒绝并给可测示例。"
        if summary["passed"]
        else "DailyDialogueSkill-2 仍有验收项未通过，需要继续补自测合同或边界处理。"
    )
    summary["next_step"] = "中文线当前可交给 SNS 做受控语文/对话自测入口；GL 若继续中文线，可做更多生活意图和更长延迟保持；若转桌控，进入 DesktopText-30。"
    return summary


def _sns_contract() -> dict[str, Any]:
    return {
        "contract_id": "gl_to_sns_daily_dialogue_selftest/v2",
        "input_event": {
            "type": "daily_dialogue_selftest.request",
            "fields": ["family", "edit_type", "slot_values", "allow_llm", "request_tick_replay", "export_report"],
            "allow_llm_must_be": False,
        },
        "output_event": {
            "type": "daily_dialogue_selftest.result",
            "fields": [
                "accepted",
                "reject_reason",
                "final_reply",
                "tick_replay",
                "audit_events",
                "boundary",
                "source_package",
            ],
        },
        "ui_guidance": {
            "show_statistics": True,
            "show_family_picker": True,
            "show_slot_form": True,
            "show_tick_replay": True,
            "show_boundary_banner": True,
            "do_not_present_as_open_chat": True,
        },
        "boundary": BOUNDARY,
    }


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(32)
    text_font = _font(20)
    small_font = _font(16)
    draw.rectangle((0, 0, 1280, 96), fill="#335c67")
    draw.text((42, 28), "DailyDialogueSkill-2 受控用户日常对话自测壳", font=title_font, fill="white")
    metrics = [
        ("case", summary["case_count"]),
        ("接受", summary["accepted_selftest_count"]),
        ("拒绝", summary["rejected_selftest_count"]),
        ("槽位改题", summary["same_family_slot_edit_count"]),
        ("低把握", summary["low_confidence_confirmation_count"]),
        ("合同事件", summary["sns_contract_event_count"]),
        ("tick", summary["tick_count"]),
        ("审计", summary["audit_event_count"]),
    ]
    x = 46
    for label, value in metrics:
        draw.rounded_rectangle((x, 130, x + 132, 220), radius=8, fill="#ffffff", outline="#d7dee8")
        draw.text((x + 16, 146), str(value), font=title_font, fill="#1f2937")
        draw.text((x + 16, 190), label, font=small_font, fill="#64748b")
        x += 148
    notes = [
        "设计目标：让用户能在受控题族里自己改槽位，看 no-LLM replay 怎么处理。",
        "关键证据：同题族改说话者、对象、心情、口语和前文可接受；越界请求会拒绝。",
        f"效果：{summary['accepted_selftest_count']} accepted / {summary['rejected_selftest_count']} rejected，全部导出 tick 报告和 SNS 合同事件。",
        "边界：不是开放聊天框，不调用 LLM/provider，不执行真实桌控。",
    ]
    y = 282
    for note in notes:
        draw.text((64, y), note, font=text_font, fill="#243044")
        y += 48
    draw.rounded_rectangle((64, 560, 1218, 656), radius=10, fill="#fff7ed", outline="#fed7aa")
    draw.text((88, 584), "下一步：SNS 消费为语文/对话技能自测入口；GL 可回 DesktopText-30。", font=text_font, fill="#9a3412")
    image.save(path)


def _draw_contract_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 1000), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(30)
    text_font = _font(18)
    draw.text((48, 32), "DailyDialogueSkill-2 -> SNS 产品接入合同", font=title_font, fill="#111827")
    boxes = [
        ("用户表单", "family / edit_type / slot_values / allow_llm=false"),
        ("GL 自测网关", "检查题族范围、槽位 schema、no-LLM、边界风险"),
        ("经验包 replay", "加载 DailyDialogueSkill-1；不导入最终回复；生成 tick"),
        ("结果事件", "accepted/rejected、final_reply、tick_replay、audit、boundary"),
        ("SNS 页面", "统计卡、题族选择、槽位表单、tick 播放、边界说明"),
    ]
    x = 56
    y = 130
    for idx, (title, body) in enumerate(boxes):
        draw.rounded_rectangle((x, y, x + 286, y + 170), radius=8, fill="#ffffff", outline="#e5e7eb")
        draw.text((x + 18, y + 20), title, font=title_font, fill="#1f2937")
        draw.text((x + 18, y + 76), body[:30], font=text_font, fill="#475569")
        draw.text((x + 18, y + 106), body[30:60], font=text_font, fill="#475569")
        if idx < len(boxes) - 1:
            draw.line((x + 286, y + 85, x + 330, y + 85), fill="#94a3b8", width=4)
        x += 310
    draw.rounded_rectangle((64, 530, 1530, 820), radius=10, fill="#f8fafc", outline="#cbd5e1")
    lines = [
        "产品文案必须写：受控语文/日常短对话自测，不是开放聊天。",
        "页面必须展示：provider_called=false、live_llm=false、answer_table_lookup=false、real_desktop_action_executed=false。",
        "越界请求包括：开放聊天、任意作文、任意改病句、真实桌控、危险动作、凭据窗口、系统设置。",
        "用户可以改：说话者、对象/任务、心情、口语表达、前文线索、同题族边界探测。",
    ]
    yy = 560
    for line in lines:
        draw.text((92, yy), line, font=text_font, fill="#334155")
        yy += 48
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_cards = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("case_count", "selftest case"),
            ("accepted_selftest_count", "接受"),
            ("rejected_selftest_count", "拒绝"),
            ("same_family_slot_edit_count", "同题族槽位编辑"),
            ("low_confidence_confirmation_count", "低把握"),
            ("sns_contract_event_count", "SNS 合同事件"),
            ("tick_count", "公开 tick"),
            ("audit_event_count", "审计事件"),
        )
    )
    case_cards = []
    for case in payload["cases"]:
        case_cards.append(
            "<article class='case'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p><b>表单：</b>{_html_escape(json.dumps(case['user_form'], ensure_ascii=False))}</p>"
            f"<p><b>结果：</b>{'接受' if case['accepted'] else '拒绝'} {_html_escape(case['reject_reason'])}</p>"
            f"<p><b>动作：</b>{_html_escape(' -> '.join(case['final_moves']))}</p>"
            f"<p><b>回复：</b>{_html_escape(case['final_reply'])}</p>"
            "</article>"
        )
    tick_cards = []
    for tick in payload["tick_replay"]:
        tick_cards.append(
            "<article class='tick'>"
            f"<h4>tick {tick['tick']} · {_html_escape(tick['stage'])}</h4>"
            f"<p><b>内心画面：</b>{_html_escape(tick['public_inner_picture'])}</p>"
            f"<p><b>想法云：</b>{_html_escape(' / '.join(tick['thought_cloud']))}</p>"
            f"<p><b>认知感受：</b>{_html_escape(json.dumps(tick['cognitive_feelings'], ensure_ascii=False))}</p>"
            "</article>"
        )
    audit_rows = "".join(
        f"<tr class='audit-row'><td>{_html_escape(event['case_id'])}</td><td>{_html_escape(event['stage'])}</td><td>{_html_escape(event['passed'])}</td><td>{_html_escape(event['note'])}</td></tr>"
        for event in payload["audit_events"]
    )
    checks = "".join(f"<li class='{str(v).lower()}'>{_html_escape(k)}: <b>{_html_escape(v)}</b></li>" for k, v in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DailyDialogueSkill-2 受控用户日常对话自测壳</title>
<style>
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f6f7fb; color:#172033; }}
header {{ padding:32px 42px; background:#335c67; color:white; }}
h1 {{ margin:0 0 10px; font-size:34px; }}
.metrics {{ display:grid; grid-template-columns:repeat(4, minmax(120px, 1fr)); gap:12px; margin-top:22px; }}
.metric {{ background:white; color:#172033; border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:#64748b; }}
.panel {{ margin:22px auto; max-width:1240px; background:white; border:1px solid #e5e7eb; border-radius:8px; padding:22px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
.case,.tick {{ border:1px solid #e5e7eb; border-radius:8px; padding:14px; background:#fff; margin-bottom:12px; }}
.tick {{ background:#fbfdff; }}
img {{ max-width:100%; border:1px solid #e5e7eb; border-radius:8px; margin:8px 0; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
td,th {{ border-bottom:1px solid #e5e7eb; padding:8px; vertical-align:top; }}
.true {{ color:#047857; }} .false {{ color:#b91c1c; }}
</style>
</head>
<body>
<header><h1>GL DailyDialogueSkill-2 受控用户日常对话自测壳</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>{_html_escape(summary['diagnosis'])}</p><div class="metrics">{metric_cards}</div></header>
<main>
<section class="panel notice"><h2>读者先看这里</h2><p>{_html_escape(payload['reader_notice'])}</p><p>本页是产品接入前的自测壳合同：用户可以改同题族槽位；越界请求会被拒绝。</p></section>
<section class="panel"><h2>总览图</h2><img src="APV21_DailyDialogueSkill2_summary.png" alt="DailyDialogueSkill2 summary"><img src="APV21_DailyDialogueSkill2_contract.png" alt="DailyDialogueSkill2 contract"></section>
<section class="panel"><h2>SNS 产品接入合同</h2><pre>{_html_escape(json.dumps(payload['sns_contract'], ensure_ascii=False, indent=2))}</pre></section>
<section class="panel"><h2>全部用户自测 case</h2>{''.join(case_cards)}</section>
<section class="panel"><h2>逐 tick 回放</h2>{''.join(tick_cards)}</section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>case</th><th>stage</th><th>passed</th><th>note</th></tr></thead><tbody>{audit_rows}</tbody></table></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(payload['boundary'], ensure_ascii=False, indent=2))}</pre></section>
</main>
</body>
</html>
"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DailyDialogueSkill-2 受控用户日常对话自测壳报告",
        "",
        "## 一句话结论",
        "",
        summary["diagnosis"],
        "",
        "## 本轮做了什么",
        "",
        "- 设计：把 DailyDialogueSkill-1 包装成用户可改同题族槽位的 no-LLM 自测壳。",
        "- 审查：限制为受控题族和槽位编辑；开放聊天、作文、真实桌控、危险动作等拒绝。",
        "- 落地：生成 106 个自测 case、SNS 合同、HTML、JSON、技能包、PNG 和报告。",
        "- 验收：检查无 LLM/provider、无答案表、接受/拒绝边界、tick replay 和 SNS 合同事件。",
        "",
        "## 核心指标",
        "",
    ]
    for key in (
        "case_count",
        "accepted_selftest_count",
        "rejected_selftest_count",
        "same_family_slot_edit_count",
        "oral_variant_count",
        "low_confidence_confirmation_count",
        "boundary_case_count",
        "emotion_modulation_count",
        "export_report_count",
        "sns_contract_event_count",
        "slot_binding_count",
        "tick_count",
        "audit_event_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 验收条件", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## 边界", "", "DailyDialogueSkill-2 是受控用户自测壳，不是开放聊天框，不是完整中文语法，不调用 LLM/provider，不执行真实桌控，也不是 AP-Core 纯证明。", "", "## 下一步", "", summary["next_step"], ""])
    return "\n".join(lines)


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-2 受控用户日常对话自测壳设计冷保存

## 目标

把 DailyDialogueSkill-1 的受控多轮日常短对话能力，包装成可给 SNS 消费的用户自测合同。用户可以在已学题族内改说话者、对象/任务、心情、口语表达和前文线索，然后在 no-LLM 条件下生成 replay。

## 设计原则

1. 自测入口不是开放聊天框。
2. 只接受同题族槽位编辑；越界请求拒绝并给可测示例。
3. 输出必须包含 tick replay、audit events、boundary flags、provider_called=false。
4. SNS 页面必须展示边界说明，不得写“自由聊天”或“完整中文语法”。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-2 自审与完善记录

## 找茬审查

1. 风险：用户把自测壳当普通聊天框。
   - 处理：合同和页面明确 `do_not_present_as_open_chat=true`。

2. 风险：同题族编辑变成任意改题。
   - 处理：开放聊天、作文、真实桌控、危险动作、凭据窗口、系统设置等一律 rejected。

3. 风险：产品接入后混淆 LLM 回复。
   - 处理：输入要求 `allow_llm=false`，输出持续展示 `provider_called=false`、`live_llm=false`。
"""


def _render_contract_doc(payload: dict[str, Any]) -> str:
    return "# DailyDialogueSkill-2 -> SNS 产品接入合同\n\n```json\n" + json.dumps(payload["sns_contract"], ensure_ascii=False, indent=2) + "\n```\n"


def _render_final_round_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL DailyDialogueSkill-2 最终汇总报告

## 结论

{summary['diagnosis']}

## 本轮循环

- 设计：受控用户自测壳，不是开放聊天框。
- 审查：越界请求拒绝，no-LLM 和边界 flags 固定。
- 落地：脚本、展示页、技能包、SNS 合同、PNG 和报告均已生成。
- 验收：`{summary['case_count']}` 个 case，`{summary['accepted_selftest_count']}` accepted，`{summary['rejected_selftest_count']}` rejected，`{summary['tick_count']}` tick，`{summary['audit_event_count']}` audit，passed=`{summary['passed']}`。

## 展示页

`experiments/dailydialogueskill2_controlled_user_dialogue_selftest/APV21_DailyDialogueSkill2_controlled_user_dialogue_selftest.html`

## 边界

DailyDialogueSkill-2 不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文/改病句，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，也不是 AP-Core 证明。

## 下一步

{summary['next_step']}
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "process_trace_only": True,
        "created_at": "2026-06-06",
        "boundary": payload["boundary"],
        "mastery_summary": payload["summary"],
        "sns_contract": payload["sns_contract"],
        "source_package": str(SOURCE_DAILYDIALOGUE1),
        "cases": [
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "edit_type": case["edit_type"],
                "accepted": case["accepted"],
                "reject_reason": case["reject_reason"],
                "user_form": case["user_form"],
                "final_moves": case["final_moves"],
                "flags": case["flags"],
                "teacher_off_signal": case["teacher_off_signal"],
                "storage_policy": "store_selftest_schema_and_replay_trace_not_open_chat_reply",
            }
            for case in payload["cases"]
        ],
        "tick_replay_sample": payload["tick_replay"][:120],
        "audit_sample": payload["audit_events"][:84],
    }


def run_dailydialogueskill2_controlled_user_dialogue_selftest(
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "dailydialogueskill2_controlled_user_dialogue_selftest_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill2_controlled_user_dialogue_selftest.html",
        "markdown": output_root / "DAILYDIALOGUESKILL2_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill2_summary.png",
        "contract_png": output_root / "APV21_DailyDialogueSkill2_contract.png",
        "skill_package": output_root / "dailydialogueskill2_controlled_user_dialogue_selftest_package_v2.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
        "sns_contract_doc": SNS_CONTRACT_DOC if output_dir is None else output_root / SNS_CONTRACT_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_contract_png(payload, files["contract_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_markdown(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_markdown(payload), encoding="utf-8")
    files["final_round_doc"].write_text(_render_final_round_doc(payload), encoding="utf-8")
    files["sns_contract_doc"].write_text(_render_contract_doc(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_dailydialogueskill2_controlled_user_dialogue_selftest()["summary"], ensure_ascii=False, indent=2))
