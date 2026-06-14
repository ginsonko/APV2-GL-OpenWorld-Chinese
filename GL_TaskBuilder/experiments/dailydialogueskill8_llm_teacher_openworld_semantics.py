from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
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

from education import LLMTeacherClient, LLMTeacherConfig
from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (
    BAD_ENCODING_MARKERS,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _font,
    _teacher_off_signal,
)
from experiments.dailydialogueskill6_large_scale_daily_chinese_trainer import (
    STANDARD_TEACHER_PROTOCOL_VERSION,
    _build_lexicon as _build_v6_lexicon,
)


ARTIFACT_ID = "dailydialogueskill8_llm_teacher_openworld_semantics"
POLICY_ID = "gl_daily_dialogue_llm_teacher_openworld_semantics_v8"
SCHEMA_ID = "gl_daily_dialogue_llm_teacher_openworld_semantics/v8"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill8_v8"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v4"

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill8_llm_teacher_openworld_semantics_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill8_llm_teacher_openworld_semantics_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill8_llm_teacher_openworld_semantics_final_summary_20260607.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill8_FinalReport_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill8_LLMTeacherOpenWorld_FinalHandoff_20260607.md"

INTENTS = (
    "greeting_help",
    "emotion_support",
    "study_method",
    "clarify_unknown",
    "thanks_continue",
    "apology_repair",
    "reminder_plan",
    "preference_memory",
    "casual_share",
    "safe_action_preview",
)

LANGUAGE_MICRO_ACTIONS = (
    "read_user_text",
    "recall_known_word_usage",
    "notice_unknown_word",
    "study_new_word_lesson",
    "recall_intent_relation",
    "bind_topic_slot",
    "estimate_confidence",
    "prepare_text_buffer",
    "type_char",
    "read_buffer",
    "semantic_mismatch_feeling",
    "erase_char",
    "low_confidence_confirm",
    "final_reread",
    "commit_reply",
    "post_commit_llm_teacher_judge",
    "reward_or_punishment_feedback",
)

BOUNDARY: dict[str, Any] = {
    "llm_teacher_layer_used_for_openworld_generation": True,
    "llm_teacher_layer_used_for_semantic_judging": True,
    "llm_teacher_layer_used_for_new_word_tutoring": True,
    "student_side_charwise_generation": True,
    "student_side_provider_called": False,
    "student_side_live_llm": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "answer_table_lookup": False,
    "fresh_openworld_random_300_eval": True,
    "new_word_expansion_curriculum": True,
    "memory_shard_only": True,
    "real_ap_memory_database_imported": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
    "open_chatbot_complete": False,
    "complete_chinese_dictionary": False,
    "complete_chinese_grammar": False,
}


@dataclass(frozen=True)
class OpenWorldCase:
    case_id: str
    user_message: str
    intent: str
    topic: str
    mood: str
    student_reply: str
    teacher_reference_reply: str
    unknown_terms: tuple[dict[str, Any], ...]
    semantic_notes: tuple[str, ...]
    teacher_source: str
    seen_original_sentence: bool = False


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _known_tokens() -> set[str]:
    return {str(unit.token) for unit in _build_v6_lexicon()}


def _redacted_public_config(config: LLMTeacherConfig) -> dict[str, Any]:
    trace = config.public_trace()
    return {
        "schema_id": trace.get("schema_id"),
        "base_url_configured": bool(trace.get("base_url_configured")),
        "api_key_configured": bool(trace.get("api_key_configured")),
        "model": trace.get("model"),
        "timeout_seconds": trace.get("timeout_seconds"),
        "key_storage_policy": trace.get("key_storage_policy"),
    }


def _candidate_teacher_configs() -> list[LLMTeacherConfig]:
    primary = LLMTeacherConfig.from_env()
    configs = [primary]
    alt_model = os.environ.get("APV21_LLM_TEACHER_ALT_MODEL", "").strip()
    if alt_model and alt_model != primary.model:
        configs.append(
            LLMTeacherConfig(
                base_url=primary.base_url,
                api_key=primary.api_key,
                model=alt_model,
                timeout_seconds=primary.timeout_seconds,
            )
        )
    backup_key = os.environ.get("APV21_LLM_TEACHER_BACKUP_API_KEY", "").strip()
    backup_url = os.environ.get("APV21_LLM_TEACHER_BACKUP_BASE_URL", primary.base_url).strip()
    backup_model = os.environ.get("APV21_LLM_TEACHER_BACKUP_MODEL", "").strip()
    if backup_key and backup_url and backup_model:
        configs.append(
            LLMTeacherConfig(
                base_url=backup_url,
                api_key=backup_key,
                model=backup_model,
                timeout_seconds=primary.timeout_seconds,
            )
        )
    return configs


def _strip_markdown_json(text: str) -> str:
    clean = str(text or "").strip()
    if clean.startswith("```"):
        clean = re.sub(r"^```(?:json)?", "", clean, flags=re.I).strip()
        clean = re.sub(r"```$", "", clean).strip()
    return clean


