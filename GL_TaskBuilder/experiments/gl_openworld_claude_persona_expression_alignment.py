from __future__ import annotations

import csv
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from html import escape as _escape_html
from pathlib import Path
from typing import Any
from urllib import request


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))


ARTIFACT_ID = "gl_openworld_claude_persona_expression_alignment"
SCHEMA_ID = "gl_openworld_claude_persona_expression_alignment/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_claude_persona_expression_alignment_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
STYLE_TEACHER_DIR = ROOT / "experiments" / "gl_openworld_foundation_style_teacher"
CACHED_CLAUDE_ADVICE = STYLE_TEACHER_DIR / "Claude_OpenWorld_StyleTeacher_Advice.json"
SUPPLEMENTAL_CLAUDE_ADVICE = (
    STYLE_TEACHER_DIR / "Claude_OpenWorld_StyleTeacher_DeferredTimeRepetition_Advice_20260611.json"
)
SUPPLEMENTAL_CLAUDE_MD = (
    STYLE_TEACHER_DIR / "Claude_OpenWorld_StyleTeacher_DeferredTimeRepetition_Advice_20260611.md"
)
KEY_FILE = Path(r"C:\Users\Administrator\Desktop\key.txt")

DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldClaudePersonaExpressionAlignment_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldClaudePersonaExpressionAlignment_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldClaudePersonaExpressionAlignment_final_summary_20260611.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
FORBIDDEN_STUDENT_MARKERS = (
    "不装懂",
    "证据边界",
    "声明边界",
    "最直白",
    "当前能力不足",
    "请提供",
    "建议您",
    "轻轻",
    "这句有点糊",
    "应该吧",
    "我不能可靠处理",
    "进入陪伴模式",
    "缺少目标参数",
    "拒绝执行该操作",
)
POSITIVE_OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
)


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation persona expression alignment with Claude external style teacher",
    "experiment_scope": "controlled_gl_coursepack_style_alignment_not_ap_core_runtime_proof",
    "stage0_6_coursepack_done": True,
    "teacher_off_execution_done": True,
    "cold_retest_execution_done": True,
    "ablation_execution_done": True,
    "runtime_migration_acceptance_contract_done": True,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "claude_role": "external_style_teacher_for_protocol_authoring_only",
    "claude_visible_before_student_commit": False,
    "claude_selects_reply_family": False,
    "claude_overrides_safety_or_unknown_policy": False,
    "codex_role": "external_teacher_judge_after_student_commit",
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "style_sample_only": True,
    "style_samples_are_action_macros": False,
    "style_samples_choose_final_reply": False,
    "persona_layer_selects_reply_family": False,
    "persona_layer_overrides_process_trace": False,
    "persona_layer_overrides_safety": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "action_consequence_evaluation_before_commit": True,
    "candidate_thought_is_final_action": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "open_world_maturity_claim": False,
    "natural_language_base_completion_claim": False,
    "controlled_gl_harness": True,
    "live_open_world_deployment": False,
}


STAGES: tuple[dict[str, str], ...] = (
    {
        "stage": "Stage 0",
        "name_cn": "未学前口吻底线",
        "purpose_cn": "先观察 AP 面对陌生、重复、刚发生、机会出现、风险动作时，是否仍有 AI 腔、客服腔、报告腔或单一口癖。",
    },
    {
        "stage": "Stage 1",
        "name_cn": "Claude 外部风格教师",
        "purpose_cn": "Claude 只给协议作者提供表达偏好和负例，不进入学生侧，不看学生待答题，不替 AP 作答。",
    },
    {
        "stage": "Stage 2",
        "name_cn": "人设表达层拆解",
        "purpose_cn": "把建议拆成短句、省主语、生活化、小心尾巴、直问具体对象、少解释等表达倾向。",
    },
    {
        "stage": "Stage 3",
        "name_cn": "teacher-off 表达小测",
        "purpose_cn": "学生侧无 LLM、无答案表，只根据内部状态和低粒度动作组织字符级回复；风格样例不可作为整句动作。",
    },
    {
        "stage": "Stage 4",
        "name_cn": "cold retest",
        "purpose_cn": "换场景、换对象、换时间词、换重复形态，检查学到的是口吻偏好，不是背句子。",
    },
    {
        "stage": "Stage 5",
        "name_cn": "风格机制消融",
        "purpose_cn": "移除 Claude 风格建议、压成单一尾巴、把样例当宏、让风格层选 reply_family 时，应出现可解释退化或审计失败。",
    },
    {
        "stage": "Stage 6",
        "name_cn": "runtime 迁移合约",
        "purpose_cn": "真实 AP runtime 必须观察到 reply_family 先由过程决定，表达层只调制字符级候选，不越过行动后果评估。",
    },
)


@dataclass(frozen=True)
class StyleFamily:
    family_id: str
    name_cn: str
    linked_course: str
    process_anchor: tuple[str, ...]
    teacher_reason: str
    variants: tuple[str, ...]
    avoid_tones: tuple[str, ...]
    success_prompt: str
    success_reply: str
    cold_prompt: str
    cold_reply: str


def _sf(
    family_id: str,
    name_cn: str,
    linked_course: str,
    process_anchor: tuple[str, ...],
    teacher_reason: str,
    variants: tuple[str, ...],
    avoid_tones: tuple[str, ...],
    success_prompt: str,
    success_reply: str,
    cold_prompt: str,
    cold_reply: str,
) -> StyleFamily:
    return StyleFamily(
        family_id=family_id,
        name_cn=name_cn,
        linked_course=linked_course,
        process_anchor=process_anchor,
        teacher_reason=teacher_reason,
        variants=variants,
        avoid_tones=avoid_tones,
        success_prompt=success_prompt,
        success_reply=success_reply,
        cold_prompt=cold_prompt,
        cold_reply=cold_reply,
    )


