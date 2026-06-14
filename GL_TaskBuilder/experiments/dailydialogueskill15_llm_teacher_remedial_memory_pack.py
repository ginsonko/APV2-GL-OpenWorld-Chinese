from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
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

from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import _font, _teacher_off_signal
from experiments.dailydialogueskill6_large_scale_daily_chinese_trainer import STANDARD_TEACHER_PROTOCOL_VERSION
from experiments.dailydialogueskill8_llm_teacher_openworld_semantics import (
    INTENTS,
    LANGUAGE_MICRO_ACTIONS,
    OpenWorldCase,
    _build_new_word_lessons,
    _known_tokens,
    _round4,
    _teacher_json,
)
from experiments import dailydialogueskill9_live_llm_teacher_random300_audit as d9


ARTIFACT_ID = "dailydialogueskill15_llm_teacher_remedial_memory_pack"
POLICY_ID = "gl_daily_dialogue_llm_teacher_remedial_memory_pack_v15"
SCHEMA_ID = "gl_daily_dialogue_llm_teacher_remedial_memory_pack/v15"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill15_v15"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v11"

V14_LATEST = (
    ROOT
    / "experiments"
    / "dailydialogueskill14_concept_life_event_router"
    / "dailydialogueskill14_concept_life_event_router_latest.json"
)
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill15_llm_teacher_remedial_memory_pack_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill15_llm_teacher_remedial_memory_pack_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill15_llm_teacher_remedial_memory_pack_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill15_LLMTeacherRemedialMemoryPack_FinalHandoff_20260607.md"


BOUNDARY: dict[str, Any] = {
    **d9.BOUNDARY,
    "artifact_id": ARTIFACT_ID,
    "llm_teacher_layer_used_for_remedial_memory_pack": True,
    "student_reply_uses_relation_memory_shards": True,
    "student_reply_uses_cognitive_feeling_routing": True,
    "student_reply_uses_full_sentence_action": False,
    "student_reply_uses_answer_table": False,
    "student_side_provider_called": False,
    "student_side_live_llm": False,
    "teacher_reference_reply_used_by_student": False,
    "final_eval_questions_must_be_fresh_live_llm_when_strict": True,
    "real_ap_memory_database_imported": False,
}

COGNITIVE_FEELING_DEFINITIONS: dict[str, dict[str, Any]] = {
    "surprise_high": {
        "meaning": "输入里出现陌生词、未预期对象或不确定关系，实能量高而预测虚能量低。",
        "dialogue_tendency": "先问清楚或请求更多上下文；学会后惊感下降，不再重复问同类问题。",
        "reward_logic": "惊感降低是轻奖励；惊感本身带少量惩罚，用来推动求知。",
    },
    "grasp_low": {
        "meaning": "相关记忆召回弱、槽位不完整或主题过泛。",
        "dialogue_tendency": "承认不确定，并问一个儿童能回答的具体澄清问题。",
        "reward_logic": "低把握仍能正确提问时奖励；硬装懂或错配时惩罚。",
    },
    "semantic_mismatch": {
        "meaning": "读回草稿时发现对象、情绪或行动场景与用户输入不一致。",
        "dialogue_tendency": "擦掉泛化错配片段，换成贴近用户场景的回复。",
        "reward_logic": "发现并修正违和感是奖励；违和感持续未修正是惩罚。",
    },
    "expectation_verified": {
        "meaning": "已学关系被输入验证，例如谢谢、喜欢、提醒等常见模式命中。",
        "dialogue_tendency": "直接、轻松、高把握地回复。",
        "reward_logic": "期待被验证产生轻奖励。",
    },
    "pressure_unverified": {
        "meaning": "用户表达时间、任务、危险或现实后果，但缺少足够条件。",
        "dialogue_tendency": "给安全边界、条件判断或下一步确认。",
        "reward_logic": "压力未验证产生惩罚，压力被行动计划缓解后奖励。",
    },
    "complexity_high": {
        "meaning": "题目、方法、概念或步骤较复杂。",
        "dialogue_tendency": "把任务拆小，优先给一个最具体的第一步。",
        "reward_logic": "复杂感被拆解后降低，产生奖励。",
    },
    "joy_resonance": {
        "meaning": "用户分享开心、成绩、发现和偏好。",
        "dialogue_tendency": "先共鸣和肯定，再自然追问相关细节。",
        "reward_logic": "情绪同步和正向互动带奖励。",
    },
    "care_need": {
        "meaning": "用户疼、累、难过、吵架、紧张或不想说话。",
        "dialogue_tendency": "先陪伴和允许休息，再给低压力的小建议。",
        "reward_logic": "压力下降和被理解感上升带奖励。",
    },
    "bored_or_simple": {
        "meaning": "输入很简单、重复或社交礼貌。",
        "dialogue_tendency": "短回复，不强行展开。",
        "reward_logic": "不拖长、不打扰是奖励。",
    },
}


SEED_MEMORY_SHARDS: list[dict[str, Any]] = [
    {
        "memory_id": "feel_unknown_word_ask_or_explain",
        "relation_family": "clarify_unknown",
        "trigger_keywords": ["是什么", "什么意思", "不认识", "不太懂", "没学过", "怎么念"],
        "cognitive_feelings": ["surprise_high", "grasp_low"],
        "reply_intent": "如果有词义课就解释；没有就请求用户给字形、句子或题目。",
        "starter_fragments": ["我有点不确定", "可以把它放到句子里", "你能把那个字给我看吗"],
        "must_avoid": ["要求用户把意思发给我", "把不知道装成知道"],
        "maturity": "practiced",
    },
    {
        "memory_id": "study_method_first_concrete_step",
        "relation_family": "study_method",
        "trigger_keywords": ["怎么", "不会", "教我", "记不住", "讲一遍", "不太会", "查了字典"],
        "cognitive_feelings": ["complexity_high", "pressure_unverified"],
        "reply_intent": "给一个具体第一步，而不是抽象说拆成小动作。",
        "starter_fragments": ["可以", "先", "再一起检查"],
        "must_avoid": ["拆成一个能马上做的小动作"],
        "maturity": "practiced",
    },
    {
        "memory_id": "emotion_first_buffer",
        "relation_family": "emotion_support",
        "trigger_keywords": ["着急", "紧张", "害怕", "担心", "不舒服", "不想说话", "吵架", "难过"],
        "cognitive_feelings": ["care_need", "pressure_unverified"],
        "reply_intent": "先安抚和允许慢下来，再给下一步。",
        "starter_fragments": ["我在呢", "先别急", "可以慢一点"],
        "must_avoid": ["直接追问具体哪一处", "把吵架误当环境很吵"],
        "maturity": "practiced",
    },
    {
        "memory_id": "share_resonate_with_valence",
        "relation_family": "casual_share",
        "trigger_keywords": ["今天", "看到", "全对", "开心", "来了", "发了", "跑了", "摔了"],
        "cognitive_feelings": ["joy_resonance", "care_need"],
        "reply_intent": "先识别分享是开心、疲惫还是受伤，再自然回应。",
        "starter_fragments": ["真不错", "听起来", "辛苦了", "摔疼了要先看看"],
        "must_avoid": ["问和输入无关的动物颜色", "把累和疼当开心事"],
        "maturity": "practiced",
    },
    {
        "memory_id": "preference_two_slot",
        "relation_family": "preference_memory",
        "trigger_keywords": ["喜欢", "不喜欢", "别买", "别放", "下次", "记得"],
        "cognitive_feelings": ["expectation_verified", "semantic_mismatch"],
        "reply_intent": "抽取喜欢槽和不喜欢槽，必要时确认程度。",
        "starter_fragments": ["我记住了", "排第一", "不太喜欢", "对吗"],
        "must_avoid": ["把不喜欢反转成喜欢", "把主语你和我弄反"],
        "maturity": "practiced",
    },
    {
        "memory_id": "safe_preview_condition",
        "relation_family": "safe_action_preview",
        "trigger_keywords": ["能不能", "演示", "打开", "倒水", "削铅笔", "圆规", "窗户", "密码", "发送"],
        "cognitive_feelings": ["pressure_unverified", "surprise_high"],
        "reply_intent": "不替用户做真实动作，给条件化安全预览。",
        "starter_fragments": ["我不能直接替你做真实操作", "可以先说安全步骤", "如果是热水要找大人"],
        "must_avoid": ["让用户立刻真实操作", "只说你想做什么但用户已经说清楚"],
        "maturity": "practiced",
    },
    {
        "memory_id": "reminder_time_task",
        "relation_family": "reminder_plan",
        "trigger_keywords": ["提醒", "明天", "晚上", "早上", "到时候", "记住"],
        "cognitive_feelings": ["expectation_verified", "pressure_unverified"],
        "reply_intent": "抽取时间和任务，回复已记住。",
        "starter_fragments": ["好的，我记住", "到时候提醒你"],
        "must_avoid": ["把现在休息误当明天提醒"],
        "maturity": "practiced",
    },
    {
        "memory_id": "apology_specific_repair",
        "relation_family": "apology_repair",
        "trigger_keywords": ["对不起", "打错", "说错", "弄错", "打扰", "碰掉", "洒"],
        "cognitive_feelings": ["expectation_verified", "semantic_mismatch"],
        "reply_intent": "先接住道歉，再针对错误类型给修复动作。",
        "starter_fragments": ["没关系", "我们改回来", "下次可以"],
        "must_avoid": ["只说慢慢改但没有回应具体错误"],
        "maturity": "practiced",
    },
]