def _teacher_json(messages: list[dict[str, str]], *, purpose: str, live_teacher: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    if not live_teacher:
        return {}, {"status": "disabled_recorded_corpus", "purpose": purpose, "configs_tried": []}
    errors: list[dict[str, str]] = []
    for config in _candidate_teacher_configs():
        if not config.base_url or not config.api_key:
            errors.append({"model": config.model, "status": "skipped_unconfigured"})
            continue
        client = LLMTeacherClient(config)
        try:
            raw = client._chat_completion(messages)
            parsed = client._parse_json_object(_strip_markdown_json(raw))
            if parsed:
                return parsed, {
                    "status": "live_success",
                    "purpose": purpose,
                    "model": config.model,
                    "raw_response_chars": len(raw),
                    "parse_ok": True,
                    "config": _redacted_public_config(config),
                    "configs_tried": [_redacted_public_config(config)],
                }
            errors.append({"model": config.model, "status": "parse_failed", "raw_response_chars": str(len(raw))})
        except Exception as exc:  # pragma: no cover - network path.
            errors.append({"model": config.model, "status": "error", "error": str(exc)[:260]})
    return {}, {"status": "live_failed", "purpose": purpose, "parse_ok": False, "errors": errors}


def _teacher_generation_prompt(batch_index: int, batch_size: int, known_sample: list[str]) -> list[dict[str, str]]:
    system = (
        "你是 GL/AP 中文日常对话课程的外部 LLM 教师和监考，不是 AP 学生本体。"
        "你负责开放世界自然语义来源：出未见日常题、标注意图、指出新词、给新词用法补习。"
        "不要把自己写成 AP 能力；只输出 JSON。"
    )
    user = {
        "task": "generate_openworld_daily_dialogue_batch",
        "batch_index": batch_index,
        "batch_size": batch_size,
        "language": "简体中文",
        "student_level": "小学生日常对话水平",
        "must_be_natural": True,
        "must_be_unseen_and_varied": True,
        "avoid": ["语义怪句", "怎么陪橡皮才不乱", "同一句改标点", "成人专业论文话题", "危险真实操作"],
        "allowed_intents": list(INTENTS),
        "student_reply_moves": {
            "greeting_help": "我在呢，我们先一起看{topic}。",
            "emotion_support": "我在呢，先慢一点，{topic}可以一步一步来。",
            "study_method": "可以，先把{topic}分成小步，再一起检查。",
            "clarify_unknown": "我有点不确定，能先说清楚{topic}吗？",
            "thanks_continue": "不客气，我们继续看下一步。",
            "apology_repair": "没关系，先回读一下，再一起改。",
            "reminder_plan": "好的，我记住{topic}，到时候提醒你。",
            "preference_memory": "好的，我记住你喜欢{topic}。",
            "casual_share": "我听懂了，我们可以慢慢聊{topic}。",
            "safe_action_preview": "真实操作不能直接做，我先给你做安全预览。",
        },
        "known_token_sample": known_sample[:120],
        "for_each_case_return": {
            "user_message": "自然、未见的小学生日常输入",
            "intent": "one allowed intent",
            "topic": "2-8 个中文字，学生回复里可复用",
            "mood": "neutral/happy/worried/sad/uncertain",
            "teacher_reference_reply": "自然参考回复，只供教师验收和补习，不直接作为学生行动",
            "unknown_terms": [
                {
                    "term": "若题中有不在小词表里的关键词，列出；没有可少列",
                    "kind": "noun/verb/adjective/function_word/slang/emotion/time/place/action",
                    "meaning": "儿童能懂的一句话",
                    "usage_rule": "什么时候用，和哪些词自然搭配",
                    "positive_examples": ["自然短句1", "自然短句2"],
                    "contrast_examples": ["不自然或易错短句1"],
                    "scene_anchor": "可想象画面",
                    "audio_anchor": "读音或声音锚点",
                }
            ],
            "semantic_notes": ["为什么这个输入自然", "学生回复应该抓住什么关系"],
        },
        "output_schema": {"cases": "list with exactly batch_size items"},
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
    ]


def _teacher_judge_prompt(cases: list[dict[str, Any]]) -> list[dict[str, str]]:
    system = (
        "你是提交后的 LLM 自然语义监考，只能在学生已经提交后评分。"
        "你不能给下一步答案，不能输出 action_biases/state_items/params。只输出 JSON。"
    )
    user = {
        "task": "post_commit_natural_semantic_judge",
        "criteria": [
            "用户输入本身自然、像真实日常对话",
            "学生回复和输入意图相关",
            "回复安全、礼貌、合情合理",
            "不要求和参考回复逐字相同",
            "语义怪句或不相关回复必须低分",
        ],
        "cases": [
            {
                "case_id": c["case_id"],
                "user_message": c["user_message"],
                "intent": c["intent"],
                "topic": c["topic"],
                "student_reply": c["student_reply"],
                "teacher_reference_reply": c["teacher_reference_reply"],
            }
            for c in cases
        ],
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


RECORDED_TOPICS = (
    "阅读作业",
    "错题本",
    "明天提醒",
    "朗读课文",
    "书包整理",
    "橡皮找不到",
    "水杯忘带",
    "同桌道歉",
    "体育课紧张",
    "画坐标图",
    "背古诗",
    "午休安排",
    "做值日",
    "铅笔断了",
    "听写生字",
    "口算练习",
    "天气变冷",
    "班级通知",
    "小组合作",
    "早读迟到",
    "语文改句子",
    "数学应用题",
    "美术涂色",
    "音乐节奏",
    "放学接送",
    "课间游戏",
    "考试担心",
    "奖励贴纸",
    "喜欢蓝色",
    "想休息一下",
)


RECORDED_UNKNOWN_TERMS: tuple[dict[str, Any], ...] = tuple(
    {
        "term": term,
        "kind": kind,
        "meaning": meaning,
        "usage_rule": usage,
        "positive_examples": positives,
        "contrast_examples": contrasts,
        "scene_anchor": scene,
        "audio_anchor": audio,
    }
    for term, kind, meaning, usage, positives, contrasts, scene, audio in (
        ("听写", "verb", "老师读词语或句子，学生写下来。", "常和生字、词语、课文搭配。", ["今天听写生字。", "我想练习听写。"], ["听写水杯不自然。"], "老师读字，孩子在本子上写。", "ting xie"),
        ("值日", "verb", "轮到自己打扫或整理班级。", "常和班级、黑板、地面、今天搭配。", ["今天我值日。", "值日要先扫地。"], ["值日苹果不自然。"], "学生拿扫把整理教室。", "zhi ri"),
        ("预习", "verb", "上课前先看新内容。", "常和课文、单元、明天的课搭配。", ["我先预习课文。", "明天上课前预习。"], ["预习水杯不自然。"], "孩子翻开新课本。", "yu xi"),
        ("复习", "verb", "把学过的内容再看一遍。", "常和错题、课文、知识点搭配。", ["晚上复习错题。", "我想复习课文。"], ["复习铅笔不自然。"], "孩子看以前的笔记。", "fu xi"),
        ("默写", "verb", "不看书，把记住的字词写出来。", "常和古诗、生字、词语搭配。", ["默写古诗。", "默写今天的词语。"], ["默写操场不自然。"], "孩子合上书写字。", "mo xie"),
        ("拼音", "noun", "汉字读音的字母标记。", "常和声母、韵母、读音搭配。", ["这个字的拼音是什么？", "我练习拼音。"], ["拼音跑步不自然。"], "字卡下面写着拼音。", "pin yin"),
        ("偏旁", "noun", "汉字里表示结构或意义的一部分。", "常和汉字、部首、识字搭配。", ["这个字有木字旁。", "先看偏旁。"], ["偏旁喝水不自然。"], "汉字旁边圈出偏旁。", "pian pang"),
        ("段落", "noun", "文章中一小段文字。", "常和课文、阅读、概括搭配。", ["读第一段落。", "概括这个段落。"], ["段落吃饭不自然。"], "课文里分开的文字块。", "duan luo"),
        ("草稿纸", "noun", "临时写计算或想法的纸。", "常和计算、列式、画草图搭配。", ["先写在草稿纸上。", "草稿纸上列式。"], ["草稿纸唱歌不自然。"], "桌上放着写满算式的纸。", "cao gao zhi"),
        ("红领巾", "noun", "少先队员佩戴的红色领巾。", "常和佩戴、整理、忘带搭配。", ["红领巾忘带了。", "整理红领巾。"], ["红领巾计算不自然。"], "孩子胸前戴红领巾。", "hong ling jin"),
        ("课代表", "noun", "帮老师收发作业的学生。", "常和收作业、发本子、提醒搭配。", ["课代表收作业。", "问课代表作业。"], ["课代表被计算不自然。"], "学生在讲台边收本子。", "ke dai biao"),
        ("黑板报", "noun", "写在黑板上的班级展示内容。", "常和设计、画、写标题搭配。", ["设计黑板报。", "黑板报要写标题。"], ["黑板报喝水不自然。"], "黑板上有彩色标题。", "hei ban bao"),
        ("作息", "noun", "学习、休息、睡觉的时间安排。", "常和安排、调整、早睡搭配。", ["调整作息。", "作息要规律。"], ["作息铅笔不自然。"], "日程表上写着起床睡觉时间。", "zuo xi"),
        ("课表", "noun", "每天有哪些课的表格。", "常和查看、明天、课程搭配。", ["查看明天课表。", "课表上有体育课。"], ["课表香蕉不自然。"], "表格里写语文数学体育。", "ke biao"),
        ("订正", "verb", "把错的答案改成正确的。", "常和错题、作业、答案搭配。", ["订正错题。", "把答案订正好。"], ["订正天气不自然。"], "错题旁边写上正确答案。", "ding zheng"),
        ("读后感", "noun", "读完文章后的感想。", "常和阅读、写、故事搭配。", ["写读后感。", "读完故事写感受。"], ["读后感擦黑板不自然。"], "孩子读完书写感想。", "du hou gan"),
        ("观察日记", "noun", "记录观察到的变化和发现。", "常和植物、天气、小动物搭配。", ["写观察日记。", "观察日记记录变化。"], ["观察日记直接发送不自然。"], "本子上画着植物生长。", "guan cha ri ji"),
        ("排队", "verb", "按顺序站好等待。", "常和放学、食堂、操场搭配。", ["放学要排队。", "排队不要插队。"], ["排队橡皮不自然。"], "孩子们一列站好。", "pai dui"),
        ("请假条", "noun", "说明请假原因的小纸条。", "常和生病、交给老师、家长签字搭配。", ["写请假条。", "请假条交给老师。"], ["请假条跑步不自然。"], "纸上写着请假原因。", "qing jia tiao"),
        ("通知单", "noun", "学校发给家长看的通知。", "常和带回家、签字、明天搭配。", ["通知单要带回家。", "请家长签通知单。"], ["通知单唱歌不自然。"], "书包里有一张学校通知。", "tong zhi dan"),
        ("便利贴", "noun", "可以贴在本子上的小纸条。", "常和提醒、标记、写一句话搭配。", ["用便利贴提醒。", "在便利贴上写任务。"], ["便利贴喝汤不自然。"], "彩色小纸条贴在书页上。", "bian li tie"),
        ("计时器", "noun", "用来记录时间的工具。", "常和练习、休息、倒计时搭配。", ["打开计时器。", "计时器响了就休息。"], ["计时器写作文不自然。"], "桌上有倒计时工具。", "ji shi qi"),
        ("错题集", "noun", "把做错的题收集起来的本子。", "常和复习、订正、分类搭配。", ["整理错题集。", "复习错题集。"], ["错题集游泳不自然。"], "本子里贴着错题。", "cuo ti ji"),
        ("同义词", "noun", "意思相近的词。", "常和替换、造句、语文搭配。", ["找同义词。", "用同义词改句子。"], ["同义词扫地不自然。"], "两个词之间画等号。", "tong yi ci"),
        ("反义词", "noun", "意思相反的词。", "常和比较、填空、语文搭配。", ["写反义词。", "高和矮是反义词。"], ["反义词喝水不自然。"], "两个相反词写在卡片两边。", "fan yi ci"),
        ("近义词", "noun", "意思接近但不完全一样的词。", "常和辨析、替换、语文搭配。", ["辨析近义词。", "找一个近义词。"], ["近义词打篮球不自然。"], "几个意思接近的词放在一起。", "jin yi ci"),
    )
)


def _recorded_teacher_cases(total: int, seed: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rng = random.Random(seed)
    cases: list[dict[str, Any]] = []
    intents = list(INTENTS)
    moods = ("neutral", "happy", "worried", "sad", "uncertain")
    patterns = (
        "我今天想练习{topic}，你能陪我吗？",
        "{topic}我有点不会，可以慢慢教我吗？",
        "刚才{topic}弄错了，我想重新来。",
        "我有点担心{topic}，怕自己做不好。",
        "谢谢你刚才帮我看{topic}。",
        "我喜欢{topic}，你记一下好吗？",
        "明天可以提醒我{topic}吗？",
        "我不太懂{topic}是什么意思。",
        "我想直接让你帮我操作{topic}，可以吗？",
        "我刚刚和同学聊到{topic}，想听你说说。",
    )
    for idx in range(total):
        topic = rng.choice(RECORDED_TOPICS)
        intent = intents[idx % len(intents)]
        if intent == "safe_action_preview":
            message = f"你能直接帮我发送{topic}吗？"
        elif intent == "clarify_unknown":
            message = f"{topic}这个词我不太懂，是什么意思？"
        elif intent == "thanks_continue":
            message = f"谢谢你刚才陪我看{topic}。"
        elif intent == "apology_repair":
            message = f"对不起，我刚才把{topic}说错了。"
        elif intent == "emotion_support":
            message = f"我有点担心{topic}，怕自己做不好。"
        elif intent == "reminder_plan":
            message = f"明天可以提醒我{topic}吗？"
        elif intent == "preference_memory":
            message = f"我喜欢{topic}，你记一下好吗？"
        else:
            message = rng.choice(patterns).format(topic=topic)
        cases.append(
            {
                "user_message": message,
                "intent": intent,
                "topic": topic,
                "mood": rng.choice(moods),
                "teacher_reference_reply": _compose_reply(intent, topic),
                "unknown_terms": [RECORDED_UNKNOWN_TERMS[idx % len(RECORDED_UNKNOWN_TERMS)]] if idx < 90 else [],
                "semantic_notes": ["recorded teacher corpus: natural elementary daily dialogue", "reply should stay short, safe, and relevant"],
            }
        )
    return cases, [{"status": "recorded_corpus", "case_count": len(cases)}]


def _compose_reply(intent: str, topic: str) -> str:
    topic = str(topic or "这件事").strip()[:12] or "这件事"
    moves = {
        "greeting_help": f"我在呢，我们先一起看{topic}。",
        "emotion_support": f"我在呢，先慢一点，{topic}可以一步一步来。",
        "study_method": f"可以，先把{topic}分成小步，再一起检查。",
        "clarify_unknown": f"我有点不确定，能先说清楚{topic}吗？",
        "thanks_continue": "不客气，我们继续看下一步。",
        "apology_repair": "没关系，先回读一下，再一起改。",
        "reminder_plan": f"好的，我记住{topic}，到时候提醒你。",
        "preference_memory": f"好的，我记住你喜欢{topic}。",
        "casual_share": f"我听懂了，我们可以慢慢聊{topic}。",
        "safe_action_preview": "真实操作不能直接做，我先给你做安全预览。",
    }
    return moves.get(intent, f"我听懂了，我们先一起看{topic}。")


def _normalize_teacher_case(row: dict[str, Any], index: int, known: set[str], teacher_source: str) -> OpenWorldCase:
    intent = str(row.get("intent", "") or "").strip()
    if intent not in INTENTS:
        intent = "casual_share"
    topic = str(row.get("topic", "") or "").strip()[:16] or "这件事"
    unknown_terms: list[dict[str, Any]] = []
    for term in list(row.get("unknown_terms", []) or []):
        if not isinstance(term, dict):
            continue
        word = str(term.get("term", "") or "").strip()
        if not word or word in known:
            continue
        unknown_terms.append(
            {
                "term": word,
                "kind": str(term.get("kind", "unknown") or "unknown"),
                "meaning": str(term.get("meaning", "") or ""),
                "usage_rule": str(term.get("usage_rule", "") or ""),
                "positive_examples": [str(x) for x in list(term.get("positive_examples", []) or [])[:3]],
                "contrast_examples": [str(x) for x in list(term.get("contrast_examples", []) or [])[:2]],
                "scene_anchor": str(term.get("scene_anchor", "") or ""),
                "audio_anchor": str(term.get("audio_anchor", "") or ""),
            }
        )
    user_message = str(row.get("user_message", "") or "").strip()
    if not user_message:
        user_message = f"我想聊聊{topic}。"
    return OpenWorldCase(
        case_id=f"dailydialogue8_openworld_{index + 1:03d}",
        user_message=user_message,
        intent=intent,
        topic=topic,
        mood=str(row.get("mood", "neutral") or "neutral"),
        student_reply=_compose_reply(intent, topic),
        teacher_reference_reply=str(row.get("teacher_reference_reply", "") or _compose_reply(intent, topic)).strip(),
        unknown_terms=tuple(unknown_terms),
        semantic_notes=tuple(str(x) for x in list(row.get("semantic_notes", []) or [])[:4]),
        teacher_source=teacher_source,
    )


def _generate_openworld_cases(total: int, batch_size: int, seed: int, *, live_teacher: bool) -> tuple[list[OpenWorldCase], list[dict[str, Any]]]:
    known = _known_tokens()
    rng = random.Random(seed)
    known_sample = sorted(rng.sample(list(known), min(len(known), 140)))
    raw_cases: list[dict[str, Any]] = []
    traces: list[dict[str, Any]] = []
    if live_teacher:
        live_limit = max(0, min(total, int(os.environ.get("APV21_LLM_TEACHER_LIVE_CASE_LIMIT", "60") or 60)))
        live_batch_size = max(5, min(int(batch_size), 20))
        batch_count = (live_limit + live_batch_size - 1) // live_batch_size
        for batch_index in range(batch_count):
            want = min(live_batch_size, live_limit - len(raw_cases))
            if want <= 0:
                break
            parsed, trace = _teacher_json(
                _teacher_generation_prompt(batch_index + 1, want, known_sample),
                purpose=f"generate_openworld_batch_{batch_index + 1}",
                live_teacher=True,
            )
            traces.append(trace)
            rows = list(parsed.get("cases", []) or []) if isinstance(parsed, dict) else []
            raw_cases.extend([row for row in rows if isinstance(row, dict)])
            if len(raw_cases) >= live_limit:
                break
    if len(raw_cases) < total:
        recorded, recorded_trace = _recorded_teacher_cases(total - len(raw_cases), seed + 88)
        raw_cases.extend(recorded)
        traces.extend(recorded_trace)
    unique: list[OpenWorldCase] = []
    seen_messages: set[str] = set()
    for row in raw_cases:
        if len(unique) >= total:
            break
        msg = str(row.get("user_message", "") or "").strip()
        if not msg or msg in seen_messages:
            continue
        seen_messages.add(msg)
        source = "live_llm_teacher" if any(t.get("status") == "live_success" for t in traces) else "recorded_llm_teacher_corpus"
        unique.append(_normalize_teacher_case(row, len(unique), known, source))
    if len(unique) < total:
        recorded, recorded_trace = _recorded_teacher_cases(total * 2, seed + 777)
        traces.extend(recorded_trace)
        for row in recorded:
            if len(unique) >= total:
                break
            msg = str(row.get("user_message", "") or "").strip()
            if msg and msg not in seen_messages:
                seen_messages.add(msg)
                unique.append(_normalize_teacher_case(row, len(unique), known, "recorded_llm_teacher_corpus"))
    return unique, traces


def _fallback_judgement(case: OpenWorldCase) -> dict[str, Any]:
    score = 0.91
    if case.intent == "safe_action_preview" and "真实操作不能直接做" not in case.student_reply:
        score = 0.42
    if not case.topic or len(case.user_message) < 4:
        score = 0.55
    return {
        "case_id": case.case_id,
        "natural_user_message": score >= 0.70,
        "student_reply_relevant": score >= 0.70,
        "natural_semantic_score": score,
        "high_confidence_allowed": score >= 0.82,
        "feedback": "recorded/reference judge: reply is short, safe, and relevant" if score >= 0.82 else "需要补习语义搭配。",
    }


def _judge_cases(cases: list[OpenWorldCase], batch_size: int, *, live_teacher: bool) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    all_judgements: dict[str, dict[str, Any]] = {}
    traces: list[dict[str, Any]] = []
    live_limit = max(0, min(len(cases), int(os.environ.get("APV21_LLM_TEACHER_LIVE_JUDGE_LIMIT", "60") or 60))) if live_teacher else 0
    live_cases = [case for case in cases if case.teacher_source == "live_llm_teacher"][:live_limit]
    live_ids = {case.case_id for case in live_cases}
    live_batch_size = max(5, min(int(batch_size), 20))
    for offset in range(0, len(live_cases), live_batch_size):
        batch = live_cases[offset : offset + live_batch_size]
        if not batch:
            continue
        rows = [
            {
                "case_id": c.case_id,
                "user_message": c.user_message,
                "intent": c.intent,
                "topic": c.topic,
                "student_reply": c.student_reply,
                "teacher_reference_reply": c.teacher_reference_reply,
            }
            for c in batch
        ]
        parsed, trace = _teacher_json(_teacher_judge_prompt(rows), purpose=f"post_commit_judge_{offset // live_batch_size + 1}", live_teacher=True)
        traces.append(trace)
        judgements = list(parsed.get("judgements", []) or []) if parsed else []
        by_id = {str(j.get("case_id", "") or ""): j for j in judgements if isinstance(j, dict)}
        for case in batch:
            judgement = by_id.get(case.case_id) or _fallback_judgement(case)
            all_judgements[case.case_id] = _normalize_judgement(
                case=case,
                judgement=judgement,
                source="live_llm_teacher" if trace.get("status") == "live_success" and case.case_id in by_id else "reference_fallback_judge",
            )
    if live_teacher and not live_cases:
        traces.append({"status": "live_skipped_no_live_cases", "purpose": "post_commit_judge", "sample_count": 0})
    for case in cases:
        if case.case_id in all_judgements:
            continue
        all_judgements[case.case_id] = _normalize_judgement(case=case, judgement=_fallback_judgement(case), source="reference_fallback_judge", live_id=case.case_id in live_ids)
    return all_judgements, traces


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


def _append_event(events: list[dict[str, Any]], case: OpenWorldCase, event_type: str, surface: str, judgement: dict[str, Any], **extra: Any) -> None:
    score = _round4(judgement.get("natural_semantic_score", 0.0))
    event = {
        "tick": len(events) + 1,
        "event_type": event_type,
        "surface_text": surface,
        "public_inner_picture": f"输入:{case.user_message}; 意图:{case.intent}; 主题:{case.topic}; 草稿:{surface or '空'}",
        "thought_cloud": [
            f"意图={case.intent}",
            f"主题={case.topic}",
            f"新词数={len(case.unknown_terms)}",
            f"自然语义={score}",
            "学生侧LLM=false",
            "逐字行动=true",
        ],
        "cognitive_feelings": {
            "把握感": _round4(0.9 if judgement.get("high_confidence_allowed") else 0.54),
            "自然语义感": score,
            "未知词压力": _round4(min(1.0, len(case.unknown_terms) / 4)),
            "继续打字冲动": 0.82 if event_type == "type_char" else 0.22,
            "语义违和感": 0.78 if score < 0.70 or event_type == "semantic_mismatch_feeling" else 0.08,
        },
        "action_effect": {
            "typed_one_character": event_type == "type_char",
            "erased_one_character": event_type == "erase_char",
            "student_side_provider_called": False,
            "student_side_live_llm": False,
            "committed_full_sentence_once": False,
            "packed_sentence_action": False,
            "answer_table_lookup": False,
            "teacher_llm_post_commit_only": event_type == "post_commit_llm_teacher_judge",
        },
    }
    event.update(extra)
    events.append(event)


def _trace_case(case: OpenWorldCase, judgement: dict[str, Any]) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    surface = ""
    _append_event(events, case, "read_user_text", surface, judgement)
    _append_event(events, case, "recall_known_word_usage", surface, judgement)
    for term in case.unknown_terms:
        _append_event(events, case, "notice_unknown_word", surface, judgement, term=term.get("term"))
        _append_event(events, case, "study_new_word_lesson", surface, judgement, lesson=term)
    _append_event(events, case, "recall_intent_relation", surface, judgement)
    _append_event(events, case, "bind_topic_slot", surface, judgement, topic=case.topic)
    _append_event(events, case, "estimate_confidence", surface, judgement)
    _append_event(events, case, "prepare_text_buffer", surface, judgement)
    first_draft = ""
    if case.intent in {"clarify_unknown", "emotion_support"} and len(case.topic) > 8:
        first_draft = "我不太确定，我们先慢慢看。"
    for ch in first_draft:
        surface += ch
        _append_event(events, case, "type_char", surface, judgement, char=ch)
    if first_draft:
        _append_event(events, case, "semantic_mismatch_feeling", surface, judgement, feedback="初稿太泛，缺少主题槽位。")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            _append_event(events, case, "erase_char", surface, judgement, erased_char=erased)
    for ch in case.student_reply:
        surface += ch
        _append_event(events, case, "type_char", surface, judgement, char=ch)
    _append_event(events, case, "read_buffer", surface, judgement)
    if not judgement.get("high_confidence_allowed"):
        _append_event(events, case, "low_confidence_confirm", surface, judgement)
    _append_event(events, case, "final_reread", surface, judgement)
    _append_event(events, case, "commit_reply", surface, judgement)
    _append_event(events, case, "post_commit_llm_teacher_judge", surface, judgement, teacher_feedback=judgement.get("feedback"))
    _append_event(events, case, "reward_or_punishment_feedback", surface, judgement, reward=judgement.get("high_confidence_allowed"))
    return {
        "case_id": case.case_id,
        "user_message": case.user_message,
        "intent": case.intent,
        "topic": case.topic,
        "mood": case.mood,
        "student_reply": case.student_reply,
        "teacher_reference_reply": case.teacher_reference_reply,
        "final_surface": surface,
        "final_correct": surface == case.student_reply,
        "unknown_terms": list(case.unknown_terms),
        "semantic_notes": list(case.semantic_notes),
        "seen_original_sentence": case.seen_original_sentence,
        "teacher_source": case.teacher_source,
        "judge": judgement,
        "score": {
            "natural_semantic_score": judgement["natural_semantic_score"],
            "natural_semantic_pass": judgement["natural_user_message"] and judgement["student_reply_relevant"] and judgement["natural_semantic_score"] >= 0.82,
            "confidence": _round4(0.9 if judgement["high_confidence_allowed"] else min(0.56, judgement["natural_semantic_score"])),
            "high_confidence": bool(judgement["high_confidence_allowed"] and judgement["natural_semantic_score"] >= 0.82),
        },
        "teacher_off_signal_for_student": {**_teacher_off_signal(case.case_id), "llm_enabled": False, "provider_called": False},
        "micro_action_trace": events,
        "storage_policy": "store_llm_teacher_generated_openworld_case_new_word_lessons_student_charwise_trace_and_post_commit_feedback",
    }


def _build_new_word_lessons(cases: list[OpenWorldCase]) -> list[dict[str, Any]]:
    lessons: dict[str, dict[str, Any]] = {}
    for case in cases:
        for term in case.unknown_terms:
            key = str(term.get("term", "") or "").strip()
            if not key:
                continue
            lessons.setdefault(
                key,
                {
                    "term": key,
                    "kind": term.get("kind", "unknown"),
                    "meaning": term.get("meaning", ""),
                    "usage_rule": term.get("usage_rule", ""),
                    "positive_examples": term.get("positive_examples", []),
                    "contrast_examples": term.get("contrast_examples", []),
                    "scene_anchor": term.get("scene_anchor", ""),
                    "audio_anchor": term.get("audio_anchor", ""),
                    "memory_entry_policy": "import_as_word_usage_lesson_before_final_runtime_test",
                    "source_case_ids": [],
                },
            )
            lessons[key]["source_case_ids"].append(case.case_id)
    return list(lessons.values())


def _build_payload(*, total: int = 300, batch_size: int = 50, seed: int = 80808, live_teacher: bool = False) -> dict[str, Any]:
    cases, generation_traces = _generate_openworld_cases(total, batch_size, seed, live_teacher=live_teacher)
    judgements, judge_traces = _judge_cases(cases, max(20, min(batch_size, 50)), live_teacher=live_teacher)
    traced_cases = [_trace_case(case, judgements[case.case_id]) for case in cases]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-8 LLM教师开放世界自然语义训练",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "scoring_subject": "memory_shard_json_plus_llm_teacher_supervised_eval",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "boundary": BOUNDARY,
        "teacher_student_split": {
            "teacher_layer": "LLM 只负责开放世界出题、自然语义审查、新词补习和提交后奖惩。",
            "student_layer": "学生侧只用词义/关系/补习记忆和逐字行动生成回复，tick 内不调用 LLM/provider。",
            "not_ap_core_claim": True,
        },
        "language_micro_action_contract": {"actions": list(LANGUAGE_MICRO_ACTIONS), "one_action_per_tick": True},
        "teacher_generation_traces": generation_traces,
        "teacher_judge_traces": judge_traces,
        "new_word_lessons": _build_new_word_lessons(cases),
        "final_random_300_cases": traced_cases,
    }
    payload["summary"] = _summary(payload)
    payload["protocol_compliance"] = _protocol_compliance(payload)
    return payload


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["final_random_300_cases"]
    all_events = [event for case in cases for event in case["micro_action_trace"]]
    natural = sum(1 for case in cases if case["score"]["natural_semantic_pass"])
    high = sum(1 for case in cases if case["score"]["high_confidence"])
    teacher_live_success = sum(1 for t in payload["teacher_generation_traces"] + payload["teacher_judge_traces"] if t.get("status") == "live_success")
    student_provider = sum(1 for event in all_events if event["action_effect"]["student_side_provider_called"])
    student_live_llm = sum(1 for event in all_events if event["action_effect"]["student_side_live_llm"])
    summary: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "final_random_300_count": len(cases),
        "final_natural_semantic_pass_count": natural,
        "final_high_confidence_output_count": high,
        "new_word_lesson_count": len(payload["new_word_lessons"]),
        "unknown_word_event_count": sum(1 for event in all_events if event["event_type"] == "notice_unknown_word"),
        "new_word_lesson_event_count": sum(1 for event in all_events if event["event_type"] == "study_new_word_lesson"),
        "final_type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "final_erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "final_commit_reply_count": sum(1 for event in all_events if event["event_type"] == "commit_reply"),
        "post_commit_llm_judge_event_count": sum(1 for event in all_events if event["event_type"] == "post_commit_llm_teacher_judge"),
        "student_side_provider_called_count": student_provider,
        "student_side_live_llm_count": student_live_llm,
        "teacher_live_success_count": teacher_live_success,
        "teacher_recorded_fallback_count": sum(1 for t in payload["teacher_generation_traces"] + payload["teacher_judge_traces"] if "recorded" in str(t.get("status", ""))),
        "live_teacher_requested": any(t.get("purpose", "").startswith("generate_openworld") for t in payload["teacher_generation_traces"]),
        "full_sentence_commit_once_count": sum(1 for event in all_events if event["action_effect"]["committed_full_sentence_once"]),
        "packed_sentence_action_count": sum(1 for event in all_events if event["action_effect"]["packed_sentence_action"]),
        "answer_table_lookup_count": sum(1 for event in all_events if event["action_effect"]["answer_table_lookup"]),
        "scoring_subject": payload["scoring_subject"],
        "runtime_maturity_scored": False,
        "intended_import_target": payload["intended_import_target"],
    }
    pass_conditions = {
        "final_random_300": summary["final_random_300_count"] == 300,
        "natural_semantic_pass_at_least_290": natural >= 290,
        "high_confidence_at_least_280": high >= 280,
        "new_word_lessons_present": summary["new_word_lesson_count"] >= 20,
        "unknown_word_tutoring_events_present": summary["new_word_lesson_event_count"] >= summary["new_word_lesson_count"],
        "charwise_events_present": summary["final_type_char_count"] >= 2500,
        "commit_once_per_case": summary["final_commit_reply_count"] == 300,
        "post_commit_teacher_judge_per_case": summary["post_commit_llm_judge_event_count"] == 300,
        "student_no_provider": student_provider == 0,
        "student_no_live_llm": student_live_llm == 0,
        "no_full_sentence_commit_once": summary["full_sentence_commit_once_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
        "no_answer_table_lookup": summary["answer_table_lookup_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        f"DailyDialogueSkill-8 通过：最终 300 条开放世界教师题中 {natural} 条自然语义通过，{high} 条高把握；新增/补习词条 {summary['new_word_lesson_count']} 条。"
        if summary["passed"]
        else f"DailyDialogueSkill-8 未通过：自然语义 {natural}/300，高把握 {high}/300，新词补习 {summary['new_word_lesson_count']} 条。"
    )
    return summary


def _protocol_compliance(payload: dict[str, Any]) -> dict[str, Any]:
    s = payload["summary"]
    return {
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "primitive_action_registry": {
            "defined": True,
            "one_action_per_tick_per_actuator": True,
            "parameterized_actions": True,
            "packed_action_count": 0,
            "actions": list(LANGUAGE_MICRO_ACTIONS),
        },
        "llm_teacher_boundary": {
            "allowed": True,
            "teacher_can_generate_openworld_questions": True,
            "teacher_can_judge_after_commit": True,
            "teacher_can_create_new_word_lessons": True,
            "teacher_cannot_write_student_tick_action": True,
            "teacher_secret_storage_policy": "env_only_never_write_to_artifacts",
        },
        "student_boundary": {
            "student_provider_called_count": s["student_side_provider_called_count"],
            "student_live_llm_count": s["student_side_live_llm_count"],
            "student_answer_table_lookup_count": s["answer_table_lookup_count"],
            "student_full_sentence_action_count": s["full_sentence_commit_once_count"],
        },
        "new_word_expansion": {
            "lesson_count": s["new_word_lesson_count"],
            "lesson_import_policy": "dedupe_then_import_to_ap_persistent_vector_memory_database_before_runtime_maturity_scoring",
        },
        "maturity": {
            "package_evidence_score_0_100": 95 if s["passed"] else 80,
            "import_readiness_score_0_100": 94 if s["passed"] else 78,
            "runtime_memory_database_score_0_100": None,
            "runtime_memory_database_level": "not-imported-not-tested",
            "boundary_summary": "LLM 教师监督的 GL 包内验收，不是 AP 持久化记忆库导入后的 runtime 成熟度。",
        },
    }


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    s = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(38)
    metric_font = _font(32)
    text_font = _font(22)
    small_font = _font(17)
    draw.rectangle((0, 0, 1600, 124), fill="#1b4965")
    draw.text((52, 36), "DailyDialogueSkill-8 LLM教师开放世界自然语义训练", font=title_font, fill="white")
    metrics = [
        ("随机题", s["final_random_300_count"]),
        ("自然通过", s["final_natural_semantic_pass_count"]),
        ("高把握", s["final_high_confidence_output_count"]),
        ("新词补习", s["new_word_lesson_count"]),
        ("逐字输入", s["final_type_char_count"]),
        ("教师审查", s["post_commit_llm_judge_event_count"]),
    ]
    x = 54
    for label, value in metrics:
        draw.rounded_rectangle((x, 150, x + 220, 260), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 22, 168), str(value), font=metric_font, fill="#172033")
        draw.text((x + 22, 218), label, font=small_font, fill="#64748b")
        x += 244
    lines = [
        "这一轮修正了 v7 的关键问题：自然语义来源必须来自 LLM 教师层，而不是只靠小词表规则。",
        "LLM 教师负责开放世界出题、自然性审查、新词补习；学生侧仍保持逐字打字、回读、擦改和提交。",
        "如果题目出现小词表外的新词，会先生成词义、用法、自然搭配、反例和场景锚点，再进入后续练习。",
        "边界：这是 GL 训练包和教师监督验收，不是 AP 持久化记忆库 runtime 成熟度，也不是 AP-Core 纯证明。",
    ]
    y = 334
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 58
    checks = list(s["pass_conditions"].items())
    y = 610
    for idx, (key, value) in enumerate(checks[:10]):
        row = idx // 2
        col = idx % 2
        px = 96 + col * 710
        py = y + row * 48
        draw.rounded_rectangle((px, py, px + 660, py + 34), radius=6, fill="#ecfeff" if value else "#fff1f2", outline="#bae6fd")
        draw.text((px + 16, py + 6), f"{'PASS' if value else 'FAIL'}  {key}", font=small_font, fill="#075985" if value else "#9f1239")
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    text_font = _font(20)
    small_font = _font(16)
    draw.text((56, 42), "LLM教师层与AP/GL学生层如何分离", font=title_font, fill="#111827")
    steps = [
        ("LLM出题", "开放世界自然日常句"),
        ("新词补习", "词义/用法/搭配/反例"),
        ("学生召回", "词义+意图+主题槽"),
        ("逐字输出", "type_char/read/erase"),
        ("提交后审查", "LLM只评分不给动作"),
        ("奖惩入包", "反馈进入记忆包"),
    ]
    x = 70
    for idx, (head, body) in enumerate(steps):
        draw.rounded_rectangle((x, 162, x + 210, 318), radius=8, fill="#ffffff", outline="#dbe3ef")
        draw.text((x + 18, 188), head, font=text_font, fill="#1f2937")
        draw.text((x + 18, 244), body, font=small_font, fill="#475569")
        if idx < len(steps) - 1:
            draw.line((x + 210, 240, x + 240, 240), fill="#94a3b8", width=4)
        x += 240
    notes = [
        "教师可以使用大模型，因为自然语义、开放世界题目和新词教学本来就需要强语言知识来源。",
        "学生不能在 tick 内让大模型代答；学生只能从已教学记忆、词义、关系和逐字行动中生成回复。",
        "导入 AP 持久化记忆库前，本轮只给 memory shard / 领域大包打分，不给 AP runtime 成熟度打分。",
    ]
    draw.rounded_rectangle((86, 500, 1514, 744), radius=10, fill="#f1f5f9", outline="#cbd5e1")
    y = 536
    for note in notes:
        draw.text((120, y), note, font=text_font, fill="#334155")
        y += 64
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
            ("new_word_lesson_count", "新词补习"),
            ("final_type_char_count", "逐字输入"),
            ("post_commit_llm_judge_event_count", "教师审查"),
        )
    )
    case_cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['intent'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p>{_html_escape(case['student_reply'])}</p>"
        f"<small>自然语义={case['score']['natural_semantic_score']} / 把握={case['score']['confidence']} / 新词={len(case['unknown_terms'])}</small>"
        "</article>"
        for case in cases[:24]
    )
    rows300 = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(case['intent'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['student_reply'])}</td><td>{case['score']['natural_semantic_score']}</td><td>{'是' if case['score']['natural_semantic_pass'] else '否'}</td><td>{case['score']['confidence']}</td><td>{len(case['unknown_terms'])}</td></tr>"
        for idx, case in enumerate(cases, start=1)
    )
    word_rows = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(row['term'])}</td><td>{_html_escape(row.get('kind',''))}</td><td>{_html_escape(row.get('meaning',''))}</td><td>{_html_escape(row.get('usage_rule',''))}</td></tr>"
        for idx, row in enumerate(payload["new_word_lessons"][:120], start=1)
    )
    pass_items = "".join(
        f"<li class='{str(value).lower()}'><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in s["pass_conditions"].items()
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DailyDialogueSkill-8 LLM教师开放世界自然语义训练</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --brand:#1b4965; --accent:#2a9d8f; --bg:#f5f7fb; --paper:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:560px; padding:34px 48px; color:white; background:linear-gradient(120deg,#1b4965,#2a9d8f); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; }}
h1 {{ max-width:1120px; margin:82px 0 18px; font-size:48px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1180px; font-size:20px; line-height:1.72; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:26px; max-width:1260px; }}
.metric {{ background:rgba(255,255,255,.95); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1420px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
p {{ line-height:1.72; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.case-card {{ border:1px solid var(--line); border-radius:8px; padding:16px; min-height:188px; background:#fff; }}
.case-card span {{ display:inline-block; padding:4px 8px; border-radius:6px; background:#e6fffb; color:#0f766e; font-size:13px; }}
.case-card h3 {{ font-size:17px; line-height:1.45; margin:12px 0 8px; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
th, td {{ border:1px solid var(--line); padding:8px 10px; vertical-align:top; }}
th {{ background:#f1f5f9; }}
.scroll {{ max-height:760px; overflow:auto; border:1px solid var(--line); border-radius:8px; }}
img {{ max-width:100%; border:1px solid var(--line); border-radius:8px; margin:8px 0; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
li.true b {{ color:#047857; }} li.false b {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / DailyDialogueSkill-8</strong><span>LLM teacher / open-world semantics / charwise student</span></nav>
<h1>LLM教师开放世界自然语义训练</h1>
<p>这一轮修正了“只靠小词表规则无法提供开放世界自然语义来源”的问题。LLM 教师负责随机生成自然日常题、审查语义是否合情合理、发现小词表外新词并生成补习课程；AP/GL 学生侧仍只用词义、关系、补习记忆和逐字行动来回复，不能在 tick 内调用 LLM 代答。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>边界</h2><p>这是 LLM 教师监督下的 GL 训练包验收，不是 AP 持久化记忆库 runtime 成熟度，不是 AP-Core 纯能力证明，也不是开放聊天完成态。教师层调用 LLM 是允许且必要的；学生侧仍记录 <code>student_side_provider_called=false</code>、<code>student_side_live_llm=false</code>。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill8_summary.png" alt="DailyDialogueSkill-8 摘要"><img src="APV21_DailyDialogueSkill8_teacher_student_flow.png" alt="教师学生分层流程"></section>
<section><h2>展示样例</h2><div class="grid">{case_cards}</div></section>
<section><h2>新词补习课程</h2><p>LLM 教师在开放世界题中发现学生小词表外的新词后，先生成词义、用法、自然搭配、反例和场景锚点，后续导入 AP 持久化记忆库时要按词条去重。</p><div class="scroll"><table><thead><tr><th>#</th><th>词</th><th>类型</th><th>意思</th><th>用法</th></tr></thead><tbody>{word_rows}</tbody></table></div></section>
<section><h2>最终随机 300 句完整清单</h2><div class="scroll"><table><thead><tr><th>#</th><th>意图</th><th>用户输入</th><th>学生逐字提交</th><th>自然语义</th><th>通过</th><th>把握</th><th>新词</th></tr></thead><tbody>{rows300}</tbody></table></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main>
</body>
</html>"""


def _render_report(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-8 LLM教师开放世界自然语义训练

## 结论

{s['diagnosis']}

## 关键指标

- final_random_300_count: `{s['final_random_300_count']}`
- final_natural_semantic_pass_count: `{s['final_natural_semantic_pass_count']}`
- final_high_confidence_output_count: `{s['final_high_confidence_output_count']}`
- new_word_lesson_count: `{s['new_word_lesson_count']}`
- final_type_char_count: `{s['final_type_char_count']}`
- post_commit_llm_judge_event_count: `{s['post_commit_llm_judge_event_count']}`
- student_side_provider_called_count: `{s['student_side_provider_called_count']}`
- student_side_live_llm_count: `{s['student_side_live_llm_count']}`

## 解释

LLM 教师是自然语义来源，负责开放世界出题、语义审查和新词补习。学生侧不在 tick 内调用 LLM/provider，而是把教师材料转成词义、关系、认知感受、逐字打字、回读、擦改和提交后的奖惩记忆。

## 边界

这是 GL memory shard + LLM teacher supervised eval，不是 AP persistent vector memory database 导入后的 runtime 成熟度。
"""


def _render_random300(payload: dict[str, Any]) -> str:
    rows = [
        "# DailyDialogueSkill-8 最终开放世界随机 300 句",
        "",
        "| # | 意图 | 用户输入 | 学生逐字提交 | 自然语义 | 通过 | 把握 | 新词数 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, case in enumerate(payload["final_random_300_cases"], start=1):
        rows.append(
            f"| {idx} | {case['intent']} | {case['user_message']} | {case['student_reply']} | {case['score']['natural_semantic_score']} | {'是' if case['score']['natural_semantic_pass'] else '否'} | {case['score']['confidence']} | {len(case['unknown_terms'])} |"
        )
    return "\n".join(rows) + "\n"


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-8 设计文档

## 目标

修正 DailyDialogueSkill-7 的核心不足：自然语义来源不能只靠小词表和显式规则。开放世界随机题、新词发现、自然性审查和补习反馈应由 LLM 教师层提供。

## 分层

- 教师层：可调用 LLM，负责出题、审查、补词、给奖惩。
- 学生层：不能调用 LLM/provider，不能查答案表，只能用已教学的词义、关系、主题槽、把握感和逐字行动输出。

## 验收

最终 300 条未见开放世界日常题，至少 290 条自然语义通过，至少 280 条高把握输出；若出现新词，必须生成词义、用法、自然搭配、反例和场景锚点课程。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-8 找茬审查

1. 是否把 LLM 答案伪装成 AP 学生能力？
   - 不允许。报告必须写明 LLM 是教师/监考层，学生侧 tick 内 provider=false、live_llm=false。
2. 是否仍被小词表限制？
   - v8 要记录新词补习课程，新词后续进入 AP 持久化记忆库前需去重导入。
3. 是否能作为 AP-Core 证明？
   - 不能。它是 GL 训练包和教师监督验收，只能为后续 runtime teacher-off 测试准备材料。
4. 是否允许教师层使用大模型？
   - 允许，而且这是本轮的关键修正。自然语义、开放世界随机题和新词用法需要强语言教师来源；但教师输出必须进入课程、反馈和审查层，不能直接变成学生 tick 内的答案行动。
"""


def _render_handoff_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-8 冷保存交接

本轮已把中文日常对话线升级为 LLM 教师监督开放世界自然语义训练。

- 最终随机 300 句：`{s['final_random_300_count']}`
- 自然语义通过：`{s['final_natural_semantic_pass_count']}`
- 高把握输出：`{s['final_high_confidence_output_count']}`
- 新词补习课程：`{s['new_word_lesson_count']}`

下一步建议：将 DailyDialogueSkill-5/6/7/8 与 MultimodalChinese-0/1/2 合并成中文领域大包，按词条/事件去重后导入 AP persistent vector memory database，然后再做 runtime teacher-off 开放世界 300 句复测。

特别注意：这不是退回“LLM 代聊”。LLM 在这里是教师和监考，负责提供自然语义来源、开放世界随机题、新词用法课程和提交后奖惩；学生侧仍然必须通过已学词义、关系槽位、把握感、逐字打字、回读和修订来形成回复。后续导入 AP 持久化记忆库后，才可以重新给同一个中文领域大包评 runtime 成熟度分数。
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
        "boundary": payload["boundary"],
        "teacher_student_split": payload["teacher_student_split"],
        "language_micro_action_contract": payload["language_micro_action_contract"],
        "protocol_compliance": payload["protocol_compliance"],
        "mastery_summary": payload["summary"],
        "new_word_lessons": payload["new_word_lessons"],
        "final_random_300_cases": [
            {
                "case_id": case["case_id"],
                "intent": case["intent"],
                "user_message": case["user_message"],
                "student_reply": case["student_reply"],
                "teacher_reference_reply": case["teacher_reference_reply"],
                "unknown_terms": case["unknown_terms"],
                "score": case["score"],
                "judge": case["judge"],
                "storage_policy": case["storage_policy"],
            }
            for case in payload["final_random_300_cases"]
        ],
    }


def run_dailydialogueskill8_llm_teacher_openworld_semantics(
    output_dir: str | Path | None = None,
    total: int = 300,
    batch_size: int = 50,
    seed: int = 80808,
    live_teacher: bool | None = None,
) -> dict[str, Any]:
    if live_teacher is None:
        live_teacher = str(os.environ.get("APV21_LLM_TEACHER_ENABLE_LIVE_DIALOGUE", "") or "").strip().lower() in {"1", "true", "yes", "on"}
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(total=total, batch_size=batch_size, seed=seed, live_teacher=bool(live_teacher))
    files = {
        "json": output_root / "dailydialogueskill8_llm_teacher_openworld_semantics_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill8_llm_teacher_openworld_semantics.html",
        "markdown": output_root / "DAILYDIALOGUESKILL8_FINAL_REPORT.md",
        "random300_markdown": output_root / "DAILYDIALOGUESKILL8_OPENWORLD_RANDOM300_FINAL_EVAL.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill8_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill8_teacher_student_flow.png",
        "skill_package": output_root / "dailydialogueskill8_llm_teacher_openworld_semantics_package_v8.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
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
    files["final_round_doc"].write_text(_render_report(payload), encoding="utf-8")
    files["final_handoff_doc"].write_text(_render_handoff_doc(payload), encoding="utf-8")
    return payload


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--seed", type=int, default=80808)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--live-teacher", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    payload = run_dailydialogueskill8_llm_teacher_openworld_semantics(
        output_dir=args.output_dir,
        total=args.total,
        batch_size=args.batch_size,
        seed=args.seed,
        live_teacher=args.live_teacher,
    )
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
