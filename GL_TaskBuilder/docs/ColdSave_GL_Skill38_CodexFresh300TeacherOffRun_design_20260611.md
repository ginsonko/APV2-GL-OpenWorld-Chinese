# Skill38 Codex Fresh300 Teacher-Off Run 设计冷存

Date: 2026-06-11
Route: GL / Skill38 / Codex Fresh300

## 定义

本实验读取已冻结的 Codex Fresh300 题库，执行 GL teacher-off 学生作答，并在学生 commit_reply 之后由 Codex judge 事后评分。题库 SHA-256 必须匹配 `c55e39e307092295568e417e01f17978aaf297748054674d9b7b03bc6ab35f5e`。

## 为什么这样设计

Fresh300 的关键是先冻结题库，再运行学生侧，再评分。学生侧只能读取 `student_visible.turns`，外部题面文本只作为普通 state-field SA 进入短期槽、残差 B 召回、lag successor、认知感受、情绪慢量和低粒度行动链。Codex 只能在提交后作为阅卷人和补课设计者，不能进入学生侧生成。

## 通过标准

300 题全部作答并保存 trace；Codex 事后评分；目标阈值 >=290/300；每题 no-leakage 通过；所有学生侧边界计数为 0；修订类题必须出现 read_buffer/erase_char；结论必须保持 GL / AP-Core / 产品壳路线分离。