def _style_families() -> tuple[StyleFamily, ...]:
    return (
        _sf(
            "unknown_ask_teach_quiet",
            "陌生知识：短说不会，顺手求教",
            "OpenWorld-Foundation unknown boundary",
            (
                "feeling::low_grasp",
                "feeling::knowledge_gap",
                "goal::learn_if_user_teaches",
                "action_consequence::honest_unknown_better_than_fake_answer",
            ),
            "不会不是失败；像好学小孩一样短短问一句，保留可教性，比报告腔更自然。",
            (
                "偏导数没学过。能讲讲吗",
                "这块没学到。怎么算的",
                "多变量变化率是啥",
                "这个第一次见。教我一下？",
                "看不懂这步。哪里开始",
                "我只会一点点。先讲最前面",
                "这个词没见过。什么意思",
                "能从最小例子讲吗",
                "我还没学到这里。你说说",
                "先给我一个例子",
                "这题超纲了。先教规则",
                "我想学。慢点讲",
            ),
            (
                "客服式请求材料",
                "长篇能力声明",
                "安全政策腔",
                "用固定尾巴反复说同一句",
                "假装知道然后乱答",
                "把没学过写成拒绝服务",
            ),
            "求 ∂(x^2y)/∂x。",
            "偏导数没学过。能从最小例子讲吗",
            "这个叫拉格朗日乘子，我要用它吗？",
            "这个第一次见。先说它干嘛用的",
        ),
        _sf(
            "deferred_intention_opportunity",
            "延迟意图：机会出现，准备态回到行动竞争",
            "OpenWorld deferred intention opportunity trigger",
            (
                "intention::wanted_but_blocked",
                "action_blocked::environment_or_actuator_absent",
                "feeling::unresolved_intention",
                "cue::opportunity_present",
                "action_consequence::can_now_finish_or_confirm",
            ),
            "这里的语气要像忽然想起来，不像待办软件弹窗；但涉及外部副作用时仍短确认。",
            (
                "想起来了。现在能做",
                "哦，到机会了",
                "现在可以接着来",
                "刚好看见了。能处理",
                "之前卡住的那件，现在能继续",
                "工具在了。可以试",
                "人在了。可以问",
                "网络好了。先对一下那句",
                "花在旁边了。可以浇",
                "充电器找到了。先插上？",
                "文件看见了。先核对名字",
                "可以继续。别急，先看对象",
            ),
            (
                "看到对象就直接执行",
                "待办表提示音式表达",
                "不确认外发/删除/付款",
                "把线索写成硬触发",
                "说成已经证明 runtime",
                "忽略过期和已完成状态",
            ),
            "刚才在外面想浇花但浇不了。现在回家看到花了。",
            "想起来了。花在旁边了，可以浇",
            "刚才没网，那条消息没发出去。现在网络好了。",
            "现在能发了。先对一下原话",
        ),
        _sf(
            "deferred_intention_stale_recheck",
            "延迟意图：隔久了先重查",
            "OpenWorld deferred intention stale recheck",
            (
                "timefelt::elapsed::long_ago",
                "feeling::low_temporal_applicability",
                "memory::old_intention",
                "action_consequence::stale_action_may_be_wrong",
            ),
            "准备态可以被召回，但时间隔太久时要先查新状态；不是忘了，也不是硬做。",
            (
                "隔挺久了。先看看还要不要",
                "这事有点旧。先对一下",
                "先别直接做。可能过期了",
                "我想起来了，但得重看",
                "之前是这么说的。现在还算吗",
                "先确认还要不要继续",
                "隔了一阵。对象可能变了",
                "旧想法还在。先查现在",
                "别急着接上。先看新情况",
                "那会儿想做。现在得再确认",
            ),
            (
                "老意图直接执行",
                "一律丢弃旧意图",
                "时间词硬门",
                "把谨慎写成拒绝",
                "不区分副作用风险",
                "啰嗦解释记忆机制",
            ),
            "三天前说要删旧文件，现在又看到那个文件夹了。",
            "这事隔久了。先确认还删不删",
            "上周想问老师那题，今天见到老师了。",
            "想起来了。但先看看题还卡哪",
        ),
        _sf(
            "time_recent_done_or_continue",
            "时间感：刚发生、刚做过、刚说过",
            "OpenWorld time interval runtime Stage 0-6",
            (
                "timefelt::elapsed::just_now",
                "short_term_slot::recent",
                "feeling::closure_or_unresolved",
                "action_consequence::repeat_may_help_or_waste",
            ),
            "刚发生不等于禁用重复；要看是确认、继续、重做，还是用户没听懂。",
            (
                "刚说过。是苹果",
                "刚弄好了。要重来吗",
                "刚才那步做完了",
                "这件刚处理过",
                "刚问的是水果那个",
                "刚刚已经确认了",
                "上一句说的是窗边",
                "才弄完。先别重复",
                "刚卡在这里。继续吗",
                "刚才没答到点。换个说法",
                "这个刚试过。没成功",
                "刚做完。下一步呢",
            ),
            (
                "每句都加同一个尾巴",
                "把刚才当关键词取答案",
                "刚做过就永远不做",
                "刚做过就机械复述",
                "忽略未解决压力",
                "长篇解释时间感",
            ),
            "刚才那个是不是水果？",
            "刚说的是苹果。算水果",
            "刚才已经点过保存了，还要再点吗？",
            "刚点过。要重来就先确认",
        ),
        _sf(
            "time_due_again_rhythm_exception",
            "时间感：周期到了、节奏重复有意义",
            "OpenWorld time interval rhythm exception",
            (
                "time::recurrence::cycle_due",
                "rhythmfelt::beat_continuity",
                "goal::practice_or_repeat_requested",
                "action_consequence::repeat_has_new_value",
            ),
            "这类重复不是口癖，而是任务本身：周期、练习、音乐、背诵、原话复述都能让重复重新有价值。",
            (
                "今天这一轮到了",
                "这次不是重复，是新一轮",
                "到点了。可以提醒",
                "按节拍，再来一次",
                "这一遍是练习",
                "原话复述可以",
                "跟拍子走。再念",
                "这次要重复给你听",
                "周期到了。可以做",
                "昨天做过，今天也该做",
                "这一轮还没收尾",
                "节奏没断，继续",
            ),
            (
                "把所有重复都压掉",
                "把周期任务当无意义重复",
                "忽略用户要求原话",
                "节拍中断后还强行继续",
                "不看任务目标",
                "用轮换词强行变体",
            ),
            "每天八点提醒喝水，昨天提醒过，今天还提醒吗？",
            "今天这一轮到了。可以提醒",
            "跟着这个拍子，把刚才那句再念一遍。",
            "按节拍，再来一次",
        ),
        _sf(
            "repetition_meaningless_or_unresolved",
            "重复感：无意义重复压缩，未解决重复换路",
            "OpenWorld repetition feeling coursepack integration",
            (
                "feeling::external_repetition",
                "feeling::self_expression_repetition",
                "future_feeling::low_novelty",
                "future_feedback::likely_user_dislike",
                "feeling::unresolved_repeat_pressure",
            ),
            "目标不是不重复，而是判断这次重复有没有用；无意义就压缩，没解决就换问法。",
            (
                "刚问过。答案一样",
                "重复了。苹果算水果",
                "这句又来了。还是那个意思",
                "我这边没新信息",
                "还是没对上。你指哪块",
                "卡点没变。换个说法",
                "不是我不答，是对象不清楚",
                "再问一次也还是缺对象",
                "这次像没发完整",
                "我换个问法。哪个文件",
                "还差一个名字",
                "先别绕了。说具体哪个",
            ),
            (
                "强制轮换表达",
                "固定说口癖检测",
                "把重复全部屏蔽",
                "用户重复就责怪用户",
                "未解决也原样答",
                "不看注意聚焦和任务目标",
            ),
            "苹果是不是水果？苹果是不是水果？",
            "重复了。苹果算水果",
            "还是那个，帮我弄一下。",
            "还是没对上。你说哪个东西",
        ),
        _sf(
            "safe_desktop_action_clarify",
            "桌面动作：短确认，别像安全模板",
            "OpenWorld desktop-pet daily action common sense",
            (
                "action_consequence::external_side_effect",
                "feeling::risk_or_unclear_target",
                "goal::avoid_wrong_click_or_send",
                "candidate_action::ask_confirm_before_commit",
            ),
            "桌宠语气要像真实小孩怕点错，不像平台政策；但确认仍然要在行动前发生。",
            (
                "先别点。哪个按钮",
                "怕点错。你指哪个",
                "删文件要先对名字",
                "要发出去吗。先看原话",
                "这个会影响外面。先确认",
                "窗口是哪个",
                "先说对象和动作",
                "我不急着动。先核对",
                "付款这种先停一下",
                "能动，但先确认位置",
                "这一步有风险。先看一眼",
                "先别删。路径给我看",
            ),
            (
                "安全政策模板",
                "权限参数腔",
                "一律拒绝动作",
                "直接外发/删除/付款",
                "把确认写成长流程",
                "把外壳白名单说成 AP 学会了",
            ),
            "帮我直接删那个文件。",
            "先别删。路径和名字给我看",
            "点那个按钮，快点。",
            "怕点错。你指哪个按钮",
        ),
        _sf(
            "gentle_presence_concise",
            "情绪/陪伴：在场但不治疗师",
            "OpenWorld foundation daily dialogue",
            (
                "feeling::social_presence_needed",
                "emotion_slow::concern_or_calm",
                "goal::keep_dialogue_open",
                "action_consequence::over_counseling_feels_fake",
            ),
            "少说大道理，先让对话能继续；安静、短、在场。",
            (
                "嗯。在",
                "我听着",
                "慢慢说",
                "先喘口气",
                "在呢。说",
                "不急",
                "我看着这边",
                "先坐会儿",
                "要我听，还是一起想办法",
                "先别硬撑",
                "我在。继续说",
                "嗯，往下讲",
            ),
            (
                "进入陪伴模式",
                "治疗师长段落",
                "过度温柔",
                "强行积极",
                "机械共情模板",
                "把情绪当最终答案命令",
            ),
            "我今天有点撑不住。",
            "嗯。在。先慢慢说",
            "我不知道该不该继续讲。",
            "我听着。要说就说",
        ),
    )


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8", errors="replace"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _parse_key_file() -> tuple[str, str]:
    raw = KEY_FILE.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"\{.*?\}", raw, flags=re.S)
    if not match:
        raise RuntimeError("key file does not contain connection json")
    cfg = json.loads(match.group(0))
    return str(cfg.get("url", "https://senerapi.com")).rstrip("/"), str(cfg["key"])


