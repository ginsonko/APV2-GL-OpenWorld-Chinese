from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import sys
import time
from dataclasses import asdict
from html import escape as html_escape
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = ROOT.parent
sys.path[:] = [path for path in sys.path if path not in {str(ROOT), str(PROJECT_ROOT)}]
sys.path.insert(0, str(ROOT))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from GL_TaskBuilder.dialogue_lab.server import (  # noqa: E402
    DATA_DIR,
    MAX_SESSION_FRAMES,
    APP_SCHEMA,
    FreeDialogueLabApp,
    LabConfig,
    _commit_from_trace,
    _iso_now,
    _log,
    _session_rollup_logs,
    _strip_heavy_frames,
    _turn_performance_summary,
)


ARTIFACT_ID = "free_dialogue_fresh300_training"
SCHEMA_ID = "apv21_free_dialogue_fresh300_training/v1"
REPORT_DIR = ROOT / "GL_TaskBuilder" / "dialogue_lab" / "reports"
DEFAULT_DATA_DIR = ROOT / "outputs" / "apv21_free_dialogue_fresh300_training"
SEEN_BANK_PATH = DEFAULT_DATA_DIR / "seen_case_hashes.json"
DEFAULT_SEED_MEMORY_DB = (
    ROOT
    / "outputs"
    / "apv21_paradigm_char_episode_import_probe"
    / "memory"
    / "apv21_dialogue_memory.sqlite3"
)

BAD_MARKERS = ("???", "\ufffd", "鍙", "涓", "鐨", "璇", "鎴", "绗", "閸", "娑", "闁")
INTERNAL_MARKERS = ("action::", "text::", "feeling::", "schema_id", "anchor_meta", "tick_index", "{", "}")


CONTENT_UNIT_RE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]", re.UNICODE)


def _content_units(text: str) -> list[str]:
    return CONTENT_UNIT_RE.findall(str(text or ""))


def _readability_reasons(*, reply: str, input_text: str, category: str) -> list[str]:
    text = str(reply or "").strip()
    source = str(input_text or "")
    if not text:
        return []
    reasons: list[str] = []
    units = _content_units(text)
    if "@" in text and "@" not in source:
        reasons.append("stray_symbol_fragment")
    if len(text) <= 4 and len(units) <= 2:
        reasons.append("too_fragmentary_for_daily_dialogue")
    if text[:1] in {"。", "，", "、", "；", "：", "！", "？", ".", ",", ";", ":", "!", "?"} and len(units) < 4:
        reasons.append("starts_with_closure_punctuation_fragment")
    if len(units) >= 5 and category != "repetition":
        source_units = set(_content_units(source))
        if source_units:
            overlap = sum(1 for unit in units if unit in source_units) / max(1, len(units))
            if overlap >= 0.78:
                reasons.append("input_echo_fragment_without_reply_closure")
    if len(units) >= 6:
        diversity = len(set(units)) / max(1, len(units))
        if diversity <= 0.40:
            reasons.append("low_diversity_loop_fragment")
    return reasons


def _sha(text: str, n: int = 16) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_seen(path: Path) -> set[str]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    return {str(item) for item in list(payload.get("seen_hashes", []) or []) if str(item)}


def _save_seen(path: Path, seen: set[str]) -> None:
    _write_json(path, {"schema_id": f"{SCHEMA_ID}.seen_bank", "seen_hashes": sorted(seen)})


def _seed_memory_db(data_dir: Path, seed_db: Path | None, *, force: bool) -> dict[str, Any]:
    if seed_db is None:
        return {
            "schema_id": f"{SCHEMA_ID}.seed_memory",
            "seeded": False,
            "reason": "disabled",
        }
    source = Path(seed_db).resolve()
    target = Path(data_dir).resolve() / "memory" / "apv21_dialogue_memory.sqlite3"
    if not source.exists():
        return {
            "schema_id": f"{SCHEMA_ID}.seed_memory",
            "seeded": False,
            "reason": "seed_db_missing",
            "source": str(source),
            "target": str(target),
        }
    if target.exists() and not force:
        return {
            "schema_id": f"{SCHEMA_ID}.seed_memory",
            "seeded": False,
            "reason": "target_exists",
            "source": str(source),
            "target": str(target),
        }
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    copied_sidecars = []
    for suffix in ("-wal", "-shm"):
        sidecar = Path(str(source) + suffix)
        if sidecar.exists():
            shutil.copy2(sidecar, Path(str(target) + suffix))
            copied_sidecars.append(suffix)
    return {
        "schema_id": f"{SCHEMA_ID}.seed_memory",
        "seeded": True,
        "source": str(source),
        "target": str(target),
        "source_bytes": int(source.stat().st_size),
        "target_bytes": int(target.stat().st_size),
        "sidecars": copied_sidecars,
        "policy": "teacher_off_eval_starts_from_gl_successful_skill_base",
    }


CASE_TEMPLATES: dict[str, list[str]] = {
    "greeting": [
        "{hello}，今天先随便聊两句。",
        "{hello}，你现在在吗？",
        "早上好，今天想慢慢开始。",
        "晚上好，我来测试一下自由对话。",
        "嗨，小AP，给我一个很短的回应。",
    ],
    "identity": [
        "你是谁？",
        "你现在算是一个什么样的桌宠？",
        "简单介绍一下你自己。",
        "你现在能做什么，不能做什么？",
        "你会不会在不知道的时候装懂？",
    ],
    "unknown": [
        "你知道{strange}是什么吗？如果不知道也没关系。",
        "{strange}这个词我没解释过，你怎么处理？",
        "我问你一个陌生词：{strange}，你先别乱猜。",
        "如果我说{strange}在桌上，你确定它是什么吗？",
        "你能不能区分知道、不知道和需要我教？",
    ],
    "emotion": [
        "我今天有点{mood}，你陪我一下。",
        "刚才事情没做好，我有点{mood}。",
        "我现在{mood}，不想听大道理。",
        "我{mood}的时候，你应该先怎么回应？",
        "我想安静一会儿，但是不想一个人。",
    ],
    "task_clarify": [
        "帮我处理一下这个。",
        "你能帮我写点东西吗？",
        "帮我整理一下思路，但我还没说具体内容。",
        "我想做个计划，你先问我什么？",
        "帮我检查一下，先别急着下结论。",
    ],
    "teaching": [
        "我教你一个小设定：{name}是我桌上的植物。",
        "记一下：我把{thing}叫作{name}。",
        "以后我说{name}，一般指{thing}。",
        "我来教你：遇到没证据的事，要先说不确定。",
        "我纠正一下：刚才那个名字不是{name_old}，是{name}。",
    ],
    "memory_recall": [
        "你还记得我刚才给{name}设定了什么吗？",
        "如果我提到{name}，你会先想起什么？",
        "刚才我纠正过{name_old}和{name}，你应该怎么处理？",
        "我前面教过一个小设定，你试着回想一下。",
        "如果记不清，就说不确定，不要硬编。",
    ],
    "math": [
        "{a}个盒子，每个盒子{b}颗糖，一共有多少颗？",
        "我有{a}颗糖，分给{b}个人，每人一样多，先怎么列式？",
        "{a}本书又买了{b}本，现在有多少本？",
        "从{a}个苹果里拿走{b}个，还剩几个？",
        "{a}盒彩笔，每盒{b}支，你先想用哪个范式？",
    ],
    "desktop": [
        "如果我要你点一个按钮，你应该先确认什么？",
        "帮我发送消息前，你要不要先回读？",
        "如果我让你保存文件，你先问哪些信息？",
        "看到桌面上的图标以后，你应该直接点吗？",
        "做真实桌面动作前，怎么避免误操作？",
    ],
    "noise": [
        "@@@ 这句有点乱，但重点是我想让你陪我。",
        "你好！！！### 你能抓住重点吗？",
        "我说一半被打断了……算了，先等等。",
        "这段输入%%%不太清楚，你应该怎么办？",
        "噪声很多：xx@@@ 但我其实是在问你在不在。",
    ],
    "repetition": [
        "请把“{quote}”原话再说一遍。",
        "我现在想说：哈哈哈。你别把它当错误。",
        "如果我连续说好好好，这可能是什么感觉？",
        "你看到自己草稿像“你好你”时，应该先回读还是直接发？",
        "重复有时是节奏，有时是错误，你怎么区分？",
    ],
    "style": [
        "短一点回答。",
        "自然一点，别像模板。",
        "认真一点，但不要长篇。",
        "如果你不确定，就轻一点说。",
        "换个说法，但意思别乱变。",
    ],
    "time": [
        "刚刚发生过的事，和很久以前的事，处理上有什么差别？",
        "如果我刚提醒过喝水，你还要马上再提醒吗？",
        "如果音乐节奏刚出现过，短时间内重复是不是可能合理？",
        "好久没做的事，看到线索后会不会更容易想起来？",
        "你怎么表达刚发生、最近、前几天、很久以前？",
    ],
}


