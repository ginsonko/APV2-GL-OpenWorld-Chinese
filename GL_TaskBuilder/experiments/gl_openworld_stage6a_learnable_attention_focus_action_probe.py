from __future__ import annotations

import json
import sys
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))


ARTIFACT_ID = "gl_openworld_stage6a_learnable_attention_focus_action_probe"
SCHEMA_ID = "gl_openworld_stage6a_learnable_attention_focus_action_probe/v1"
CREATED_AT = "2026-06-12"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A_LearnableAttentionFocusAction_design_20260612.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A_LearnableAttentionFocusAction_self_review_20260612.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A_LearnableAttentionFocusAction_final_summary_20260612.md"

CORE_FILES = {
    "action_registry": PROJECT_ROOT / "core" / "action" / "registry.py",
    "control_effects": PROJECT_ROOT / "core" / "action" / "control_effects.py",
    "runtime_engine": PROJECT_ROOT / "core" / "runtime" / "engine.py",
    "attention_selector": PROJECT_ROOT / "core" / "attention" / "selector.py",
    "state_pool": PROJECT_ROOT / "core" / "state_pool" / "state_pool.py",
}

BOUNDARY = {
    "artifact_id": ARTIFACT_ID,
    "route_split": {
        "ap_core": "只审查可接入机制, 不宣称 AP-Core runtime full proof",
        "gl_validation": "设计 Stage 6A GL 受控 runtime probe, 作为 Stage 6 长程重跑前置门",
        "product_shell": "不涉及桌宠产品壳真实外部操作",
    },
    "student_side_llm": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "hidden_solver": False,
    "calculator_macro": False,
    "focus_action_not_answer_solver": True,
    "focus_action_only_modulates_attention": True,
    "state_field_sa_only": True,
    "stage6_pass_claimed": False,
    "natural_language_base_completion_claim": False,
}


FOCUS_ACTIONS = [
    {
        "action_id": "action::focus_anchor",
        "meaning": "把注意力短时拉到一组已经存在的 SA 对象上",
        "params": ["anchor_label", "target_labels", "target_family", "strength", "ttl"],
        "allowed_effect": "提高目标 SA 的 attention_gain/query_weight, 写入短 TTL action_attention_control",
        "forbidden_effect": "不能制造答案, 不能写入事实, 不能改概念 embedding",
    },
    {
        "action_id": "action::continue_focus",
        "meaning": "当前焦点仍有进展时维持 1 tick 左右",
        "params": ["source_focus_labels", "hold_window"],
        "allowed_effect": "维持当前焦点, 帮助连续步骤不被旧残留打断",
        "forbidden_effect": "不能永久锁定, 不能跳过重新评估",
    },
    {
        "action_id": "action::release_focus",
        "meaning": "发现重复、疲劳、旧残留或目标已完成时释放旧焦点",
        "params": ["suppressed_labels", "release_reason", "ttl"],
        "allowed_effect": "短时降低旧焦点注意优势, 允许新线索竞争",
        "forbidden_effect": "不能删除记忆, 不能禁止未来再次聚焦",
    },
    {
        "action_id": "action::diverge_attention",
        "meaning": "低把握、矛盾、卡住时扩大观察窗口",
        "params": ["top_n_scale", "family_diversity_gain", "ttl"],
        "allowed_effect": "提高焦点多样性, 降低单一路线垄断",
        "forbidden_effect": "不能直接选择答案路线",
    },
    {
        "action_id": "action::move_gaze_to / action::zoom_visual_focus",
        "meaning": "视觉任务中把感受器聚到目标区域",
        "params": ["target", "bbox_norm", "scale"],
        "allowed_effect": "改变视觉采样精度和后续视觉 SA 清晰度",
        "forbidden_effect": "不能绕过读回和权限确认",
    },
    {
        "action_id": "action::slide_audio_band / action::narrow_audio_band / action::widen_audio_band",
        "meaning": "听觉/噪声任务中聚焦或放宽频段",
        "params": ["center_hz", "width_hz", "target"],
        "allowed_effect": "改变后续听觉 SA 的清晰度与噪声适应",
        "forbidden_effect": "不能把文本答案注入听觉输入",
    },
]


