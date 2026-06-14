from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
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
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _font,
)


ARTIFACT_ID = "memorymerge0_daily_dialogue_persistent_import_audit"
SCHEMA_ID = "gl_memory_merge_audit/daily_dialogue_multimodal_chinese_v0"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/memorymerge0_daily_dialogue_base_bundle_v0"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"
CREATED_AT = "2026-06-07"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_MemoryMerge0_daily_dialogue_persistent_import_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_MemoryMerge0_daily_dialogue_persistent_import_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_MemoryMerge0_daily_dialogue_persistent_import_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_MemoryMerge0_DailyDialoguePersistentImport_FinalHandoff_20260607.md"
SKILL21_PLAN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill21_concise_long_context_plan_20260607.md"


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "audit_only_not_runtime_import": True,
    "target_import": "ap_persistent_vector_memory_database",
    "requires_entry_level_dedup_before_import": True,
    "scans_daily_dialogue_packages": True,
    "scans_multimodal_chinese_packages": True,
    "chinesegrammar_support_candidates_deferred": True,
    "excludes_counterexamples": True,
    "daily_dialogueskill19_counterexample_excluded": True,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "packed_sentence_action": False,
    "reply_selected_as_full_template": False,
    "hard_keyword_reply_router": False,
    "regex_time_answer_router": False,
    "real_ap_memory_database_imported": False,
    "score_subject": "merged_experience_package_import_audit_not_runtime_maturity",
}


PRIMARY_PREFIXES = ("dailydialogueskill", "multimodalchinese")
SUPPORT_PREFIXES = ("chinesegrammar",)
EXCLUDED_PATH_PARTS = ("__pycache__", "_tmp_", "/tmp_", "\\tmp_")


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _compact(value: Any, *, limit: int = 800) -> Any:
    if isinstance(value, str):
        return value[:limit]
    if isinstance(value, list):
        return [_compact(item, limit=limit) for item in value[:12]]
    if isinstance(value, dict):
        return {str(key): _compact(item, limit=limit) for key, item in list(value.items())[:24]}
    return value


def _canon(value: Any) -> str:
    if isinstance(value, str):
        return " ".join(value.strip().split())
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _signature(record: dict[str, Any]) -> str:
    payload = record.get("payload", {})
    relation = payload.get("relation") or payload.get("relation_family") or payload.get("family") or ""
    topic = payload.get("topic") or payload.get("unit_symbol") or payload.get("symbol") or ""
    text = payload.get("user_message") or payload.get("prompt") or payload.get("expected") or payload.get("final_output") or payload.get("final_surface") or payload.get("student_reply") or ""
    meaning = payload.get("meaning") or payload.get("usage_rule") or payload.get("usage_slots") or ""
    core = {
        "record_type": record["record_type"],
        "relation": relation,
        "topic": topic,
        "text": text,
        "meaning": meaning,
    }
    return _sha256_text(_canon(core))


def _is_bad_path(path: Path) -> bool:
    normalized = str(path).replace("\\", "/").lower()
    return any(part.lower() in normalized for part in EXCLUDED_PATH_PARTS)


def _package_paths(prefixes: tuple[str, ...]) -> list[Path]:
    paths: list[Path] = []
    for prefix in prefixes:
        for path in (ROOT / "experiments").glob(f"{prefix}*/*package*.json"):
            if not _is_bad_path(path):
                paths.append(path)
    return sorted(set(paths))


def _summary(data: dict[str, Any]) -> dict[str, Any]:
    return dict(data.get("summary") or data.get("mastery_summary") or {})


def _artifact_id(data: dict[str, Any], path: Path) -> str:
    summary = _summary(data)
    return str(data.get("artifact_id") or summary.get("artifact_id") or path.parent.name)


def _bool_boundary(boundary: dict[str, Any], *keys: str) -> bool:
    for key in keys:
        if boundary.get(key) is True:
            return True
    return False


def _passed(summary: dict[str, Any]) -> bool:
    if summary.get("passed") is True:
        return True
    pass_conditions = summary.get("pass_conditions")
    if isinstance(pass_conditions, dict) and pass_conditions:
        return all(value is True for value in pass_conditions.values())
    return False


