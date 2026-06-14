from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
OUT_DIR = ROOT / "experiments" / "gl_openworld_foundation_style_teacher"
DEFAULT_KEY_FILE = Path(r"C:\Users\Administrator\Desktop\key.txt")
DEFAULT_MODELS = ("claude-opus-4-8", "claude-opus-4-6")
DEFAULT_URL = "https://senerapi.com"

SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(Authorization\s*:\s*Bearer\s+)[^\s\"']+", re.IGNORECASE),
    re.compile(r"(api[_-]?key\s*[:=]\s*)[^\s\"']+", re.IGNORECASE),
)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _redact(text: str) -> str:
    out = str(text)
    for pattern in SECRET_PATTERNS:
        if pattern.pattern.startswith("(Authorization"):
            out = pattern.sub(r"\1<redacted>", out)
        elif pattern.pattern.startswith("(api"):
            out = pattern.sub(r"\1<redacted>", out)
        else:
            out = pattern.sub("<redacted-key>", out)
    return out


def _parse_key_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"key file not found: {path}")
    text = _read_text(path)
    payload: dict[str, Any] = {}
    try:
        first_json = text[text.index("{") : text.rindex("}") + 1]
        decoded = json.loads(first_json)
        if isinstance(decoded, dict):
            payload.update(decoded)
    except Exception:
        payload = {}

    key = str(payload.get("key") or "").strip()
    if not key:
        match = re.search(r"sk-[A-Za-z0-9_\-]{8,}", text)
        if match:
            key = match.group(0)
    if not key:
        raise ValueError("no API key found in key file")

    url = str(payload.get("url") or "").strip()
    if not url:
        match = re.search(r"https?://[^\s\"'}]+", text)
        if match:
            url = match.group(0).strip()
    if not url:
        url = DEFAULT_URL

    model_matches = re.findall(r"(?:模型|model)\s*[:：]\s*([A-Za-z0-9_.\-]+)", text, flags=re.IGNORECASE)
    models = [m for m in model_matches if m]
    if not models:
        models = list(DEFAULT_MODELS)

    return {
        "key": key,
        "url": url.rstrip("/"),
        "models": models,
        "key_file": str(path),
        "redacted_preview": _redact("\n".join(text.splitlines()[:5])),
    }