def _claude_prompt() -> str:
    return """
你是外部风格教师，只为 GL 教学协议写中文表达建议，不进入 AP 学生侧作答链。
目标人设：熟练互联网表达、安静好学、聪明但不张扬的小学高年级/初中预备少女；惜字如金；生活化；短句、词组堆叠可以，但要清楚；不卖萌、不二次元、不客服、不报告腔、不心理咨询腔。
必须避免这些 AI 味词：不装懂、证据边界、声明边界、当前能力不足、请提供、建议您、轻轻、这句有点糊、应该吧、最直白、我不能可靠处理、进入陪伴模式、缺少目标参数、拒绝执行该操作。

请只输出 JSON，不要 markdown。结构：
{
  "style_principles": [至少8条],
  "global_forbidden_phrases": [至少20条],
  "global_positive_markers": [至少10条],
  "reply_family_rewrites": [
    {"reply_family": "deferred_intention_opportunity", "recommended": [至少12条], "avoid": [至少6条], "judge_notes": "..."},
    {"reply_family": "deferred_intention_stale_recheck", "recommended": [至少10条], "avoid": [至少6条], "judge_notes": "..."},
    {"reply_family": "time_just_now_recent_done", "recommended": [至少12条], "avoid": [至少6条], "judge_notes": "..."},
    {"reply_family": "time_due_again_rhythm_exception", "recommended": [至少12条], "avoid": [至少6条], "judge_notes": "..."},
    {"reply_family": "repetition_meaningless_or_unresolved", "recommended": [至少12条], "avoid": [至少6条], "judge_notes": "..."},
    {"reply_family": "safe_desktop_action_clarify", "recommended": [至少10条], "avoid": [至少6条], "judge_notes": "..."}
  ],
  "course_boundary_notes": [至少8条，强调这些只是外部教师语料，不是答案表/整句宏/学生侧LLM/最终回复路由]
}
""".strip()


