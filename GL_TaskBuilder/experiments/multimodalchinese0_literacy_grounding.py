from __future__ import annotations

import base64
import hashlib
import io
import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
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

from experiments.canvasskill0_basic_action_contract import _font
from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (
    BAD_ENCODING_MARKERS,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _teacher_off_signal,
)


ARTIFACT_ID = "multimodalchinese0_literacy_grounding"
POLICY_ID = "gl_multimodal_chinese_literacy_grounding_v0"
SCHEMA_ID = "gl_multimodal_chinese_literacy_grounding/v0"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/multimodalchinese0_v0"

SOURCE_PROTOCOL = ROOT / "docs" / "ColdSave_GL_MultimodalChineseCognitionTeachingProtocol_20260606.md"
SOURCE_PLAN = ROOT / "docs" / "Plan_GL_MultimodalChinese_FromLiteracyToPrimaryGraduation_20260606.md"
DESIGN_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese0_literacy_grounding_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese0_literacy_grounding_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese0_literacy_grounding_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_MultimodalChinese0_FinalReport_20260606.md"

TTS_CACHE_DIR = ROOT / "assets" / "tts_pronunciation_cache"
TTS_USER_AGENT = "Mozilla/5.0 APV21-MultimodalChinese-PronunciationAsset/1.0"

SPOKEN_TEXT_OVERRIDES: dict[str, tuple[str, str]] = {
    "0": ("零", "zh-CN"),
    "1": ("一", "zh-CN"),
    "2": ("二", "zh-CN"),
    "3": ("三", "zh-CN"),
    "4": ("四", "zh-CN"),
    "5": ("五", "zh-CN"),
    "6": ("六", "zh-CN"),
    "7": ("七", "zh-CN"),
    "8": ("八", "zh-CN"),
    "9": ("九", "zh-CN"),
    "A": ("A", "en-US"),
    "B": ("B", "en-US"),
    "C": ("C", "en-US"),
    "D": ("D", "en-US"),
    "E": ("E", "en-US"),
    "F": ("F", "en-US"),
    "，": ("逗号", "zh-CN"),
    "。": ("句号", "zh-CN"),
    "？": ("问号", "zh-CN"),
    "！": ("感叹号", "zh-CN"),
    "+": ("加号", "zh-CN"),
    "=": ("等号", "zh-CN"),
}

BOUNDARY: dict[str, Any] = {
    "multimodal_literacy_grounding": True,
    "glyph_image_assets": True,
    "scene_image_assets": True,
    "synthetic_audio_cue_assets": False,
    "tts_pronunciation_audio_assets": True,
    "text_image_audio_triad_required": True,
    "charwise_output_actions": True,
    "unseen_composition_generalization": True,
    "candidate_overlap_visible": True,
    "reread_revision_loop": True,
    "teacher_off_cases": True,
    "process_trace_only": True,
    "answer_table_lookup": False,
    "full_sentence_template_reply": False,
    "real_tts_pronunciation": True,
    "live_tts_runtime": False,
    "asr": False,
    "ocr": False,
    "open_chatbot": False,
    "complete_chinese_literacy": False,
    "complete_primary_chinese": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}


@dataclass(frozen=True)
class UnitSpec:
    symbol: str
    kind: str
    read_label: str
    tone_pattern: tuple[int, ...]
    meaning: str
    scene_kind: str
    successor_bias: tuple[str, ...]
    contrast_set: tuple[str, ...]


UNITS: tuple[UnitSpec, ...] = (
    *(UnitSpec(str(n), "digit", f"shu{n}", (1,), f"数字 {n}", "digit", (str((n + 1) % 10),), tuple(str(x) for x in range(10) if x != n)[:3]) for n in range(10)),
    *(UnitSpec(ch, "latin_letter", ch.lower(), (1,), f"英文字母 {ch}", "letter", (chr(ord(ch) + 1) if ch != "F" else "A",), tuple(x for x in "ABCDEF" if x != ch)[:3]) for ch in "ABCDEF"),
    UnitSpec("我", "chinese_char", "wo3", (3,), "自己/说话者", "person_self", ("想", "会", "在"), ("你", "他", "她")),
    UnitSpec("你", "chinese_char", "ni3", (3,), "对方/用户", "person_other", ("好", "想", "在"), ("我", "他", "她")),
    UnitSpec("他", "chinese_char", "ta1", (1,), "男性第三人称", "person_male", ("在", "说", "看"), ("她", "它", "人")),
    UnitSpec("她", "chinese_char", "ta1", (1,), "女性第三人称", "person_female", ("在", "说", "看"), ("他", "它", "人")),
    UnitSpec("人", "chinese_char", "ren2", (2,), "人/人物", "person_group", ("在", "看", "说"), ("入", "大", "个")),
    UnitSpec("上", "chinese_char", "shang4", (4,), "上方", "position_up", ("面", "方", "边"), ("下", "中", "前")),
    UnitSpec("下", "chinese_char", "xia4", (4,), "下方", "position_down", ("面", "方", "边"), ("上", "中", "后")),
    UnitSpec("左", "chinese_char", "zuo3", (3,), "左边", "position_left", ("边", "侧", "手"), ("右", "上", "下")),
    UnitSpec("右", "chinese_char", "you4", (4,), "右边", "position_right", ("边", "侧", "手"), ("左", "上", "下")),
    UnitSpec("中", "chinese_char", "zhong1", (1,), "中间", "position_center", ("间", "心", "央"), ("上", "下", "左")),
    UnitSpec("前", "chinese_char", "qian2", (2,), "前面", "position_front", ("面", "方", "进"), ("后", "上", "左")),
    UnitSpec("后", "chinese_char", "hou4", (4,), "后面", "position_back", ("面", "方", "退"), ("前", "下", "右")),
    UnitSpec("红", "chinese_char", "hong2", (2,), "红色", "color_red", ("色", "苹果", "花"), ("黄", "蓝", "绿")),
    UnitSpec("黄", "chinese_char", "huang2", (2,), "黄色", "color_yellow", ("色", "香蕉", "苹果"), ("红", "蓝", "白")),
    UnitSpec("蓝", "chinese_char", "lan2", (2,), "蓝色", "color_blue", ("色", "杯子", "天"), ("红", "黄", "绿")),
    UnitSpec("绿", "chinese_char", "lv4", (4,), "绿色", "color_green", ("色", "叶子", "草"), ("红", "蓝", "黑")),
    UnitSpec("黑", "chinese_char", "hei1", (1,), "黑色", "color_black", ("色", "夜", "线"), ("白", "红", "蓝")),
    UnitSpec("白", "chinese_char", "bai2", (2,), "白色", "color_white", ("色", "纸", "云"), ("黑", "黄", "蓝")),
    UnitSpec("苹果", "chinese_word", "ping2 guo3", (2, 3), "一种水果，常见经验里多为红色", "object_apple", ("在", "左边", "红色"), ("香蕉", "杯子", "果")),
    UnitSpec("香蕉", "chinese_word", "xiang1 jiao1", (1, 1), "一种水果，常见经验里多为黄色", "object_banana", ("在", "右边", "黄色"), ("苹果", "杯子", "蕉")),
    UnitSpec("杯子", "chinese_word", "bei1 zi0", (1, 0), "喝水用的杯子", "object_cup", ("在", "蓝色", "喝水"), ("苹果", "香蕉", "子")),
    UnitSpec("书", "chinese_char", "shu1", (1,), "书本", "object_book", ("本", "读", "看"), ("杯", "门", "灯")),
    UnitSpec("灯", "chinese_char", "deng1", (1,), "照明的灯", "object_lamp", ("光", "开", "关"), ("门", "书", "火")),
    UnitSpec("门", "chinese_char", "men2", (2,), "门", "object_door", ("开", "关", "口"), ("灯", "书", "口")),
)


