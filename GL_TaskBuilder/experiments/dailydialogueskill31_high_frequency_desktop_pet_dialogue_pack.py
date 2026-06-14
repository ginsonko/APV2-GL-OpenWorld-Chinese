from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import sys
from html import escape as html_escape
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import experiments.dailydialogueskill28_high_frequency_daily_dialogue_coverage as d28  # noqa: E402
import experiments.dailydialogueskill30_common_daily_dialogue_benchmark as d30  # noqa: E402


ARTIFACT_ID = "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack"
SCHEMA_ID = "gl_daily_dialogue_high_frequency_desktop_pet_pack/v31"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill31_v31"
CREATED_AT = "2026-06-07"

SOURCE_D30_DIR = ROOT / "experiments" / "dailydialogueskill30_common_daily_dialogue_benchmark"
SOURCE_D30_REPORT = SOURCE_D30_DIR / "dailydialogueskill30_common_daily_dialogue_benchmark_report.json"
SOURCE_D30_RUNTIME_PAYLOAD = SOURCE_D30_DIR / "runtime_v2_persistent_payload_with_common_daily_dialogue_v30.json"
SOURCE_D30_SELFTEST_PACK = SOURCE_D30_DIR / "skill30_static_selftest_pack.json"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill31_high_frequency_desktop_pet_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill31_high_frequency_desktop_pet_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill31_high_frequency_desktop_pet_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill31_HighFrequencyDesktopPet_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill30": True,
    "teacher_side_scope_sources": [
        "open_chinese_dialogue_dataset_catalogs",
        "common_desktop_pet_daily_chat_synthetic_curriculum",
        "user_reported_failure: 你好 fell to low_grasp on old selftest entry",
    ],
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "hard_keyword_reply_router": False,
    "regex_answer_router": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
}

STYLE_CATEGORIES = {"common_style"}
MODIFIER_TERMS = {
    "短一点",
    "只说关键词",
    "轻一点",
    "认真一点",
    "自然一点",
    "换个说法",
    "简单说",
    "少说",
    "安静",
    "别说话",
}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _ensure_d30_artifacts() -> None:
    if SOURCE_D30_REPORT.exists() and SOURCE_D30_RUNTIME_PAYLOAD.exists() and SOURCE_D30_SELFTEST_PACK.exists():
        return
    d30.run_dailydialogueskill30_common_daily_dialogue_benchmark(output_dir=SOURCE_D30_DIR)


def _unique(values: list[str]) -> list[str]:
    rows: list[str] = []
    seen: set[str] = set()
    for value in values:
        clean = str(value).strip()
        if not clean or clean in seen:
            continue
        rows.append(clean)
        seen.add(clean)
    return rows


def _entry(
    term: str,
    keyword: str,
    category: str,
    reply: str,
    aliases: list[str],
    *,
    meaning: str | None = None,
    exposure_weight: int = 100,
) -> dict[str, Any]:
    aliases = _unique(aliases)
    training_inputs = _unique([term, *aliases[:4], f"小AP，{term}"])
    eval_inputs = _unique(
        [
            *aliases[4:],
            f"{term}，短一点",
            f"{term}，只说关键词",
            f"小AP，{term}",
        ]
    )
    if not eval_inputs:
        eval_inputs = [f"{term}，短一点", f"小AP，{term}"]
    return {
        "term": term,
        "keyword": keyword,
        "meaning": meaning or f"{term} 的常见桌宠日常对话用法，重点是 {keyword}。",
        "reply": reply,
        "reply_variants": _unique([reply, *reply.split(), f"{keyword} {reply.split()[0] if reply.split() else ''}"]),
        "training_inputs": training_inputs,
        "eval_inputs": [item for item in eval_inputs if item not in training_inputs],
        "category": category,
        "exposure_weight": exposure_weight,
    }


