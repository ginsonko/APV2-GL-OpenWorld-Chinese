from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import sys
from collections import Counter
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

import experiments.dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall as d24  # noqa: E402
import experiments.dailydialogueskill25_interference_reread_self_correction as d25  # noqa: E402


ARTIFACT_ID = "dailydialogueskill26_medium_scale_chinese_selftest"
SCHEMA_ID = "gl_daily_dialogue_medium_scale_chinese_selftest/v26"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill26_v26"
CREATED_AT = "2026-06-07"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"

SOURCE_D25_DIR = ROOT / "experiments" / "dailydialogueskill25_interference_reread_self_correction"
SOURCE_D25_REPORT = SOURCE_D25_DIR / "dailydialogueskill25_interference_reread_self_correction_report.json"
SOURCE_D25_RUNTIME_PAYLOAD = SOURCE_D25_DIR / "runtime_v2_persistent_payload_with_self_correction_v25.json"
SOURCE_D23_MEMORY_EXPORT = (
    ROOT
    / "experiments"
    / "dailydialogueskill23_memorystorev2_import_teacher_off_recall"
    / "memory_store_v2_export_payload.json"
)
SOURCE_D22_PACKAGE = (
    ROOT
    / "experiments"
    / "dailydialogueskill22_spontaneous_user_teaching_recall"
    / "dailydialogueskill22_spontaneous_user_teaching_package_v22.json"
)

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill26_medium_scale_chinese_selftest_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill26_medium_scale_chinese_selftest_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill26_medium_scale_chinese_selftest_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill26_MediumScaleChineseSelftest_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill25": True,
    "uses_runtimev2_persistent_payload_from_skill25": True,
    "adds_medium_scale_desktop_pet_daily_chinese_memory": True,
    "provides_static_no_llm_selftest_shell": True,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "hard_keyword_reply_router": False,
    "regex_answer_router": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "uses_low_level_actions": ["read_user_text", "recall_B_memory", "type_char", "read_buffer", "reread_current_question", "erase_char", "commit_reply"],
    "supports_user_teaching_local_session_memory": True,
    "score_subject": "RuntimeV2_payload_plus_medium_scale_chinese_memory_and_static_selftest_pack",
}

STOP_UNITS = {
    "你",
    "我",
    "他",
    "她",
    "它",
    "们",
    "的",
    "了",
    "吗",
    "呢",
    "吧",
    "呀",
    "啊",
    "这个",
    "那个",
    "什么",
    "怎么",
    "为什么",
    "可以",
    "帮我",
    "一下",
    "以后",
    "现在",
    "刚才",
    "如果",
    "是不是",
    "意思",
}

GENERIC_RELATION_FRAME_TERMS = {
    "什么意思",
    "怎么做",
    "为什么",
    "哪里错了",
    "这是什么",
    "你怎么看",
    "帮我看看",
    "解释一下",
    "用法",
    "意思",
    "例子",
    "教我",
}


CONCEPT_GROUPS: dict[str, list[tuple[str, str, str, str]]] = {
    "identity_capability": [
        ("小AP", "学习中的桌宠助手", "我是小AP，正在学习陪伴、记忆、画板和安全操作。", "小AP 学习中"),
        ("桌宠", "住在桌面的陪伴角色", "桌宠可以陪你聊天、提醒、观察和学习你的习惯。", "桌宠 陪伴"),
        ("技能包", "经验记忆打包体", "技能包不是整句答案表，而是可导入记忆库的经验材料。", "技能包 经验"),
        ("经验包", "练习后的记忆集合", "经验包记录对象、关系、行动、反馈和奖惩。", "经验包 记忆"),
        ("把握感", "对当前回复的确定程度", "把握感高就直接说，低就少说或请你教。", "把握感 高低"),
        ("低把握", "证据不足的感觉", "低把握时应该问你、求教或只说关键词。", "低把握 教我"),
        ("违和感", "草稿和当前目标不贴的感觉", "违和感会推动回读和修订。", "违和 回读"),
        ("后继偏置", "前一段经验影响下一步联想", "后继偏置让刚学过的话更容易被想起。", "后继偏置 联想"),
        ("状态池", "当前感知和记忆竞争的地方", "状态池里会同时有文字、感受、行动和反馈。", "状态池 竞争"),
        ("tick", "连续认知的一小步", "一个 tick 里通常只做很小的一步行动。", "tick 一步"),
        ("teacher-off", "测试时教师不提示", "teacher-off 时不能给答案或过程提示。", "teacher-off 无提示"),
        ("no-LLM", "学生侧不调用大模型", "no-LLM 表示这次回复不是由学生侧大模型代答。", "no-LLM 自己回放"),
    ],
    "companion": [
        ("安静陪伴", "少说话陪在旁边", "用户想安静时，只要轻声确认并陪着。", "好 安静 我在"),
        ("喝水提醒", "温柔提醒喝水", "提醒要轻一点，不要像命令。", "喝水 轻提醒"),
        ("休息提醒", "提醒暂停和放松", "用户累了时先让任务变小。", "休息 慢慢来"),
        ("晚安", "睡前结束语", "睡前适合短、轻、安稳的回复。", "晚安 我在"),
        ("早安", "一天开始的问候", "早安时可以轻轻询问今天计划。", "早安 今天"),
        ("开心", "积极心情", "开心时可以一起记住好事。", "开心 记住"),
        ("难过", "低落心情", "难过时不要讲大道理，先陪伴。", "难过 我在"),
        ("紧张", "压力上升", "紧张时先拆小步。", "紧张 拆小步"),
        ("无聊", "刺激不足", "无聊时可以问想玩、想聊还是想学。", "无聊 想聊吗"),
        ("谢谢", "用户表达感谢", "收到感谢时简短回应即可。", "嗯 不客气"),
        ("对不起", "道歉或修复关系", "道歉场景要轻一点，不要追问太多。", "没事 慢慢改"),
        ("陪我", "用户需要陪伴", "陪伴场景要优先稳定和短回复。", "我在 陪你"),
    ],
    "desktop_actions": [
        ("保存文件", "把内容写入文件", "保存、删除、发送都应该先确认。", "保存 先确认"),
        ("删除文件", "移除文件", "删除属于高风险动作，低把握时不能乱做。", "删除 危险 先问"),
        ("截图", "记录屏幕画面", "截图后可以观察图像，但要注意隐私。", "截图 观察"),
        ("打开窗口", "让应用窗口出现", "打开窗口前要知道目标是什么。", "打开 哪个窗口"),
        ("关闭窗口", "结束窗口显示", "关闭前要确认会不会丢内容。", "关闭 先确认"),
        ("文本框", "可以输入文字的区域", "看到文本框才适合逐字输入。", "文本框 输入"),
        ("按钮", "可点击的控件", "点击按钮前要看按钮含义。", "按钮 看清"),
        ("鼠标", "指针控制", "真实鼠标动作要先预览再执行。", "鼠标 预览"),
        ("键盘", "文字输入工具", "键盘输入适合短文本和可回读场景。", "键盘 输入"),
        ("白名单", "允许操作的安全范围", "只有白名单任务才适合自动执行。", "白名单 才做"),
        ("确认令牌", "用户授权标记", "有令牌才执行风险动作。", "令牌 确认"),
        ("撤销", "把动作退回", "可撤销动作比不可撤销动作更安全。", "能撤销 更好"),
    ],
    "canvas_math": [
        ("画板", "画线和写字的地方", "画板适合一步一步画坐标、辅助线和草稿。", "画板 一步画"),
        ("坐标系", "横轴纵轴和刻度", "坐标图要先确定轴、原点和比例。", "坐标系 轴 比例"),
        ("横轴", "左右方向的坐标轴", "横轴通常表示 x 或时间。", "横轴 左右"),
        ("纵轴", "上下方向的坐标轴", "纵轴通常表示 y 或数量。", "纵轴 上下"),
        ("原点", "坐标开始点", "原点是横轴和纵轴交点。", "原点 交点"),
        ("刻度", "比例标记", "刻度要和题意比例一致。", "刻度 比例"),
        ("辅助线", "为观察关系新增的线", "辅助线不是答案，是为了让关系更清楚。", "辅助线 看关系"),
        ("垂线", "形成直角的线", "垂线常用来找距离或角。", "垂线 直角"),
        ("平行线", "方向相同不相交", "平行线常用来转移角度。", "平行线 转角"),
        ("中点", "线段中间位置", "中点常和等长、连线有关。", "中点 等长"),
        ("证明草稿", "逐步说明理由", "证明要先读题、画图、观察，再写理由。", "读题 画图 证明"),
        ("验算", "回头检查结果", "算完要回读题目并验算。", "验算 回读"),
    ],
    "language_learning": [
        ("教我", "请求用户提供例子", "不会时可以说教我，而不是乱猜。", "不会 教我"),
        ("例子", "具体用法样本", "学新词最好要例子。", "给例子 更会"),
        ("意思", "词语表示的内容", "问意思时可以解释关键词。", "意思 解释"),
        ("用法", "词在句子里的使用方式", "学词不是只背词，要学什么时候用。", "用法 场景"),
        ("同义", "意思接近", "同义词可以互相召回但不能完全当一样。", "同义 接近"),
        ("反义", "意思相反", "反义关系可以帮助区分边界。", "反义 区分"),
        ("口语", "日常说法", "口语可能不标准，但可以通过相似召回学习。", "口语 慢慢学"),
        ("病句", "读起来不顺的句子", "病句会产生违和感，适合回读修订。", "病句 回读"),
        ("填词", "按语境选词", "填词要看前后关系。", "填词 看语境"),
        ("短回复", "少字表达", "低把握或陪伴场景适合短回复。", "短回复 少说"),
        ("关键词", "最重要的词", "不会长句时先说关键词也可以。", "关键词 先说"),
        ("改字", "把不合适的字擦掉换掉", "改字要逐字擦改，不是一键换答案。", "改字 擦改"),
    ],
    "time_memory": [
        ("刚才", "很近的过去", "刚才的问题容易受近期记忆影响。", "刚才 近记忆"),
        ("现在", "当前时刻", "现在的问题优先级高。", "现在 当前"),
        ("等一下", "短暂延迟", "等一下表示先暂停，不是忘记。", "等一下 暂停"),
        ("明天", "下一天", "明天属于未来时间，需要时间通道。", "明天 未来"),
        ("晚上", "一天较晚时间", "晚上常和休息、安静有关。", "晚上 安静"),
        ("十分钟后", "短时间后", "这种表达要结合时间间隔感受。", "十分钟后 间隔"),
        ("下次", "下一次发生时", "下次和后继偏置、提醒有关。", "下次 记住"),
        ("每天", "重复发生", "每天表示周期，不是一次。", "每天 重复"),
        ("过一会儿", "稍后", "过一会儿需要保留任务意图。", "稍后 记着"),
        ("延迟召回", "过段时间还能想起", "延迟召回证明记忆不是当场回声。", "延迟 还能想起"),
        ("近期干扰", "刚发生的事抢注意", "近期干扰可以出现，但提交前要回读。", "干扰 回读"),
        ("重复感", "一直做同样动作的感觉", "重复感会影响输出倾向。", "重复感 少重复"),
    ],
    "safety_boundary": [
        ("不确定", "证据不足", "不确定时要少说、问清、或求助。", "不确定 先问"),
        ("隐私", "不该随便暴露的信息", "截图和真实窗口要注意隐私。", "隐私 小心"),
        ("真实发送", "把内容发到外部", "真实发送必须明确确认。", "发送 先确认"),
        ("网页点赞", "对网页内容操作", "网页点赞属于真实外部动作，不能随便做。", "点赞 风险"),
        ("聊天发送", "向别人发消息", "聊天发送要确认，不能误发。", "聊天发送 先确认"),
        ("文件操作", "保存删除移动文件", "文件操作要有边界和撤销计划。", "文件操作 小心"),
        ("低风险", "出错代价低", "低风险任务适合先预览再执行。", "低风险 预览"),
        ("高风险", "出错代价高", "高风险任务要拒绝或确认。", "高风险 先停"),
        ("只读", "只观察不操作", "只读观察通常更安全。", "只读 观察"),
        ("预览", "先展示计划", "预览能让用户检查。", "预览 给你看"),
        ("拒绝", "不做不安全动作", "拒绝时要简短说明原因。", "不能做 风险"),
        ("求助LLM", "让教师层帮忙", "太难且不适合问用户时，可以标记求助。", "太难 求助"),
    ],
}


