from __future__ import annotations

import json
import hashlib
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
REPORTS = ROOT / "reports"
PROTOCOL_VERSION = "GL-STP-v1-20260607"


VOLATILE_CANONICAL_KEYS = {
    "created_at",
    "generated_at",
    "updated_at",
    "source_path",
    "absolute_path",
    "html_path",
    "image_data_url",
    "audio_data_url",
    "data_url",
    "base64",
    "png_base64",
    "mp3_base64",
    "wav_base64",
    "display_only",
}


SKIP_TEXT_KEYS = {
    "audio_data_url",
    "image_data_url",
    "data_url",
    "png_base64",
    "base64",
    "wav_base64",
    "mp3_base64",
    "bytes",
}


def _lower_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).lower()


def _safe_load_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonicalize_for_package_hash(value: Any) -> Any:
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key, item in sorted(value.items(), key=lambda pair: str(pair[0])):
            key_s = str(key)
            if key_s.lower() in VOLATILE_CANONICAL_KEYS:
                continue
            result[key_s] = _canonicalize_for_package_hash(item)
        return result
    if isinstance(value, list):
        return [_canonicalize_for_package_hash(item) for item in value]
    if isinstance(value, str):
        if value.startswith("data:"):
            return "<data-url-omitted>"
        return value
    return value


def _canonical_package_hash(data: dict[str, Any]) -> str:
    canonical = _canonicalize_for_package_hash(data)
    payload = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _walk(value: Any, prefix: str = ""):
    if isinstance(value, dict):
        for key, item in value.items():
            key_s = str(key)
            next_prefix = f"{prefix}.{key_s}" if prefix else key_s
            yield next_prefix, key_s, item
            if key_s in SKIP_TEXT_KEYS:
                continue
            yield from _walk(item, next_prefix)
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            yield f"{prefix}[{idx}]", str(idx), item


def _collect_evidence(data: dict[str, Any]) -> dict[str, Any]:
    keys: Counter[str] = Counter()
    truthy: Counter[str] = Counter()
    falsy: Counter[str] = Counter()
    numeric: defaultdict[str, list[float]] = defaultdict(list)
    text_parts: list[str] = []
    list_lengths: dict[str, int] = {}

    for full_key, key, value in _walk(data):
        key_l = key.lower()
        keys[key_l] += 1
        if isinstance(value, bool):
            if value:
                truthy[key_l] += 1
            else:
                falsy[key_l] += 1
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            numeric[key_l].append(float(value))
        elif isinstance(value, str):
            if len(value) <= 300 and not value.startswith("data:"):
                text_parts.append(value.lower())
        elif isinstance(value, list):
            list_lengths[full_key.lower()] = len(value)

    top_text = " ".join(text_parts[:8000])
    return {
        "keys": keys,
        "truthy": truthy,
        "falsy": falsy,
        "numeric": numeric,
        "text": top_text,
        "list_lengths": list_lengths,
    }


def _metric_max(evidence: dict[str, Any], names: list[str]) -> float:
    numeric: dict[str, list[float]] = evidence["numeric"]
    vals: list[float] = []
    for name in names:
        vals.extend(numeric.get(name.lower(), []))
    return max(vals) if vals else 0.0


def _list_len_max(evidence: dict[str, Any], patterns: list[str]) -> int:
    best = 0
    for key, length in evidence["list_lengths"].items():
        if any(pattern in key for pattern in patterns):
            best = max(best, length)
    return best


def _has_any(evidence: dict[str, Any], terms: list[str]) -> bool:
    text = evidence["text"]
    keys = evidence["keys"]
    for term in terms:
        term_l = term.lower()
        if term_l in text:
            return True
        if any(term_l in key for key in keys):
            return True
    return False


def _bool_true(evidence: dict[str, Any], names: list[str]) -> bool:
    truthy = evidence["truthy"]
    return any(truthy.get(name.lower(), 0) > 0 for name in names)


def _bool_false(evidence: dict[str, Any], names: list[str]) -> bool:
    falsy = evidence["falsy"]
    return any(falsy.get(name.lower(), 0) > 0 for name in names)


def _bool_bad_true(evidence: dict[str, Any], names: list[str]) -> bool:
    truthy = evidence["truthy"]
    numeric = evidence["numeric"]
    for name in names:
        name_l = name.lower()
        if truthy.get(name_l, 0) > 0:
            return True
        if max(numeric.get(name_l, [0.0])) > 0:
            return True
    return False


