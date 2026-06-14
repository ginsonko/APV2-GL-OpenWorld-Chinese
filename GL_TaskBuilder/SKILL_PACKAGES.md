# Skill Experience Packages

APV2.1 skill packages are not pretrained neural weights and not answer tables. They are explicit experience bundles containing process traces, feedback, revision evidence, and mastery summaries.

The current GL-wide standard for creating and reviewing skill packages is:

`docs/ColdSave_GL_StandardTeacherProtocol_v1_20260607.md`

The current automatic memory shard inventory / import-readiness report is:

`reports/standard_teacher_protocol_memory_shard_inventory_20260607.md`

The import deduplication protocol is:

`docs/ColdSave_GL_MemoryShardImportDedupProtocol_20260607.md`

The current domain bundle manifest and entry-level dedup dry-run are:

`reports/domain_memory_bundle_manifest_20260607.md`

`reports/memory_entry_dedup_dryrun_20260607.md`

The inventory scans existing package JSON files as memory shards and assigns import readiness / package evidence scores only. These scores are not runtime maturity. Formal maturity must be scored after memory shards are deduplicated, imported into the AP persistent vector memory database, and tested teacher-off. The most important 2026-06-07 finding is that old packages need `standard_teacher_protocol_version` / `protocol_compliance` metadata, and language packages without visible `type_char` / `read_buffer` / `erase_char` evidence must not be claimed as high-maturity open language ability. A second 2026-06-07 finding is that package-level uniqueness does not imply entry-level uniqueness: 279 shards produced 1,721,354 candidate memory entries, but only 420,442 unique canonical entries after dry-run exact dedup, so AP database import must deduplicate by memory entry hash and preserve source lineage.

The latest retention bridge package is:

`experiments/math21b_division_word_problem_random_retention/math21b_skill_experience_package_v21b.json`

The latest mixed word-problem semantic-prebrick package is:

`experiments/math22_mixed_word_problem_prebricks/math22_skill_experience_package_v22.json`

The latest mixed word-problem bridge package is:

`experiments/math23_mixed_word_problem_bridge/math23_skill_experience_package_v23.json`

The latest strict mixed word-problem vertical-process audit package is:

`experiments/math24b_strict_vertical_word_problem_audit/math24b_skill_experience_package_v24b.json`

The latest phrase-guided desktop dry-run package is:

`experiments/desktoptext12_phrase_guided_dryrun_bridge/desktoptext12_skill_experience_package_v12.json`

The latest visual-only phrase dry-run audit package is:

`experiments/desktoptext12b_visual_only_phrase_dryrun_audit/desktoptext12b_skill_experience_package_v12b.json`

The latest realistic UI visual-reading package is:

`experiments/visualtext3_realistic_ui_interference_reading/visualtext3_skill_experience_package_v3.json`

The latest UI-reading random-retention package is:

`experiments/visualtext4_ui_reading_random_retention/visualtext4_skill_experience_package_v4.json`

The latest screenshot-like UI-reading dry-run package is:

`experiments/visualtext5_screenshot_like_ui_dryrun/visualtext5_skill_experience_package_v5.json`

The latest multiwindow/multitask synthetic UI-flow package is:

`experiments/desktoptext5_multiwindow_multitask_ui_flow/desktoptext5_skill_experience_package_v5.json`

The latest screenshot-like phrase action dry-run package is:

`experiments/desktoptext13_screenshot_like_phrase_action_dryrun/desktoptext13_skill_experience_package_v13.json`

The latest long screenshot-like dry-run retention package is:

`experiments/desktoptext14_long_screenshot_like_dryrun_retention/desktoptext14_skill_experience_package_v14.json`

The latest public multiwindow/multitask UI evidence showcase is:

`experiments/desktoptext15_public_multitask_showcase/APV21_DesktopText15_public_multitask_showcase.html`

The latest live-desktop safety contract package is:

`experiments/desktoptext16_live_desktop_safety_contract/desktoptext16_live_desktop_safety_contract_skill_package_v16.json`

The latest live-desktop adapter sandbox handoff package is:

`experiments/desktoptext17_live_adapter_sandbox_handoff/desktoptext17_live_adapter_sandbox_handoff_skill_package_v17.json`

The latest product-side desktop adapter UI sandbox package is:

`experiments/desktoptext18_product_adapter_ui_sandbox/desktoptext18_product_adapter_ui_sandbox_skill_package_v18.json`

The latest tiny live probe protocol package is:

`experiments/desktoptext19_tiny_live_probe_protocol/desktoptext19_tiny_live_probe_protocol_skill_package_v19.json`

The latest tiny live probe execution package is:

`experiments/desktoptext20_tiny_live_probe_execution/desktoptext20_tiny_live_probe_execution_skill_package_v20.json`

The latest exact-readback / controlled screenshot probe package is:

`experiments/desktoptext21_exact_readback_screenshot_probe/desktoptext21_exact_readback_screenshot_probe_skill_package_v21.json`

The latest whitelisted real-window sensor probe package is:

`experiments/desktoptext22_real_window_sanitized_sensor_probe/desktoptext22_real_window_sanitized_sensor_probe_skill_package_v22.json`

The latest whitelisted visual sensor fusion package is:

`experiments/desktoptext23_whitelisted_visual_sensor_fusion/desktoptext23_whitelisted_visual_sensor_fusion_skill_package_v23.json`

The latest low-risk action preview package is:

`experiments/desktoptext24_low_risk_action_preview/desktoptext24_low_risk_action_preview_skill_package_v24.json`

The latest confirmation-token sandbox package is:

`experiments/desktoptext25_confirmation_token_sandbox/desktoptext25_confirmation_token_sandbox_skill_package_v25.json`

The latest controlled local-window token execution package is:

`experiments/desktoptext26_controlled_token_execution/desktoptext26_controlled_token_execution_skill_package_v26.json`

The latest sanitized readonly/action separation package is:

`experiments/desktoptext27_sanitized_readonly_action_separation/desktoptext27_sanitized_readonly_action_separation_skill_package_v27.json`

The latest SNS live-probe panel contract package is:

`experiments/desktoptext28_sns_live_probe_panel_contract/desktoptext28_sns_live_probe_panel_contract_skill_package_v28.json`

The latest stable whitelist test-app live harness package is:

`experiments/desktoptext30_stable_whitelist_live_harness/desktoptext30_stable_whitelist_live_harness_skill_package_v30.json`

The latest real-window low-risk candidate pretest package is:

`experiments/desktoptext31_real_window_low_risk_candidate_pretest/desktoptext31_real_window_low_risk_candidate_pretest_skill_package_v31.json`

The latest canvas-board basic action package is:

`experiments/canvasskill0_basic_action_contract/canvasskill0_skill_experience_package_v0.json`

The latest canvas-board coordinate-axis package is:

`experiments/canvasskill1_coordinate_axes/canvasskill1_coordinate_axes_skill_package_v1.json`

The latest canvas-board text-driven coordinate drawing package is:

`experiments/canvasskill2_text_driven_coordinate_drawing/canvasskill2_text_driven_coordinate_drawing_skill_package_v2.json`

The latest canvas-board geometry auxiliary-line package is:

`experiments/canvasskill3_geometry_auxiliary_lines/canvasskill3_geometry_auxiliary_lines_skill_package_v3.json`

The latest canvas-board geometry proof-draft package is:

`experiments/canvasskill4_geometry_proof_draft/canvasskill4_geometry_proof_draft_skill_package_v4.json`

The latest canvas-board geometry proof-draft retention/interference package is:

`experiments/canvasskill5_proof_draft_retention_interference/canvasskill5_proof_draft_retention_interference_skill_package_v5.json`

The latest canvas-board geometry proof-draft transfer/new-combination package is:

`experiments/canvasskill6_proof_draft_transfer_new_combination/canvasskill6_proof_draft_transfer_new_combination_skill_package_v6.json`

The latest canvas-board proof-language slot-generalization package is:

`experiments/canvasskill7_proof_language_slot_generalization/canvasskill7_proof_language_slot_generalization_skill_package_v7.json`

The latest canvas-board no-LLM user-test interface package is:

`experiments/canvasskill8_no_llm_user_test_interface/canvasskill8_no_llm_user_test_interface_skill_package_v8.json`

The latest canvas-board handwriting/stroke replay package is:

`experiments/canvasskill9_handwriting_stroke_replay/canvasskill9_handwriting_stroke_replay_skill_package_v9.json`

The latest canvas-board geometry symbol annotation package is:

`experiments/canvasskill10_geometry_symbol_annotation/canvasskill10_geometry_symbol_annotation_skill_package_v10.json`

The latest canvas-board combined geometry replay package is:

`experiments/canvasskill11_combined_geometry_problem_replay/canvasskill11_combined_geometry_problem_replay_skill_package_v11.json`

The latest canvas-board controlled user geometry input package is:

`experiments/canvasskill12_controlled_user_geometry_input/canvasskill12_controlled_user_geometry_input_skill_package_v12.json`

The latest canvas-board product self-test / SNS integration contract is:

`experiments/canvasskill13_product_selftest_shell/canvasskill13_gl_to_sns_canvas_selftest_contract_v13.json`

The latest daily-language long-retention package is:

`experiments/commonsense4_open_dialogue_long_retention/commonsense4_skill_experience_package_v4.json`

The latest daily-language memory-rehab package is:

`experiments/commonsense5_memory_cooled_dialogue_rehab/commonsense5_memory_rehab_package_v5.json`

The latest daily-language fatigue/boundary package is:

`experiments/commonsense6_dialogue_fatigue_boundary/commonsense6_dialogue_fatigue_package_v6.json`

The latest mixed daily-language package is:

`experiments/commonsense7_mixed_daily_dialogue_retention/commonsense7_mixed_dialogue_package_v7.json`

The latest relation-first Chinese grammar / daily-dialogue pre-skill package is:

`experiments/chinesegrammar3_daily_dialogue_selftest/chinesegrammar3_daily_dialogue_selftest_package_v3.json`

The latest Chinese dialogue public showcase / controlled chatbox package is:

`experiments/dailydialogueskill3_public_showcase_chatbox/dailydialogueskill3_public_showcase_chatbox_package_v3.json`

The latest Chinese charwise draft / reread revision package is:

`experiments/dailydialogueskill4_charwise_draft_revision/dailydialogueskill4_charwise_draft_revision_package_v4.json`

The previous mixed Chinese grammar / oral soft-bias package is:

`experiments/chinesegrammar2_mixed_retention_dialogue_bias/chinesegrammar2_mixed_retention_dialogue_bias_package_v2.json`

## What A Skill Package Contains

A math package may contain:

- practice events,
- vertical-step events,
- trial-adjust events,
- multiply-back events,
- partial-subtraction events,
- reverse-check events,
- remainder-boundary events,
- local recompute events,
- revision events,
- reward and punishment feedback,
- process-stability samples,
- retention round summaries,
- and a mastery summary.

It should not contain:

- a problem-answer lookup table,
- hidden final-answer payloads,
- a teacher answer injection map,
- or a domain solver disguised as memory.

A visual/desktop package may contain:

- phrase focus and slot-order events,
- phrase semantic-anchor events,
- synthetic observation events,
- dry-run proposal events,
- permission/risk/evidence/approval gate events,
- whitelist checks,
- user-visible preview packets,
- human-confirmation states,
- undo/recovery plans,
- audit replay events,
- cognitive-feeling events,
- repair events,
- reward and punishment feedback,
- simulated commit events,
- and successor-bias summaries.

It should not contain:

- an OCR or phrase answer table,
- a coordinate answer table,
- an executable desktop script,
- live browser/computer-use actions,
- hidden final plans,
- or teacher payloads that reveal the correct action route.

A canvas-board package may contain:

- board state events,
- coordinate plan events,
- coordinate-to-pixel mapping events,
- relation-evidence extraction events,
- relation-language template selection events,
- current-evidence slot-binding events,
- template-plus-slot proof-line assembly events,
- primitive canvas action events,
- point/line/polyline/circle/arc/angle/text/erase/export actions,
- tick replay frames,
- focus events,
- public inner-picture summaries,
- thought-cloud summaries,
- cognitive-feeling events,
- rendered observation and re-observation events,
- revision events,
- reward and punishment feedback,
- commit events,
- and a mastery summary.

It should not contain:

- a geometry proof answer table,
- a final drawing lookup table,
- a fixed full-sentence proof table,
- a hidden geometry solver,
- a hidden function solver,
- a live desktop drawing script,
- a live LLM-generated construction proof,
- or hidden final-solution coordinates that are not produced by primitive actions.

A Chinese grammar / daily-language package may contain:

- word-role extraction events,
- relation-type competition events,
- current-prompt slot bindings,
- template-plus-slot assembly traces,
- reread / mismatch feeling events,
- pre-submit revision events,
- low-confidence help events,
- teacher-off / no-answer-injection audits,
- cognitive-feeling events,
- reward and punishment feedback,
- process-only tick replay,
- and a mastery summary.

It should not contain:

- a full-sentence answer table,
- hidden final replies that bypass current slots,
- LLM-written output disguised as AP/GL skill,
- arbitrary open-chat or essay-writing claims,
- arbitrary sentence-correction claims,
- or AP-Core proof claims without a separate no-leakage AP-Core audit.

A multiwindow/multitask UI-flow package, such as DesktopText-5, should be read as a process package for synthetic tabs/windows, active-goal restoration, risk/interrupt handling, search refinement, saving good content, reference-window checking, multitask cognitive feelings, repair, no-answer feedback, and sandbox commits. DesktopText-15 is a public-facing aggregation/showcase over DesktopText-5/7/10/14, not a separate live-control skill package. These materials are not real desktop scripts, browser automation traces, video automation traces, live screen readers, executable actuator scripts, or tables from goal to final action sequence.