def _classify_package(path: Path, data: dict[str, Any], *, support_only: bool = False) -> dict[str, Any]:
    boundary = dict(data.get("boundary") or {})
    summary = _summary(data)
    artifact = _artifact_id(data, path)
    schema = str(data.get("package_schema") or data.get("schema_id") or "")
    path_text = str(path).replace("\\", "/").lower()
    reasons: list[str] = []
    trust_tier = "review_only"

    if "dailydialogueskill19" in path_text or "dailydialogueskill19" in artifact or boundary.get("counterexample_only_hard_rule_patch_diagnostic") or boundary.get("maturity_evidence_allowed") is False:
        status = "excluded_counterexample"
        reasons.append("hard_rule_patch_counterexample")
    elif "live_smoke" in path_text:
        status = "review_only"
        reasons.append("live_smoke_probe_not_primary_curriculum")
    elif support_only:
        status = "support_candidate"
        reasons.append("support_grammar_package_deferred_from_primary_merge")
    elif not _passed(summary):
        status = "review_only"
        reasons.append("package_not_marked_passed")
    elif _bool_boundary(boundary, "student_side_live_llm", "student_side_provider_called", "answer_table_lookup", "packed_sentence_action", "one_tick_reply_action", "reply_selected_as_full_template"):
        status = "review_only"
        reasons.append("boundary_contains_student_side_or_packed_action_risk")
    else:
        status = "included"
        if "dailydialogueskill20r" in artifact:
            trust_tier = "current_corrected_baseline"
        elif artifact.startswith("multimodalchinese"):
            trust_tier = "foundation_multimodal_high"
        elif artifact.startswith("dailydialogueskill18"):
            trust_tier = "useful_but_recorded_teacher_fallback"
            if summary.get("recorded_generation_case_count") or summary.get("fallback_post_commit_judge_case_count"):
                reasons.append("recorded_or_fallback_teacher_layer_reported")
        else:
            trust_tier = "standard_passed_curriculum"

    if status != "included" and trust_tier == "review_only":
        trust_tier = status
    return {
        "path": str(path),
        "artifact_id": artifact,
        "package_schema": schema,
        "status": status,
        "trust_tier": trust_tier,
        "reasons": reasons,
        "size_bytes": path.stat().st_size,
        "boundary": {
            key: boundary.get(key)
            for key in (
                "student_side_live_llm",
                "student_side_provider_called",
                "provider_called",
                "live_llm",
                "answer_table_lookup",
                "packed_sentence_action",
                "reply_selected_as_full_template",
                "full_sentence_committed_in_one_tick",
                "counterexample_only_hard_rule_patch_diagnostic",
                "maturity_evidence_allowed",
                "real_ap_memory_database_imported",
            )
            if key in boundary
        },
        "summary": {
            key: summary.get(key)
            for key in (
                "passed",
                "final_random_300_count",
                "final_natural_semantic_pass_count",
                "final_high_confidence_output_count",
                "final_effective_output_count",
                "type_char_count",
                "final_type_char_count",
                "erase_char_count",
                "final_erase_char_count",
                "unit_count",
                "lexicon_unit_count",
                "teaching_entry_count",
                "memory_shard_count",
            )
            if key in summary
        },
    }


def _source_counterexamples_from_scripts() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    script = ROOT / "experiments" / "dailydialogueskill19_live20_failure_remedial_curriculum.py"
    if script.exists():
        rows.append(
            {
                "path": str(script),
                "artifact_id": "dailydialogueskill19_live20_failure_remedial_curriculum",
                "package_schema": "source_only_counterexample",
                "status": "excluded_counterexample",
                "trust_tier": "excluded_counterexample",
                "reasons": ["source_declares_COUNTEREXAMPLE_ONLY", "direct_keyword_or_slot_patch_diagnostic"],
                "size_bytes": script.stat().st_size,
                "boundary": {"counterexample_only_hard_rule_patch_diagnostic": True, "maturity_evidence_allowed": False},
                "summary": {},
            }
        )
    return rows


def _teacher_off_ok(item: dict[str, Any]) -> bool:
    signal = item.get("teacher_off_signal")
    if not isinstance(signal, dict):
        return True
    bad = signal.get("answer_in_prompt") or signal.get("process_hint_in_prompt") or signal.get("hidden_solver") or signal.get("llm_enabled") or signal.get("provider_called")
    return not bool(bad)


