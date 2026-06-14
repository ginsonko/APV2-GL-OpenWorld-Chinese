# APV2.1 Education Protocol

This document explains how APV2.1 teaches skills without turning the AP core into a hard-coded rule engine.

## 0. Read This First

This protocol is read best in this order:

1. Core boundary
2. Packet shape
3. Scaffold phases
4. Learning ladder
5. Open-world validation
6. Example curricula
7. Failure boundary

When expanding any chapter, use the same fixed template:

1. Definition
2. Why this is designed this way
3. Observable evidence
4. Counterexamples / forbidden shortcuts
5. Examples

For a human-readable Chinese overview, see `docs/education_protocol_guide_zh_20260610.md`.

## Core Boundary

The education system is outside AP core.

The teacher may provide:

- ordinary state-field materials,
- soft action drive bias,
- reward / punishment / correctness feedback,
- and optional parameterized action hints during scaffold phases.

The teacher must not:

- directly execute AP actions,
- directly rewrite AP memory as a hidden answer table,
- inject final answers during teacher-off tests,
- bypass AP state-field competition,
- or hide domain-specific solvers inside the runtime.

The AP runtime remains responsible for cognition, action competition, action execution, feedback digestion, and memory formation.

## Packet Shape

The generic packet is `education_intervention/v1`:

```json
{
  "schema_id": "education_intervention/v1",
  "source": "external_teacher",
  "teacher_kind": "human_or_llm_or_fake_teacher",
  "goal": "teach a reusable skill brick",
  "tick_index": 12,
  "state_items": [],
  "action_biases": [],
  "feedback": {},
  "notes": ["external_education_intervention"]
}
```

### State Items

A state item is not an order. It is material added to the same state field as perception, action feedback, cognitive feeling, and memory evidence.

```json
{
  "sa_label": "education_hint::reread_before_commit",
  "display_text": "reread before commit",
  "family": "education_intervention",
  "source_type": "external_teacher",
  "real_energy": 0.18,
  "cognitive_pressure": 0.06,
  "anchor_meta": {
    "schema_id": "education_state_item/v1",
    "meaning": "external_teacher_hint_first_class_state_item"
  }
}
```

### Action Biases

An action bias is a soft drive delta. AP may accept it, ignore it, or let another action outcompete it.

```json
{
  "schema_id": "education_action_bias/v1",
  "action_id": "text_editor::reread_current_draft",
  "drive_delta": 0.22,
  "params": {
    "focus": "current_text_box"
  },
  "notes": [
    "education_intervention_bias",
    "soft_drive_bias_only"
  ]
}
```

Parameterized actions are first-class. The parameter is not an invisible argument; it becomes part of the action trace and can later participate in recall and consequence evaluation.

### Feedback

Feedback is post-action evidence. It can reward or punish an outcome, but it should not carry the final answer in teacher-off or feedback-only tests.

```json
{
  "schema_id": "education_feedback/v1",
  "reward": 0.8,
  "punishment": 0.0,
  "correctness": 1.0,
  "confidence": 0.95,
  "source": "education::teacher",
  "notes": ["correct process, good reread before commit"]
}
```

For an incorrect math answer, APV2.1 feedback can punish the submitted outcome without passing the answer:

```json
{
  "schema_id": "education_feedback/v1",
  "reward": 0.0,
  "punishment": 0.7,
  "correctness": 0.0,
  "confidence": 1.0,
  "source": "education::math_judge",
  "notes": ["submitted result failed reverse check"],
  "answer_payload": null
}
```

## Scaffold Phases

The standard fade schedule is:

```text
demonstrate
-> strong_scaffold
-> weak_scaffold
-> feedback_only
-> teacher_off
-> cold_retest
```

`education/skill_protocol_v2.py` normalizes this schedule.

### Demonstrate

The teacher may provide state items, soft action bias, and feedback. This is like showing a child how a skill looks.

Example:

```json
{
  "phase_id": "demonstrate",
  "teacher_signal": {
    "state_items": true,
    "action_biases": true,
    "feedback": true
  },
  "strength": 1.0
}
```

### Strong Scaffold

The teacher still helps, but AP action competition matters.

### Weak Scaffold

Teacher hints fade. AP's learned process traces, cognitive feelings, and action consequences matter more.

### Feedback Only

The teacher gives no state hints and no action hints. It only rewards or punishes outcomes.