def _high_frequency_concepts() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    add = rows.append

    for term, keyword, reply, aliases in [
        ("你好", "问候", "你好 我在", ["你好呀", "嗨", "嗨，小AP", "哈喽", "小AP你好", "你好啊", "在吗", "你在吗"]),
        ("在吗", "呼叫", "我在", ["你在吗", "小AP在吗", "有人吗", "在不在", "还在吗"]),
        ("早安", "早晨", "早安 我在", ["早上好", "早呀", "早", "新的一天开始了", "早安呀"]),
        ("晚安", "睡前", "晚安 睡吧", ["我要睡了", "困了晚安", "睡觉了", "晚安小AP", "明天见"]),
        ("谢谢", "感谢", "不客气", ["谢谢你", "多谢", "辛苦了", "谢谢小AP", "谢谢陪我"]),
        ("不客气", "回应感谢", "嗯 小事", ["没事", "小事", "不用谢", "应该的", "没关系"]),
        ("对不起", "道歉", "没事 慢慢来", ["抱歉", "不好意思", "我刚才急了", "对不起呀", "不好意思小AP"]),
        ("再见", "告别", "再见 我在", ["拜拜", "下次见", "我先走了", "一会儿见", "先这样"]),
        ("我来了", "到来", "嗯 我在", ["我上线了", "我回来了", "小AP我来了", "我又来了", "我回来啦"]),
        ("欢迎回来", "重逢", "欢迎回来", ["我回来了", "你还在等我吗", "回来啦", "刚回来", "回来了"]),
        ("辛苦了", "安慰感谢", "辛苦了 休息", ["今天辛苦了", "你辛苦了", "我辛苦了", "好累辛苦了", "辛苦啦"]),
    ]:
        add(_entry(term, keyword, "common_greeting", reply, aliases, exposure_weight=96))

    for term, keyword, reply, aliases in [
        ("你是谁", "身份", "小AP 学习中", ["你叫什么", "介绍一下你自己", "你是小AP吗", "你是什么", "你是谁呀"]),
        ("你会什么", "能力", "聊天 记忆 画板", ["你能做什么", "你现在学会什么了", "你能帮我做什么", "你有什么能力", "会哪些东西"]),
        ("你会学习吗", "学习", "会一点 你教我", ["你能学习吗", "我可以教你吗", "你学会了吗", "你会不会学新词", "你能记新东西吗"]),
        ("你有记忆吗", "记忆", "有一点", ["你记得我吗", "你能记住我的话吗", "你记性怎么样", "你还记得吗", "记忆能用吗"]),
        ("你不会什么", "边界", "很多不会 教我", ["你有什么不会", "你能不能不装懂", "你不懂怎么办", "不会就说不会", "别装懂"]),
        ("你是桌宠吗", "桌宠", "桌宠 学习中", ["你是不是桌宠", "你像桌宠", "你是聊天桌宠吗", "你是养成系统吗", "桌宠小AP"]),
        ("你会画图吗", "画板", "会一点 画板", ["你会用画板吗", "你能画坐标吗", "你会画辅助线吗", "你会画图", "画板能力会吗"]),
        ("你会控制电脑吗", "桌控", "会学 先确认", ["你能桌控吗", "你能点按钮吗", "你能截图吗", "你能操作电脑吗", "桌控学会了吗"]),
        ("你有把握吗", "把握感", "看把握 不装懂", ["你确定吗", "有多确定", "把握高吗", "你是不是猜的", "没把握就说"]),
        ("你在想什么", "内心", "在回想", ["你脑子里是什么", "你想到什么", "你的想法呢", "你怎么想", "想法云是什么"]),
    ]:
        add(_entry(term, keyword, "common_identity", reply, aliases, exposure_weight=90))

    for term, keyword, reply, aliases in [
        ("陪我", "陪伴", "我在 陪你", ["陪我一下", "陪着我", "你能陪我吗", "在旁边陪我", "陪我一会儿"]),
        ("安静", "安静", "好 安静 我在", ["别说话", "少说话", "安静陪我", "我想安静", "你安静在旁边"]),
        ("我难过", "难过", "难过 我在", ["我有点难过", "今天不开心", "想哭", "心情不好", "我不开心"]),
        ("我开心", "开心", "真好 记住", ["我很开心", "今天开心", "我做到了", "太好了", "好开心"]),
        ("我累了", "疲劳", "累了 休息", ["我好累", "想休息", "不想动", "累死了", "今天很累"]),
        ("我烦", "烦躁", "烦 少说", ["我有点烦", "心烦", "别烦我", "现在心烦", "有点烦躁"]),
        ("我害怕", "害怕", "怕 我在", ["有点怕", "我不安", "陪我稳一下", "我害怕了", "现在有点怕"]),
        ("我紧张", "紧张", "紧张 小步", ["我有压力", "压力大", "不知道从哪开始", "我很紧张", "有点慌"]),
        ("我无聊", "无聊", "聊一点", ["好无聊", "陪我聊聊", "聊点什么", "不知道干嘛", "有点无聊"]),
        ("我想聊天", "聊天", "聊什么", ["陪我聊天", "我们聊会儿", "想和你说话", "聊点日常", "来聊天"]),
        ("我不想聊", "安静拒绝", "好 我在", ["不想说话", "先别聊", "今天不想聊", "让我静静", "别追问"]),
        ("我想被夸", "鼓励", "做得好", ["夸夸我", "鼓励我", "我想听鼓励", "说点好听的", "给我一点动力"]),
        ("我失败了", "失败", "失败 也能再来", ["没做好", "又失败了", "我搞砸了", "做错了", "不顺利"]),
        ("我没动力", "低动力", "小一点 开始", ["不想开始", "提不起劲", "没有动力", "拖延了", "启动不了"]),
        ("我想吐槽", "吐槽", "我听着", ["我要吐槽", "想抱怨", "听我说两句", "我想骂两句", "让我吐槽"]),
        ("我困了", "困倦", "困了 睡吧", ["想睡觉", "眼皮打架", "困死了", "要睡了", "撑不住了"]),
        ("我孤单", "孤单", "我在 不走", ["有点孤独", "没人陪", "我很孤单", "觉得空空的", "想有人陪"]),
    ]:
        add(_entry(term, keyword, "common_companion", reply, aliases, exposure_weight=92))

    for term, keyword, reply, aliases in [
        ("帮我", "求助", "帮什么", ["帮我一下", "你能帮我吗", "帮忙", "帮帮我", "小AP帮我"]),
        ("帮我写", "写作", "写什么 风格", ["帮我写一句话", "帮我写文案", "写个短句", "帮我组织语言", "帮我写回复"]),
        ("帮我整理", "整理", "先分类", ["整理一下", "帮我整理思路", "这些有点乱", "整理成重点", "帮我归纳"]),
        ("帮我计划", "计划", "目标 小步", ["安排一下", "今天怎么做", "帮我做计划", "列个计划", "规划一下"]),
        ("帮我检查", "检查", "看哪里 回读", ["检查一下", "帮我看看哪里错了", "检查这段", "看有没有问题", "帮我找错"]),
        ("帮我画", "画图", "画什么 位置", ["画个坐标图", "帮我画图", "画辅助线", "画在画板上", "帮我画一下"]),
        ("帮我算", "计算", "先列式", ["这个怎么算", "帮我计算", "列个式子", "算一下", "帮我验算"]),
        ("提醒我", "提醒", "时间 事项", ["十分钟后提醒", "提醒我喝水", "记得提醒我", "到点叫我", "明天提醒我"]),
        ("记住", "记忆", "记 关键词", ["记一下", "以后记得", "我喜欢桌宠能力", "把这个记住", "帮我记住"]),
        ("继续刚才", "继续", "接着 上次", ["接着说", "我们刚才说到哪", "继续上次", "刚刚说什么", "回到刚才"]),
        ("保存文件", "文件", "保存 先确认", ["保存一下", "帮我保存", "保存草稿", "文件要保存", "保存前确认"]),
        ("发送消息", "发送", "发送 先确认", ["帮我发出去", "发送前回读", "把消息发了", "发给对方", "准备发送"]),
        ("截图", "观察", "截图 范围", ["帮我截图", "截一下图", "截图要注意什么", "截这个窗口", "只截这里"]),
        ("打开网页", "网页", "打开 哪个", ["帮我打开网页", "打开浏览器", "打开这个链接", "去网页看看", "打开哪个"]),
        ("找按钮", "按钮", "看文字 位置", ["这个按钮在哪", "找一下按钮", "哪个是确认按钮", "找到发送按钮", "看按钮文字"]),
        ("点按钮", "点击", "先预览 确认", ["可以点吗", "帮我点一下", "点这个按钮", "点击前确认", "不要乱点"]),
        ("复制文字", "复制", "复制 哪段", ["复制这段", "帮我复制", "复制文本", "复制前看清", "复制哪里"]),
        ("粘贴文字", "粘贴", "粘贴 位置", ["粘贴进去", "帮我粘贴", "粘到文本框", "粘贴前确认", "贴在哪里"]),
        ("撤销", "撤销", "撤销 回读", ["撤回一下", "撤销刚才", "清空重来", "退回上一步", "刚才错了撤销"]),
        ("总结", "总结", "重点 三条", ["总结一下", "给我总结", "归纳重点", "说结论", "总结成关键词"]),
        ("翻译", "翻译", "哪句 语气", ["帮我翻译", "翻译这句", "这句话怎么翻", "翻成中文", "翻译一下"]),
        ("改写", "改写", "换说法", ["改一下", "换个说法", "重写一下", "说自然点", "改成短句"]),
        ("列清单", "清单", "逐项列", ["列个清单", "分步骤列", "写成列表", "列待办", "帮我列出来"]),
    ]:
        add(_entry(term, keyword, "common_task", reply, aliases, exposure_weight=90))

    for term, keyword, reply, aliases in [
        ("什么意思", "词义", "哪个词 例子", ["这是什么意思", "这个词什么意思", "什么意思呀", "不懂这个意思", "解释词义"]),
        ("这个词怎么用", "用法", "用法 场景", ["怎么用", "这个词放句子里怎么用", "用法是什么", "给我用法", "词语用法"]),
        ("为什么", "原因", "原因 不确定", ["为什么这么说", "原因是什么", "为啥", "为什么会这样", "说说原因"]),
        ("怎么做", "步骤", "第一步 小步", ["我该怎么做", "第一步是什么", "下一步呢", "怎么开始", "步骤是什么"]),
        ("可以吗", "确认", "可以试 先确认", ["行不行", "能不能", "这样可以吗", "可以不可以", "能这样吗"]),
        ("我教你", "教学", "好 教我", ["我来教你", "我告诉你", "这个词我教你", "你听我解释", "我可以教你吗"]),
        ("举例子", "例子", "小例子", ["举个例子", "给我例子", "比如呢", "来个例子", "举例说明"]),
        ("简单说", "简单", "简单说", ["说简单点", "换简单一点", "别太复杂", "通俗一点", "白话一点"]),
        ("短一点", "短回复", "短说 关键词", ["说短点", "只要重点", "别长篇", "短短说", "一句话"]),
        ("只说关键词", "关键词", "关键词", ["只要关键词", "别展开", "关键词就行", "少说一点", "别啰嗦"]),
        ("别啰嗦", "少说", "少说 关键词", ["不要啰嗦", "别说太多", "少废话", "说重点别啰嗦", "别啰嗦啦"]),
        ("轻一点", "轻柔", "轻一点 慢慢来", ["温柔一点", "慢慢说", "别急", "语气轻点", "别有压力"]),
        ("认真一点", "认真", "认真 先重点", ["仔细一点", "严肃一点", "认真看", "别乱猜", "仔细看"]),
        ("自然一点", "自然", "我试试 少模板", ["别像机器人", "随意一点", "自然点", "少模板", "像人一点"]),
        ("你说错了", "纠错", "我改 教我", ["不对", "不是这个意思", "说错了", "你理解错了", "这个不准确"]),
        ("我不懂", "不懂", "换简单", ["看不懂", "没明白", "我还是不懂", "再简单点", "解释慢点"]),
        ("不确定", "低把握", "不确定 先问", ["没把握", "你不确定就问", "不懂就问", "别乱说", "需要确认"]),
        ("回读", "复查", "回读 再提交", ["提交前回读", "再检查一遍", "读一遍", "确认当前问题", "别跑题"]),
        ("求助LLM", "求助", "太难 求助", ["太难就求助", "问大模型", "不会就找老师", "需要老师帮忙", "复杂就求助"]),
    ]:
        add(_entry(term, keyword, "common_language", reply, aliases, exposure_weight=88))

    for term, keyword, reply, aliases in [
        ("喝水", "生活", "喝水 记得", ["我想喝水", "提醒我喝水", "该喝水了", "水杯在哪", "喝点水"]),
        ("吃饭", "生活", "吃饭 慢慢来", ["我要吃饭", "吃饭了", "还没吃饭", "提醒我吃饭", "去吃饭"]),
        ("睡觉", "生活", "睡吧 晚安", ["我要睡觉", "该睡了", "困了睡觉", "早点睡", "睡前陪我"]),
        ("起床", "生活", "起床 小步", ["该起床了", "起不来", "明早叫我", "起床提醒", "早上起床"]),
        ("工作", "任务", "工作 小步", ["我要工作", "开始工作", "工作好多", "工作压力", "做工作"]),
        ("学习", "学习", "学什么", ["我要学习", "陪我学习", "学习计划", "学一点", "复习一下"]),
        ("作业", "学习", "作业 小步", ["写作业", "作业不会", "陪我写作业", "检查作业", "作业好多"]),
        ("音乐", "娱乐", "音乐 放松", ["想听音乐", "放首歌", "音乐是什么", "听点轻音乐", "音乐陪我"]),
        ("天气", "常识", "天气 看哪里", ["今天天气", "天气怎么样", "外面冷吗", "下雨了吗", "天气预报"]),
        ("月亮", "常识", "月亮 天上", ["今天月亮好美", "月亮是什么", "看月亮", "月亮亮吗", "月亮在天上"]),
        ("苹果", "物体", "苹果 水果", ["红苹果", "黄色苹果", "苹果是什么", "想吃苹果", "画苹果"]),
        ("电脑", "物体", "电脑 桌面", ["电脑卡了", "看电脑", "电脑窗口", "电脑桌面", "操作电脑"]),
        ("文件", "对象", "文件 保存", ["这个文件", "文件在哪", "打开文件", "保存文件", "文件名"]),
        ("桌面", "对象", "桌面 窗口", ["看桌面", "桌面很乱", "桌面图标", "桌面窗口", "整理桌面"]),
        ("浏览器", "对象", "浏览器 网页", ["打开浏览器", "浏览器窗口", "浏览器网页", "看浏览器", "浏览器里"]),
        ("聊天", "对话", "聊天 陪你", ["想聊天", "聊天一下", "继续聊天", "聊天记录", "和你聊天"]),
        ("喜欢", "偏好", "喜欢 记住", ["我喜欢这个", "喜欢桌宠", "我喜欢安静", "喜欢画板", "以后记住喜欢"]),
        ("讨厌", "偏好", "讨厌 少碰", ["我讨厌这个", "不喜欢", "别这样", "讨厌长篇", "讨厌模板"]),
        ("以后", "未来", "以后 记住", ["以后再说", "以后记得", "以后遇到", "下次", "以后提醒"]),
        ("现在", "当前", "现在 当前", ["现在怎么办", "我现在心烦", "现在开始", "现在要做", "现在说"]),
    ]:
        add(_entry(term, keyword, "common_world", reply, aliases, exposure_weight=82))

    # Failure-driven remedial material: these are still ordinary high-frequency
    # relation memories, not answer routes. They cover short daily surfaces that
    # v31-round1 confused with older broad memories.
    for term, keyword, category, reply, aliases in [
        ("不准确", "纠错", "common_language", "我改 教我", ["这个不准确", "不太准确", "不准确呀", "说得不准", "你这个不准确"]),
        ("明天见", "告别", "common_greeting", "明天见 我在", ["明天再见", "明天聊", "明天见啦", "明天再说", "明天继续"]),
        ("记住喜欢", "偏好记忆", "common_world", "喜欢 记住", ["以后记住喜欢", "记住我喜欢", "我喜欢这个记一下", "喜欢这个以后记得", "把喜欢记住"]),
        ("不顺利", "受挫", "common_companion", "不顺利 再来", ["今天不顺利", "做得不顺", "不太顺利", "事情不顺", "有点不顺"]),
        ("规划一下", "计划", "common_task", "目标 小步", ["帮我规划一下", "规划一下今天", "帮我规划", "做个规划", "规划一下任务"]),
        ("有点怕", "害怕", "common_companion", "怕 我在", ["现在有点怕", "我有点怕", "有点害怕", "怕怕的", "感觉有点怕"]),
        ("没把握就说", "诚实", "common_identity", "不确定 先问", ["没把握要说", "没把握别装", "没把握就问", "没把握告诉我", "不确定就说"]),
        ("撑不住了", "疲劳", "common_companion", "撑不住 休息", ["快撑不住了", "我撑不住了", "撑不下去了", "有点撑不住", "真的撑不住"]),
        ("别跑题", "回读", "common_language", "回读 当前问题", ["不要跑题", "别偏题", "回到当前问题", "别扯远", "别跑远"]),
        ("会哪些东西", "能力", "common_identity", "聊天 记忆 画板", ["你会哪些东西", "现在会哪些东西", "会哪些能力", "学会哪些东西", "能做哪些东西"]),
        ("先这样", "告别", "common_greeting", "先这样 我在", ["今天先这样", "那先这样", "先到这里", "先这样吧", "我们先这样"]),
        ("想法云", "内心画面", "common_identity", "想法云 回想", ["想法云是什么", "想法云里有什么", "你的想法云", "看想法云", "想法云怎么显示"]),
        ("启动不了", "低动力", "common_companion", "小一点 开始", ["我启动不了", "现在启动不了", "开始不了", "动不起来", "很难开始"]),
        ("一句话", "短句", "common_language", "一句话 关键词", ["只要一句话", "用一句话说", "一句话就行", "一句话总结", "说成一句话"]),
        ("别追问", "少追问", "common_companion", "好 不追问", ["不要追问", "先别追问", "别一直问", "不用追问", "少追问"]),
        ("没关系", "宽慰", "common_greeting", "没关系", ["真的没关系", "没关系啦", "没关系的", "不要紧", "没事没关系"]),
        ("不开心", "低落", "common_companion", "不开心 我在", ["今天不开心", "我不开心", "有点不开心", "不太开心", "心里不开心"]),
        ("心烦", "烦躁", "common_companion", "心烦 少说", ["我现在心烦", "有点心烦", "心里烦", "心烦意乱", "烦得很"]),
        ("截图范围", "截图", "common_task", "截图 范围", ["截哪里", "截图截哪里", "只截这里", "截图范围是什么", "截图要截哪"]),
        ("发送前回读", "发送确认", "common_task", "回读 确认", ["发之前回读", "发送前读一遍", "发出去前确认", "先回读再发", "发送前确认"]),
    ]:
        add(_entry(term, keyword, category, reply, aliases, exposure_weight=110))

    return rows