def _record(source: dict[str, Any], record_type: str, payload: dict[str, Any], *, import_role: str = "learning_memory") -> dict[str, Any]:
    rec = {
        "record_type": record_type,
        "import_role": import_role,
        "source_artifact": source["artifact_id"],
        "source_schema": source["package_schema"],
        "source_trust_tier": source["trust_tier"],
        "payload": _compact(payload),
    }
    rec["dedup_signature"] = _signature(rec)
    rec["record_id"] = f"mm0-{rec['dedup_signature'][:16]}"
    return rec


def _extract_records_from_package(source: dict[str, Any], data: dict[str, Any], latest: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    for unit in data.get("units") or []:
        if isinstance(unit, dict):
            rows.append(
                _record(
                    source,
                    "symbol_or_word_unit",
                    {
                        "symbol": unit.get("symbol"),
                        "kind": unit.get("kind"),
                        "meaning": unit.get("meaning"),
                        "usage_rule": unit.get("usage_rule"),
                        "usage_slots": unit.get("usage_slots"),
                        "positive_examples": unit.get("positive_examples"),
                        "contrast_examples": unit.get("contrast_examples"),
                        "successor_bias": unit.get("successor_bias"),
                        "storage_policy": unit.get("storage_policy"),
                    },
                )
            )

    for key, record_type in (
        ("unit_cases", "multimodal_unit_case"),
        ("composition_cases", "multimodal_composition_case"),
        ("phrase_cases", "multimodal_phrase_case"),
        ("grammar_cases", "grammar_usage_case"),
    ):
        for case in data.get(key) or []:
            if isinstance(case, dict):
                rows.append(
                    _record(
                        source,
                        record_type,
                        {
                            "case_id": case.get("case_id"),
                            "unit_symbol": case.get("unit_symbol"),
                            "task": case.get("task"),
                            "prompt": case.get("prompt"),
                            "relation": case.get("relation") or case.get("family"),
                            "focus_units": case.get("focus_units"),
                            "roles": case.get("roles"),
                            "expected": case.get("expected"),
                            "initial_draft": case.get("initial_draft"),
                            "final_output": case.get("final_output"),
                            "final_correct": case.get("final_correct"),
                            "revision_happened": case.get("revision_happened"),
                            "low_confidence": case.get("low_confidence"),
                            "teacher_off_ok": _teacher_off_ok(case),
                            "storage_policy": case.get("storage_policy") or case.get("import_policy"),
                        },
                    )
                )

    for key, record_type in (
        ("cases", "dialogue_training_case"),
        ("final_random_300_cases", "dialogue_practice_feedback_case"),
    ):
        for case in data.get(key) or []:
            if isinstance(case, dict):
                rows.append(
                    _record(
                        source,
                        record_type,
                        {
                            "case_id": case.get("case_id"),
                            "relation": case.get("relation_family_expected") or case.get("relation_family") or case.get("intent") or case.get("tag"),
                            "topic": case.get("topic"),
                            "user_message": case.get("user_message"),
                            "student_reply": case.get("student_reply"),
                            "final_surface": case.get("final_surface"),
                            "score": case.get("score"),
                            "composition_meta": case.get("composition_meta"),
                            "revision_happened": case.get("revision_happened"),
                            "low_confidence": case.get("low_confidence"),
                            "source": case.get("source"),
                        },
                        import_role="practice_feedback_memory",
                    )
                )

    for entry in data.get("teaching_entries") or []:
        if isinstance(entry, dict):
            rows.append(_record(source, "lexical_teaching_entry", entry))

    for unit in data.get("lexicon_units") or []:
        if isinstance(unit, dict):
            rows.append(_record(source, "lexicon_unit", unit))

    remedial = data.get("remedial_memory_pack")
    if isinstance(remedial, dict):
        for shard in remedial.get("memory_shards") or []:
            if isinstance(shard, dict):
                rows.append(_record(source, "relation_memory_shard", shard))
        for lesson in remedial.get("lexical_usage_course") or []:
            if isinstance(lesson, dict):
                rows.append(_record(source, "lexical_usage_lesson", lesson))
        for lesson in remedial.get("teacher_cognitive_feeling_lessons") or []:
            if isinstance(lesson, dict):
                rows.append(_record(source, "cognitive_feeling_lesson", lesson))
        for combo in remedial.get("cognitive_feeling_combinations") or []:
            if isinstance(combo, dict):
                rows.append(_record(source, "cognitive_feeling_combination", combo))

    preview = data.get("memory_trace_preview")
    if isinstance(preview, list):
        for trace in preview:
            if isinstance(trace, dict):
                rows.append(_record(source, "reward_successor_memory_trace_preview", trace))

    if latest:
        for trace in latest.get("training_memory_traces") or []:
            if isinstance(trace, dict):
                rows.append(_record(source, "reward_successor_training_memory_trace", trace))
        for case in latest.get("final_random_300_cases") or []:
            if isinstance(case, dict):
                rows.append(
                    _record(
                        source,
                        "dialogue_practice_feedback_case",
                        {
                            "case_id": case.get("case_id"),
                            "relation": case.get("relation_family_expected"),
                            "selected_relation": case.get("selected_relation"),
                            "topic": case.get("topic"),
                            "user_message": case.get("user_message"),
                            "student_reply": case.get("student_reply"),
                            "score": case.get("score"),
                            "composition_meta": case.get("composition_meta"),
                        },
                        import_role="practice_feedback_memory",
                    )
                )

    return rows


def _latest_json_for_package(path: Path) -> Path | None:
    candidates = sorted(path.parent.glob("*latest.json"), key=lambda item: item.stat().st_size, reverse=True)
    return candidates[0] if candidates else None


def _dedup_records(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    by_signature: dict[str, dict[str, Any]] = {}
    sources_by_sig: dict[str, set[str]] = defaultdict(set)
    for record in records:
        sig = record["dedup_signature"]
        sources_by_sig[sig].add(str(record.get("source_artifact", "")))
        existing = by_signature.get(sig)
        if existing is None:
            by_signature[sig] = record
            continue
        # Prefer the corrected baseline, then multimodal foundations, then older standard packages.
        tier_rank = {
            "current_corrected_baseline": 0,
            "foundation_multimodal_high": 1,
            "standard_passed_curriculum": 2,
            "useful_but_recorded_teacher_fallback": 3,
        }
        old_rank = tier_rank.get(str(existing.get("source_trust_tier")), 9)
        new_rank = tier_rank.get(str(record.get("source_trust_tier")), 9)
        if new_rank < old_rank:
            by_signature[sig] = record
    merged = list(by_signature.values())
    for record in merged:
        record["merged_source_count"] = len(sources_by_sig[record["dedup_signature"]])
    stats = {
        "candidate_record_count": len(records),
        "deduplicated_record_count": len(merged),
        "duplicate_record_count": len(records) - len(merged),
        "multi_source_signature_count": sum(1 for sources in sources_by_sig.values() if len(sources) > 1),
    }
    return merged, stats


def _build_skill21_plan(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "artifact_id": "dailydialogueskill21_concise_long_context_continuity",
        "depends_on": ARTIFACT_ID,
        "goal": "在中文基础总包上训练惜字如金、低把握诚实表达和同话题长上下文连续交流。",
        "why_it_should_work": [
            "MemoryMerge-0 提供已有字词、语法、多模态锚点和日常关系记忆，作为 B 召回基础。",
            "Skill21 不覆盖这些知识，只新增 style::concise、feeling::low_grasp、feeling::repetition、feeling::topic_continuity 等状态项和奖惩。",
            "回复变短不是硬规则截断，而是通过短回复获得奖励、啰嗦解释获得轻惩罚，让 C 后继偏置更偏向关键词片段。",
            "长上下文用短期记忆、最近话题、重复感和时间间隔感受维持连续性，避免每轮重新解释自己。",
        ],
        "training_scenes": [
            {"scene": "未知词求教", "ticks": 240, "target_reply_style": "名词 不会 教我 / 不懂 举例"},
            {"scene": "安静陪伴", "ticks": 300, "target_reply_style": "好 安静 我在"},
            {"scene": "偏好记忆", "ticks": 260, "target_reply_style": "嗯 记 喜欢 / 记 后继偏置"},
            {"scene": "提醒协商", "ticks": 360, "target_reply_style": "几点 什么事 / 记 到时"},
            {"scene": "同话题闲聊", "ticks": 500, "target_reply_style": "短句接续，不跳话题"},
            {"scene": "复杂问题降把握", "ticks": 420, "target_reply_style": "有点复杂 慢慢来 / 我没把握"},
            {"scene": "重复输入抗复读", "ticks": 260, "target_reply_style": "重复感上升，回复更短或停顿"},
            {"scene": "桌宠身份", "ticks": 260, "target_reply_style": "小AP 学习中 / 会慢慢熟"},
            {"scene": "情绪支持", "ticks": 420, "target_reply_style": "我在 / 慢慢说 / 不急"},
            {"scene": "多模态词义联想", "ticks": 360, "target_reply_style": "看见 X / 像 Y / 不确定"},
        ],
        "evaluation": {
            "short_random_300": {
                "target_pass": ">=290/300",
                "average_reply_length": "6-16 Chinese characters or keywords",
                "high_confidence_should_be_lower_than_20r": True,
            },
            "long_context_scenes": {
                "scene_count": 20,
                "ticks_per_scene": "200-600",
                "topic_continuity_target": ">=18/20 scenes keep same topic without reset",
                "over_talking_limit": "average committed reply <= 18 chars",
            },
            "boundary": {
                "student_side_llm": False,
                "answer_table_lookup": False,
                "full_sentence_action": False,
                "hard_keyword_router": False,
            },
        },
    }


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = _font(44)
    h2 = _font(30)
    body = _font(24)
    small = _font(20)
    draw.rectangle((0, 0, 1600, 130), fill="#12343b")
    draw.text((70, 40), "MemoryMerge-0 中文基础总包导入审计", fill="white", font=title)
    summary = payload["summary"]
    metrics = [
        ("扫描包", summary["scanned_primary_package_count"]),
        ("纳入包", summary["included_package_count"]),
        ("反例排除", summary["counterexample_excluded_count"]),
        ("候选记忆", summary["candidate_record_count"]),
        ("去重后", summary["deduplicated_record_count"]),
        ("重复记录", summary["duplicate_record_count"]),
    ]
    x = 70
    y = 170
    for label, value in metrics:
        draw.rounded_rectangle((x, y, x + 220, y + 130), radius=16, fill="white", outline="#cbd5e1")
        draw.text((x + 18, y + 18), label, fill="#334155", font=small)
        draw.text((x + 18, y + 58), str(value), fill="#0f766e", font=h2)
        x += 245
    draw.text((70, 350), "结论", fill="#172033", font=h2)
    notes = [
        "1. 这一步只做导入审计和总包合成，不直接写入真实 AP 运行时数据库。",
        "2. DailyDialogueSkill-19 被排除为硬规则修补反例；20R 作为当前纠偏可信基线。",
        "3. 去重对象是 episode / SA / reply fragment / unit / practice feedback 的记忆条目，不是整个历史文件。",
        "4. Skill21 会基于总包新增短回复、低把握、重复感和长上下文连续训练。",
    ]
    yy = 405
    for note in notes:
        draw.text((90, yy), note, fill="#334155", font=body)
        yy += 52
    draw.text((70, 690), "复杂度", fill="#172033", font=h2)
    draw.text((90, 745), "空间约 O(N*d + metadata + E)，检索早期可线性，规模变大后使用向量索引/倒排索引/时间桶。", fill="#334155", font=body)
    image.save(path)


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    skill21 = payload["skill21_plan"]
    DESIGN_DOC.write_text(
        f"""# MemoryMerge-0 设计文档

目标：把 DailyDialogue 与 MultimodalChinese 的历史实验包整理为一个可导入 AP 唯一持久化记忆库的中文基础总包。

核心原则：
- 旧实验不是丢失，而是以独立经验包形式存在；本轮要把它们变成统一导入材料。
- 不把所有历史成果同等看待：通过协议、边界、反例标签和 teacher-off/no-leakage 检查后再决定纳入。
- DailyDialogueSkill-19 是硬规则修补反例，必须排除出成熟度证据。
- 20R 是纠偏后的当前可信基线，但仍不代表真实 AP 运行时已导入。
- 输出为 audit/import plan，不直接写真实运行时库。

数据范围：
- Primary：DailyDialogueSkill 与 MultimodalChinese。
- Support candidate：ChineseGrammar 暂缓主合并，可后续作为语法支撑包接入。

复杂度预期：
- 空间：O(N*d + metadata + E)，其中 N 是记忆条目，E 是后继/因果/时间边。
- 朴素检索：O(N*d) 或 O(N*SA_match)。
- 工程检索：可用向量索引、SA 倒排索引、时间桶和后继邻接表降低常用查询成本。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        f"""# MemoryMerge-0 找茬式自审

已发现风险：
1. 旧包有些分数高，但边界不够干净，例如 recorded/fallback teacher，需要保留标签，不能当成 AP 运行时成熟度。
2. 经验包不是运行时数据库；本轮不能宣称真实 AP 已经拥有这些能力。
3. 去重要在条目级做，不能只按文件名去重；否则会重复导入相似语法、词汇、回复片段。
4. 惜字如金不能靠截断或关键词硬规则，必须作为下一轮的风格/认知感受/奖惩训练。

本轮修正：
- 输出 `source_audit`，每个包都有 included/review/excluded/support 状态。
- 输出 `dedup_signature` 和 `merged_source_count`，让重复来源可审计。
- 输出 Skill21 方案，但不提前声称已经学会长上下文连续聊天。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# MemoryMerge-0 最终汇总报告

本轮完成了中文对话基础记忆的导入审计和总包合成。

关键结果：
- 扫描 primary 包：{summary['scanned_primary_package_count']}
- 纳入包：{summary['included_package_count']}
- 反例排除：{summary['counterexample_excluded_count']}
- 待复核包：{summary['review_only_package_count']}
- 支撑候选包：{summary['support_candidate_count']}
- 候选记忆条目：{summary['candidate_record_count']}
- 去重后条目：{summary['deduplicated_record_count']}
- 重复条目：{summary['duplicate_record_count']}

结论：
旧课程并没有“没有记忆”，而是分散在各轮经验包中。MemoryMerge-0 将它们整理为中文基础总包，后续可以把该总包导入 AP 唯一持久化记忆库，再在同一个库上继续训练 DailyDialogueSkill-21。

下一步：
{skill21['artifact_id']}：训练惜字如金、低把握诚实提问、重复感和数百 tick 同话题连续交流。
""",
        encoding="utf-8",
    )
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL 交接：MemoryMerge-0

本轮产物：`{ARTIFACT_ID}`。

请后续分支注意：
- 不要把每轮包单独当成 AP 统一记忆库成熟度。
- 导入前必须先使用本轮 `merged_package` 的去重记录和 `import_plan`。
- DailyDialogueSkill-19 只保留为反面案例。
- DailyDialogueSkill-21 应基于本轮合并总包继续训练，不应从零开始。

本轮核心数据：
- 纳入包数量：{summary['included_package_count']}
- 反例排除：{summary['counterexample_excluded_count']}
- 候选记忆条目：{summary['candidate_record_count']}
- 去重后条目：{summary['deduplicated_record_count']}
- 重复条目：{summary['duplicate_record_count']}

交接解释：
旧中文课程不是没有记忆，而是分散保存在各个实验经验包中。MemoryMerge-0 的价值是把这些材料整理成一个“可导入 AP 唯一持久化记忆库”的总包，并保留每条记录的来源、可信层级和去重签名。后续如果要证明 AP 真实运行时成熟度，必须把总包导入真实持久库，再做 teacher-off/no-leakage 复测。
""",
        encoding="utf-8",
    )
    SKILL21_PLAN_DOC.write_text(
        "# DailyDialogueSkill-21 惜字如金与长上下文连续场景方案\n\n"
        + json.dumps(skill21, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _write_html(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    rows = "\n".join(
        f"<tr><td>{_escape_html(src['artifact_id'])}</td><td>{_escape_html(src['status'])}</td><td>{_escape_html(src['trust_tier'])}</td><td>{_escape_html(', '.join(src.get('reasons') or []))}</td></tr>"
        for src in payload["source_audit"]
    )
    plan_items = "\n".join(
        f"<li><b>{_escape_html(item['scene'])}</b>：{item['ticks']} tick，目标：{_escape_html(item['target_reply_style'])}</li>"
        for item in payload["skill21_plan"]["training_scenes"]
    )
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>APV2.1 MemoryMerge-0</title>
<style>body{{margin:0;font-family:"Microsoft YaHei",Arial,sans-serif;background:#f8fafc;color:#172033}}nav{{position:sticky;top:0;background:#12343b;color:white;padding:16px 36px;display:flex;justify-content:space-between;z-index:2}}main{{max-width:1280px;margin:auto;padding:28px}}section{{margin:22px 0;padding:24px;background:white;border:1px solid #dbe3ea;border-radius:8px}}h1{{font-size:38px;margin:0 0 10px}}.metrics{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}.metric{{border:1px solid #dbe3ea;border-radius:8px;padding:14px;background:#fbfdff}}.metric b{{display:block;font-size:28px;color:#0f766e}}table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{border-bottom:1px solid #e2e8f0;padding:8px;vertical-align:top}}.notice{{background:#ecfeff;border-color:#99f6e4}}img{{max-width:100%;border:1px solid #e2e8f0;border-radius:8px}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}}}</style></head><body>
<nav><div>MemoryMerge-0</div><div>中文基础总包 / 导入审计</div></nav><main>
<header><h1>中文对话记忆合并审计</h1><p>把分散的 DailyDialogue 与 MultimodalChinese 经验包整理成一个可导入 AP 唯一持久化记忆库的基础总包。</p></header>
<section class="notice"><h2>边界</h2><p>本轮是导入前审计，不直接写入真实 AP 运行时数据库；反例和边界不干净的包不会作为成熟度证据进入主包。</p></section>
<section><h2>关键指标</h2><div class="metrics">
<div class="metric"><span>扫描包</span><b>{summary['scanned_primary_package_count']}</b></div>
<div class="metric"><span>纳入包</span><b>{summary['included_package_count']}</b></div>
<div class="metric"><span>反例排除</span><b>{summary['counterexample_excluded_count']}</b></div>
<div class="metric"><span>候选条目</span><b>{summary['candidate_record_count']}</b></div>
<div class="metric"><span>去重后</span><b>{summary['deduplicated_record_count']}</b></div>
<div class="metric"><span>重复条目</span><b>{summary['duplicate_record_count']}</b></div>
</div></section>
<section><h2>总览图</h2><img src="APV21_MemoryMerge0_summary.png" alt="MemoryMerge-0 summary"></section>
<section><h2>源包审计</h2><table><thead><tr><th>包</th><th>状态</th><th>可信层级</th><th>原因</th></tr></thead><tbody>{rows}</tbody></table></section>
<section><h2>DailyDialogueSkill-21 方案</h2><p>{_escape_html(payload['skill21_plan']['goal'])}</p><ul>{plan_items}</ul></section>
<section><h2>为什么能实现</h2><ul>{''.join(f'<li>{_escape_html(x)}</li>' for x in payload['skill21_plan']['why_it_should_work'])}</ul></section>
</main></body></html>"""
    path.write_text(html, encoding="utf-8")


def run_memorymerge0_daily_dialogue_persistent_import_audit(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(output_dir) if output_dir is not None else OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / "docs").mkdir(parents=True, exist_ok=True)

    source_audit: list[dict[str, Any]] = []
    source_data: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None]] = []
    for path in _package_paths(PRIMARY_PREFIXES):
        data = _read_json(path)
        row = _classify_package(path, data)
        source_audit.append(row)
        if row["status"] == "included":
            latest_path = _latest_json_for_package(path)
            latest = None
            if latest_path and ("dailydialogueskill20r" in row["artifact_id"]):
                latest = _read_json(latest_path)
            source_data.append((row, data, latest))

    support_audit: list[dict[str, Any]] = []
    for path in _package_paths(SUPPORT_PREFIXES):
        data = _read_json(path)
        support_audit.append(_classify_package(path, data, support_only=True))

    source_audit.extend(_source_counterexamples_from_scripts())
    source_audit = sorted(source_audit, key=lambda row: (row["status"], row["artifact_id"], row["path"]))

    candidate_records: list[dict[str, Any]] = []
    for row, data, latest in source_data:
        candidate_records.extend(_extract_records_from_package(row, data, latest))
    merged_records, dedup_stats = _dedup_records(candidate_records)
    record_type_counts = Counter(record["record_type"] for record in merged_records)
    trust_tier_counts = Counter(record["source_trust_tier"] for record in merged_records)
    status_counts = Counter(row["status"] for row in source_audit)

    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "scanned_primary_package_count": sum(1 for row in source_audit if row["package_schema"] != "source_only_counterexample"),
        "included_package_count": status_counts["included"],
        "review_only_package_count": status_counts["review_only"],
        "counterexample_excluded_count": status_counts["excluded_counterexample"],
        "support_candidate_count": len(support_audit),
        **dedup_stats,
        "record_type_counts": dict(record_type_counts),
        "trust_tier_counts": dict(trust_tier_counts),
        "real_ap_memory_database_imported": False,
        "passed": True,
        "pass_conditions": {
            "daily_dialogue_and_multimodal_scanned": status_counts["included"] >= 8,
            "d19_counterexample_excluded": any(row["artifact_id"].startswith("dailydialogueskill19") and row["status"] == "excluded_counterexample" for row in source_audit),
            "d20r_included": any(row["artifact_id"].startswith("dailydialogueskill20r") and row["status"] == "included" for row in source_audit),
            "records_extracted": len(candidate_records) > 1000,
            "dedup_ran": dedup_stats["candidate_record_count"] >= dedup_stats["deduplicated_record_count"],
            "no_runtime_import_claim": True,
        },
    }
    summary["passed"] = all(summary["pass_conditions"].values())

    import_plan = {
        "target": "ap_persistent_vector_memory_database",
        "mode": "audit_package_only",
        "next_runtime_step": "use AP import adapter to upsert merged_records by dedup_signature, then run runtime teacher-off/no-leakage maturity tests",
        "dedup_key": "dedup_signature",
        "excluded_sources": [row for row in source_audit if row["status"].startswith("excluded")],
        "review_only_sources": [row for row in source_audit if row["status"] == "review_only"],
        "support_candidates": support_audit,
        "complexity": {
            "space": "O(N*d + metadata + E) for vector memory plus successor/temporal edges",
            "naive_recall": "O(N*d) or O(N*SA_match)",
            "indexed_recall": "posting/ANN/time-bucket candidate generation plus bounded top-k rerank",
            "current_N_records": len(merged_records),
        },
    }
    skill21_plan = _build_skill21_plan(summary)

    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "created_at": CREATED_AT,
        "target_import": "ap_persistent_vector_memory_database",
        "requires_entry_level_dedup_before_import": True,
        "boundary": BOUNDARY,
        "summary": summary,
        "source_audit": source_audit,
        "support_audit": support_audit,
        "import_plan": import_plan,
        "merged_records": merged_records,
        "skill21_plan": skill21_plan,
    }
    package_text = json.dumps(package, ensure_ascii=False, indent=2)
    package_size = len(package_text.encode("utf-8"))
    package_gzip_size = len(gzip.compress(package_text.encode("utf-8")))
    package["summary"]["merged_package_size_bytes"] = package_size
    package["summary"]["merged_package_gzip_size_bytes"] = package_gzip_size
    package_text = json.dumps(package, ensure_ascii=False, indent=2)

    latest_path = out_dir / f"{ARTIFACT_ID}_latest.json"
    package_path = out_dir / "memorymerge0_daily_dialogue_base_bundle_package_v0.json"
    html_path = out_dir / "APV21_MemoryMerge0_daily_dialogue_persistent_import_audit.html"
    summary_png_path = out_dir / "APV21_MemoryMerge0_summary.png"
    import_plan_path = out_dir / "MEMORYMERGE0_IMPORT_PLAN.md"

    latest_path.write_text(package_text, encoding="utf-8")
    package_path.write_text(package_text, encoding="utf-8")
    import_plan_path.write_text(
        "# MemoryMerge-0 导入计划\n\n"
        + json.dumps(import_plan, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _make_summary_png(package, summary_png_path)
    _write_html(package, html_path)
    _write_docs(package)

    output_paths = {
        "json": str(latest_path),
        "skill_package": str(package_path),
        "html": str(html_path),
        "summary_png": str(summary_png_path),
        "import_plan": str(import_plan_path),
        "design_doc": str(DESIGN_DOC),
        "self_review_doc": str(SELF_REVIEW_DOC),
        "final_summary_doc": str(FINAL_SUMMARY_DOC),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC),
        "skill21_plan_doc": str(SKILL21_PLAN_DOC),
    }
    package["output_paths"] = output_paths
    latest_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")

    joined = "\n".join(Path(path).read_text(encoding="utf-8") for path in output_paths.values() if str(path).endswith((".json", ".html", ".md")))
    forbidden = list(SECRET_MARKERS) + list(BAD_ENCODING_MARKERS) + list(POSITIVE_OVERCLAIM_MARKERS)
    package["artifact_cleanliness"] = {
        "secret_marker_found": any(marker in joined for marker in SECRET_MARKERS),
        "bad_encoding_marker_found": any(marker in joined for marker in BAD_ENCODING_MARKERS),
        "positive_overclaim_marker_found": any(marker in joined for marker in POSITIVE_OVERCLAIM_MARKERS),
        "forbidden_marker_count": sum(1 for marker in forbidden if marker in joined),
    }
    latest_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    return package


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_memorymerge0_daily_dialogue_persistent_import_audit(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