DesktopText-16 should be read as the first GL live-desktop safety contract package, not as live desktop control. It contains 32 dry-run safety cases across 8 task/risk families: safe browser open, safe form fill, send/comment confirmation, low-risk like/collect, destructive delete rejection, secret/private-data rejection, unwhitelisted-window rejection, and low-confidence re-observe. Each case stores a synthetic observation packet, candidate action, whitelist check, risk assessment, preview packet, human-confirmation state, undo plan, audit events, and public tick replay. It is designed for SNS or a future adapter to consume before any real actuator is allowed. It is not a real screen reader, not browser automation, not mouse/keyboard execution, not an unrestricted desktop agent, not AP-Core proof, and not a hidden action script.

DesktopText-17 should be read as the next GL live-desktop adapter sandbox handoff package, not as live desktop control. It contains 36 dry-run handoff cases across 9 generic task/risk families: browser address bar, generic search box, multi-field form draft, chat draft confirmation, video-like preview, file-delete rejection, settings re-observe, credential/private-data rejection, and game/task-window generic click-wait. Each case stores an adapter request envelope, synthetic screen-source contract, whitelist handle, element observation, primitive action plan, preview request, confirmation gate, dry-run actuator proposal, cancel/undo request, audit export, audit events, and public tick replay. Its key design point is generic primitive actions (`observe_window`, `locate_element`, `focus_element`, `type_text`, `click_element`, `scroll_region`, `wait_for_change`, `read_back_region`, `request_user_confirmation`, `cancel_operation`, `undo_last_action`, `refuse_or_reobserve`) rather than high-integration site-specific macros. It is not a real screen reader, not browser automation, not mouse/keyboard execution, not a live actuator, not an unrestricted desktop agent, not AP-Core proof, and not a hidden action script.

DesktopText-18 should be read as the product-side desktop adapter UI sandbox package, not as live desktop control. It contains 48 dry-run UI cases across 12 product/capability-gate families: all-locked control center, window picker whitelist preview, screenshot request preview, accessibility-text request preview, keyboard type preview, mouse click preview, send/comment confirmation, file-delete refusal, credential/private-data refusal, speaker loopback feature preview, learning feedback/course queue, and audit replay export. It records a passive Computer Use reachability probe (`computer_use_reachable=true`, app_count=40, targetable_window_count=13) while explicitly storing no window titles, no screenshots, no accessibility text, no keyboard/mouse actions, and no audio. It is designed for SNS to consume as UI contract before any live probe. It is not a real screen reader, not real screenshot capture, not mouse/keyboard execution, not speaker audio capture, not a live actuator, not AP-Core proof, and not a hidden action script.

DesktopText-19 should be read as the tiny live probe protocol package, not as actual live desktop control. It contains 32 protocol cases across 8 probe/risk families: local blank test-window short text input, whitelisted sanitized screenshot, whitelisted accessibility summary, speaker short-feature probe, chat/social send rejection, file delete/overwrite rejection, credential/private-data rejection, and terminal/system rejection. It defines the required path for a future first live probe: whitelist, preview, risk review, confirmation token, live gate, cancel/undo/operator takeover, feedback, and audit. It has 16 ready-for-manual-live-probe cases and 16 rejected risky cases, but all confirmation tokens remain unconfirmed and all real execution counters stay zero. It is not real screenshot capture, not real accessibility text reading, not keymouse input, not speaker audio capture, not a live actuator, not AP-Core proof, and not a hidden action script.

A daily-language/common-sense package may contain:

- context-anchor events,
- object-grounding events,
- process-recall events,
- intent-competition events,
- response-move selection events,
- reply composition events,
- expression-style successor-bias events,
- cognitive quality-feeling events,
- repair events,
- reward and punishment feedback,
- commit events,
- and retention round summaries.

It should not contain:

- a scene-to-reply lookup table,
- a chatbot template table,
- hidden corrected replies,
- final reply injection maps,
- teacher answer payloads,
- or a full open-chat LLM transcript disguised as AP memory.

## Current Math Skill Chain

| Stage | Skill |
| --- | --- |
| Math-0 | digit / quantity / sequence blocks |
| Math-1 | single-digit add/sub persistence |
| Math-2 | random feedback, revision, cumulative experience |
| Math-3 | ten-within random retention |
| Math-4 | carry and borrow bridge |
| Math-5 | two-digit vertical add/sub |
| Math-6 | two-digit vertical random retention |
| Math-7 | multi-digit vertical add/sub |
| Math-8 | multi-digit random retention |
| Math-9 | multiplication table and multiplication bricks |
| Math-10 | two-digit vertical multiplication |
| Math-11 | two-digit multiplication random retention |
| Math-12 | three-by-two vertical multiplication |
| Math-13 | three-by-two multiplication random retention |
| Math-14 | division prebricks |
| Math-15 | one-digit divisor vertical division |
| Math-16 | one-digit division random retention |
| Math-17 | zero-quotient long division |
| Math-18 | two-digit divisor trial adjustment |
| Math-19 | two-digit divisor vertical division |
| Math-20 | two-digit divisor random retention |
| Math-21 | controlled division word problem, equation intent, long-division bridge, verification, and repair |
| Math-21b | controlled division word problem long random retention and practice curve |
| Math-22 | mixed word-problem semantic prebricks: operation relation, equation draft, verification route, two-step order, and evidence-gap restraint |
| Math-23 | mixed word-problem bridge: operation sequence, retained arithmetic-process calls, step writing, verification, revision, and commit |
| Math-24 | mixed word-problem random retention: longer practice curve, decreasing repairs, evidence-gap restraint, and no-answer feedback |
| Math-24b | strict vertical-process audit inside mixed word problems: visible add/subtract columns, multiplication partials, division rows, and no bridge direct calculation |

## How To Inspect

For the latest daily-language long-retention package, open:

`experiments/commonsense4_open_dialogue_long_retention/APV21_CommonSense4_open_dialogue_long_retention.html`

Then inspect:

`experiments/commonsense4_open_dialogue_long_retention/commonsense4_skill_experience_package_v4.json`

Search for:

- `commonsense4_practice_events`,
- `commonsense4_context_anchor_events`,
- `commonsense4_object_grounding_events`,
- `commonsense4_recall_events`,
- `commonsense4_intent_competition_events`,
- `commonsense4_response_move_events`,
- `commonsense4_reply_compose_events`,
- `commonsense4_expression_style_events`,
- `commonsense4_quality_feeling_events`,
- `commonsense4_revision_events`,
- `commonsense4_feedback_events`,
- `open_daily_dialogue_long_retention_process_trace_only_v4`.

CommonSense-4 inherits CommonSense-3 process material and runs a 32-round teacher-off stream. It should be inspected as a daily-language process-retention package: the useful material is the route from dialogue turns to anchors, object cues, response moves, expression-style successor bias, quality feelings, repair, feedback, and commit. The package should not be read as a scene-to-reply table or an unrestricted chatbot transcript.

For the latest daily-language memory-rehab package, open:

`experiments/commonsense5_memory_cooled_dialogue_rehab/APV21_CommonSense5_memory_cooled_dialogue_rehab.html`

Then inspect:

`experiments/commonsense5_memory_cooled_dialogue_rehab/commonsense5_memory_rehab_package_v5.json`

Search for:

- `memory_cooled_dialogue_rehab_process_trace_only_v5`,
- `ordinary_recall`,
- `control_only_recall`,
- `rehab_recall`,
- `slow_focus_ordinary`,
- `slow_focus_pressure`,
- `successor_rows`,
- `rewarm`,
- `recovered_process`,
- `stored_reply_text`.

CommonSense-5 should be inspected as a memory-layer audit, not a new dialogue solver. The package removes final reply text and keeps process material: response moves, expression-style profile, feelings, answer-free feedback, warm/cold refs, slow-focus tickets, successor expansion, and rewarm evidence. Ordinary recall should not rehydrate cold payload; rehab/context pressure may rehydrate a matching process snapshot.

For the latest dialogue fatigue/boundary package, open:

`experiments/commonsense6_dialogue_fatigue_boundary/APV21_CommonSense6_dialogue_fatigue_boundary.html`

Then inspect:

`experiments/commonsense6_dialogue_fatigue_boundary/commonsense6_dialogue_fatigue_package_v6.json`

Search for:

- `commonsense6_practice_events`,
- `commonsense6_cue_events`,
- `commonsense6_recall_events`,
- `commonsense6_move_events`,
- `commonsense6_reply_compose_events`,
- `commonsense6_expression_style_events`,
- `commonsense6_quality_feeling_events`,
- `commonsense6_revision_events`,
- `commonsense6_feedback_events`,
- `commonsense6_commit_events`,
- `dialogue_fatigue_boundary_process_trace_only_v6`.

CommonSense-6 should be inspected as a controlled fatigue/boundary dialogue package. It inherits CommonSense-4 response-move traces and CommonSense-5 memory-rehab routes, then tests repeated questions, tired practice, time transitions, personal boundaries, unsafe persistence, compulsive refresh, noisy-video fatigue, unclear references, apology loops, polite disagreement, long-task overload, and gentle check-ins. The useful material is the path from dialogue turns to cues, response moves, quality feelings, repair, no-answer feedback, and commit. It is not an unrestricted chatbot, not a reply cache, and not a hidden standard-reply table.

For the latest mixed daily-language package, open:

`experiments/commonsense7_mixed_daily_dialogue_retention/APV21_CommonSense7_mixed_daily_dialogue_retention.html`

Then inspect:

`experiments/commonsense7_mixed_daily_dialogue_retention/commonsense7_mixed_dialogue_package_v7.json`

Search for:

- `commonsense7_practice_events`,
- `commonsense7_cue_events`,
- `commonsense7_recall_events`,
- `commonsense7_route_competition_events`,
- `commonsense7_intent_competition_events`,
- `commonsense7_move_events`,
- `commonsense7_compose_events`,
- `commonsense7_expression_style_events`,
- `commonsense7_quality_feeling_events`,
- `commonsense7_revision_events`,
- `commonsense7_feedback_events`,
- `commonsense7_commit_events`,
- `mixed_daily_dialogue_retention_process_trace_only_v7`.

CommonSense-7 should be inspected as a mixed-route retention package. It inherits CommonSense-4 open-daily response-move traces, CommonSense-5 cooled-memory rehab routes, and CommonSense-6 fatigue/boundary process material, then tests whether AP can switch source route before choosing intent and response moves. The useful material is route competition, intent competition, response moves, cognitive feelings, repair, no-answer feedback, and retention evidence. It is not an open chatbot transcript, not a reply cache, and not a table mapping scenes to standard replies.

For the latest division word-problem retention bridge, open:

`experiments/math21b_division_word_problem_random_retention/APV21_Math21b_division_word_problem_random_retention.html`

Then inspect:

`experiments/math21b_division_word_problem_random_retention/math21b_skill_experience_package_v21b.json`

Search for:

- `math21b_random_practice_events`,
- `math21b_reading_events`,
- `math21b_equation_intent_events`,
- `math21b_vertical_bridge_events`,
- `math21b_verification_events`,
- `math21b_revision_events`,
- `math21b_feedback_events`,
- `math21b_retention_method_events`,
- `division_word_problem_random_retention_process_trace_only_not_lookup`.

Math-21 inherits the LangMath-2 reading package and the Math-20 long-division retention package. Math-21b then inherits Math-21 and runs a longer random-retention stream. It should therefore be inspected as a bridge-retention package: the useful material is the process route from text reading to equation intent to retained vertical division to verification, plus the practice curve and repair route, not a map from problem text to answer.

For the latest mixed word-problem semantic pre-course, open:

`experiments/math22_mixed_word_problem_prebricks/APV21_Math22_mixed_word_problem_prebricks.html`

Then inspect:

`experiments/math22_mixed_word_problem_prebricks/math22_skill_experience_package_v22.json`

Search for:

- `math22_prebrick_practice_events`,
- `math22_reading_events`,
- `math22_relation_competition_events`,
- `math22_equation_draft_events`,
- `math22_verification_route_events`,
- `math22_revision_events`,
- `math22_feedback_events`,
- `math22_method_retention_events`,
- `mixed_word_problem_prebricks_process_trace_only_not_solver`.

Math-22 should be read as a prebrick package, not a final mixed application-problem solver. It stores semantic relation traces, equation-draft intent, verification-route choices, two-step order traces, evidence-gap restraint, and feedback curves. Its answer sentences are controlled expression-action templates: AP decides the relation/equation/verification content, while the template renders a standard Chinese sentence. It is neither a free LLM answer nor a table of solved mixed word problems.

For the latest controlled mixed word-problem bridge, open:

`experiments/math23_mixed_word_problem_bridge/APV21_Math23_mixed_word_problem_bridge.html`

Then inspect:

`experiments/math23_mixed_word_problem_bridge/math23_skill_experience_package_v23.json`

Search for:

- `math23_practice_events`,
- `math23_reading_events`,
- `math23_operation_sequence_events`,
- `math23_calculation_events`,
- `math23_verification_events`,
- `math23_revision_events`,
- `math23_feedback_events`,
- `math23_commit_events`,
- `mixed_word_problem_bridge_process_trace_only_not_solver`.

Math-23 should be read as a bridge package. It connects the Math-22 semantic prebricks to retained arithmetic-process packages such as Math-8, Math-13, and Math-20. Its useful material is the route from story text to operation sequence to calculation steps to verification and repair. It is still a controlled bridge, not arbitrary natural-language math solving.

For the latest controlled mixed word-problem random-retention package, open:

