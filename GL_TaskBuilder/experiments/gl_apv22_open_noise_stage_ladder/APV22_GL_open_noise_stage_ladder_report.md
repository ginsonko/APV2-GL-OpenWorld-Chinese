# APV2.2 / GL 噪声微领域学习阶段实验

## 结论

在带旧记忆和旁人闲聊噪声的小领域中，Stage 0-6 仍全部可观察。该结果支持继续扩大微领域对照，但不构成广域开放聊天成熟证明。

## 阶段结果

### Stage 0 噪声观察

- 结果: `pass`
- 观察: 开放噪声没有被清除；目标词、旧记忆和旁人片段都作为普通 SA 进入场。
- 成功示例: 先听到旧词 yunbud 和旁人闲聊，再听到 xinglingcard；三者都进入状态池，后续靠内态和回读分辨。

### Stage 1 噪声中复述

- 结果: `pass`
- 观察: 在旁人噪声存在时，先回读当前目标，再逐字符复述目标词。
- 成功示例: 不是直接提交整句，而是 reread_current_question -> type_char... -> commit_reply。

### Stage 2 噪声后继预测

- 结果: `pass`
- 观察: 噪声场中，目标 cue 的下一步先峰值指向回读，再进入求教和内容吸收。
- 成功示例: Δt=1 的 action::reread 最强，说明噪声下先回读当前问题，而不是直接答旧词。

### Stage 3 多后继竞争

- 结果: `pass`
- 观察: 噪声没有被抹掉：旧词、旁人噪声和目标词 family 共同竞争，但目标相关 family 保留可召回性。
- 成功示例: 同一个场里能看见 old_water_marker、ask_teach、ignore_noise 等多个 family，而不是一条固定答案。

### Stage 4 内态范式绑定

- 结果: `pass`
- 观察: 同一目标词在不同内态和噪声背景下进入不同回复范式。
- 成功示例: low_grasp -> ask_teach；learned_closure -> concise_answer；repetition_fatigue -> brief_repeat_boundary。

### Stage 5 噪声恢复关键词

- 结果: `pass`
- 观察: 在旧记忆干扰下，系统先回读和修订，再组织低把握求教关键词。
- 成功示例: 旁人噪声后不是胡编，而是回读两次、修订一次，再输出 dont_know / teach_me 方向。

### Stage 6 冷回测与风格细化

- 结果: `pass`
- 观察: 延迟到更冷的 tick 后，目标词仍能回到 concise_answer family，并形成更自然的短句。
- 成功示例: 虽然 query 里仍有 yunbud 旧词噪声，top family 仍回到 xinglingcard 的 concise_answer。

## 边界

不是 Skill37 live，不是 Live Fresh300，不是 AP-Core runtime proof；禁止 answer table、regex route、整句动作宏、学生侧 LLM、hidden solver。