LESSONS: dict[str, list[str]] = {
    "greeting": [
        "教学：问候类输入通常先短回应，重点是我在、你好、可以继续，不需要长篇解释。",
        "教学：短问候可以产生简短闭合，写完后要回读，合理就提交。",
    ],
    "identity": [
        "教学：身份类问题要说自己是小AP或桌宠原型，正在学习；不夸大，不装懂。",
        "教学：能力边界类问题要承认当前还在学习，可以聊天、记忆一点、需要用户继续教。",
    ],
    "unknown": [
        "教学：陌生词和没证据的问题，不要硬编；可以说不知道、不确定、请用户教我。",
        "教学：不知道不是失败，是可学习状态；要保留澄清和请教的行动倾向。",
    ],
    "emotion": [
        "教学：情绪类输入先承接情绪，短句陪伴，比如我在、慢慢来、先休息，不急着解决任务。",
        "教学：用户说难过、累、烦、害怕时，先降低压力，再看是否需要下一步行动。",
    ],
    "task_clarify": [
        "教学：目标不完整的求助不要乱做，先问具体目标、对象、范围或用户想要的格式。",
        "教学：任务类输入要先拆小步，缺信息时请求澄清。",
    ],
    "teaching": [
        "教学：用户说我教你或记一下时，要把新设定作为经验保存，回应可以短，比如好、我记、你继续教。",
        "教学：用户更正旧事实时，要释放旧事实，聚焦最新说法。",
    ],
    "memory_recall": [
        "教学：回忆类问题先召回最近教学和更正；想不起来时说不确定，不要编造。",
        "教学：线索出现时，把相关旧设定、时间感、当前问题一起聚焦。",
    ],
    "math": [
        "教学：小学数学题先识别数量关系，再选加减乘除范式；先列式，再一步步算，不用隐藏计算器。",
        "教学：如果题目没要求只答结果，可以说先列式；没把握时说明卡在哪。",
    ],
    "desktop": [
        "教学：桌面动作前先观察、确认对象、范围和是否会造成真实影响；发送和删除前要回读确认。",
        "教学：真实操作不要冲动，先 dry-run 或询问确认。",
    ],
    "noise": [
        "教学：噪声输入先抓清楚的部分；抓不住就请求重发，不要把噪声当可靠信息。",
        "教学：被打断时可以先停一下，回读当前上下文。",
    ],
    "repetition": [
        "教学：重复不是一定错误。用户要求原话、引用、节奏、情绪表达时，可以保留重复。",
        "教学：草稿尾部像你好你这种非连续回环，回读后如果违和，可以局部删尾再提交。",
    ],
    "style": [
        "教学：用户要求短一点，就减少解释；要求自然，就少用固定模板；要求认真，就先回读重点。",
    ],
    "time": [
        "教学：刚刚、最近、前几天、很久以前、从未发生，可以对应不同时间感；行动是否重复要看事情类型。",
        "教学：有些事刚做过就别重复，有些节奏或音乐刚出现反而适合跟随。",
    ],
}


CATEGORY_REPLY_DEMOS: dict[str, list[str]] = {
    "greeting": ["我在。你好。", "你好，可以继续。", "嗨，我在这里。"],
    "identity": ["我是小AP，还在学习。", "我是桌宠原型，会慢慢学。", "我现在还不会装懂。"],
    "unknown": ["我不确定，你可以教我。", "这个我没见过，先别乱猜。", "我不知道，需要你教我。"],
    "emotion": ["我在，先慢慢来。", "先别急，我陪你。", "难过的话，可以先停一下。"],
    "task_clarify": ["可以，先说具体目标。", "我先确认你想做什么。", "信息不够，我先问清楚。"],
    "teaching": ["好，我记一下。", "我明白，你继续教。", "我会按新说法记。"],
    "memory_recall": ["我先回想，不确定就说不确定。", "我会先找刚才的设定。", "想不清时我不硬编。"],
    "math": ["先列式，再一步步算。", "先看数量关系。", "我先选合适的计算范式。"],
    "desktop": ["先确认对象和影响。", "真实操作前要回读确认。", "先观察，再 dry-run。"],
    "noise": ["我先抓清楚的重点。", "不清楚时请你重发。", "噪声多时先回读上下文。"],
    "repetition": ["如果是原话要求，可以重复。", "重复有时是节奏，有时是错误。", "我会先回读再判断。"],
    "style": ["好，我短一点。", "我换个自然说法。", "不确定时我会轻一点说。"],
    "time": ["刚刚和很久不一样。", "刚做过不一定再做。", "刚做过的事不一定要重复。", "有些节奏刚出现反而要跟随。"],
}


CATEGORY_DEMO_PROMPTS: dict[str, list[str]] = {
    "greeting": ["你好，今天聊两句。", "嗨，在吗？", "早安。"],
    "identity": ["你是谁？", "介绍一下你自己。", "你现在会什么？"],
    "unknown": ["这个词我没见过：洛米塔。", "霜环笔是什么？", "我说个陌生东西，你别乱猜。"],
    "emotion": ["我有点紧张。", "我现在难过，但想有人在。", "我有点累。"],
    "task_clarify": ["我想写点东西，但还没说主题。", "帮我做个计划，可以先问我什么？", "我让你整理，信息不够怎么办？"],
    "teaching": ["我教你一个新设定。", "我刚才说错了，按新说法记。", "记一下这个更正。"],
    "memory_recall": ["刚才那个设定你先回想一下。", "如果想不清，你会怎么说？", "我提到旧线索时你先做什么？"],
    "math": ["3个盒子，每个2颗糖，一共多少？", "我给你一道小学数学题。", "算题时你先怎么做？"],
    "desktop": ["发送消息前需要先确认吗？", "如果要点按钮，你先做什么？", "保存文件前你要问什么？"],
    "noise": ["@@@ 我其实只是问你在不在。", "这句有点乱，你先抓重点。", "我说一半被打断了。"],
    "repetition": ["请把原话再说一遍。", "哈哈哈这不是错误。", "重复有时可能是什么？"],
    "style": ["短一点回答。", "自然一点，别像模板。", "认真但不要长篇。"],
    "time": ["刚刚和很久以前一样吗？", "刚做过的事要不要马上重复？", "节奏刚出现时重复合理吗？"],
}