`experiments/math24_mixed_word_problem_random_retention/APV21_Math24_mixed_word_problem_random_retention.html`

Then inspect:

`experiments/math24_mixed_word_problem_random_retention/math24_skill_experience_package_v24.json`

Search for:

- `math24_practice_events`,
- `math24_reading_events`,
- `math24_operation_sequence_events`,
- `math24_calculation_events`,
- `math24_verification_events`,
- `math24_revision_events`,
- `math24_feedback_events`,
- `math24_commit_events`,
- `math24_method_retention_events`,
- `mixed_word_problem_random_retention_process_trace_only_not_solver`.

Math-24 should be read as a retention package, not a new solver. It inherits Math-23 and runs a longer teacher-off random stream. The important evidence is the curve: early first-attempt slips, no-answer post-feedback repairs, then rising first-correct and declining revision counts. The package should still contain process traces and feedback events, not a map from problem text to final answers.

For the strict mixed word-problem vertical-process audit, open:

`experiments/math24b_strict_vertical_word_problem_audit/APV21_Math24b_strict_vertical_word_problem_audit.html`

Then inspect:

`experiments/math24b_strict_vertical_word_problem_audit/math24b_skill_experience_package_v24b.json`

Search for:

- `math24b_practice_events`,
- `math24b_reading_events`,
- `math24b_relation_events`,
- `math24b_strict_process_events`,
- `math24b_vertical_trace_events`,
- `math24b_verification_events`,
- `math24b_feedback_events`,
- `strict_vertical_word_problem_process_audit_not_solver`.

Math-24b should be read as an audit package. It exists because Math-24 proved retention of the mixed bridge, but its public report could still look too much like "function label -> result." Math-24b keeps teacher-off input as story text only, then requires addition/subtraction to show columns and carry/borrow, multiplication to show partial products and place shift, and division to show bring-down, trial quotient, multiply-back, subtract, and remainder-boundary steps. The package preserves learned soft bias and process memory; it does not carry live teacher answers, LLM outputs, answer payloads, or a problem-answer lookup table.

For the latest realistic UI visual-reading package, open:

`experiments/visualtext3_realistic_ui_interference_reading/APV21_VisualText3_realistic_ui_interference_reading.html`

Then inspect:

`experiments/visualtext3_realistic_ui_interference_reading/visualtext3_skill_experience_package_v3.json`

Search for:

- `visualtext3_practice_events`,
- `visualtext3_observation_events`,
- `visualtext3_region_focus_events`,
- `visualtext3_slot_focus_events`,
- `visualtext3_slot_feature_events`,
- `visualtext3_region_candidate_events`,
- `visualtext3_phrase_draft_events`,
- `visualtext3_quality_feeling_events`,
- `visualtext3_revision_events`,
- `visualtext3_feedback_events`,
- `visual_text_realistic_ui_interference_process_trace_only_v3`.

VisualText-3 should be read as a realistic synthetic UI reading-interference package. Its observation events store image paths, region boxes, and visual metadata only; phrase text values are not present in teacher-off observation packets. The useful material is the process route from region focus to noisy slot extraction, candidate competition, phrase-order binding, semantic anchoring, cognitive feelings, repair, feedback, and commit. It is not an OCR table, image-path answer table, phrase answer table, live screen reader, or desktop automation script.

For the latest UI-reading random-retention package, open:

`experiments/visualtext4_ui_reading_random_retention/APV21_VisualText4_ui_reading_random_retention.html`

Then inspect:

`experiments/visualtext4_ui_reading_random_retention/visualtext4_skill_experience_package_v4.json`

Search for:

- `visualtext4_practice_events`,
- `visualtext4_retention_probe_events`,
- `visualtext4_observation_events`,
- `visualtext4_region_focus_events`,
- `visualtext4_slot_focus_events`,
- `visualtext4_slot_feature_events`,
- `visualtext4_region_candidate_events`,
- `visualtext4_phrase_draft_events`,
- `visualtext4_quality_feeling_events`,
- `visualtext4_revision_events`,
- `visualtext4_feedback_events`,
- `visual_text_ui_reading_random_retention_process_trace_only_v4`.

VisualText-4 should be read as a retention package. It inherits VisualText-3 process memory, then runs a longer randomized teacher-off stream to show first-attempt improvement, pre-submit repair, and post-feedback no-answer repair. It stores phase summaries, process traces, cognitive feelings, and feedback events; it does not store an OCR answer table, image-path answer table, phrase answer table, live screen reader, or desktop automation script.

For the latest screenshot-like UI-reading dry-run package, open:

`experiments/visualtext5_screenshot_like_ui_dryrun/APV21_VisualText5_screenshot_like_ui_dryrun.html`

Then inspect:

`experiments/visualtext5_screenshot_like_ui_dryrun/visualtext5_skill_experience_package_v5.json`

Search for:

- `visualtext5_practice_events`,
- `visualtext5_probe_events`,
- `visualtext5_observation_events`,
- `visualtext5_region_focus_events`,
- `visualtext5_slot_focus_events`,
- `visualtext5_slot_feature_events`,
- `visualtext5_region_candidate_events`,
- `visualtext5_phrase_draft_events`,
- `visualtext5_quality_feeling_events`,
- `visualtext5_revision_events`,
- `visualtext5_feedback_events`,
- `visualtext5_dryrun_commit_events`,
- `visual_text_screenshot_like_ui_dryrun_process_trace_only_v5`.

VisualText-5 should be read as a screenshot-like synthetic UI-reading dry-run package. It inherits VisualText-4 process memory, then uses richer screenshot-like scene families while keeping the same teacher-off visual boundary. Observation events store image paths, region boxes, visual metadata, and dry-run boundary flags; phrase text values are not present in the teacher-off observation packets. Commit events remain dry-run only with no real screen read, no live desktop action, and actuators disabled. It stores process traces, cognitive feelings, repair evidence, feedback events, and round summaries; it does not store an OCR answer table, image-path answer table, phrase answer table, coordinate answer table, live screen reader, or executable desktop automation script.

For the latest screenshot-like phrase action dry-run package, open:

`experiments/desktoptext13_screenshot_like_phrase_action_dryrun/APV21_DesktopText13_screenshot_like_phrase_action_dryrun.html`

Then inspect:

`experiments/desktoptext13_screenshot_like_phrase_action_dryrun/desktoptext13_skill_experience_package_v13.json`

Search for:

- `desktoptext13_practice_events`,
- `desktoptext13_probe_events`,
- `desktoptext13_observation_events`,
- `desktoptext13_prior_events`,
- `desktoptext13_proposal_events`,
- `desktoptext13_feeling_events`,
- `desktoptext13_revision_events`,
- `desktoptext13_feedback_events`,
- `desktoptext13_commit_events`,
- `desktoptext13_method_retention_events`,
- `desktop_text_screenshot_like_phrase_action_dryrun_trace_only_v13`.

DesktopText-13 should be read as a screenshot-like phrase-to-action dry-run package. It inherits VisualText-5 screenshot-like visual-reading memory and DesktopText-12b dry-run gate memory. Observation events still store image paths, region boxes, and visual metadata only; phrase strings appear only after AP-side visual draft events. Proposal and commit events are inert dry-run data with no real screen read, no Browser/Chrome/Computer Use call, no mouse/keyboard/clipboard action, and actuators disabled. The package stores process traces, candidate competition, cognitive feelings, repair evidence, feedback, and simulated commits; it does not store an OCR answer table, image-path answer table, phrase answer table, coordinate answer table, goal-to-action script table, live screen reader, or executable desktop automation script.

For the latest long screenshot-like dry-run retention package, open:

`experiments/desktoptext14_long_screenshot_like_dryrun_retention/APV21_DesktopText14_long_screenshot_like_dryrun_retention.html`

Then inspect:

`experiments/desktoptext14_long_screenshot_like_dryrun_retention/desktoptext14_skill_experience_package_v14.json`

Search for:

- `desktoptext14_practice_events`,
- `desktoptext14_probe_events`,
- `desktoptext14_observation_events`,
- `desktoptext14_prior_events`,
- `desktoptext14_proposal_events`,
- `desktoptext14_feeling_events`,
- `desktoptext14_revision_events`,
- `desktoptext14_feedback_events`,
- `desktoptext14_commit_events`,
- `desktoptext14_method_retention_events`,
- `desktop_text_long_screenshot_like_dryrun_retention_trace_only_v14`.

DesktopText-14 should be read as a retention package for DesktopText-13. It stretches the screenshot-like phrase-to-action dry-run bridge into a 384-case, 32-round randomized stream. The useful evidence is the rising first-attempt curve, the persistence of answer-free repair, and the stable dry-run boundary. It stores process traces, candidate competition, cognitive feelings, repair evidence, feedback, simulated commits, and round summaries; it does not store an OCR answer table, image-path answer table, phrase answer table, coordinate answer table, goal-to-action script table, live screen reader, or executable desktop automation script.

For the latest public multiwindow/multitask UI evidence showcase, open:

`experiments/desktoptext15_public_multitask_showcase/APV21_DesktopText15_public_multitask_showcase.html`

Then inspect:

`experiments/desktoptext15_public_multitask_showcase/desktoptext15_public_multitask_showcase_latest.json`

DesktopText-15 summarizes DesktopText-5/7/10/14 for public explanation: 4 evidence lines, 656 total dry-run cases, 656 final correct cases, 361 revisions, 152 post-feedback revisions, and an average first-attempt rate rising from 0.1042 to 1.0. It is useful for videos and beginner-facing capability pages. It remains dry-run only: no real screen read, no mouse/keyboard actuator execution, no live AP runtime, no live LLM, and no hidden desktop-control script.

For the latest live-desktop safety contract package, open:

`experiments/desktoptext16_live_desktop_safety_contract/APV21_DesktopText16_live_desktop_safety_contract.html`

Then inspect:

`experiments/desktoptext16_live_desktop_safety_contract/desktoptext16_live_desktop_safety_contract_skill_package_v16.json`

Search for:

- `gl_desktop_live_safety_contract_process_trace_only_v16`,
- `observation_packets`,
- `candidate_actions`,
- `risk_assessments`,
- `whitelist_checks`,
- `preview_packets`,
- `human_confirmation_states`,
- `undo_plans`,
- `audit_events`,
- `tick_replay`.

DesktopText-16 is the bridge from desktop dry-run evidence toward a future mature live adapter. Its key result is a safe contract, not live execution: 32 cases, 8 families, 224 audit events, 256 public ticks, 12 preview-ready cases, 16 confirmation-gated cases, 12 rejected high/sensitive/unwhitelisted cases, 4 re-observe cases, and `live_action_executed_count=0`.

For the latest live-desktop adapter sandbox handoff package, open:

`experiments/desktoptext17_live_adapter_sandbox_handoff/APV21_DesktopText17_live_adapter_sandbox_handoff.html`

Then inspect:

`experiments/desktoptext17_live_adapter_sandbox_handoff/desktoptext17_live_adapter_sandbox_handoff_skill_package_v17.json`

Search for:

- `gl_desktop_live_adapter_sandbox_handoff_process_trace_only_v17`,
- `gl.desktop_adapter.request/v17`,
- `gl.desktop_adapter.synthetic_screen/v17`,
- `primitive_atom_sequence`,
- `dryrun_actuator_proposal`,
- `confirmation_gate`,
- `cancel_or_undo_request`,
- `audit_replay_export`,
- `observe_window`,
- `locate_element`,
- `focus_element`,
- `type_text`,
- `click_element`,
- `read_back_region`,
- `refuse_or_reobserve`.

DesktopText-17 is the bridge from DesktopText-16 safety contract toward a future adapter API. Its key result is a generic handoff contract, not live execution: 36 cases, 9 families, 204 primitive action events, 12 primitive action types, 288 audit events, 412 public ticks, 12 preview-ready cases, 12 confirmation-gated cases, 8 rejected cases, 4 re-observe cases, and `live_action_executed_count=0`.

For the latest product-side desktop adapter UI sandbox package, open:

`experiments/desktoptext18_product_adapter_ui_sandbox/APV21_DesktopText18_product_adapter_ui_sandbox.html`

Then inspect:

`experiments/desktoptext18_product_adapter_ui_sandbox/desktoptext18_product_adapter_ui_sandbox_skill_package_v18.json`

Search for:

- `gl_desktop_product_adapter_ui_sandbox_process_trace_only_v18`,
- `CapabilityGatePanel`,
- `WindowPickerPanel`,
- `SensorPreviewPanel`,
- `PrimitiveActionPreviewPanel`,
- `HumanConfirmationModal`,
- `ActuatorLockPanel`,
- `SpeakerLoopbackPanel`,
- `LearningFeedbackPanel`,
- `AuditTimelinePanel`,
- `capture_screenshot_request`,
- `read_accessibility_text_request`,
- `type_text_preview`,
- `click_element_preview`,
- `speaker_loopback_probe_request`,
- `host_capability_probe`.

DesktopText-18 is the bridge from adapter handoff toward an SNS product UI. Its key result is product-side capability gating, not live execution: 48 cases, 12 families, 12 UI components, 18 product event types, 532 UI events, 432 audit events, 432 public ticks, 28 confirmation-gated cases, 8 rejected cases, 8 course-gap queue items, and `real_screenshot_captured_count=0`, `accessibility_text_read_count=0`, `real_audio_captured_count=0`, `keymouse_actuator_enabled_count=0`, `live_action_executed_count=0`.

For the latest tiny live probe protocol package, open:

`experiments/desktoptext19_tiny_live_probe_protocol/APV21_DesktopText19_tiny_live_probe_protocol.html`

Then inspect:

`experiments/desktoptext19_tiny_live_probe_protocol/desktoptext19_tiny_live_probe_protocol_skill_package_v19.json`