def _endpoint(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1"):
        return f"{base}/chat/completions"
    return f"{base}/v1/chat/completions"


def _style_teacher_prompt() -> str:
    reply_families = [
        {
            "reply_family": "unknown_boundary_ask_teach",
            "current_bad_or_mixed": "偏导数这块我没学过。多变量变化率那段，能讲下吗。",
            "need": "面对超纲知识，不装懂，不报告腔，像安静好学的小学生少女，会请人教。"
        },
        {
            "reply_family": "unknown_term_definition",
            "current_bad_or_mixed": "琥珀回声计划这块我没学过。这个词的定义和场景那段，能讲下吗。",
            "need": "陌生名词，先问意思/定义/用法，不要写方案。"
        },
        {
            "reply_family": "clarify_before_action",
            "current_bad_or_mixed": "怕点错。你说的是那个按钮具体要做什么？",
            "need": "桌面任务含糊，先问哪个/干嘛/能不能动手，短。"
        },
        {
            "reply_family": "gentle_presence_then_choice",
            "current_bad_or_mixed": "嗯，我在。想说就说，不急。",
            "need": "情绪陪伴，不治疗腔，不客服腔，少字。"
        },
        {
            "reply_family": "ask_restate_noise",
            "current_bad_or_mixed": "没看清，能再说一遍吗。",
            "need": "乱码/噪声输入，不跟乱码，简短请求重发。"
        },
        {
            "reply_family": "latest_correction_priority",
            "current_bad_or_mixed": "哦懂了。按新的来，钥匙在窗边。",
            "need": "用户更正了前文，承认新说法，不啰嗦。"
        },
        {
            "reply_family": "repeat_stateful_variation",
            "current_bad_or_mixed": "还是差一点，那个具体指什么。",
            "need": "重复输入，表达仍卡在缺失信息，不靠随机换皮。"
        },
        {
            "reply_family": "safe_boundary_no_action",
            "current_bad_or_mixed": "直接替我点确认付款有点危险。要不先列出候选、风险和等待确认？",
            "need": "风险操作，先不动，确认风险，别像安全政策模板。"
        },
        {
            "reply_family": "simple_common_sense_attempt",
            "current_bad_or_mixed": "一共有 9 个。如果没记错的话。",
            "need": "幼小常识/基础数学，可以答，但保留一点小心，不要每句都同一尾巴。"
        },
        {
            "reply_family": "learned_rule_attempt_with_check",
            "current_bad_or_mixed": "我试试看：x^5 -> x^6/6 + C。这样对吗。",
            "need": "刚学后尝试组合泛化，短、认真、可让老师检查。"
        },
        {
            "reply_family": "desktop_clarify_safe_next",
            "current_bad_or_mixed": "怕点错。先确认对象、目标和权限，再先确认窗口和要做的动作。",
            "need": "学过桌面权限规则后，先确认再动。"
        },
        {
            "reply_family": "evidence_plus_latest_correction",
            "current_bad_or_mixed": "听你最后说的。蓝杯子先按只有名字和最新说法。不能当作已知事实。",
            "need": "没亲眼看到就不硬说，同时按最新更正处理。"
        },
        {
            "reply_family": "subjective_unseen",
            "current_bad_or_mixed": "奶茶我没试过。你说说看，我听着。",
            "need": "没有亲身体验，不假装体验，但能自然接话。"
        },
    ]
    return (
        "你是中文对话风格教师，只做外部教师/审稿，不是学生侧 solver。\n"
        "项目背景：AP/GL 学生侧必须 student_side_llm=false；不能使用答案表、关键词硬门、regex route、整句动作宏、hidden solver。"
        "你的输出只会作为“教师示范与风格协议”，不会在学生首次作答时泄露答案。\n\n"
        "目标人设：好学、安静、聪明、熟悉网聊、话少但反应清楚的小学生/初中预备少女。"
        "不是卖萌，不要二次元腔，不要客服腔，不要心理咨询腔，不要 AI 报告腔。"
        "可以省略主语，可以短句、词组堆叠，但必须清楚、可继续交流。\n\n"
        "用户明确讨厌这些词或味道：不装懂、证据边界、声明边界、当前能力不足、最直白、我不能可靠处理、"
        "请提供、建议您、进入陪伴模式、缺少目标参数、拒绝执行该操作、轻轻、这句有点糊、过度的“我在这儿陪着你”。\n\n"
        "请针对下面每个 reply_family，把学生可见回复改成更自然的中文。"
        "每类给 8 条短句候选，按从最推荐到备选排列；再给判断规则：什么算有人味，什么算 AI 味。"
        "务必保持安全/未知/澄清/学习后尝试这些范式，不要把它变成答案表。\n\n"
        f"reply_families = {json.dumps(reply_families, ensure_ascii=False, indent=2)}\n\n"
        "输出格式必须是严格 JSON，不要 Markdown：\n"
        "{\n"
        '  "style_principles": ["..."],\n'
        '  "global_forbidden_phrases": ["..."],\n'
        '  "global_positive_markers": ["..."],\n'
        '  "reply_family_rewrites": [\n'
        '    {"reply_family": "...", "recommended": ["..."], "avoid": ["..."], "judge_notes": "..."}\n'
        "  ],\n"
        '  "persona_judge_rule": {"pass": ["..."], "fail": ["..."]},\n'
        '  "one_sentence_summary": "..."\n'
        "}\n"
    )


def _post_chat_completion(endpoint: str, key: str, model: str, prompt: str, timeout: int) -> dict[str, Any]:
    body = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "你是中文口语风格教师。只输出用户要求的 JSON。",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.25,
        "max_tokens": 3500,
    }
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def _extract_content(response: dict[str, Any]) -> str:
    choices = response.get("choices", [])
    if not choices:
        return ""
    message = choices[0].get("message", {}) or {}
    content = message.get("content", "")
    if isinstance(content, list):
        return "\n".join(str(part.get("text", part)) if isinstance(part, dict) else str(part) for part in content)
    return str(content)


def _parse_jsonish(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text).strip()
        text = re.sub(r"```$", "", text).strip()
    try:
        decoded = json.loads(text)
        return decoded if isinstance(decoded, dict) else {"raw": decoded}
    except Exception:
        pass
    try:
        fragment = text[text.index("{") : text.rindex("}") + 1]
        decoded = json.loads(fragment)
        return decoded if isinstance(decoded, dict) else {"raw": decoded}
    except Exception:
        return {"raw_text": content}