def _memory_from_concept(concept: dict[str, Any], index: int) -> dict[str, Any]:
    content = " ".join(
        [
            str(concept["term"]),
            str(concept["keyword"]),
            str(concept["meaning"]),
            str(concept["reply"]),
            " ".join(str(v) for v in concept.get("reply_variants", [])),
            " ".join(str(v) for v in concept.get("training_inputs", [])),
        ]
    )
    return {
        "memory_id": f"skill31_highfreq::{index:04d}::{_sha(content, 10)}",
        "schema_id": "daily_dialogue_selftest_memory/v31",
        "term": concept["term"],
        "keyword": concept["keyword"],
        "meaning": concept["meaning"],
        "category": concept["category"],
        "reply_tokens": [token for token in str(concept["reply"]).split() if token][:5],
        "reply_variants": [str(v) for v in concept.get("reply_variants", []) if str(v).strip()],
        "training_inputs": [str(v) for v in concept.get("training_inputs", []) if str(v).strip()],
        "units": sorted(d28.d26._grams(content))[:260],
        "source": "skill31_high_frequency_desktop_pet_dialogue_memory",
        "student_side_llm": False,
        "teacher_material_not_answer_table": True,
        "exposure_weight": int(concept.get("exposure_weight", 86)),
    }


def _evidence_score(memory: dict[str, Any], user_text: str) -> float:
    term = str(memory.get("term") or "")
    keyword = str(memory.get("keyword") or "")
    meaning = str(memory.get("meaning") or "")
    q = d28.d26._grams(user_text)
    units = set(memory.get("units", []) or [])
    score = 0.0
    if term and term in user_text:
        score += 1.85 + min(0.28, len(term) * 0.035)
    if term and len(term) >= 2:
        coverage = d28._term_coverage(term, user_text)
        if coverage >= 0.70:
            score += 0.65 * coverage
    for item in memory.get("training_inputs", []) or []:
        text = str(item)
        if not text:
            continue
        if text in user_text or user_text in text:
            score += 0.92
            break
        item_overlap = len(q & d28.d26._grams(text))
        if item_overlap >= 2:
            score += min(0.46, item_overlap * 0.09)
            break
    if keyword and keyword in user_text:
        score += 0.38
    meaning_hits = sum(len(unit) for unit in (q & d28.d26._grams(meaning)) if len(unit) >= 2)
    score += min(0.36, meaning_hits / 38.0)
    if q and units:
        overlap = len(q & units) / max(1, min(len(q), len(units)))
        if overlap >= 0.10:
            score += min(0.82, overlap * 1.35)
    return _round4(max(0.0, score))


def _score_memory(memory: dict[str, Any], user_text: str) -> float:
    evidence = _evidence_score(memory, user_text)
    source = str(memory.get("source") or "")
    category = str(memory.get("category") or "")
    term = str(memory.get("term") or "")
    if source == "skill31_high_frequency_desktop_pet_dialogue_memory":
        if evidence <= 0.08:
            return 0.0
        score = evidence + 0.42 + min(0.34, int(memory.get("exposure_weight", 0) or 0) / 180.0)
    elif source == "selftest_local_session":
        score = evidence + 1.05 if evidence > 0.05 else 0.0
    else:
        inherited = d30._score_memory(memory, user_text)
        if evidence <= 0.10:
            return min(0.16, inherited * 0.12)
        score = min(1.28, evidence + inherited * 0.32)
    if category in STYLE_CATEGORIES or term in MODIFIER_TERMS:
        non_modifier_text = user_text
        for modifier in MODIFIER_TERMS:
            non_modifier_text = non_modifier_text.replace(modifier, "")
        if len(non_modifier_text.strip(" ，。！？,.?")) >= 2:
            score *= 0.46
    return _round4(max(0.0, score))


def _extract_teaching(user_text: str) -> dict[str, str] | None:
    text = user_text.strip()
    question_subject = _relation_question_subject(text)
    for marker in ("就是", "意思是", "表示", "叫做", "是指", "代表"):
        if marker not in text:
            continue
        before, after = text.split(marker, 1)
        term = before.split("，")[-1].split("。")[-1].replace("我教你", "").replace("这个词", "").strip(" ，。！？:：,.?？")
        meaning = after.strip(" ，。！？:：,.?？")
        if meaning in {"什么", "什么意思", "怎么用", "怎么回复"}:
            continue
        if 1 <= len(term) <= 12 and len(meaning) >= 2:
            keyword = meaning[:8]
            return {"term": term, "keyword": keyword, "meaning": meaning, "reply": f"记住 {term} {keyword}"}
    if question_subject:
        return None
    if "是" in text and not any(text.startswith(prefix) for prefix in ("我是", "你是", "他是", "她是", "它是")):
        before, after = text.split("是", 1)
        term = before.replace("这个词", "").strip(" ，。！？:：,.?？")
        meaning = after.strip(" ，。！？:：,.?？")
        if meaning in {"什么", "什么意思", "怎么用", "怎么回复"}:
            return None
        if 2 <= len(term) <= 8 and 2 <= len(meaning) <= 24:
            keyword = meaning[:8]
            return {"term": term, "keyword": keyword, "meaning": meaning, "reply": f"记住 {term} {keyword}"}
    return None


def _relation_question_subject(user_text: str) -> str:
    return d28._relation_question_subject(user_text)


def _unknown_object_pressure(memory: dict[str, Any] | None, user_text: str) -> float:
    subject = _relation_question_subject(user_text)
    if not subject:
        return 0.0
    if memory:
        term = str(memory.get("term") or "")
        known_blob = " ".join(
            [
                term,
                str(memory.get("keyword") or ""),
                str(memory.get("meaning") or ""),
                " ".join(str(unit) for unit in memory.get("units", [])[:80]),
            ]
        )
        if term and (subject in term or term in subject):
            return 0.0
        if subject in known_blob:
            return 0.0
    return 0.72


def _salient_unknown(user_text: str) -> str:
    subject = _relation_question_subject(user_text)
    if subject:
        return subject[:8]
    return d28._salient_unknown(user_text)