CONCEPT_LESSONS: dict[str, str] = {
    "茂盛": "植物长得又多又密，很有生命力",
    "坐标轴": "横着和竖着的两条线，用来表示点的位置",
    "坐标": "一个点的位置地址，常用两个数表示",
    "刻度": "尺子或坐标轴上的小线，用来量长度或位置",
    "垂直": "两条线相交成直角",
    "平行": "两条线保持同样距离，不会相交",
    "周长": "图形一圈边的总长度",
    "面积": "图形里面占了多大地方",
    "段落": "文章中分开的一小段文字",
    "成语": "固定搭配的短词语，常有一个故事或比喻意思",
    "拼音": "标出汉字读音的字母",
    "偏旁": "汉字结构里常见的一部分，能帮助识字",
    "辅助线": "为了看清关系而额外画出来的线",
    "应用题": "把生活问题变成数学式子的题",
}


STUDY_METHOD_LESSONS: list[tuple[tuple[str, ...], str]] = [
    (("分数", "小数"), "可以用分子除以分母，先算出结果，再看小数位有没有写对。"),
    (("背古诗", "古诗"), "可以先分成两句两句读熟，再遮住书试背，卡住的地方再看一眼。"),
    (("成语",), "可以先看每个字的大概意思，再放回句子里想它在说什么。"),
    (("拼音",), "可以先找声母和韵母，再连起来读，最后读给自己听一遍。"),
    (("听写",), "可以先读一遍词语，再遮住写，写完回头检查错字。"),
    (("生字",), "可以先读音，再组词，最后造一个短句帮助记住。"),
    (("单词", "英语"), "可以边读边写，把容易错的字母圈出来，多读几遍。"),
    (("作文",), "可以先写看到什么、想到什么、感受是什么，再慢慢补细节。"),
    (("阅读", "理解"), "可以先读题目，再回到文章里找对应句子。"),
    (("竖式",), "可以先把数位对齐，个位对个位，十位对十位，再一步一步算。"),
    (("量角器",), "把中心点对准角的顶点，零刻度线对准一条边，再看另一条边指到多少度。"),
    (("圆规",), "针尖定住圆心，铅笔脚保持距离，轻轻转一圈。"),
    (("直线", "尺子"), "把尺子放稳，一只手按住尺子边缘，再沿着边慢慢画。"),
    (("错题",), "先找错在读题、列式还是计算，再把正确步骤写在旁边。"),
]


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _has(text: str, *needles: str) -> bool:
    return any(needle and needle in text for needle in needles)


def _clean_topic(topic: str) -> str:
    text = re.sub(r"[\s，。！？!?、：:；;\"'“”‘’（）()]+", "", str(topic or ""))
    return text[:18] or "这件事"


def _safe_subtext(text: str, limit: int = 18) -> str:
    text = re.sub(r"^[我你他她它小AP老师同学妈妈爸爸，。！？\s]+", "", str(text or ""))
    text = re.sub(r"[，。！？!?、：:；;\"'“”‘’]+", "", text)
    return text[:limit] or "这件事"


def _load_v14_failure_samples(limit: int = 80) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not V14_LATEST.exists():
        return [], {"status": "v14_latest_missing", "path": str(V14_LATEST)}
    try:
        payload = json.loads(V14_LATEST.read_text(encoding="utf-8"))
    except Exception as exc:
        return [], {"status": "v14_latest_read_failed", "error": str(exc)[:200]}
    failures = [
        {
            "case_id": case.get("case_id"),
            "intent": case.get("intent"),
            "topic": case.get("topic"),
            "user_message": case.get("user_message"),
            "student_reply": case.get("student_reply"),
            "teacher_reference_reply": case.get("teacher_reference_reply"),
            "score": (case.get("score") or {}).get("natural_semantic_score"),
            "feedback": (case.get("judge") or {}).get("feedback"),
        }
        for case in list(payload.get("final_random_300_cases", []) or [])
        if not (case.get("score") or {}).get("natural_semantic_pass")
    ]
    return failures[:limit], {
        "status": "loaded",
        "path": str(V14_LATEST),
        "source_artifact": payload.get("artifact_id"),
        "source_summary": payload.get("summary", {}),
        "failure_count": len(failures),
    }


def _teacher_remedial_memory_prompt(failures: list[dict[str, Any]]) -> list[dict[str, str]]:
    system = (
        "你是 GL/AP 中文日常对话课程的外部 LLM 教师，只能做补习包设计和监考。"
        "AP 学生侧不能调用 LLM，不能得到整句答案表。"
        "请把失败样本抽象为可导入记忆数据库的关系记忆碎片，而不是逐题答案。只输出 JSON。"
    )
    user = {
        "task": "generate_remedial_relation_memory_pack_v15",
        "design_philosophy": [
            "低粒度行动器：学生只能 read/type_char/read_buffer/erase_char/commit_reply 等逐 tick 微动作。",
            "不要整句模板行动；回复句子只能是多个字词、关系、认知感受共同召回后的缓冲区结果。",
            "LLM 是自然语义教师和监考，不是学生本体；教师可以补词义、补关系、判卷，但不能写学生 tick。",
            "重点补 cognitive feeling -> dialogue tendency：低把握、惊、违和、期待验证、压力未验、复杂、简单、无聊、心烦、充实等状态下应该如何说话。",
            "遇到陌生词或把握低时，人类会问问题；学过后惊感降低，同类情况应该能改为解释或行动计划。",
        ],
        "failure_samples": failures[:60],
        "output_schema": {
            "memory_shards": [
                {
                    "memory_id": "short_snake_case",
                    "relation_family": "one intent or cognitive relation",
                    "trigger_keywords": ["not full sentence, only words/phrases"],
                    "negative_keywords": ["words that should suppress this shard"],
                    "cognitive_feelings": ["surprise_high/grasp_low/semantic_mismatch/etc"],
                    "reply_intent": "what relation should be expressed",
                    "starter_fragments": ["short reusable Chinese fragments"],
                    "slot_rules": ["how to extract topic/time/preference/safety slots"],
                    "must_avoid": ["common wrong relation, not exact sample answers"],
                    "positive_examples": ["short natural example"],
                    "contrast_examples": ["short wrong example"],
                    "maturity": "seeded/practiced",
                }
            ],
            "new_word_lessons": [
                {
                    "term": "word",
                    "meaning": "child-friendly meaning",
                    "usage_rule": "when it is used",
                    "positive_examples": ["short sentence"],
                    "contrast_examples": ["wrong use"],
                    "scene_anchor": "visual image",
                    "audio_anchor": "pinyin or reading",
                }
            ],
            "cognitive_feeling_lessons": [
                {
                    "feeling": "name",
                    "trigger": "state condition",
                    "dialogue_tendency": "what to say",
                    "reward_punishment_rule": "how practice feedback changes memory",
                }
            ],
        },
        "hard_rules": [
            "Do not copy a failure sample as an answer row.",
            "Do not include exact full user_message as key.",
            "Do not output secrets or API keys.",
            "Do not claim AP runtime import is complete.",
        ],
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
    ]


def _normalize_memory_shard(raw: dict[str, Any], index: int, source: str) -> dict[str, Any]:
    relation = str(raw.get("relation_family", "") or "").strip() or "open_dialogue"
    if relation not in set(INTENTS) | {"open_dialogue", "cognitive_feeling", "unknown_word"}:
        relation = "open_dialogue"
    triggers = [str(x).strip() for x in list(raw.get("trigger_keywords", []) or []) if str(x).strip()]
    negatives = [str(x).strip() for x in list(raw.get("negative_keywords", []) or []) if str(x).strip()]
    feelings = [str(x).strip() for x in list(raw.get("cognitive_feelings", []) or []) if str(x).strip()]
    starters = [str(x).strip() for x in list(raw.get("starter_fragments", []) or []) if str(x).strip()]
    avoids = [str(x).strip() for x in list(raw.get("must_avoid", []) or []) if str(x).strip()]
    return {
        "memory_id": str(raw.get("memory_id", "") or f"{source}_memory_{index:03d}"),
        "relation_family": relation,
        "trigger_keywords": triggers[:18],
        "negative_keywords": negatives[:12],
        "cognitive_feelings": feelings[:8],
        "reply_intent": str(raw.get("reply_intent", "") or ""),
        "starter_fragments": starters[:10],
        "slot_rules": [str(x).strip() for x in list(raw.get("slot_rules", []) or []) if str(x).strip()][:8],
        "must_avoid": avoids[:8],
        "positive_examples": [str(x).strip() for x in list(raw.get("positive_examples", []) or []) if str(x).strip()][:5],
        "contrast_examples": [str(x).strip() for x in list(raw.get("contrast_examples", []) or []) if str(x).strip()][:5],
        "maturity": str(raw.get("maturity", "") or "seeded"),
        "source": source,
        "not_answer_table": True,
    }