### Teacher Off

The teacher emits nothing:

```json
{
  "state_items": [],
  "action_biases": [],
  "feedback": {}
}
```

AP must rely on its own state field, short-term memory, learned feedback, and action consequence traces.

### Cold Retest

Teacher remains off under a fresh or partially reset context. This tests retention rather than one-episode echo.

## Building Blocks

The teacher should teach enough reusable bricks before testing unseen combinations.

For multimodal language:

- color visual state: red, yellow;
- object visual state: apple, banana;
- text/audio association: "red", "yellow", "apple", "banana";
- sentence order: color before object in the target language;
- commit/revision behavior: draft, reread, fix, submit.

Then an unseen prompt such as a yellow apple should not be solved by an answer table. It should be assembled from learned color, object, text, order, and revision bricks.

For arithmetic:

- digit and quantity,
- sequence,
- addition/subtraction within ten,
- carry and borrow,
- place value,
- vertical layout,
- partial products,
- multiplication table bricks,
- quotient trial,
- multiply-back,
- subtract,
- remainder boundary,
- reverse check,
- reread and revise before commit.

Then larger vertical arithmetic can be tested by combining learned bricks.

## LLM Teacher Role

An LLM teacher can be used later as a flexible external teacher. It should output protocol packets and feedback, not modify AP internals.

The teacher prompt should explain:

- AP begins like a child with limited learned bricks;
- the teacher must teach reusable bricks, not magic final answers;
- scaffolding should fade;
- feedback-only and teacher-off phases must not pass hidden answers;
- all action parameters must be explicit and auditable;
- uncertainty should be rewarded when evidence is insufficient.

## Why This Supports Generalization

Generalization does not come from one special hidden module. It comes from many reusable state-field materials interacting:

- current sensory evidence,
- remembered examples,
- action traces,
- cognitive feelings such as mismatch, evidence gap, closure, calculation pressure, and visual confirmation,
- reward/punishment history,
- temporal applicability weighting,
- and short-term task recovery.

When AP sees a new case, it can recall similar process traces through these shared hidden variables. A new yellow apple is not exactly the same as red apple or yellow banana, but it shares color/object/text/order materials. A new division problem is not in an answer table, but it shares bring-down, trial, multiply-back, subtract, boundary, reverse-check, and revision materials.

That is the APV2.1 teaching philosophy: teach enough bricks, then let the AP runtime compete, assemble, revise, and retain.

## 2026-06-07 Correction: Interference Is Not the Enemy

Open-world dialogue, drawing, desktop control, and long-context task work should not erase all recent-memory interference or association noise. A humanlike AP may briefly recall an unrelated recent topic, start a wrong draft, or feel a sudden association. That middle-state noise can be useful: it helps recover unfinished tasks and sometimes provides creative context.

The failure is not "an irrelevant candidate appeared." The failure is "an irrelevant candidate was committed without rereading the current goal."

Therefore, reread / mismatch / low-grasp / erase / revise / commit must be taught as a reusable habit skill, not implemented as a fixed script that always fires in the same order:

- The teacher may demonstrate that a draft should be reread before commit.
- The teacher may reward correction after mismatch and lightly punish committing a mismatched draft.
- `read_buffer`, `reread_current_question`, `erase_char`, `type_char`, and `commit_reply` remain low-granularity actions.
- Cognitive feelings such as `feeling::dissonance`, `feeling::low_grasp`, `feeling::surprise`, `feeling::repetition`, and `feeling::goal_rebind_pressure` should enter the same memory episodes as the draft, action feedback, and reward/punishment outcome.
- Later teacher-off behavior should be explained as B recall / C successor bias / action feedback competition over these habit memories.

Counterexamples:

- hard-blocking all recent memories before selection;
- keyword rules such as "if candidate term does not equal expected term, replace it";
- a fixed hidden pipeline that always drafts, always erases, and always rewrites regardless of cognitive feelings;
- full-sentence correction actions such as `replace_reply_with("correct answer")`.

Positive pattern:

```text
tick t: current question + noisy recent candidate + weak draft action
tick t+1: action_feedback::buffer_changed + feeling::dissonance + feeling::low_grasp
tick t+2: action::read_buffer + action::reread_current_question
tick t+3: action::erase_char / action::type_char with revised candidate
tick t+4: action_feedback::reply_matches_current_question + reward::self_correction_success
```