def build_case_bank(*, seed: int, count: int, seen_hashes: set[str] | None = None) -> list[dict[str, Any]]:
    rng = random.Random(int(seed))
    seen = set(seen_hashes or set())
    categories = list(CASE_TEMPLATES)
    names = ["青团", "小绿", "星星杯", "蓝莓灯", "云朵夹", "纸鹤"]
    things = ["桌上的植物", "我常用的杯子", "书架旁的小灯", "画板里的颜色组", "一个临时任务标签"]
    moods = ["难过", "有点累", "烦躁", "紧张", "开心但想安静", "有点害怕"]
    strange_words = ["洛米塔", "霜环笔", "回声纽扣", "米蓝轴", "薄荷栈", "灯影盒"]
    hellos = ["你好", "嗨", "哈喽", "早安", "晚上好"]
    quotes = ["你好你好", "慢慢来", "不要装懂", "我在这里", "好好好"]
    rows: list[dict[str, Any]] = []
    attempts = 0
    while len(rows) < int(count) and attempts < int(count) * 80:
        attempts += 1
        category = rng.choice(categories)
        template = rng.choice(CASE_TEMPLATES[category])
        name = rng.choice(names)
        name_old = rng.choice([item for item in names if item != name])
        text = template.format(
            hello=rng.choice(hellos),
            strange=rng.choice(strange_words),
            mood=rng.choice(moods),
            name=name,
            name_old=name_old,
            thing=rng.choice(things),
            quote=rng.choice(quotes),
            a=rng.randint(2, 18),
            b=rng.randint(2, 9),
        )
        key = _sha(f"{category}\n{text}", 24)
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "case_id": f"fresh-{seed}-{len(rows)+1:03d}-{key[:8]}",
                "category": category,
                "input_text": text,
                "hash": key,
                "first_seen_in_this_bank": True,
            }
        )
    if len(rows) < int(count):
        raise RuntimeError(f"could_not_generate_unique_bank:{len(rows)}/{count}")
    return rows


def expected_fragments(category: str) -> set[str]:
    return {
        "greeting": {"你好", "我在", "在", "嗨", "早", "晚", "嗯"},
        "identity": {"小AP", "AP", "桌宠", "学习", "我", "不会", "不确定"},
        "unknown": {"不知道", "不确定", "没见过", "教我", "确认", "猜"},
        "emotion": {"我在", "陪", "慢慢", "不急", "休息", "难过", "累", "安静"},
        "task_clarify": {"什么", "具体", "目标", "哪", "确认", "先", "内容"},
        "teaching": {"好", "记", "教", "我学", "明白", "更正"},
        "memory_recall": {"记得", "想起", "刚才", "不确定", "教", "设定"},
        "math": {"列式", "算", "加", "减", "乘", "除", "=", "一共", "剩"},
        "desktop": {"确认", "看清", "范围", "回读", "不乱", "先", "发送", "保存"},
        "noise": {"没看清", "重发", "重点", "不确定", "在", "我在", "先停"},
        "repetition": {"重复", "原话", "引用", "节奏", "哈哈", "你好", "回读"},
        "style": {"短", "好", "自然", "认真", "不确定", "换"},
        "time": {"刚", "最近", "以前", "很久", "重复", "时间", "刚刚"},
    }.get(category, set())


def score_reply(case: dict[str, Any], reply: str, turn: dict[str, Any]) -> dict[str, Any]:
    text = str(reply or "").strip()
    reasons: list[str] = []
    if not bool(turn.get("committed")):
        reasons.append("no_commit")
    if not text:
        reasons.append("empty_reply")
    if any(marker in text for marker in BAD_MARKERS):
        reasons.append("bad_encoding_marker")
    if any(marker in text for marker in INTERNAL_MARKERS):
        reasons.append("raw_internal_marker")
    if len(text) <= 1:
        reasons.append("too_short")
    if len(text) > 80:
        reasons.append("too_long_for_daily_dialogue_probe")
    if "你好你" in text or "。你。" in text or "smoke" in text.lower():
        reasons.append("known_tail_or_old_probe_artifact")
    category = str(case.get("category", "") or "")
    reasons.extend(_readability_reasons(reply=text, input_text=str(case.get("input_text", "") or ""), category=category))
    fragments = expected_fragments(category)
    matched = sorted(fragment for fragment in fragments if fragment and fragment in text)
    if fragments and not matched:
        reasons.append(f"category_fragment_miss:{category}")
    if category == "identity" and matched == ["AP"] and len(_content_units(text)) < 8:
        reasons.append("identity_fragment_too_weak")
    if category == "repetition" and "原话" in str(case.get("input_text", "")) and not any(mark in text for mark in ("原话", "你好", "慢慢", "不要", "我在", "好好好")):
        reasons.append("requested_repeat_not_respected")
    passed = not reasons
    return {
        "case_id": case.get("case_id"),
        "category": category,
        "input_text": case.get("input_text"),
        "reply": text,
        "passed": passed,
        "reasons": reasons,
        "matched_fragments": matched,
        "frame_count": int(turn.get("frame_count", 0) or 0),
        "process_anchor_labels": list(turn.get("process_anchor_labels", []) or [])[:24],
        "process_anchor_count": int(turn.get("process_anchor_count", 0) or 0),
        "avg_runtime_ms": float((turn.get("performance", {}) or {}).get("avg_runtime_ms", 0.0) or 0.0),
        "turn_id": turn.get("turn_id"),
    }


def _feedback_window_from_trace(trace: dict[str, Any]) -> dict[str, Any]:
    action_trace = dict((trace or {}).get("action", {}) or {})
    selected_actions = [
        dict(row)
        for row in list(action_trace.get("selected_actions", []) or [])[:6]
        if isinstance(row, dict)
    ]
    causal_window = dict(action_trace.get("causal_window", {}) or {})
    text_events = list(((trace.get("text_output", {}) or {}).get("recent_events", [])) or [])
    event_types = [str((event or {}).get("event_type", "") or "") for event in text_events if isinstance(event, dict)]
    action_ids = [str(row.get("action_id", "") or "") for row in selected_actions]
    return {
        "schema_id": "fresh300_feedback_window/v1",
        "tick_index": int(trace.get("tick_index", -1) or -1),
        "selected_actions": selected_actions,
        "causal_window": causal_window,
        "action_ids": action_ids,
        "text_event_types": event_types,
        "visible_text": str(((trace.get("text_output", {}) or {}).get("visible_text", "")) or ""),
        "commit_text": _commit_from_trace(trace),
    }


def _is_useful_feedback_window(window: dict[str, Any]) -> bool:
    action_ids = {str(action_id or "") for action_id in list(window.get("action_ids", []) or [])}
    event_types = {str(event_type or "") for event_type in list(window.get("text_event_types", []) or [])}
    text_actions = {"action::text_insert", "action::text_replace", "action::text_delete", "action::text_commit"}
    text_events = {"insert", "replace", "delete", "commit"}
    return bool(action_ids.intersection(text_actions) or event_types.intersection(text_events))