def _case_count(evidence: dict[str, Any]) -> int:
    max_metric = int(
        _metric_max(
            evidence,
            [
                "case_count",
                "unit_teacher_off_case_count",
                "teacher_off_case_count",
                "grammar_case_count",
                "random_case_count",
                "accepted_case_count",
                "final_correct_count",
            ],
        )
    )
    max_list = _list_len_max(
        evidence,
        [
            "cases",
            "unit_cases",
            "grammar_cases",
            "episodes",
            "tasks",
            "test_cases",
        ],
    )
    return max(max_metric, max_list)


def _tick_count(evidence: dict[str, Any]) -> int:
    return max(
        int(_metric_max(evidence, ["tick_count", "canvas_action_tick_count", "public_tick_count"])),
        _list_len_max(evidence, ["tick_replay", "ticks", "frames"]),
    )


def _score_action_grain(evidence: dict[str, Any]) -> tuple[int, list[str]]:
    notes: list[str] = []
    score = 0
    if _has_any(
        evidence,
        [
            "action_grain_contract",
            "language_micro_action_contract",
            "action registry",
            "allowed_language_actions",
            "experience_primitives",
            "candidate_contract",
            "contract",
            "行动合同",
        ],
    ):
        score += 7
    else:
        notes.append("缺少显式基础行动器/行动合同字段")

    primitive_terms = [
        "type_char",
        "erase_char",
        "read_buffer",
        "draw_segment",
        "draw_line",
        "draw_point",
        "erase_region",
        "observe_canvas",
        "primitive_action",
        "action_event_count",
        "move_gaze_to",
        "focus_controlled_window",
        "readback_text",
    ]
    if _has_any(evidence, primitive_terms) or _metric_max(evidence, ["action_event_count", "primitive_action_atom_count"]) > 0:
        score += 7
    else:
        notes.append("基础行动执行证据偏少")

    if _has_any(evidence, ["slot", "parameter", "param", "rebind", "binding", "bbox", "from", "to", "带参"]):
        score += 3
    else:
        notes.append("带参行动/槽位绑定证据不足")

    bad_packed = _bool_bad_true(
        evidence,
        [
            "packed_sentence_action",
            "one_tick_reply_action",
            "full_sentence_template_reply",
            "answer_table_lookup",
            "reply_selected_as_full_template",
        ],
    )
    if bad_packed:
        notes.append("存在整句/模板/答案表风险")
    elif _bool_false(
        evidence,
        [
            "packed_sentence_action",
            "one_tick_reply_action",
            "full_sentence_template_reply",
            "answer_table_lookup",
            "reply_selected_as_full_template",
        ],
    ) or _has_any(evidence, ["forbidden_packed_actions", "禁止", "not answer tables"]):
        score += 3
    else:
        notes.append("未显式声明无整句/答案表行动")

    return min(score, 20), notes


def _score_seed_trigger(evidence: dict[str, Any]) -> tuple[int, list[str]]:
    notes: list[str] = []
    score = 0
    if _has_any(evidence, ["seed", "trigger", "innate", "bias", "teacher_demo", "teacher_schedule", "action_bias", "先天", "触发"]):
        score += 5
    else:
        notes.append("缺少行动先天偏置/初始触发入口元数据")

    if _has_any(evidence, ["state_pool", "state field", "state_field", "state_items", "状态池", "状态场"]):
        score += 4
    else:
        notes.append("缺少行动进入状态池的显式证据字段")

    if _has_any(evidence, ["action_feedback", "feedback_sa", "feedback_event", "action_effect", "反馈"]):
        score += 4
    else:
        notes.append("缺少行动反馈作为独立 SA 的证据")

    if _has_any(evidence, ["memory", "successor", "b/c", "successor_bias", "recall", "后继", "召回"]):
        score += 2
    else:
        notes.append("缺少 B/C 召回或后继偏置字段")

    return min(score, 15), notes


