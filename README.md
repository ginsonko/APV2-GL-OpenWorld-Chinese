# APV2-GL-OpenWorld-Chinese / APV2 中文开放对话学习验证

本仓库是 APV2 的 GL 学习与验证层，负责开放中文对话课程、teacher-off 验证、Fresh300 题库、Skill38 证据、no-leakage 审计和技能包组织。

This repository contains the GL learning and validation layer for APV2 open-world Chinese dialogue: curricula, teacher-off evaluations, Fresh300 runs, Skill38 evidence, no-leakage audits, and skill packages.

## 发布锚点 / Release Anchors

- Official release tag: `apv2-release-20260614-final-longreport`
- Repository manifest: `PUBLIC_STAGING_MANIFEST.json`
- Protocol entry: `GL_TaskBuilder/EDUCATION_PROTOCOL.md`
- Experiment reports: `GL_TaskBuilder/docs/`

## 关键结果 / Key Results

- OpenWorld-Foundation Controlled Live Fresh300: `300/300`, reply unique `294`, ablation `6/6`.
- Skill38 Codex Fresh300 Teacher-Off Run: `300/300`, threshold `>=290/300`, no-leakage `300/300`.
- Skill38 frozen bank SHA-256: `c55e39e307092295568e417e01f17978aaf297748054674d9b7b03bc6ab35f5e`.

## 仓库内容 / Contents

- `GL_TaskBuilder/EDUCATION_PROTOCOL.md`: 学习协议与验证边界。
- `GL_TaskBuilder/experiments/`: Skill38、OpenWorld-Foundation、Fresh300 和开放中文对话实验。
- `GL_TaskBuilder/tests/`: teacher-off/no-leakage 回归测试。
- `GL_TaskBuilder/docs/`: 冷保存、最终汇总和实验报告。
- `core/`, `memory/`, `config/`: 与 AP-Core 对齐的底层运行依赖。

## 边界 / Boundary

GL 只负责学习协议、课程和验证。它不是 AP-Core runtime 机制证明。学生侧保持 `student_side_llm=false`，不使用 answer table、regex route、关键词硬门、hidden solver 或整句动作宏。

GL is the learning protocol and validation layer, not the AP-Core runtime proof. The student side remains free of student-side LLM, answer tables, regex routes, hidden solvers, and full-sentence action macros.

## 快速验证 / Quick Validation

```bash
python -m pytest GL_TaskBuilder/tests/test_gl_skill38_codex_fresh300_teacher_off_run.py -q
python -m pytest GL_TaskBuilder/tests/test_gl_openworld_controlled_live_fresh300_run.py -q
```

## License / 许可证

本仓库按 `APV2 Public Research License v2026-06-14` 发布为 source-available public research preview。允许公开阅读、克隆、本地复验、非商业研究评估和合理引用；商业使用、模型训练或评测数据复用、数据集/技能包再打包、产品部署或声称官方衍生版本需要另行授权。完整条款见 `LICENSE`。

This repository is source-available for public research preview under `APV2 Public Research License v2026-06-14`. Public reading, cloning, local reproduction, non-commercial research evaluation, and citation are permitted; commercial use, model-training/evaluation-data reuse, dataset or skill-package repackaging, product deployment, and official-release claims require separate permission. See `LICENSE`.