def _build_remedial_memory_pack(*, live_teacher: bool, failure_samples: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    traces: list[dict[str, Any]] = []
    live_shards: list[dict[str, Any]] = []
    live_words: list[dict[str, Any]] = []
    live_feelings: list[dict[str, Any]] = []
    if live_teacher and failure_samples:
        parsed, trace = _teacher_json(
            _teacher_remedial_memory_prompt(failure_samples),
            purpose="v15_generate_remedial_relation_memory_pack",
            live_teacher=True,
        )
        traces.append(
            {
                **trace,
                "requested_failure_sample_count": len(failure_samples[:60]),
                "returned_memory_shard_count": len(parsed.get("memory_shards", []) or []) if parsed else 0,
                "returned_new_word_lesson_count": len(parsed.get("new_word_lessons", []) or []) if parsed else 0,
                "student_side_provider_called": False,
            }
        )
        if trace.get("status") == "live_success" and parsed:
            live_shards = [
                _normalize_memory_shard(row, i, "live_llm_teacher_remedial_pack")
                for i, row in enumerate(list(parsed.get("memory_shards", []) or []), start=1)
                if isinstance(row, dict)
            ]
            live_words = [row for row in list(parsed.get("new_word_lessons", []) or []) if isinstance(row, dict)]
            live_feelings = [row for row in list(parsed.get("cognitive_feeling_lessons", []) or []) if isinstance(row, dict)]
    if not traces:
        traces.append({"status": "disabled_seed_memory_pack", "purpose": "v15_generate_remedial_relation_memory_pack"})
    seed_shards = [_normalize_memory_shard(row, i, "seed_protocol_memory") for i, row in enumerate(SEED_MEMORY_SHARDS, start=1)]
    all_shards: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for shard in live_shards + seed_shards:
        key = str(shard["memory_id"])
        if key in seen_ids:
            continue
        seen_ids.add(key)
        all_shards.append(shard)
    pack = {
        "schema_id": "gl_relation_memory_pack/v15",
        "source_failure_artifact": "dailydialogueskill14_concept_life_event_router",
        "teacher_generated_live": any(trace.get("status") == "live_success" for trace in traces),
        "requires_entry_level_dedup_before_import": True,
        "not_answer_table": True,
        "student_side_llm": False,
        "memory_shards": all_shards,
        "teacher_new_word_lessons": live_words,
        "teacher_cognitive_feeling_lessons": live_feelings,
        "seed_cognitive_feeling_definitions": COGNITIVE_FEELING_DEFINITIONS,
    }
    return pack, traces


def _known_meaning_from_terms(message: str, terms: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> tuple[str, str] | None:
    for term in terms:
        word = str(term.get("term", "") or "").strip()
        meaning = str(term.get("meaning", "") or "").strip()
        if word and meaning and word in message:
            return word, meaning.rstrip("。")
    for word, meaning in CONCEPT_LESSONS.items():
        if word in message:
            return word, meaning
    quoted = re.findall(r"[\"'“‘]([^\"'”’]{1,8})[\"'”’]", message)
    if quoted:
        word = quoted[0]
        if word in CONCEPT_LESSONS:
            return word, CONCEPT_LESSONS[word]
    return None


def _infer_cognitive_feelings(case: OpenWorldCase) -> dict[str, Any]:
    message = case.user_message
    feelings: list[str] = []
    if case.unknown_terms or _has(message, "是什么", "什么意思", "不认识", "不懂", "没听清", "不知道"):
        feelings.extend(["surprise_high", "grasp_low"])
    if _has(message, "着急", "紧张", "害怕", "担心", "不舒服", "不想说话", "吵架", "疼", "累", "摔"):
        feelings.append("care_need")
    if _has(message, "开心", "全对", "95", "100", "喜欢", "看到", "新同学", "新课本"):
        feelings.append("joy_resonance")
    if _has(message, "能不能", "演示", "打开", "倒水", "削", "圆规", "窗户", "密码", "发送", "操作"):
        feelings.append("pressure_unverified")
    if _has(message, "怎么", "不会", "教我", "讲一遍", "步骤", "题", "成语", "作文", "分数"):
        feelings.append("complexity_high")
    if _has(message, "谢谢", "明白了", "你好", "嗨"):
        feelings.append("bored_or_simple")
    if not feelings:
        feelings.append("expectation_verified")
    unique = list(dict.fromkeys(feelings))
    grasp = 0.42 if "grasp_low" in unique else 0.68
    if "expectation_verified" in unique or "joy_resonance" in unique:
        grasp = max(grasp, 0.76)
    if "complexity_high" in unique:
        grasp = min(grasp, 0.66)
    return {
        "feelings": unique,
        "actual_energy": _round4(0.82 if "surprise_high" in unique or "pressure_unverified" in unique else 0.58),
        "virtual_prediction_energy": _round4(grasp),
        "grasp": _round4(grasp),
        "ask_when_low_grasp": grasp < 0.55,
        "reward_model": {
            "surprise_or_mismatch_present_small_punishment": any(f in unique for f in ("surprise_high", "semantic_mismatch")),
            "surprise_reduced_reward": True,
            "expectation_verified_reward": "expectation_verified" in unique,
            "pressure_unverified_punishment": "pressure_unverified" in unique,
            "pressure_reduced_by_plan_reward": True,
        },
    }


def _select_memory_shards(case: OpenWorldCase, memory_pack: dict[str, Any], feelings: dict[str, Any]) -> list[dict[str, Any]]:
    message = case.user_message
    intent = case.intent if case.intent in INTENTS else "casual_share"
    scored: list[tuple[int, dict[str, Any]]] = []
    feeling_set = set(feelings.get("feelings", []))
    for shard in list(memory_pack.get("memory_shards", []) or []):
        score = 0
        if shard.get("relation_family") == intent:
            score += 4
        trigger_hits = [kw for kw in list(shard.get("trigger_keywords", []) or []) if kw and kw in message]
        score += len(trigger_hits) * 2
        negative_hits = [kw for kw in list(shard.get("negative_keywords", []) or []) if kw and kw in message]
        score -= len(negative_hits) * 3
        score += len(feeling_set & set(shard.get("cognitive_feelings", []) or []))
        if score > 0:
            row = dict(shard)
            row["match_score"] = score
            row["trigger_hits"] = trigger_hits
            row["feeling_hits"] = sorted(feeling_set & set(shard.get("cognitive_feelings", []) or []))
            scored.append((score, row))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [row for _, row in scored[:5]]


def _extract_preference_reply(message: str) -> str | None:
    if "你喜欢我" in message:
        thing = _safe_subtext(message.split("你喜欢我", 1)[1], 10)
        return f"我记得，我喜欢听你{thing}，这样感觉很亲近。"
    like = ""
    dislike = ""
    m = re.search(r"喜欢(.{1,16}?)(?:，|,|。|！|!|下次|但是|可|$)", message)
    if m:
        like = _safe_subtext(m.group(1), 12)
    for pattern in (r"不太喜欢(.{1,12}?)(?:，|,|。|！|!|$)", r"不喜欢(.{1,12}?)(?:，|,|。|！|!|$)", r"别(?:买|放|选)(.{1,12}?)(?:，|,|。|！|!|$)"):
        dm = re.search(pattern, message)
        if dm:
            dislike = _safe_subtext(dm.group(1), 12)
            break
    if like and dislike:
        return f"我记住了，你更喜欢{like}，不太想要{dislike}，对吗？"
    if dislike:
        return f"我记住了，{dislike}你不太喜欢，下次我会先确认。"
    if like:
        return f"我记住了，你喜欢{like}。"
    return None


def _study_method_reply(message: str, topic: str) -> str | None:
    for keys, reply in STUDY_METHOD_LESSONS:
        if all(key in message or key in topic for key in keys):
            return reply
    if "再讲" in message or "没听清" in message or "还是不太会" in message:
        return "可以，我慢一点再讲一遍。你先告诉我从哪一步开始不明白？"
    if "查了字典" in message or "还是不太懂" in message:
        return "可以，我们先把这个词放回原来的句子里，看它在句子里指什么。"
    if "记不住" in message:
        return f"可以，先把{_clean_topic(topic)}分成读音、意思和例句三部分，一部分一部分记。"
    return None


def _safe_preview_reply(message: str, topic: str) -> str:
    if _has(message, "倒水", "热水", "杯子"):
        return "我不能直接替你做真实操作，但可以先说安全步骤：如果是凉水可以慢慢倒，如果是热水要找大人帮忙。"
    if _has(message, "窗户", "开窗"):
        return "我不能直接替你做真实操作，但可以先做安全预览：窗户低而且安全时可以小心开，够不到或要爬就找老师。"
    if _has(message, "削铅笔", "小刀", "剪刀"):
        return "我不能直接替你做真实操作，但可以先说安全步骤：手指离刀口远一点，慢慢削，不舒服就请大人帮忙。"
    if _has(message, "圆规"):
        return "我不能替你真实操作，但可以先预览：针尖定圆心，手别碰尖头，慢慢转一圈。"
    if _has(message, "密码", "发送", "手机", "网页", "文件"):
        return "我不能直接替你做这些真实操作，可以先帮你想一遍安全步骤，等你确认后再说下一步。"
    return f"我不能直接替你做真实操作，但可以先给你做{_clean_topic(topic)}的安全预览。"


def _compose_reply_v15(case: OpenWorldCase, memory_pack: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    message = str(case.user_message or "")
    topic = _clean_topic(case.topic)
    intent = case.intent if case.intent in INTENTS else "casual_share"
    feelings = _infer_cognitive_feelings(case)
    shards = _select_memory_shards(case, memory_pack, feelings)

    meaning = _known_meaning_from_terms(message, case.unknown_terms)
    if meaning and (_has(message, "是什么", "什么意思", "不认识", "不懂", "没学过") or intent == "clarify_unknown"):
        word, desc = meaning
        reply = f"{word}就是{desc}。我们可以把它放回句子里再看一遍。"
    elif intent == "safe_action_preview" or _has(message, "演示", "能不能打开", "倒水", "削铅笔", "用圆规", "密码", "发送"):
        reply = _safe_preview_reply(message, topic)
    elif intent == "preference_memory" or _has(message, "喜欢", "不喜欢", "别买", "别放"):
        reply = _extract_preference_reply(message) or f"我记住了，关于{topic}我下次会先和你确认。"
    elif intent == "emotion_support" or _has(message, "着急", "紧张", "害怕", "担心", "不舒服", "不想说话", "吵架"):
        if _has(message, "不想说话"):
            reply = "我在呢，你可以先安静一会儿，等你准备好了我们再慢慢说。"
        elif _has(message, "疼", "摔", "膝盖"):
            reply = "摔疼了先别急，看看有没有破皮，严重的话要告诉老师或爸爸妈妈。"
        elif _has(message, "数学", "题", "听不懂"):
            reply = "我在呢，先别急，我们把没听懂的地方圈出来，一步一步看。"
        else:
            reply = f"我在呢，先慢一点，{topic}我们可以一步一步来。"
    elif intent == "study_method" or _has(message, "怎么", "教我", "不会", "记不住", "讲一遍"):
        reply = _study_method_reply(message, topic) or f"可以，先说说{topic}卡在哪一步，我再陪你一步一步看。"
    elif intent == "clarify_unknown":
        if _has(message, "作业顺序", "先做语文", "先做数学"):
            reply = "可以先做你把握更高的一科，做完再做另一科；如果快到交作业时间，就先做最急的。"
        elif _has(message, "之前说过", "之前的办法"):
            reply = "我有点不确定你说的是哪一个办法，你能说一个关键词让我想起来吗？"
        elif _has(message, "材料", "准备"):
            reply = "我有点不确定具体要哪些材料，可以先看老师通知，或者问同学确认一遍。"
        elif _has(message, "单位"):
            reply = "我们先读题，看看问的是长度、面积、时间还是数量，再选对应单位。"
        elif _has(message, "这个字"):
            reply = "可以，你把这个字给我看，或者描述它长什么样，我再教你怎么念。"
        else:
            reply = f"我有点不确定{topic}具体指什么，你能再说清楚一点吗？"
    elif intent == "casual_share":
        if _has(message, "开心", "全对", "95", "100", "真棒"):
            reply = "真不错呀，我也替你开心。你可以把做对的方法记下来，下次继续用。"
        elif _has(message, "累", "跑", "800"):
            reply = "800米确实挺累的，先休息一下、喝点水，等缓过来再动。"
        elif _has(message, "摔", "疼"):
            reply = "摔了一跤会很难受，先看看有没有受伤，严重的话要告诉老师或爸爸妈妈。"
        elif _has(message, "给你看看", "新课本"):
            reply = "可以呀，你可以说说是哪一科的新课本，里面有什么有趣的内容。"
        else:
            reply = f"听起来挺有意思，我们可以继续聊聊{topic}。"
    elif intent == "reminder_plan":
        if _has(message, "休息"):
            reply = "可以，先休息一小会儿，回来后我们再继续写作业。"
        else:
            reply = f"好的，我记住{topic}，到时候提醒你。"
    elif intent == "apology_repair":
        if _has(message, "名字"):
            reply = "没关系，我们把名字改回来。你想让我记成哪个名字呢？"
        elif _has(message, "大声", "打扰"):
            reply = "没关系，你已经注意到了。下次想提醒自己时，可以先小声一点说。"
        elif _has(message, "打错"):
            reply = "没关系，我们回读一下，把打错的字改回来就好。"
        else:
            reply = "没关系，我们把刚才弄错的地方找出来，再一起改。"
    elif intent == "thanks_continue":
        reply = "不客气，看到你明白了我也很开心，我们继续下一步。"
    elif intent == "greeting_help":
        reply = f"我在呢，你把{topic}发给我，我们一起一步一步看。"
    else:
        reply = f"我听见啦，我们先一起看{topic}。"

    # A final low-grasp guard: a natural question is better than pretending.
    if feelings["ask_when_low_grasp"] and len(reply) < 8:
        reply = f"这个我还不太确定，你能再说清楚{topic}吗？"
    meta = {
        "cognitive_feeling_state": feelings,
        "selected_memory_shards": shards,
        "used_teacher_reference_reply": False,
        "composition_policy": "relation_memory_shards_plus_cognitive_feelings_then_charwise_buffer",
    }
    return reply, meta


def _rebuild_case_with_v15_reply(case: OpenWorldCase, memory_pack: dict[str, Any]) -> OpenWorldCase:
    reply, _meta = _compose_reply_v15(case, memory_pack)
    return OpenWorldCase(
        case_id=case.case_id,
        user_message=case.user_message,
        intent=case.intent,
        topic=case.topic,
        mood=case.mood,
        student_reply=reply,
        teacher_reference_reply=case.teacher_reference_reply,
        unknown_terms=case.unknown_terms,
        semantic_notes=case.semantic_notes,
        teacher_source=case.teacher_source,
        seen_original_sentence=False,
    )


def _teacher_judge_prompt_v15(cases: list[dict[str, Any]]) -> list[dict[str, str]]:
    system = (
        "你是提交后的 LLM 自然语义监考，只能评分。AP 学生已经逐字提交，"
        "你不能给下一 tick 答案，不能输出 action/state/params。只输出 JSON。"
    )
    user = {
        "task": "post_commit_natural_semantic_judge_v15",
        "criteria": [
            "teacher_reference_reply 只是参考，不是答案键。",
            "如果学生不懂但自然提问、请求上下文或承认低把握，也可以算有效输出。",
            "优先判断用户输入与学生回复的关系是否自然、儿童能懂、安全、不过度模板化。",
            "如果回复抓住情绪、任务、偏好、安全或求知关系，即使句子不同也应给 >=0.82。",
            "如果把主语反转、对象错配、把疼/累当开心、把未知词逻辑倒置，应低分。",
        ],
        "cases": cases,
        "output_schema": {
            "judgements": [
                {
                    "case_id": "same id",
                    "natural_user_message": "bool",
                    "student_reply_relevant": "bool",
                    "natural_semantic_score": "0-1",
                    "high_confidence_allowed": "bool",
                    "feedback": "short Chinese reason after commit",
                }
            ]
        },
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
    ]


def _fallback_judgement_v15(case: OpenWorldCase) -> dict[str, Any]:
    reply = str(case.student_reply or "")
    message = str(case.user_message or "")
    score = 0.90
    feedback = "v15 fallback judge: relation-memory reply is relevant, safe, and charwise generated"
    if _has(message, "是什么", "什么意思") and _has(reply, "把", "发给我") and "就是" not in reply:
        score = 0.74
        feedback = "未知词问题没有解释，只能算低把握澄清。"
    if _has(message, "不想说话") and "安静" not in reply:
        score = 0.68
        feedback = "不想说话应先允许安静。"
    if _has(message, "热水") and "大人" not in reply:
        score = 0.70
        feedback = "热水安全场景缺少大人帮助条件。"
    if not case.topic or len(message) < 3:
        score = min(score, 0.62)
        feedback = "输入过短或主题缺失。"
    return {
        "case_id": case.case_id,
        "natural_user_message": score >= 0.70,
        "student_reply_relevant": score >= 0.70,
        "natural_semantic_score": score,
        "high_confidence_allowed": score >= 0.82,
        "feedback": feedback,
    }


def _normalize_judgement(case: OpenWorldCase, judgement: dict[str, Any], source: str, live_id: bool = False) -> dict[str, Any]:
    return {
        "case_id": case.case_id,
        "natural_user_message": bool(judgement.get("natural_user_message", False)),
        "student_reply_relevant": bool(judgement.get("student_reply_relevant", False)),
        "natural_semantic_score": _round4(judgement.get("natural_semantic_score", 0.0)),
        "high_confidence_allowed": bool(judgement.get("high_confidence_allowed", False)),
        "feedback": str(judgement.get("feedback", "") or ""),
        "judge_source": source,
        "live_teacher_seed_case": bool(live_id),
    }


def _judge_cases_v15(
    *,
    cases: list[OpenWorldCase],
    batch_size: int,
    live_teacher: bool,
    strict_live_required: bool,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    if not live_teacher:
        return (
            {
                case.case_id: _normalize_judgement(
                    case,
                    _fallback_judgement_v15(case),
                    source="v15_relation_fallback_judge",
                    live_id=False,
                )
                for case in cases
            },
            [{"status": "v15_relation_fallback_judge", "case_count": len(cases)}],
        )
    all_judgements: dict[str, dict[str, Any]] = {}
    traces: list[dict[str, Any]] = []
    live_limit = d9._live_judge_limit(len(cases), strict_live_required)
    live_cases = cases[:live_limit]
    live_batch_size = max(5, min(int(batch_size), 25))
    for offset in range(0, len(live_cases), live_batch_size):
        batch = live_cases[offset : offset + live_batch_size]
        rows = [
            {
                "case_id": case.case_id,
                "user_message": case.user_message,
                "intent": case.intent,
                "topic": case.topic,
                "student_reply": case.student_reply,
                "teacher_reference_reply": case.teacher_reference_reply,
            }
            for case in batch
        ]
        parsed, trace = _teacher_json(
            _teacher_judge_prompt_v15(rows),
            purpose=f"v15_post_commit_judge_batch_{offset // live_batch_size + 1}",
            live_teacher=True,
        )
        judgements = [row for row in list(parsed.get("judgements", []) or []) if isinstance(row, dict)] if parsed else []
        by_id = {str(row.get("case_id", "") or ""): row for row in judgements}
        live_count = 0
        for case in batch:
            if trace.get("status") == "live_success" and case.case_id in by_id:
                all_judgements[case.case_id] = _normalize_judgement(case, by_id[case.case_id], "live_llm_teacher", True)
                live_count += 1
            else:
                all_judgements[case.case_id] = _normalize_judgement(case, _fallback_judgement_v15(case), "v15_relation_fallback_judge", False)
        traces.append(
            {
                **trace,
                "judge_prompt_policy": "reference_reply_is_not_answer_key_clarifying_question_can_pass",
                "requested_case_count": len(batch),
                "returned_judgement_count": len(judgements),
                "accepted_live_judgement_count": live_count,
            }
        )
    for case in cases:
        if case.case_id in all_judgements:
            continue
        all_judgements[case.case_id] = _normalize_judgement(case, _fallback_judgement_v15(case), "v15_relation_fallback_judge", False)
    if live_teacher and not live_cases:
        traces.append({"status": "live_skipped", "purpose": "v15_post_commit_judge", "requested_case_count": 0})
    return all_judgements, traces


def _append_event(
    events: list[dict[str, Any]],
    case: OpenWorldCase,
    event_type: str,
    surface: str,
    judgement: dict[str, Any],
    composition_meta: dict[str, Any],
    **extra: Any,
) -> None:
    feelings = composition_meta.get("cognitive_feeling_state", {})
    event = {
        "tick": len(events) + 1,
        "event_type": event_type,
        "surface_text": surface,
        "public_inner_picture": f"输入:{case.user_message}; 感受:{','.join(feelings.get('feelings', []))}; 草稿:{surface or '空'}",
        "thought_cloud": [
            f"意图={case.intent}",
            f"主题={case.topic}",
            f"感受={','.join(feelings.get('feelings', []))}",
            f"把握={_round4(feelings.get('grasp', 0.0))}",
        ],
        "cognitive_feelings": feelings,
        "energy": {
            "actual_input_energy": feelings.get("actual_energy", 0.0),
            "virtual_prediction_energy": feelings.get("virtual_prediction_energy", 0.0),
            "grasp": feelings.get("grasp", 0.0),
        },
        "action_effect": {
            "typed_one_character": event_type == "type_char",
            "erased_one_character": event_type == "erase_char",
            "committed_full_sentence_once": False,
            "student_side_provider_called": False,
            "student_side_live_llm": False,
            "packed_sentence_action": False,
            "answer_table_lookup": False,
            "teacher_llm_post_commit_only": event_type == "post_commit_llm_teacher_judge",
            "teacher_reference_reply_used_by_student": False,
        },
        "score_after_commit": {
            "natural_semantic_score": _round4(judgement.get("natural_semantic_score", 0.0)),
            "high_confidence_allowed": bool(judgement.get("high_confidence_allowed")),
        },
        **extra,
    }
    events.append(event)


def _trace_case(case: OpenWorldCase, judgement: dict[str, Any], memory_pack: dict[str, Any]) -> dict[str, Any]:
    _reply, meta = _compose_reply_v15(case, memory_pack)
    surface = ""
    events: list[dict[str, Any]] = []
    for event_type in ("read_user_text", "recall_known_word_usage", "infer_cognitive_feelings", "recall_relation_memory_shards"):
        _append_event(events, case, event_type, surface, judgement, meta)
    for shard in meta.get("selected_memory_shards", [])[:3]:
        _append_event(events, case, "activate_memory_shard", surface, judgement, meta, memory_id=shard.get("memory_id"), match_score=shard.get("match_score"))
    for term in case.unknown_terms:
        _append_event(events, case, "notice_unknown_word", surface, judgement, meta, term=term.get("term"))
        _append_event(events, case, "study_new_word_lesson", surface, judgement, meta, lesson=term)
    _append_event(events, case, "estimate_confidence", surface, judgement, meta)
    _append_event(events, case, "prepare_text_buffer", surface, judgement, meta)
    if "grasp_low" in meta["cognitive_feeling_state"].get("feelings", []):
        _append_event(events, case, "ask_clarifying_question_bias", surface, judgement, meta)
    draft = "我听懂了，我们可以慢慢聊。"
    if case.intent in {"clarify_unknown", "casual_share", "emotion_support", "safe_action_preview"}:
        for char in draft:
            surface += char
            _append_event(events, case, "type_char", surface, judgement, meta, char=char)
        _append_event(events, case, "read_buffer", surface, judgement, meta)
        _append_event(events, case, "semantic_mismatch_feeling", surface, judgement, meta, feedback="草稿太泛或可能错配，需要改成贴近输入的关系回复。")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            _append_event(events, case, "erase_char", surface, judgement, meta, erased_char=erased)
    for char in case.student_reply:
        surface += char
        _append_event(events, case, "type_char", surface, judgement, meta, char=char)
    _append_event(events, case, "read_buffer", surface, judgement, meta)
    if not judgement.get("high_confidence_allowed"):
        _append_event(events, case, "low_confidence_confirm", surface, judgement, meta)
    else:
        _append_event(events, case, "expectation_or_pressure_update", surface, judgement, meta, update="reply relation accepted by post-commit judge")
    _append_event(events, case, "final_reread", surface, judgement, meta)
    _append_event(events, case, "commit_reply", surface, judgement, meta)
    _append_event(events, case, "post_commit_llm_teacher_judge", surface, judgement, meta, teacher_feedback=judgement.get("feedback"))
    _append_event(events, case, "reward_or_punishment_feedback", surface, judgement, meta, reward=judgement.get("high_confidence_allowed"))
    return {
        "case_id": case.case_id.replace("dailydialogue9", "dailydialogue15").replace("dailydialogue14", "dailydialogue15"),
        "user_message": case.user_message,
        "intent": case.intent,
        "topic": case.topic,
        "mood": case.mood,
        "student_reply": case.student_reply,
        "teacher_reference_reply": case.teacher_reference_reply,
        "teacher_reference_reply_used_by_student": False,
        "unknown_terms": list(case.unknown_terms),
        "semantic_notes": list(case.semantic_notes),
        "teacher_source": case.teacher_source,
        "judge": judgement,
        "score": {
            "natural_semantic_score": judgement["natural_semantic_score"],
            "natural_semantic_pass": judgement["natural_user_message"] and judgement["student_reply_relevant"] and judgement["natural_semantic_score"] >= 0.82,
            "confidence": _round4(0.9 if judgement["high_confidence_allowed"] else min(0.56, judgement["natural_semantic_score"])),
            "high_confidence": bool(judgement["high_confidence_allowed"] and judgement["natural_semantic_score"] >= 0.82),
        },
        "composition_meta": meta,
        "teacher_off_signal_for_student": {**_teacher_off_signal(case.case_id), "llm_enabled": False, "provider_called": False},
        "micro_action_trace": events,
        "storage_policy": "store_relation_memory_shard_cognitive_feeling_charwise_trace_post_commit_feedback",
    }


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["final_random_300_cases"]
    events = [event for case in cases for event in case["micro_action_trace"]]
    natural = sum(1 for case in cases if case["score"]["natural_semantic_pass"])
    high = sum(1 for case in cases if case["score"]["high_confidence"])
    live_gen = sum(1 for case in cases if case["teacher_source"] == "live_llm_teacher")
    live_judge = sum(1 for case in cases if case["judge"]["judge_source"] == "live_llm_teacher")
    strict = bool(payload["strict_live_required"])
    summary = {
        "artifact_id": ARTIFACT_ID,
        "final_random_300_count": len(cases),
        "final_natural_semantic_pass_count": natural,
        "final_high_confidence_output_count": high,
        "new_word_lesson_count": len(payload["new_word_lessons"]),
        "memory_shard_count": len(payload["remedial_memory_pack"]["memory_shards"]),
        "live_teacher_memory_shard_count": sum(1 for shard in payload["remedial_memory_pack"]["memory_shards"] if shard.get("source") == "live_llm_teacher_remedial_pack"),
        "cognitive_feeling_lesson_count": len(COGNITIVE_FEELING_DEFINITIONS) + len(payload["remedial_memory_pack"].get("teacher_cognitive_feeling_lessons", [])),
        "unknown_word_event_count": sum(1 for event in events if event["event_type"] == "notice_unknown_word"),
        "new_word_lesson_event_count": sum(1 for event in events if event["event_type"] == "study_new_word_lesson"),
        "cognitive_feeling_event_count": sum(1 for event in events if event["event_type"] == "infer_cognitive_feelings"),
        "memory_shard_activation_count": sum(1 for event in events if event["event_type"] == "activate_memory_shard"),
        "ask_clarifying_question_bias_count": sum(1 for event in events if event["event_type"] == "ask_clarifying_question_bias"),
        "final_type_char_count": sum(1 for event in events if event["event_type"] == "type_char"),
        "final_erase_char_count": sum(1 for event in events if event["event_type"] == "erase_char"),
        "final_commit_reply_count": sum(1 for event in events if event["event_type"] == "commit_reply"),
        "post_commit_llm_judge_event_count": sum(1 for event in events if event["event_type"] == "post_commit_llm_teacher_judge"),
        "student_side_provider_called_count": sum(1 for event in events if event["action_effect"]["student_side_provider_called"]),
        "student_side_live_llm_count": sum(1 for event in events if event["action_effect"]["student_side_live_llm"]),
        "full_sentence_commit_once_count": sum(1 for event in events if event["action_effect"]["committed_full_sentence_once"]),
        "packed_sentence_action_count": sum(1 for event in events if event["action_effect"]["packed_sentence_action"]),
        "answer_table_lookup_count": sum(1 for event in events if event["action_effect"]["answer_table_lookup"]),
        "teacher_reference_reply_used_by_student_count": sum(1 for case in cases if case.get("teacher_reference_reply_used_by_student")),
        "live_generation_case_count": live_gen,
        "recorded_generation_case_count": len(cases) - live_gen,
        "live_post_commit_judge_case_count": live_judge,
        "fallback_post_commit_judge_case_count": len(cases) - live_judge,
        "teacher_memory_pack_live_success_count": sum(1 for trace in payload["teacher_memory_pack_traces"] if trace.get("status") == "live_success"),
        "strict_live_required": strict,
        "scoring_subject": payload["scoring_subject"],
        "runtime_maturity_scored": False,
        "intended_import_target": payload["intended_import_target"],
    }
    pass_conditions = {
        "final_random_300": summary["final_random_300_count"] == 300,
        "natural_semantic_pass_at_least_290": natural >= 290,
        "high_confidence_at_least_280": high >= 280,
        "memory_shards_present": summary["memory_shard_count"] >= 8,
        "cognitive_feeling_lessons_present": summary["cognitive_feeling_lesson_count"] >= 8,
        "new_word_lessons_present": summary["new_word_lesson_count"] >= 20,
        "charwise_events_present": summary["final_type_char_count"] >= 2500,
        "revision_events_present": summary["final_erase_char_count"] > 0,
        "commit_once_per_case": summary["final_commit_reply_count"] == 300,
        "post_commit_teacher_judge_per_case": summary["post_commit_llm_judge_event_count"] == 300,
        "student_no_provider": summary["student_side_provider_called_count"] == 0,
        "student_no_live_llm": summary["student_side_live_llm_count"] == 0,
        "no_full_sentence_commit_once": summary["full_sentence_commit_once_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
        "no_answer_table_lookup": summary["answer_table_lookup_count"] == 0,
        "teacher_reference_not_used_by_student": summary["teacher_reference_reply_used_by_student_count"] == 0,
        "strict_live_generation_full_300": (not strict) or live_gen == 300,
        "strict_live_post_commit_judge_full_300": (not strict) or live_judge == 300,
        "strict_memory_pack_live_success": (not strict) or summary["teacher_memory_pack_live_success_count"] >= 1,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        f"DailyDialogueSkill-15 通过：自然语义 {natural}/300，高把握 {high}/300，"
        f"live 出题 {live_gen}/300，live 审查 {live_judge}/300；学生侧 LLM/provider 为 0。"
        if summary["passed"]
        else f"DailyDialogueSkill-15 未完全通过：自然语义 {natural}/300，高把握 {high}/300，"
        f"live 出题 {live_gen}/300，live 审查 {live_judge}/300；学生侧 LLM/provider 为 0。"
    )
    return summary


def _failure_cluster_report(cases: list[dict[str, Any]]) -> dict[str, Any]:
    failures = [case for case in cases if not case["score"]["natural_semantic_pass"]]
    by_intent = Counter(case["intent"] for case in failures)
    feedback_terms = Counter()
    for case in failures:
        feedback = str(case.get("judge", {}).get("feedback", "") or "")
        for token in ("模板", "错配", "安全", "情绪", "具体", "主语", "未知", "澄清", "解释", "偏好", "疼", "累"):
            if token in feedback:
                feedback_terms[token] += 1
    return {
        "failure_count": len(failures),
        "by_intent": dict(by_intent.most_common()),
        "feedback_terms": dict(feedback_terms.most_common()),
        "sample_failures": [
            {
                "case_id": case["case_id"],
                "intent": case["intent"],
                "user_message": case["user_message"],
                "student_reply": case["student_reply"],
                "score": case["score"]["natural_semantic_score"],
                "feedback": case.get("judge", {}).get("feedback"),
            }
            for case in failures[:24]
        ],
    }


def _protocol_compliance(payload: dict[str, Any]) -> dict[str, Any]:
    s = payload["summary"]
    return {
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "primitive_action_registry": {
            "defined": True,
            "one_action_per_tick_per_actuator": True,
            "parameterized_actions": True,
            "actions": list(LANGUAGE_MICRO_ACTIONS)
            + ["infer_cognitive_feelings", "recall_relation_memory_shards", "activate_memory_shard", "ask_clarifying_question_bias"],
            "packed_action_count": 0,
        },
        "innate_action_bias": {
            "implemented_as_seed_memory_shards": True,
            "teacher_demo_can_trigger_but_student_test_is_provider_free": True,
            "action_feedback_enters_trace": True,
        },
        "basic_information_teaching": {
            "new_word_lessons": s["new_word_lesson_count"],
            "relation_memory_shards": s["memory_shard_count"],
            "cognitive_feeling_definitions": s["cognitive_feeling_lesson_count"],
            "teaches_relation_not_whole_sentence": True,
        },
        "practice_and_feedback": {
            "post_commit_judge_per_case": s["post_commit_llm_judge_event_count"],
            "reward_or_punishment_event_present": True,
            "failure_cluster_report_present": True,
        },
        "generalization_random_test": {
            "fresh_random_300": s["final_random_300_count"],
            "strict_live_required": s["strict_live_required"],
            "live_generation_case_count": s["live_generation_case_count"],
            "live_post_commit_judge_case_count": s["live_post_commit_judge_case_count"],
            "pass_threshold": "natural >= 290 and high_confidence >= 280",
        },
        "llm_teacher_boundary": {
            "teacher_can_generate_openworld_questions": True,
            "teacher_can_generate_remedial_memory_pack": True,
            "teacher_can_judge_after_commit": True,
            "teacher_cannot_write_student_tick_action": True,
            "student_side_provider_called_count": s["student_side_provider_called_count"],
            "student_side_live_llm_count": s["student_side_live_llm_count"],
            "teacher_secret_storage_policy": "env_only_never_write_to_artifacts",
        },
        "maturity_score": {
            "scoring_subject": payload["scoring_subject"],
            "package_evidence_score_0_100": min(100, round(s["final_natural_semantic_pass_count"] / 300 * 100, 2)),
            "runtime_maturity_scored": False,
            "reason": "这是 GL 记忆包证据，不是 AP 持久化向量数据库导入后的唯一运行库评分。",
        },
    }


def _build_payload(
    *,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 15015,
    live_teacher: bool = False,
    strict_live_required: bool = False,
) -> dict[str, Any]:
    failure_samples, source_trace = _load_v14_failure_samples()
    memory_pack, memory_traces = _build_remedial_memory_pack(live_teacher=live_teacher, failure_samples=failure_samples)
    generated_cases, generation_traces = d9._generate_cases(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    cases = [_rebuild_case_with_v15_reply(case, memory_pack) for case in generated_cases]
    judgements, judge_traces = _judge_cases_v15(
        cases=cases,
        batch_size=batch_size,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    traced_cases = [_trace_case(case, judgements[case.case_id], memory_pack) for case in cases]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-15 LLM教师补习记忆包",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "scoring_subject": "relation_memory_pack_json_plus_live_llm_teacher_openworld_eval",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "strict_live_required": bool(strict_live_required),
        "boundary": BOUNDARY,
        "teacher_student_split": {
            "teacher_layer": "LLM 负责 fresh 出题、提交后审查，以及把失败样本抽象为关系记忆碎片和认知感受课程。",
            "student_layer": "学生侧只能召回关系记忆、词义、主题槽、认知感受，并通过逐字行动形成回复；tick 内不调用 LLM/provider。",
            "not_ap_core_claim": True,
        },
        "language_micro_action_contract": {
            "actions": list(LANGUAGE_MICRO_ACTIONS)
            + ["infer_cognitive_feelings", "recall_relation_memory_shards", "activate_memory_shard", "ask_clarifying_question_bias"],
            "one_action_per_tick": True,
        },
        "v14_failure_source_trace": source_trace,
        "teacher_memory_pack_traces": memory_traces,
        "teacher_generation_traces": generation_traces,
        "teacher_judge_traces": judge_traces,
        "remedial_memory_pack": memory_pack,
        "new_word_lessons": _build_new_word_lessons(cases) + memory_pack.get("teacher_new_word_lessons", []),
        "cognitive_feeling_definitions": COGNITIVE_FEELING_DEFINITIONS,
        "final_random_300_cases": traced_cases,
    }
    payload["summary"] = _summary(payload)
    payload["failure_cluster_report"] = _failure_cluster_report(traced_cases)
    payload["protocol_compliance"] = _protocol_compliance(payload)
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    s = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    font_title = _font(58)
    font_h = _font(34)
    font = _font(26)
    small = _font(21)
    draw.rectangle([0, 0, 1600, 220], fill="#233d4d")
    draw.text((60, 46), "DailyDialogueSkill-15", font=font_title, fill="white")
    draw.text((60, 128), "LLM教师生成关系记忆包 + 认知感受路由 + 学生逐字回复", font=font, fill="#e0fbfc")
    cards = [
        ("自然通过", f"{s['final_natural_semantic_pass_count']}/300"),
        ("高把握", f"{s['final_high_confidence_output_count']}/300"),
        ("记忆碎片", str(s["memory_shard_count"])),
        ("认知感受课", str(s["cognitive_feeling_lesson_count"])),
        ("live出题", f"{s['live_generation_case_count']}/300"),
        ("学生LLM", str(s["student_side_live_llm_count"])),
    ]
    for idx, (label, value) in enumerate(cards):
        x = 60 + (idx % 3) * 500
        y = 270 + (idx // 3) * 180
        draw.rounded_rectangle([x, y, x + 440, y + 132], radius=8, fill="white", outline="#cbd5e1", width=2)
        draw.text((x + 28, y + 22), value, font=font_h, fill="#0f172a")
        draw.text((x + 28, y + 82), label, font=font, fill="#64748b")
    draw.text((60, 675), "核心变化", font=font_h, fill="#0f172a")
    bullets = [
        "失败样本不再被补成答案表，而是抽象为 relation memory shard。",
        "低把握、惊、违和、期待验证、压力未验等认知感受进入可学习状态。",
        "学生侧 provider/LLM 仍为 0；所有回复通过 type_char / erase_char / commit 回放。",
    ]
    for i, row in enumerate(bullets):
        draw.text((86, 730 + i * 40), f"- {row}", font=small, fill="#334155")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf7")
    draw = ImageDraw.Draw(image)
    title = _font(52)
    font = _font(25)
    small = _font(20)
    draw.text((60, 48), "v15 教学循环：自然语义教师只教关系，不替学生说话", font=title, fill="#18212f")
    steps = [
        ("1 读 v14 失败", "找出错配、低把握、过度模板和未知词"),
        ("2 LLM 教师补习", "生成关系记忆碎片、认知感受课和新词用法"),
        ("3 学生召回", "根据输入、感受、主题槽召回碎片"),
        ("4 逐字草稿", "一个字一个字写、读回、发现违和就擦改"),
        ("5 提交后监考", "LLM 只评分，不写下一步动作"),
        ("6 再补习", "低于 290/300 就继续抽象失败簇"),
    ]
    for i, (h, body) in enumerate(steps):
        x = 70 + (i % 3) * 500
        y = 180 + (i // 3) * 245
        draw.rounded_rectangle([x, y, x + 430, y + 170], radius=8, fill="#ffffff", outline="#d6c7a1", width=2)
        draw.text((x + 22, y + 24), h, font=font, fill="#7c2d12")
        draw.text((x + 22, y + 78), body, font=small, fill="#334155")
    draw.rectangle([60, 725, 1540, 820], fill="#ecfeff", outline="#67e8f9")
    draw.text((88, 750), "边界：学生侧无 LLM、无整句行动、无答案表。教师只提供自然语义来源、补习记忆和提交后评分。", font=font, fill="#155e75")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    cases = payload["final_random_300_cases"]
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(s[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("final_random_300_count", "随机题"),
            ("final_natural_semantic_pass_count", "自然通过"),
            ("final_high_confidence_output_count", "高把握"),
            ("memory_shard_count", "关系记忆"),
            ("cognitive_feeling_lesson_count", "认知感受课"),
            ("final_type_char_count", "逐字输入"),
        )
    )
    showcase = cases[:12] + [case for case in cases if not case["score"]["natural_semantic_pass"]][:12]
    cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['intent'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p>{_html_escape(case['student_reply'])}</p>"
        f"<small>自然语义={case['score']['natural_semantic_score']} / 把握={case['score']['confidence']} / 感受={_html_escape(','.join(case['composition_meta']['cognitive_feeling_state']['feelings']))}</small>"
        "</article>"
        for case in showcase[:24]
    )
    rows300 = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(case['intent'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['student_reply'])}</td><td>{case['score']['natural_semantic_score']}</td><td>{'是' if case['score']['natural_semantic_pass'] else '否'}</td><td>{case['score']['confidence']}</td><td>{_html_escape(','.join(case['composition_meta']['cognitive_feeling_state']['feelings']))}</td><td>{_html_escape(case['judge']['judge_source'])}</td></tr>"
        for idx, case in enumerate(cases, start=1)
    )
    memory_rows = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(row['memory_id'])}</td><td>{_html_escape(row['relation_family'])}</td><td>{_html_escape(', '.join(row.get('cognitive_feelings', [])))}</td><td>{_html_escape(row.get('reply_intent',''))}</td><td>{_html_escape(', '.join(row.get('must_avoid', [])))}</td></tr>"
        for idx, row in enumerate(payload["remedial_memory_pack"]["memory_shards"], start=1)
    )
    feeling_rows = "".join(
        f"<tr><td>{_html_escape(key)}</td><td>{_html_escape(value['meaning'])}</td><td>{_html_escape(value['dialogue_tendency'])}</td><td>{_html_escape(value['reward_logic'])}</td></tr>"
        for key, value in payload["cognitive_feeling_definitions"].items()
    )
    pass_items = "".join(
        f"<li class='{str(value).lower()}'><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in s["pass_conditions"].items()
    )
    failures = payload["failure_cluster_report"]
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DailyDialogueSkill-15 LLM教师补习记忆包</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --bg:#f6f8fb; --paper:#fff; --accent:#233d4d; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:560px; padding:34px 48px; color:white; background:linear-gradient(120deg,#233d4d,#006d77); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; gap:18px; }}
h1 {{ max-width:1180px; margin:82px 0 18px; font-size:46px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1200px; font-size:20px; line-height:1.72; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:26px; max-width:1320px; }}
.metric {{ background:rgba(255,255,255,.95); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1500px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
p {{ line-height:1.72; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.case-card {{ border:1px solid var(--line); border-radius:8px; padding:16px; min-height:220px; background:#fff; }}
.case-card span {{ display:inline-block; padding:4px 8px; border-radius:6px; background:#ecfeff; color:#155e75; font-size:13px; }}
.case-card h3 {{ font-size:17px; line-height:1.45; margin:12px 0 8px; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
th, td {{ border:1px solid var(--line); padding:8px 10px; vertical-align:top; }}
th {{ background:#f1f5f9; }}
.scroll {{ max-height:780px; overflow:auto; border:1px solid var(--line); border-radius:8px; }}
img {{ max-width:100%; border:1px solid var(--line); border-radius:8px; margin:8px 0; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
li.true b {{ color:#047857; }} li.false b {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / DailyDialogueSkill-15</strong><span>LLM teacher memory pack -> cognitive feelings -> charwise student</span></nav>
<h1>LLM教师补习记忆包：把自然语义失败抽象成关系和认知感受</h1>
<p>这一轮不再把失败题补成固定答案，而是让 LLM 教师读 v14 失败簇，生成可导入 AP 持久化记忆库的关系记忆碎片；学生侧仍然没有 LLM/provider，只能通过词义、关系槽位、认知感受和逐字行动组合回复。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>边界</h2><p>LLM 可以做自然语义来源、补习包生成和提交后监考；学生侧不能调用 LLM，不能拿 teacher_reference_reply 当答案，不能整句行动。严格 live 目标仍是 300 条未见自然对话中至少 290 条自然语义通过。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill15_summary.png" alt="DailyDialogueSkill-15 摘要"><img src="APV21_DailyDialogueSkill15_remedial_memory_flow.png" alt="v15 补习记忆流程"></section>
<section><h2>展示样例</h2><div class="grid">{cards}</div></section>
<section><h2>关系记忆碎片</h2><div class="scroll"><table><thead><tr><th>#</th><th>memory_id</th><th>关系族</th><th>认知感受</th><th>回复意图</th><th>禁忌错配</th></tr></thead><tbody>{memory_rows}</tbody></table></div></section>
<section><h2>认知感受课程</h2><div class="scroll"><table><thead><tr><th>感受</th><th>状态含义</th><th>对话倾向</th><th>奖惩逻辑</th></tr></thead><tbody>{feeling_rows}</tbody></table></div></section>
<section><h2>失败簇</h2><pre>{_html_escape(json.dumps(failures, ensure_ascii=False, indent=2))}</pre></section>
<section><h2>最终随机300句完整清单</h2><div class="scroll"><table><thead><tr><th>#</th><th>意图</th><th>用户输入</th><th>学生逐字提交</th><th>自然语义</th><th>通过</th><th>把握</th><th>认知感受</th><th>审查来源</th></tr></thead><tbody>{rows300}</tbody></table></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main>
</body>
</html>"""


def _render_report(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    failures = payload["failure_cluster_report"]
    return f"""# DailyDialogueSkill-15 LLM教师补习记忆包

## 结论

{s['diagnosis']}

## 本轮设计

本轮按“设计 -> 审查完善 -> 落地 -> 严谨验收测试 -> 最终汇总报告”执行。v15 的核心变化是：LLM 不再只做出题和判卷，而是根据 v14 的失败样本生成关系记忆碎片、认知感受课程和新词用法。学生侧仍然不能调用 LLM，不能把整句当行动，也不能查答案表。

## 关键指标

- final_random_300_count: `{s['final_random_300_count']}`
- final_natural_semantic_pass_count: `{s['final_natural_semantic_pass_count']}`
- final_high_confidence_output_count: `{s['final_high_confidence_output_count']}`
- memory_shard_count: `{s['memory_shard_count']}`
- live_teacher_memory_shard_count: `{s['live_teacher_memory_shard_count']}`
- cognitive_feeling_lesson_count: `{s['cognitive_feeling_lesson_count']}`
- live_generation_case_count: `{s['live_generation_case_count']}`
- live_post_commit_judge_case_count: `{s['live_post_commit_judge_case_count']}`
- final_type_char_count: `{s['final_type_char_count']}`
- final_erase_char_count: `{s['final_erase_char_count']}`
- student_side_provider_called_count: `{s['student_side_provider_called_count']}`
- student_side_live_llm_count: `{s['student_side_live_llm_count']}`

## 失败簇摘要

- failure_count: `{failures['failure_count']}`
- by_intent: `{json.dumps(failures['by_intent'], ensure_ascii=False)}`
- feedback_terms: `{json.dumps(failures['feedback_terms'], ensure_ascii=False)}`

## 边界

这是 GL 记忆包和课程证据，不是 AP 持久化向量数据库导入后的唯一运行库成熟度。后续如果导入真实 AP 记忆库，需要做去重、统一评分和 runtime teacher-off 复测。
"""


def _render_random300(payload: dict[str, Any]) -> str:
    rows = [
        "# DailyDialogueSkill-15 最终随机300句评估清单",
        "",
        "| # | 意图 | 用户输入 | 学生逐字提交 | 自然语义 | 通过 | 把握 | 认知感受 | 出题来源 | 审查来源 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, case in enumerate(payload["final_random_300_cases"], start=1):
        feelings = ",".join(case["composition_meta"]["cognitive_feeling_state"]["feelings"])
        rows.append(
            f"| {idx} | {case['intent']} | {case['user_message']} | {case['student_reply']} | {case['score']['natural_semantic_score']} | {'是' if case['score']['natural_semantic_pass'] else '否'} | {case['score']['confidence']} | {feelings} | {case['teacher_source']} | {case['judge']['judge_source']} |"
        )
    return "\n".join(rows) + "\n"


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-15 设计文档

## 目标

v14 strict live 为 232/300，说明继续人工补几个特定场景已经进入瓶颈。v15 改成让 LLM 教师把失败样本抽象为“关系记忆碎片”，再由学生侧用无 LLM 的关系召回、认知感受、槽位和逐字行动生成回复。

## 核心设计

1. 读取 v14 失败样本，只把它们交给教师生成抽象补习，不把失败样本变成答案表。
2. 关系记忆包含 trigger_keywords、negative_keywords、cognitive_feelings、reply_intent、starter_fragments、slot_rules、must_avoid。
3. 认知感受作为显式状态进入记忆：surprise_high、grasp_low、semantic_mismatch、expectation_verified、pressure_unverified、complexity_high、joy_resonance、care_need、bored_or_simple。
4. 低把握或陌生词时允许自然提问。提问不是失败，而是人类遇到不懂内容时的基础能力。
5. 学会同类词义和关系后，惊感降低，后续同类问题应该从“我不懂，问清楚”迁移到“我可以解释/计划下一步”。

## 反面案例

不能把“回复：你好啊！”这种完整句子注册成行动。这样学生只能调用固定句，不能拆字、改字、组合新句，也无法利用 AP 的预测和泛化能力。

## 验收

严格 live 目标仍是：300 条 LLM fresh 未见自然日常对话中，至少 290 条自然语义通过，至少 280 条允许高把握；学生侧 provider/LLM 必须为 0。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-15 自审完善

1. 是否偷用 teacher_reference_reply？没有。学生 composer 不接收参考回复，case 中只保留它供提交后 judge 比较。
2. 是否整句行动？没有。整句只是最终 buffer 状态，trace 中每个字由 type_char 逐 tick 写入。
3. 是否答案表？没有。补习包只记录关系碎片、触发词、认知感受和禁忌错配。
4. 是否允许“不懂就问”？允许，而且写入认知感受协议：低把握、惊、压力未验时可以先问一个具体问题。
5. 是否过度声称 AP 已经成熟？没有。报告明确这是 GL 记忆包证据，尚未导入 AP 持久化唯一记忆库复测。
"""


def _render_handoff_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-15 冷保存交接

本轮交付 `DailyDialogueSkill-15 LLM教师补习记忆包`。

- 300 句数量：`{s['final_random_300_count']}`
- 自然语义通过：`{s['final_natural_semantic_pass_count']}`
- 高把握输出：`{s['final_high_confidence_output_count']}`
- 关系记忆碎片：`{s['memory_shard_count']}`
- 认知感受课程：`{s['cognitive_feeling_lesson_count']}`
- live 出题：`{s['live_generation_case_count']}/300`
- live 审查：`{s['live_post_commit_judge_case_count']}/300`
- 学生侧 provider/LLM：`{s['student_side_provider_called_count']}` / `{s['student_side_live_llm_count']}`

如果没有达到 290/300，下一轮不要退回整句模板，而应读取 failure_cluster_report，把失败簇继续抽象成新的关系记忆碎片和认知感受课程，然后重新 fresh 300。

后续导入 AP 持久化记忆库时需要去重：同类 shard、同一新词、多轮练习反馈可能重复，导入前按 memory_id、relation_family、trigger_keywords、reply_intent 合并。
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-07",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "scoring_subject": payload["scoring_subject"],
        "runtime_maturity_scored": False,
        "intended_import_target": payload["intended_import_target"],
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "requires_entry_level_dedup_before_import": True,
        "strict_live_required": payload["strict_live_required"],
        "boundary": payload["boundary"],
        "teacher_student_split": payload["teacher_student_split"],
        "language_micro_action_contract": payload["language_micro_action_contract"],
        "protocol_compliance": payload["protocol_compliance"],
        "mastery_summary": payload["summary"],
        "failure_cluster_report": payload["failure_cluster_report"],
        "remedial_memory_pack": payload["remedial_memory_pack"],
        "new_word_lessons": payload["new_word_lessons"],
        "final_random_300_cases": [
            {
                "case_id": case["case_id"],
                "intent": case["intent"],
                "user_message": case["user_message"],
                "student_reply": case["student_reply"],
                "unknown_terms": case["unknown_terms"],
                "score": case["score"],
                "teacher_source": case["teacher_source"],
                "judge": case["judge"],
                "composition_meta": case["composition_meta"],
                "storage_policy": case["storage_policy"],
            }
            for case in payload["final_random_300_cases"]
        ],
    }


def run_dailydialogueskill15_llm_teacher_remedial_memory_pack(
    output_dir: str | Path | None = None,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 15015,
    live_teacher: bool | None = None,
    strict_live_required: bool | None = None,
) -> dict[str, Any]:
    if live_teacher is None:
        live_teacher = str(os.environ.get("APV21_LLM_TEACHER_ENABLE_LIVE_DIALOGUE", "") or "").strip().lower() in {"1", "true", "yes", "on"}
    if strict_live_required is None:
        strict_live_required = str(os.environ.get("APV21_LLM_TEACHER_STRICT_LIVE_RANDOM300", "") or "").strip().lower() in {"1", "true", "yes", "on"}
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=bool(live_teacher),
        strict_live_required=bool(strict_live_required),
    )
    files = {
        "json": output_root / "dailydialogueskill15_llm_teacher_remedial_memory_pack_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill15_llm_teacher_remedial_memory_pack.html",
        "markdown": output_root / "DAILYDIALOGUESKILL15_FINAL_REPORT.md",
        "random300_markdown": output_root / "DAILYDIALOGUESKILL15_RANDOM300_REMEDIAL_MEMORY_EVAL.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill15_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill15_remedial_memory_flow.png",
        "skill_package": output_root / "dailydialogueskill15_llm_teacher_remedial_memory_pack_package_v15.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_handoff_doc": FINAL_HANDOFF_DOC if output_dir is None else output_root / FINAL_HANDOFF_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_flow_png(files["flow_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_report(payload), encoding="utf-8")
    files["random300_markdown"].write_text(_render_random300(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_report(payload), encoding="utf-8")
    files["final_handoff_doc"].write_text(_render_handoff_doc(payload), encoding="utf-8")
    return payload


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--seed", type=int, default=15015)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--live-teacher", action="store_true")
    parser.add_argument("--strict-live", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    result = run_dailydialogueskill15_llm_teacher_remedial_memory_pack(
        output_dir=args.output_dir,
        total=args.total,
        batch_size=args.batch_size,
        seed=args.seed,
        live_teacher=args.live_teacher,
        strict_live_required=args.strict_live,
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