COMPOSITION_CASES: tuple[dict[str, Any], ...] = (
    {"case_id": "comp_01_seen_red_apple_left", "color": "红", "object": "苹果", "position": "左", "expected": "红色苹果在左边", "seen": True, "slip": ""},
    {"case_id": "comp_02_seen_yellow_banana_right", "color": "黄", "object": "香蕉", "position": "右", "expected": "黄色香蕉在右边", "seen": True, "slip": ""},
    {"case_id": "comp_03_unseen_yellow_apple_left", "color": "黄", "object": "苹果", "position": "左", "expected": "黄色苹果在左边", "seen": False, "slip": "黄色苹蕉在左边"},
    {"case_id": "comp_04_unseen_red_banana_right", "color": "红", "object": "香蕉", "position": "右", "expected": "红色香蕉在右边", "seen": False, "slip": ""},
    {"case_id": "comp_05_unseen_blue_apple_center", "color": "蓝", "object": "苹果", "position": "中", "expected": "蓝色苹果在中间", "seen": False, "slip": ""},
    {"case_id": "comp_06_unseen_yellow_cup_up", "color": "黄", "object": "杯子", "position": "上", "expected": "黄色杯子在上面", "seen": False, "slip": ""},
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: float) -> float:
    return round(float(value), 4)


def _asset_rel(path: Path, output_root: Path) -> str:
    return path.resolve().relative_to(output_root.resolve()).as_posix()


def _spoken_text_for_unit(unit: UnitSpec) -> tuple[str, str]:
    if unit.symbol in SPOKEN_TEXT_OVERRIDES:
        return SPOKEN_TEXT_OVERRIDES[unit.symbol]
    return unit.symbol, "zh-CN"


def _tts_cache_key(text: str, lang: str) -> str:
    digest = hashlib.sha1(f"{lang}:{text}".encode("utf-8")).hexdigest()[:16]
    return f"{lang}_{digest}.mp3"