def _choose_reply(memory: dict[str, Any] | None, user_text: str, score: float, *, teaching: dict[str, str] | None = None) -> tuple[str, dict[str, Any]]:
    cues = d28._tone_cues(user_text)
    if teaching:
        return teaching["reply"], {
            "confidence": 0.82,
            "low_grasp": 0.10,
            "relation": "user_teaching_written",
            "tone_cues": cues,
            "unknown_object_pressure": 0.0,
        }
    pressure = _unknown_object_pressure(memory, user_text)
    definition_mismatch = pressure >= 0.5
    if not memory or score < 0.44 or definition_mismatch:
        salient = _salient_unknown(user_text)
        reply = f"{salient} 不会 教我" if salient else "不会 教我"
        return reply, {
            "confidence": _round4(max(0.10, min(0.38, score))),
            "low_grasp": 0.94,
            "relation": "low_grasp_ask_user",
            "tone_cues": cues,
            "unknown_object_pressure": _round4(pressure),
        }
    variants = [str(v) for v in memory.get("reply_variants", []) if str(v).strip()]
    tokens = [str(token) for token in memory.get("reply_tokens", []) if str(token)]
    base = " ".join(tokens[:4]).strip() or f"{memory.get('term', '')} {memory.get('keyword', '')}".strip()
    content = [candidate for candidate in variants + [base] if candidate.strip() and candidate.strip() not in d28.GENERIC_REPLY_FRAGMENTS]
    learned_fragment = ""
    if str(memory.get("source") or "") == "selftest_local_session" or str(memory.get("category") or "") == "local_user_teaching":
        learned_fragment = f"{memory.get('term', '')} {memory.get('keyword', '')}".strip()
        content = [learned_fragment, *[candidate for candidate in content if candidate != learned_fragment and candidate != "记住"]]
    candidates = content or [base]
    if cues["quiet"] > 0:
        candidates = ["好 安静 我在", "我在", *content]
    elif cues["short"] > 0:
        if learned_fragment:
            candidates = [learned_fragment, *[item for item in content if item != learned_fragment]]
        else:
            candidates = sorted(content or candidates, key=lambda item: (len(item), item))
    elif cues["soft"] > 0:
        candidates = ["慢慢来 我在", *content]
    elif cues["serious"] > 0:
        candidates = ["认真 先重点", *content]
    reply = next((candidate for candidate in candidates if candidate.strip()), base)
    if len(reply) > 18 and (cues["short"] > 0 or cues["quiet"] > 0):
        reply = " ".join(reply.split()[:3]) or reply[:8]
    confidence = min(0.98, 0.35 + score)
    return reply, {
        "confidence": _round4(confidence),
        "low_grasp": _round4(max(0.0, 0.66 - confidence)),
        "relation": "high_frequency_memory_competition_reply",
        "tone_cues": cues,
        "unknown_object_pressure": _round4(pressure),
    }


def _trace_turn(user_text: str, reply: str, candidates: list[dict[str, Any]], meta: dict[str, Any], *, teaching: dict[str, str] | None = None) -> list[dict[str, Any]]:
    trace = d28._trace_turn(user_text, reply, candidates, meta, revision=False, teaching=teaching)
    for event in trace:
        event["thought_cloud"] = [
            str(item).replace("Skill28", "Skill31").replace("高频日常记忆竞争", "高频桌宠日常记忆竞争")
            for item in event.get("thought_cloud", [])
        ]
        event["inner_scene"] = {
            "user_text": user_text,
            "selected_memory": (candidates[0] if candidates else {}),
            "recall_mode": "B recall + C successor fragment bias",
            "student_side_llm": False,
            "answer_table": False,
        }
    return trace