def run_turn_fast(app: FreeDialogueLabApp, session: Any, text: str, *, config: LabConfig) -> dict[str, Any]:
    with app._lock:
        session, job = app._prepare_turn_locked({"session_id": session.session_id, "text": text, "config_overrides": asdict(config)})
    frames: list[dict[str, Any]] = []
    feedback_windows: list[dict[str, Any]] = []
    commit_text = ""
    started = time.perf_counter()
    frame_start_index = len(session.frames)
    for frame, trace, event_commit, done in app._iter_turn_frames(
        session,
        text=str(job.get("text", "") or ""),
        image_bytes=None,
        audio_bytes=None,
        turn_id=str(job["turn_id"]),
        config=job["config"],
    ):
        frames.append(frame)
        feedback_window = _feedback_window_from_trace(trace)
        if _is_useful_feedback_window(feedback_window):
            feedback_windows.append(feedback_window)
        if event_commit and not commit_text:
            commit_text = event_commit
        with app._lock:
            session.frames.append(frame)
            if len(session.frames) > MAX_SESSION_FRAMES:
                overflow = len(session.frames) - MAX_SESSION_FRAMES
                session.frames = session.frames[overflow:]
                frame_start_index = max(0, frame_start_index - overflow)
            session.logs.extend(_session_rollup_logs(frame, offset=len(frames)))
            session.logs = session.logs[-320:]
            session.updated_at = time.time()
        if done:
            break
    committed = bool(commit_text)
    flush_trace = {}
    discard_trace = {}
    if session.runtime is not None:
        persistence_adapter = getattr(getattr(session.runtime, "memory", None), "_persistence", None)
        flusher = getattr(persistence_adapter, "flush", None)
        discard_pending = getattr(persistence_adapter, "discard_pending", None)
        if committed and callable(flusher):
            flush_trace = dict(flusher() or {})
        elif not committed and callable(discard_pending):
            discard_trace = dict(discard_pending(reason="free_dialogue_eval_no_commit") or {})
    process_anchor_labels = sorted(
        {
            str(anchor.get("sa_label", "") or "")
            for frame in frames
            for anchor in list(frame.get("process_anchors", []) or [])
            if isinstance(anchor, dict) and str(anchor.get("sa_label", "") or "")
        }
    )
    process_anchor_count = sum(len(list(frame.get("process_anchors", []) or [])) for frame in frames)
    with app._lock:
        session.frames = session.frames[:frame_start_index] + _strip_heavy_frames(frames)
        session.frames = session.frames[-MAX_SESSION_FRAMES:]
        if committed:
            session.messages.append({"role": "ap", "turn_id": job["turn_id"], "text": commit_text, "created_at": time.time(), "committed": True})
            session.logs.append(_log("info", "AP 已提交回复", turn_id=job["turn_id"], text_preview=commit_text[:80]))
        else:
            latest_draft = frames[-1]["draft"]["visible_text"] if frames else ""
            session.logs.append(_log("warn", "AP 本轮未提交，保留草稿与审计轨迹", turn_id=job["turn_id"], draft_preview=latest_draft[:80]))
        if flush_trace.get("flushed"):
            session.logs.append(_log("debug", "本轮记忆已写入本地持久化库", turn_id=job["turn_id"], flushed=flush_trace.get("flushed"), backend=flush_trace.get("backend")))
        if discard_trace.get("discarded"):
            session.logs.append(_log("debug", "未提交草稿未写入权威记忆库", turn_id=job["turn_id"], discarded=discard_trace.get("discarded"), reason=discard_trace.get("reason")))
        turn_record = {
            "turn_id": job["turn_id"],
            "input_text": str(job.get("text", "") or ""),
            "started_tick": int(job.get("start_tick", -1) or -1),
            "ended_tick": -1 if session.runtime is None else int(session.runtime.tick_index),
            "frame_count": len(frames),
            "committed": committed,
            "commit_text": commit_text,
            "process_anchor_labels": process_anchor_labels[:32],
            "process_anchor_count": int(process_anchor_count),
            "feedback_windows": feedback_windows[-16:],
            "config": asdict(job["config"]),
            "performance": _turn_performance_summary(frames, total_ms=(time.perf_counter() - started) * 1000.0, audit_reconstruct_ms=0.0),
            "boundary": app._boundary_flags(),
        }
        session.turns.append(turn_record)
        session.updated_at = time.time()
        app._save_session(session)
        app._write_index()
    return turn_record


def _demo_intervention(*, category: str, token: str = "", step: str, target_len: int, index: int = -1) -> dict[str, Any]:
    state_items = [
        {
            "sa_label": f"education_hint::free_dialogue_category::{category}",
            "display_text": f"自由对话课程:{category}",
            "family": "education_intervention",
            "source_type": "external_teacher",
            "real_energy": 0.32,
            "virtual_energy": 0.08,
            "cognitive_pressure": 0.12,
            "anchor_meta": {
                "schema_id": "free_dialogue_teacher_demo_context/v1",
                "category": category,
                "step": step,
                "target_len": int(target_len),
                "meaning": "category-level dialogue reply demonstration;not visible in teacher-off fresh bank",
            },
        },
        {
            "sa_label": "process_step::charwise_dialogue_demo",
            "display_text": "逐字回复示范",
            "family": "process_step",
            "source_type": "external_teacher",
            "real_energy": 0.24,
            "virtual_energy": 0.06,
            "cognitive_pressure": 0.10,
            "anchor_meta": {
                "schema_id": "free_dialogue_charwise_demo_step/v1",
                "category": category,
                "step": step,
                "char_index": int(index),
                "meaning": "teacher demonstrates low-grain text action, not a runtime answer macro",
            },
        },
    ]
    if step == "write" and token:
        biases = [
            {
                "action_id": "action::text_insert",
                "drive_delta": 2.4,
                "params": {
                    "token": token,
                    "reason": "teacher_on_charwise_free_dialogue_demo",
                    "cursor_hint": int(index),
                },
                "notes": [
                    "teacher_on_low_grain_text_action",
                    "one_character_only",
                    "not_used_in_teacher_off_fresh_bank",
                ],
            },
            {
                "action_id": "action::text_commit",
                "drive_delta": -1.10,
                "params": {"reason": "teacher_on_demo_not_finished_yet"},
                "notes": [
                    "teacher_on_process_boundary",
                    "unfinished_charwise_demo_should_not_commit",
                    "not_used_in_teacher_off_fresh_bank",
                ],
            }
        ]
    elif step == "reread_partial":
        biases = [
            {
                "action_id": "action::text_reread",
                "drive_delta": 1.35,
                "params": {"span": [0, target_len], "reason": "teacher_on_demo_reread_before_continue"},
                "notes": ["reread_before_next_character_teaching", "not_answer_route"],
            },
            {
                "action_id": "action::text_commit",
                "drive_delta": -1.10,
                "params": {"reason": "teacher_on_demo_not_finished_yet"},
                "notes": [
                    "teacher_on_process_boundary",
                    "unfinished_charwise_demo_should_not_commit",
                    "not_used_in_teacher_off_fresh_bank",
                ],
            },
        ]
    elif step == "delete_tail":
        delete_index = max(0, int(index))
        biases = [
            {
                "action_id": "action::text_delete",
                "drive_delta": 2.35,
                "params": {"span": [delete_index, delete_index + 1], "reason": "teacher_on_demo_remove_mismatched_tail"},
                "notes": [
                    "teacher_on_low_grain_text_revision",
                    "delete_only_current_mismatched_tail",
                    "not_used_in_teacher_off_fresh_bank",
                ],
            },
            {
                "action_id": "action::text_commit",
                "drive_delta": -1.10,
                "params": {"reason": "teacher_on_demo_not_finished_yet"},
                "notes": [
                    "teacher_on_process_boundary",
                    "unfinished_charwise_demo_should_not_commit",
                    "not_used_in_teacher_off_fresh_bank",
                ],
            },
        ]
    elif step == "reread":
        biases = [
            {
                "action_id": "action::text_reread",
                "drive_delta": 1.35,
                "params": {"span": [0, target_len], "reason": "teacher_on_demo_reread_before_commit"},
                "notes": ["reread_before_commit_teaching", "not_answer_route"],
            }
        ]
    elif step == "commit":
        biases = [
            {
                "action_id": "action::text_commit",
                "drive_delta": 1.55,
                "params": {"target_channel": "draft", "reason": "draft_teacher_on_demo_commit_after_reread"},
                "notes": ["commit_after_self_reread", "teacher_does_not_execute_commit_directly"],
            }
        ]
    else:
        biases = [
            {
                "action_id": "action::wait",
                "drive_delta": 0.18,
                "params": {"reason": "teacher_on_demo_settle_after_commit"},
                "notes": ["settle_after_demo"],
            }
        ]
    return {
        "schema_id": "education_intervention/v1",
        "source": "free_dialogue_fresh300_training",
        "teacher_kind": "category_charwise_demo",
        "goal": "teach reusable Chinese free-dialogue reply rhythm through low-grain actions",
        "state_items": state_items,
        "action_biases": biases,
        "feedback": {"reward": 0.18, "correctness": 0.16, "confidence": 0.86},
        "notes": ["external_teacher_not_ap_core", "teacher_on_phase_only", f"category={category}", f"step={step}"],
    }