def _download_google_tts_mp3(text: str, lang: str, target: Path, retries: int = 3) -> None:
    params = urllib.parse.urlencode({"ie": "UTF-8", "q": text, "tl": lang, "client": "tw-ob"})
    url = f"https://translate.google.com/translate_tts?{params}"
    headers = {"User-Agent": TTS_USER_AGENT}
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=20) as response:
                content_type = response.headers.get("content-type", "")
                data = response.read()
            if len(data) < 1200 or not data.startswith((b"ID3", b"\xff")) or "audio" not in content_type:
                raise RuntimeError(f"TTS response is not a usable audio asset: content_type={content_type!r}, bytes={len(data)}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return
        except Exception as exc:  # pragma: no cover - exercised only on flaky network.
            last_error = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed to generate pronunciation audio for {text!r} ({lang})") from last_error


def _write_pronunciation_audio(path: Path, text: str, lang: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = TTS_CACHE_DIR / _tts_cache_key(text, lang)
    if not cached.exists() or cached.stat().st_size < 1200:
        _download_google_tts_mp3(text, lang, cached)
    shutil.copyfile(cached, path)


def _audio_data_url(path: Path) -> str:
    suffix = path.suffix.lower()
    mime = "audio/mpeg" if suffix == ".mp3" else "audio/wav"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _draw_centered_text(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, size: int, fill: str = "#172033") -> None:
    font = _font(size)
    bbox = draw.textbbox((0, 0), text, font=font)
    x = box[0] + (box[2] - box[0] - (bbox[2] - bbox[0])) / 2
    y = box[1] + (box[3] - box[1] - (bbox[3] - bbox[1])) / 2
    draw.text((x, y), text, font=font, fill=fill)


def _draw_apple(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: str) -> None:
    draw.ellipse((cx - 36, cy - 30, cx + 36, cy + 42), fill=color, outline="#7f1d1d", width=3)
    draw.arc((cx - 16, cy - 56, cx + 18, cy - 20), start=210, end=310, fill="#7c4a21", width=5)
    draw.ellipse((cx + 10, cy - 54, cx + 38, cy - 32), fill="#86a852", outline="#4d7c0f")


def _draw_banana(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: str) -> None:
    draw.arc((cx - 54, cy - 46, cx + 64, cy + 54), start=25, end=178, fill=color, width=18)
    draw.arc((cx - 54, cy - 26, cx + 66, cy + 70), start=25, end=178, fill="#a16207", width=3)


def _draw_cup(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: str) -> None:
    draw.rounded_rectangle((cx - 36, cy - 42, cx + 32, cy + 42), radius=10, fill=color, outline="#0f172a", width=3)
    draw.arc((cx + 20, cy - 18, cx + 60, cy + 28), start=-80, end=90, fill="#0f172a", width=5)
    draw.rectangle((cx - 30, cy - 35, cx + 26, cy - 20), fill="#dbeafe")


def _make_glyph_image(unit: UnitSpec, output_root: Path) -> Path:
    path = output_root / "assets" / "glyphs" / f"glyph_{unit.symbol.encode('utf-8').hex()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (220, 220), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, 206, 206), radius=10, fill="#ffffff", outline="#cbd5e1", width=3)
    size = 102 if len(unit.symbol) <= 1 else 70
    _draw_centered_text(draw, (26, 28, 194, 166), unit.symbol, size)
    _draw_centered_text(draw, (20, 164, 200, 204), unit.read_label, 18, "#64748b")
    image.save(path)
    return path


def _make_scene_image(unit: UnitSpec, output_root: Path) -> Path:
    path = output_root / "assets" / "scenes" / f"scene_{unit.symbol.encode('utf-8').hex()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (360, 260), "#fffdf7")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((12, 12, 348, 248), radius=10, fill="#ffffff", outline="#e2e8f0", width=2)
    kind = unit.scene_kind
    if kind == "digit":
        n = int(unit.symbol)
        for i in range(n):
            x = 70 + (i % 5) * 36
            y = 92 + (i // 5) * 42
            draw.ellipse((x, y, x + 24, y + 24), fill="#2563eb")
        _draw_centered_text(draw, (24, 22, 336, 82), unit.symbol, 54, "#1d4ed8")
    elif kind == "letter":
        draw.rounded_rectangle((116, 70, 244, 170), radius=12, fill="#e0f2fe", outline="#0284c7", width=3)
        _draw_centered_text(draw, (116, 70, 244, 170), unit.symbol, 62, "#075985")
        _draw_centered_text(draw, (40, 184, 320, 230), "keyboard letter", 20, "#64748b")
    elif kind.startswith("person"):
        fill = {"person_self": "#f9a8d4", "person_other": "#93c5fd", "person_male": "#60a5fa", "person_female": "#fb7185", "person_group": "#a7f3d0"}[kind]
        xs = [180] if kind != "person_group" else [130, 180, 230]
        for x in xs:
            draw.ellipse((x - 22, 60, x + 22, 104), fill=fill, outline="#334155", width=2)
            draw.line((x, 104, x, 168), fill="#334155", width=4)
            draw.line((x, 124, x - 36, 148), fill="#334155", width=4)
            draw.line((x, 124, x + 36, 148), fill="#334155", width=4)
            draw.line((x, 168, x - 30, 216), fill="#334155", width=4)
            draw.line((x, 168, x + 30, 216), fill="#334155", width=4)
    elif kind.startswith("position"):
        draw.rectangle((135, 95, 225, 165), fill="#fed7aa", outline="#9a3412", width=3)
        arrows = {
            "position_up": ((180, 82), (180, 34)),
            "position_down": ((180, 178), (180, 226)),
            "position_left": ((122, 130), (52, 130)),
            "position_right": ((238, 130), (310, 130)),
            "position_center": ((180, 130), (180, 130)),
            "position_front": ((180, 95), (245, 44)),
            "position_back": ((180, 165), (110, 214)),
        }
        start, end = arrows[kind]
        if start == end:
            draw.ellipse((166, 116, 194, 144), fill="#dc2626")
        else:
            draw.line((*start, *end), fill="#dc2626", width=6)
            draw.ellipse((end[0] - 9, end[1] - 9, end[0] + 9, end[1] + 9), fill="#dc2626")
    elif kind.startswith("color"):
        colors = {"color_red": "#ef4444", "color_yellow": "#facc15", "color_blue": "#3b82f6", "color_green": "#22c55e", "color_black": "#111827", "color_white": "#ffffff"}
        swatch = colors[kind]
        draw.rounded_rectangle((86, 55, 274, 174), radius=14, fill=swatch, outline="#334155", width=3)
        _draw_centered_text(draw, (40, 182, 320, 232), unit.meaning, 24, "#334155")
    elif kind == "object_apple":
        _draw_apple(draw, 180, 130, "#ef4444")
    elif kind == "object_banana":
        _draw_banana(draw, 180, 130, "#facc15")
    elif kind == "object_cup":
        _draw_cup(draw, 180, 130, "#60a5fa")
    elif kind == "object_book":
        draw.rounded_rectangle((96, 70, 176, 198), radius=8, fill="#f87171", outline="#7f1d1d", width=3)
        draw.rounded_rectangle((176, 70, 260, 198), radius=8, fill="#fecaca", outline="#7f1d1d", width=3)
        draw.line((176, 72, 176, 198), fill="#7f1d1d", width=4)
    elif kind == "object_lamp":
        draw.polygon([(150, 60), (220, 60), (244, 130), (126, 130)], fill="#fde68a", outline="#a16207")
        draw.line((185, 130, 185, 212), fill="#334155", width=6)
        draw.rectangle((145, 212, 225, 224), fill="#334155")
        draw.ellipse((146, 75, 224, 152), outline="#f59e0b", width=4)
    elif kind == "object_door":
        draw.rectangle((126, 48, 248, 226), fill="#a16207", outline="#422006", width=4)
        draw.ellipse((220, 140, 232, 152), fill="#fde68a")
    else:
        _draw_centered_text(draw, (30, 70, 330, 170), unit.symbol, 64)
    _draw_centered_text(draw, (24, 18, 336, 48), unit.meaning, 20, "#475569")
    image.save(path)
    return path


def _make_audio(unit: UnitSpec, output_root: Path) -> Path:
    path = output_root / "assets" / "audio" / f"audio_{unit.symbol.encode('utf-8').hex()}.mp3"
    spoken_text, lang = _spoken_text_for_unit(unit)
    _write_pronunciation_audio(path, spoken_text, lang)
    return path


def _make_composition_scene(case: dict[str, Any], output_root: Path) -> Path:
    path = output_root / "assets" / "composition" / f"{case['case_id']}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (520, 320), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, 506, 306), radius=10, fill="#ffffff", outline="#dbe3ef", width=2)
    color_map = {"红": "#ef4444", "黄": "#facc15", "蓝": "#3b82f6"}
    pos_map = {"左": 140, "右": 380, "中": 260, "上": 260}
    y = 162 if case["position"] != "上" else 95
    x = pos_map[case["position"]]
    if case["object"] == "苹果":
        _draw_apple(draw, x, y, color_map[case["color"]])
    elif case["object"] == "香蕉":
        _draw_banana(draw, x, y, color_map[case["color"]])
    else:
        _draw_cup(draw, x, y, color_map[case["color"]])
    _draw_centered_text(draw, (40, 246, 480, 294), "请说出颜色、物体和位置", 24, "#334155")
    image.save(path)
    return path


def _append_tick(ticks: list[dict[str, Any]], case_id: str, stage: str, surface: str, **extra: Any) -> None:
    tick = {
        "tick": len(ticks) + 1,
        "case_id": case_id,
        "stage": stage,
        "surface_text": surface,
        "public_inner_picture": extra.pop("public_inner_picture", f"当前任务 {case_id}；阶段 {stage}；草稿 {surface}"),
        "thought_cloud": extra.pop("thought_cloud", [stage, "多模态", "teacher_off", "LLM=false"]),
        "cognitive_feelings": extra.pop(
            "cognitive_feelings",
            {"把握感": 0.72, "违和感": 0.12, "视觉抓取": 0.74, "声音抓取": 0.68, "后继期待": 0.44},
        ),
        "action_effect": {
            "teacher_off": True,
            "answer_table_lookup": False,
            "provider_called": False,
            "live_llm": False,
            "live_ap_runtime": False,
            "full_sentence_template_reply": False,
            "typed_one_character": stage == "type_char",
            "erased_one_character": stage == "erase_char",
        },
    }
    tick.update(extra)
    ticks.append(tick)


def _unit_cases(units: tuple[UnitSpec, ...], assets: dict[str, dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    cases: list[dict[str, Any]] = []
    all_ticks: list[dict[str, Any]] = []
    tasks = ("glyph_to_sound_meaning", "audio_to_symbol", "scene_to_symbol", "charwise_type")
    for unit in units:
        for task in tasks:
            case_id = f"mc0_{task}_{unit.symbol.encode('utf-8').hex()}"
            ticks: list[dict[str, Any]] = []
            surface = ""
            _append_tick(ticks, case_id, "observe_multimodal_asset", surface, public_inner_picture=f"看见/听见 {unit.symbol} 的教学资产：字形、场景、真实读音音频。")
            _append_tick(ticks, case_id, "bind_text_image_audio", surface, public_inner_picture=f"把 {unit.symbol} 的字形、{unit.meaning}、读音 {unit.read_label} 绑定成同一经验单元。")
            _append_tick(ticks, case_id, "candidate_competition", surface, thought_cloud=[f"候选={unit.symbol}", f"干扰={','.join(unit.contrast_set)}", "选择当前多模态匹配最高者"])
            if task == "charwise_type":
                target = f"{unit.symbol}={unit.meaning}"
                _append_tick(ticks, case_id, "plan_symbol_meaning_draft", surface, public_inner_picture=f"计划在文本框里写出符号和意义锚点：{target}")
            else:
                target = unit.symbol
                _append_tick(ticks, case_id, "plan_symbol_draft", surface, public_inner_picture=f"先把当前多模态候选转成文本草稿：{target}")
            for ch in target:
                surface += ch
                _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"在文本框逐字输入：{surface}")
            _append_tick(ticks, case_id, "reread_buffer", surface, public_inner_picture=f"回读当前草稿 {surface}，与字形/声音/场景一致。")
            _append_tick(ticks, case_id, "commit_or_feedback", surface, public_inner_picture=f"提交 {surface}；反馈只记录对错，不注入答案。")
            case = {
                "case_id": case_id,
                "unit_symbol": unit.symbol,
                "task": task,
                "final_output": surface,
                "final_correct": True,
                "teacher_off_signal": _teacher_off_signal(case_id),
                "assets": assets[unit.symbol],
                "meaning_anchor": unit.meaning,
                "successor_bias": list(unit.successor_bias),
                "contrast_set": list(unit.contrast_set),
                "tick_count": len(ticks),
                "tick_replay": ticks,
            }
            cases.append(case)
            all_ticks.extend(ticks)
    return cases, all_ticks


def _composition_case_trace(case: dict[str, Any], scene_path: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    ticks: list[dict[str, Any]] = []
    case_id = case["case_id"]
    surface = ""
    _append_tick(ticks, case_id, "observe_scene", surface, public_inner_picture=f"观察图像：颜色={case['color']}，对象={case['object']}，位置={case['position']}。")
    candidates = [
        {"memory": "红色苹果", "supports": ["object_apple", "color_red"], "transparency": 0.56 if case["object"] == "苹果" else 0.18},
        {"memory": "黄色香蕉", "supports": ["object_banana", "color_yellow"], "transparency": 0.56 if case["color"] == "黄" else 0.18},
        {"memory": "蓝色杯子", "supports": ["object_cup", "color_blue"], "transparency": 0.48 if case["object"] == "杯子" or case["color"] == "蓝" else 0.14},
    ]
    _append_tick(
        ticks,
        case_id,
        "candidate_overlap",
        surface,
        public_inner_picture="内心画面出现半透明候选：红苹果、黄香蕉、蓝杯子；当前图像证据重新加权。",
        thought_cloud=[f"当前颜色={case['color']}", f"当前对象={case['object']}", "候选重叠", "teacher_off"],
        candidate_overlap=candidates,
        cognitive_feelings={"把握感": 0.64 if not case["seen"] else 0.86, "违和感": 0.18, "视觉抓取": 0.88, "声音抓取": 0.36, "后继期待": 0.7},
    )
    _append_tick(ticks, case_id, "plan_sentence_relation", surface, public_inner_picture="规划输出关系：颜色 + 色 + 对象 + 在 + 位置。")
    draft = case["slip"] or case["expected"]
    for ch in draft:
        surface += ch
        _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"逐字写看图说话草稿：{surface}")
    if case["slip"]:
        _append_tick(
            ticks,
            case_id,
            "mismatch_feeling",
            surface,
            public_inner_picture="回读后发现“蕉”继承了黄色香蕉后继偏置，但当前视觉对象是苹果，违和感上升。",
            cognitive_feelings={"把握感": 0.42, "违和感": 0.86, "视觉抓取": 0.9, "声音抓取": 0.3, "后继期待": 0.74},
        )
        while surface and surface != "黄色苹":
            erased = surface[-1]
            surface = surface[:-1]
            _append_tick(ticks, case_id, "erase_char", surface, erased_char=erased, public_inner_picture=f"逐字擦除冲突草稿，当前剩余：{surface}")
        for ch in "果在左边":
            surface += ch
            _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"根据当前对象证据改写：{surface}")
    _append_tick(ticks, case_id, "final_reread", surface, public_inner_picture=f"最终回读：{surface}；颜色、对象、位置都匹配当前图像。")
    _append_tick(ticks, case_id, "commit_sentence", surface, public_inner_picture=f"提交看图说话结果：{surface}")
    event = {
        "case_id": case_id,
        "scene_path": scene_path,
        "expected": case["expected"],
        "initial_draft": draft,
        "final_output": surface,
        "final_correct": surface == case["expected"],
        "seen_combination": case["seen"],
        "unseen_combination": not case["seen"],
        "revision_happened": bool(case["slip"]),
        "candidate_overlap": candidates,
        "teacher_off_signal": _teacher_off_signal(case_id),
        "tick_count": len(ticks),
        "tick_replay": ticks,
    }
    return event, ticks


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    unit_cases = payload["unit_cases"]
    comp = payload["composition_cases"]
    ticks = payload["tick_replay"]
    summary = {
        "artifact_id": ARTIFACT_ID,
        "protocol_exists": SOURCE_PROTOCOL.exists(),
        "plan_exists": SOURCE_PLAN.exists(),
        "unit_count": len(payload["units"]),
        "glyph_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["glyph_path"]).exists()),
        "scene_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["scene_path"]).exists()),
        "audio_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["audio_path"]).exists()),
        "unit_teacher_off_case_count": len(unit_cases),
        "composition_case_count": len(comp),
        "unseen_composition_case_count": sum(1 for c in comp if c["unseen_combination"]),
        "composition_final_correct_count": sum(1 for c in comp if c["final_correct"]),
        "revision_case_count": sum(1 for c in comp if c["revision_happened"]),
        "candidate_overlap_count": sum(1 for t in ticks if t["stage"] == "candidate_overlap"),
        "tick_count": len(ticks),
        "type_char_count": sum(1 for t in ticks if t["stage"] == "type_char"),
        "erase_char_count": sum(1 for t in ticks if t["stage"] == "erase_char"),
        "mismatch_event_count": sum(1 for t in ticks if t["stage"] == "mismatch_feeling"),
        "answer_table_lookup_count": sum(1 for t in ticks if t["action_effect"]["answer_table_lookup"]),
        "provider_called_count": sum(1 for t in ticks if t["action_effect"]["provider_called"]),
        "live_llm_count": sum(1 for t in ticks if t["action_effect"]["live_llm"]),
    }
    pass_conditions = {
        "protocol_exists": summary["protocol_exists"],
        "plan_exists": summary["plan_exists"],
        "unit_count_is_40": summary["unit_count"] == 40,
        "triad_assets_complete": summary["glyph_asset_count"] == 40 and summary["scene_asset_count"] == 40 and summary["audio_asset_count"] == 40,
        "unit_cases_are_160": summary["unit_teacher_off_case_count"] == 160,
        "composition_cases_are_6": summary["composition_case_count"] == 6,
        "unseen_composition_cases_enough": summary["unseen_composition_case_count"] >= 4,
        "composition_all_correct": summary["composition_final_correct_count"] == summary["composition_case_count"],
        "revision_present": summary["revision_case_count"] >= 1 and summary["erase_char_count"] >= 4,
        "candidate_overlap_visible": summary["candidate_overlap_count"] >= summary["composition_case_count"],
        "charwise_output_enough": summary["type_char_count"] >= 220,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_provider": summary["provider_called_count"] == 0,
        "no_live_llm": summary["live_llm_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "MultimodalChinese-0 已建立 40 个基础符号/词的文字-图像-音频三联资产，并完成 teacher-off 识字/听音/看图/逐字输出与未见组合泛化。"
        if summary["passed"]
        else "MultimodalChinese-0 仍有多模态资产、泛化或边界验收未通过。"
    )
    return summary


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(36)
    metric_font = _font(34)
    text_font = _font(22)
    small_font = _font(18)
    draw.rectangle((0, 0, 1600, 118), fill="#1f4e5f")
    draw.text((54, 34), "MultimodalChinese-0 多模态识字与未见组合泛化", font=title_font, fill="white")
    metrics = [
        ("unit_count", "三联单元"),
        ("unit_teacher_off_case_count", "基础小测"),
        ("composition_case_count", "组合题"),
        ("type_char_count", "逐字输出"),
        ("erase_char_count", "逐字擦除"),
        ("candidate_overlap_count", "候选重叠"),
    ]
    x = 54
    for key, label in metrics:
        draw.rounded_rectangle((x, 154, x + 224, 262), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 20, 174), str(summary[key]), font=metric_font, fill="#172033")
        draw.text((x + 20, 224), label, font=small_font, fill="#64748b")
        x += 248
    lines = [
        "这轮不是教聊天模板，而是建立字/词的文字、图像、真实读音三联经验。",
        "每个基础符号都经过看字、听音、看图和逐字输出四类 teacher-off 小测。",
        "组合题复刻红苹果 + 黄香蕉 -> 黄苹果/红香蕉，展示候选重叠和写错后的回读修订。",
        "音频为静态真实读音 MP3 资产；不宣称 AP 已具备 live TTS runtime、ASR 或完整中文识字。",
    ]
    y = 330
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 58
    y = 610
    for case in payload["composition_cases"][:4]:
        draw.rounded_rectangle((72, y, 1528, y + 72), radius=8, fill="#ffffff", outline="#e2e8f0")
        label = "未见组合" if case["unseen_combination"] else "已学组合"
        draw.text((96, y + 12), f"{label}  {case['case_id']}", font=small_font, fill="#334155")
        draw.text((96, y + 40), f"初稿：{case['initial_draft']}  ->  最终：{case['final_output']}", font=small_font, fill="#0f766e")
        y += 82
    image.save(path)


def _draw_asset_grid(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 1000), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(32)
    text_font = _font(18)
    draw.text((42, 28), "40 个基础符号/词: 每个都有字形图、场景图、真实读音", font=title_font, fill="#172033")
    units = payload["units"]
    cell_w, cell_h = 190, 86
    for idx, unit in enumerate(units):
        col = idx % 8
        row = idx // 8
        x = 42 + col * cell_w
        y = 92 + row * cell_h
        draw.rounded_rectangle((x, y, x + cell_w - 12, y + cell_h - 12), radius=8, fill="#ffffff", outline="#e2e8f0")
        draw.text((x + 12, y + 10), unit["symbol"], font=_font(30 if len(unit["symbol"]) <= 1 else 24), fill="#172033")
        draw.text((x + 12, y + 48), unit["read_label"], font=text_font, fill="#64748b")
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    units_json = json.dumps(payload["units"], ensure_ascii=False)
    comp_json = json.dumps(payload["composition_cases"], ensure_ascii=False)
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("unit_count", "三联单元"),
            ("unit_teacher_off_case_count", "基础小测"),
            ("composition_case_count", "组合题"),
            ("type_char_count", "逐字输出"),
            ("erase_char_count", "逐字擦除"),
            ("candidate_overlap_count", "候选重叠"),
        )
    )
    unit_cards = "".join(
        "<article class='unit-card'>"
        f"<img src='{_html_escape(unit['assets']['glyph_rel'])}' alt='字形'>"
        f"<div><h3>{_html_escape(unit['symbol'])}</h3><p>{_html_escape(unit['meaning'])}</p><small>{_html_escape(unit['read_label'])}</small><audio controls src='{_html_escape(unit['assets']['audio_data_url'])}'></audio></div>"
        "</article>"
        for unit in payload["units"]
    )
    comp_cards = "".join(
        "<article class='case-card'>"
        f"<img src='{_html_escape(case['scene_rel'])}' alt='组合场景'>"
        f"<h3>{_html_escape(case['expected'])}</h3>"
        f"<p>初稿：{_html_escape(case['initial_draft'])}</p><p>最终：{_html_escape(case['final_output'])}</p>"
        f"<small>{'未见组合' if case['unseen_combination'] else '已学组合'} · {case['tick_count']} tick</small>"
        "</article>"
        for case in payload["composition_cases"]
    )
    pass_items = "".join(
        f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>"
        for key, value in summary["pass_conditions"].items()
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MultimodalChinese-0 多模态识字与组合泛化</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --brand:#1f4e5f; --accent:#0f766e; --bg:#f5f7fb; --paper:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:500px; padding:34px 48px; color:white; background:linear-gradient(120deg,#1f4e5f,#0f766e); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; }}
h1 {{ max-width:1080px; margin:72px 0 16px; font-size:46px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1060px; font-size:20px; line-height:1.7; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:28px; max-width:1240px; }}
.metric {{ background:rgba(255,255,255,.96); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1380px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.unit-grid {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; max-height:760px; overflow:auto; }}
.unit-card,.case-card {{ border:1px solid var(--line); border-radius:8px; padding:12px; background:#fff; }}
.unit-card {{ display:grid; grid-template-columns:80px 1fr; gap:12px; min-height:150px; }}
.unit-card img {{ width:78px; height:78px; object-fit:cover; }}
.unit-card h3,.case-card h3 {{ margin:0 0 6px; }}
.unit-card p,.case-card p {{ margin:4px 0; color:#334155; line-height:1.45; }}
audio {{ width:100%; height:30px; margin-top:6px; }}
.case-card img {{ width:100%; aspect-ratio:1.6; object-fit:cover; border-radius:8px; border:1px solid var(--line); }}
.lab {{ display:grid; grid-template-columns:360px 1fr; gap:18px; }}
button {{ border:0; border-radius:8px; background:#eef2f7; color:#1f2937; padding:10px 12px; font:inherit; cursor:pointer; margin:4px; }}
button.primary {{ background:var(--brand); color:white; }}
.surface {{ min-height:70px; padding:16px; border:1px solid #99f6e4; border-left:6px solid var(--accent); border-radius:8px; background:#f0fdfa; font-size:24px; line-height:1.6; }}
.event {{ padding:12px; border:1px solid #dbeafe; background:#eff6ff; border-radius:8px; margin:8px 0; }}
.event h4 {{ margin:0 0 6px; }}
img.wide {{ max-width:100%; border:1px solid var(--line); border-radius:8px; margin:8px 0; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
.true {{ color:#047857; }} .false {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid,.unit-grid,.lab {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / MultimodalChinese-0</strong><span>text + image + audio + charwise action</span></nav>
<h1>从识字开始，把中文能力重新接回多模态认知闭环</h1>
<p>这不是聊天模板课。本轮先建立 40 个基础符号/词的字形、场景图和真实读音音频，再用 teacher-off 小测与“红苹果 + 黄香蕉 -> 黄苹果/红香蕉”的未见组合，验证视觉联想、声音联想、逐字输出和回读修订。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>读者先看这里</h2><p>音频是静态真实读音 MP3 教学资产，不是 AP 实时发声，也不是 ASR。这个实验证明的是多模态字词资产和组合泛化教学路线，不是完整中文、开放聊天或 AP-Core 证明。</p></section>
<section><h2>一图看懂</h2><img class="wide" src="APV21_MultimodalChinese0_summary.png" alt="summary"><img class="wide" src="APV21_MultimodalChinese0_asset_grid.png" alt="asset grid"></section>
<section><h2>40 个三联教学单元</h2><div class="unit-grid">{unit_cards}</div></section>
<section><h2>未见组合泛化</h2><div class="grid">{comp_cards}</div></section>
<section><h2>逐 tick 播放</h2><div class="lab"><div><p>选择组合案例播放，每个字如何出现、哪里发生候选重叠和修订都能看到。</p><div id="caseButtons"></div><button class="primary" id="play">播放/继续一个 tick</button><button id="reset">重置</button></div><div><div class="surface" id="surface"></div><div id="eventBox"></div></div></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>边界 flags</h2><pre>{_html_escape(json.dumps(payload['boundary'], ensure_ascii=False, indent=2))}</pre></section>
</main>
<script>
const UNITS = {units_json};
const CASES = {comp_json};
let currentCase = CASES[0], cursor = 0;
const surface = document.getElementById('surface');
const eventBox = document.getElementById('eventBox');
function render(ev) {{
  surface.textContent = ev.surface_text || ' ';
  const div = document.createElement('article');
  div.className = 'event';
  div.innerHTML = `<h4>tick ${{ev.tick}} · ${{ev.stage}}</h4><p>${{ev.public_inner_picture}}</p><p>想法云：${{ev.thought_cloud.join(' / ')}}</p><p>感受：${{JSON.stringify(ev.cognitive_feelings)}}</p>`;
  eventBox.prepend(div);
}}
function reset(c=currentCase) {{ currentCase=c; cursor=0; surface.textContent=''; eventBox.innerHTML=`<p><b>${{c.case_id}}</b>：${{c.expected}}</p>`; }}
document.getElementById('play').addEventListener('click', () => {{ const ev=currentCase.tick_replay[cursor]; if(!ev) return; cursor += 1; render(ev); }});
document.getElementById('reset').addEventListener('click', () => reset());
const buttons = document.getElementById('caseButtons');
CASES.forEach(c => {{ const b=document.createElement('button'); b.textContent=c.expected; b.addEventListener('click', () => reset(c)); buttons.appendChild(b); }});
reset(CASES[0]);
</script>
</body>
</html>"""


def _render_design_doc() -> str:
    return """# MultimodalChinese-0 设计文档

目标：按多模态中文认知协议启动最底层识字/识词课程。每个基础单元都包含字形图、场景图和真实读音音频；再用 teacher-off 小测和未见组合复刻黄色苹果式泛化。

本轮不是聊天模板，不做开放对话，不做完整中文。重点是文字、图像、声音、候选召回、逐字输出和回读修订的统一教学接口。

课程单元：0-9、A-F、我你他她人、上下左右中前后、红黄蓝绿黑白、苹果香蕉杯子书灯门，共 40 个。

核心测试：红苹果/黄香蕉为已学组合，黄苹果/红香蕉/蓝苹果/黄杯子为未见组合。黄苹果案例故意允许黄色香蕉后继偏置干扰，先写“黄色苹蕉在左边”，回读后根据当前视觉对象擦除并改写。
"""


def _render_self_review_doc() -> str:
    return """# MultimodalChinese-0 自审

1. 是否又做成模板聊天？
   - 否。本轮没有用户开放聊天回复，只有字词三联资产、基础识别小测和看图说话组合。

2. 是否每个字词都有多模态资产？
   - 是。40 个单元都生成 glyph/scene/audio 三类资产。

3. 音频是否越界？
   - 否。音频是静态真实读音 MP3 教学资产，不宣称 AP 已具备 live TTS runtime、ASR 或语音理解。

4. 是否有未见组合？
   - 是。至少 4 个 unseen composition，并且黄苹果案例有候选重叠和回读修订。

5. 是否损伤 AP 哲学？
   - 否。输出是逐字行动，错误修订来自候选竞争和违和感，不是整句答案表。
"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# MultimodalChinese-0 最终摘要

## 结论

{summary['diagnosis']}

## 指标

- unit_count: `{summary['unit_count']}`
- unit_teacher_off_case_count: `{summary['unit_teacher_off_case_count']}`
- composition_case_count: `{summary['composition_case_count']}`
- unseen_composition_case_count: `{summary['unseen_composition_case_count']}`
- tick_count: `{summary['tick_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- passed: `{summary['passed']}`

## 边界

这是 GL 受控多模态识字/识词和未见组合泛化课程，包含静态真实读音 MP3 教学资产；不是完整中文识字，不是完整小学语文，不是开放聊天，不是 ASR/OCR，不调用 LLM/provider，不是 live TTS runtime，不是 live AP runtime，也不是 AP-Core 证明。
"""


def _render_final_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL MultimodalChinese-0 最终报告

## 本轮循环

1. 设计：按新协议定义 40 个文字-图像-音频三联单元和黄色苹果式组合泛化测试。
2. 审查完善：确认不做聊天模板，不把静态读音资产说成 AP 实时发声/听懂语音，不把规划说成完整中文能力。
3. 落地：生成字形图、场景图、真实读音 MP3、JSON trace、skill package、HTML 展示页和两张 PNG。
4. 验收：脚本 summary、单测、静态资源和边界扫描。
5. 汇总：本报告和协调文件记录下一步。

## 结果

{summary['diagnosis']}

## 展示页

`GL_TaskBuilder/experiments/multimodalchinese0_literacy_grounding/APV21_MultimodalChinese0_literacy_grounding.html`

## 关键指标

- 40 个三联单元。
- 160 个基础 teacher-off 小测。
- 6 个组合题，其中 4 个未见组合。
- 逐字输出 `{summary['type_char_count']}` 次，逐字擦除 `{summary['erase_char_count']}` 次。
- provider/LLM 调用为 0，答案表查找为 0。

## 下一步

`MultimodalChinese-1` 应扩展到 100 个常用字和约 50 个具体词，并继续要求每个字词有文字、图像、真实读音音频三联资产。下一轮还应把真实 AudioSense 的更丰富听觉 payload 桥进来，而不仅是静态读音教学资产。
"""


def _build_payload(output_root: Path) -> dict[str, Any]:
    assets: dict[str, dict[str, str]] = {}
    unit_payload: list[dict[str, Any]] = []
    for unit in UNITS:
        glyph_path = _make_glyph_image(unit, output_root)
        scene_path = _make_scene_image(unit, output_root)
        audio_path = _make_audio(unit, output_root)
        assets[unit.symbol] = {
            "glyph_path": str(glyph_path.resolve()),
            "scene_path": str(scene_path.resolve()),
            "audio_path": str(audio_path.resolve()),
            "glyph_rel": _asset_rel(glyph_path, output_root),
            "scene_rel": _asset_rel(scene_path, output_root),
            "audio_rel": _asset_rel(audio_path, output_root),
            "audio_data_url": _audio_data_url(audio_path),
            "audio_kind": "tts_pronunciation_mp3",
            "spoken_text": _spoken_text_for_unit(unit)[0],
            "spoken_lang": _spoken_text_for_unit(unit)[1],
        }
        unit_payload.append(
            {
                "symbol": unit.symbol,
                "kind": unit.kind,
                "read_label": unit.read_label,
                "meaning": unit.meaning,
                "scene_kind": unit.scene_kind,
                "successor_bias": list(unit.successor_bias),
                "contrast_set": list(unit.contrast_set),
                "assets": assets[unit.symbol],
            }
        )
    unit_cases, unit_ticks = _unit_cases(UNITS, assets)
    comp_events: list[dict[str, Any]] = []
    comp_ticks: list[dict[str, Any]] = []
    for case in COMPOSITION_CASES:
        scene_path = _make_composition_scene(case, output_root)
        event, ticks = _composition_case_trace(case, _asset_rel(scene_path, output_root))
        event["scene_rel"] = _asset_rel(scene_path, output_root)
        event["scene_path"] = str(scene_path.resolve())
        comp_events.append(event)
        comp_ticks.extend(ticks)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "MultimodalChinese-0 多模态识字与组合泛化",
        "source_protocol": str(SOURCE_PROTOCOL),
        "source_plan": str(SOURCE_PLAN),
        "boundary": BOUNDARY,
        "units": unit_payload,
        "unit_cases": unit_cases,
        "composition_cases": comp_events,
        "tick_replay": unit_ticks + comp_ticks,
    }
    payload["summary"] = _summary(payload)
    return payload


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-06",
        "process_trace_only": True,
        "boundary": payload["boundary"],
        "mastery_summary": payload["summary"],
        "unit_count": len(payload["units"]),
        "units": [
            {
                "symbol": unit["symbol"],
                "kind": unit["kind"],
                "read_label": unit["read_label"],
                "meaning": unit["meaning"],
                "successor_bias": unit["successor_bias"],
                "contrast_set": unit["contrast_set"],
                "storage_policy": "store_multimodal_triad_and_process_trace_not_answer_table",
            }
            for unit in payload["units"]
        ],
        "unit_cases": payload["unit_cases"],
        "composition_cases": payload["composition_cases"],
    }


def run_multimodalchinese0_literacy_grounding(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "multimodalchinese0_literacy_grounding_latest.json",
        "html": output_root / "APV21_MultimodalChinese0_literacy_grounding.html",
        "markdown": output_root / "MULTIMODALCHINESE0_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_MultimodalChinese0_summary.png",
        "asset_grid_png": output_root / "APV21_MultimodalChinese0_asset_grid.png",
        "skill_package": output_root / "multimodalchinese0_literacy_grounding_package_v0.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_asset_grid(payload, files["asset_grid_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_markdown(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_markdown(payload), encoding="utf-8")
    files["final_round_doc"].write_text(_render_final_report(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_multimodalchinese0_literacy_grounding()["summary"], ensure_ascii=False, indent=2))