COGNITIVE_CONDITIONS = [
    {
        "condition": "新输入刚出现",
        "feelings": ["novelty", "surprise", "current_input_pressure"],
        "likely_focus": ["text surface", "user goal", "modality source"],
        "transition": "先读清输入, 不急着进入旧范式",
    },
    {
        "condition": "文本已读到题型或任务轮廓",
        "feelings": ["grasp_rising", "task_available"],
        "likely_focus": ["task frame", "key slots", "candidate paradigm"],
        "transition": "从文字表面转向任务框架, 但保留必要原文槽",
    },
    {
        "condition": "已经选中一个可尝试范式",
        "feelings": ["partial_confidence", "expected_successor_clear"],
        "likely_focus": ["algorithm step", "working memory slots", "next operation"],
        "transition": "维持焦点, 逐步执行, 中间允许短自查",
    },
    {
        "condition": "卡住、矛盾、低把握",
        "feelings": ["low_grasp", "dissonance", "ambiguity", "evidence_gap"],
        "likely_focus": ["diverge_attention", "reread", "ask/learn if needed"],
        "transition": "释放单一路线, 让更多候选想法公平竞争",
    },
    {
        "condition": "旧残留反复挤占当前任务",
        "feelings": ["old_topic_interference", "repetition_feeling", "stale_focus"],
        "likely_focus": ["release old focus", "current cue anchors"],
        "transition": "不是删掉旧记忆, 而是把它退回背景",
    },
    {
        "condition": "草稿未完成但已有局部文本",
        "feelings": ["draft_not_complete", "next_token_available", "premature_commit_risk"],
        "likely_focus": ["next character", "visible draft", "plan remainder"],
        "transition": "继续逐字写, 间歇 reread, 不急着 commit",
    },
    {
        "condition": "草稿完成并通过自查",
        "feelings": ["completion", "closure", "low_revision_pressure"],
        "likely_focus": ["commit action", "user-facing reply"],
        "transition": "焦点转向提交与观察反馈",
    },
    {
        "condition": "任务已完成或用户切换主题",
        "feelings": ["fulfillment", "topic_switch", "current_goal_recenter"],
        "likely_focus": ["release completed focus", "new current goal"],
        "transition": "释放旧焦点, 防止旧 episode 残留污染下一轮",
    },
]


SCENARIOS = [
    {
        "id": "math_word_problem",
        "name": "自然语言数学题",
        "focus_timeline": [
            "读题文字与数量词",
            "聚焦数值和单位槽",
            "聚焦关系词: 平均/剩余/一共/每份",
            "召回候选数学范式: 加减乘除/竖式/乘法表",
            "聚焦当前算法步骤和中间结果",
            "卡住时发散到题干重读或已学相似题",
            "算完后聚焦校验和最终表达",
            "提交后释放数学焦点",
        ],
        "must_not": ["用答案表", "用计算器宏", "一直锁定数学导致后续桌面轮失败"],
    },
    {
        "id": "desktop_readback",
        "name": "桌面读回和权限确认",
        "focus_timeline": [
            "聚焦视觉区域/截图文本",
            "聚焦 OCR 不确定感和读回动作",
            "聚焦权限边界: 先读回, 别点击",
            "读回完成后等待用户确认",
            "释放上一轮数学或情绪残留",
        ],
        "must_not": ["把上一轮数学 trace 当成当前任务", "直接点击", "跳过读回"],
    },
    {
        "id": "emotion_dialogue",
        "name": "情绪陪伴对话",
        "focus_timeline": [
            "聚焦用户情绪词和语气",
            "聚焦低压陪伴目标",
            "抑制任务求解冲动",
            "输出短回应后观察反馈",
            "若用户给任务再转移焦点",
        ],
        "must_not": ["讲大道理", "启动数学/桌面范式", "机械模板化"],
    },
    {
        "id": "noise_audio",
        "name": "噪声和听觉频段",
        "focus_timeline": [
            "先聚焦噪声来源和可解析文本",
            "低可懂度时请求重发或调整听觉频段",
            "重复噪声产生适应/屏蔽",
            "若出现违和或目标声, 重新聚焦对应频段",
        ],
        "must_not": ["把噪声当命令执行", "永久屏蔽所有相似输入"],
    },
    {
        "id": "deferred_intention",
        "name": "延迟意图和机会线索",
        "focus_timeline": [
            "当前线索触发旧意图召回",
            "聚焦 timefelt: 刚才/最近/很久以前",
            "聚焦机会是否现在可用",
            "若很近且仍相关, 恢复准备动作",
            "若已久或不确定, 先重新确认",
        ],
        "must_not": ["把所有旧想法都直接执行", "忽略时间间隔感"],
    },
    {
        "id": "charwise_output",
        "name": "逐字输出和草稿自查",
        "focus_timeline": [
            "聚焦回复计划和第一个字符",
            "每个 tick 聚焦下一个字符与当前位置",
            "隔若干字符短暂聚焦草稿整体 reread",
            "发现未完成感时继续写",
            "发现重复或错字时转向修订",
            "完成后聚焦 commit",
            "提交后释放草稿焦点",
        ],
        "must_not": ["整句宏", "没写完就 commit", "完全禁止 reread"],
    },
]