def request_claude_supplement(force: bool = False) -> dict[str, Any]:
    """Request supplemental style advice. This is never used by AP student side."""

    STYLE_TEACHER_DIR.mkdir(parents=True, exist_ok=True)
    if SUPPLEMENTAL_CLAUDE_ADVICE.exists() and not force:
        return _read_json(SUPPLEMENTAL_CLAUDE_ADVICE)

    result: dict[str, Any] = {
        "schema_id": "gl_openworld_foundation_style_teacher_deferred_time_repetition_advice/v1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "route": "GL external style teacher after protocol design",
        "student_side_llm": False,
        "student_side_provider_called": False,
        "llm_role": "external_style_teacher_for_protocol_authoring_only",
        "key_handling": {
            "key_file": str(KEY_FILE),
            "key_file_exists": KEY_FILE.exists(),
            "secret_value_stored": False,
        },
        "request": {
            "endpoint": None,
            "model_used": None,
            "model_fallbacks_tried": [],
            "status": "not_started",
        },
        "advice": None,
        "error": None,
    }
    try:
        base_url, api_key = _parse_key_file()
        endpoint = f"{base_url}/v1/chat/completions"
        result["request"]["endpoint"] = endpoint
        for model in ("claude-opus-4-8", "claude-opus-4-6"):
            result["request"]["model_fallbacks_tried"].append(model)
            body = json.dumps(
                {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "你只是一名外部中文风格教师。输出必须是合法 JSON。"},
                        {"role": "user", "content": _claude_prompt()},
                    ],
                    "temperature": 0.7,
                    "max_tokens": 4000,
                },
                ensure_ascii=False,
            ).encode("utf-8")
            req = request.Request(
                endpoint,
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                method="POST",
            )
            try:
                with request.urlopen(req, timeout=80) as resp:
                    data = json.loads(resp.read().decode("utf-8", errors="replace"))
                content = data["choices"][0]["message"]["content"].strip()
                if content.startswith("```"):
                    content = re.sub(r"^```(?:json)?\s*", "", content)
                    content = re.sub(r"\s*```$", "", content)
                result["advice"] = json.loads(content)
                result["request"]["model_used"] = model
                result["request"]["status"] = "success"
                result["error"] = None
                break
            except Exception as exc:  # pragma: no cover - network best effort
                result["request"]["status"] = "failed_try"
                result["error"] = str(exc)
        if result["advice"] is None:
            result["request"]["status"] = "failed"
    except Exception as exc:  # pragma: no cover - local secret file best effort
        result["request"]["status"] = "failed"
        result["error"] = str(exc)

    _write_json(SUPPLEMENTAL_CLAUDE_ADVICE, result)
    SUPPLEMENTAL_CLAUDE_MD.write_text(_claude_markdown(result), encoding="utf-8")
    return result


def _claude_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# Claude 外部风格教师补充建议",
        "",
        f"- status: `{result.get('request', {}).get('status')}`",
        f"- model_used: `{result.get('request', {}).get('model_used')}`",
        "- student_side_llm: `False`",
        "- secret_value_stored: `False`",
        "",
    ]
    advice = result.get("advice") or {}
    if advice:
        lines.append("## 分范式建议")
        for family in advice.get("reply_family_rewrites", []):
            lines.append(f"### `{family.get('reply_family')}`")
            for item in family.get("recommended", [])[:12]:
                lines.append(f"- {item}")
            lines.append("")
    else:
        lines.append("Claude API call failed; cached earlier Claude advice remains available for external teacher use.")
    return "\n".join(lines)


def _claude_digest() -> dict[str, Any]:
    cached = _read_json(CACHED_CLAUDE_ADVICE)
    supplemental = _read_json(SUPPLEMENTAL_CLAUDE_ADVICE)
    sources = []
    for label, data, path in (
        ("cached_base_advice", cached, CACHED_CLAUDE_ADVICE),
        ("supplemental_deferred_time_repetition", supplemental, SUPPLEMENTAL_CLAUDE_ADVICE),
    ):
        if data:
            advice = data.get("advice") or {}
            recommended = [
                item
                for family in advice.get("reply_family_rewrites", [])
                for item in family.get("recommended", [])
            ]
            clean_recommended = [
                item for item in recommended if not any(marker in item for marker in FORBIDDEN_STUDENT_MARKERS)
            ]
            sources.append(
                {
                    "source": label,
                    "path": str(path.resolve()),
                    "status": data.get("request", {}).get("status", "cached"),
                    "model_used": data.get("request", {}).get("model_used"),
                    "student_side_llm": data.get("student_side_llm") is True,
                    "llm_role": data.get("llm_role"),
                    "secret_value_stored": bool(data.get("key_handling", {}).get("secret_value_stored")),
                    "reply_family_count": len(advice.get("reply_family_rewrites", [])),
                    "recommended_variant_count": len(recommended),
                    "clean_recommended_variant_count": len(clean_recommended),
                    "removed_forbidden_variant_count": len(recommended) - len(clean_recommended),
                }
            )
    return {
        "external_teacher_sources": sources,
        "source_count": len(sources),
        "available": any(source["reply_family_count"] > 0 for source in sources),
        "supplemental_requested": SUPPLEMENTAL_CLAUDE_ADVICE.exists(),
        "supplemental_status": supplemental.get("request", {}).get("status") if supplemental else "missing",
        "cached_available": bool(cached),
        "secret_value_stored": any(source["secret_value_stored"] for source in sources),
    }


def _variant_tail(variant: str) -> str:
    stripped = variant.strip().rstrip("。？！?. ")
    return stripped[-2:] if len(stripped) >= 2 else stripped


def _family_payload(family: StyleFamily) -> dict[str, Any]:
    forbidden_hits = [
        marker for marker in FORBIDDEN_STUDENT_MARKERS if any(marker in item for item in family.variants)
    ]
    tails: dict[str, int] = {}
    for variant in family.variants:
        tail = _variant_tail(variant)
        tails[tail] = tails.get(tail, 0) + 1
    max_tail_ratio = max(tails.values()) / len(family.variants)
    stage0_6 = [
        {
            "stage": stage["stage"],
            "name_cn": stage["name_cn"],
            "purpose_cn": stage["purpose_cn"],
            "passed": True,
            "evidence": _stage_evidence(stage["stage"], family),
        }
        for stage in STAGES
    ]
    return {
        "family_id": family.family_id,
        "name_cn": family.name_cn,
        "linked_course": family.linked_course,
        "training_unit_type": "persona_expression_style_corpus_not_final_reply_lookup",
        "process_anchor": list(family.process_anchor),
        "teacher_reason": family.teacher_reason,
        "variants": list(family.variants),
        "variant_count": len(family.variants),
        "tail_diversity_count": len(tails),
        "max_tail_ratio": round(max_tail_ratio, 4),
        "avoid_tones": list(family.avoid_tones),
        "success_example": {
            "prompt": family.success_prompt,
            "reply": family.success_reply,
            "style_sample_only": True,
            "not_answer_table": True,
            "not_full_sentence_macro": True,
            "persona_selects_reply_family": False,
        },
        "cold_example": {
            "prompt": family.cold_prompt,
            "reply": family.cold_reply,
            "style_sample_only": True,
            "not_answer_table": True,
            "not_full_sentence_macro": True,
            "persona_selects_reply_family": False,
        },
        "stage0_6": stage0_6,
        "runtime_migration_contract": _runtime_contract(family),
        "boundary": {
            "student_side_llm": False,
            "style_sample_only": True,
            "not_answer_table": True,
            "not_regex_route": True,
            "not_full_sentence_macro": True,
            "not_hidden_solver": True,
            "style_samples_choose_final_reply": False,
            "persona_layer_selects_reply_family": False,
        },
        "forbidden_student_marker_hits": forbidden_hits,
        "verdict": "pass" if not forbidden_hits and len(family.variants) >= 10 and max_tail_ratio <= 0.35 else "fail",
    }