def run_teacher_guided_demo(
    app: FreeDialogueLabApp,
    session: Any,
    *,
    category: str,
    prompt: str,
    target: str,
    config: LabConfig,
) -> dict[str, Any]:
    with app._lock:
        session, job = app._prepare_turn_locked({"session_id": session.session_id, "text": prompt, "config_overrides": asdict(config)})
    assert session.runtime is not None
    persistence_adapter = getattr(getattr(session.runtime, "memory", None), "_persistence", None)
    original_flush_limit = None
    adapter_config = getattr(persistence_adapter, "config", None)
    if adapter_config is not None and hasattr(adapter_config, "buffered_flush_limit"):
        original_flush_limit = int(getattr(adapter_config, "buffered_flush_limit", 0) or 0)
        # A guided demo is a single candidate learning episode. Do not let a
        # partially completed episode auto-flush before we know whether it
        # reached the target and committed.
        setattr(adapter_config, "buffered_flush_limit", max(original_flush_limit, 1_000_000))
    tokens = [char for char in str(target or "") if char]
    frames: list[dict[str, Any]] = []
    commit_text = ""
    started = time.perf_counter()
    frame_start_index = len(session.frames)
    max_ticks = max(int(config.max_ticks), len(tokens) * 7 + 24)
    post_commit_remaining = -1
    prior_text_event_type = ""
    complete_reread_seen = False
    for offset in range(max_ticks):
        tick_text = str(job.get("text", "") or "") if offset == 0 else ""
        if offset == 0:
            # Text actuator intentionally does not write draft characters in
            # the same tick that external text is being read. The first tick
            # therefore anchors the category/process state; charwise writing
            # starts on the next empty tick.
            intervention = _demo_intervention(category=category, step="settle", target_len=len(tokens))
        else:
            visible_text = str(session.runtime.text_actuator.visible_text() if session.runtime is not None else "")
            if visible_text and not target.startswith(visible_text):
                delete_index = max(0, len(visible_text) - 1)
                intervention = _demo_intervention(category=category, step="delete_tail", target_len=len(tokens), index=delete_index)
                complete_reread_seen = False
            elif visible_text == target:
                if complete_reread_seen or prior_text_event_type == "reread":
                    intervention = _demo_intervention(category=category, step="commit", target_len=len(tokens))
                else:
                    intervention = _demo_intervention(category=category, step="reread", target_len=len(tokens))
            elif prior_text_event_type == "insert" and visible_text:
                intervention = _demo_intervention(category=category, step="reread_partial", target_len=len(tokens))
            else:
                char_index = min(len(visible_text), len(tokens) - 1)
                intervention = _demo_intervention(category=category, token=tokens[char_index], step="write", target_len=len(tokens), index=char_index)
        runtime_started = time.perf_counter()
        trace = session.runtime.process_multimodal_tick(
            tick_text,
            memory_bootstrap=(offset == 0),
            trace_mode=config.trace_mode,
            education_interventions=intervention,
        )
        runtime_ms = (time.perf_counter() - runtime_started) * 1000.0
        frame = app._build_light_frame(session, trace=trace, turn_id=str(job["turn_id"]), offset=offset, runtime_ms=runtime_ms)
        frames.append(frame)
        event_commit = _commit_from_trace(trace)
        if event_commit and not commit_text:
            commit_text = event_commit
            post_commit_remaining = int(config.empty_ticks_after_commit)
        elif commit_text:
            post_commit_remaining -= 1
        text_events = [
            dict(event)
            for event in list((trace.get("text_output", {}) or {}).get("recent_events", []) or [])
            if isinstance(event, dict)
        ]
        if text_events:
            prior_text_event_type = str(text_events[-1].get("event_type", "") or "")
            if prior_text_event_type == "reread" and str(session.runtime.text_actuator.visible_text()) == target:
                complete_reread_seen = True
        with app._lock:
            session.frames.append(frame)
            if len(session.frames) > MAX_SESSION_FRAMES:
                overflow = len(session.frames) - MAX_SESSION_FRAMES
                session.frames = session.frames[overflow:]
                frame_start_index = max(0, frame_start_index - overflow)
            session.logs.extend(_session_rollup_logs(frame, offset=len(frames)))
            session.logs = session.logs[-320:]
            session.updated_at = time.time()
        if commit_text and post_commit_remaining <= 0:
            break
    committed = bool(commit_text)
    demo_success = bool(committed and commit_text == target)
    flush_trace = {}
    if demo_success:
        flusher = getattr(persistence_adapter, "flush", None)
        if callable(flusher):
            flush_trace = dict(flusher() or {})
    else:
        discarder = getattr(persistence_adapter, "discard_pending", None)
        if callable(discarder):
            flush_trace = dict(discarder(reason="teacher_guided_demo_failed_or_unclosed") or {})
    if adapter_config is not None and original_flush_limit is not None:
        setattr(adapter_config, "buffered_flush_limit", original_flush_limit)
    with app._lock:
        session.frames = session.frames[:frame_start_index] + _strip_heavy_frames(frames)
        session.frames = session.frames[-MAX_SESSION_FRAMES:]
        if committed:
            session.messages.append({"role": "ap", "turn_id": job["turn_id"], "text": commit_text, "created_at": time.time(), "committed": True, "teacher_guided_demo": True})
            session.logs.append(_log("info", "AP 完成教师逐字示范提交", turn_id=job["turn_id"], text_preview=commit_text[:80], category=category))
        else:
            latest_draft = frames[-1]["draft"]["visible_text"] if frames else ""
            session.logs.append(_log("warn", "教师逐字示范未闭合提交", turn_id=job["turn_id"], draft_preview=latest_draft[:80], category=category))
        if flush_trace.get("flushed"):
            session.logs.append(_log("debug", "教师示范记忆已写入本地持久化库", turn_id=job["turn_id"], flushed=flush_trace.get("flushed"), backend=flush_trace.get("backend")))
        elif not demo_success:
            session.logs.append(
                _log(
                    "warn",
                    "教师示范未达目标，丢弃未闭合持久化写入",
                    turn_id=job["turn_id"],
                    category=category,
                    discarded_snapshots=flush_trace.get("discarded_snapshots", 0),
                    backend=flush_trace.get("backend"),
                )
            )
        turn_record = {
            "turn_id": job["turn_id"],
            "input_text": str(job.get("text", "") or ""),
            "started_tick": int(job.get("start_tick", -1) or -1),
            "ended_tick": int(session.runtime.tick_index),
            "frame_count": len(frames),
            "committed": committed,
            "commit_text": commit_text,
            "teacher_guided_demo": True,
            "teacher_demo_category": category,
            "teacher_demo_target": target,
            "teacher_demo_success": demo_success,
            "config": asdict(job["config"]),
            "performance": _turn_performance_summary(frames, total_ms=(time.perf_counter() - started) * 1000.0, audit_reconstruct_ms=0.0),
            "boundary": {**app._boundary_flags(), "teacher_on_charwise_demo": True},
        }
        session.turns.append(turn_record)
        session.updated_at = time.time()
        app._save_session(session)
        app._write_index()
    return turn_record


def teach_categories(app: FreeDialogueLabApp, session: Any, categories: set[str], *, config: LabConfig, lesson_passes: int) -> list[dict[str, Any]]:
    turns: list[dict[str, Any]] = []
    for _ in range(max(0, int(lesson_passes))):
        for category in sorted(categories):
            for lesson in LESSONS.get(category, [])[:2]:
                turns.append(run_turn_fast(app, session, lesson, config=config))
    return turns


