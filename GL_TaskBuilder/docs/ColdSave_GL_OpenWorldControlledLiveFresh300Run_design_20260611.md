# OpenWorld-Foundation 受控 Live Fresh300 尝试设计冷存
Date: 2026-06-11

## 定义

本轮是 Stage 5 开放对话压力测试的一次受控 Live Fresh300 尝试。它冻结实际题面，让 AP teacher-off 作答，再由 Codex 事后逐题阅卷。它不是 AP-Core runtime full proof，不是桌宠产品壳证明，也不宣称自然语言对话基座完成。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：20 类 x 15 条，共 `300` 条实际题面，覆盖日常开场、未知求教、常识、高难诚实、桌宠任务、OCR 读回、权限风险、情绪陪伴、含糊指代、噪声、长上下文、重复输入、自我修订、时间感、延迟意图、A+B、A+B+C、生活常识、最新更正和混合压力。
- 审查完善：继承 preflight ready；学生侧 provider/LLM/API key/network/solver 全关；题面不进入训练记忆；Codex 只在提交后阅卷。
- 通过落地：输出 prompt bank、学生 trace、Codex 逐题判卷、CSV、Markdown、HTML 和冷存文档。
- 严谨验收测试：Live Fresh300 `300/300`，阈值 `>=290`；表达唯一数 `294`；消融 `6/6`。
- 最终汇总报告：克制结论写入 final summary，不越界声称 AP-Core 或自然语言基座完成。