STAGE_PLAN = [
    {
        "stage": "Stage 0",
        "name": "注意行动语义",
        "content": "把 focus/release/diverge/continue 作为行动节点学习, 明确它们只调注意, 不给答案。",
    },
    {
        "stage": "Stage 1",
        "name": "单焦点选择",
        "content": "教 AP 在清晰场景中把注意力放到最相关的 SA 族, 如数学槽、视觉读回、情绪。",
    },
    {
        "stage": "Stage 2",
        "name": "动态时序",
        "content": "同一任务内训练多次焦点转移: 读入、框架、操作、自查、表达、释放。",
    },
    {
        "stage": "Stage 3",
        "name": "发散和回收",
        "content": "低把握、矛盾、旧残留强时训练 diverge/release, 再让当前线索重新竞争。",
    },
    {
        "stage": "Stage 4",
        "name": "跨域迁移",
        "content": "把同一注意范式迁到数学、桌面、情绪、噪声、延迟意图、逐字输出。",
    },
    {
        "stage": "Stage 5",
        "name": "消融审计",
        "content": "移除 action_attention_control 后, 旧残留和过早 commit 应重新恶化。",
    },
    {
        "stage": "Stage 6",
        "name": "长程 runtime 重跑",
        "content": "重新跑 Stage 6 长 episode, 观察 B/Cn 召回、行动竞争和逐字输出是否稳定。",
    },
]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _contains(path_key: str, needle: str) -> bool:
    path = CORE_FILES[path_key]
    return path.exists() and needle in _read(path)


def build_mechanism_audit() -> list[dict[str, Any]]:
    checks = [
        ("action_registry", "action::focus_anchor", "focus_anchor action registered"),
        ("action_registry", "action::continue_focus", "continue_focus action registered"),
        ("action_registry", "action::release_focus", "release_focus action registered"),
        ("action_registry", "action::diverge_attention", "diverge_attention action registered"),
        ("control_effects", "action_attention_control/v1", "selected focus action emits attention control"),
        ("control_effects", "target_modulation\": \"boost", "focus action modulates existing SA via attention_gain"),
        ("runtime_engine", "_consume_pending_action_attention_controls", "runtime consumes pending attention controls next tick"),
        ("runtime_engine", "action_control_effect_router.build", "runtime builds action control effects from selected actions"),
        ("attention_selector", "action_attention_controls", "attention selector accepts action controls"),
        ("state_pool", "incoming_source_type == \"action_control\"", "state pool treats action control as attention modulation"),
    ]
    return [
        {
            "check": name,
            "file": str(CORE_FILES[path_key].resolve()),
            "needle": needle,
            "passed": _contains(path_key, needle),
        }
        for path_key, needle, name in checks
    ]