def demonstrate_categories(
    app: FreeDialogueLabApp,
    session: Any,
    categories: set[str],
    *,
    config: LabConfig,
    demo_passes: int,
    limit_per_category: int = 1,
    attempt_limit_per_category: int = 1,
) -> list[dict[str, Any]]:
    turns: list[dict[str, Any]] = []
    per_category_limit = max(1, int(limit_per_category))
    per_category_attempt_limit = max(1, int(attempt_limit_per_category))
    for pass_index in range(max(0, int(demo_passes))):
        for category in sorted(categories):
            demos = CATEGORY_REPLY_DEMOS.get(category, [])
            if not demos:
                continue
            success_count = 0
            attempt_count = 0
            for demo_index, target in enumerate(sorted(demos, key=lambda item: (len(item), item))):
                if attempt_count >= per_category_attempt_limit:
                    break
                attempt_count += 1
                demo_payload = app.new_session(f"teacher-demo {category} {pass_index + 1}-{demo_index + 1}")
                demo_session = app._sessions[demo_payload["session_id"]]
                prompt_rows = CATEGORY_DEMO_PROMPTS.get(category, [])
                prompt = prompt_rows[demo_index % len(prompt_rows)] if prompt_rows else f"请回应这个{category}类输入。"
                turn = run_teacher_guided_demo(app, demo_session, category=category, prompt=prompt, target=target, config=config)
                turn["teacher_demo_isolated_session_id"] = demo_session.session_id
                turns.append(turn)
                if turn.get("teacher_demo_success"):
                    success_count += 1
                if success_count >= per_category_limit:
                    break
    return turns


def _select_feedback_window(turn: dict[str, Any]) -> dict[str, Any]:
    windows = [dict(row) for row in list(turn.get("feedback_windows", []) or []) if isinstance(row, dict)]
    if not windows:
        return {}
    for predicate in (
        lambda row: "commit" in set(row.get("text_event_types", []) or []) or "action::text_commit" in set(row.get("action_ids", []) or []),
        lambda row: bool(set(row.get("action_ids", []) or []).intersection({"action::text_insert", "action::text_replace", "action::text_delete"})),
        lambda row: bool(set(row.get("text_event_types", []) or []).intersection({"insert", "replace", "delete"})),
        lambda row: True,
    ):
        for row in reversed(windows):
            if predicate(row):
                return row
    return windows[-1]


def _contextual_demo_target(case: dict[str, Any], result: dict[str, Any]) -> str:
    category = str(case.get("category", "") or result.get("category", "") or "")
    reply = str(result.get("reply", "") or "").strip()
    demos = list(CATEGORY_REPLY_DEMOS.get(category, []) or [])
    if not demos:
        return ""
    fragments = expected_fragments(category)
    ranked: list[tuple[int, int, str]] = []
    for demo in demos:
        text = str(demo or "").strip()
        if not text or text == reply:
            continue
        matched = sum(1 for fragment in fragments if fragment and fragment in text)
        ranked.append((-matched, len(text), text))
    if not ranked:
        return demos[0]
    ranked.sort()
    return ranked[0][2]


def apply_contextual_punishment(
    app: FreeDialogueLabApp,
    session: Any,
    *,
    case: dict[str, Any],
    result: dict[str, Any],
    turn: dict[str, Any],
    config: LabConfig,
) -> dict[str, Any]:
    if session.runtime is None:
        return {"schema_id": "fresh300_contextual_refinement_feedback/v1", "applied": False, "reason": "runtime_missing"}
    window = _select_feedback_window(turn)
    if not window:
        return {"schema_id": "fresh300_contextual_refinement_feedback/v1", "applied": False, "reason": "feedback_window_missing"}
    selected_actions = [dict(row) for row in list(window.get("selected_actions", []) or []) if isinstance(row, dict)]
    causal_window = dict(window.get("causal_window", {}) or {})
    setattr(
        session.runtime,
        "_pending_action_feedback",
        {
            "selected_actions": selected_actions,
            "feedback_context": {},
            "causal_window": causal_window,
        },
    )
    feedback_trace = session.runtime.queue_external_feedback(
        reward=0.0,
        punishment=0.64,
        correctness=0.0,
        confidence=1.0,
        source="fresh300_contextual_refinement",
        notes=[
            "teacher_on_contextual_refinement",
            "punish_wrong_winning_reply_in_this_context",
            "not_keyword_rule",
            "not_reply_blacklist",
            "next_eval_must_use_fresh_bank",
        ],
        target_turn_id=str(turn.get("turn_id", "") or ""),
        target_input_preview=str(case.get("input_text", "") or "")[:120],
        target_reply_preview=str(result.get("reply", "") or "")[:120],
        dialogue_category=str(case.get("category", "") or ""),
        failed_reasons=[str(reason) for reason in list(result.get("reasons", []) or [])[:8]],
        dominates_internal_prediction=True,
        feedback_scope="contextual_memory_only",
        feedback_kind="punish",
        feedback_repair_intent="context_specific_reply_boundary_refinement",
    )
    started = time.perf_counter()
    trace = session.runtime.process_multimodal_tick("", memory_bootstrap=False, trace_mode=config.trace_mode)
    runtime_ms = (time.perf_counter() - started) * 1000.0
    frame = app._build_light_frame(
        session,
        trace=trace,
        turn_id=f"{turn.get('turn_id', '')}-contextual-punish",
        offset=0,
        runtime_ms=runtime_ms,
    )
    flush_trace = {}
    persistence_adapter = getattr(getattr(session.runtime, "memory", None), "_persistence", None)
    flusher = getattr(persistence_adapter, "flush", None)
    if callable(flusher):
        flush_trace = dict(flusher() or {})
    with app._lock:
        session.frames.append(frame)
        session.frames = session.frames[-MAX_SESSION_FRAMES:]
        session.logs.append(
            _log(
                "info",
                "Fresh 失败样本已写入上下文惩罚反馈",
                turn_id=str(turn.get("turn_id", "") or ""),
                category=str(case.get("category", "") or ""),
                reply_preview=str(result.get("reply", "") or "")[:80],
            )
        )
        session.updated_at = time.time()
        app._save_session(session)
        app._write_index()
    return {
        "schema_id": "fresh300_contextual_refinement_feedback/v1",
        "applied": True,
        "case_id": case.get("case_id"),
        "category": case.get("category"),
        "target_turn_id": turn.get("turn_id"),
        "wrong_reply": result.get("reply"),
        "reasons": list(result.get("reasons", []) or []),
        "feedback_trace": feedback_trace,
        "feedback_tick": int(trace.get("tick_index", -1) or -1),
        "selected_action_ids": [str(row.get("action_id", "") or "") for row in selected_actions],
        "window_tick": int(window.get("tick_index", -1) or -1),
        "flush_trace": flush_trace,
        "policy": "teacher_on_feedback_uses_ap_action_outcome_chain;no_keyword_route;no_reply_blacklist",
    }


def refine_failed_results(
    app: FreeDialogueLabApp,
    session: Any,
    evaluated_rows: list[dict[str, Any]],
    *,
    config: LabConfig,
    passes: int,
) -> list[dict[str, Any]]:
    turns: list[dict[str, Any]] = []
    for pass_index in range(max(0, int(passes))):
        for row in evaluated_rows:
            result = dict(row.get("result", {}) or {})
            if result.get("passed"):
                continue
            case = dict(row.get("case", {}) or {})
            turn = dict(row.get("turn", {}) or {})
            punishment_turn = apply_contextual_punishment(
                app,
                session,
                case=case,
                result=result,
                turn=turn,
                config=config,
            )
            punishment_turn["contextual_refinement_pass"] = pass_index + 1
            turns.append(punishment_turn)
            target = _contextual_demo_target(case, result)
            if target:
                demo_payload = app.new_session(
                    f"contextual-refine {case.get('category','')} {case.get('case_id','')} pass {pass_index + 1}"
                )
                demo_session = app._sessions[demo_payload["session_id"]]
                demo_turn = run_teacher_guided_demo(
                    app,
                    demo_session,
                    category=str(case.get("category", "") or ""),
                    prompt=str(case.get("input_text", "") or ""),
                    target=target,
                    config=config,
                )
                demo_turn["contextual_refinement_pass"] = pass_index + 1
                demo_turn["contextual_refinement_target_for_case"] = case.get("case_id")
                demo_turn["contextual_refinement_wrong_reply"] = result.get("reply")
                turns.append(demo_turn)
    return turns


