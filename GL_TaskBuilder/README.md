# GL TaskBuilder

GL means General task learning and construction system.

This folder is the engineering/application direction: AP plus teacher protocol, skill scaffold, action registry, learned skill actions, Python/tool/LLM/OCR/desktop adapters, and taredacted-test-key training flows.

It is intentionally separate from `AP_Core_Proof/`.

## What This Folder Is For

- Build useful taredacted-test-key systems.
- Reuse AP-Core learned skill actions.
- Use teacher protocols and scaffold fading.
- Explore daily dialogue, visual text, desktop dry-run, math demonstrations, long memory, public showcases.

## What This Folder Must Not Claim

- It must not be used as pure AP body proof.
- If a Python/LLM/rule/tool module helps, the report must say so.
- If an AP-Core skill is reused, the report must cite `ap_core_skill_registry_reference/`.

## Read First

1. `EDUCATION_PROTOCOL.md`
2. `SKILL_PACKAGES.md`
3. `docs/AP_Route_DualTrack_Definition_20260603.md`
4. `docs/AP_LearnedSkillRegistry_Design_20260603.md`
5. `docs/GL_MinRuntime0_Design_20260603.md`
6. `EXPERIMENT_INDEX.md`
7. `docs/GL_StrongestNurturingSystem_FeasibilityPlan_20260603.md`
8. `docs/GL_ProductKernel0_Design_20260603.md`
9. `docs/GL_ProductKernel1_AdapterContracts_Design_20260604.md`
10. `docs/GL_ProductKernel2_DefaultAssetCatalog_Design_20260604.md`
11. `docs/GL_ProductKernel3_GameSkeleton_Design_20260604.md`

## Current Mainline Prototype

- `gl_runtime/min_runtime.py`: local GL-MinRuntime-0.
- `gl_runtime/action_registry.py`: unified local action registry.
- `gl_runtime/skill_package_manager.py`: local skill package index and hash/evidence manager.
- `gl_runtime/dependency_resolver.py`: local dependency audit, alias resolution, and cycle checks.
- `gl_runtime/orchestrator.py`: no-LLM local multi-action orchestration.
- `gl_runtime/manifest_tools.py`: manifest snapshot, diff, and changelog helpers.
- `gl_runtime/boundary_linter.py`: GL/AP-Core boundary wording linter.
- `scripts/run_gl_minruntime0_demo.py`: reproducible local runtime demo.
- `tests/test_gl_minruntime0.py`: local runtime acceptance tests.
- `outputs/GL_MinRuntime0_Demo_20260603.md`: generated demo summary.
- `outputs/gl_action_registry_manifest_20260603.json`: persisted action registry manifest.
- `outputs/gl_minruntime_health_check_20260603.json`: dependency and boundary health check.
- `outputs/GL_ActionRegistry_Changelog_20260603.md`: manifest diff changelog.
- `outputs/gl_boundary_lint_report_20260603.json`: boundary linter report.

This prototype keeps the current GL work grounded: it loads AP-Core learned skills and GL skill packages, registers them as auditable local actions, checks dependencies, persists manifests, and returns dependency/evidence/boundary traces. It does not use live LLM, live desktop control, or hidden solvers.

## Product Kernel Prototype

- `gl_runtime/product_kernel.py`: GL-ProductKernel-0 local product-state loop.
- `gl_runtime/product_manifest.py`: product route, permission, and boundary manifest.
- `gl_runtime/event_bus.py`: append-only JSONL event log.
- `gl_runtime/quest_engine.py`: starter quest definitions and completion logic.
- `gl_runtime/pet_state.py`: egg/pet name, wish, growth, level, quest, and skill state.
- `gl_runtime/skill_inventory.py`: readable inventory view over GL action registry.
- `gl_runtime/audit_snapshot.py`: reviewer-friendly product audit snapshot.
- `scripts/run_gl_productkernel0_demo.py`: reproducible product kernel demo.
- `tests/test_gl_productkernel0.py`: product kernel acceptance tests.