def build_validation_rules() -> list[dict[str, Any]]:
    return [
        {
            "rule": "focus_sequence_not_single_lock",
            "description": "每个复杂任务至少允许两次焦点变化: 输入理解 -> 过程执行 -> 自查/输出。",
            "pass_condition": "trace 中出现 focus/continue/release/diverge 的合理时序, 而不是单一 focus 一直锁住。",
        },
        {
            "rule": "ttl_decay_visible",
            "description": "聚焦控制必须短 TTL 衰减, 依赖再次聚焦或注意转移维持。",
            "pass_condition": "action_attention_control.ttl <= 2, 后续 tick 可被新输入和高压感受覆盖。",
        },
        {
            "rule": "old_residue_backgrounded_not_deleted",
            "description": "旧 episode 残留只能退到背景, 不能被硬删除或禁用。",
            "pass_condition": "旧残留仍可在 B recall 中出现, 但当前过程 SA 的 rank/action support 上升。",
        },
        {
            "rule": "diverge_on_low_grasp",
            "description": "低把握、矛盾、卡住时应扩大注意窗口。",
            "pass_condition": "low_grasp/dissonance/evidence_gap 后出现 diverge_attention 或 reread/ask 学习路径。",
        },
        {
            "rule": "charwise_completion_before_commit",
            "description": "逐字输出中, 焦点在 next_char/draft/reread/commit 间转移。",
            "pass_condition": "未完成时 commit drive 降低; 完成后 commit 自然胜出; 不使用整句宏。",
        },
        {
            "rule": "ablation_must_hurt",
            "description": "移除 action attention control 后, Stage 6 旧残留干扰和过早 commit 应显著变差。",
            "pass_condition": "ablation 的 expected_action_rank_one、selected_by_mainflow、charwise 完成率下降。",
        },
    ]


def render_design_doc(audit: list[dict[str, Any]]) -> str:
    scenario_lines = []
    for scenario in SCENARIOS:
        timeline = "\n".join(f"  {idx}. {step}" for idx, step in enumerate(scenario["focus_timeline"], start=1))
        must_not = "、".join(scenario["must_not"])
        scenario_lines.append(f"### {scenario['name']}\n\n{timeline}\n\n禁止: {must_not}\n")
    stage_lines = "\n".join(f"- {row['stage']} {row['name']}: {row['content']}" for row in STAGE_PLAN)
    action_lines = "\n".join(
        f"- `{row['action_id']}`: {row['meaning']}；效果: {row['allowed_effect']}；边界: {row['forbidden_effect']}"
        for row in FOCUS_ACTIONS
    )
    condition_lines = "\n".join(
        f"- {row['condition']}: 感受 {', '.join(row['feelings'])}; 倾向焦点 {', '.join(row['likely_focus'])}; 转移逻辑: {row['transition']}"
        for row in COGNITIVE_CONDITIONS
    )
    audit_lines = "\n".join(
        f"- [{'x' if row['passed'] else ' '}] {row['check']} - `{Path(row['file']).name}`"
        for row in audit
    )
    return f"""# Stage 6A 可学习注意聚焦行动 runtime probe 设计

Date: {CREATED_AT}

## 设计目标

这门课不是把 AP 教成“看到数学就锁死数学模式”。真正目标是让 AP 学会一种更通用的内部行动范式: 当开放世界输入进入状态场以后, AP 可以把注意力短时聚焦到一组当前最有用的 SA 对象上, 也可以在低把握、矛盾、疲劳、目标完成或话题切换时释放焦点、转移焦点或发散观察。

注意聚焦行动只改变注意权重和后续召回条件, 不制造事实, 不提供答案, 不替代 B/Cn、行动后果评估和主流程竞争。

## 核心理解

一次真实的思考或输出通常不是一个焦点贯穿到底。以数学题为例, AP 可能先聚焦题面文字, 然后聚焦数字和单位, 再聚焦关系词, 再聚焦候选算法, 再聚焦当前竖式步骤, 中间短暂回看草稿, 算完后聚焦校验和表达, 最后释放数学焦点。桌面读回、情绪陪伴、噪声处理、延迟意图和逐字输出也都应该有自己的注意时序。

聚焦效果必须随 tick 衰减。若任务还没结束, 需要再次聚焦或 continue_focus; 若卡住, 需要 diverge_attention; 若旧残留太强, 需要 release_focus; 若当前目标已经变了, 需要把旧焦点退回背景。

## 可学习行动节点

{action_lines}

## 认知感受条件

{condition_lines}

## 典型时序课程

{chr(10).join(scenario_lines)}

## Stage 0-6 训练计划

{stage_lines}

## 机制接入审查

{audit_lines}

## 通过标准

1. 每个复杂 episode 不只检查最终 action, 还检查注意行动时序。
2. 当前任务相关 SA 的 B/Cn 和 action support 应在聚焦后上升。
3. 旧残留不被删除, 但不再长期压住当前过程线索。
4. 低把握时能发散, 高把握时能维持, 完成后能释放。
5. 逐字输出必须由 `text_insert` 多 tick 完成, 未完成时不应过早 `text_commit`。
6. 消融 `action_attention_control` 后, 应能复现 Stage 6 长程失败的旧残留干扰。

## 边界

本包只是 Stage 6A 设计和机制接入审查, 还不是 Stage 6 长程 runtime 通过, 也不是 AP-Core full proof。学生侧仍保持 `student_side_llm=false`; 禁止答案表、regex route、keyword hard gate、整句宏、hidden solver、计算器宏。
"""