This makes correction a learned habit and preserves AP's associative freedom.

## 2026-06-07 Correction: No Hard Rule Patch Training

This section is a mandatory preflight for GL teachers, especially Chinese dialogue, desktop control, drawing, time, and audio courses.

### Correct Route

Open-world skills must be trained as AP memory experience, not as answer routing code.

- Low-granularity actioners only: for language, use actions such as `read_user_text`, `type_char`, `read_buffer`, `erase_char`, `commit_reply`; do not register a whole reply sentence as one action.
- Teacher materials become first-class state-field items, soft action bias, cognitive-feeling anchors, and reward / punishment feedback.
- Practice writes reusable memories: current sensory/text/audio/vision/time items, cognitive feelings, selected action, action feedback, and post-action reward/punishment should co-exist in the same or neighboring ticks.
- Later generation must be explained by B recall, C/Cn successor bias, action consequence feedback, short-term memory, temporal applicability, and cognitive feelings.
- LLMs may be used as external teachers, corpus generators, and post-commit judges. The student side must not call an LLM to produce the reply during teacher-off tests.

### Time Language Must Use AP Time Channels

Time words such as "刚才", "一会儿", "下午三点", "每天晚上", "十分钟后", and "下次" must not be solved by an independent regex answer router.

The correct training form is:

- text items for the surface words;
- `time::*` or equivalent temporal state anchors for clock, relative interval, recurrence, and sequence;
- `timefelt::elapsed` / time interval feeling evidence where applicable;
- short-term memory events for "刚才 / 上一次 / 做到第几题";
- successor memories linking a time cue to later reminder / recall / wait / continue actions;
- reward when the temporal expectation is verified, punishment when the time/task/frequency relation is wrong or overconfident.

Engineering parsers may tokenize or normalize time expressions, but they must only create auditable time-channel state items. They must not decide the final reply or action as a hidden rule.

### Hard Rule Counterexamples

The following patterns are forbidden as training success evidence:

- `if "提醒" in message: return "好的, 我记下了..."`;
- regex extraction that directly fills the final reply text;
- keyword intent tables that choose a fixed full-sentence response;
- fallback judges that grant a pass because particular keywords appeared, without post-commit semantic review;
- storing whole example answers as action nodes or answer-table rows;
- "repairing" failed live cases by adding direct case-specific branches.

`GL_TaskBuilder/experiments/dailydialogueskill19_live20_failure_remedial_curriculum.py` is retained only as a counterexample / diagnostic draft. It must not be used to claim AP language maturity.

### Required Preflight Before Each New Course

Every new training script should load this protocol and record:

- `standard_teacher_protocol_loaded=true`;
- `hard_rule_counterexample_acknowledged=true`;
- `student_side_llm=false` for teacher-off generation;
- `full_sentence_action=false`;
- `answer_table_lookup=false`;
- `time_language_uses_time_channel=true` when time language is in scope;
- `score_subject=domain_bundle_or_persistent_memory_database`, not each tiny shard.

If a course cannot satisfy these checks, it should be marked as scaffold/demo only, not a passed learning result.

## 2026-06-09 Addendum: Language Learning Ladder

GL dialogue courses must treat language as a learned process, not as a prompt-to-answer table.

Standard route:

```text
echo imitation
-> successor prediction
-> multi-reply aggregation
-> process-paradigm binding
-> keyword organization
-> grammar and style refinement
```

Core principle:

> Language first grows from imitation and successor prediction; endogenous process anchors then decide when, why, and how those language materials are used.

### Stage 1: Echo Imitation

AP may first echo short phrases to bind perceived text/audio material to low-granularity language actions.

Example:

```text
teacher material: 你好啊
AP action trace: type_char(你), type_char(好), type_char(啊), read_buffer, commit_reply
feedback: echo_success
```

This does not justify a full-sentence action node. It is only language-action practice.

### Stage 2: Successor Prediction

Teach phrase continuations as successor memories:

```text
你好啊 -> 你也好
谢谢你 -> 不客气
我有点难过 -> 我在
这是什么 -> 不懂 教我
```

Later teacher-off behavior must be explainable through B recall, C/Cn successor bias, temporal applicability, action feedback, and reward / punishment.

### Stage 3: Multi-Reply Aggregation

Do not teach one golden answer only. Teach multiple reasonable replies for common inputs.