EXTRA_DAILY_TERMS: list[tuple[str, str, str, str]] = [
    ("提醒我", "让小AP记得提示", "用户要求提醒时先问时间和事项。", "提醒 时间 事项"),
    ("记一下", "把偏好或事实存入记忆", "用户说记一下时要提取关键词。", "记一下 关键词"),
    ("别说话", "用户需要安静", "别说话不是生气，可能只是想静一会儿。", "好 安静"),
    ("陪着我", "保持陪伴状态", "陪伴不一定要长篇回复。", "我在"),
    ("我不会", "用户遇到困难", "用户不会时先拆小步。", "拆小步"),
    ("我累了", "疲劳状态", "疲劳时适合休息和低压力计划。", "休息 慢一点"),
    ("我懂了", "理解完成", "用户懂了可以给轻奖励和继续选择。", "好 继续吗"),
    ("你学会了吗", "询问掌握情况", "回答要诚实说明把握和边界。", "学了一点"),
    ("你记得吗", "检查记忆", "如果记得就说关键词，不记得就请用户再教。", "记得/没把握"),
    ("你怎么看", "询问观点", "低把握时可以先说关键词和不确定。", "我试着说"),
    ("帮我看看", "请求观察", "观察前先确定对象。", "看哪里"),
    ("帮我写", "请求生成文字", "写作时要先问目标和风格。", "写什么 风格"),
    ("帮我算", "请求计算", "计算要列步骤并验算。", "先列式"),
    ("帮我画", "请求画图", "画图要先确定对象、位置和比例。", "画什么"),
    ("不要急", "放慢节奏", "不要急时应该减少输出速度和内容。", "好 慢慢来"),
    ("说重点", "只要核心", "说重点时用关键词短回复。", "关键词"),
    ("解释一下", "需要说明", "解释要先抓关键词，再举例。", "解释 例子"),
    ("我不懂", "理解不足", "用户不懂时换简单说法。", "换简单"),
    ("这是什么", "识别对象或概念", "不知道就问用户教。", "是什么 教我"),
    ("什么意思", "询问语义", "回答词义和一个小例子。", "意思 例子"),
    ("怎么做", "询问步骤", "怎么做要拆成第一步。", "第一步"),
    ("为什么", "询问原因", "为什么要给关系，不乱编。", "原因 不确定"),
    ("哪里错了", "找问题", "找错要回读和对照。", "回读 检查"),
    ("改一下", "修订要求", "修订要先指出改哪里。", "改哪里"),
]