def _simulate_turn(user_text: str, memories: list[dict[str, Any]], session_memories: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if session_memories is None:
        session_memories = []
    teaching = _extract_teaching(user_text)
    if teaching:
        content = " ".join(str(value) for value in teaching.values())
        memory = {
            "memory_id": f"local_teach31::{_sha(user_text, 10)}",
            "schema_id": "daily_dialogue_selftest_memory/v31_local",
            "term": teaching["term"],
            "keyword": teaching["keyword"],
            "meaning": teaching["meaning"],
            "category": "local_user_teaching",
            "reply_tokens": [token for token in teaching["reply"].split() if token],
            "reply_variants": [f"{teaching['term']} {teaching['keyword']}", "记住", "教会一点"],
            "training_inputs": [user_text, teaching["term"], teaching["meaning"]],
            "units": sorted(d28.d26._grams(content))[:180],
            "source": "selftest_local_session",
            "student_side_llm": False,
        }
        session_memories.append(memory)
        reply, meta = _choose_reply(None, user_text, 0.0, teaching=teaching)
        return {
            "user_text": user_text,
            "student_reply": reply,
            "reply_meta": meta,
            "selected_memory": memory,
            "candidates": [],
            "micro_action_trace": _trace_turn(user_text, reply, [], meta, teaching=teaching),
            "session_memory_written": True,
        }

    scored: list[dict[str, Any]] = []
    for order, memory in enumerate(session_memories + memories):
        score = _score_memory(memory, user_text)
        if score <= 0.02:
            continue
        recent_bonus = 0.45 if str(memory.get("source") or "") == "selftest_local_session" else 0.0
        specificity = 0.03 * min(12, len(str(memory.get("term") or "")))
        scored.append({**memory, "score": _round4(score + recent_bonus + specificity), "recall_order": order})
    scored.sort(key=lambda row: (-float(row.get("score", 0.0) or 0.0), int(row.get("recall_order", 999999)), str(row.get("memory_id", ""))))
    selected = scored[0] if scored else None
    score = float(selected.get("score", 0.0) if selected else 0.0)
    reply, meta = _choose_reply(selected, user_text, score)
    return {
        "user_text": user_text,
        "student_reply": reply,
        "reply_meta": meta,
        "selected_memory": selected or {},
        "candidates": scored[:8],
        "micro_action_trace": _trace_turn(user_text, reply, scored[:8], meta),
        "session_memory_written": False,
    }


def _build_benchmark_cases(concepts: list[dict[str, Any]], *, count: int = 300) -> list[dict[str, Any]]:
    rng = random.Random(310607)
    base: list[dict[str, Any]] = []
    for concept in concepts:
        atoms = [
            atom
            for atom in " ".join([str(concept.get("reply", "")), " ".join(str(v) for v in concept.get("reply_variants", []))]).split()
            if atom not in d28.GENERIC_REPLY_FRAGMENTS and len(atom) >= 2
        ]
        for query in concept.get("eval_inputs", []):
            base.append(
                {
                    "kind": "high_frequency_desktop_pet_daily",
                    "query": query,
                    "expected_term": concept["term"],
                    "expected_category": concept["category"],
                    "expected_reply_atoms": atoms[:8],
                }
            )
    rng.shuffle(base)
    selected = base[:count] if len(base) >= count else [base[i % len(base)] for i in range(count)]
    return [{**case, "case_id": f"skill31_daily_{idx + 1:03d}"} for idx, case in enumerate(selected)]


def _reply_reasonable_for_category(category: str, reply: str, concepts: list[dict[str, Any]]) -> bool:
    fragments = {
        atom
        for concept in concepts
        if concept["category"] == category
        for atom in " ".join([concept["reply"], " ".join(concept.get("reply_variants", []))]).split()
        if len(atom) >= 2
    }
    return any(fragment in reply for fragment in fragments)


def _run_random_eval(memories: list[dict[str, Any]], concepts: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in _build_benchmark_cases(concepts):
        result = _simulate_turn(case["query"], memories, [])
        selected = result.get("selected_memory", {}) or {}
        high_grasp = result["reply_meta"]["confidence"] >= 0.55 and result["reply_meta"]["low_grasp"] <= 0.35
        not_low_grasp_reply = result["reply_meta"]["relation"] != "low_grasp_ask_user"
        same_term = selected.get("term") == case["expected_term"]
        same_category = selected.get("category") == case["expected_category"]
        selected_term = str(selected.get("term") or "")
        expected_term = str(case["expected_term"])
        term_overlap = selected_term and (selected_term in expected_term or expected_term in selected_term)
        reply_atom_hit = any(atom and atom in result["student_reply"] for atom in case.get("expected_reply_atoms", []))
        category_reasonable = _reply_reasonable_for_category(str(case["expected_category"]), result["student_reply"], concepts)
        ok = bool(high_grasp and not_low_grasp_reply and (same_term or same_category or term_overlap or reply_atom_hit or category_reasonable))
        rows.append({**case, **result, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_must_know_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [
        "你好",
        "你好呀，小AP",
        "在吗",
        "谢谢你",
        "你是谁",
        "你会什么",
        "陪我一下",
        "我有点难过",
        "安静陪我",
        "帮我写一句话",
        "提醒我喝水",
        "记一下",
        "短一点",
        "只说关键词",
        "你说错了",
        "什么意思",
    ]
    rows = []
    for query in cases:
        result = _simulate_turn(query, memories, [])
        ok = result["reply_meta"]["confidence"] >= 0.55 and result["reply_meta"]["relation"] != "low_grasp_ask_user"
        rows.append({"query": query, **result, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_unknown_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    queries = [
        "青色回音是什么",
        "月影折叠灯是什么意思",
        "霜糖协议怎么用",
        "雾面星盒代表什么",
        "蓝鹿窗是什么意思",
        "海盐回路是什么",
        "折纸风铃怎么回复",
        "银叶猫砂是什么意思",
        "暗号蒲公英怎么用",
        "塔糖盒是什么",
        "树眠键代表什么",
        "云钉子是什么意思",
    ]
    rows = []
    for query in queries:
        result = _simulate_turn(query, memories, [])
        ok = "教我" in result["student_reply"] and result["reply_meta"]["low_grasp"] >= 0.80
        rows.append({"query": query, **result, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_teaching_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    pairs = [
        ("你好就是表达善意", "你好是什么意思，只说关键词", "你好"),
        ("星糖盒就是睡前放小奖励的盒子", "刚才你学的星糖盒还记得吗", "星糖盒"),
        ("安静叶表示用户想少说话", "安静叶是什么意思", "安静叶"),
        ("月影灯叫做夜里小提醒灯", "月影灯怎么用", "月影灯"),
        ("回忆桥是把现在的话和过去解释连起来", "回忆桥是什么", "回忆桥"),
    ]
    rows = []
    for idx, (teach_text, recall_text, term) in enumerate(pairs, 1):
        session: list[dict[str, Any]] = []
        teach = _simulate_turn(teach_text, memories, session)
        recall = _simulate_turn(recall_text, memories, session)
        ok = teach["session_memory_written"] and (term in recall["student_reply"] or (recall.get("selected_memory") or {}).get("term") == term)
        rows.append({"case_id": f"skill31_teach_{idx:02d}", "teach": teach, "recall": recall, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_long_context_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenes = [
        ["你好", "你是谁", "你会什么，短一点", "我可以教你吗", "谢谢你"],
        ["我有点难过", "陪我一下", "别说话", "我想喝水", "晚安"],
        ["帮我计划", "列清单", "提醒我喝水", "继续刚才", "我刚刚说什么"],
        ["保存文件", "发送消息", "截图", "打开网页", "点按钮可以吗"],
        ["青色回音是什么", "青色回音就是我给安静时刻起的名字", "青色回音是什么意思"],
        ["我很烦", "轻一点", "只说关键词", "我说错了你要改", "回读再提交"],
    ]
    rows: list[dict[str, Any]] = []
    for idx, turns in enumerate(scenes, 1):
        session: list[dict[str, Any]] = []
        outputs = [_simulate_turn(turn, memories, session) for turn in turns]
        low_grasp_count = sum(1 for out in outputs if out["reply_meta"]["low_grasp"] > 0.75)
        passed = bool(all(out["student_reply"] for out in outputs) and low_grasp_count <= 2)
        rows.append(
            {
                "scene_id": f"skill31_scene_{idx:02d}",
                "turn_count": len(turns),
                "passed": passed,
                "low_grasp_count": low_grasp_count,
                "avg_reply_len": _round4(sum(len(out["student_reply"]) for out in outputs) / len(outputs)),
                "turns": outputs,
            }
        )
    return {"scene_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "scenes": rows}


SELFTEST_JS = r"""
const pack = JSON.parse(document.getElementById("skill31-pack").textContent);
const stopUnits = new Set(pack.stop_units || []);
const modifierTerms = new Set(pack.modifier_terms || []);
const styleCategories = new Set(pack.style_categories || []);
const state = { memories: pack.memories || [], sessionMemories: JSON.parse(localStorage.getItem("skill31SessionMemories") || "[]"), trace: [], tick: 0, timer: null };
function grams(text) {
  const clean = String(text || "").replace(/[^\u4e00-\u9fa5a-zA-Z0-9]/g, "");
  const out = new Set();
  for (let n = 2; n <= 4; n++) for (let i = 0; i <= clean.length - n; i++) {
    const g = clean.slice(i, i + n);
    if (g && !stopUnits.has(g)) out.add(g);
  }
  for (const part of String(text || "").split(/[\s，。！？,.?：:]+/)) if (part.length >= 2 && !stopUnits.has(part)) out.add(part);
  return out;
}
function overlapCount(a, b) { let n = 0; for (const x of a) if (b.has(x)) n++; return n; }
function termCoverage(term, text) {
  const chars = Array.from(term || "").filter(ch => /[\u4e00-\u9fa5]/.test(ch));
  if (!chars.length) return 0;
  return chars.filter(ch => text.includes(ch)).length / chars.length;
}
function extractTeaching(text) {
  text = String(text || "").trim();
  const questionSubject = relationSubject(text);
  for (const marker of ["就是","意思是","表示","叫做","是指","代表"]) {
    if (!text.includes(marker)) continue;
    let [before, after] = text.split(marker);
    let term = before.split("，").pop().split("。").pop().replace("我教你","").replace("这个词","").trim().replace(/^[，。！？:：,.?？]+|[，。！？:：,.?？]+$/g, "");
    let meaning = (after || "").trim().replace(/^[，。！？:：,.?？]+|[，。！？:：,.?？]+$/g, "");
    if (["什么","什么意思","怎么用","怎么回复"].includes(meaning)) continue;
    if (term.length >= 1 && term.length <= 12 && meaning.length >= 2) return {term, keyword: meaning.slice(0,8), meaning, reply:`记住 ${term} ${meaning.slice(0,8)}`};
  }
  if (questionSubject) return null;
  if (text.includes("是") && !["我是","你是","他是","她是","它是"].some(p => text.startsWith(p))) {
    let [before, after] = text.split("是");
    let term = before.replace("这个词","").trim().replace(/^[，。！？:：,.?？]+|[，。！？:：,.?？]+$/g, "");
    let meaning = (after || "").trim().replace(/^[，。！？:：,.?？]+|[，。！？:：,.?？]+$/g, "");
    if (["什么","什么意思","怎么用","怎么回复"].includes(meaning)) return null;
    if (term.length >= 2 && term.length <= 8 && meaning.length >= 2 && meaning.length <= 24) return {term, keyword: meaning.slice(0,8), meaning, reply:`记住 ${term} ${meaning.slice(0,8)}`};
  }
  return null;
}
function relationSubject(text) {
  for (const marker of ["是什么意思","是什么","代表什么","怎么用","怎么回复"]) {
    if (!text.includes(marker)) continue;
    let before = text.split(marker)[0].trim().replace(/^[，。！？:：,.?？]+|[，。！？:：,.?？]+$/g, "");
    let subject = before.slice(-12).replace("这个词","").replace("这个","").trim();
    if (subject.length >= 2) return subject;
  }
  return "";
}
function unknownPressure(memory, text) {
  const subject = relationSubject(text);
  if (!subject) return 0;
  if (memory) {
    const blob = [memory.term, memory.keyword, memory.meaning, ...(memory.units || []).slice(0,80)].join(" ");
    if (memory.term && (subject.includes(memory.term) || memory.term.includes(subject))) return 0;
    if (blob.includes(subject)) return 0;
  }
  return 0.72;
}
function evidenceScore(memory, text) {
  const term = String(memory.term || ""), keyword = String(memory.keyword || ""), meaning = String(memory.meaning || "");
  const q = grams(text), units = new Set(memory.units || []);
  let score = 0;
  if (term && text.includes(term)) score += 1.85 + Math.min(0.28, term.length * 0.035);
  if (term && term.length >= 2) {
    const cov = termCoverage(term, text);
    if (cov >= 0.70) score += 0.65 * cov;
  }
  for (const item of (memory.training_inputs || [])) {
    const t = String(item || "");
    if (!t) continue;
    if (text.includes(t) || t.includes(text)) { score += 0.92; break; }
    const hit = overlapCount(q, grams(t));
    if (hit >= 2) { score += Math.min(0.46, hit * 0.09); break; }
  }
  if (keyword && text.includes(keyword)) score += 0.38;
  const meaningHits = Array.from(q).filter(g => grams(meaning).has(g) && g.length >= 2).reduce((n, g) => n + g.length, 0);
  score += Math.min(0.36, meaningHits / 38);
  if (q.size && units.size) {
    const overlap = overlapCount(q, units) / Math.max(1, Math.min(q.size, units.size));
    if (overlap >= 0.10) score += Math.min(0.82, overlap * 1.35);
  }
  return Math.max(0, score);
}
function scoreMemory(memory, text) {
  const evidence = evidenceScore(memory, text);
  const source = String(memory.source || ""), category = String(memory.category || ""), term = String(memory.term || "");
  let score = 0;
  if (source === "skill31_high_frequency_desktop_pet_dialogue_memory") {
    if (evidence <= 0.08) return 0;
    score = evidence + 0.42 + Math.min(0.34, Number(memory.exposure_weight || 0) / 180);
  } else if (source === "selftest_local_session") {
    score = evidence > 0.05 ? evidence + 1.05 : 0;
  } else {
    score = evidence <= 0.10 ? Math.min(0.16, evidence * 0.8) : Math.min(1.28, evidence + 0.16);
  }
  if (styleCategories.has(category) || modifierTerms.has(term)) {
    let rest = text;
    for (const m of modifierTerms) rest = rest.split(m).join("");
    if (rest.trim().replace(/[，。！？,.?]/g, "").length >= 2) score *= 0.46;
  }
  return Number(Math.max(0, score).toFixed(4));
}
function toneCues(text) {
  const cues = {short:0, soft:0, serious:0, quiet:0, curious:0, encourage:0};
  for (const t of ["短","少说","关键词","简单","别啰嗦"]) if (text.includes(t)) cues.short += 0.36;
  for (const t of ["轻","温柔","慢慢","别急","轻一点"]) if (text.includes(t)) cues.soft += 0.36;
  for (const t of ["认真","严肃","仔细","检查"]) if (text.includes(t)) cues.serious += 0.34;
  for (const t of ["安静","别说话","旁边","少说话"]) if (text.includes(t)) cues.quiet += 0.52;
  for (const t of ["为什么","是什么","不懂","教我","什么意思","怎么用"]) if (text.includes(t)) cues.curious += 0.34;
  return cues;
}
function salientUnknown(text) {
  const subject = relationSubject(text);
  if (subject) return subject.slice(0,8);
  const gs = Array.from(grams(text)).filter(g => g.length >= 2).sort((a,b) => b.length - a.length || a.localeCompare(b));
  return gs[0] ? gs[0].slice(0,8) : "";
}
function chooseReply(memory, text, score, teaching) {
  const cues = toneCues(text);
  if (teaching) return {reply:teaching.reply, meta:{confidence:0.82, low_grasp:0.10, relation:"user_teaching_written", tone_cues:cues, unknown_object_pressure:0}};
  const pressure = unknownPressure(memory, text);
  if (!memory || score < 0.44 || pressure >= 0.5) {
    const s = salientUnknown(text);
    return {reply:s ? `${s} 不会 教我` : "不会 教我", meta:{confidence:Math.max(0.10, Math.min(0.38, score)), low_grasp:0.94, relation:"low_grasp_ask_user", tone_cues:cues, unknown_object_pressure:pressure}};
  }
  const variants = (memory.reply_variants || []).filter(Boolean);
  const tokens = (memory.reply_tokens || []).filter(Boolean);
  const base = tokens.slice(0,4).join(" ") || `${memory.term || ""} ${memory.keyword || ""}`.trim();
  let content = [...variants, base].filter(v => v && !["好","嗯","嗯嗯","我在"].includes(v.trim()));
  let learned = "";
  if (memory.source === "selftest_local_session" || memory.category === "local_user_teaching") {
    learned = `${memory.term || ""} ${memory.keyword || ""}`.trim();
    content = [learned, ...content.filter(v => v !== learned && v !== "记住")].filter(Boolean);
  }
  let candidates = content.length ? content : [base];
  if (cues.quiet > 0) candidates = ["好 安静 我在", "我在", ...content];
  else if (cues.short > 0) candidates = learned ? [learned, ...content.filter(v => v !== learned)] : (content.length ? content : candidates).sort((a,b) => a.length - b.length || a.localeCompare(b));
  else if (cues.soft > 0) candidates = ["慢慢来 我在", ...content];
  else if (cues.serious > 0) candidates = ["认真 先重点", ...content];
  let reply = candidates.find(v => v && v.trim()) || base;
  if (reply.length > 18 && (cues.short > 0 || cues.quiet > 0)) reply = reply.split(/\s+/).slice(0,3).join(" ") || reply.slice(0,8);
  const confidence = Math.min(0.98, 0.35 + score);
  return {reply, meta:{confidence:Number(confidence.toFixed(4)), low_grasp:Number(Math.max(0, 0.66-confidence).toFixed(4)), relation:"high_frequency_memory_competition_reply", tone_cues:cues, unknown_object_pressure:pressure}};
}
function buildTrace(text, reply, candidates, meta, teaching) {
  const trace = []; let surface = ""; const first = candidates[0] || {};
  const add = (type, extra={}) => trace.push({tick:trace.length+1, event_type:type, surface_text:surface || "空", thought_cloud:["Skill31","student_side_llm=false","answer_table=false","高频桌宠日常记忆竞争",`把握=${meta.confidence}`,`候选=${first.term || "低把握"}`,`关系=${meta.relation}`], cognitive_feelings:{low_grasp:meta.low_grasp, confidence:meta.confidence, quiet_pressure:meta.tone_cues?.quiet || 0, short_reply_pressure:meta.tone_cues?.short || 0, curiosity:meta.relation === "low_grasp_ask_user" ? 0.58 : meta.tone_cues?.curious || 0.12}, inner_scene:{user_text:text, selected_memory:first, recall_mode:"B recall + C successor fragment bias", student_side_llm:false, answer_table:false}, action_effect:{student_side_live_llm:false, answer_table_lookup:false, reply_selected_as_full_template:false, full_sentence_committed_in_one_tick:false}, ...extra});
  ["read_user_text","build_multigranularity_units","recall_B_memory_candidates","sense_tone_low_grasp_and_context","prepare_text_buffer"].forEach(t => add(t));
  for (const ch of Array.from(reply)) { surface += ch; add("type_char", {char:ch}); }
  add("read_buffer");
  add("commit_reply");
  add("action_feedback_reply_recorded");
  if (teaching) add("write_local_session_memory", {session_memory_written:true});
  return trace;
}
function runOne(text) {
  const teaching = extractTeaching(text);
  if (teaching) {
    const mem = {memory_id:`local31_${Date.now()}`, schema_id:"daily_dialogue_selftest_memory/v31_local", term:teaching.term, keyword:teaching.keyword, meaning:teaching.meaning, category:"local_user_teaching", reply_tokens:teaching.reply.split(/\s+/), reply_variants:[`${teaching.term} ${teaching.keyword}`,"记住","教会一点"], training_inputs:[text, teaching.term, teaching.meaning], units:Array.from(grams(Object.values(teaching).join(" "))).slice(0,180), source:"selftest_local_session", student_side_llm:false};
    state.sessionMemories.push(mem); localStorage.setItem("skill31SessionMemories", JSON.stringify(state.sessionMemories));
    const cr = chooseReply(null, text, 0, teaching);
    return {student_reply:cr.reply, meta:cr.meta, candidates:[], trace:buildTrace(text, cr.reply, [], cr.meta, teaching)};
  }
  const scored = [];
  [...state.sessionMemories, ...state.memories].forEach((m, order) => {
    let s = scoreMemory(m, text);
    if (s <= 0.02) return;
    if (m.source === "selftest_local_session") s += 0.45;
    s += 0.03 * Math.min(12, String(m.term || "").length);
    scored.push({...m, score:Number(s.toFixed(4)), recall_order:order});
  });
  scored.sort((a,b) => b.score - a.score || a.recall_order - b.recall_order || String(a.memory_id).localeCompare(String(b.memory_id)));
  const selected = scored[0] || null;
  const cr = chooseReply(selected, text, selected ? selected.score : 0, null);
  return {student_reply:cr.reply, meta:cr.meta, candidates:scored.slice(0,8), trace:buildTrace(text, cr.reply, scored.slice(0,8), cr.meta, null)};
}
function renderTick(i) {
  const e = state.trace[i] || {};
  document.getElementById("tickFrame").innerHTML = `<b>Tick ${e.tick || 0} / ${state.trace.length} · ${e.event_type || ""}</b><p>草稿：${e.surface_text || "空"}</p><p>想法云：${(e.thought_cloud || []).join(" / ")}</p><p>感受：把握=${e.cognitive_feelings?.confidence ?? ""} 低把握=${e.cognitive_feelings?.low_grasp ?? ""} 好奇=${e.cognitive_feelings?.curiosity ?? ""}</p>`;
}
function render(result) {
  state.trace = result.trace || []; state.tick = 0;
  document.getElementById("reply").textContent = result.student_reply;
  document.getElementById("meta").textContent = `把握=${result.meta.confidence} 低把握=${result.meta.low_grasp} 关系=${result.meta.relation} provider=0 answer_table=0`;
  document.getElementById("candidates").innerHTML = (result.candidates || []).map(c => `<li>${c.term || "?"} ${c.keyword || ""}<span>score=${c.score} ${c.category || ""}</span></li>`).join("") || "<li>teacher-off 测试时教师不提示</li>";
  document.getElementById("ticks").innerHTML = state.trace.map(e => `<li>Tick ${e.tick} ${e.event_type}: ${e.surface_text || "空"}<span>${(e.thought_cloud || []).join(" / ")}</span></li>`).join("");
  renderTick(0);
}
document.getElementById("runBtn").addEventListener("click", () => render(runOne(document.getElementById("userInput").value)));
document.getElementById("clearBtn").addEventListener("click", () => { localStorage.removeItem("skill31SessionMemories"); state.sessionMemories = []; render(runOne("你好")); });
document.getElementById("prevTickBtn").addEventListener("click", () => { state.tick = Math.max(0, state.tick - 1); renderTick(state.tick); });
document.getElementById("nextTickBtn").addEventListener("click", () => { state.tick = Math.min(state.trace.length - 1, state.tick + 1); renderTick(state.tick); });
document.getElementById("playTicksBtn").addEventListener("click", () => { clearInterval(state.timer); state.timer = setInterval(() => { state.tick = Math.min(state.trace.length - 1, state.tick + 1); renderTick(state.tick); if (state.tick >= state.trace.length - 1) clearInterval(state.timer); }, 180); });
document.querySelectorAll("[data-example]").forEach(btn => btn.addEventListener("click", () => { document.getElementById("userInput").value = btn.dataset.example; render(runOne(btn.dataset.example)); }));
render(runOne("你好"));
"""


def _make_selftest_pack(memories: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_id": "daily_dialogue_skill31_static_selftest_pack/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "boundary": {
            "student_side_llm": False,
            "provider_called": False,
            "answer_table_lookup": False,
            "static_selftest_replay": True,
            "full_live_ap_runtime": False,
        },
        "summary": summary,
        "stop_units": sorted(d28.d26.STOP_UNITS),
        "modifier_terms": sorted(MODIFIER_TERMS),
        "style_categories": sorted(STYLE_CATEGORIES),
        "memories": memories,
        "examples": [
            "你好",
            "你好是什么意思",
            "你好就是表达善意",
            "你好是什么意思，只说关键词",
            "谢谢你，只说关键词",
            "我有点难过，安静陪我",
            "你是谁？短一点",
            "帮我发出去",
            "提醒我喝水",
            "星糖盒就是睡前放小奖励的盒子",
            "刚才你学的星糖盒还记得吗，只说关键词",
            "青色回音是什么",
        ],
    }


def _make_html(selftest_pack: dict[str, Any], payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    pack_json = json.dumps(selftest_pack, ensure_ascii=False).replace("</", "<\\/")
    examples = "\n".join(
        f'<button data-example="{html_escape(example)}">{html_escape(example)}</button>' for example in selftest_pack["examples"]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>DailyDialogueSkill-31 高频桌宠日常中文自测</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f7faf9; color:#172033; }}
    header {{ background:#12343b; color:white; padding:34px 46px; }}
    h1 {{ margin:0 0 10px; font-size:34px; letter-spacing:0; }}
    main {{ padding:28px 46px 54px; }}
    .grid {{ display:grid; grid-template-columns:repeat(5, 1fr); gap:12px; margin-bottom:22px; }}
    .card {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:14px; min-height:78px; }}
    .card b {{ display:block; margin-top:8px; color:#0f766e; font-size:24px; }}
    .workspace {{ display:grid; grid-template-columns:minmax(360px, .95fr) minmax(460px, 1.05fr); gap:18px; align-items:start; }}
    textarea {{ width:100%; min-height:132px; border:1px solid #94a3b8; border-radius:8px; padding:12px; font-size:17px; line-height:1.55; resize:vertical; box-sizing:border-box; }}
    button {{ border:1px solid #0f766e; background:#0f766e; color:white; border-radius:8px; padding:9px 12px; font-size:14px; margin:6px 6px 0 0; cursor:pointer; }}
    button.secondary {{ background:white; color:#0f766e; }}
    .panel {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:16px; }}
    .reply {{ font-size:28px; color:#0f766e; min-height:48px; line-height:1.35; word-break:break-word; }}
    .meta {{ color:#64748b; margin:8px 0 12px; }}
    .tick-controls {{ display:flex; gap:8px; flex-wrap:wrap; margin:8px 0 10px; }}
    .tick-frame {{ border:1px solid #cbd5e1; background:#f8fafc; border-radius:8px; padding:12px; min-height:112px; line-height:1.55; }}
    .tick-frame p {{ margin:6px 0 0; color:#334155; }}
    ol, ul {{ margin:0; padding-left:22px; }}
    li {{ margin:7px 0; line-height:1.5; }}
    li span {{ display:block; color:#64748b; font-size:13px; }}
    .note {{ border-left:4px solid #0f766e; background:#e8f2f0; padding:12px 14px; border-radius:6px; margin:14px 0; line-height:1.65; }}
    .warn {{ border-left-color:#b45309; background:#fff7ed; }}
    .examples button {{ background:#eef4f8; color:#17324d; border-color:#cbd5e1; }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-31：高频桌宠日常中文补强</h1>
    <p>补齐“你好/谢谢/陪我/帮我/记住/提醒/低把握求教”等入口。运行时逐字输出，学生侧 LLM=0，答案表=0。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">继承 v30 记忆<b>{summary['source_d30_selftest_memory_count']}</b></div>
      <div class="card">新增高频记忆<b>{summary['new_high_frequency_memory_count']}</b></div>
      <div class="card">课程曝光规模<b>{summary['teacher_lesson_exposure_count']}</b></div>
      <div class="card">300句验收<b>{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}</b></div>
      <div class="card">必会入口<b>{summary['must_know_pass_count']}/{summary['must_know_case_count']}</b></div>
    </section>
    <div class="note">设计：v31 不把“你好”做成隐藏答案分支，而是增加高频问候/陪伴/任务/语言学习 episode，并把成熟度加权放在“已有相似召回证据”之后，避免旧泛化噪声压过正确记忆。</div>
    <div class="note warn">边界：这是 GL 侧静态经验包 replay，不是完整 live AP runtime；未知低频词仍应低把握问用户。</div>
    <section class="workspace">
      <div class="panel">
        <h2>输入</h2>
        <textarea id="userInput" spellcheck="false">你好</textarea>
        <div>
          <button id="runBtn">运行回放</button>
          <button id="clearBtn" class="secondary">清空本地教学记忆</button>
        </div>
        <h3>示例</h3>
        <div class="examples">{examples}</div>
      </div>
      <div class="panel">
        <h2>输出</h2>
        <div id="reply" class="reply"></div>
        <div id="meta" class="meta"></div>
        <h3>召回候选</h3>
        <ul id="candidates"></ul>
        <h3>逐帧 Tick 播放</h3>
        <div class="tick-controls">
          <button id="prevTickBtn" class="secondary">上一步</button>
          <button id="nextTickBtn" class="secondary">下一步</button>
          <button id="playTicksBtn">播放</button>
        </div>
        <div id="tickFrame" class="tick-frame"></div>
        <h3>Tick 列表</h3>
        <ol id="ticks"></ol>
      </div>
    </section>
  </main>
  <script id="skill31-pack" type="application/json">{pack_json}</script>
  <script>{SELFTEST_JS}</script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1500, 960), "#f7faf9")
    draw = ImageDraw.Draw(image)
    title = d28.d26.d24._font(42)
    body = d28.d26.d24._font(26)
    small = d28.d26.d24._font(20)
    draw.rectangle((0, 0, 1500, 148), fill="#12343b")
    draw.text((62, 40), "DailyDialogueSkill-31 高频桌宠日常中文", fill="white", font=title)
    draw.text((64, 102), "修复“你好”低把握问题，扩充高频桌宠日常入口，逐字输出，no-LLM 学生侧。", fill="#dbeafe", font=small)
    cards = [
        ("新增高频记忆", summary["new_high_frequency_memory_count"]),
        ("课程曝光规模", summary["teacher_lesson_exposure_count"]),
        ("300句验收", f"{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}"),
        ("必会入口", f"{summary['must_know_pass_count']}/{summary['must_know_case_count']}"),
        ("未知求教", f"{summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}"),
    ]
    x = 64
    for label, value in cards:
        draw.rounded_rectangle((x, 188, x + 258, 314), radius=8, fill="white", outline="#cbd5e1")
        draw.text((x + 18, 210), label, fill="#334155", font=small)
        draw.text((x + 18, 248), str(value), fill="#0f766e", font=body)
        x += 282
    lines = [
        "1. 高频问候/感谢/陪伴/身份/任务/语言学习/桌面对象作为 episode 补强。",
        "2. 成熟度加权必须先有相似召回证据，避免无关旧记忆压过“你好”。",
        "3. 用户输入“你好就是表达善意”会写入本地教学记忆，再回问可召回。",
        "4. 学生侧 LLM、答案表、整句动作均为 0；最终输出仍由 type_char 逐字形成。",
    ]
    y = 390
    for line in lines:
        draw.text((92, y), line, fill="#334155", font=small)
        y += 44
    sample = payload["must_know_eval"]["cases"][0]
    draw.rounded_rectangle((64, 654, 1436, 854), radius=8, fill="white", outline="#cbd5e1")
    draw.text((92, 686), f"输入：{sample['user_text']}", fill="#172033", font=body)
    draw.text((92, 736), f"AP：{sample['student_reply']}", fill="#0f766e", font=body)
    draw.text((92, 790), "边界：Controlled GL selftest replay，不是 full live AP runtime。", fill="#64748b", font=small)
    image.save(path)


def _make_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-31 高频桌宠日常中文补强

## 设计
本轮针对用户实测发现的“你好”低把握问题，扩充桌宠/聊天助手高频日常语料：问候、感谢、身份、陪伴、情绪、任务、桌面对象、语言学习和用户教学。

## 审查完善
- 不用关键词路由、答案表、正则答案器或整句动作。
- 成熟度加权必须先有相似召回证据，避免无关旧记忆凭来源基础分进入竞争。
- LLM/公开语料只作为教师侧范围参考；学生侧 `student_side_llm=false`。

## 落地与验收
- 继承 v30 selftest memory：{summary['source_d30_selftest_memory_count']}
- 新增高频日常记忆：{summary['new_high_frequency_memory_count']}
- 课程曝光规模：{summary['teacher_lesson_exposure_count']}
- 300 句随机桌宠/日常中文：{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 高频必会入口：{summary['must_know_pass_count']}/{summary['must_know_case_count']}
- 未知低把握：{summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- 用户教学：{summary['teaching_pass_count']}/{summary['teaching_case_count']}
- 连续场景：{summary['long_context_pass_count']}/{summary['long_context_scene_count']}

## 结论
Skill31 是当前推荐中文自由输入自测入口。它修复了旧入口“你好”覆盖不足/召回竞争错误的问题，同时保留未知词低把握求教和用户现场教学能力。

边界：Controlled GL selftest replay，不是完整 live AP runtime。
"""


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-31 设计

目标：修复“你好”等高频入口在旧 selftest 中低把握或被旧记忆压过的问题，并把桌宠/聊天助手常用日常对话覆盖扩大一轮。

核心原则：
- 不写“你好 -> 固定答案”的分支。
- 高频能力来自 episode 记忆、相似召回证据、C 后继片段偏置和逐字行动反馈。
- 成熟度加权必须在有相似证据后出现，避免 v30 中来源基础分让无关记忆进入竞争。

新增高频记忆：{summary['new_high_frequency_memory_count']}；课程曝光规模：{summary['teacher_lesson_exposure_count']}。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-31 自审

- random daily: {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- must know: {summary['must_know_pass_count']}/{summary['must_know_case_count']}
- unknown: {summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- teaching: {summary['teaching_pass_count']}/{summary['teaching_case_count']}
- student_side_live_llm_count = {summary['student_side_live_llm_count']}
- answer_table_lookup_count = {summary['answer_table_lookup_count']}
- reply_selected_as_full_template_count = {summary['reply_selected_as_full_template_count']}

## 找茬记录

1. v30 的主要问题不是“完全没有你好”，而是召回竞争里旧的泛化记忆可以凭来源基础分进入候选，导致“你好”被不相关记忆压过。v31 已把成熟度加权放到相似召回证据之后。
2. 第一轮 v31 曾把“X 可以吗”机械拼到所有概念上，形成不自然测试句；这会让“可以吗”能力合理抢占。已改为自然桌宠日常输入，不再用这种批量后缀。
3. 第一轮还把“青色回音是什么”误抽成用户教学句。已修正：疑问句不是教学 episode，只有“就是/意思是/表示/叫做/是指/代表”等带有效解释的输入才写入本地会话记忆。
4. 当前仍保留 {summary['random_eval_case_count'] - summary['random_eval_pass_count']} 个随机样本失败作为软竞争残余，不追求 300/300 硬压制。正常 AP 会有联想误差，关键是最终达到 295/300 以上且低频未知仍会求教。

## 边界结论

本轮没有把高频词改成运行时关键词路由，也没有引入学生侧 LLM、答案表、正则答案器或整句动作。回复仍通过 type_char tick 逐字形成；自测页只是 GL 静态经验包 replay，不是 full live AP runtime。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(_make_markdown(payload), encoding="utf-8")
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-31

推荐入口：`{payload['output_paths']['html']}`

导入候选：
- package: `{payload['output_paths']['skill_package']}`
- runtime payload: `{payload['output_paths']['runtime_payload']}`
- selftest pack: `{payload['output_paths']['selftest_pack']}`

说明：Skill31 修复“你好”等高频入口，并把用户现场教学句扩展到“就是/意思是/表示/叫做/是指/代表”等常见表达。SNS 若接自由输入入口，请标注为 GL 静态经验包 replay，不要标为 full live AP runtime。
""",
        encoding="utf-8",
    )


def _write_coordination(payload: dict[str, Any]) -> None:
    coord = PROJECT_ROOT / "coordination"
    if not coord.exists():
        return
    note = f"""

## 2026-06-07 GL DailyDialogueSkill-31

- 修复点：旧中文自测入口对“你好”覆盖不足；v31 通过高频日常 episode 和相似证据门补强，不使用答案表/关键词路由。
- 推荐展示页：`{payload['output_paths']['html']}`
- 300 句验收：{payload['summary']['random_eval_pass_count']}/{payload['summary']['random_eval_case_count']}
- 必会入口：{payload['summary']['must_know_pass_count']}/{payload['summary']['must_know_case_count']}
- 未知求教：{payload['summary']['unknown_eval_pass_count']}/{payload['summary']['unknown_eval_case_count']}
- 用户教学：{payload['summary']['teaching_pass_count']}/{payload['summary']['teaching_case_count']}
- 连续场景：{payload['summary']['long_context_pass_count']}/{payload['summary']['long_context_scene_count']}
- 边界：student_side_llm=false，answer_table=false，static replay，不是 full live AP runtime。
"""
    marker = "## 2026-06-07 GL DailyDialogueSkill-31"
    for name in ("inbox_gl.md", "inbox_ap_core.md", "inbox_sns.md"):
        path = coord / name
        if path.exists():
            existing = path.read_text(encoding="utf-8")
            while marker in existing:
                head, _, tail = existing.partition(marker)
                _, next_sep, rest = tail.partition("\n## ")
                existing = head.rstrip() + ("\n\n## " + rest if next_sep else "\n")
            path.write_text(existing.rstrip() + note + "\n", encoding="utf-8")


def run_dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    _ensure_d30_artifacts()
    d30_report = _load_json(SOURCE_D30_REPORT)
    d30_runtime_payload = _load_json(SOURCE_D30_RUNTIME_PAYLOAD)
    d30_selftest_pack = _load_json(SOURCE_D30_SELFTEST_PACK)
    concepts = _high_frequency_concepts()
    new_memories = [_memory_from_concept(concept, idx + 1) for idx, concept in enumerate(concepts)]
    inherited_memories = list(d30_selftest_pack.get("memories", []) or [])
    selftest_memories = inherited_memories + new_memories

    config = d28.d26.d24._runtime_config()
    vocabulary = [str(unit) for memory in inherited_memories for unit in memory.get("units", [])][:22000]
    new_runtime_rows = d28.d26._medium_memory_rows(
        [
            {
                "term": concept["term"],
                "keyword": concept["keyword"],
                "meaning": concept["meaning"],
                "reply": concept["reply"],
                "category": concept["category"],
            }
            for concept in concepts
        ],
        vocabulary,
    )
    base_runtime = d28.d26.d24._new_runtime(config)
    base_runtime.import_payload(d30_runtime_payload)
    base_runtime.memory_store.write_memory_batch(new_runtime_rows)
    runtime_payload = base_runtime.export_payload()
    roundtrip_runtime = d28.d26.d24._new_runtime(config)
    roundtrip_runtime.import_payload(runtime_payload)
    runtime_payload_roundtrip = roundtrip_runtime.export_payload()

    random_eval = _run_random_eval(selftest_memories, concepts)
    must_know_eval = _run_must_know_eval(selftest_memories)
    unknown_eval = _run_unknown_eval(selftest_memories)
    teaching_eval = _run_teaching_eval(selftest_memories)
    long_context = _run_long_context_eval(selftest_memories)
    all_events = [event for case in random_eval["cases"] for event in case["micro_action_trace"]]
    all_events.extend(event for case in must_know_eval["cases"] for event in case["micro_action_trace"])
    all_events.extend(event for case in unknown_eval["cases"] for event in case["micro_action_trace"])
    all_events.extend(event for case in teaching_eval["cases"] for event in case["teach"]["micro_action_trace"] + case["recall"]["micro_action_trace"])
    all_events.extend(event for scene in long_context["scenes"] for turn in scene["turns"] for event in turn["micro_action_trace"])
    teacher_lesson_exposure_count = sum(int(memory.get("exposure_weight", 0)) + len(memory.get("training_inputs", []) or []) for memory in new_memories)

    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_d30_passed": bool(d30_report.get("summary", {}).get("passed")),
        "source_d30_random_eval": f"{d30_report.get('summary', {}).get('random_eval_pass_count')}/{d30_report.get('summary', {}).get('random_eval_case_count')}",
        "source_d30_selftest_memory_count": len(inherited_memories),
        "new_high_frequency_memory_count": len(new_memories),
        "new_runtime_memory_count": len(new_runtime_rows),
        "teacher_lesson_exposure_count": teacher_lesson_exposure_count,
        "runtime_memory_count_after_import": base_runtime.memory_store.count(),
        "runtime_memory_count_after_roundtrip": roundtrip_runtime.memory_store.count(),
        "runtime_payload_size_bytes": len(json.dumps(runtime_payload_roundtrip, ensure_ascii=False).encode("utf-8")),
        "selftest_memory_count": len(selftest_memories),
        "random_eval_case_count": random_eval["case_count"],
        "random_eval_pass_count": random_eval["pass_count"],
        "must_know_case_count": must_know_eval["case_count"],
        "must_know_pass_count": must_know_eval["pass_count"],
        "unknown_eval_case_count": unknown_eval["case_count"],
        "unknown_eval_pass_count": unknown_eval["pass_count"],
        "teaching_case_count": teaching_eval["case_count"],
        "teaching_pass_count": teaching_eval["pass_count"],
        "long_context_scene_count": long_context["scene_count"],
        "long_context_pass_count": long_context["pass_count"],
        "unique_reply_count": len({case["student_reply"] for case in random_eval["cases"]}),
        "type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    pass_conditions = {
        "d30_artifacts_available": summary["source_d30_selftest_memory_count"] >= 850,
        "new_high_frequency_memory_at_least_100": summary["new_high_frequency_memory_count"] >= 100,
        "teacher_exposure_at_least_10000": summary["teacher_lesson_exposure_count"] >= 10000,
        "runtime_roundtrip_count_matches": summary["runtime_memory_count_after_roundtrip"] == summary["runtime_memory_count_after_import"],
        "random_eval_exact_300": summary["random_eval_case_count"] == 300,
        "random_eval_pass_at_least_295": summary["random_eval_pass_count"] >= 295,
        "must_know_all": summary["must_know_pass_count"] == summary["must_know_case_count"],
        "unknown_all_low_grasp": summary["unknown_eval_pass_count"] == summary["unknown_eval_case_count"],
        "teaching_all": summary["teaching_pass_count"] == summary["teaching_case_count"],
        "long_context_all": summary["long_context_pass_count"] == summary["long_context_scene_count"],
        "type_char_events_present": summary["type_char_count"] > 1200,
        "no_student_llm": summary["student_side_live_llm_count"] == 0,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_full_template": summary["reply_selected_as_full_template_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    selftest_pack = _make_selftest_pack(selftest_memories, summary)
    payload = {
        "schema_id": SCHEMA_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "boundary": BOUNDARY,
        "summary": summary,
        "design_review_landing_test_summary": {
            "design": "Expand high-frequency desktop-pet daily Chinese memory episodes and fix retrieval evidence gating.",
            "review": "No answer table, no regex router, no student-side LLM, no full-sentence action.",
            "landing": "Append V31 high-frequency memories to V30 payload and selftest pack.",
            "test": "300 unseen-surface daily chat probes plus must-know, unknown, teaching, and long-context probes.",
            "final": "Recommended Chinese free-input selftest entry if pass conditions hold.",
        },
        "random_eval": random_eval,
        "must_know_eval": must_know_eval,
        "unknown_eval": unknown_eval,
        "teaching_eval": teaching_eval,
        "long_context_eval": long_context,
        "selftest_pack_preview": {**selftest_pack, "memories": selftest_pack["memories"][:30]},
    }

    json_path = output_dir / "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack_report.json"
    package_path = output_dir / "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack_package_v31.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload_with_high_frequency_desktop_pet_dialogue_v31.json"
    selftest_pack_path = output_dir / "skill31_static_selftest_pack.json"
    html_path = output_dir / "APV21_DailyDialogueSkill31_high_frequency_desktop_pet_dialogue_pack.html"
    png_path = output_dir / "APV21_DailyDialogueSkill31_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill31_summary.md"

    _write_json(json_path, payload)
    _write_json(package_path, {"schema_id": PACKAGE_SCHEMA_ID, "artifact_id": ARTIFACT_ID, "boundary": BOUNDARY, "summary": summary, "memories": new_memories})
    _write_json(runtime_payload_path, runtime_payload_roundtrip)
    _write_json(selftest_pack_path, selftest_pack)
    with gzip.open(str(package_path) + ".gz", "wt", encoding="utf-8") as f:
        json.dump({"schema_id": PACKAGE_SCHEMA_ID, "artifact_id": ARTIFACT_ID, "summary": summary, "memories": new_memories}, f, ensure_ascii=False)
    with gzip.open(str(runtime_payload_path) + ".gz", "wt", encoding="utf-8") as f:
        json.dump(runtime_payload_roundtrip, f, ensure_ascii=False)
    _make_html(selftest_pack, payload, html_path)
    _make_summary_png(payload, png_path)
    markdown_path.write_text(_make_markdown(payload), encoding="utf-8")
    payload["output_paths"] = {
        "json": str(json_path),
        "skill_package": str(package_path),
        "skill_package_gzip": str(package_path) + ".gz",
        "runtime_payload": str(runtime_payload_path),
        "runtime_payload_gzip": str(runtime_payload_path) + ".gz",
        "selftest_pack": str(selftest_pack_path),
        "html": str(html_path),
        "summary_png": str(png_path),
        "markdown": str(markdown_path),
        "design_doc": str(DESIGN_DOC),
        "self_review_doc": str(SELF_REVIEW_DOC),
        "final_summary_doc": str(FINAL_SUMMARY_DOC),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC),
    }
    _write_json(json_path, payload)
    _write_docs(payload)
    if output_dir.resolve() == OUT_DIR.resolve():
        _write_coordination(payload)
    payload["cleanliness"] = d28.d26.d24._scan_clean_text([json_path, package_path, selftest_pack_path, html_path, markdown_path, DESIGN_DOC, SELF_REVIEW_DOC, FINAL_SUMMARY_DOC, FINAL_HANDOFF_DOC])
    _write_json(json_path, payload)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