```text
你好啊 -> 你也好
你好啊 -> 好啊
你好啊 -> 你也是
你好啊 -> 嗯 你好
你好呀 -> 你好
```

Overlapping memories can raise the energy of shared fragments such as `你`, `好`, and `你好`, allowing a compressed reply to emerge without an answer table.

### Stage 4: Process-Paradigm Binding

Bind fragments to AP-native process anchors:

```text
low_grasp + evidence_gap:
  不懂, 什么, 教我, 这个

repetition_fatigue + social_confusion:
  又, 重复, 为什么, 有点怪

emotional_support + affiliation_warmth:
  我在, 慢慢来, 辛苦了, 先小步
```

The same external input may produce different output under different internal states. The same internal process may reuse similar fragments across different external inputs.

### Stage 5: Keyword Organization

The case is not learned until AP can organize process-relevant keywords under teacher-off or feedback-only conditions.

Examples:

```text
low_grasp + evidence_gap -> 这个 不懂 教我
recent episode subject recall -> 仓鼠 想起 刚才
repetition fatigue -> 又 重复 为什么
```

### Stage 6: Grammar And Style Refinement

Only after keyword organization passes should teachers refine grammar and tone.

```text
keyword draft: 仓鼠 想起 刚才
refined: 我想起来了, 刚才说的是仓鼠。
```

Fluency must not come from a student-side LLM, hidden solver, answer table, or full-sentence action.

Required course flags:

- `language_learning_ladder_loaded=true`;
- `multi_reply_variants_per_prompt>=3` where applicable;
- `process_paradigm_binding_tested=true`;
- `keyword_organization_stage_passed=true` before claiming a scene learned;
- `student_side_llm=false`;
- `full_sentence_action=false`;
- `answer_table_lookup=false`.

Detailed reference:

`docs/ColdSave_APV21_LanguageLearning_ImitationSuccessorAggregation_20260609.md`

Canonical Chinese formal protocol:

`docs/APV21_GL_Learning_Protocol_Formal_zh_20260610.md`

## 2026-06-09 Addendum: Successor-Peak Gating And Infant-Stage Scoring

Daily dialogue and desktop-pet courses must distinguish developmental stage
from adult semantic maturity. Current DPP/Skill37 evidence should be scored as
early language learning unless a course explicitly proves a later stage.

Core gate:

```text
if no clear successor virtual-energy peak exists:
    echo / rehearse / reread the newest high-energy input
else:
    continue / complete / aggregate successor fragments

then AP-native process anchors and slow emotion channels modulate the result.
```

This is a process rule, not a keyword rule. The gate should be auditable through:

- `successor_peak_strength`;
- `successor_peak_margin`;
- `successor_peak_coherence`;
- current input real-energy dominance;
- `low_grasp` and `evidence_gap`;
- `fatigue_from_repetition` and `social_loop_confusion`;
- reward, punishment, correction, and closure history.

Infant-stage pass examples:

```text
User: 银子是谁
AP: 银子 谁
```

valid if the trace shows high current-input energy, weak successor peak, and
low-granularity echo actions.

```text
User: 你好啊
AP after multiple pairings: 你好
```

valid if overlapping successor memories raised the shared `你/好/你好`
fragments.

```text
User repeats the same phrase three times
AP: 为什么 重复
```

valid if repetition fatigue and social confusion rise.

Reports should label maturity:

- `infant_echo_stage`: echo/rehearsal and fragments;
- `successor_stage`: common continuation;
- `keyword_organization_stage`: process-relevant fragments across contexts;
- `grammar_refinement_stage`: fluent wording without hidden LLM/template support.

Do not fail infant-stage cases solely because the reply is fragmentary, grammar
is immature, or AP has not yet learned adult concepts such as personal sensory
experience boundaries. Those are later-stage remedial targets unless the test
explicitly audits them.

Do fail cases that pass only through answer tables, full-sentence macros,
student-side LLMs, keyword routes, or fabricated mature knowledge.

## 2026-06-10 Addendum: Successor-Peak Gate And Developmental Scoring

If there is no clear successor virtual-energy peak, bias toward echo, rehearse, or reread the latest high-energy input. If a clear successor peak exists, bias toward continuation, completion, or keyword aggregation.

This is a developmental gate, not a hard answer route. For early language learners, short echoes, partial continuations, and child-like "接着说" behavior are acceptable if the process trace is coherent.