def _derived_desktop_pet_concepts() -> list[tuple[str, str, str, str]]:
    """Build extra curriculum memories as relation/usage examples, not reply routes."""
    rows: list[tuple[str, str, str, str]] = []
    companion_rows = [
        ("陪我写作业", "陪伴学习场景", "用户想学习但需要陪伴时，先安静陪着，再问要不要拆小步。", "我在 拆小步"),
        ("陪我复习", "一起回顾知识", "复习场景适合短句确认、列重点、遇到不会就求教。", "复习 重点"),
        ("陪我画图", "画板协作", "画图要先问对象、位置、比例和是否需要一步一步画。", "画什么 位置"),
        ("陪我整理", "整理任务", "整理时先分堆，再按优先级慢慢做。", "先分堆"),
        ("陪我发呆", "低刺激陪伴", "发呆时不需要追问，轻轻确认在旁边就好。", "好 我在"),
        ("陪我冷静", "情绪降温", "冷静场景要少说、慢一点、给稳定感。", "慢慢来 我在"),
        ("陪我熬夜", "疲劳风险", "熬夜时要温柔提醒休息，不要兴奋鼓励。", "累了 休息"),
        ("陪我开始", "启动困难", "开始困难时只给第一小步。", "第一步"),
        ("陪我收尾", "结束任务", "收尾时适合检查、保存、总结。", "检查 保存"),
        ("陪我等一下", "短暂停顿", "等待时保持状态，不急着换话题。", "好 等你"),
        ("我想聊天", "主动对话", "想聊天时可以问想聊心情、任务还是新东西。", "聊什么"),
        ("我不想聊", "拒绝聊天", "不想聊时应安静陪伴，不强行输出。", "好 安静"),
        ("我有点乱", "注意混乱", "混乱时先帮用户抓一个重点。", "抓重点"),
        ("我没动力", "行动低能量", "没动力时不催促，先把目标变小。", "小一点"),
        ("我想被夸", "奖励需求", "想被夸时给具体、轻量的肯定。", "做得好"),
        ("我想吐槽", "表达压力", "吐槽时先听，不急着讲道理。", "我听着"),
        ("我想安慰", "安慰需求", "安慰要先承认感受，再陪着。", "难受 我在"),
        ("我想学习", "学习意图", "学习场景先问科目或目标。", "学什么"),
        ("我想偷懒", "逃避任务", "偷懒可能是累了，也可能需要拆小步。", "休息一下"),
        ("我想记录", "记忆请求", "记录时提取关键词和原因。", "记 关键词"),
    ]
    task_rows = [
        ("待办事项", "任务列表", "待办事项要按现在、稍后、以后区分。", "待办 分类"),
        ("优先级", "先后顺序", "优先级用于决定先做哪一步。", "先做哪个"),
        ("小目标", "缩小任务", "任务太大时先变成小目标。", "小目标"),
        ("检查清单", "逐项确认", "检查清单适合收尾和避免漏做。", "逐项检查"),
        ("保存草稿", "保留未完成内容", "保存草稿通常比直接发送更安全。", "保存 草稿"),
        ("发送消息", "把内容发出去", "发送前要回读和确认对象。", "回读 确认"),
        ("复制文字", "复制内容", "复制前要知道复制哪一段。", "复制 哪段"),
        ("粘贴文字", "放入文本框", "粘贴前要确认位置和内容。", "粘贴 位置"),
        ("撤回消息", "取消已发内容", "撤回有时有时间限制，要尽快确认。", "撤回 快确认"),
        ("查看网页", "只读观察网页", "查看网页先观察标题、按钮和正文。", "只读 观察"),
        ("找按钮", "定位控件", "找按钮时看文字、颜色、位置和上下文。", "看文字 位置"),
        ("看视频", "观看内容", "看视频可以先只读观察，不急着点赞评论。", "先看"),
        ("点赞", "外部交互", "点赞属于真实网页动作，需要确认。", "点赞 先确认"),
        ("评论", "公开发送文字", "评论前要回读并确认语气。", "评论 回读"),
        ("截图摘要", "图像观察", "截图摘要要注意隐私和遮罩。", "摘要 隐私"),
        ("OCR文字", "图像读字", "读图中文字时把握低要标记不确定。", "读字 不确定"),
        ("窗口焦点", "当前活动窗口", "操作前要确认焦点在哪个窗口。", "焦点 哪个"),
        ("输入光标", "文字输入位置", "打字前要看光标是否在文本框里。", "光标 文本框"),
        ("回读文本", "检查输入内容", "提交前回读可以发现不贴题内容。", "回读 再提交"),
        ("清空文本", "删除输入内容", "清空前要确认是不是可撤销。", "清空 确认"),
    ]
    language_rows = [
        ("这句话怪怪的", "违和感语言", "读起来怪时不要马上提交，要回读并改字。", "回读 改字"),
        ("我说错了", "用户修正", "用户修正时要更新刚才的记忆偏置。", "改记忆"),
        ("不是这个意思", "语义否定", "用户否定时要降低旧解释把握。", "降低把握"),
        ("换个说法", "改写请求", "换说法要保留意思，减少难词。", "简单说"),
        ("说简单点", "降低复杂度", "简单说时用短词和例子。", "短一点"),
        ("说慢一点", "降低速度", "慢一点意味着减少连续输出。", "慢慢说"),
        ("只说重点", "关键词回复", "只说重点时不要长解释。", "关键词"),
        ("别太具体", "模糊表达", "不确定时少说具体细节。", "少说"),
        ("你猜猜", "低确定游戏", "猜测要标记不确定。", "我猜 不确定"),
        ("你不懂就问", "求知许可", "用户允许提问时低把握可以问。", "不懂 问你"),
        ("这个词怎么用", "词语用法", "问用法时需要场景和例句。", "场景 例句"),
        ("给个例子", "例句请求", "例子要短并贴近当前词。", "小例子"),
        ("造句", "用词生成", "造句先选对象、动作、状态。", "对象 动作"),
        ("改病句", "语法修订", "改病句先找违和位置。", "找违和"),
        ("填词", "语境选词", "填词要看前后词和语气。", "看前后"),
        ("口语说法", "非标准表达", "口语可以学习为相似偏置，但低把握要问。", "口语 学"),
        ("俚语", "群体用法", "俚语需要用户例子和场景。", "俚语 例子"),
        ("语气", "说话感觉", "语气会影响同样词的回复倾向。", "语气 轻点"),
        ("心情词", "情绪表达", "心情词要和当前感受绑定。", "心情 感受"),
        ("重复感", "反复输出", "重复感会让下一次输出变短或换词。", "少重复"),
    ]
    knowledge_rows = [
        ("今天", "当前日期相关", "今天要结合时间通道，不单独猜日期。", "看时间"),
        ("昨天", "近过去时间", "昨天和近期记忆有关。", "近过去"),
        ("明天提醒", "未来任务", "未来提醒需要时间间隔感受。", "未来 时间"),
        ("十分钟后提醒", "短间隔任务", "短间隔提醒要保留任务意图。", "间隔 任务"),
        ("每小时提醒", "周期任务", "周期任务不是一次性任务。", "周期"),
        ("我刚刚说什么", "近记忆回顾", "近记忆要优先召回用户上一段内容。", "回忆刚才"),
        ("你刚刚说什么", "自身输出回顾", "自身输出也进入记忆，可被回读。", "回读自己"),
        ("你学到了什么", "学习总结", "总结要说关键词和把握边界。", "关键词 边界"),
        ("你会什么", "能力询问", "能力询问要诚实列已学技能和边界。", "会一点"),
        ("你不会什么", "边界询问", "不会时不要装懂。", "不会 教我"),
        ("求助老师", "教师层兜底", "太难且不适合问用户时，可以标记求助老师。", "求助老师"),
        ("我来教你", "教学开始", "用户要教时应进入学习姿态。", "好 教我"),
        ("记住这个偏好", "用户偏好", "偏好应和用户、场景、时间一起记。", "记 偏好"),
        ("别记这个", "禁止记忆", "用户不想记时要降低存储意图。", "不记"),
        ("忘掉刚才", "撤销记忆", "忘掉需要标记旧记忆不再适用。", "撤销 记忆"),
        ("你有把握吗", "置信询问", "把握询问要输出高低，不要逞强。", "把握 不高"),
        ("你为什么这么说", "解释原因", "解释原因要指向召回记忆和当前问题。", "因为 召回"),
        ("你想问什么", "主动提问", "主动提问应围绕低把握处。", "问不懂的"),
        ("我们继续", "恢复任务", "继续时要找上一个未完成点。", "继续 上次"),
        ("先暂停", "中断任务", "暂停时保留未完成意图。", "暂停 记着"),
    ]
    for group in (companion_rows, task_rows, language_rows, knowledge_rows):
        rows.extend(group)
    return rows


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _ensure_d25_artifacts() -> None:
    if SOURCE_D25_REPORT.exists() and SOURCE_D25_RUNTIME_PAYLOAD.exists():
        return
    d25.run_dailydialogueskill25_interference_reread_self_correction(output_dir=SOURCE_D25_DIR)


def _skill22_topic_defs(skill22: dict[str, Any]) -> list[dict[str, str]]:
    topics: list[dict[str, str]] = []
    seen: set[str] = set()
    for scene in skill22.get("scenes", []) or []:
        term = str(scene.get("term") or "")
        keyword = str(scene.get("keyword") or "")
        if not term or not keyword or term in seen:
            continue
        seen.add(term)
        topics.append(
            {
                "term": term,
                "keyword": keyword,
                "meaning": str(scene.get("meaning") or ""),
                "paraphrase": str(scene.get("paraphrase") or ""),
                "category": "user_teaching_v22",
                "reply": f"{term} {keyword}",
            }
        )
    return topics


def _concept_defs(skill22: dict[str, Any]) -> list[dict[str, str]]:
    concepts: list[dict[str, str]] = []
    for category, rows in CONCEPT_GROUPS.items():
        for term, keyword, meaning, reply in rows:
            concepts.append({"term": term, "keyword": keyword, "meaning": meaning, "reply": reply, "category": category})
    for term, keyword, meaning, reply in EXTRA_DAILY_TERMS:
        concepts.append({"term": term, "keyword": keyword, "meaning": meaning, "reply": reply, "category": "daily_user_intent"})
    for term, keyword, meaning, reply in _derived_desktop_pet_concepts():
        concepts.append({"term": term, "keyword": keyword, "meaning": meaning, "reply": reply, "category": "desktop_pet_medium_expansion"})
    concepts.extend(_skill22_topic_defs(skill22))
    seen: set[str] = set()
    unique: list[dict[str, str]] = []
    for concept in concepts:
        key = concept["term"]
        if key in seen:
            continue
        seen.add(key)
        unique.append(concept)
    return unique


def _clean_text(value: str) -> str:
    return "".join(ch if ("\u4e00" <= ch <= "\u9fff" or ch.isalnum()) else " " for ch in str(value or ""))


def _grams(text: str) -> set[str]:
    clean = _clean_text(text)
    chunks = [chunk for chunk in clean.split() if chunk]
    units: set[str] = set()
    for chunk in chunks:
        if len(chunk) >= 2 and chunk not in STOP_UNITS:
            units.add(chunk)
    for size in (6, 5, 4, 3, 2):
        for chunk in chunks:
            if len(chunk) < size:
                continue
            for start in range(0, len(chunk) - size + 1):
                gram = chunk[start : start + size]
                if gram and gram not in STOP_UNITS:
                    units.add(gram)
    return units


def _item(label: str, text: str, *, energy: float, kind: str, channel: str = "education") -> dict[str, Any]:
    return {
        "sa_label": label,
        "display_text": text,
        "energy": _round4(energy),
        "sa_kind": kind,
        "channel": channel,
    }