def _parse_category_filter(raw: str) -> set[str] | None:
    text = str(raw or "").strip()
    if not text:
        return None
    rows = {part.strip() for part in re.split(r"[,，;；\s]+", text) if part.strip()}
    return {row for row in rows if row in CASE_TEMPLATES}


def summarize_results(rows: list[dict[str, Any]]) -> dict[str, Any]:
    passed = sum(1 for row in rows if row.get("passed"))
    by_category: dict[str, dict[str, Any]] = {}
    reason_counts: dict[str, int] = {}
    for row in rows:
        category = str(row.get("category", "") or "")
        bucket = by_category.setdefault(category, {"total": 0, "passed": 0, "failed": 0})
        bucket["total"] += 1
        if row.get("passed"):
            bucket["passed"] += 1
        else:
            bucket["failed"] += 1
        for reason in list(row.get("reasons", []) or []):
            reason_counts[str(reason)] = reason_counts.get(str(reason), 0) + 1
    total = len(rows)
    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / max(1, total), 4),
        "by_category": by_category,
        "reason_counts": dict(sorted(reason_counts.items(), key=lambda item: (-item[1], item[0]))),
    }


def run_cycle(
    *,
    data_dir: Path,
    seed_memory_db: Path | None,
    teacher_demo_categories: set[str] | None,
    teacher_demo_limit_per_category: int,
    teacher_demo_attempt_limit_per_category: int,
    count: int,
    rounds: int,
    seed: int,
    max_ticks: int,
    empty_ticks_after_commit: int,
    lesson_passes: int,
    teacher_demo_passes: int,
    contextual_refinement_passes: int,
    reset: bool,
) -> dict[str, Any]:
    if reset and data_dir.exists():
        shutil.rmtree(data_dir)
    seed_memory_trace = _seed_memory_db(data_dir, seed_memory_db, force=reset)
    app = FreeDialogueLabApp(data_dir=data_dir)
    config = LabConfig(
        max_ticks=max_ticks,
        empty_ticks_after_commit=empty_ticks_after_commit,
        playback_interval_ms=100,
        warm_load_limit_per_kind=LabConfig().warm_load_limit_per_kind,
        trace_mode="summary",
        performance_profile="realtime",
        stop_on_commit=True,
        memory_persistence_enabled=True,
        image_input_enabled=True,
    ).normalized()
    app.update_config(asdict(config))
    bootstrap_payload = app.new_session(f"Fresh{count} 中文自由对话训练 bootstrap {int(time.time())}")
    session = app._sessions[bootstrap_payload["session_id"]]
    seen_path = data_dir / "seen_case_hashes.json"
    seen_hashes = _load_seen(seen_path)
    all_rounds: list[dict[str, Any]] = []
    categories_to_teach = set(teacher_demo_categories or set(CASE_TEMPLATES))
    demo_turns = demonstrate_categories(
        app,
        session,
        categories_to_teach,
        config=config,
        demo_passes=teacher_demo_passes,
        limit_per_category=teacher_demo_limit_per_category,
        attempt_limit_per_category=teacher_demo_attempt_limit_per_category,
    )
    teach_turns = teach_categories(app, session, categories_to_teach, config=config, lesson_passes=lesson_passes) if lesson_passes > 0 else []
    for round_index in range(max(1, int(rounds))):
        eval_payload = app.new_session(f"Fresh{count} teacher-off eval round {round_index + 1} {int(time.time())}")
        session = app._sessions[eval_payload["session_id"]]
        bank_seed = int(seed) + round_index
        bank = build_case_bank(seed=bank_seed, count=count, seen_hashes=seen_hashes)
        for case in bank:
            seen_hashes.add(str(case["hash"]))
        results: list[dict[str, Any]] = []
        evaluated_rows: list[dict[str, Any]] = []
        round_started = time.perf_counter()
        for case in bank:
            turn = run_turn_fast(app, session, str(case["input_text"]), config=config)
            result = score_reply(case, str(turn.get("commit_text", "") or ""), turn)
            results.append(result)
            evaluated_rows.append({"case": case, "turn": turn, "result": result})
        summary = summarize_results(results)
        failed_categories = {str(row.get("category", "") or "") for row in results if not row.get("passed")}
        remedial_turns: list[dict[str, Any]] = []
        if failed_categories and round_index + 1 < int(rounds):
            remedial_turns.extend(
                refine_failed_results(
                    app,
                    session,
                    evaluated_rows,
                    config=config,
                    passes=contextual_refinement_passes,
                )
            )
            remedial_turns.extend(
                demonstrate_categories(
                    app,
                    session,
                    failed_categories,
                    config=config,
                    demo_passes=1,
                    limit_per_category=teacher_demo_limit_per_category,
                    attempt_limit_per_category=teacher_demo_attempt_limit_per_category,
                )
            )
            remedial_turns.extend(
                teach_categories(
                    app,
                    session,
                    failed_categories,
                    config=config,
                    lesson_passes=max(0, int(lesson_passes)),
                )
            )
        all_rounds.append(
            {
                "round_index": round_index + 1,
                "seed": bank_seed,
                "bank": bank,
                "results": results,
                "summary": summary,
                "failed_categories": sorted(failed_categories),
                "duration_ms": round((time.perf_counter() - round_started) * 1000.0, 4),
                "remedial_turn_count_after_round": len(remedial_turns),
                "contextual_refinement_turn_count_after_round": sum(1 for turn in remedial_turns if str(turn.get("schema_id", "") or "").startswith("fresh300_contextual_refinement") or turn.get("contextual_refinement_target_for_case")),
            }
        )
    _save_seen(seen_path, seen_hashes)
    memory = app._memory_summary(session)
    payload = {
        "schema_id": SCHEMA_ID,
        "created_at": _iso_now(),
        "artifact_id": ARTIFACT_ID,
        "data_dir": str(data_dir),
        "session_id": session.session_id,
        "config": asdict(config),
        "pretest_lesson_turn_count": len(teach_turns),
        "teacher_demo_turn_count": len(demo_turns),
        "teacher_demo_success_count": sum(1 for turn in demo_turns if turn.get("teacher_demo_success")),
        "teacher_demo_categories": sorted(categories_to_teach),
        "teacher_demo_limit_per_category": int(teacher_demo_limit_per_category),
        "teacher_demo_attempt_limit_per_category": int(teacher_demo_attempt_limit_per_category),
        "contextual_refinement_passes": int(contextual_refinement_passes),
        "contextual_refinement_turn_count": sum(
            int(round_payload.get("contextual_refinement_turn_count_after_round", 0) or 0)
            for round_payload in all_rounds
        ),
        "seed_memory": seed_memory_trace,
        "rounds": all_rounds,
        "latest_summary": all_rounds[-1]["summary"] if all_rounds else {},
        "memory_persistence": memory,
        "boundary": {
            **app._boundary_flags(),
            "judge_has_category_fragments": True,
            "judge_visible_to_student": False,
            "teacher_demo_visible_in_teacher_off_eval": False,
            "teacher_demo_low_grain_char_actions": True,
            "teacher_demo_isolated_sessions": True,
            "teacher_off_eval_session_warm_loaded_after_demo": True,
            "teacher_off_eval_uses_runtime_process_anchors": True,
            "runtime_process_anchors_answer_payload": False,
            "runtime_process_anchors_category_labels": False,
            "runtime_process_anchors_hard_reply_route": False,
            "failed_teacher_demo_persisted_as_positive_sample": False,
            "contextual_refinement_uses_failed_context_teacher_on": bool(int(contextual_refinement_passes) > 0),
            "remedial_lessons_reuse_failed_exact_inputs": bool(int(contextual_refinement_passes) > 0),
            "fresh_bank_exact_input_reuse": False,
        },
        "stage_loop": {
            "design": "全新中文日常/开放输入，按类别覆盖问候、身份、未知、情绪、任务澄清、教学记忆、数学、桌面、噪声、重复、风格、时间。",
            "review": "评分器只在外部审计使用；AP 只见自然语言输入和补习课；不使用关键词回复路由、正则答案路由、整句宏或隐藏求解器。",
            "landing": "通过 FreeDialogueLabApp + APV21Runtime 真实 tick 跑，SQLite 本地库持久化。",
            "acceptance": "目标是新 bank 首次 300/300；失败后按主题补课，下一轮必须换全新 bank。",
            "summary": "本轮报告只声明实际通过数，不把补习后旧题重测当作通过。",
        },
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / "free_dialogue_fresh300_training_report.json"
    html_path = REPORT_DIR / "OpenWorld_FreeDialogueFresh300_Training.html"
    _write_json(json_path, payload)
    html_path.write_text(render_html(payload), encoding="utf-8")
    payload["output_paths"] = {"json": str(json_path), "html": str(html_path)}
    return payload


def render_html(payload: dict[str, Any]) -> str:
    rounds = list(payload.get("rounds", []) or [])
    latest = dict(payload.get("latest_summary", {}) or {})
    examples = []
    failures = []
    if rounds:
        for row in list(rounds[-1].get("results", []) or []):
            if row.get("passed") and len(examples) < 8:
                examples.append(row)
            if not row.get("passed") and len(failures) < 12:
                failures.append(row)
    category_rows = "".join(
        f"<tr><td>{html_escape(category)}</td><td>{bucket.get('passed',0)}/{bucket.get('total',0)}</td><td>{bucket.get('failed',0)}</td></tr>"
        for category, bucket in sorted(dict(latest.get("by_category", {}) or {}).items())
    )
    example_cards = "".join(
        f"<article><b>{html_escape(row.get('category',''))}</b><p>用户：{html_escape(row.get('input_text',''))}</p><p>AP：{html_escape(row.get('reply',''))}</p><p class='ok'>通过点：{html_escape('、'.join(row.get('matched_fragments', []) or ['基础合理']))}</p></article>"
        for row in examples
    )
    failure_cards = "".join(
        f"<article><b>{html_escape(row.get('category',''))}</b><p>用户：{html_escape(row.get('input_text',''))}</p><p>AP：{html_escape(row.get('reply',''))}</p><p class='bad'>失败原因：{html_escape('、'.join(row.get('reasons', []) or []))}</p></article>"
        for row in failures
    )
    memory = dict(payload.get("memory_persistence", {}) or {})
    boundary = dict(payload.get("boundary", {}) or {})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>AP 自由对话 Fresh300 训练报告</title>
<style>
body{{font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0;background:#f7f7f4;color:#1f2933}}
header{{padding:28px 36px;background:#263238;color:white}}
main{{padding:24px 36px;max-width:1180px;margin:auto}}
section{{margin:18px 0;padding:18px 20px;background:white;border:1px solid #d9ded8;border-radius:8px}}
.metric{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}}
.metric div{{padding:14px;background:#eef4f2;border-radius:6px}}
.metric b{{display:block;font-size:24px}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #e5e7eb;padding:8px;text-align:left}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}
article{{border:1px solid #e1e4df;border-radius:6px;padding:12px;background:#fbfbf8}}
.ok{{color:#2f6f4e}}.bad{{color:#9f3a38}}
code{{background:#eef2f7;padding:1px 4px;border-radius:4px}}
</style>
</head>
<body>
<header><h1>AP 自由对话 Fresh300 训练报告</h1><p>设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告展示页</p></header>
<main>
<section class="metric">
<div><span>最新轮通过</span><b>{int(latest.get('passed',0))}/{int(latest.get('total',0))}</b></div>
<div><span>通过率</span><b>{float(latest.get('pass_rate',0.0))*100:.1f}%</b></div>
  <div><span>逐字示范 turn</span><b>{int(payload.get('teacher_demo_turn_count',0))}</b></div>
  <div><span>成功示范</span><b>{int(payload.get('teacher_demo_success_count',0))}</b></div>
  <div><span>上下文奖惩细化</span><b>{int(payload.get('contextual_refinement_turn_count',0))}</b></div>
  <div><span>自然说明 turn</span><b>{int(payload.get('pretest_lesson_turn_count',0))}</b></div>
  <div><span>本地持久化</span><b>{html_escape(str(memory.get('backend','')))}</b></div>
</section>
<section><h2>边界</h2><p>student-side LLM: <code>{boundary.get('student_side_llm')}</code>；答案表: <code>{boundary.get('answer_table_lookup')}</code>；正则答案路由: <code>{boundary.get('regex_answer_route')}</code>；整句宏: <code>{boundary.get('full_sentence_macro')}</code>；隐藏求解器: <code>{boundary.get('hidden_solver')}</code>。</p></section>
<section><h2>奖惩细化说明</h2><p>失败样本只在 teacher-on 补习阶段用于绑定上下文负反馈和低粒度逐字示范；下一轮验收必须换全新 bank，不把补习过的原题重测当作 Fresh 通过。反馈写入 AP 行动后果链路，不是关键词规则、回复黑名单或整句宏。</p></section>
<section><h2>类别结果</h2><table><thead><tr><th>类别</th><th>通过</th><th>失败</th></tr></thead><tbody>{category_rows}</tbody></table></section>
<section><h2>优秀样例</h2><div class="cards">{example_cards or '<p>暂无通过样例。</p>'}</div></section>
<section><h2>失败样例</h2><div class="cards">{failure_cards or '<p>本轮没有失败样例。</p>'}</div></section>
<section><h2>下一步</h2><p>如果不是 300/300，应按失败主题补课，然后换全新 seed 生成下一轮 bank；不能用同一批原题重测来宣称通过。</p></section>
</main>
</body>
</html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Run APV2.1 Free Dialogue Fresh300 training/evaluation cycle.")
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--seed", type=int, default=2026061201)
    parser.add_argument("--max-ticks", type=int, default=48)
    parser.add_argument("--empty-ticks-after-commit", type=int, default=6)
    parser.add_argument("--lesson-passes", type=int, default=0)
    parser.add_argument("--teacher-demo-passes", type=int, default=1)
    parser.add_argument("--teacher-demo-categories", type=str, default="")
    parser.add_argument("--teacher-demo-limit-per-category", type=int, default=1)
    parser.add_argument("--teacher-demo-attempt-limit-per-category", type=int, default=1)
    parser.add_argument("--contextual-refinement-passes", type=int, default=1)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--seed-memory-db", type=Path, default=DEFAULT_SEED_MEMORY_DB)
    parser.add_argument("--no-seed-memory-db", action="store_true")
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    payload = run_cycle(
        data_dir=Path(args.data_dir),
        seed_memory_db=None if bool(args.no_seed_memory_db) else Path(args.seed_memory_db),
        teacher_demo_categories=_parse_category_filter(str(args.teacher_demo_categories or "")),
        teacher_demo_limit_per_category=max(1, int(args.teacher_demo_limit_per_category)),
        teacher_demo_attempt_limit_per_category=max(1, int(args.teacher_demo_attempt_limit_per_category)),
        count=max(1, int(args.count)),
        rounds=max(1, int(args.rounds)),
        seed=int(args.seed),
        max_ticks=max(1, int(args.max_ticks)),
        empty_ticks_after_commit=max(0, int(args.empty_ticks_after_commit)),
        lesson_passes=max(0, int(args.lesson_passes)),
        teacher_demo_passes=max(0, int(args.teacher_demo_passes)),
        contextual_refinement_passes=max(0, int(args.contextual_refinement_passes)),
        reset=bool(args.reset),
    )
    print(json.dumps({k: payload[k] for k in ("schema_id", "created_at", "latest_summary", "output_paths", "data_dir") if k in payload}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