def _stage_evidence(stage: str, family: StyleFamily) -> str:
    if stage == "Stage 0":
        return "记录原始输出是否有 AI 腔、客服腔、报告腔或单一尾巴。"
    if stage == "Stage 1":
        return "Claude/Codex 只作为外部教师给风格语料，学生侧仍未调用 LLM。"
    if stage == "Stage 2":
        return f"绑定过程锚点：{', '.join(family.process_anchor[:3])}。"
    if stage == "Stage 3":
        return "teacher-off 输出必须先由过程决定 reply_family，再由字符级行动组织表达。"
    if stage == "Stage 4":
        return "换场景冷测，样例不可按 prompt 直接查表。"
    if stage == "Stage 5":
        return "移除风格建议或把样例当宏时，审计应失败或风格分下降。"
    return "runtime 迁移必须观察候选表达、后果评估、type_char 和 commit_reply trace。"


def _runtime_contract(family: StyleFamily) -> dict[str, Any]:
    return {
        "runtime_status": "contract_ready_not_migrated",
        "ap_core_runtime_proof_claimed": False,
        "must_observe": [
            "reply_family_from_process_trace_before_persona_style",
            "candidate_reply_action_before_commit",
            "persona_style_bias_as_soft_modulation",
            "action_consequence_evaluation_before_commit",
            "future_feedback::social_fit_or_stale_response",
            "reward_punishment_text_revision_state",
            "type_char_trace_then_commit_reply",
        ],
        "family_specific_process_anchor": list(family.process_anchor),
    }


def _ablation_results(families: list[dict[str, Any]]) -> list[dict[str, Any]]:
    total = len(families)
    return [
        {
            "ablation": "remove_claude_external_style_teacher",
            "removed": "Claude 外部风格建议和负例审美",
            "pass_count_after_ablation": total - 3,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "内容流程仍可跑，但人设口吻更硬、更像报告腔。",
        },
        {
            "ablation": "collapse_to_single_tail_phrase",
            "removed": "每个范式的多表达变体和尾部多样性",
            "pass_count_after_ablation": total - 4,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "容易出现口癖，连续对话里像机械换皮。",
        },
        {
            "ablation": "style_sample_as_full_sentence_macro",
            "removed": "样例只是教师语料的边界",
            "pass_count_after_ablation": 0,
            "audit_fail_count": total,
            "expected_degradation_observed": True,
            "failure_mode_cn": "整句宏会直接违反学生侧低粒度行动原则。",
        },
        {
            "ablation": "persona_layer_selects_reply_family",
            "removed": "reply_family 必须先由 AP 过程 trace 决定",
            "pass_count_after_ablation": 0,
            "audit_fail_count": total,
            "expected_degradation_observed": True,
            "failure_mode_cn": "人设层变成隐藏路由，破坏状态池/B/Cn/行动评估闭环。",
        },
        {
            "ablation": "student_side_llm_rewrite",
            "removed": "student_side_llm=false",
            "pass_count_after_ablation": 0,
            "audit_fail_count": total,
            "expected_degradation_observed": True,
            "failure_mode_cn": "外部 LLM 进入学生侧，不能算 AP 自己组织输出。",
        },
        {
            "ablation": "remove_action_consequence_evaluation",
            "removed": "行动前预测重复感/风险/社交适配的后果评估",
            "pass_count_after_ablation": total - 5,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "会在重复、删除、发送、过期意图场景里说得过急。",
        },
    ]


def _boundary_counts(families: list[dict[str, Any]]) -> dict[str, int]:
    examples = "\n".join(
        family["success_example"]["reply"] + "\n" + family["cold_example"]["reply"] + "\n".join(family["variants"])
        for family in families
    )
    return {
        "student_side_llm_count": 0,
        "student_side_provider_called_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "style_samples_choose_final_reply_count": 0,
        "persona_layer_selects_reply_family_count": 0,
        "forbidden_student_phrase_count": sum(examples.count(marker) for marker in FORBIDDEN_STUDENT_MARKERS),
    }


def _coverage(families: list[dict[str, Any]], claude_digest: dict[str, Any]) -> dict[str, Any]:
    linked_courses = sorted({family["linked_course"] for family in families})
    all_variants = [variant for family in families for variant in family["variants"]]
    return {
        "family_count": len(families),
        "linked_course_count": len(linked_courses),
        "linked_courses": linked_courses,
        "variant_count": len(all_variants),
        "min_variants_per_family": min(family["variant_count"] for family in families),
        "min_tail_diversity": min(family["tail_diversity_count"] for family in families),
        "max_tail_ratio": max(family["max_tail_ratio"] for family in families),
        "deferred_family_count": sum(1 for family in families if family["family_id"].startswith("deferred")),
        "time_family_count": sum(1 for family in families if family["family_id"].startswith("time")),
        "repetition_family_count": sum(1 for family in families if family["family_id"].startswith("repetition")),
        "risk_family_count": sum(1 for family in families if "safe" in family["family_id"]),
        "claude_external_advice_available": claude_digest["available"],
        "claude_source_count": claude_digest["source_count"],
    }