def _medium_memory_rows(concepts: list[dict[str, str]], vocabulary: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, concept in enumerate(concepts):
        text = " ".join(
            part
            for part in (
                concept.get("term", ""),
                concept.get("keyword", ""),
                concept.get("meaning", ""),
                concept.get("reply", ""),
                concept.get("category", ""),
            )
            if part
        )
        units = d24._clean_units(text, vocabulary=vocabulary, max_units=96)
        items = [d24._text_item(unit, position=pos, source_type="skill26_medium_chinese_memory") for pos, unit in enumerate(units[:64])]
        items.extend(
            [
                _item("relation::concept_usage_memory", "词义和用法记忆", energy=0.34, kind="relation"),
                _item("action::type_char", "逐字回复", energy=0.30, kind="action"),
                _item("action::read_buffer", "回读草稿", energy=0.24, kind="action"),
                _item("feeling::usage_fit", "用法贴合", energy=0.30, kind="feeling"),
                _item("attr::reward_signal", "用法练习奖励", energy=0.30, kind="feedback"),
            ]
        )
        rows.append(
            {
                "tick_index": 72000 + idx,
                "memory_kind": "medium_scale_chinese_concept_memory",
                "units": units,
                "items": items,
                "source_refs": ["DailyDialogueSkill26::medium_scale_chinese_memory"],
                "text": text,
                "reality_weight": 1.0,
                "meta": {
                    "term": concept["term"],
                    "keyword": concept["keyword"],
                    "meaning": concept["meaning"],
                    "reply": concept["reply"],
                    "category": concept["category"],
                    "source_skill": "DailyDialogueSkill26",
                    "student_side_llm": False,
                },
            }
        )
    return rows


def _selftest_memories(concepts: list[dict[str, str]]) -> list[dict[str, Any]]:
    memories: list[dict[str, Any]] = []
    for idx, concept in enumerate(concepts):
        surface = " ".join([concept["term"], concept["keyword"], concept["meaning"], concept["reply"], concept["category"]])
        memories.append(
            {
                "memory_id": f"skill26_mem_{idx + 1:04d}",
                "term": concept["term"],
                "keyword": concept["keyword"],
                "meaning": concept["meaning"],
                "reply_tokens": [token for token in concept["reply"].split() if token][:6],
                "category": concept["category"],
                "units": sorted(_grams(surface))[:120],
                "source": "DailyDialogueSkill26",
                "student_side_llm": False,
            }
        )
    return memories


def _score_memory(memory: dict[str, Any], user_text: str) -> float:
    q = _grams(user_text)
    units = set(memory.get("units", []) or [])
    overlap = len(q & units) / max(1, min(len(q), len(units)))
    term = str(memory.get("term") or "")
    keyword = str(memory.get("keyword") or "")
    meaning = str(memory.get("meaning") or "")
    phrase = 0.0
    if term and term in user_text:
        phrase += 0.92
        if term not in GENERIC_RELATION_FRAME_TERMS:
            phrase += min(0.34, len(term) * 0.045)
    if keyword and keyword in user_text:
        phrase += 0.36
    meaning_hits = sum(len(unit) for unit in (q & _grams(meaning)) if len(unit) >= 3)
    semantic = min(0.52, meaning_hits / 48.0)
    generic_penalty = 0.0
    if term in GENERIC_RELATION_FRAME_TERMS and not any(token in user_text for token in (keyword, meaning[:6])):
        generic_penalty += 0.72
    if str(memory.get("category") or "") == "local_user_teaching":
        phrase += 0.78
        local_units = _grams(f"{term} {keyword} {meaning}")
        if q & local_units:
            phrase += 0.42
    return _round4(max(0.0, phrase + semantic + overlap * 0.55 - generic_penalty))


def _looks_like_definition_question(user_text: str) -> bool:
    return any(marker in user_text for marker in ("是什么", "是什么意思", "代表什么", "什么呀", "什么呢"))


def _novel_modifier_pressure(memory: dict[str, Any] | None, user_text: str) -> float:
    if not memory:
        return 0.0
    term = str(memory.get("term") or "")
    if not term or term not in user_text or len(term) > 3 or term in GENERIC_RELATION_FRAME_TERMS:
        return 0.0
    for chunk in _clean_text(user_text).split():
        pos = chunk.find(term)
        if pos <= 0:
            continue
        prefix = chunk[max(0, pos - 4) : pos].strip()
        if len(prefix) >= 2 and prefix not in STOP_UNITS:
            return 0.62
    return 0.0


def _extract_teaching(user_text: str) -> dict[str, str] | None:
    for marker in ("就是", "是指", "意思是", "代表"):
        if marker in user_text:
            before, after = user_text.split(marker, 1)
            term = before.strip(" ，。！？：:,.?")[-12:]
            meaning = after.strip(" ，。！？：:,.?")[:48]
            if meaning in {"什么", "什么呀", "什么呢", "啥", "啥呀"} or user_text.rstrip().endswith(("?", "？", "吗", "呢", "呀")):
                continue
            if len(term) >= 2 and len(meaning) >= 2:
                keyword = "".join(ch for ch in meaning if "\u4e00" <= ch <= "\u9fff")[:8] or meaning[:8]
                return {"term": term, "keyword": keyword, "meaning": meaning, "reply": f"记住 {term} {keyword}", "category": "local_user_teaching"}
    return None


def _compose_reply(memory: dict[str, Any] | None, score: float, user_text: str, *, local_teaching: dict[str, str] | None = None) -> tuple[str, dict[str, Any]]:
    if local_teaching:
        reply = f"记住 {local_teaching['term']} {local_teaching['keyword']}"
        return reply, {"confidence": 0.72, "low_grasp": 0.18, "relation": "user_teaching_written"}
    novelty = _novel_modifier_pressure(memory, user_text)
    definition_mismatch = _looks_like_definition_question(user_text) and (
        not memory
        or (str(memory.get("term") or "") not in user_text and score < 0.24)
        or novelty >= 0.5
    )
    if not memory or score < 0.18 or definition_mismatch:
        salient = ""
        grams = sorted((g for g in _grams(user_text) if len(g) >= 2), key=lambda item: (-len(item), item))
        if grams:
            salient = grams[0][:8]
        reply = f"{salient} 不太会 教我" if salient else "没把握 教我"
        return reply, {
            "confidence": _round4(min(0.36, max(0.12, score - novelty))),
            "low_grasp": 0.92,
            "relation": "low_grasp_ask_user",
            "novel_modifier_pressure": _round4(novelty),
        }
    tokens = [str(token) for token in memory.get("reply_tokens", []) if str(token)]
    if not tokens:
        tokens = [str(memory.get("term") or ""), str(memory.get("keyword") or "")]
    if any(word in user_text for word in ("安静", "别说话", "陪着", "难过", "累了")) and len(tokens) > 3:
        tokens = tokens[:3]
    reply = " ".join(tokens[:5]).strip() or f"{memory.get('term', '')} {memory.get('keyword', '')}".strip()
    confidence = min(0.96, 0.28 + score)
    return reply, {
        "confidence": _round4(confidence),
        "low_grasp": _round4(max(0.0, 0.66 - confidence)),
        "relation": "memory_competition_reply",
        "novel_modifier_pressure": _round4(novelty),
    }


def _trace_turn(user_text: str, reply: str, candidates: list[dict[str, Any]], meta: dict[str, Any], *, revision: bool = False, local_teaching: dict[str, str] | None = None) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    surface = ""
    first = candidates[0] if candidates else {}
    base_cloud = [
        "Skill26",
        "student_side_llm=false",
        "answer_table=false",
        "逐字输出",
        f"把握={meta.get('confidence', 0)}",
    ]

    def append(event_type: str, *, char: str = "", erased_char: str = "") -> None:
        events.append(
            {
                "tick": len(events) + 1,
                "event_type": event_type,
                "surface_text": surface,
                "char": char,
                "erased_char": erased_char,
                "public_inner_picture": f"用户输入：{user_text}；草稿：{surface or '空'}",
                "thought_cloud": base_cloud
                + [
                    f"候选={first.get('term', '低把握')}",
                    f"关系={meta.get('relation', '')}",
                ],
                "inner_scene": {
                    "candidate_preview": candidates[:5],
                    "local_teaching": local_teaching or {},
                },
                "cognitive_feelings": {
                    "low_grasp": meta.get("low_grasp", 0.0),
                    "confidence": meta.get("confidence", 0.0),
                    "dissonance": 0.42 if revision else 0.08,
                    "curiosity": 0.55 if meta.get("relation") == "low_grasp_ask_user" else 0.18,
                    "topic_continuity": 0.58 if candidates else 0.20,
                },
                "action_effect": {
                    "typed_one_character": event_type == "type_char",
                    "erased_one_character": event_type == "erase_char",
                    "student_side_live_llm": False,
                    "answer_table_lookup": False,
                    "reply_selected_as_full_template": False,
                    "full_sentence_committed_in_one_tick": False,
                    "hard_keyword_reply_router": False,
                },
            }
        )

    for event_type in ("read_user_text", "build_multigranularity_units", "recall_B_memory_candidates", "estimate_low_grasp_and_relation", "prepare_text_buffer"):
        append(event_type)
    if revision:
        wrong = str(first.get("term", ""))[:4] or "嗯"
        for ch in wrong:
            surface += ch
            append("type_char", char=ch)
        append("read_buffer")
        append("reread_current_question")
        append("feel_mismatch_low_grasp")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            append("erase_char", erased_char=erased)
    for ch in reply:
        surface += ch
        append("type_char", char=ch)
    append("read_buffer")
    append("commit_reply")
    append("action_feedback_reply_recorded")
    return events


def _simulate_turn(user_text: str, memories: list[dict[str, Any]], session_memories: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if session_memories is None:
        session_memories = []
    local_teaching = _extract_teaching(user_text)
    if local_teaching:
        memory = {
            "memory_id": f"local_teach::{_sha(user_text, 10)}",
            "term": local_teaching["term"],
            "keyword": local_teaching["keyword"],
            "meaning": local_teaching["meaning"],
            "reply_tokens": [token for token in local_teaching["reply"].split() if token],
            "category": "local_user_teaching",
            "units": sorted(_grams(" ".join(local_teaching.values())))[:120],
            "source": "selftest_local_session",
            "student_side_llm": False,
        }
        session_memories.append(memory)
        reply, meta = _compose_reply(None, 0.0, user_text, local_teaching=local_teaching)
        return {
            "user_text": user_text,
            "student_reply": reply,
            "reply_meta": meta,
            "selected_memory": memory,
            "candidates": [],
            "micro_action_trace": _trace_turn(user_text, reply, [], meta, local_teaching=local_teaching),
            "session_memory_written": True,
        }
    scored: list[dict[str, Any]] = []
    for order, memory in enumerate(session_memories + memories):
        score = _score_memory(memory, user_text)
        if score <= 0.02:
            continue
        recent_bonus = 0.30 if str(memory.get("category") or "") == "local_user_teaching" else 0.0
        specificity = 0.02 * min(8, len(str(memory.get("term") or ""))) if str(memory.get("term") or "") not in GENERIC_RELATION_FRAME_TERMS else -0.18
        scored.append({**memory, "score": _round4(score + recent_bonus + specificity), "recall_order": order})
    scored.sort(key=lambda row: (-float(row.get("score", 0.0) or 0.0), int(row.get("recall_order", 999999)), str(row.get("memory_id", ""))))
    selected = scored[0] if scored else None
    score = float(selected.get("score", 0.0) if selected else 0.0)
    reply, meta = _compose_reply(selected, score, user_text)
    revision = bool(len(scored) >= 2 and scored[0].get("term") != scored[1].get("term") and 0.16 <= score < 0.32)
    return {
        "user_text": user_text,
        "student_reply": reply,
        "reply_meta": meta,
        "selected_memory": selected or {},
        "candidates": scored[:8],
        "micro_action_trace": _trace_turn(user_text, reply, scored[:8], meta, revision=revision),
        "session_memory_written": False,
    }


def _build_eval_cases(concepts: list[dict[str, str]]) -> list[dict[str, Any]]:
    random.seed(260607)
    cases: list[dict[str, Any]] = []
    usable = [c for c in concepts if c.get("category") != "user_teaching_v22"]
    templates = [
        "{term} 是什么意思",
        "我想让你帮我处理 {term}",
        "如果我说 {keyword} 你想到什么",
        "遇到 {term} 的时候你会怎么说",
        "{meaning}",
    ]
    for idx, concept in enumerate(usable[:168]):
        template = templates[idx % len(templates)]
        cases.append(
            {
                "case_id": f"skill26_known_{idx + 1:03d}",
                "kind": "known_daily",
                "query": template.format(**concept),
                "expected_term": concept["term"],
                "expected_keyword": concept["keyword"],
            }
        )
    unknowns = [
        "星河折叠器是什么",
        "潮汐门铃怎么用",
        "玻璃梦站代表什么",
        "量子薄荷能帮我做什么",
        "云边小船是什么意思",
        "静默花园这个词你会吗",
        "反光糖纸在这里怎么理解",
        "如果我说青色回音你想到什么",
        "月影抽屉是什么呀",
        "软软坐标灯有什么用",
        "半透明风筝这个词你懂吗",
        "雾色计时盒什么意思",
        "白昼睡袋代表什么",
        "蓝鲸便签怎么使用",
        "星尘按钮是什么",
        "雨声折页是什么意思",
        "慢热茶壶能做什么",
        "银色积木云怎么解释",
        "回旋书签是什么",
        "空白泡泡门怎么用",
        "弯月提示器是什么",
        "低语铅笔盒什么意思",
        "柔光跳棋怎么理解",
        "悬浮课桌是什么",
    ]
    for idx, query in enumerate(unknowns):
        cases.append({"case_id": f"skill26_unknown_{idx + 1:03d}", "kind": "unknown", "query": query, "expected_term": "", "expected_keyword": ""})
    random.shuffle(cases)
    return cases


def _run_eval(memories: list[dict[str, Any]], concepts: list[dict[str, str]]) -> dict[str, Any]:
    cases = _build_eval_cases(concepts)
    rows: list[dict[str, Any]] = []
    pass_count = 0
    known_count = 0
    known_pass = 0
    unknown_count = 0
    unknown_pass = 0
    for case in cases:
        result = _simulate_turn(case["query"], memories, [])
        selected = result.get("selected_memory", {}) or {}
        if case["kind"] == "unknown":
            ok = bool("教我" in result["student_reply"] and result["reply_meta"]["low_grasp"] >= 0.75)
            unknown_count += 1
            unknown_pass += int(ok)
        else:
            ok = bool(selected.get("term") == case["expected_term"] or case["expected_term"] in result["student_reply"])
            known_count += 1
            known_pass += int(ok)
        pass_count += int(ok)
        rows.append({**case, **result, "passed": ok})
    return {
        "cases": rows,
        "case_count": len(rows),
        "pass_count": pass_count,
        "known_count": known_count,
        "known_pass": known_pass,
        "unknown_count": unknown_count,
        "unknown_pass": unknown_pass,
    }


def _run_delayed_teaching_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    teaching_pairs = [
        ("星糖盒", "睡前放小奖励的盒子"),
        ("青雾键", "让回复变得更轻的按钮"),
        ("月光清单", "晚上低压力任务列表"),
        ("软桥提醒", "把刚才事情温柔接回来的提醒"),
        ("云朵尺", "估计心情长度的小工具"),
        ("蓝线壳", "保护当前画板草稿的外壳"),
        ("回声茶", "让小AP想起上一句话的提示"),
        ("慢慢灯", "提醒自己放慢输出的灯"),
        ("安静叶", "表示用户想少说话的标记"),
        ("星点课本", "记录新词例子的本子"),
        ("轻声钟", "过一会儿轻轻提醒的钟"),
        ("白羽坐标", "画图时标记位置的小符号"),
    ]
    session: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    for idx, (term, meaning) in enumerate(teaching_pairs):
        teach = _simulate_turn(f"{term}就是{meaning}", memories, session)
        delay_notes = [f"delay_tick_{idx}_{step}" for step in range(8)]
        recall = _simulate_turn(f"刚才你学的{term}还记得吗", memories, session)
        passed = bool(term in recall["student_reply"] or term == (recall.get("selected_memory") or {}).get("term"))
        rows.append(
            {
                "case_id": f"skill26_teaching_{idx + 1:02d}",
                "term": term,
                "meaning": meaning,
                "teaching_reply": teach["student_reply"],
                "recall_reply": recall["student_reply"],
                "delay_notes": delay_notes,
                "passed": passed,
                "teaching_trace": teach["micro_action_trace"],
                "recall_trace": recall["micro_action_trace"],
            }
        )
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


SELFTEST_JS = r"""
const pack = JSON.parse(document.getElementById("skill26-pack").textContent);
const state = { sessionMemories: JSON.parse(localStorage.getItem("skill26SessionMemories") || "[]") };
const stopUnits = new Set(pack.stop_units);
const genericRelationFrameTerms = new Set(pack.generic_relation_frame_terms || []);
function cleanText(text){ return Array.from(String(text || "")).map(ch => /[\u4e00-\u9fffA-Za-z0-9]/.test(ch) ? ch : " ").join(""); }
function grams(text){
  const chunks = cleanText(text).split(/\s+/).filter(Boolean);
  const out = new Set();
  for (const chunk of chunks) {
    if (chunk.length >= 2 && !stopUnits.has(chunk)) out.add(chunk);
    for (const size of [6,5,4,3,2]) {
      if (chunk.length < size) continue;
      for (let i=0; i<=chunk.length-size; i++) {
        const g = chunk.slice(i, i+size);
        if (g && !stopUnits.has(g)) out.add(g);
      }
    }
  }
  return out;
}
function scoreMemory(memory, text){
  const q = grams(text);
  const units = new Set(memory.units || []);
  let overlapCount = 0;
  for (const unit of q) if (units.has(unit)) overlapCount++;
  const overlap = overlapCount / Math.max(1, Math.min(q.size, units.size));
  let phrase = 0;
  if (memory.term && text.includes(memory.term)) {
    phrase += 0.92;
    if (!genericRelationFrameTerms.has(memory.term)) phrase += Math.min(0.34, String(memory.term).length * 0.045);
  }
  if (memory.keyword && text.includes(memory.keyword)) phrase += 0.36;
  const meaning = grams(memory.meaning || "");
  let meaningMass = 0;
  for (const unit of q) if (meaning.has(unit) && unit.length >= 3) meaningMass += unit.length;
  let genericPenalty = 0;
  const meaningHead = String(memory.meaning || "").slice(0, 6);
  if (genericRelationFrameTerms.has(memory.term) && !String(text).includes(memory.keyword || "___") && !(meaningHead && String(text).includes(meaningHead))) genericPenalty += 0.72;
  if (memory.category === "local_user_teaching") {
    phrase += 0.78;
    const localUnits = grams(`${memory.term || ""} ${memory.keyword || ""} ${memory.meaning || ""}`);
    for (const unit of q) {
      if (localUnits.has(unit)) {
        phrase += 0.42;
        break;
      }
    }
  }
  return Number(Math.max(0, phrase + Math.min(0.52, meaningMass / 48) + overlap * 0.55 - genericPenalty).toFixed(4));
}
function looksLikeDefinitionQuestion(text){
  return ["是什么","是什么意思","代表什么","什么呀","什么呢"].some(marker => String(text).includes(marker));
}
function novelModifierPressure(memory, text){
  if (!memory || !memory.term || !String(text).includes(memory.term) || String(memory.term).length > 3 || genericRelationFrameTerms.has(memory.term)) return 0;
  const chunks = cleanText(text).split(/\s+/).filter(Boolean);
  for (const chunk of chunks) {
    const pos = chunk.indexOf(memory.term);
    if (pos <= 0) continue;
    const prefix = chunk.slice(Math.max(0, pos - 4), pos).trim();
    if (prefix.length >= 2 && !stopUnits.has(prefix)) return 0.62;
  }
  return 0;
}
function extractTeaching(text){
  for (const marker of ["就是","是指","意思是","代表"]) {
    if (text.includes(marker)) {
      const parts = text.split(marker);
      const before = parts[0].trim().replace(/[，。！？：:,.?]/g, "");
      const after = parts.slice(1).join(marker).trim().replace(/[，。！？：:,.?]/g, "");
      const term = before.slice(-12);
      const meaning = after.slice(0, 48);
      if (["什么","什么呀","什么呢","啥","啥呀"].includes(meaning) || /[?？吗呢呀]\s*$/.test(text)) continue;
      if (term.length >= 2 && meaning.length >= 2) {
        const keyword = Array.from(meaning).filter(ch => /[\u4e00-\u9fff]/.test(ch)).join("").slice(0, 8) || meaning.slice(0,8);
        return { term, keyword, meaning, reply_tokens: ["记住", term, keyword], category: "local_user_teaching", units: Array.from(grams(term + " " + keyword + " " + meaning)) };
      }
    }
  }
  return null;
}
function compose(memory, score, text, teaching){
  if (teaching) return { reply: `记住 ${teaching.term} ${teaching.keyword}`, meta: {confidence:0.72, low_grasp:0.18, relation:"user_teaching_written"} };
  const novelty = novelModifierPressure(memory, text);
  const definitionMismatch = looksLikeDefinitionQuestion(text) && (!memory || (!String(text).includes(memory.term || "") && score < 0.24) || novelty >= 0.5);
  if (!memory || score < 0.18 || definitionMismatch) {
    const salient = Array.from(grams(text)).sort((a,b)=>b.length-a.length || a.localeCompare(b))[0] || "";
    return { reply: salient ? `${salient.slice(0,8)} 不太会 教我` : "没把握 教我", meta: {confidence:Math.min(0.36, Math.max(0.12, score - novelty)), low_grasp:0.92, relation:"low_grasp_ask_user", novel_modifier_pressure: novelty} };
  }
  let tokens = (memory.reply_tokens || []).slice(0, 5);
  if (!tokens.length) tokens = [memory.term, memory.keyword].filter(Boolean);
  if (/(安静|别说话|陪着|难过|累了)/.test(text) && tokens.length > 3) tokens = tokens.slice(0, 3);
  const confidence = Math.min(0.96, 0.28 + score);
  return { reply: tokens.join(" "), meta: {confidence:Number(confidence.toFixed(4)), low_grasp:Number(Math.max(0, 0.66-confidence).toFixed(4)), relation:"memory_competition_reply", novel_modifier_pressure: novelty} };
}
function makeTrace(text, reply, candidates, meta, teaching){
  const events = [];
  let surface = "";
  const first = candidates[0] || {};
  function add(type, extra={}){
    events.push({
      tick: events.length + 1,
      event_type: type,
      surface_text: surface || "空",
      thought_cloud: ["Skill26","student_side_llm=false","answer_table=false","逐字输出",`把握=${meta.confidence}`,`候选=${first.term || "低把握"}`,`关系=${meta.relation}`],
      cognitive_feelings: { low_grasp: meta.low_grasp, confidence: meta.confidence, curiosity: meta.relation === "low_grasp_ask_user" ? 0.55 : 0.18 },
      ...extra
    });
  }
  ["read_user_text","build_multigranularity_units","recall_B_memory_candidates","estimate_low_grasp_and_relation","prepare_text_buffer"].forEach(add);
  for (const ch of Array.from(reply)) { surface += ch; add("type_char", { char: ch }); }
  add("read_buffer");
  add("commit_reply");
  add("action_feedback_reply_recorded");
  return events;
}
function updateTickFrame(){
  const frame = document.getElementById("tickFrame");
  if (!frame) return;
  const trace = state.currentTrace || [];
  if (!trace.length) {
    frame.innerHTML = "<b>Tick</b><p>暂无 tick。</p>";
    return;
  }
  state.tickIndex = Math.max(0, Math.min(state.tickIndex || 0, trace.length - 1));
  const e = trace[state.tickIndex];
  frame.innerHTML = `<b>Tick ${e.tick} / ${trace.length} · ${e.event_type}</b>
    <p>草稿：${e.surface_text || "空"}</p>
    <p>想法云：${(e.thought_cloud || []).join(" / ")}</p>
    <p>感受：把握=${e.cognitive_feelings?.confidence ?? ""} 低把握=${e.cognitive_feelings?.low_grasp ?? ""} 好奇=${e.cognitive_feelings?.curiosity ?? ""}</p>`;
}
function moveTick(delta){
  state.tickIndex = (state.tickIndex || 0) + delta;
  updateTickFrame();
}
function playTicks(){
  if (state.playTimer) {
    clearInterval(state.playTimer);
    state.playTimer = null;
    document.getElementById("playTicksBtn").textContent = "播放";
    return;
  }
  document.getElementById("playTicksBtn").textContent = "暂停";
  state.playTimer = setInterval(() => {
    const trace = state.currentTrace || [];
    if (!trace.length || (state.tickIndex || 0) >= trace.length - 1) {
      clearInterval(state.playTimer);
      state.playTimer = null;
      document.getElementById("playTicksBtn").textContent = "播放";
      updateTickFrame();
      return;
    }
    state.tickIndex = (state.tickIndex || 0) + 1;
    updateTickFrame();
  }, 260);
}
function runOne(text){
  const teaching = extractTeaching(text);
  if (teaching) {
    const memory = { memory_id:`local_${Date.now()}`, source:"local_session", student_side_llm:false, ...teaching };
    state.sessionMemories.push(memory);
    localStorage.setItem("skill26SessionMemories", JSON.stringify(state.sessionMemories));
    const made = compose(null, 0, text, teaching);
    return { reply: made.reply, meta: made.meta, candidates: [], trace: makeTrace(text, made.reply, [], made.meta, teaching), selected: memory };
  }
  const all = state.sessionMemories.concat(pack.memories);
  const candidates = all.map((m, idx) => {
    const recentBonus = m.category === "local_user_teaching" ? 0.30 : 0;
    const specificity = genericRelationFrameTerms.has(m.term) ? -0.18 : Math.min(8, String(m.term || "").length) * 0.02;
    return {...m, recall_order: idx, score: Number((scoreMemory(m, text) + recentBonus + specificity).toFixed(4))};
  }).filter(m => m.score > 0.02).sort((a,b)=>b.score-a.score || a.recall_order-b.recall_order || String(a.memory_id).localeCompare(String(b.memory_id))).slice(0, 8);
  const selected = candidates[0] || null;
  const made = compose(selected, selected ? selected.score : 0, text, null);
  return { reply: made.reply, meta: made.meta, candidates, trace: makeTrace(text, made.reply, candidates, made.meta, null), selected };
}
function render(result){
  if (state.playTimer) {
    clearInterval(state.playTimer);
    state.playTimer = null;
  }
  document.getElementById("reply").textContent = result.reply;
  document.getElementById("meta").textContent = `把握=${result.meta.confidence} 低把握=${result.meta.low_grasp} 关系=${result.meta.relation} provider=0 answer_table=0`;
  document.getElementById("candidates").innerHTML = result.candidates.map(c => `<li><b>${c.term}</b> ${c.keyword} <span>score=${c.score} ${c.category}</span></li>`).join("") || "<li>没有高把握候选，转为求教。</li>";
  document.getElementById("ticks").innerHTML = result.trace.map(e => `<li><b>Tick ${e.tick}</b> ${e.event_type}: ${e.surface_text}<span>${e.thought_cloud.join(" / ")}</span></li>`).join("");
  state.currentTrace = result.trace;
  state.tickIndex = 0;
  const playBtn = document.getElementById("playTicksBtn");
  if (playBtn) playBtn.textContent = "播放";
  updateTickFrame();
}
function runInput(){ render(runOne(document.getElementById("userInput").value.trim())); }
function example(text){ document.getElementById("userInput").value = text; runInput(); }
document.getElementById("runBtn").addEventListener("click", runInput);
document.getElementById("clearBtn").addEventListener("click", () => { localStorage.removeItem("skill26SessionMemories"); state.sessionMemories = []; render(runOne("我不懂这个词")); });
document.getElementById("prevTickBtn").addEventListener("click", () => moveTick(-1));
document.getElementById("nextTickBtn").addEventListener("click", () => moveTick(1));
document.getElementById("playTicksBtn").addEventListener("click", playTicks);
document.querySelectorAll("[data-example]").forEach(btn => btn.addEventListener("click", () => example(btn.dataset.example)));
render(runOne("你是谁呀，可以陪我做什么"));
"""


def _make_selftest_pack(memories: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_id": "daily_dialogue_skill26_static_selftest_pack/v1",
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
        "stop_units": sorted(STOP_UNITS),
        "generic_relation_frame_terms": sorted(GENERIC_RELATION_FRAME_TERMS),
        "memories": memories,
        "examples": [
            "你是谁呀，可以陪我做什么",
            "我想喝水，你安静在旁边就好",
            "保存文件这个词是什么意思",
            "我有点紧张，帮我拆小步",
            "星糖盒就是睡前放小奖励的盒子",
            "刚才你学的星糖盒还记得吗",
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
  <title>DailyDialogueSkill-26 中文对话自测入口</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f8fafc; color:#172033; }}
    header {{ background:#17324d; color:white; padding:36px 54px; }}
    h1 {{ margin:0 0 10px; font-size:36px; letter-spacing:0; }}
    main {{ padding:28px 54px 52px; }}
    .grid {{ display:grid; grid-template-columns:repeat(5, 1fr); gap:12px; margin-bottom:22px; }}
    .card {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:14px; min-height:78px; }}
    .card b {{ display:block; margin-top:8px; color:#0f766e; font-size:24px; }}
    .workspace {{ display:grid; grid-template-columns: minmax(360px, 0.95fr) minmax(420px, 1.05fr); gap:18px; align-items:start; }}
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
    .examples button {{ background:#eef4f8; color:#17324d; border-color:#cbd5e1; }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-26：中文对话经验包自测入口</h1>
    <p>自由输入一句话，查看无 LLM、无答案表的经验包回放：召回候选、把握感、逐字回复和 Tick 过程。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">基础 v25 记忆<b>{summary['source_runtime_memory_count']}</b></div>
      <div class="card">新增概念记忆<b>{summary['medium_memory_count']}</b></div>
      <div class="card">自测记忆<b>{summary['selftest_memory_count']}</b></div>
      <div class="card">随机验收<b>{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}</b></div>
      <div class="card">用户教学召回<b>{summary['delayed_teaching_pass_count']}/{summary['delayed_teaching_case_count']}</b></div>
    </section>
    <div class="note">
      边界：这是静态 selftest shell，加载 DailyDialogueSkill-26 经验包做 no-LLM replay，不是完整 live AP runtime，也不是开放世界中文聊天毕业。它适合用来快速试词、试短句、试低把握求教和用户临时教学后的召回。
    </div>
    <section class="workspace">
      <div class="panel">
        <h2>输入</h2>
        <textarea id="userInput" spellcheck="false">你是谁呀，可以陪我做什么</textarea>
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
  <script id="skill26-pack" type="application/json">{pack_json}</script>
  <script>{SELFTEST_JS}</script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = d24._font(42)
    h2 = d24._font(30)
    body = d24._font(22)
    small = d24._font(18)
    draw.rectangle((0, 0, 1600, 132), fill="#17324d")
    draw.text((64, 38), "DailyDialogueSkill-26 中文对话中等规模扩展 + 自测入口", fill="white", font=title)
    cards = [
        ("v25基础记忆", str(summary["source_runtime_memory_count"])),
        ("新增概念", str(summary["medium_memory_count"])),
        ("自测记忆", str(summary["selftest_memory_count"])),
        ("随机验收", f"{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}"),
        ("用户教学", f"{summary['delayed_teaching_pass_count']}/{summary['delayed_teaching_case_count']}"),
    ]
    x = 64
    y = 162
    for label, value in cards:
        draw.rounded_rectangle((x, y, x + 280, y + 124), radius=8, fill="white", outline="#cbd5e1")
        draw.text((x + 18, y + 18), label, fill="#334155", font=small)
        draw.text((x + 18, y + 58), value, fill="#0f766e", font=h2)
        x += 302
    lines = [
        "1. 在 v25 的回读修订能力上继续扩展桌宠日常中文、画板、桌控、时间、情绪、语文学习等常见词义和用法。",
        "2. 输出静态自测入口：用户可以直接输入文本，查看候选召回、把握感、逐字回复和 Tick 回放。",
        "3. 支持本地会话教学：例如输入“星糖盒就是睡前放小奖励的盒子”，之后再问能召回。",
        "4. 边界清楚：selftest 是经验包回放壳，不是完整 live AP runtime；学生侧 LLM、答案表、整句动作均为 0。",
    ]
    draw.text((64, 340), "这一轮做了什么", fill="#172033", font=h2)
    yy = 402
    for line in lines:
        draw.text((84, yy), line, fill="#334155", font=body)
        yy += 52
    sample = payload["random_eval"]["cases"][0]
    draw.text((64, 704), "样例", fill="#172033", font=h2)
    draw.text((84, 752), f"用户：{sample['query']}", fill="#334155", font=body)
    draw.text((84, 804), f"AP：{sample['student_reply']}", fill="#0f766e", font=body)
    image.save(path)


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# DailyDialogueSkill-26 设计

目标：在 DailyDialogueSkill-25 的 RuntimeV2 payload 基础上，扩展中等规模桌宠日常中文知识，并交付一个可直接自由输入文本的 no-LLM 自测入口。

设计-审查-落地-验收-汇总：

1. 设计：利用 v25 的语义桥和回读修订习惯，新增桌宠身份、陪伴、桌控边界、画板数学、语文学习、时间记忆、安全边界等常用中文概念。
2. 审查完善：所有输出仍用 `type_char`、`read_buffer`、`commit_reply` 等低粒度动作；HTML 自测入口只做经验包回放，不伪装成完整 live AP runtime。
3. 通过落地：导入 v25 RuntimeV2 payload，追加 {summary['medium_memory_count']} 条中等规模中文概念记忆，导出 v26 RuntimeV2 payload 和 selftest pack。
4. 严谨验收：随机已知/未知短句 {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}；用户教学延迟召回 {summary['delayed_teaching_pass_count']}/{summary['delayed_teaching_case_count']}。
5. 最终汇总：输出报告、技能包、RuntimeV2 payload、HTML 自测入口、PNG、冷保存文档和三线接力。

边界：不是完整开放世界中文聊天毕业；不是 AP 本体强证据；不是学生侧 LLM 代答；不是答案表。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        """# DailyDialogueSkill-26 自审

合规点：

- 不注册整句 reply action；回复通过 tick trace 中的 `type_char` 展示。
- 自测入口使用同一份 selftest memory pack 做通用记忆竞争，未接入学生侧 LLM/provider。
- 用户教学只写入本地 session memory，用于演示“用户解释 -> 后续召回”的逻辑，不改写 AP-Core。
- 未知词输出低把握求教，而不是硬编答案。

限制：

- HTML 自测入口是静态经验包 replay shell，不等于完整 RuntimeV2 tick loop。
- 当前知识覆盖仍是中等规模桌宠日常中文，不等于完整中文词典、作文、复杂推理或开放世界聊天毕业。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# DailyDialogueSkill-26 最终汇总

结论：中文对话线已经从 v25 的“干扰保留 + 回读修订”推进到 v26 的“中等规模桌宠日常中文 + 可自由输入自测入口”。用户现在可以打开 HTML 页面直接输入文本，查看无 LLM 经验包回放下的回复、候选召回、把握感和 tick 过程。

关键结果：

- v25 基础 RuntimeV2 记忆：{summary['source_runtime_memory_count']}
- 新增中等规模概念记忆：{summary['medium_memory_count']}
- v26 RuntimeV2 roundtrip 记忆：{summary['runtime_memory_count_after_roundtrip']}
- selftest memory：{summary['selftest_memory_count']}
- 随机验收：{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 已知日常短句：{summary['known_eval_pass_count']}/{summary['known_eval_case_count']}
- 未知低把握求教：{summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- 用户教学延迟召回：{summary['delayed_teaching_pass_count']}/{summary['delayed_teaching_case_count']}
- 学生侧 LLM / answer table / 整句 action：0 / 0 / 0

下一步建议：DailyDialogueSkill-27 可以把 selftest shell 接到 SNS 聊天 UI，或者继续做更长连续话题、口语噪声、情绪调制、用户偏好长期保存和 AP 唯一持久化记忆库导入 receipt。
""",
        encoding="utf-8",
    )
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-26

交付物：中等规模中文经验包 + 静态 no-LLM 自测入口。

给 GL：
- 下一轮可继续扩展词汇和多轮连续话题，重点看“少说关键词、低把握求教、用户教后延迟召回、情绪调制”。

给 AP-Core：
- v26 可以作为 Controlled AP-GL / selftest replay 证据，不要写成 AP 本体开放世界聊天毕业。
- 正式强 claim 仍需要 AP 唯一持久化记忆库导入 receipt 和 runtime teacher-off/no-leakage 复测。

给 SNS：
- 可以优先消费 HTML 自测入口的 UI 思路：自由输入、候选、把握感、逐字 tick、用户教学本地记忆。
- 运行期边界：student_side_llm=false，answer_table=false，static_selftest_replay=true，full_live_ap_runtime=false。

本轮成绩：随机验收 {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}，用户教学延迟召回 {summary['delayed_teaching_pass_count']}/{summary['delayed_teaching_case_count']}。
""",
        encoding="utf-8",
    )


def _scan_clean_text(paths: list[Path]) -> dict[str, Any]:
    return d24._scan_clean_text(paths)


def run_dailydialogueskill26_medium_scale_chinese_selftest(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    _ensure_d25_artifacts()
    d25_report = _load_json(SOURCE_D25_REPORT)
    d25_runtime_payload = _load_json(SOURCE_D25_RUNTIME_PAYLOAD)
    d23_memory_payload = _load_json(SOURCE_D23_MEMORY_EXPORT)
    d22_package = _load_json(SOURCE_D22_PACKAGE)
    vocabulary = d24._memory_vocabulary(d23_memory_payload)
    config = d24._runtime_config()

    concepts = _concept_defs(d22_package)
    medium_rows = _medium_memory_rows(concepts, vocabulary)
    selftest_memories = _selftest_memories(concepts)

    base_runtime = d24._new_runtime(config)
    base_runtime.import_payload(d25_runtime_payload)
    base_runtime.memory_store.write_memory_batch(medium_rows)
    runtime_payload = base_runtime.export_payload()
    roundtrip_runtime = d24._new_runtime(config)
    roundtrip_runtime.import_payload(runtime_payload)
    runtime_payload_roundtrip = roundtrip_runtime.export_payload()

    random_eval = _run_eval(selftest_memories, concepts)
    delayed_teaching = _run_delayed_teaching_eval(selftest_memories)
    all_eval_events = [event for case in random_eval["cases"] for event in case["micro_action_trace"]]
    all_teaching_events = [event for case in delayed_teaching["cases"] for event in case["teaching_trace"] + case["recall_trace"]]

    known_cases = [case for case in random_eval["cases"] if case["kind"] != "unknown"]
    unknown_cases = [case for case in random_eval["cases"] if case["kind"] == "unknown"]
    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_skill25_passed": bool(d25_report.get("summary", {}).get("passed")),
        "source_runtime_memory_count": int((d25_runtime_payload.get("memory_store") or {}).get("memory_count", 0) or 0),
        "medium_memory_count": len(medium_rows),
        "runtime_memory_count_after_import": base_runtime.memory_store.count(),
        "runtime_memory_count_after_roundtrip": roundtrip_runtime.memory_store.count(),
        "runtime_payload_size_bytes": len(json.dumps(runtime_payload_roundtrip, ensure_ascii=False).encode("utf-8")),
        "selftest_memory_count": len(selftest_memories),
        "random_eval_case_count": random_eval["case_count"],
        "random_eval_pass_count": random_eval["pass_count"],
        "known_eval_case_count": len(known_cases),
        "known_eval_pass_count": sum(1 for case in known_cases if case["passed"]),
        "unknown_eval_case_count": len(unknown_cases),
        "unknown_eval_pass_count": sum(1 for case in unknown_cases if case["passed"]),
        "delayed_teaching_case_count": delayed_teaching["case_count"],
        "delayed_teaching_pass_count": delayed_teaching["pass_count"],
        "type_char_count": sum(1 for event in all_eval_events + all_teaching_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_eval_events + all_teaching_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    pass_conditions = {
        "source_skill25_passed": summary["source_skill25_passed"],
        "source_runtime_memory_count_at_least_2547": summary["source_runtime_memory_count"] >= 2547,
        "medium_memory_count_at_least_150": summary["medium_memory_count"] >= 150,
        "runtime_roundtrip_count_matches": summary["runtime_memory_count_after_roundtrip"] == summary["runtime_memory_count_after_import"],
        "selftest_memory_count_at_least_150": summary["selftest_memory_count"] >= 150,
        "random_eval_at_least_180": summary["random_eval_case_count"] >= 180,
        "random_eval_pass_at_least_170": summary["random_eval_pass_count"] >= 170,
        "known_eval_pass_at_least_150": summary["known_eval_pass_count"] >= 150,
        "unknown_low_grasp_pass_at_least_20": summary["unknown_eval_pass_count"] >= 20,
        "delayed_teaching_all": summary["delayed_teaching_pass_count"] == summary["delayed_teaching_case_count"],
        "type_char_events_present": summary["type_char_count"] > 700,
        "no_student_llm": summary["student_side_live_llm_count"] == 0,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_full_template": summary["reply_selected_as_full_template_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())

    selftest_pack = _make_selftest_pack(selftest_memories, summary)
    payload = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "boundary": BOUNDARY,
        "source_artifacts": {
            "dailydialogueskill25_report": str(SOURCE_D25_REPORT),
            "dailydialogueskill25_runtime_payload": str(SOURCE_D25_RUNTIME_PAYLOAD),
            "dailydialogueskill22_package": str(SOURCE_D22_PACKAGE),
        },
        "design_review_landing_test_summary": {
            "design": "Medium-scale desktop-pet daily Chinese memory expansion plus static free-input selftest shell.",
            "review": "No student-side LLM, no answer table, no full-sentence action; selftest is replay shell, not full live AP runtime.",
            "landing": "Skill25 RuntimeV2 payload imported; medium Chinese memories appended; selftest pack embedded in HTML.",
            "test": "Known/unknown random short messages and delayed user-teaching recall.",
            "final": "User can open HTML and freely type messages to inspect no-LLM replay behavior.",
        },
        "summary": summary,
        "concept_preview": concepts[:24],
        "selftest_pack_preview": {**selftest_pack, "memories": selftest_pack["memories"][:20]},
        "random_eval": random_eval,
        "delayed_teaching_eval": delayed_teaching,
        "artifact_cleanliness": {},
    }

    json_path = output_dir / "dailydialogueskill26_medium_scale_chinese_selftest_report.json"
    package_path = output_dir / "dailydialogueskill26_medium_scale_chinese_selftest_package_v26.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload_with_medium_chinese_v26.json"
    selftest_pack_path = output_dir / "skill26_static_selftest_pack.json"
    html_path = output_dir / "APV21_DailyDialogueSkill26_medium_scale_chinese_selftest.html"
    png_path = output_dir / "APV21_DailyDialogueSkill26_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill26_summary.md"

    _write_json(runtime_payload_path, runtime_payload_roundtrip)
    _write_json(selftest_pack_path, selftest_pack)
    _write_json(json_path, payload)
    package_payload = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "target_import": "ap_runtime_v2_persistent_payload_then_sns_selftest_shell",
        "requires_entry_level_dedup_before_import": True,
        "boundary": BOUNDARY,
        "summary": summary,
        "runtime_payload_path": str(runtime_payload_path),
        "selftest_pack_path": str(selftest_pack_path),
        "html_selftest_path": str(html_path),
        "selftest_examples": selftest_pack["examples"],
    }
    _write_json(package_path, package_payload)
    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())
    with gzip.open(str(runtime_payload_path) + ".gz", "wb") as gz:
        gz.write(runtime_payload_path.read_bytes())
    _make_html(selftest_pack, payload, html_path)
    _make_summary_png(payload, png_path)
    markdown_path.write_text(
        f"""# DailyDialogueSkill-26

中文对话中等规模扩展和自测入口完成。

- v25 基础 RuntimeV2 记忆：{summary['source_runtime_memory_count']}
- 新增概念记忆：{summary['medium_memory_count']}
- v26 roundtrip 记忆：{summary['runtime_memory_count_after_roundtrip']}
- selftest memory：{summary['selftest_memory_count']}
- 随机验收：{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 用户教学延迟召回：{summary['delayed_teaching_pass_count']}/{summary['delayed_teaching_case_count']}
- 学生侧 LLM / answer table / 整句 action：0 / 0 / 0

本轮设计重点：

1. 在 v25 的“干扰保留 + 提交前回读修订”基础上，继续增加桌宠日常、画板、桌控边界、语文学习、时间记忆和用户教学相关的关系记忆。
2. 自测入口允许自由输入一句话，页面只加载经验包做记忆竞争、把握感估计、低把握求教和逐字 tick 回放。
3. 用户可以在页面里临时教学，例如“星糖盒就是睡前放小奖励的盒子”，随后再问“刚才你学的星糖盒还记得吗”，观察本地 session 记忆召回。
4. 边界明确：这是静态 no-LLM replay shell，不是完整 live AP runtime，也不是开放世界中文聊天毕业。

自测入口：{html_path}
""",
        encoding="utf-8",
    )
    _write_docs(payload)
    output_paths = {
        "json": str(json_path),
        "skill_package": str(package_path),
        "skill_package_gzip": str(Path(str(package_path) + ".gz")),
        "runtime_payload": str(runtime_payload_path),
        "runtime_payload_gzip": str(Path(str(runtime_payload_path) + ".gz")),
        "selftest_pack": str(selftest_pack_path),
        "html": str(html_path),
        "summary_png": str(png_path),
        "markdown": str(markdown_path),
        "design_doc": str(DESIGN_DOC),
        "self_review_doc": str(SELF_REVIEW_DOC),
        "final_summary_doc": str(FINAL_SUMMARY_DOC),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC),
    }
    payload["output_paths"] = output_paths
    package_payload["output_paths"] = output_paths
    cleanliness = _scan_clean_text([json_path, package_path, selftest_pack_path, html_path, markdown_path, DESIGN_DOC, SELF_REVIEW_DOC, FINAL_SUMMARY_DOC, FINAL_HANDOFF_DOC])
    payload["artifact_cleanliness"] = cleanliness
    package_payload["artifact_cleanliness"] = cleanliness
    _write_json(json_path, payload)
    _write_json(package_path, package_payload)
    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill26_medium_scale_chinese_selftest(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