Daily dialogue, desktop-pet dialogue, and similar open-ended language tasks must be scored by developmental stage. For the current Skill37 / DPP evidence, early imitation and successor learning are valid evidence when the process trace is consistent, even if the output is still child-like and not yet fluent.

## 2026-06-10 Addendum: Natural Open Learning, Rapid Teaching, and Validation

This section defines the learning protocol only. It does not prescribe AP runtime implementation details.

### 1. Core Thesis

If AP learning is truly process-grounded, the same developmental ladder should appear in both scaffolded teaching and natural open-world immersion.

Scaffolded teaching improves signal purity. Open-world immersion preserves the same mechanism, but with more interruption, more recency shift, and slower stabilization. Therefore, teaching is a training surface, open world is a validity test, and learning must survive both.

### 2. What LLM Teachers May Do

An LLM teacher may:

- generate state-conditioned example families;
- generate contrast sets for the same state under different prompts;
- generate contrast sets for the same prompt under different states;
- generate delayed probes, teacher-off probes, and cold retest probes;
- generate boundary examples that show what must not be fabricated;
- judge process quality and stage fit.

An LLM teacher must not:

- inject answer tables;
- register one golden reply per prompt;
- act as a student-side solver;
- replace teacher-off retest;
- hide a full-sentence macro as if it were a learned process.

The unit of teaching is not a single sentence. It is a mapping from internal state to a family of acceptable expressions, action tendencies, and revision habits.

### 3. Why Open World Should Still Learn

As long as external experience enters the state field, B/C recall, cognitive feelings, action feedback, and memory write remain active, the same developmental ladder should emerge.

Open-world learning changes the signal-to-noise ratio, not the existence of the mechanism. Expected differences are:

- stage 0 may last longer;
- stage transitions are noisier;
- regressions are more frequent;
- delayed retest matters more than immediate polish;
- cross-domain interference is normal and should not be mistaken for failure by itself.

If a behavior appears only under explicit teaching labels but cannot survive delayed retest or open-world exposure, it is not yet a stable learning result.

### 4. Developmental Ladder

The recommended ladder is:

```text
0. passive observation / social sensing
1. echo imitation
2. successor prediction
3. multi-reply aggregation
4. process-paradigm binding
5. keyword organization
6. grammar and style refinement
```

Stage 0 is not failure. It is the period in which the learner watches other people act, speak, hesitate, repeat, refuse, confirm, and repair.

The same stage number does not imply the same maturity across all domains. One domain may already be at stage 4 while another is still at stage 2.

### 5. Teaching Packet Schema

The protocol should be written so that a large model can read it as a curriculum specification, not as a hidden answer source.

Recommended packet shape:

```json
{
  "mode": "scaffolded | open_world | mixed",
  "stage_target": "echo | successor | multi_reply | paradigm | keyword | grammar",
  "state_items": [],
  "response_family": [],
  "negative_examples": [],
  "teacher_off_probe": true,
  "cold_retest_probe": true,
  "acceptance_criteria": [],
  "failure_modes": []
}
```

### 6. Short-Term Narrative Slot

For teaching and evaluation, treat one tick's focus bundle as a narrative slot, roughly up to 32 multi-channel SA.

- within-slot order is soft;
- between-slot relative order is stronger, but still soft;
- order should provide bias, not a hard gate;
- the slot should be evaluated as a bundle, not as isolated labels;
- if no exact ordering match exists, the strongest residual B candidate may still be the best available match.

This matters because natural learning is episode-based, not keyword-based. If the protocol only remembers labels, it will miss sequence, continuity, and revision behavior.

### 7. Residual B Recall

Recall should be treated as residual competition.

- each round selects one strongest B candidate;
- the query mass that matched that B should be downweighted in the next round;
- the uncaptured remainder should become relatively easier to surface;
- tail candidates should not be deleted from the world, only reduced in current dominance;
- the next round may therefore surface a different object, relation, or episode fragment.

This is a better model for multi-action and multi-stage recall than a pure winner-take-all top-k rule.

### 8. Successor Lag and Rhythm

Successor prediction should be treated as a lag kernel.

- immediate successor is strongest;
- the next step drops sharply;
- farther successors retain only a low tail;
- rhythmic scenes may widen or periodicize the tail.

This is how repetition, cadence, song-like continuation, and continuous action become learnable without flattening time.