This is the local foundation for the future `<最强养成系统>` desktop pet project. It has no UI yet and does not use live LLM, live desktop control, image generation, TTS, or ASR.

## Product Adapter Contracts

- `gl_runtime/ap_runtime_contract.py`: AP observation/tick/commit packet contract.
- `gl_runtime/fairy_gate_contract.py`: AP commit to Fairy gate decision contract.
- `gl_runtime/permission_model.py`: disabled-by-default permission policy.
- `gl_runtime/asset_pack_contract.py`: default pixel asset pack manifest contract.
- `gl_runtime/product_kernel_contracts.py`: GL-ProductKernel-1 local contract demo.
- `scripts/run_gl_productkernel1_contract_demo.py`: reproducible adapter-contract demo.
- `tests/test_gl_productkernel1_contracts.py`: adapter-contract acceptance tests.

These are local contracts only. They do not run real AP ticks, call live LLMs, control a desktop, or generate images.

## Product Asset Catalog

- `gl_runtime/asset_catalog.py`: default rarity-weighted pet archetype catalog and image-generation request contract.
- `gl_runtime/product_kernel_assets.py`: GL-ProductKernel-2 local asset catalog demo.
- `scripts/run_gl_productkernel2_asset_demo.py`: reproducible asset catalog demo.
- `tests/test_gl_productkernel2_assets.py`: asset catalog acceptance tests.

This is the local foundation for hatching variety and future image2-compatible outfit/growth requests. It does not call live image generation or provide final asset art.

## Product Game Skeleton

- `gl_runtime/game_design_config.py`: game loops, reward tracks, and mature feature checklist.
- `gl_runtime/progression_system.py`: growth curve, reward values, milestones, and progress preview.
- `gl_runtime/ui_flow_contract.py`: onboarding, home, skill panel, and audit dashboard flow contract.
- `gl_runtime/storage_layout.py`: future project config/state/event/asset/report storage layout.
- `gl_runtime/dashboard_contract.py`: audit dashboard panel data contract.
- `gl_runtime/product_kernel_game.py`: GL-ProductKernel-3 local game/product skeleton demo.
- `scripts/run_gl_productkernel3_game_demo.py`: reproducible game skeleton demo.
- `tests/test_gl_productkernel3_game.py`: game skeleton acceptance tests.

This is the local product skeleton for the future desktop pet. It does not implement UI, call live LLMs, or control a desktop.

## Future Bridge Prototype

- `gl_runtime/ap_first_agent_bridge.py`: AP-first / LLM-gate bridge protocol demo.
- `scripts/run_gl_apfirst_agent_bridge_demo.py`: reproducible demo runner.
- `tests/test_gl_apfirst_agent_bridge.py`: protocol acceptance tests.
- `outputs/GL_APFirst_AgentBridge_Demo_20260603.md`: generated demo summary.

This bridge is useful later, but it is not the immediate priority. It is not a PA replacement yet and not an AP-Core proof.

## Future Product Planning

- `docs/GL_StrongestNurturingSystem_FeasibilityPlan_20260603.md`: feasibility, boundary, architecture, gap list, and phased plan for the future `<最强养成系统>` desktop pet project.

This is planning only. The third sibling project should be created after GL-ProductKernel-0 lands: product manifest, event bus, quest engine, pet state, skill inventory, and audit snapshots.

## Example Areas

- `experiments/commonsense*`: daily dialogue and common-sense training.
- `experiments/visualtext*`: visual text/UI reading prototypes.
- `experiments/desktoptext*`: desktop/game-like dry-run workflow training.
- `experiments/math*`: broad math/word-problem demonstrations and retention streams.
- `experiments/p1l*` and `experiments/p1m*`: teacher/scaffold/protocol experiments.
- `gl_runtime/*`: GL runtime/agent bridge prototypes.

## Boundary

This direction can optimize usefulness, speed, token cost, local storage, teacher protocols, and task adaptation. It does not need to prove every effect comes from AP alone, but it must label all dependencies clearly.