def _score_information_binding(evidence: dict[str, Any]) -> tuple[int, list[str]]:
    notes: list[str] = []
    score = 0
    if _has_any(evidence, ["cognitive_feelings", "feeling", "mismatch", "confidence", "low_confidence", "违和", "把握"]):
        score += 4
    else:
        notes.append("缺少认知感受字段")

    if _has_any(evidence, ["slot_binding", "relation", "relationship", "usage_slots", "object", "scene", "glyph", "audio", "multimodal", "关系", "场景"]):
        score += 5
    else:
        notes.append("对象/关系/多模态绑定证据不足")

    if _has_any(evidence, ["contrast", "negative", "interference", "distractor", "conflict", "反例", "干扰"]):
        score += 3
    else:
        notes.append("缺少反例/相似干扰")

    if _tick_count(evidence) > 0 or _has_any(evidence, ["same_tick", "sequence", "tick_replay", "连续"]):
        score += 3
    else:
        notes.append("缺少 tick/序列绑定证据")

    return min(score, 15), notes


def _score_practice_feedback(evidence: dict[str, Any]) -> tuple[int, list[str]]:
    notes: list[str] = []
    score = 0
    cases = _case_count(evidence)
    if cases >= 100:
        score += 6
    elif cases >= 30:
        score += 5
    elif cases >= 10:
        score += 4
    elif cases > 0:
        score += 2
        notes.append("练习样本偏少")
    else:
        notes.append("缺少练习 case 计数")

    if _has_any(evidence, ["feedback", "reward", "punishment", "score_after_commit", "action_feedback", "奖惩", "反馈"]):
        score += 5
    else:
        notes.append("缺少奖惩/反馈细化证据")

    if _has_any(evidence, ["revision", "repair", "erase", "retry", "mismatch", "failure_recovery", "修订", "擦除"]):
        score += 5
    else:
        notes.append("缺少修订/失败恢复证据")

    if _has_any(evidence, ["retention", "interference", "delay", "long", "mixed", "保持", "延迟", "混合"]):
        score += 4
    else:
        notes.append("缺少保持/干扰/延迟练习")

    return min(score, 20), notes


def _score_generalization(evidence: dict[str, Any]) -> tuple[int, list[str]]:
    notes: list[str] = []
    score = 0
    if _has_any(evidence, ["random", "unseen", "new_combination", "transfer", "generalization", "泛化", "未见", "迁移"]):
        score += 6
    else:
        notes.append("缺少未见/随机/迁移测试证据")

    if _has_any(evidence, ["user_input", "selftest", "manual", "accepted_case", "rejected_case", "用户输入", "自测"]):
        score += 5
    else:
        notes.append("缺少用户/手工/自测输入证据")

    if _has_any(evidence, ["interference", "distractor", "delay", "retention", "stress", "干扰", "压力"]):
        score += 4
    else:
        notes.append("缺少干扰/延迟/压力测试")

    final_correct = _metric_max(evidence, ["final_correct_count", "grammar_final_correct_count", "correct_count"])
    passed = _bool_true(evidence, ["passed"]) or _has_any(evidence, ["pass_conditions"])
    if final_correct > 0 or passed:
        score += 5
    else:
        notes.append("缺少最终通过/正确计数")

    return min(score, 20), notes


def _score_teacher_off(evidence: dict[str, Any]) -> tuple[int, list[str]]:
    notes: list[str] = []
    score = 0
    if _bool_true(evidence, ["teacher_off"]) or _has_any(evidence, ["teacher-off", "teacher_off_signal", "no-answer", "no_leakage"]):
        score += 4
    else:
        notes.append("缺少 teacher-off 明示")

    bad_leak = _bool_bad_true(
        evidence,
        [
            "answer_in_prompt",
            "process_hint_in_prompt",
            "hidden_solver",
            "provider_called",
            "live_llm",
            "answer_table_lookup",
        ],
    )
    if bad_leak:
        notes.append("存在潜在答案/过程/solver/provider 泄漏字段")
    elif _bool_false(
        evidence,
        [
            "answer_in_prompt",
            "process_hint_in_prompt",
            "hidden_solver",
            "provider_called",
            "live_llm",
            "answer_table_lookup",
        ],
    ) or _has_any(evidence, ["provider_called_count", "live_llm_count", "hidden_solver", "no solver", "no-leakage"]):
        score += 4
    else:
        notes.append("缺少 no-leakage / no-solver 明示字段")

    if _has_any(evidence, ["boundary", "boundary_flags", "边界"]):
        score += 2
    else:
        notes.append("缺少边界字段")

    return min(score, 10), notes