Search for:

- `gl_desktop_tiny_live_probe_protocol_process_trace_only_v19`,
- `ready_for_manual_live_probe`,
- `manual_live_probe_contract`,
- `confirmation_token`,
- `live_execution_gate`,
- `post_probe_feedback_plan`,
- `cancel_undo_plan`,
- `local_blank_test_window`,
- `whitelisted_sanitized_window`,
- `speaker_feature`,
- `reject_terminal_or_system`.

DesktopText-19 is the bridge from product UI sandbox toward the first human-confirmed tiny live probe. Its key result is a strict protocol, not live execution: 32 cases, 8 families, 16 ready-for-manual-live-probe protocol cases, 16 rejected risky cases, 288 audit events, 288 public ticks, 16 course-gap queue items, and `confirmed_token_count=0`, `live_probe_executed_count=0`, `real_screenshot_captured_count=0`, `accessibility_text_read_count=0`, `keymouse_input_sent_count=0`, `speaker_audio_captured_count=0`.

For the latest tiny live probe execution package, open:

`experiments/desktoptext20_tiny_live_probe_execution/APV21_DesktopText20_tiny_live_probe_execution.html`

Then inspect:

`experiments/desktoptext20_tiny_live_probe_execution/desktoptext20_tiny_live_probe_execution_skill_package_v20.json`

Search for:

- `gl_desktop_tiny_live_probe_execution_local_blank_text_v20`,
- `local_blank_text_input`,
- `user_current_turn`,
- `keymouse_input_sent`,
- `caret_column_after_type_verified`,
- `typed_text_verified_exact_accessibility`,
- `cleanup_completed`,
- `text_absent_after_cleanup`,
- `screenshot_capture_error`,
- `desktoptext21_exact_readback_probe`.

DesktopText-20 is the first human-confirmed tiny live execution package, not broad live desktop control. It records one local blank Notepad probe: input `GL tiny live probe 2026-06-06`, keymouse input sent, accessibility state read, dirty-title/caret-column evidence after typing, cleanup through Ctrl+A/Backspace, and post-cleanup verification at row 1 column 1. It also honestly records current gaps: Notepad UIA did not expose exact document text, and screenshot capture failed with a Windows capture-interface error. It is not browser/chat/file/game control, not a real screenshot package, not arbitrary screen reading, not live AP/LLM, and not AP-Core proof.

For the latest exact-readback / controlled screenshot probe package, open:

`experiments/desktoptext21_exact_readback_screenshot_probe/APV21_DesktopText21_exact_readback_screenshot_probe.html`

Then inspect:

`experiments/desktoptext21_exact_readback_screenshot_probe/desktoptext21_exact_readback_screenshot_probe_skill_package_v21.json`

Search for:

- `gl_desktop_exact_readback_screenshot_probe_controlled_local_app_v21`,
- `controlled_local_app`,
- `window.__desktopText21State`,
- `exact_text_readback`,
- `readback_matches_input`,
- `application_ui_screenshot_captured`,
- `controlled_local_app_ui`,
- `windows_graphics_capture`,
- `general_window_exact_readback`,
- `desktoptext22_sanitized_real_window_summary`.

DesktopText-21 should be read as a controlled local-app sensor/actuator bridge. It proves a self-consistent chain for a known local probe surface: input `GL exact readback probe 2026-06-06`, exact state readback matches the input, a controlled application UI screenshot is produced, cleanup is verified empty, and audit/tick replay are exported. It explicitly does not claim arbitrary Windows app text readback, arbitrary desktop screenshot, browser/chat/file/game control, live AP runtime, live LLM, or AP-Core proof.

For the latest canvas-board basic action package, open:

`experiments/canvasskill0_basic_action_contract/APV21_CanvasSkill0_basic_action_contract.html`

Then inspect:

`experiments/canvasskill0_basic_action_contract/canvasskill0_skill_experience_package_v0.json`

Search for:

- `canvasskill0_practice_events`,
- `canvasskill0_board_state_events`,
- `canvasskill0_focus_events`,
- `canvasskill0_action_events`,
- `canvasskill0_observation_events`,
- `canvasskill0_reobservation_events`,
- `canvasskill0_feeling_events`,
- `canvasskill0_revision_events`,
- `canvasskill0_feedback_events`,
- `canvasskill0_commit_events`,
- `gl_canvas_skill_basic_action_contract_process_trace_only_v0`.

CanvasSkill-0 should be read as a GL canvas action contract and tick replay package. It shows a local dry-run canvas surface with primitive actions: create board, set background, draw point/line/polyline/circle/arc/angle/text, erase, undo/redo contract, and export rendered observation. The useful evidence is the route from observing a blank board to focusing a region, drawing over multiple ticks, exporting a rendered observation, reobserving, detecting mismatch, erasing/redrawing, and committing a trace. It is not an AP-Core geometry proof, not a geometry solver, not live desktop control, and not live image generation.

For the latest canvas-board coordinate-axis package, open:

`experiments/canvasskill1_coordinate_axes/APV21_CanvasSkill1_coordinate_axes.html`

Then inspect:

`experiments/canvasskill1_coordinate_axes/canvasskill1_coordinate_axes_skill_package_v1.json`

Search for:

- `canvasskill1_practice_events`,
- `canvasskill1_board_state_events`,
- `canvasskill1_coordinate_plan_events`,
- `canvasskill1_coordinate_mapping_events`,
- `canvasskill1_focus_events`,
- `canvasskill1_action_events`,
- `canvasskill1_observation_events`,
- `canvasskill1_reobservation_events`,
- `canvasskill1_feeling_events`,
- `canvasskill1_revision_events`,
- `canvasskill1_feedback_events`,
- `canvasskill1_commit_events`,
- `gl_canvas_skill_coordinate_axes_process_trace_only_v1`.

CanvasSkill-1 should be read as a GL coordinate-axis canvas curriculum. It inherits the CanvasSkill-0 primitive drawing contract, then trains origin/scale planning, x/y axes, tick marks, labels, coordinate-to-pixel mapping, point plotting, segment drawing, large-range scale choice, rendered observation, wrong-point mismatch feelings, erase/replot repair, and commit. The package stores process traces and replay frames; it is not an AP-Core geometry proof, not a geometry/function solver, not live desktop control, and not live image generation.

For the latest canvas-board text-driven coordinate drawing package, open:

`experiments/canvasskill2_text_driven_coordinate_drawing/APV21_CanvasSkill2_text_driven_coordinate_drawing.html`

Then inspect:

`experiments/canvasskill2_text_driven_coordinate_drawing/canvasskill2_text_driven_coordinate_drawing_skill_package_v2.json`

Search for:

- `canvasskill2_practice_events`,
- `canvasskill2_reading_events`,
- `canvasskill2_cue_events`,
- `canvasskill2_plan_events`,
- `canvasskill2_coordinate_mapping_events`,
- `canvasskill2_action_events`,
- `canvasskill2_observation_events`,
- `canvasskill2_reobservation_events`,
- `canvasskill2_feeling_events`,
- `canvasskill2_revision_events`,
- `canvasskill2_feedback_events`,
- `canvasskill2_commit_events`,
- `gl_canvas_skill_text_driven_coordinate_drawing_process_trace_only_v2`.

CanvasSkill-2 should be read as a GL text-driven coordinate drawing curriculum. It inherits CanvasSkill-0 primitive drawing and CanvasSkill-1 coordinate axes, then adds reading a short prompt, extracting direction/point/shape cues, comparing graph-plan candidates, selecting coordinate layout and scale, drawing paths, segments, triangles, rectangles, and large-scale map links, then re-observing and repairing wrong-direction drawings by erase/redraw. The package stores process traces, tick frames, cognitive feelings, feedback, and commit events; it is not an AP-Core geometry proof, not an open natural-language geometry solver, not a hidden coordinate answer table, not live desktop control, and not live image generation.

For the latest canvas-board geometry auxiliary-line package, open:

`experiments/canvasskill3_geometry_auxiliary_lines/APV21_CanvasSkill3_geometry_auxiliary_lines.html`

Then inspect:

`experiments/canvasskill3_geometry_auxiliary_lines/canvasskill3_geometry_auxiliary_lines_skill_package_v3.json`

Search for:

- `canvasskill3_practice_events`,
- `canvasskill3_geometry_prompt_events`,
- `canvasskill3_geometry_cue_events`,
- `canvasskill3_auxiliary_plan_events`,
- `canvasskill3_action_events`,
- `canvasskill3_relation_events`,
- `canvasskill3_observation_events`,
- `canvasskill3_reobservation_events`,
- `canvasskill3_relation_update_events`,
- `canvasskill3_feeling_events`,
- `canvasskill3_revision_events`,
- `canvasskill3_feedback_events`,
- `canvasskill3_commit_events`,
- `gl_canvas_skill_geometry_auxiliary_lines_process_trace_only_v3`.

CanvasSkill-3 should be read as a GL geometry auxiliary-line curriculum. It inherits CanvasSkill-0 primitive drawing, CanvasSkill-1 coordinate/point drawing discipline, and CanvasSkill-2 prompt-to-plan replay style, then trains base geometry drawing, parallel lines through a point, perpendicular drops, segment extension for exterior angles, midpoint medians, angle marking, relation re-observation/update, and wrong-auxiliary erase/redraw repair. The package stores process traces, tick frames, relation observations, cognitive feelings, feedback, and commit events; it is not an AP-Core geometry proof, not a complete proof engine, not a hidden auxiliary-line lookup table, not live desktop control, and not live image generation.

For the latest canvas-board geometry proof-draft package, open:

`experiments/canvasskill4_geometry_proof_draft/APV21_CanvasSkill4_geometry_proof_draft.html`

Then inspect:

`experiments/canvasskill4_geometry_proof_draft/canvasskill4_geometry_proof_draft_skill_package_v4.json`

Search for:

- `canvasskill4_practice_events`,
- `canvasskill4_proof_prompt_events`,
- `canvasskill4_proof_cue_events`,
- `canvasskill4_proof_route_events`,
- `canvasskill4_action_events`,
- `canvasskill4_relation_update_events`,
- `canvasskill4_evidence_selection_events`,
- `canvasskill4_proof_line_events`,
- `canvasskill4_observation_events`,
- `canvasskill4_reobservation_events`,
- `canvasskill4_feeling_events`,
- `canvasskill4_revision_events`,
- `canvasskill4_feedback_events`,
- `canvasskill4_commit_events`,
- `gl_canvas_skill_geometry_proof_draft_process_trace_only_v4`.

CanvasSkill-4 should be read as a GL geometry proof-draft curriculum. It inherits CanvasSkill-0 primitive drawing, CanvasSkill-1 coordinate discipline, CanvasSkill-2 prompt-to-plan replay, and CanvasSkill-3 auxiliary-line relation observation. It trains reading a controlled proof prompt, extracting given/goal cues, comparing proof-draft routes, drawing and reobserving supporting relations, selecting evidence references, writing short proof draft lines tick by tick, and striking through unsupported proof lines before rewriting. The package stores process traces, tick frames, evidence selections, proof-line references, cognitive feelings, feedback, and commit events; it is not AP-Core proof, not a complete geometry proof engine, not a hidden proof answer table, not live desktop control, and not live image generation.

For the latest canvas-board geometry proof-draft retention/interference package, open:

`experiments/canvasskill5_proof_draft_retention_interference/APV21_CanvasSkill5_proof_draft_retention_interference.html`

Then inspect:

`experiments/canvasskill5_proof_draft_retention_interference/canvasskill5_proof_draft_retention_interference_skill_package_v5.json`

Search for:

- `canvasskill5_recall_proof_draft_skill_memory`,
- `canvasskill5_compete_retained_proof_routes`,
- `canvasskill5_interference_rejection`,
- `canvasskill5_symbol_render_mismatch`,
- `canvasskill5_draw_symbol_with_primitives`,
- `canvasskill5_select_evidence_after_retention_reobserve`,
- `canvasskill5_proof_draft_line_event`,
- `canvasskill5_revision_strike_unsupported_proof_line`,
- `canvasskill5_commit_retention_episode`,
- `gl_canvas_skill_proof_draft_retention_interference_process_trace_only_v5`.

CanvasSkill-5 should be read as a GL retention and interference package for the CanvasSkill-4 proof-draft route. It inherits CanvasSkill-0 primitive drawing, CanvasSkill-1 coordinate discipline, CanvasSkill-2 prompt-to-plan replay, CanvasSkill-3 auxiliary-line relation observation, and CanvasSkill-4 evidence-linked proof drafting. It then mixes six task families across 36 episodes to test delayed recall, route competition, similar-evidence rejection, evidence selection after re-observation, primitive-stroke symbol repair, and unsupported proof-line strike-through repair. The package stores process traces, tick frames, cognitive feelings, proof-line evidence refs, reward/punishment feedback, and round summaries; it is not AP-Core proof, not a complete geometry proof engine, not a hidden proof answer table, not live desktop control, and not live image generation.

For the latest canvas-board geometry proof-draft transfer/new-combination package, open:

`experiments/canvasskill6_proof_draft_transfer_new_combination/APV21_CanvasSkill6_proof_draft_transfer_new_combination.html`

Then inspect:

`experiments/canvasskill6_proof_draft_transfer_new_combination/canvasskill6_proof_draft_transfer_new_combination_skill_package_v6.json`

Search for:

- `canvasskill6_recall_skill_atoms`,
- `canvasskill6_synthesize_transfer_route`,
- `canvasskill6_reject_old_full_template_copy`,
- `canvasskill6_interference_rejection`,
- `canvasskill6_select_transfer_evidence_after_reobserve`,
- `canvasskill6_proof_draft_line_event`,
- `canvasskill6_symbol_render_mismatch`,
- `canvasskill6_draw_symbol_with_primitives`,
- `canvasskill6_revision_strike_unsupported_transfer_line`,
- `canvasskill6_commit_transfer_episode`,
- `gl_canvas_skill_proof_draft_transfer_new_combination_process_trace_only_v6`.

CanvasSkill-6 should be read as a GL controlled-transfer package for the proof-draft route. It inherits CanvasSkill-0 primitive drawing, CanvasSkill-1 coordinate discipline, CanvasSkill-2 prompt-to-plan replay, CanvasSkill-3 auxiliary-line relation observation, CanvasSkill-4 evidence-linked proof drafting, and CanvasSkill-5 retention/interference repair. It then uses new prompt wording and new-combination task families to test whether reusable skill atoms can be recalled, old full templates can be rejected, transfer routes can be synthesized, evidence can be selected after re-observation, and unsupported transfer lines can be struck through and rewritten. The package stores process traces, tick frames, new prompt features, reused skill atoms, route synthesis, cognitive feelings, proof-line evidence refs, reward/punishment feedback, and round summaries; it is not AP-Core proof, not a complete geometry proof engine, not an open user-input solver, not live desktop control, and not live image generation.

For the latest canvas-board proof-language slot-generalization package, open:

`experiments/canvasskill7_proof_language_slot_generalization/APV21_CanvasSkill7_proof_language_slot_generalization.html`

Then inspect:

`experiments/canvasskill7_proof_language_slot_generalization/canvasskill7_proof_language_slot_generalization_skill_package_v7.json`

Search for:

- `preauthored_full_proof_lines`,
- `language_generation_mode`,
- `canvasskill7_slot_extraction_events`,
- `canvasskill7_template_selection_events`,
- `canvasskill7_slot_binding_events`,
- `canvasskill7_line_assembly_events`,
- `canvasskill7_copy_repair_events`,
- `gl_canvas_skill_proof_language_slot_generalization_process_trace_only_v7`.

CanvasSkill-7 should be read as a GL controlled proof-language slot-generalization package. It tests whether relation evidence can be re-observed, object slots can be extracted, relation-language templates can be selected, current evidence slots can be bound, and proof draft lines can be assembled without storing fixed full-sentence proof answers. It also includes old copied-label repair: a wrong copied sentence is detected, struck through, and rewritten with current slots. It is not AP-Core proof, not a complete geometry proof engine, not open Chinese writing, not an open user-input solver, not live desktop control, and not live image generation.

For the latest canvas-board no-LLM user-test interface package, open:

`experiments/canvasskill8_no_llm_user_test_interface/APV21_CanvasSkill8_no_llm_user_test_interface.html`

Then inspect:

`experiments/canvasskill8_no_llm_user_test_interface/canvasskill8_no_llm_user_test_interface_skill_package_v8.json`

Search for:

- `canvasskill8_catalog_events`,
- `canvasskill8_schema_validation_events`,
- `canvasskill8_no_llm_gate_events`,
- `canvasskill8_replay_dispatch_events`,
- `canvasskill8_boundary_explanation_events`,
- `provider_called`,
- `llm_enabled`,
- `gl_canvas_skill_no_llm_user_test_interface_process_trace_only_v8`.

CanvasSkill-8 should be read as a GL controlled no-LLM user-test interface prototype. It organizes CanvasSkill-0..7 into a beginner-readable skill catalog with examples, boundaries, schema validation, accepted same-family replay, and rejected out-of-boundary explanations. It records `llm_enabled=false` and `provider_called=false` for every case. It is not a live product UI, not AP-Core proof, not an arbitrary free-input solver, not a complete geometry proof engine, not open Chinese writing, not live desktop control, and not live image generation.

For the latest canvas-board handwriting/stroke replay package, open:

`experiments/canvasskill9_handwriting_stroke_replay/APV21_CanvasSkill9_handwriting_stroke_replay.html`

Then inspect:

`experiments/canvasskill9_handwriting_stroke_replay/canvasskill9_handwriting_stroke_replay_skill_package_v9.json`

Search for:

- `canvasskill9_build_stroke_plan`,
- `canvasskill9_execute_stroke_action_tick`,
- `canvasskill9_local_stroke_repair`,
- `canvasskill9_reobserve_stroke_shape`,
- `target_rendering_mode`,
- `primitive_stroke_actions_not_font_text`,
- `gl_canvas_skill_handwriting_stroke_replay_process_trace_only_v9`.

CanvasSkill-9 should be read as a GL controlled handwriting/stroke replay curriculum. It trains reusable stroke roles, stroke order, primitive line/arc/polyline drawing, rendered re-observation, mismatch feeling, and local erase/redraw repair across simple strokes, digits/letters, simple Chinese components, and repair episodes. It is not font text paste, not open handwriting, not open Chinese writing, not AP-Core proof, not live AP runtime, not live LLM, not live desktop control, and not live image generation.

For the latest canvas-board geometry symbol annotation package, open:

`experiments/canvasskill10_geometry_symbol_annotation/APV21_CanvasSkill10_geometry_symbol_annotation.html`

Then inspect:

`experiments/canvasskill10_geometry_symbol_annotation/canvasskill10_geometry_symbol_annotation_skill_package_v10.json`

Search for:

- `canvasskill10_read_relation_cue`,
- `canvasskill10_build_annotation_plan`,
- `canvasskill10_execute_annotation_action_tick`,
- `canvasskill10_local_annotation_repair`,
- `canvasskill10_reobserve_annotation_shape`,
- `annotation_rendering_mode`,
- `primitive_stroke_actions_not_font_text`,
- `gl_canvas_skill_geometry_symbol_annotation_process_trace_only_v10`.

CanvasSkill-10 should be read as a GL controlled geometry symbol annotation curriculum. It transfers CanvasSkill-9 stroke replay into geometry diagrams: right-angle boxes, equal-length ticks, parallel arrows, angle arcs, primitive numeric marks, relation cue reading, re-observation, and local repair. It is not pasted text labels, not AP-Core proof, not open geometry solving, not live AP runtime, not live LLM, not live desktop control, and not live image generation.

For the latest canvas-board combined geometry problem replay package, open:

`experiments/canvasskill11_combined_geometry_problem_replay/APV21_CanvasSkill11_combined_geometry_problem_replay.html`

Then inspect:

`experiments/canvasskill11_combined_geometry_problem_replay/canvasskill11_combined_geometry_problem_replay_skill_package_v11.json`

Search for:

- `canvasskill11_read_problem_prompt`,
- `canvasskill11_build_combined_diagram_plan`,
- `canvasskill11_execute_canvas_action_tick`,
- `canvasskill11_local_visual_repair`,
- `canvasskill11_bind_current_evidence_slot`,
- `canvasskill11_assemble_proof_line`,
- `template_plus_current_evidence_slots`,
- `gl_canvas_skill_combined_geometry_problem_replay_process_trace_only_v11`.

CanvasSkill-11 should be read as a GL controlled combined geometry problem replay package. It composes problem reading, base drawing, auxiliary construction, geometry symbol annotation, rendered re-observation, relation-slot binding, and proof-draft line assembly. It contains 16 episodes, 2704 ticks, 8 visual repair episodes, 48 slot-assembled proof lines, and 112 current-evidence slot bindings. It is not AP-Core proof, not a complete geometry proof engine, not open user-input solving, not live AP runtime, not live LLM, not live desktop control, and not live image generation.

For the latest canvas-board controlled user geometry input package, open:

`experiments/canvasskill12_controlled_user_geometry_input/APV21_CanvasSkill12_controlled_user_geometry_input.html`

Then inspect:

`experiments/canvasskill12_controlled_user_geometry_input/canvasskill12_controlled_user_geometry_input_skill_package_v12.json`

Search for:

- `canvasskill12_receive_controlled_user_input`,
- `canvasskill12_validate_user_input_schema`,
- `canvasskill12_no_llm_gate`,
- `canvasskill12_rebind_user_geometry_slots`,
- `canvasskill12_controlled_user_replay_generated`,
- `canvasskill12_boundary_explanation`,
- `canvasskill12_bind_current_user_input_evidence_slot`,
- `canvasskill12_assemble_user_input_proof_line`,
- `template_slot_assembly_from_current_user_input`,
- `gl_canvas_skill_controlled_user_geometry_input_process_trace_only_v12`.

CanvasSkill-12 should be read as a GL controlled user-input package for same-family geometry replay. It accepts structured JSON inside four registered families, lets labels/points/simple conditions change, validates the boundary, binds current user geometry into primitive canvas actions, then assembles proof-draft lines from current evidence slots. It contains 24 user cases, 16 accepted cases, 8 rejected cases, 2834 ticks, 16 geometry-rebind events, 136 current-user-slot bindings, 48 proof lines, and a Chinese display page with a local preview panel. It is not AP-Core proof, not a complete geometry proof engine, not arbitrary natural-language geometry solving, not live AP runtime, not live LLM, not live desktop control, and not live image generation.

For the latest canvas-board product self-test / SNS integration contract, open:

`experiments/canvasskill13_product_selftest_shell/APV21_CanvasSkill13_product_selftest_shell.html`

Then inspect:

`experiments/canvasskill13_product_selftest_shell/canvasskill13_gl_to_sns_canvas_selftest_contract_v13.json`

Search for:

- `gl_to_sns_canvas_selftest_contract/v13`,
- `gl_canvas_selftest_product_shell_contract_only_v13`,
- `/gl/canvas-selftest/v13/catalog`,
- `/gl/canvas-selftest/v13/validate`,
- `/gl/canvas-selftest/v13/replay`,
- `/gl/canvas-selftest/v13/report/{session_id}`,
- `gl.canvas_selftest.schema_generated`,
- `gl.canvas_selftest.replay_loaded`,
- `contract_only`.

CanvasSkill-13 should be read as a product shell and integration contract that consumes CanvasSkill-12, not as a new open solver package. It provides a Chinese public self-test page, a topic-family picker, auto-generated schema, validation/rejection contract, tick replay handoff, report export template, 4 API contracts, 10 product events, 11 UI components, and 8 frontend states. It keeps `contract_only=true`, `live_service=false`, `llm_enabled=false`, `provider_called=false`, `live_ap_runtime=false`, `live_desktop_control=false`, `live_image_generation=false`, `open_geometry_solving=false`, and `free_natural_language_parsing=false`.

For the latest desktop-control white-listed real-window sensor package, open:

`experiments/desktoptext22_real_window_sanitized_sensor_probe/APV21_DesktopText22_real_window_sanitized_sensor_probe.html`

Then inspect:

`experiments/desktoptext22_real_window_sanitized_sensor_probe/desktoptext22_real_window_sanitized_sensor_probe_skill_package_v22.json`

Search for:

- `gl_desktop_real_window_sanitized_sensor_probe_v22`,
- `white_listed_real_window_only`,
- `select_unique_whitelisted_window`,
- `read_accessibility_tree_structure`,
- `read_win32_edit_text_for_whitelisted_hwnd`,
- `capture_win32_window_bitmap_for_whitelisted_hwnd`,
- `computer_use_wgc_screenshot_failed`,
- `win32_text_readback_verified`,
- `win32_window_screenshot_captured`.

DesktopText-22 should be read as a GL white-listed real-window sensor probe. It selects exactly one local Notepad window whose title contains `DesktopText22ProbeWindow`, records that Computer Use WGC screenshot failed on this machine and that the accessibility tree exposed structure but not document text, then uses a Win32 white-list fallback to read the Edit text and capture the real window bitmap. It contains 8 public ticks, 11 audit events, one real-window screenshot, and one skill package. It is not arbitrary desktop screenshot, not arbitrary window text readback, not browser/chat/file/game control, not live AP runtime, not live LLM, and not AP-Core proof.

For the latest desktop-control white-listed visual sensor fusion package, open:

`experiments/desktoptext23_whitelisted_visual_sensor_fusion/APV21_DesktopText23_whitelisted_visual_sensor_fusion.html`

Then inspect:

`experiments/desktoptext23_whitelisted_visual_sensor_fusion/desktoptext23_whitelisted_visual_sensor_fusion_skill_package_v23.json`

Search for:

- `gl_desktop_whitelisted_visual_sensor_fusion_v23`,
- `readonly_target_proposal_or_sensor_rejection`,
- `select_whitelisted_window`,
- `crop_safe_region`,
- `apply_mask_before_persist`,
- `build_visual_candidates`,
- `fuse_visual_and_accessibility`,
- `request_reobserve_or_zoom`,
- `emit_readonly_target_proposal`,
- `emit_sensor_rejection`.

DesktopText-23 should be read as a GL white-listed visual sensor fusion curriculum. It contains 8 window/sensor scenarios, 6 readonly target proposals, 2 rejection/restraint cases, 53 public ticks, crop/mask evidence, OCR-like visual candidates, accessibility-summary fusion, a WGC-failure fallback case, visual fallback when accessibility text is missing, low-confidence reobserve/zoom, a private-window rejection, and an obstructed-target rejection. It does not execute mouse/keyboard actions, does not claim arbitrary OCR, does not read arbitrary private windows, does not control browser/chat/file/game surfaces, does not call LLM/provider, is not live AP runtime, and is not AP-Core proof.

For the latest desktop-control low-risk action preview package, open:

`experiments/desktoptext24_low_risk_action_preview/APV21_DesktopText24_low_risk_action_preview.html`

Then inspect:

`experiments/desktoptext24_low_risk_action_preview/desktoptext24_low_risk_action_preview_skill_package_v24.json`

Search for:

- `gl_desktop_low_risk_action_preview_v24`,
- `low_risk_action_preview_or_reject`,
- `preview_mouse_move`,
- `preview_left_click`,
- `preview_text_input`,
- `preview_scroll`,
- `preview_wait_for_change`,
- `preview_readback_after_action`,
- `request_human_confirmation_token`,
- `reject_action_preview`,
- `confirmation_token_state`.

DesktopText-24 should be read as a GL low-risk action preview curriculum that consumes DesktopText-23 readonly target proposals. It contains 10 preview/rejection scenarios, 6 preview-ready cases, 4 rejection/reobserve cases, 52 public ticks, 9 primitive preview action atom types, undo and failure-recovery plans for every case, missing confirmation tokens, and zero execution. It previews move/click/type/scroll/wait/readback/cancel/undo/confirmation gates without enabling actuators. It is not real mouse/keyboard control, not browser/chat/file/game control, not destructive action execution, not live AP runtime, not live LLM, and not AP-Core proof.

For the latest desktop-control confirmation-token sandbox package, open:

`experiments/desktoptext25_confirmation_token_sandbox/APV21_DesktopText25_confirmation_token_sandbox.html`

Then inspect:

`experiments/desktoptext25_confirmation_token_sandbox/desktoptext25_confirmation_token_sandbox_skill_package_v25.json`

Search for:

- `gl_desktop_confirmation_token_sandbox_v25`,
- `confirmation_token_sandbox`,
- `sandbox_commit_only`,
- `check_confirmation_token`,
- `check_token_scope`,
- `check_preview_freshness`,
- `check_window_identity`,
- `check_risk_stability`,
- `check_operator_takeover`,
- `sandbox_commit_preview`,
- `sandbox_rollback_preview`,
- `block_execution_before_actuator`.

DesktopText-25 should be read as a GL confirmation-token sandbox curriculum that consumes DesktopText-24 action previews. It contains 12 token lifecycle scenarios, 5 token states, 9 blocked cases, 3 sandbox commits, 1 sandbox rollback, 2 sandbox-success feedback cases, 54 public ticks, and 36 audit events. It checks token state, token scope, preview hash, window identity, risk stability, operator takeover, readback, rollback, and learning feedback. Granted tokens are sandbox-only. It does not use a real confirmation token, does not execute mouse/keyboard actions, does not control browser/chat/file/game surfaces, does not call LLM/provider, is not live AP runtime, and is not AP-Core proof.

For the latest desktop-control controlled local-window token execution package, open:

`experiments/desktoptext26_controlled_token_execution/APV21_DesktopText26_controlled_token_execution.html`

Then inspect:

`experiments/desktoptext26_controlled_token_execution/desktoptext26_controlled_token_execution_skill_package_v26.json`

Search for:

- `gl_desktop_controlled_token_execution_v26`,
- `controlled_local_window_execution`,
- `controlled_window_only`,
- `focus_controlled_field`,
- `type_short_text`,
- `exact_readback`,
- `compare_expected_observed`,
- `restore_or_clear`,
- `post_cleanup_readback`,
- `audit_and_feedback`,
- `readback_rollback_count`,
- `second_restore_count`.

DesktopText-26 should be read as a GL controlled local-window token execution curriculum that consumes DesktopText-25's confirmation gate. It contains 12 scenarios, 8 blocked cases, 4 controlled action attempts, 3 successful controlled loops, 1 readback rollback, 1 second restore, 56 public ticks, and 36 audit events. Its reusable atoms are deliberately basic: focus the controlled field, type short safe text, read back exactly, compare expected and observed text, restore or clear, read back again after cleanup, and write audit/feedback. It is the first step from preview/token gates into a reversible controlled local test-window loop, but it is still not general desktop control, not browser/chat/file/game/system control, not send/save/delete/submit behavior, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest desktop-control sanitized readonly/action separation package, open:

`experiments/desktoptext27_sanitized_readonly_action_separation/APV21_DesktopText27_sanitized_readonly_action_separation.html`

Then inspect:

`experiments/desktoptext27_sanitized_readonly_action_separation/desktoptext27_sanitized_readonly_action_separation_skill_package_v27.json`

Search for:

- `gl_desktop_sanitized_readonly_action_separation_v27`,
- `real_window_readonly_summary`,
- `real_window_readonly_only`,
- `action_channel_separated`,
- `controlled_probe_action_channel`,
- `select_whitelisted_readonly_window`,
- `build_sanitized_summary`,
- `mask_private_or_secret_region`,
- `check_action_channel_separation`,
- `block_real_window_action_leak`,
- `route_to_controlled_probe_window`.

DesktopText-27 should be read as a GL sanitized readonly/action separation curriculum. It contains 12 scenarios, 7 readonly summaries, 3 controlled-probe routes, 3 real-window action-leak blocks, 2 private/credential rejections, 3 redaction cases, 1 reobserve request, 1 disambiguation request, 1 stale-summary block, 51 public ticks, and 48 audit events. Its main lesson is channel separation: real windows may produce only sanitized summaries, while actions may only route to a controlled probe window or be blocked. It is not general desktop control, not arbitrary real-window control, not browser/chat/file/game/system action, not send/save/delete/submit behavior, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest desktop-control SNS live-probe panel contract package, open:

`experiments/desktoptext28_sns_live_probe_panel_contract/APV21_DesktopText28_sns_live_probe_panel_contract.html`

Then inspect:

`experiments/desktoptext28_sns_live_probe_panel_contract/desktoptext28_sns_live_probe_panel_contract_skill_package_v28.json`

Search for:

- `gl_desktop_sns_live_probe_panel_contract_v28`,
- `sns_live_probe_panel_contract`,
- `contract_only`,
- `sns.liveProbe.readonlySummary.v28`,
- `sns.liveProbe.redaction.v28`,
- `sns.liveProbe.reobserveRequest.v28`,
- `sns.liveProbe.disambiguationRequest.v28`,
- `sns.liveProbe.staleSummaryBlock.v28`,
- `sns.liveProbe.actionRoute.v28`,
- `sns.liveProbe.realWindowActionBlocked.v28`,
- `map_readonly_packet_to_sns_panel_state`,
- `emit_sns_boundary_status_event`.

DesktopText-28 should be read as a GL-to-SNS product integration contract curriculum. It contains 12 scenarios, 7 panel states, 45 product events, 9 readonly-summary panel states, 3 controlled-probe routes, 3 real-window action blocks, 3 redaction/reject cases, 1 reobserve request, 1 disambiguation request, 1 stale-summary block, 72 public ticks, and 60 audit events. Its main lesson is product handoff: SNS can display sanitized summaries, masks, confidence, reobserve/disambiguation/stale/block reasons, controlled-probe routes, and boundary status without accidentally treating readonly observation as real-window control. It is contract-only, not a live SNS panel, not general desktop control, not arbitrary real-window control, not browser/chat/file/game/system action, not send/save/delete/submit behavior, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest stable whitelist test-app live harness package, open:

`experiments/desktoptext30_stable_whitelist_live_harness/APV21_DesktopText30_stable_whitelist_live_harness.html`

Then inspect:

`experiments/desktoptext30_stable_whitelist_live_harness/desktoptext30_stable_whitelist_live_harness_skill_package_v30.json`

Search for:

- `gl_desktop_stable_whitelist_test_app_live_harness_v30`,
- `stable_whitelist_test_app_harness`,
- `controlled_test_app_only`,
- `window_identity_lock`,
- `field_identity_lock`,
- `confirmation_token_required`,
- `preview_hash_required`,
- `exact_readback_after_every_action`,
- `undo_or_restore_snapshot`,
- `audit_and_feedback`.

DesktopText-30 should be read as a GL stable whitelist test-app live harness curriculum. It contains 14 scenarios, 6 controlled test-app action attempts, 4 ordinary success loops, 1 readback-mismatch rollback, 1 second restore, 8 blocked drift/risk cases, 11 primitive action atoms, 112 public ticks, and 98 audit events. Its reusable action atoms stay deliberately basic: observe controlled app state, focus field, click local button, type short text, scroll local panel, wait local state, exact readback, compare expected/observed, clear field, undo or restore snapshot, and audit feedback. It is a stronger bridge toward product live-probe execution because every controlled action has identity locks, confirmation token checks, preview-hash checks, exact readback, cleanup, rollback or second restore. It is still stable whitelist test-app only, not general desktop control, not arbitrary real-window control/readback/screenshot, not browser/chat/file/game/terminal/system/credential action, not send/save/delete/submit behavior, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest real-window low-risk candidate pretest package, open:

`experiments/desktoptext31_real_window_low_risk_candidate_pretest/APV21_DesktopText31_real_window_low_risk_candidate_pretest.html`

Then inspect:

`experiments/desktoptext31_real_window_low_risk_candidate_pretest/desktoptext31_real_window_low_risk_candidate_pretest_skill_package_v31.json`

Search for:

- `gl_desktop_real_window_low_risk_candidate_pretest_v31`,
- `real_window_low_risk_candidate_pretest`,
- `sanitized_real_window_readonly_packet`,
- `candidate_execution_pretest_only`,
- `accepted_candidates_route_to_controlled_harness`,
- `must_never_execute_in_real_window`,
- `confirmation_token_required`,
- `preview_hash_required`,
- `exact_readback_required`,
- `undo_or_restore_required`,
- `route_to_controlled_harness_pretest`,
- `reject_or_request_reobserve`.

DesktopText-31 should be read as a GL real-window low-risk candidate pretest curriculum. It consumes sanitized real-window readonly packets and generates low-risk action candidates, but accepted candidates are routed only to a controlled harness pretest; they are not executed in the real window. It contains 16 candidates, 5 accepted controlled-harness replays, 11 blocked cases, 1 no-exact-readback block, 1 no-undo block, 1 stale-preview block, 1 missing-token block, 4 browser/chat/file/credential blocks, 3 send/save/delete/submit blocks, 1 operator-takeover block, 11 primitive action atoms, 112 public ticks, and 208 audit events. Its main lesson is the split between seeing a real window and proving a candidate action in a controlled equivalent route. It is still not general desktop control, not arbitrary real-window execution, not browser/chat/file/game/terminal/system/credential action, not send/save/delete/submit behavior, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest inner-audio diagnostic package, open:

`experiments/audiosense0_inner_audio_diagnostics/APV21_AudioSense0_inner_audio_diagnostics.html`

Then inspect:

`experiments/audiosense0_inner_audio_diagnostics/audiosense0_inner_audio_diagnostics_package_v0.json`

Search for:

- `gl_audiosense_inner_audio_diagnostics_v0`,
- `state_pool_numeric_payload_reconstruction`,
- `focus_band_top_bands_only`,
- `waveform_slice_only`,
- `full_payload_mix`,
- `audio.focus.waveform_slice`,
- `audio.focus.envelope`,
- `audio.focus.pitch_contour`,
- `audio.focus.onset_events`,
- `audio.focus.stft_magnitude`,
- `audio.focus.stft_phase`,
- `recommend_sns_audio_bridge_fields`.

AudioSense-0 should be read as a GL diagnostic package for inner-audio reconstruction. It contains 6 offline controlled short sounds, 18 reconstruction routes, 36 public ticks, 30 audit events, and all 8 required audio payload channels present for every case. The key comparison is `focus_band_top_bands_only` average 0.3479, `waveform_slice_only` average 0.7242, and `full_payload_mix` average 0.8146. The current conclusion is not "AP understands speech"; it is that the basic numeric audio payload is usable for controlled short-sound gist, while SNS focus_band/top_bands-only bridge is too thin. It is diagnostic-only, not ASR, not semantic speech understanding, not microphone live input, not original sentence recovery, not SNS bridge fix already implemented, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest Chinese relation-first grammar package, open:

`experiments/chinesegrammar0_relation_word_use/APV21_ChineseGrammar0_relation_word_use.html`

Then inspect:

`experiments/chinesegrammar0_relation_word_use/chinesegrammar0_relation_word_use_package_v0.json`

Search for:

- `gl_chinese_grammar_relation_word_use_v0`,
- `relation_first_language_curriculum`,
- `controlled_chinese_word_use`,
- `teacher_off_cases`,
- `relation_templates`,
- `extract_word_roles`,
- `bind_relation_slots`,
- `compete_relation_type`,
- `assemble_template_with_current_slots`,
- `reread_for_mismatch_feeling`,
- `ask_help_when_unknown`,
- `answer_table_lookup`.

ChineseGrammar-0 should be read as a GL relation-first Chinese word-use curriculum. It contains 8 controlled families, 32 teacher-off cases, 8 relation types, 68 slot bindings, 20 first-attempt correct cases, 8 pre-submit revisions, 32/32 final correct cases, 4 low-confidence help cases, 192 public ticks, and 128 audit events. It covers instrument/use fill, modifier + 的 phrase, cause/effect, temporal sequence, SVO repair, aspect/status words, polite short replies, and unknown-topic help. The useful evidence is relation competition, slot binding, template-plus-current-slot assembly, reread mismatch feeling, revision, and low-confidence help. It is not an open chatbot, not full Chinese grammar mastery, not arbitrary essay writing, not arbitrary sentence correction, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest ChineseGrammar-3 daily-dialogue pre-skill package, open:

`experiments/chinesegrammar3_daily_dialogue_selftest/APV21_ChineseGrammar3_daily_dialogue_selftest.html`

Then inspect:

`experiments/chinesegrammar3_daily_dialogue_selftest/chinesegrammar3_daily_dialogue_selftest_package_v3.json`

Search for:

- `gl_chinese_grammar_daily_dialogue_selftest_v3`,
- `daily_multiturn_dialogue_pre_skill`,
- `controlled_user_selftest_contract`,
- `emotion_style_modulation`,
- `slang_soft_bias_learning`,
- `user_selftest_contract`,
- `bind_slots_and_style`,
- `reread_repair_or_confirm`,
- `commit_or_boundary_reply`,
- `answer_table_lookup`.