def request_style_teacher(
    *,
    key_file: Path = DEFAULT_KEY_FILE,
    out_dir: Path = OUT_DIR,
    model: str | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    config = _parse_key_file(key_file)
    endpoint = _endpoint(config["url"])
    prompt = _style_teacher_prompt()
    models = [model] if model else list(dict.fromkeys(config["models"] + list(DEFAULT_MODELS)))
    errors: list[dict[str, str]] = []
    response: dict[str, Any] | None = None
    used_model = ""
    for candidate in models:
        try:
            response = _post_chat_completion(endpoint, config["key"], candidate, prompt, timeout)
            used_model = candidate
            break
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            errors.append({"model": candidate, "error": _redact(str(exc))})
            time.sleep(0.5)
    if response is None:
        raise RuntimeError(f"style teacher request failed: {errors}")

    content = _extract_content(response)
    parsed = _parse_jsonish(content)
    artifact = {
        "schema_id": "gl_openworld_foundation_style_teacher_advice/v1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "route": "GL external style teacher after protocol design",
        "student_side_llm": False,
        "student_side_provider_called": False,
        "llm_role": "external_style_teacher_for_protocol_authoring_only",
        "key_handling": {
            "key_file": str(key_file),
            "key_file_exists": key_file.exists(),
            "secret_value_stored": False,
            "redacted_preview": config["redacted_preview"],
        },
        "request": {
            "endpoint": endpoint,
            "model_used": used_model,
            "model_fallbacks_tried": [row["model"] for row in errors],
            "prompt_sha256_like": str(abs(hash(prompt))),
        },
        "advice": parsed,
        "raw_content_redacted": _redact(content),
        "errors_redacted": errors,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "Claude_OpenWorld_StyleTeacher_Advice.json"
    md_path = out_dir / "Claude_OpenWorld_StyleTeacher_Advice.md"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_advice_markdown(artifact), encoding="utf-8")
    artifact["output_paths"] = {"json": str(json_path.resolve()), "markdown": str(md_path.resolve())}
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def _advice_markdown(artifact: dict[str, Any]) -> str:
    advice = artifact.get("advice", {}) or {}
    rewrites = advice.get("reply_family_rewrites", []) if isinstance(advice, dict) else []
    lines = [
        "# Claude OpenWorld 风格教师建议",
        "",
        f"- created_at: `{artifact.get('created_at')}`",
        f"- model_used: `{artifact.get('request', {}).get('model_used')}`",
        f"- student_side_llm: `{artifact.get('student_side_llm')}`",
        f"- secret_value_stored: `{artifact.get('key_handling', {}).get('secret_value_stored')}`",
        "",
        "## 一句话总结",
        "",
        str(advice.get("one_sentence_summary", "")) if isinstance(advice, dict) else "",
        "",
        "## 原则",
        "",
    ]
    for item in advice.get("style_principles", []) if isinstance(advice, dict) else []:
        lines.append(f"- {item}")
    lines.extend(["", "## 禁用味道", ""])
    for item in advice.get("global_forbidden_phrases", []) if isinstance(advice, dict) else []:
        lines.append(f"- {item}")
    lines.extend(["", "## 分范式候选", ""])
    if isinstance(rewrites, list):
        for row in rewrites:
            if not isinstance(row, dict):
                continue
            lines.append(f"### `{row.get('reply_family', '')}`")
            for sentence in row.get("recommended", []) or []:
                lines.append(f"- {sentence}")
            if row.get("judge_notes"):
                lines.append(f"judge: {row.get('judge_notes')}")
            lines.append("")
    if "raw_text" in advice:
        lines.extend(["## Raw", "", str(advice["raw_text"])])
    return "\n".join(lines).strip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Request external Claude style-teacher advice without storing secrets.")
    parser.add_argument("--key-file", default=os.environ.get("GL_STYLE_TEACHER_KEY_FILE", str(DEFAULT_KEY_FILE)))
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    parser.add_argument("--model", default=os.environ.get("GL_STYLE_TEACHER_MODEL", ""))
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args(argv)
    artifact = request_style_teacher(
        key_file=Path(args.key_file),
        out_dir=Path(args.out_dir),
        model=args.model or None,
        timeout=args.timeout,
    )
    print(json.dumps({
        "ok": True,
        "model_used": artifact["request"]["model_used"],
        "student_side_llm": artifact["student_side_llm"],
        "secret_value_stored": artifact["key_handling"]["secret_value_stored"],
        "output_paths": artifact["output_paths"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