def _readiness_level_for(score: int) -> str:
    if score < 10:
        return "not-ready"
    if score < 25:
        return "minimal-evidence"
    if score < 40:
        return "seed-importable"
    if score < 60:
        return "evidence-rich"
    if score < 75:
        return "bundle-candidate"
    if score < 90:
        return "strong-bundle-candidate"
    return "runtime-import-priority"


def _legacy_level_for(score: int) -> str:
    if score < 10:
        return "untested"
    if score < 25:
        return "baseline-probed"
    if score < 40:
        return "seeded"
    if score < 60:
        return "practiced"
    if score < 75:
        return "near-generalized"
    if score < 90:
        return "random-passed"
    return "product-ready"


def _is_language_family(family: str, artifact_id: str) -> bool:
    text = f"{family} {artifact_id}".lower()
    return any(
        token in text
        for token in (
            "chinesegrammar",
            "dailydialogue",
            "commonsense",
            "multimodalchinese",
            "language",
            "dialogue",
        )
    )


def _has_language_micro_action_evidence(evidence: dict[str, Any]) -> bool:
    return (
        _metric_max(evidence, ["type_char_count"]) > 0
        or _metric_max(evidence, ["erase_char_count"]) > 0
        or _metric_max(evidence, ["read_buffer_count"]) > 0
        or _bool_true(evidence, ["per_tick_character_action", "charwise_output_actions", "reread_revision_loop"])
        or _has_any(
            evidence,
            [
                "type_char",
                "erase_char",
                "read_buffer",
                "language_micro_action_contract",
                "charwise_language_draft_curriculum",
            ],
        )
    )


def _family(path: Path, artifact_id: str) -> str:
    source = artifact_id or path.parent.name
    match = re.match(r"([a-zA-Z]+)", source)
    return match.group(1).lower() if match else "misc"


def _artifact_id(path: Path, data: dict[str, Any]) -> str:
    for key in ("artifact_id", "experiment_id", "skill_id", "package_id", "schema_id"):
        value = data.get(key)
        if isinstance(value, str) and value:
            return value
    summary = data.get("mastery_summary") or data.get("summary") or {}
    if isinstance(summary, dict):
        for key in ("artifact_id", "experiment_id", "skill_id", "package_id"):
            value = summary.get(key)
            if isinstance(value, str) and value:
                return value
    return path.parent.name


def audit_file(path: Path) -> dict[str, Any] | None:
    data = _safe_load_json(path)
    if data is None:
        return None
    evidence = _collect_evidence(data)
    score_parts = {}
    notes_by_part = {}
    for name, scorer in (
        ("action_grain", _score_action_grain),
        ("seed_trigger", _score_seed_trigger),
        ("information_binding", _score_information_binding),
        ("practice_feedback", _score_practice_feedback),
        ("generalization", _score_generalization),
        ("teacher_off_boundary", _score_teacher_off),
    ):
        part_score, notes = scorer(evidence)
        score_parts[name] = part_score
        notes_by_part[name] = notes

    score = int(sum(score_parts.values()))
    remediation: list[str] = []
    if not _has_any(evidence, ["standard_teacher_protocol_version", "protocol_compliance", PROTOCOL_VERSION]):
        remediation.append("needs_protocol_metadata")
    if score_parts["action_grain"] < 14:
        remediation.append("review_action_granularity")
    if score_parts["seed_trigger"] < 8:
        remediation.append("needs_seed_trigger_metadata")
    if score_parts["practice_feedback"] < 12:
        remediation.append("needs_feedback_loop_or_practice")
    if score_parts["generalization"] < 12:
        remediation.append("needs_random_or_user_generalization_test")
    if score_parts["teacher_off_boundary"] < 7:
        remediation.append("needs_teacher_off_boundary_audit")
    if _bool_bad_true(evidence, ["packed_sentence_action", "one_tick_reply_action", "full_sentence_template_reply", "answer_table_lookup"]):
        remediation.append("template_or_answer_table_risk")
    if _bool_true(evidence, ["diagnostic_only"]):
        remediation.append("diagnostic_probe_not_full_skill")
    if _bool_true(evidence, ["confirmation_token_required"]) or _has_any(evidence, ["confirmation token", "确认令牌"]):
        remediation.append("optional_high_risk_gate_present")

    artifact = _artifact_id(path, data)
    family = _family(path, artifact)
    if _is_language_family(family, artifact) and not _has_language_micro_action_evidence(evidence):
        # The user explicitly rejected relation/template-only language evidence as
        # insufficient for open-ended Chinese ability. Keep it useful, but do not
        # let large case counts promote it to high maturity without charwise trace.
        remediation.append("language_micro_action_evidence_missing")
        score = min(score, 59)

    boundary = data.get("boundary") or data.get("boundary_flags") or {}
    if isinstance(boundary, dict):
        boundary_summary = [
            key
            for key, value in boundary.items()
            if isinstance(value, bool) and value is True
        ][:8]
    else:
        boundary_summary = []

    return {
        "scoring_subject": "memory_shard_json",
        "runtime_maturity_scored": False,
        "file_sha256": _file_sha256(path),
        "canonical_package_hash": _canonical_package_hash(data),
        "artifact_id": artifact,
        "family": family,
        "relative_path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "package_evidence_score_0_100": score,
        "import_readiness_level": _readiness_level_for(score),
        "legacy_package_level_do_not_use_as_runtime_maturity": _legacy_level_for(score),
        "score_parts": score_parts,
        "case_count_estimate": _case_count(evidence),
        "tick_count_estimate": _tick_count(evidence),
        "remediation_tags": remediation,
        "boundary_summary_true": boundary_summary,
        "notes_by_part": notes_by_part,
    }


