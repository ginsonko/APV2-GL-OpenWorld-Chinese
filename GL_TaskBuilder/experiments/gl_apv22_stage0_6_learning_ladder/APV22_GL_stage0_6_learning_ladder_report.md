# GL APV2.2 Stage 0-6 Learning Ladder Report

- generated_at: `2026-06-10T23:01:07`
- passed: `True`
- stage_pass: `7`
- stage_fail: `0`
- domain: `unknown_word_micro_domain`

## Scope

This is a micro-domain staged-learning observation package. It verifies whether Stage 0-6 signs can be observed after the APV2.2 base migration.
It is not a Skill37 live run, not Live Fresh300, and not an AP-Core proof claim.

## Stage Results

### Stage 0 - 被动观察 / 社会感知

- verdict: `pass`
- claim: Unknown surface text is observed as ordinary state material and packed into short-term narrative slot rows.
- teacher_off_probe: `True`
- cold_retest: `not_applicable_stage0_observation_only`
- failure_boundary: No final reply may be selected directly from the external text surface.

### Stage 1 - Echo Imitation

- verdict: `pass`
- claim: The learner can bind a seen token surface to low-granularity character actions.
- teacher_off_probe: `True`
- cold_retest: `not_required_for_echo_probe`
- failure_boundary: A one-step full-sentence action would fail this stage.

### Stage 2 - Successor Prediction

- verdict: `pass`
- claim: A cue can carry a next-step successor peak and a weaker temporal tail.
- teacher_off_probe: `True`
- cold_retest: `successor_shape_retested_by_static_store`
- failure_boundary: A fixed n-gram or keyword route without lag-shaped C/Cn energy would fail this stage.

### Stage 3 - Multi-Reply Aggregation

- verdict: `pass`
- claim: The same cue can retrieve multiple plausible response families instead of one fixed answer.
- teacher_off_probe: `True`
- cold_retest: `family_set_recalled_without_teacher_text`
- failure_boundary: A one-prompt-one-answer table would expose only one family and fail this stage.

### Stage 4 - Process-Paradigm Binding

- verdict: `pass`
- claim: The same external cue shifts response family when the internal process state changes.
- teacher_off_probe: `True`
- cold_retest: `stateful family retained under delayed recall query`
- failure_boundary: If cue::yunbud alone directly selected the final family, this would be a surface route, not process binding.

### Stage 5 - Keyword Organization

- verdict: `pass`
- claim: Teacher-off recall can organize process-relevant keywords before mature grammar.
- teacher_off_probe: `True`
- cold_retest: `low_grasp keyword family retained without teacher text`
- failure_boundary: A fluent sentence without low-grasp/process keywords would not pass this stage.

### Stage 6 - Grammar and Style Refinement

- verdict: `pass`
- claim: A process-grounded keyword family can be polished into a short sentence while retaining repair feedback.
- teacher_off_probe: `True`
- cold_retest: `passed_with_current_tick_80`
- failure_boundary: Grammar polish must not replace process grounding with a full-sentence macro.

## Self Review

- verdict: `pass`
- base migration passed: `True`

## Next

Repeat this ladder on a second micro-domain with noisier open-world observations, then compare stage order, latency, rollback, and retention.
