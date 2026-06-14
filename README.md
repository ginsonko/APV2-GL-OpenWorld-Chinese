# APV2-GL-OpenWorld-Chinese / APV2 中文开放对话学习验证

        本仓库是 APV2 的 GL 学习与验证层，负责开放中文对话课程、teacher-off 验证、Fresh300 题库、Skill38 证据、no-leakage 审计和技能包组织。

        This repository contains the GL learning and validation layer for APV2 open-world Chinese dialogue: curricula, teacher-off evaluations, Fresh300 runs, Skill38 evidence, no-leakage audits, and skill packages.

        ## 关键结果 / Key results

        - OpenWorld-Foundation Controlled Live Fresh300: `300/300`, reply unique `294`, ablation `6/6`.
        - Skill38 Codex Fresh300 Teacher-Off Run: `300/300`, threshold `>=290/300`, no-leakage `300/300`.
        - Skill38 frozen bank SHA-256: `c55e39e307092295568e417e01f17978aaf297748054674d9b7b03bc6ab35f5e`.

        ## 边界 / Boundary

        GL 只负责学习协议、课程和验证。它不是 AP-Core runtime 机制证明。学生侧保持 `student_side_llm=false`，不使用 answer table、regex route、关键词硬门、hidden solver 或整句动作宏。

        GL is the learning protocol and validation layer, not the AP-Core runtime proof. The student side remains free of student-side LLM, answer tables, regex routes, hidden solvers, and full-sentence action macros.

        ## 快速验证 / Quick validation

        ```bash
        python -m pytest GL_TaskBuilder/tests/test_gl_skill38_codex_fresh300_teacher_off_run.py -q
        python -m pytest GL_TaskBuilder/tests/test_gl_openworld_controlled_live_fresh300_run.py -q
        ```