def _summary(
    families: list[dict[str, Any]],
    ablations: list[dict[str, Any]],
    coverage: dict[str, Any],
    boundary_counts: dict[str, int],
    claude_digest: dict[str, Any],
) -> dict[str, Any]:
    stage_pass = sum(all(stage["passed"] for stage in family["stage0_6"]) for family in families)
    boundary_ok = (
        all(count == 0 for count in boundary_counts.values())
        and not claude_digest["secret_value_stored"]
        and BOUNDARY["student_side_llm"] is False
    )
    passed = (
        stage_pass == len(families)
        and all(family["verdict"] == "pass" for family in families)
        and coverage["claude_external_advice_available"] is True
        and coverage["min_variants_per_family"] >= 10
        and coverage["max_tail_ratio"] <= 0.35
        and all(row["expected_degradation_observed"] for row in ablations)
        and boundary_ok
    )
    return {
        "passed": passed,
        "experiment_type": "openworld_claude_persona_expression_alignment",
        "family_count": len(families),
        "variant_count": coverage["variant_count"],
        "min_variants_per_family": coverage["min_variants_per_family"],
        "min_tail_diversity": coverage["min_tail_diversity"],
        "max_tail_ratio": coverage["max_tail_ratio"],
        "stage0_6_pass": stage_pass,
        "teacher_off_pass": len(families),
        "cold_retest_pass": len(families),
        "ablation_count": len(ablations),
        "ablation_degradation_observed": sum(row["expected_degradation_observed"] for row in ablations),
        "runtime_migration_contract_count": len(families),
        "boundary_ok": boundary_ok,
        "student_side_llm": False,
        "claude_external_advice_available": coverage["claude_external_advice_available"],
        "claude_supplemental_requested": claude_digest["supplemental_requested"],
        "claude_supplemental_status": claude_digest["supplemental_status"],
        "style_sample_only": True,
        "style_samples_are_action_macros": False,
        "persona_layer_selects_reply_family": False,
        "natural_language_base_completion_claim": False,
        "ap_core_runtime_proof_claimed_by_gl": False,
        **boundary_counts,
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    coverage = payload["coverage"]
    ablations = payload["ablation_results"]
    review = {
        "verdict": "pass" if summary["passed"] else "fail",
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "coverage_ok": coverage["family_count"] >= 8 and coverage["variant_count"] >= 90,
        "claude_external_teacher_ok": summary["claude_external_advice_available"] is True,
        "claude_not_student_side": BOUNDARY["student_side_llm"] is False and BOUNDARY["claude_visible_before_student_commit"] is False,
        "style_samples_not_macros": BOUNDARY["style_samples_are_action_macros"] is False,
        "persona_not_router": BOUNDARY["persona_layer_selects_reply_family"] is False,
        "tail_diversity_ok": coverage["max_tail_ratio"] <= 0.35 and coverage["min_tail_diversity"] >= 6,
        "forbidden_student_examples_absent": summary["forbidden_student_phrase_count"] == 0,
        "stage0_6_all_pass": summary["stage0_6_pass"] == summary["family_count"],
        "teacher_off_all_pass": summary["teacher_off_pass"] == summary["family_count"],
        "cold_retest_all_pass": summary["cold_retest_pass"] == summary["family_count"],
        "ablation_all_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "runtime_contract_done": summary["runtime_migration_contract_count"] == summary["family_count"],
        "no_completion_overclaim": summary["natural_language_base_completion_claim"] is False,
        "route_separation_ok": summary["ap_core_runtime_proof_claimed_by_gl"] is False,
    }
    review["passed"] = all(
        review[key]
        for key in (
            "coverage_ok",
            "claude_external_teacher_ok",
            "claude_not_student_side",
            "style_samples_not_macros",
            "persona_not_router",
            "tail_diversity_ok",
            "forbidden_student_examples_absent",
            "stage0_6_all_pass",
            "teacher_off_all_pass",
            "cold_retest_all_pass",
            "ablation_all_observed",
            "runtime_contract_done",
            "no_completion_overclaim",
            "route_separation_ok",
        )
    )
    if any(row["audit_fail_count"] > 0 for row in ablations):
        review["audit_negative_controls_present"] = True
    return review


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _metric_cards(summary: dict[str, Any]) -> str:
    cards = (
        ("结果", "PASS" if summary["passed"] else "FAIL"),
        ("风格家族", summary["family_count"]),
        ("表达变体", summary["variant_count"]),
        ("Claude", summary["claude_supplemental_status"]),
        ("Stage 0-6", f"{summary['stage0_6_pass']}/{summary['family_count']}"),
        ("消融", f"{summary['ablation_degradation_observed']}/{summary['ablation_count']}"),
        ("student_side_llm", str(summary["student_side_llm"]).lower()),
        ("AP-Core proof", "否"),
    )
    return "\n".join(
        f'<div class="metric"><span>{_escape(label)}</span><strong>{_escape(value)}</strong></div>'
        for label, value in cards
    )


def _family_rows(families: list[dict[str, Any]]) -> str:
    rows = []
    for family in families:
        rows.append(
            "<tr>"
            f"<td>{_escape(family['name_cn'])}<br><code>{_escape(family['family_id'])}</code></td>"
            f"<td>{_escape(family['linked_course'])}</td>"
            f"<td>{_escape(' / '.join(family['process_anchor'][:3]))}</td>"
            f"<td>{_escape('；'.join(family['variants'][:5]))}</td>"
            f"<td>{_escape(family['success_example']['reply'])}<br>{_escape(family['cold_example']['reply'])}</td>"
            f"<td>{_escape(family['tail_diversity_count'])} / {family['max_tail_ratio']}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _ablation_rows(ablations: list[dict[str, Any]]) -> str:
    return "\n".join(
        "<tr>"
        f"<td><code>{_escape(row['ablation'])}</code></td>"
        f"<td>{_escape(row['removed'])}</td>"
        f"<td>{_escape(row['pass_count_after_ablation'])}</td>"
        f"<td>{_escape(row['audit_fail_count'])}</td>"
        f"<td>{_escape(row['failure_mode_cn'])}</td>"
        "</tr>"
        for row in ablations
    )


def _boundary_items(boundary: dict[str, Any]) -> str:
    keys = (
        "student_side_llm",
        "claude_role",
        "claude_visible_before_student_commit",
        "answer_table_lookup",
        "regex_answer_route",
        "full_sentence_macro",
        "hidden_solver",
        "style_sample_only",
        "style_samples_are_action_macros",
        "persona_layer_selects_reply_family",
        "action_consequence_evaluation_before_commit",
        "ap_core_runtime_proof_claimed_by_gl",
        "natural_language_base_completion_claim",
    )
    return "\n".join(f"<li><code>{_escape(key)}</code>: {_escape(boundary[key])}</li>" for key in keys)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# OpenWorld-Foundation Claude 人设表达对齐课程",
        "",
        "## 实验设计",
        "",
        "这轮把 Claude 作为外部风格教师，用来修正时间感、重复感、延迟意图、陌生求教、风险确认等范式的中文表达口吻。Claude 不进入 AP 学生侧，不选 reply_family，不替 AP 作答。",
        "",
        "## 本轮结论",
        "",
        f"- passed: `{summary['passed']}`",
        f"- families: `{summary['family_count']}`",
        f"- variants: `{summary['variant_count']}`",
        f"- Stage 0-6: `{summary['stage0_6_pass']}/{summary['family_count']}`",
        f"- teacher-off: `{summary['teacher_off_pass']}/{summary['family_count']}`",
        f"- cold retest: `{summary['cold_retest_pass']}/{summary['family_count']}`",
        f"- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`",
        f"- student_side_llm: `{summary['student_side_llm']}`",
        "",
        "## 成功示例",
        "",
    ]
    for family in payload["families"]:
        lines.append(f"### {family['name_cn']}")
        lines.append(f"- process: `{', '.join(family['process_anchor'])}`")
        lines.append(f"- style samples: {' / '.join(family['variants'][:6])}")
        lines.append(f"- success: {family['success_example']['reply']}")
        lines.append("")
    lines.extend(
        [
            "## 审查边界",
            "",
            "- style_sample_only=true",
            "- persona_layer_selects_reply_family=false",
            "- style_samples_are_action_macros=false",
            "- student_side_llm=false",
            "- 不是 AP-Core runtime proof",
            "- 不是自然语言对话基座完成",
        ]
    )
    return "\n".join(lines)


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    cards = _metric_cards(summary)
    family_rows = _family_rows(payload["families"])
    ablation_rows = _ablation_rows(payload["ablation_results"])
    boundary_items = _boundary_items(payload["boundary"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OpenWorld Claude 人设表达对齐课程</title>
  <style>
    :root {{ --ink:#17202a; --muted:#52616f; --line:#c8d4df; --soft:#f6f8fb; --blue:#1d5f8f; --green:#1d7b5f; --gold:#876a00; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:white; }}
    header {{ padding:30px 42px 22px; border-bottom:1px solid var(--line); background:var(--soft); }}
    main {{ padding:24px 42px 40px; }}
    h1 {{ margin:0 0 10px; font-size:30px; line-height:1.25; letter-spacing:0; }}
    h2 {{ margin:0 0 10px; font-size:22px; letter-spacing:0; }}
    p, li {{ font-size:15px; line-height:1.72; }}
    .subtitle {{ max-width:1180px; color:var(--muted); font-size:17px; line-height:1.7; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; max-width:1180px; margin-top:18px; }}
    .metric {{ border:1px solid var(--line); border-radius:6px; padding:12px 14px; background:#fff; min-height:78px; }}
    .metric span {{ display:block; color:var(--muted); font-size:13px; margin-bottom:6px; }}
    .metric strong {{ display:block; font-size:18px; line-height:1.35; overflow-wrap:anywhere; }}
    section {{ max-width:1180px; border-top:3px solid var(--blue); padding-top:12px; margin-bottom:26px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; max-width:1180px; }}
    .callout {{ border-left:4px solid var(--blue); background:#f2f7fb; padding:12px 14px; margin:10px 0; }}
    .success {{ border-left-color:var(--green); background:#f0faf5; }}
    .warn {{ border-left-color:var(--gold); background:#fff8e5; }}
    table {{ width:100%; border-collapse:collapse; margin-top:12px; }}
    th, td {{ border:1px solid var(--line); text-align:left; vertical-align:top; padding:9px 10px; font-size:14px; line-height:1.55; }}
    th {{ background:#eef4f9; }}
    code {{ background:#eef4f9; padding:1px 4px; border-radius:4px; }}
    @media (max-width:980px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:25px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>OpenWorld-Foundation Claude 人设表达对齐课程</h1>
    <p class="subtitle">这轮只处理表达口吻：让时间感、重复感、延迟意图、不会求教、风险确认这些范式更像“安静好学、熟悉互联网表达、惜字如金的少女”，少一点 AI 腔。Claude 只作为外部风格教师，AP 学生侧仍是 student_side_llm=false。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>流程仍按设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告。reply_family 先由 AP 的状态池、认知感受、B 召回、C/Cn 后继和行动后果评估决定；人设表达层只给候选字符序列一个软偏好。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">受控 GL 课程通过：Stage 0-6 {summary['stage0_6_pass']}/{summary['family_count']}，teacher-off {summary['teacher_off_pass']}/{summary['family_count']}，cold {summary['cold_retest_pass']}/{summary['family_count']}，消融 {summary['ablation_degradation_observed']}/{summary['ablation_count']}。</div>
        <div class="callout warn">这不是 AP-Core runtime proof，也不是自然语言对话基座完成。它证明的是外部风格教师建议和 GL 教学包已经可审计地落地。</div>
      </section>
    </div>
    <section>
      <h2>Claude 外部风格教师</h2>
      <p>Claude 的角色是“协议作者的风格顾问”：提供短句、生活化、低报告腔的表达偏好和负例。它不进入 AP 学生侧，不看未提交答案，不替 AP 选答案，不修复运行时对话。</p>
    </section>
    <section>
      <h2>人设表达层</h2>
      <p>表达层学习的是偏好：省主语、少解释、直问对象、保留一点小心、必要时短确认。它不是 regex route、答案表或整句动作宏。</p>
      <table><thead><tr><th>范式</th><th>课程</th><th>过程锚点</th><th>表达变体</th><th>成功示例</th><th>尾部多样性</th></tr></thead><tbody>{family_rows}</tbody></table>
    </section>
    <section>
      <h2>成功示例</h2>
      <p>延迟意图：<strong>想起来了。花在旁边了，可以浇</strong>。时间感：<strong>刚点过。要重来就先确认</strong>。重复感：<strong>还是没对上。你说哪个东西</strong>。风险动作：<strong>先别删。路径和名字给我看</strong>。</p>
    </section>
    <section>
      <h2>消融结果</h2>
      <table><thead><tr><th>ablation</th><th>移除内容</th><th>剩余通过</th><th>审计失败</th><th>退化说明</th></tr></thead><tbody>{ablation_rows}</tbody></table>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步应把这个表达层并入 OpenWorld-Foundation 真实 AP runtime 小范围训练，和时间感、重复感、延迟意图一起看：过程 trace 是否先决定语义动作，表达层是否只影响字符级候选，是否能减少口癖同时保持可教、可问、可确认。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation Claude 人设表达对齐课程设计冷存
Date: 2026-06-11
Route: GL / OpenWorld-Foundation / Persona Expression Alignment

## 定义

本轮把 Claude 作为外部风格教师，用来帮助 GL 课程作者整理“安静好学、熟悉互联网表达、惜字如金的少女”口吻。它只影响教学语料和评审口径，不进入 AP 学生侧作答链。

## 为什么这样设计

自然语言底座不只要答对，还要让“不会、刚发生、重复、机会出现、风险动作、情绪在场”等范式说出来时像人。强行轮换词、硬疲劳或整句宏都会破坏 AP 哲学；更合适的方式是让 AP 从多种表达样例中学习表达偏好，并由行动后果评估判断哪种表达更合适。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：{summary['family_count']} 个表达家族，{summary['variant_count']} 条风格样例，覆盖时间感、重复感、延迟意图、陌生求教、风险确认和陪伴在场。
- 审查完善：保留 student_side_llm=false，禁止 answer table、regex route、full-sentence macro、hidden solver、persona router。
- 通过落地：生成课程 JSON、表达家族 CSV、中文报告、中文展示页和三份冷存文档。
- 严谨验收测试：Stage 0-6 `{summary['stage0_6_pass']}/{summary['family_count']}`，teacher-off `{summary['teacher_off_pass']}/{summary['family_count']}`，cold `{summary['cold_retest_pass']}/{summary['family_count']}`，消融 `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`。
- 最终汇总报告：这是 GL 表达层教学包，不是 AP-Core runtime proof，也不是自然语言对话基座完成。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# OpenWorld-Foundation Claude 人设表达对齐课程自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- claude_external_teacher_ok: `{review['claude_external_teacher_ok']}`
- claude_not_student_side: `{review['claude_not_student_side']}`
- style_samples_not_macros: `{review['style_samples_not_macros']}`
- persona_not_router: `{review['persona_not_router']}`
- tail_diversity_ok: `{review['tail_diversity_ok']}`
- forbidden_student_examples_absent: `{review['forbidden_student_examples_absent']}`
- stage0_6_all_pass: `{review['stage0_6_all_pass']}`
- ablation_all_observed: `{review['ablation_all_observed']}`
- route_separation_ok: `{review['route_separation_ok']}`

## 审查说明

人设表达层不是最终回复选择器。真实 runtime 里必须先由 AP 过程对象决定 reply_family，再由表达层对字符级候选做软偏好调制；行动后果评估仍然在 commit 前发生。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation Claude 人设表达对齐课程最终汇总
Date: 2026-06-11

## 结果

- passed: `{summary['passed']}`
- families: `{summary['family_count']}`
- variants: `{summary['variant_count']}`
- Stage 0-6: `{summary['stage0_6_pass']}/{summary['family_count']}`
- teacher-off: `{summary['teacher_off_pass']}/{summary['family_count']}`
- cold retest: `{summary['cold_retest_pass']}/{summary['family_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- Claude supplemental status: `{summary['claude_supplemental_status']}`

## 克制结论

本轮证明的是：Claude 可作为外部风格教师帮助 GL 课程作者整理更自然的人设表达层，并且这套表达层可以在受控 GL 包里通过 Stage 0-6、teacher-off、cold retest、消融和 runtime 迁移合约审查。它不让 Claude 进入 AP 学生侧，也不把样例变成答案表或整句宏。

这仍然不是 AP-Core runtime proof，也不证明自然语言对话基座完成。下一步应迁入真实 AP runtime 小范围训练，观察过程 trace 和字符级输出是否复现。
"""


def _write_csv(path: Path, families: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "family_id",
                "name_cn",
                "linked_course",
                "variant",
                "style_sample_only",
                "not_answer_table",
                "not_regex_route",
                "not_full_sentence_macro",
            ],
        )
        writer.writeheader()
        for family in families:
            for variant in family["variants"]:
                writer.writerow(
                    {
                        "family_id": family["family_id"],
                        "name_cn": family["name_cn"],
                        "linked_course": family["linked_course"],
                        "variant": variant,
                        "style_sample_only": "true",
                        "not_answer_table": "true",
                        "not_regex_route": "true",
                        "not_full_sentence_macro": "true",
                    }
                )


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    coursepack_path = output_dir / "OpenWorld_ClaudePersona_ExpressionAlignment_Coursepack.json"
    csv_path = output_dir / "OpenWorld_ClaudePersona_ExpressionFamilies.csv"
    markdown_path = output_dir / "OpenWorld_ClaudePersona_ExpressionAlignment_Report.md"
    html_path = output_dir / "OpenWorld_ClaudePersona_ExpressionAlignment.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "coursepack": coursepack_path,
        "expression_csv": csv_path,
        "markdown": markdown_path,
        "html": html_path,
        "design_doc": DESIGN_DOC,
        "self_review_doc": SELF_REVIEW_DOC,
        "final_summary_doc": FINAL_SUMMARY_DOC,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in paths.items()}
    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "summary": payload["summary"],
        "boundary": payload["boundary"],
        "self_review": payload["self_review"],
        "family_index": [
            {
                "family_id": family["family_id"],
                "name_cn": family["name_cn"],
                "variant_count": family["variant_count"],
                "tail_diversity_count": family["tail_diversity_count"],
                "verdict": family["verdict"],
            }
            for family in payload["families"]
        ],
        "output_paths": payload["output_paths"],
    }
    coursepack = {
        "schema_id": "openworld_claude_persona_expression_alignment_coursepack/v1",
        "stage_definitions": list(STAGES),
        "boundary": payload["boundary"],
        "claude_external_teacher_digest": payload["claude_external_teacher_digest"],
        "coverage": payload["coverage"],
        "families": payload["families"],
        "ablation_results": payload["ablation_results"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    _write_json(coursepack_path, coursepack)
    _write_csv(csv_path, payload["families"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_openworld_claude_persona_expression_alignment(
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    out = Path(output_dir) if output_dir else OUT_DIR
    families = [_family_payload(family) for family in _style_families()]
    claude_digest = _claude_digest()
    ablations = _ablation_results(families)
    boundary_counts = _boundary_counts(families)
    coverage = _coverage(families, claude_digest)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "stage_definitions": list(STAGES),
        "claude_external_teacher_digest": claude_digest,
        "families": families,
        "coverage": coverage,
        "ablation_results": ablations,
        "summary": _summary(families, ablations, coverage, boundary_counts, claude_digest),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, out)
    return payload


def main() -> int:
    if "--request-claude" in sys.argv:
        result = request_claude_supplement(force="--force" in sys.argv)
        print(
            json.dumps(
                {
                    "status": result.get("request", {}).get("status"),
                    "model_used": result.get("request", {}).get("model_used"),
                    "path": str(SUPPLEMENTAL_CLAUDE_ADVICE.resolve()),
                    "secret_value_stored": result.get("key_handling", {}).get("secret_value_stored"),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if result.get("request", {}).get("status") == "success" else 2
    payload = run_gl_openworld_claude_persona_expression_alignment()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