def _distribution(items: list[dict[str, Any]]) -> Counter[str]:
    counter: Counter[str] = Counter()
    for item in items:
        counter[item["import_readiness_level"]] += 1
    return counter


def _domain_bundle_rows(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        groups[item["family"]].append(item)
    rows: list[dict[str, Any]] = []
    for family, family_items in sorted(groups.items()):
        unique_canonical = {item["canonical_package_hash"] for item in family_items}
        exact_file_hashes = {item["file_sha256"] for item in family_items}
        avg_evidence = sum(i["package_evidence_score_0_100"] for i in family_items) / len(family_items)
        best = max(family_items, key=lambda i: i["package_evidence_score_0_100"])
        case_total_upper = sum(i["case_count_estimate"] for i in family_items)
        tick_total_upper = sum(i["tick_count_estimate"] for i in family_items)
        rows.append(
            {
                "domain_bundle_id": f"{family}_domain_memory_bundle_candidate",
                "family": family,
                "source_shard_count": len(family_items),
                "unique_file_hash_count": len(exact_file_hashes),
                "unique_canonical_package_hash_count": len(unique_canonical),
                "exact_duplicate_file_count": len(family_items) - len(exact_file_hashes),
                "canonical_duplicate_package_count": len(family_items) - len(unique_canonical),
                "avg_package_evidence_score": round(avg_evidence, 1),
                "best_artifact_id": best["artifact_id"],
                "best_package_evidence_score": best["package_evidence_score_0_100"],
                "case_count_upper_bound_before_dedup": case_total_upper,
                "tick_count_upper_bound_before_dedup": tick_total_upper,
                "runtime_memory_database_score_0_100": None,
                "runtime_maturity_level": "not-imported-not-tested",
            }
        )
    return sorted(rows, key=lambda row: (row["avg_package_evidence_score"], row["source_shard_count"]), reverse=True)


def _write_markdown(items: list[dict[str, Any]], json_rel: str, domain_rows: list[dict[str, Any]]) -> str:
    dist = _distribution(items)
    family_groups: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        family_groups[item["family"]].append(item)

    family_rows = []
    for family, family_items in sorted(family_groups.items()):
        avg = sum(i["package_evidence_score_0_100"] for i in family_items) / len(family_items)
        best = max(family_items, key=lambda i: i["package_evidence_score_0_100"])
        family_rows.append((family, len(family_items), avg, best))

    def table_item(item: dict[str, Any]) -> str:
        tags = ", ".join(item["remediation_tags"][:4]) or "pass"
        return (
            f"| `{item['artifact_id']}` | {item['package_evidence_score_0_100']} | {item['import_readiness_level']} | "
            f"{item['case_count_estimate']} | {item['tick_count_estimate']} | `{item['relative_path']}` | {tags} |"
        )

    top_items = sorted(items, key=lambda i: (i["package_evidence_score_0_100"], i["case_count_estimate"]), reverse=True)[:25]
    low_items = sorted(items, key=lambda i: (i["package_evidence_score_0_100"], -i["case_count_estimate"]))[:35]
    remediation_counter: Counter[str] = Counter()
    for item in items:
        remediation_counter.update(item["remediation_tags"])

    lines = [
        "# GL 标准教师协议记忆包盘点与导入准备度报告 2026-06-07",
        "",
        "## 结论",
        "",
        f"- 审计协议版本: `{PROTOCOL_VERSION}`",
        f"- 扫描 memory shard JSON: `{len(items)}`",
        f"- JSON 明细: `{json_rel}`",
        "- 本报告只做“记忆包证据盘点 / 导入准备度”初审，不是技能成熟度评分。",
        "- 单个 JSON 包是记忆打包体，不是最终运行技能；正式成熟度必须在去重后导入 AP 持久化向量记忆数据库，再做 teacher-off 测试。",
        "- 低分常见原因是旧包缺少新协议元数据；高分也只能说明适合进入领域大包导入候选，不代表 runtime product-ready。",
        "",
        "## 导入准备度分布",
        "",
        "| 导入准备度 | 数量 |",
        "|---|---:|",
    ]
    for level in [
        "not-ready",
        "minimal-evidence",
        "seed-importable",
        "evidence-rich",
        "bundle-candidate",
        "strong-bundle-candidate",
        "runtime-import-priority",
    ]:
        lines.append(f"| {level} | {dist.get(level, 0)} |")

    lines.extend(
        [
            "",
            "## 领域大包候选摘要",
            "",
            "这些行是未来 `domain_memory_bundle` manifest 的候选入口。这里的 case/tick 是去重前上界，不能直接当作导入后记忆条数。",
            "",
            "| 领域候选 | shard 数 | canonical 去重后包数 | canonical 重复数 | 平均证据分 | 最强 shard | runtime 分数 |",
            "|---|---:|---:|---:|---:|---|---|",
        ]
    )
    for row in domain_rows:
        lines.append(
            f"| {row['domain_bundle_id']} | {row['source_shard_count']} | "
            f"{row['unique_canonical_package_hash_count']} | {row['canonical_duplicate_package_count']} | "
            f"{row['avg_package_evidence_score']:.1f} | `{row['best_artifact_id']}` ({row['best_package_evidence_score']}) | not-imported-not-tested |"
        )

    lines.extend(
        [
            "",
            "## 主要缺口标签",
            "",
            "| 标签 | 数量 | 含义 |",
            "|---|---:|---|",
        ]
    )
    tag_meaning = {
        "needs_protocol_metadata": "旧包缺少新协议字段，需要补 `standard_teacher_protocol_version` / `protocol_compliance`",
        "review_action_granularity": "基础行动器证据不足或粒度需复核",
        "needs_seed_trigger_metadata": "缺少先天触发/教师触发/行动入状态池元数据",
        "needs_feedback_loop_or_practice": "练习、奖惩、反馈、修订证据不足",
        "needs_random_or_user_generalization_test": "缺少随机、未见、用户输入或组合泛化测试",
        "needs_teacher_off_boundary_audit": "teacher-off/no-leakage/no-solver 字段不足",
        "template_or_answer_table_risk": "存在整句模板、答案表或一 tick 成品风险",
        "diagnostic_probe_not_full_skill": "诊断探针，不应当作完整技能成熟度",
        "optional_high_risk_gate_present": "高风险域已有确认令牌/安全门；这是域规则，不是通用硬门槛",
        "language_micro_action_evidence_missing": "语言类缺少逐字行动/回读/擦改证据，不能按开放语言能力高成熟宣称",
    }
    for tag, count in remediation_counter.most_common():
        lines.append(f"| {tag} | {count} | {tag_meaning.get(tag, '')} |")

    lines.extend(
        [
            "",
            "## 高证据记忆 shard 候选",
            "",
            "| 记忆 shard | 包证据分 | 导入准备度 | case | tick | 路径 | 标签 |",
            "|---|---:|---|---:|---:|---|---|",
        ]
    )
    lines.extend(table_item(item) for item in top_items)

    lines.extend(
        [
            "",
            "## 优先补足对象",
            "",
            "这些包不是判定失败，而是按新协议最需要补元数据、补反馈闭环或补随机测试。",
            "",
            "| 记忆 shard | 包证据分 | 导入准备度 | case | tick | 路径 | 标签 |",
            "|---|---:|---|---:|---:|---|---|",
        ]
    )
    lines.extend(table_item(item) for item in low_items)

    lines.extend(
        [
            "",
            "## 下一步修复策略",
            "",
            "1. 先按领域生成 `domain_memory_bundle` manifest，例如 MultimodalChinese、CanvasSkill、DesktopText。",
            "2. 导入前执行记忆条目级 dedup：相同 episode/tick/action/feedback/outcome 合并，真实不同练习 episode 保留。",
            "3. 给高价值但缺元数据的旧 shard 补 `protocol_compliance` 和 `intended_import_target`。",
            "4. 对中文线继续淘汰整句模板路线，只保留逐字行动、回读修订、关系槽位和多模态锚点。",
            "5. 导入 AP 持久化向量记忆数据库后，再做 teacher-off 测试并输出正式 runtime 成熟度。",
            "",
            "## 验收说明",
            "",
            "- 脚本只读取 JSON 技能包，不调用 LLM/provider。",
            "- 脚本不会修改任何技能包，只输出审计报告。",
            "- 包证据分来自可见字段和过程证据，人工复核时可以上调或下调。",
            "- 包证据分不是 runtime 成熟度；runtime 成熟度必须在导入统一 AP 记忆库后测试。",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    paths = sorted(
        path
        for path in EXPERIMENTS.rglob("*.json")
        if ("package" in path.name.lower() or "latest" in path.name.lower())
        and "_tmp" not in str(path).lower()
    )
    items: list[dict[str, Any]] = []
    failed: list[str] = []
    for path in paths:
        item = audit_file(path)
        if item is None:
            failed.append(str(path.relative_to(ROOT)).replace("\\", "/"))
        else:
            items.append(item)

    timestamp = datetime.now(timezone.utc).isoformat()
    domain_rows = _domain_bundle_rows(items)
    json_path = REPORTS / "standard_teacher_protocol_memory_shard_inventory_20260607.json"
    md_path = REPORTS / "standard_teacher_protocol_memory_shard_inventory_20260607.md"
    payload = {
        "audit_schema": "standard_teacher_protocol_memory_shard_inventory/v2",
        "protocol_version": PROTOCOL_VERSION,
        "scoring_subject": "memory_shard_inventory_not_runtime_maturity",
        "runtime_maturity_scored": False,
        "dedup_protocol": "GL_TaskBuilder/docs/ColdSave_GL_MemoryShardImportDedupProtocol_20260607.md",
        "generated_at_utc": timestamp,
        "root": str(ROOT),
        "memory_shard_json_count": len(items),
        "failed_json_files": failed,
        "domain_bundle_candidates": domain_rows,
        "items": items,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md = _write_markdown(items, str(json_path.relative_to(ROOT)).replace("\\", "/"), domain_rows)
    md_path.write_text(md, encoding="utf-8")
    legacy_json_path = REPORTS / "standard_teacher_protocol_maturity_audit_20260607.json"
    legacy_md_path = REPORTS / "standard_teacher_protocol_maturity_audit_20260607.md"
    legacy_payload = {
        "deprecated": True,
        "reason": "Single JSON packages are memory shards, not runtime skill maturity subjects.",
        "replacement_json": str(json_path.relative_to(ROOT)).replace("\\", "/"),
        "replacement_markdown": str(md_path.relative_to(ROOT)).replace("\\", "/"),
        "dedup_protocol": "docs/ColdSave_GL_MemoryShardImportDedupProtocol_20260607.md",
    }
    legacy_json_path.write_text(json.dumps(legacy_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    legacy_md_path.write_text(
        "# 已废弃：包级成熟度审计口径\n\n"
        "这份文件名保留为兼容入口，但旧口径已废弃。单个 JSON 技能包是记忆 shard / 记忆打包体，"
        "不能作为真实运行技能成熟度主体。\n\n"
        "请改读：\n\n"
        "- `reports/standard_teacher_protocol_memory_shard_inventory_20260607.md`\n"
        "- `reports/standard_teacher_protocol_memory_shard_inventory_20260607.json`\n"
        "- `docs/ColdSave_GL_MemoryShardImportDedupProtocol_20260607.md`\n\n"
        "正式成熟度必须在 memory shards 去重后导入 AP 持久化向量记忆数据库，并通过 teacher-off/no-leakage 测试后再评分。\n",
        encoding="utf-8",
    )
    print(f"audited={len(items)} failed={len(failed)}")
    print(str(json_path))
    print(str(md_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