### 9. Style Is Learned, Not Hard-Coded

The protocol should explicitly separate state from style.

Examples:

```text
low_grasp + evidence_gap -> 不懂 / 什么 / 教我 / 这个
repetition_fatigue + social_confusion -> 又 / 重复 / 为什么 / 有点怪
external_quiet + affiliation_warmth -> 我在 / 慢慢来 / 先小步
risk_pressure + unclear_object -> 先确认 / 不急 / 等证据
```

These are families, not answers. The same state may admit multiple acceptable families, and the same family may be reused across different prompts.

### 10. What Counts as Evidence

The protocol should count process evidence, not just surface fluency.

Required views:

- process trace;
- teacher-off retest;
- delayed cold retest;
- interruption recovery;
- cross-context reuse;
- boundary honesty;
- stage stability.

Useful audit labels:

- `echo_success`;
- `successor_peak_clarity`;
- `multi_reply_overlap`;
- `process_paradigm_consistency`;
- `keyword_organization_pass`;
- `grammar_refinement_pass`;
- `open_world_retention`;
- `noise_recovery_rate`;
- `style_shift_accuracy`;
- `fabricated_maturity_rate`.

### 11. What Does Not Count

Do not count the following as learning:

- a single fluent answer with no process trace;
- answer-table style success;
- student-side LLM completion;
- teacher-injected exact reply;
- a stage claim that cannot survive teacher-off or delayed retest;
- fabricated direct sensory experience;
- a protocol that only works under classroom framing.

### 12. Example Curriculum Slices

Example 1, unknown word:

```text
state: low_grasp + evidence_gap
teacher family: 不懂 / 什么 / 教我 / 这个
expected path: 1 -> 2 -> 4 -> 5
```

Example 2, repetition fatigue:

```text
state: repetition_fatigue + social_confusion
teacher family: 又 / 重复 / 为什么 / 有点怪
expected path: 2 -> 4 -> 5
```

Example 3, calm companionship:

```text
state: external_quiet + affiliation_warmth
teacher family: 我在 / 慢慢来 / 先小步
expected path: 3 -> 4 -> 6
```

Example 4, time language:

```text
state: time_interval_feeling + recall_pressure
teacher family: 刚才 / 一会儿 / 下次 / 等一下
expected path: 2 -> 4 -> 5
```

### 12.1 Learned Families and Attention Bands

Do not treat a family as a label that the teacher or an LLM pre-registers into AP.

A family should be taught as a learned neighborhood:

- related SA objects repeatedly co-occur in nearby episodes;
- they are sometimes jointly focused, compared, corrected, or completed;
- useful focus and action sequences receive reward, progress, lower pressure, or successful closure;
- wrong over-predictions receive negative cognitive pressure and are pushed away from the actual context;
- transition evidence teaches directed successor expectation without merging symmetric concept meaning.

This matters for open-world attention. If AP later focuses on one SA, the intended effect is not "boost this hard-coded family", but "boost the learned vector neighborhood around this anchor". Text, vision, audio, cognitive feeling, action, and control SA can become close only if experience made them useful together.

Teaching implication:

```text
to teach a math neighborhood:
  put problem text, numbers, operation relation, vertical-form step, carry/borrow feeling, and correctness feedback in nearby episodes
  let useful co-focus and successful calculation lower pressure
  let wrong stale residue or over-predicted route receive negative pressure

to teach a desktop neighborhood:
  put visual target, OCR/readback, permission feeling, risk pressure, confirmation action, and user feedback in nearby episodes
  do not define "desktop_family" as a shortcut answer route
```

The protocol may still name a temporary teacher-facing curriculum group for organization, but that name must not become a student-side answer gate. The student-side evidence is learned vector similarity, learned successor tendency, B/Cn recall, action feedback, and teacher-off/cold-retention behavior.

### 13. Failure Boundary

Open-world learning is the stronger test. If a protocol only works under explicit teaching and collapses in noisy social exposure, it is overfit.

Do fail cases that:

- pass only through hidden routes;
- can only be produced by a student-side LLM;
- look mature but lack the process trace;
- require direct answer injection;
- fabricate experience boundaries;
- claim full adult maturity before the developmental path is actually visible.

Do not fail cases merely because the output is fragmentary, child-like, or interrupted. In early stages, that is often the correct shape of learning.