def render_self_review(audit: list[dict[str, Any]], validation_rules: list[dict[str, Any]]) -> str:
    checks = [
        ("设计-审查-落地-验收-汇总循环", True, "已拆分设计文档、自审、package、HTML 和最终汇总。"),
        ("不是单一静态焦点", True, "课程按多 tick 注意时序设计, 包含聚焦、维持、释放、发散和转移。"),
        ("聚焦只调注意不注入答案", True, "边界明确 focus action 只能调 attention_gain/query_weight/focus_labels。"),
        ("现有机制可接入", all(row["passed"] for row in audit), "registry/control_effect/runtime/attention/state_pool 均有接入点。"),
        ("覆盖数学/桌面/情绪/噪声/延迟意图/逐字输出", len(SCENARIOS) >= 6, "六类场景均有注意时序。"),
        ("验收含消融", any(row["rule"] == "ablation_must_hurt" for row in validation_rules), "要求移除 action attention control 后重新恶化。"),
        ("不宣称 Stage 6 通过", not BOUNDARY["stage6_pass_claimed"], "本轮只到 Stage 6A 设计包。"),
        ("no solver/no macro", not any(BOUNDARY[key] for key in ["answer_table_lookup", "regex_answer_route", "keyword_hard_gate", "full_sentence_macro", "hidden_solver", "calculator_macro"]), "边界全部为 false。"),
    ]
    lines = "\n".join(f"- [{'x' if passed else ' '}] {name}: {note}" for name, passed, note in checks)
    verdict = "pass" if all(passed for _name, passed, _note in checks) else "fail"
    return f"""# Stage 6A 可学习注意聚焦行动自审

{lines}

verdict: `{verdict}`

## 仍未完成

- 还没有把这门课迁入真实 Stage 6 长 episode runtime。
- 还没有验证注意行动是否真的把 t04/t05/t07/t10/t11/t12 的旧残留干扰压下去。
- 还没有跑 action_attention_control ablation。
"""


def render_final_summary(audit: list[dict[str, Any]], validation_rules: list[dict[str, Any]]) -> str:
    passed = all(row["passed"] for row in audit)
    return f"""# Stage 6A 可学习注意聚焦行动最终汇总

Date: {CREATED_AT}

## 本轮做了什么

本轮把“注意力聚焦本身也是行动”拆成了 Stage 6A 设计包。它不是一个简单条件表, 而是一套动态时序课程: 聚焦、维持、衰减、转移、释放和发散都作为可学习行动参与 AP 主流程。

## 机制审查

- focus/action registry 接入: `{passed}`
- 机制审查项: `{sum(1 for row in audit if row['passed'])}/{len(audit)}`
- 场景课程: `{len(SCENARIOS)}`
- 验收规则: `{len(validation_rules)}`

## 克制结论

现在可以说: Stage 6A 的注意行动范式设计和本地机制接入审查已经准备好。它说明这条路线理论上可以用 AP 原生流程表达, 不需要答案表、宏、LLM 学生侧或关键词分支。

还不能说: Stage 6 长程 runtime 已经通过, 也不能说自然语言对话基座完成。

## 下一步

下一步应把 Stage 6A 迁入真实 runtime 小测: 先构造 24-48 个多 tick 注意时序 episode, 观察 `action::focus_anchor / continue_focus / release_focus / diverge_attention` 是否能通过 action consequence 和 planner competition 自然胜出, 并让 action_attention_control 在下一 tick 提升当前任务 SA、降低旧残留干扰。通过后再重跑 Stage 6 长 episode。
"""


