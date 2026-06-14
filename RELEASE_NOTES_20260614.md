# APV2 Release Notes 2026-06-14

本仓库是 APV2 发布包的一部分，角色是：GL 学习协议、开放中文对话课程、teacher-off/no-leakage 验证和技能包材料。

This repository is one part of the APV2 public release package. Its role is: GL 学习协议、开放中文对话课程、teacher-off/no-leakage 验证和技能包材料.

## Release Tag

`apv2-release-20260614-final-longreport`

## Evidence Included

- OpenWorld-Foundation Controlled Live Fresh300: 300/300, reply unique 294, ablation 6/6。
- Skill38 Codex Fresh300 Teacher-Off Run: 300/300, threshold >=290/300, no-leakage 300/300。
- 学生侧边界: student_side_llm=false, 无 provider、无 answer table、无 regex route、无 hidden solver、无整句动作宏。

## Reproduction Anchors

- Repository manifest: `PUBLIC_STAGING_MANIFEST.json`
- Cross-repository zip summary: `release_repos_20260614/PUBLIC_REPO_STAGING_SUMMARY.json`
- Paper artifact manifest: `paper_artifacts/release_20260614/release_manifest_20260614.json`
- Main AP-Core repository: `https://github.com/ginsonko/Artificial-PsyArch-V2`
- GL repository: `https://github.com/ginsonko/APV2-GL-OpenWorld-Chinese`
- Artifact repository: `https://github.com/ginsonko/APV2-Reproduction-Artifacts`
- Third-party reference implementation: `https://github.com/ACG-j/artificial_psyarch`

## Suggested Quick Checks

- `python -m pytest GL_TaskBuilder/tests/test_gl_skill38_codex_fresh300_teacher_off_run.py -q`
- `python -m pytest GL_TaskBuilder/tests/test_gl_openworld_controlled_live_fresh300_run.py -q`

## Evidence Layering

AP-Core、GL、第三方复现和 Product/Canvas/Desktop 证据线在发布材料中分层呈现。AP-Core 负责底层机制验证；GL 负责学习协议和开放中文对话验证；artifact 仓库负责冻结证据与复现锚点；Product/Canvas/Desktop 证据线展示受控应用接口和外部效度。