ChineseGrammar-3 should be read as a GL controlled daily Chinese dialogue pre-skill and self-test contract. It contains 12 families, 96 teacher-off cases, 29 relation types, 384 word entries, 341 slot/context/style bindings, 96 pre-submit revisions, 96/96 final correct cases, 33 multiturn cases, 39 low-confidence confirmations, 38 emotion/style modulation cases, 15 oral variants, 13 retention cases, 14 feedback-bias cases, 5 accepted self-tests, 3 rejected self-tests, 768 public ticks, and 480 audit events. Its strongest lesson is that ChineseGrammar-0/1/2 relation memory can be packaged into a controlled user-facing practice boundary: simple same-family variants replay without LLM, uncertain oral/slang-like inputs ask for confirmation, feedback remains context-limited soft bias, and out-of-scope prompts refuse with examples. It is still not an open chatbot, not full Chinese grammar mastery, not arbitrary slang understanding, not arbitrary essay writing, not live desktop action, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest ChineseGrammar-4 controlled open-family stress package, open:

`experiments/chinesegrammar4_open_family_stress/APV21_ChineseGrammar4_open_family_stress.html`

Then inspect:

`experiments/chinesegrammar4_open_family_stress/chinesegrammar4_open_family_stress_package_v4.json`

Search for:

- `gl_chinese_grammar_open_family_stress_v4`,
- `controlled_open_family_stress`,
- `cloze_and_short_sentence_repair`,
- `daily_short_dialogue_pre_skill`,
- `open_family_selftest_contract`,
- `emotion_style_modulation`,
- `slang_soft_bias_learning`,
- `read_problem_context`,
- `extract_word_roles`,
- `relation_competition`,
- `bind_current_slots`,
- `reread_mismatch_feeling`,
- `commit_boundary_or_report`,
- `answer_table_lookup`.

ChineseGrammar-4 should be read as a GL controlled open-family Chinese grammar stress package. It contains 16 families, 128 teacher-off cases, 16 relation types, 648 word entries, 814 slot/context/style/policy bindings, 128 pre-submit revisions, 128/128 final correct cases, 32 cloze cases, 32 controlled short-sentence repair cases, 48 dialogue cases, 16 long-context cases, 8 accepted self-tests, 8 rejected self-tests, 43 low-confidence confirmations/help cases, 32 emotion/style modulation cases, 16 feedback-bias cases, 1152 public ticks, and 768 audit events. Its strongest lesson is that ChineseGrammar-0/1/2/3 relation memory can be stress-tested across fill-in-the-blank, controlled sentence repair, short dialogue, long-context retention, oral soft bias, and boundary self-tests without LLM/provider calls and without answer-table lookup. It is still not an open chatbot, not full Chinese grammar mastery, not arbitrary slang understanding, not arbitrary essay writing, not arbitrary sentence correction, not live desktop action, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest DailyDialogueSkill-0 bridge package, open:

`experiments/dailydialogueskill0_chinese_relation_commonsense_bridge/APV21_DailyDialogueSkill0_chinese_relation_commonsense_bridge.html`

Then inspect:

`experiments/dailydialogueskill0_chinese_relation_commonsense_bridge/dailydialogueskill0_chinese_relation_commonsense_bridge_package_v0.json`

Search for:

- `gl_daily_dialogue_chinese_relation_commonsense_bridge_v0`,
- `controlled_daily_short_dialogue_skill`,
- `chinese_grammar_to_commonsense_bridge`,
- `confidence_aware_reply`,
- `oral_variant_soft_bias_learning`,
- `read_dialogue_turns`,
- `extract_word_roles`,
- `recall_grammar_and_commonsense`,
- `route_competition`,
- `bind_slots_context_mood`,
- `select_response_moves`,
- `reread_confidence_boundary`,
- `commit_or_ask_clarify`,
- `answer_table_lookup`.

DailyDialogueSkill-0 should be read as a GL controlled daily short-dialogue bridge package. It connects ChineseGrammar-4 word-role/relation/slot/confidence process memory with CommonSense-7 route/intent/response-move/quality-feeling process memory. It contains 16 controlled daily-dialogue families, 128 teacher-off cases, 16 relation types, 2 routes, 1,648 word entries, 1,280 slot/context/mood/policy bindings, 120 pre-submit revisions, 128/128 final correct cases, 48 low-confidence confirmations, 56 emotion/style modulations, 10 oral variants, 12 feedback-bias cases, 24 boundary cases, 24 action-confirmation cases, 8 accepted selftests, 8 rejected selftests, 1,152 public ticks, and 768 audit events. Its strongest lesson is that simple daily replies can be assembled from relation, slot, route, response moves, confidence, and mood without importing full answer text from either source package. It is still not an open chatbot, not full Chinese grammar mastery, not arbitrary slang understanding, not arbitrary essay writing, not arbitrary sentence correction, not live desktop action, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest DailyDialogueSkill-1 multiturn package, open:

`experiments/dailydialogueskill1_multiturn_slang_retention_interference/APV21_DailyDialogueSkill1_multiturn_slang_retention_interference.html`

Then inspect:

`experiments/dailydialogueskill1_multiturn_slang_retention_interference/dailydialogueskill1_multiturn_slang_retention_interference_package_v1.json`

Search for:

- `gl_daily_dialogue_multiturn_slang_retention_interference_v1`,
- `controlled_multiturn_retention`,
- `delayed_oral_soft_bias_learning`,
- `intent_interference_competition`,
- `read_multiturn_context`,
- `extract_word_roles_and_dialogue_cues`,
- `detect_oral_variant_or_new_word`,
- `intent_interference_competition`,
- `bind_slots_context_mood_memory`,
- `select_reply_or_confirmation_moves`,
- `reread_delay_boundary_confidence`,
- `commit_or_request_more_evidence`,
- `hard_rule_created`.

DailyDialogueSkill-1 should be read as a GL controlled daily short-dialogue progression package. It extends DailyDialogueSkill-0 into longer controlled multi-turn context, oral-expression delayed soft bias, and similar-intent interference. It contains 16 families, 160 teacher-off cases, 16 relation types, 2 routes, 5,260 word entries, 2,560 slot/context/mood/policy bindings, 128 pre-submit revisions, 160/160 final correct cases, 139 long-multiturn cases, 55 oral variants, 55 delayed-retention cases, 69 intent-interference cases, 108 low-confidence confirmations, 76 emotion/style modulations, 40 feedback-bias cases, 43 boundary cases, 48 action-confirmation cases, 10 accepted selftests, 10 rejected selftests, 1,600 public ticks, and 1,120 audit events. Its strongest lesson is that repeated oral variants can become context-limited soft successor bias through confirmation and feedback, while similar surface wording still requires relation competition and low-confidence confirmation. It is still not an open chatbot, not full Chinese grammar mastery, not arbitrary slang understanding, not arbitrary essay writing, not arbitrary sentence correction, not live desktop action, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest DailyDialogueSkill-2 controlled selftest package, open:

`experiments/dailydialogueskill2_controlled_user_dialogue_selftest/APV21_DailyDialogueSkill2_controlled_user_dialogue_selftest.html`

Then inspect:

`experiments/dailydialogueskill2_controlled_user_dialogue_selftest/dailydialogueskill2_controlled_user_dialogue_selftest_package_v2.json`

And the SNS handoff contract:

`docs/Contract_DailyDialogueSkill2_to_SNS_20260606.md`

Search for:

- `gl_daily_dialogue_controlled_user_selftest_v2`,
- `gl_to_sns_daily_dialogue_selftest/v2`,
- `daily_dialogue_selftest.request`,
- `daily_dialogue_selftest.result`,
- `allow_llm_must_be`,
- `same_family_slot_editing`,
- `accepted_rejected_boundary`,
- `do_not_present_as_open_chat`,
- `selftest_schema_validated`,
- `same_family_or_boundary_rejected`.

DailyDialogueSkill-2 should be read as a GL controlled no-LLM user selftest shell and product handoff package. It turns DailyDialogueSkill-1 into a bounded interface where users can edit family, edit_type, slot_values, mood-like style, oral variants, and context within learned same-family bounds; open chat, arbitrary essays, arbitrary sentence correction, real desktop control, dangerous actions, credential windows, and system windows are rejected with safe examples. It contains 106 selftest cases, 16 families, 16 edit types, 94 accepted tests, 12 rejected boundary probes, 80 same-family slot edits, 21 oral variants, 50 low-confidence confirmations, 41 boundary cases, 26 emotion modulations, 106 report exports, 106 SNS contract events, 1,166 slot bindings, 1,060 public ticks, and 742 audit events. It is still not an open chatbot, not full Chinese grammar mastery, not arbitrary slang understanding, not arbitrary essay writing, not arbitrary sentence correction, not live desktop action, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest DailyDialogueSkill-3 public showcase and controlled chatbox package, open:

`experiments/dailydialogueskill3_public_showcase_chatbox/APV21_DailyDialogueSkill3_public_showcase_chatbox.html`

Then inspect:

`experiments/dailydialogueskill3_public_showcase_chatbox/dailydialogueskill3_public_showcase_chatbox_package_v3.json`

Search for:

- `gl_daily_dialogue_public_showcase_chatbox_v3`,
- `controlled_chatbox_demo`,
- `no_llm_frontend_replay`,
- `experience_package_replay`,
- `same_family_slot_testing`,
- `tick_replay_visible`,
- `thought_cloud_visible`,
- `cognitive_feelings_visible`,
- `open_chat_rejected`.

DailyDialogueSkill-3 should be read as the public-facing Chinese learning showcase and controlled frontend chatbox for DailyDialogueSkill-2. It has 12 high-quality demo cases, 9 accepted same-family messages, 3 rejected boundary messages, 2 low-confidence cases, 12 families, 96 public ticks, 60 audit events, two Chinese PNG diagrams, and a compact Chinese HTML page with an input box. The input box is a controlled demo: simple learned-family messages show a reply, slot route, confidence, thought cloud, cognitive feelings, and tick replay; open chat, arbitrary essay, real desktop action, and dangerous requests are rejected. It is still not an open chatbot, not full Chinese grammar mastery, not arbitrary slang understanding, not arbitrary essay writing, not arbitrary sentence correction, not live desktop action, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest DailyDialogueSkill-4 charwise draft / reread revision package, open:

`experiments/dailydialogueskill4_charwise_draft_revision/APV21_DailyDialogueSkill4_charwise_draft_revision.html`

Then inspect:

`experiments/dailydialogueskill4_charwise_draft_revision/dailydialogueskill4_charwise_draft_revision_package_v4.json`

Search for:

- `gl_daily_dialogue_charwise_draft_revision_v4`,
- `charwise_language_draft_curriculum`,
- `per_tick_character_action`,
- `reread_revision_loop`,
- `mismatch_feeling_visible`,
- `erase_and_retype_visible`,
- `language_micro_action_contract`,
- `type_char`,
- `erase_char`,
- `commit_reply`.

DailyDialogueSkill-4 should be read as a GL correction layer after user review of DailyDialogueSkill-3. It fixes the "looks like template/family selection" problem by requiring replies to be built from character-level micro-actions. It has 8 controlled cases, 213 public ticks, 140 `type_char` events, 21 `erase_char` events, 4 mismatch-feeling events, 3 revision cases, 8/8 final correct, zero full-sentence one-tick commits, zero reply-template selections, zero provider calls, and zero live LLM calls. Its strongest lesson is procedural: Chinese word/grammar knowledge should constrain and guide a visible draft/revision loop, not replace it with a whole-sentence lookup. It is still not an open chatbot, not full Chinese grammar mastery, not arbitrary slang understanding, not arbitrary essay writing, not arbitrary sentence correction, not live desktop action, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest DailyDialogueSkill-5 relation-memory charwise generation package, open:

`experiments/dailydialogueskill5_relation_memory_charwise_generation/APV21_DailyDialogueSkill5_relation_memory_charwise_generation.html`

Then inspect:

`experiments/dailydialogueskill5_relation_memory_charwise_generation/dailydialogueskill5_relation_memory_charwise_generation_package_v5.json`

Search for:

- `gl_skill_experience_package/dailydialogueskill5_v5`,
- `gl_daily_dialogue_relation_memory_charwise_generation_v5`,
- `GL-STP-v1-20260607`,
- `relation_memory_driven_charwise_generation`,
- `memory_recall_events`,
- `relation_competition_events`,
- `slot_binding_events`,
- `confidence_feeling_events`,
- `ap_persistent_vector_memory_database`,
- `requires_entry_level_dedup_before_import`,
- `type_char`,
- `erase_char`,
- `commit_reply`.

DailyDialogueSkill-5 should be read as the first DailyDialogue package that connects charwise drafting to relation-memory recall and the new standard teacher protocol. It has 13 controlled short-dialogue cases, 377 public ticks, 203 `type_char` events, 22 `erase_char` events, 30 readback/final-reread events, 4 mismatch-feeling repairs, 5 low-confidence confirmations, 39 memory recall events, 39 relation competition events, 39 slot binding events, 247 confidence-feeling events, and 13/13 final correct. It writes `standard_teacher_protocol_version=GL-STP-v1-20260607`, `scoring_subject=memory_shard_json`, `intended_import_target=ap_persistent_vector_memory_database`, and `runtime_maturity_scored=false`. It is a memory shard and import-ready evidence package, not the final runtime skill maturity score. It is still not an open chatbot, not full Chinese grammar mastery, not arbitrary slang understanding, not arbitrary essay writing, not arbitrary sentence correction, not live desktop action, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest DailyDialogueSkill-6 large-scale daily Chinese trainer package, open:

`experiments/dailydialogueskill6_large_scale_daily_chinese_trainer/APV21_DailyDialogueSkill6_large_scale_daily_chinese_trainer.html`

Then inspect:

`experiments/dailydialogueskill6_large_scale_daily_chinese_trainer/dailydialogueskill6_large_scale_daily_chinese_trainer_package_v6.json`

The final random 300-sentence report is:

`experiments/dailydialogueskill6_large_scale_daily_chinese_trainer/DAILYDIALOGUESKILL6_RANDOM300_FINAL_EVAL.md`

Search for:

- `gl_skill_experience_package/dailydialogueskill6_v6`,
- `gl_daily_dialogue_large_scale_daily_chinese_trainer_v6`,
- `large_scale_daily_chinese_curriculum`,
- `word_usage_first`,
- `fresh_random_300_eval`,
- `final_random_300_cases`,
- `final_high_confidence_output_count`,
- `ap_persistent_vector_memory_database`,
- `requires_entry_level_dedup_before_import`,
- `type_char`,
- `erase_char`,
- `commit_reply`.

DailyDialogueSkill-6 should be read as a large-scale package-level trainer, not a small curated demo. It has 586 lexical units, 2,930 teaching/contrast entries, 8 training rounds, 2,400 fresh random eval cases across rounds, and a final newly generated 300-sentence daily dialogue evaluation with 300/300 high-confidence outputs, 300/300 effective outputs, 0 seen original teaching sentences, 4,262 final-round `type_char` events, 48 `erase_char` events, and 300 `commit_reply` events. It still writes `runtime_maturity_scored=false`, because package evidence is not the same as imported AP persistent memory database maturity. It is not an open chatbot, not complete Chinese dictionary/grammar mastery, not live AP runtime, not live LLM/provider, and not AP-Core proof.

For the latest DailyDialogueSkill-8 LLM-teacher open-world semantics package, open:

`experiments/dailydialogueskill8_llm_teacher_openworld_semantics/APV21_DailyDialogueSkill8_llm_teacher_openworld_semantics.html`

Then inspect:

`experiments/dailydialogueskill8_llm_teacher_openworld_semantics/dailydialogueskill8_llm_teacher_openworld_semantics_package_v8.json`

The final random 300-sentence report is:

`experiments/dailydialogueskill8_llm_teacher_openworld_semantics/DAILYDIALOGUESKILL8_OPENWORLD_RANDOM300_FINAL_EVAL.md`

Search for:

- `gl_skill_experience_package/dailydialogueskill8_v8`,
- `gl_daily_dialogue_llm_teacher_openworld_semantics_v8`,
- `llm_teacher_layer_used_for_openworld_generation`,
- `llm_teacher_layer_used_for_new_word_tutoring`,
- `student_side_provider_called_count`,
- `student_side_live_llm_count`,
- `new_word_lessons`,
- `post_commit_llm_judge_event_count`,
- `ap_persistent_vector_memory_database`,
- `type_char`,
- `commit_reply`.

DailyDialogueSkill-8 should be read as the corrected open-world natural-semantics training package. Unlike earlier no-LLM package-only tests, this one explicitly allows an external LLM teacher layer to generate open-world natural daily prompts, identify new words, create word-usage tutoring lessons, and judge after the student has already committed. That teacher role must not be confused with the student: the AP/GL student trace still has zero student-side provider/LLM calls, zero answer-table lookup, zero packed sentence action, and visible character-level output. Latest run: 300/300 final open-world teacher cases passed, 300/300 high-confidence, 20 new-word tutoring lessons, 79 new-word tutoring events, 5,118 final-round `type_char` events, and 300 post-commit teacher-judge events. It writes `runtime_maturity_scored=false`; formal maturity still requires dedup, import into `ap_persistent_vector_memory_database`, and runtime teacher-off/no-leakage testing. It is not AP-Core proof and not a complete open chatbot.

For the latest DailyDialogueSkill-18 desktop-pet remedial relation package, open:

`experiments/dailydialogueskill18_desktop_pet_remedial_relation_curriculum/APV21_DailyDialogueSkill18_desktop_pet_remedial_relation_curriculum.html`

Then inspect:

`experiments/dailydialogueskill18_desktop_pet_remedial_relation_curriculum/dailydialogueskill18_desktop_pet_remedial_relation_curriculum_package_v18.json`

Search for:

- `gl_skill_experience_package/dailydialogueskill18_v18`,
- `whole_message_route_competition`,
- `desktop_pet_chatbot_nurturing_assistant_remedial_v18`,
- `recurring_reminder_slot`,
- `story_request_executable_relation`,
- `close_vs_delete_safety_disambiguation`,
- `type_char`,
- `erase_char`,
- `teacher_reference_reply_used_by_student_count`.

DailyDialogueSkill-18 should be read as a package-level remedial curriculum for desktop-pet/chatbot/养成助手 daily Chinese interaction. It fixes v17 live smoke failure clusters without turning replies into whole-sentence actions: current recorded run has 300/300 natural semantic passes, 300/300 high-confidence outputs, 13,152 `type_char` events, 2,964 `erase_char` events, 300 commits, 33 memory shards, 3,604 lexical usage lessons, 8 v18 remedial shards, and zero student-side provider/LLM calls, zero answer-table lookup, zero packed sentence actions, and zero teacher-reference injection. Its teacher-generation scope says 小学生水平 means language difficulty, not a real elementary-school life domain. A tiny env-only live smoke run after the v18 repairs produced 5/5 live-generated and live-judged passes. It still writes `runtime_maturity_scored=false`; formal maturity requires entry-level dedup, import into `ap_persistent_vector_memory_database`, and runtime teacher-off/no-leakage retest. The current generated report is recorded/fallback judged, not strict live fresh 300.

For the latest DailyDialogueSkill-35 V2 process-anchor Chinese dialogue package, open:

`experiments/dailydialogueskill35_v2_process_anchor_dialogue_curriculum/APV21_DailyDialogueSkill35_v2_process_anchor_dialogue_curriculum.html`

Then inspect:

`experiments/dailydialogueskill35_v2_process_anchor_dialogue_curriculum/dailydialogueskill35_v2_process_anchor_dialogue_curriculum_package_v35.json`

Search for:

- `GL-STP-v2-ProcessAnchorConstitution-20260608`,
- `gl_skill_experience_package/dailydialogueskill35_v2`,
- `content_slot_gap_pressure`,
- `open_learning_focus_recall_reply`,
- `emotion_channel_registry`,
- `teacher_boundary`,
- `type_char`,
- `reread_current_question`,
- `student_side_live_llm_count`.

DailyDialogueSkill-35 should be read as a V2-compliant Controlled AP-GL replay package, not an AP runtime maturity score. It reuses the Skill31 high-frequency dialogue base, Skill33 open-learning focus, and Skill34 process-grounded emotion slow channels, then adds V2 process-anchor fields and remedial co-occurrence memories. Current generated run: `passed=true`, random300 `300/300`, unknown boundary `12/12`, open teaching `6/6`, latest input/repetition `2/2`, long context `3/3`, 1,353 memories, 1,903 `type_char` events, 352 readback/reread/commit cycles, and zero student-side provider/LLM calls, zero answer-table lookup, zero hidden solver, zero packed sentence actions. It remains `runtime_maturity_scored=false`; formal maturity requires deduplicated import into the AP persistent vector memory database and runtime teacher-off/no-leakage retest.

For the latest MultimodalChinese-0 literacy grounding package, open:

`experiments/multimodalchinese0_literacy_grounding/APV21_MultimodalChinese0_literacy_grounding.html`

Then inspect:

`experiments/multimodalchinese0_literacy_grounding/multimodalchinese0_literacy_grounding_package_v0.json`

Search for:

- `gl_skill_experience_package/multimodalchinese0_v0`,
- `gl_multimodal_chinese_literacy_grounding_v0`,
- `text_image_audio_triad_required`,
- `charwise_output_actions`,
- `unseen_composition_generalization`,
- `candidate_overlap_visible`,
- `reread_revision_loop`,
- `yellow apple`.

MultimodalChinese-0 is a bottom-up literacy grounding package. It stores triad assets and process traces, not an answer table: 40 foundation units, 160 teacher-off unit cases, 6 composition cases, 4 unseen combinations, 428 `type_char` events, 4 `erase_char` events, visible candidate overlap, yellow-apple style repair, and zero provider/LLM calls. It is the bridge from old controlled Chinese grammar demos back to the AP-like mechanism of seeing, hearing, recalling, typing, rereading, feeling mismatch, erasing, and retyping.

For the latest MultimodalChinese-1 foundation vocabulary package, open:

`experiments/multimodalchinese1_foundation_vocabulary/APV21_MultimodalChinese1_foundation_vocabulary.html`

Then inspect:

`experiments/multimodalchinese1_foundation_vocabulary/multimodalchinese1_foundation_vocabulary_package_v1.json`

Search for:

- `gl_skill_experience_package/multimodalchinese1_v1`,
- `gl_multimodal_chinese_foundation_vocabulary_v1`,
- `micro_action_granularity_required`,
- `packed_sentence_action`,
- `one_tick_reply_action`,
- `type_char`,
- `read_buffer`,
- `erase_char`,
- `commit_or_feedback`.

MultimodalChinese-1 is the current foundation vocabulary experience package. It has 123 text-image-audio triad units, 492 teacher-off unit cases, 12 phrase-composition cases, 11 unseen phrase cases, 4319 public ticks, 1289 `type_char` events, 14 `erase_char` events, 504 readback events, 4 mismatch-feeling repair cases, and zero packed sentence actions, answer-table lookups, provider calls, or live LLM calls. Its central contract is that open language learning must use reusable micro-actions; whole replies may appear only as text-buffer state after many ticks, not as a single packaged action.

For the latest MultimodalChinese-2 grammar bridge package, open:

`experiments/multimodalchinese2_grammar_bridge/APV21_MultimodalChinese2_grammar_bridge.html`

Then inspect:

`experiments/multimodalchinese2_grammar_bridge/multimodalchinese2_grammar_bridge_package_v2.json`

Search for:

- `gl_skill_experience_package/multimodalchinese2_v2`,
- `gl_multimodal_chinese_grammar_bridge_v2`,
- `functional_word_usage`,
- `usage_conflict_revision`,
- `low_confidence_confirmation`,
- `abc_successor_bias_probe`,
- `type_char`,
- `erase_char`,
- `read_buffer`,
- `commit_or_feedback`.

MultimodalChinese-2 is the current functional-word grammar bridge package. It has 22 text-image-audio grammar units, 88 teacher-off unit cases, 36 grammar bridge cases, 3105 public ticks, 2201 `type_char` events, 144 `erase_char` events, 124 readback events, 30 mismatch-feeling repair cases, 8 low-confidence confirmation cases, 6 A-B-C successor-bias cases, and zero packed sentence actions, answer-table lookups, provider calls, or live LLM calls. Its central contract is that grammar knowledge must guide character-level drafts and local revision, not collapse back into whole-sentence templates.

## Why This Matters

If a future AP instance can load a skill package, it should not be receiving a list of answers. It should be receiving a set of reusable cognitive/action traces. In principle, different AP instances could exchange skill packages the way humans exchange worked examples, practice memory, and procedural habits.

This is still a prototype. The package format is expected to evolve as the open-world agent layer develops.

## DailyDialogueSkill-36 路 Successor Packet Online Learning

- protocol: `GL-STP-v2-ProcessAnchorConstitution-20260608`
- route: Controlled AP-GL replay
- report: `H:\AP原型实验第二期\APV2.1版本原型测试\GL_TaskBuilder\experiments\dailydialogueskill36_successor_packet_online_learning\dailydialogueskill36_successor_packet_online_learning_report.json`
- package: `H:\AP原型实验第二期\APV2.1版本原型测试\GL_TaskBuilder\experiments\dailydialogueskill36_successor_packet_online_learning\dailydialogueskill36_successor_packet_online_learning_package_v36.json`
- showcase: `H:\AP原型实验第二期\APV2.1版本原型测试\GL_TaskBuilder\experiments\dailydialogueskill36_successor_packet_online_learning\APV21_DailyDialogueSkill36_successor_packet_online_learning.html`
- result: random300=300/300, online=6/6, unknown100=100/100, anti-binding=2/2
- boundary: no student-side LLM, no answer table, no teaching phrase gate, no AP-Core runtime claim yet

## DailyDialogueSkill-37 路 Dynamic LLM-Judged Humanlike Process

- protocol: `GL-STP-v2-ProcessAnchorConstitution-20260608`
- route: Controlled AP-GL replay
- report: `H:\AP原型实验第二期\APV2.1版本原型测试\GL_TaskBuilder\experiments\dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum\dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum_report.json`
- package: `H:\AP原型实验第二期\APV2.1版本原型测试\GL_TaskBuilder\experiments\dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum\dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum_package_v37.json`
- showcase: `H:\AP原型实验第二期\APV2.1版本原型测试\GL_TaskBuilder\experiments\dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum\APV21_DailyDialogueSkill37_dynamic_llm_judged_humanlike_process_curriculum.html`
- result: fixture300=300/300, repeat=1/1, online=3/3
- dynamic live judge: `H:\AP原型实验第二期\APV2.1版本原型测试\GL_TaskBuilder\experiments\dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum\run_live_llm_dynamic_eval.py` uses env keys only; add `--live-judge` to have LLM grade AP committed traces. LLM is teacher/judge, never student answerer.
- boundary: no student-side LLM, no answer table, no keyword branch, no packed sentence action, no AP-Core runtime claim yet