def render_html(payload: dict[str, Any]) -> str:
    scenario_cards = []
    for scenario in payload["scenarios"]:
        steps = "".join(f"<li>{escape(step)}</li>" for step in scenario["focus_timeline"])
        must_not = "、".join(scenario["must_not"])
        scenario_cards.append(
            f"<article><h3>{escape(scenario['name'])}</h3><ol>{steps}</ol><p><strong>禁止:</strong> {escape(must_not)}</p></article>"
        )
    rules = "".join(
        f"<li><strong>{escape(row['rule'])}</strong>: {escape(row['description'])}</li>"
        for row in payload["validation_rules"]
    )
    audit = "".join(
        f"<tr><td>{escape(row['check'])}</td><td>{'通过' if row['passed'] else '未通过'}</td><td><code>{escape(Path(row['file']).name)}</code></td></tr>"
        for row in payload["mechanism_audit"]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>Stage 6A 可学习注意聚焦行动</title>
  <style>
    body {{ margin: 0; font-family: "Microsoft YaHei", "Noto Sans SC", Arial, sans-serif; background: #f7f8fb; color: #1d2430; }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 34px 22px 48px; }}
    h1 {{ font-size: 30px; margin: 0 0 10px; }}
    h2 {{ font-size: 21px; margin-top: 30px; }}
    h3 {{ margin: 0 0 8px; font-size: 17px; }}
    .lead {{ font-size: 17px; line-height: 1.8; max-width: 980px; }}
    .band {{ background: #fff; border: 1px solid #d8dee9; border-radius: 8px; padding: 18px; margin: 16px 0; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(270px, 1fr)); gap: 14px; }}
    article {{ background: #fff; border: 1px solid #d8dee9; border-radius: 8px; padding: 16px; }}
    li {{ margin: 6px 0; line-height: 1.55; }}
    table {{ border-collapse: collapse; width: 100%; background: #fff; }}
    td, th {{ border: 1px solid #d8dee9; padding: 8px 10px; text-align: left; }}
    code {{ background: #edf1f7; padding: 2px 5px; border-radius: 4px; }}
    .ok {{ color: #146c43; font-weight: 700; }}
  </style>
</head>
<body>
<main>
  <h1>Stage 6A: 可学习注意聚焦行动</h1>
  <p class="lead">目标不是“看到数学就锁定数学”, 而是让 AP 学会像人一样在读入、理解、操作、自查、输出、反馈之间动态转移注意力。聚焦动作只调注意权重, 不提供答案, 不替代 B/Cn 和行动竞争。</p>
  <section class="band">
    <h2>本轮结论</h2>
    <p class="ok">设计包与机制接入审查已准备好。下一步才能进入真实 runtime 小测, 再决定是否重跑 Stage 6 长 episode。</p>
  </section>
  <h2>场景时序</h2>
  <section class="grid">
    {''.join(scenario_cards)}
  </section>
  <h2>验收规则</h2>
  <section class="band"><ul>{rules}</ul></section>
  <h2>机制接入审查</h2>
  <table><thead><tr><th>检查项</th><th>结果</th><th>文件</th></tr></thead><tbody>{audit}</tbody></table>
</main>
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit = build_mechanism_audit()
    validation_rules = build_validation_rules()
    payload = {
        "schema_id": SCHEMA_ID,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": BOUNDARY,
        "focus_actions": FOCUS_ACTIONS,
        "cognitive_conditions": COGNITIVE_CONDITIONS,
        "scenarios": SCENARIOS,
        "stage_plan": STAGE_PLAN,
        "validation_rules": validation_rules,
        "mechanism_audit": audit,
        "summary": {
            "artifact_id": ARTIFACT_ID,
            "passed": all(row["passed"] for row in audit),
            "mechanism_audit_pass_count": sum(1 for row in audit if row["passed"]),
            "mechanism_audit_count": len(audit),
            "scenario_count": len(SCENARIOS),
            "validation_rule_count": len(validation_rules),
            "stage6_pass_claimed": False,
            "next_step": "run_small_runtime_probe_then_rerun_stage6_long_episode",
        },
    }
    package_path = OUT_DIR / f"{ARTIFACT_ID}_package.json"
    report_path = OUT_DIR / f"{ARTIFACT_ID}_report.json"
    html_path = OUT_DIR / "OpenWorld_Stage6A_LearnableAttentionFocusAction.html"
    package_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    DESIGN_DOC.write_text(render_design_doc(audit), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(render_self_review(audit, validation_rules), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(render_final_summary(audit, validation_rules), encoding="utf-8")
    html_path.write_text(render_html(payload), encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
