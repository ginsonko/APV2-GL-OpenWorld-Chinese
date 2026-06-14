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

For the canonical Chinese formal protocol, see `docs/APV21_GL_Learning_Protocol_Formal_zh_20260610.md`.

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

## Desktop Control High-Freedom Addendum 2026-06-07

Desktop control must follow the same education protocol. The product shell may provide logs, emergency stop, user authorization, and optional permission modes, but those are outer product controls. They are not the AP desktop-control mechanism itself.

The AP desktop-control mechanism must begin with low-granularity sensors and actuators:

- `desktop.observe_window(target_id)`
- `desktop.observe_region(target_id, relative_rect)`
- `desktop.move_cursor(target_id, relative_x, relative_y)`
- `desktop.mouse_down(button)`
- `desktop.mouse_up(button)`
- `desktop.click_point(target_id, relative_x, relative_y, button)` as a convenience composite only
- `desktop.press_key(target_id, key)`
- `desktop.type_char(target_id, char)`
- `desktop.wait_ticks(ticks)`
- `desktop.readback_frame(target_id)`

Each actuator must produce action feedback. Each feedback object is also a first-class state-field item that can enter memory and later be recalled by B/C successor pressure.

Hard-coded desktop macros are not valid AP skills:

- not `open_starrail_guide()`,
- not `click_stamina_button()`,
- not `clear_game_stamina()`,
- not `send_message_to_contact()`,
- not `do_everything_needed()`.

Domain-specific routines may exist only as teaching samples, practice sets, or product demonstrations. They must be decomposed into visual frames, visual anchors, cognitive feelings, low-level actions, readback feedback, reward/punishment, and maturity tests.

Fixed coordinates are demonstration parameters, not learned knowledge. A desktop teaching event should store visual anchors, relative regions, forbidden regions, action traces, post-action frames, and feedback. If a sample only records coordinates and does not record visual anchors or readback consequences, it must be marked `fixed_coordinate_only=true` and cannot be used as teacher-off generalization evidence.

Teacher-on LLMs may label screenshots, propose visual anchors, design practice cases, and produce education packets. They must not be present during teacher-off evaluation. Reports must keep these layers separate:

- product shell capture/execution,
- external teacher or Fairy/LLM annotation,
- AP-native action competition and memory-driven behavior.

For desktop skills, maturity scoring should include at least:

- actuator granularity,
- visual-anchor generalization,
- feedback learning,
- teacher-off success,
- random retest robustness,
- boundary honesty.

Legacy product scripts or whitelist probes may be reused as capture and validation scaffolds, but they must not be described as AP-native desktop-control ability until the low-level actions, state-field events, practice loop, and teacher-off maturity evidence exist.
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

## 2026-06-08 Correction: Cognitive Feelings Must Be Process-Grounded

This section upgrades the no-hard-rule protocol for open-world language,
desktop control, drawing, audio, time, and multimodal courses.

External input content must enter AP as sensory/text/audio/vision/time state
items. It must not directly trigger innate action bias, teaching recognition,
question recognition, style control, or final reply selection.

Correct route:

- Text such as `昨天`, `刚才`, `你好`, `教我`, `是什么`, or `只说关键词`
  may be tokenized into ordinary `text::*` SA items.
- Those text SA items can later become meaningful only through co-occurrence
  with AP-native process feelings, time feelings, action feedback, reward /
  punishment, and memory recall.
- A cognitive feeling is valid only if it can be derived from the cognitive
  process itself: real / virtual energy difference, prediction mismatch,
  B/C recall strength, residual pressure, evidence gap, time interval,
  sensory clarity, runtime load, draft buffer readback, action feedback,
  repetition / fatigue, or reward / punishment expectation.
- Labels such as `user_affirmed`, `user_denied`, `question_marker`,
  `style_phrase`, `teaching_sentence`, or `time_keyword` are not valid
  AP-native feelings by themselves. They are external event labels or teacher
  annotations, and may only be used outside teacher-off generation.

Examples:

- Time language should be learned by binding text SA such as `text::昨天`
  with `timefelt::elapsed` emitted when a recalled memory has a matching
  elapsed interval. The word itself must not be a direct time-rule branch.
- Unknown-word learning should create an unresolved focus from high surprise,
  low grasp, evidence gap, and curiosity pressure. Later user messages bind
  weakly to that focus by temporal proximity and focus continuity, then become
  stronger only when grasp rises, dissonance falls, feedback rewards the
  interpretation, or repeated recall succeeds.
- Concise output should be learned from output-buffer length, action count,
  repetition feeling, reread feedback, and reward / punishment outcomes. A
  phrase like `short answer` or `只说关键词` can be a text cue in memory, but
  must not be a direct truncation rule.

Required additions for open learning courses:

- `input_surface_hard_condition=false`;
- `cognitive_feeling_process_grounded=true`;
- `open_learning_focus_enabled=true` when unknown terms or natural teaching
  are in scope;
- `feeling_short_term_memory_enabled=true` when continuous dialogue or delayed
  explanation binding is in scope;
- `teaching_phrase_gate=false` for teacher-off natural learning evidence.

Counterexamples:

- `if "是什么" in text: create question feeling`;
- `if "刚才" in text: answer from recent context`;
- `if "只说关键词" in text: truncate reply`;
- `if text matches X 是 Y: store X -> Y`;
- a custom feeling named after an external phrase or user intention with no
  derivation from AP's internal process.

Positive pattern:

```text
tick t: external text SA enters state pool + B recall is weak
tick t+1: feeling::surprise / feeling::low_grasp / evidence_gap enter state
tick t+2: focus::open_learning is stored as an unresolved state anchor
tick t+n: later user text / AP reread / action feedback co-exist with focus
tick t+n+1: low_grasp drops or reward verifies -> weak binding is strengthened
tick t+k: similar cue recalls the episode; AP drafts char by char
tick t+k+1: reread / dissonance / correction habit decides whether to revise
```

This keeps language learning, time learning, and dialogue style learning inside
the same AP mechanism: state-field SA, B recall, C/Cn successor bias, cognitive
feelings, time feelings, action feedback, and reward / punishment.

## 2026-06-09 Addendum: Language Learning Ladder

Open-world dialogue courses must treat language ability as a learned process,
not as a prompt-to-answer table. The standard route is:

```text
echo imitation
-> successor prediction
-> multi-reply aggregation
-> process-paradigm binding
-> keyword organization
-> grammar and style refinement
```

Core principle:

> Language first grows from imitation and successor prediction; endogenous
> process anchors then decide when, why, and how those language materials are
> used.

### Stage 1: Echo Imitation

AP may first learn by echoing short phrases, like a child repeating what it
hears. This is not a final skill claim. It is a way to bind perceived language
material to low-granularity output actions.

Example:

```text
User / teacher material: 你好啊
AP output action trace: type_char(你), type_char(好), type_char(啊)
Feedback: echo_success
```

The result should store text items, character-level actions, buffer readback,
and action feedback. It must not register `output_sentence::你好啊` as a
single finished action.

### Stage 2: Successor Prediction

AP should then learn that one phrase often follows another phrase.

Example:

```text
你好啊 -> 你也好
谢谢你 -> 不客气
我有点难过 -> 我在
这是什么 -> 不懂 教我
```

These are successor memories, not hard rules. Later teacher-off behavior must
be explainable through B recall, C/Cn successor bias, temporal applicability,
action feedback, and reward / punishment.

### Stage 3: Multi-Reply Aggregation

The teacher should not give only one golden reply for a common input. Teach
several valid continuations so overlapping fragments can gain energy.

Example:

```text
你好啊 -> 你也好
你好啊 -> 好啊
你好啊 -> 你也是
你好啊 -> 嗯 你好
你好呀 -> 你好
```

When AP later sees `你好啊`, multiple successor memories may co-activate. The
shared fragments `你`, `好`, and `你好` can become high-energy language
materials. A later reply such as `你好` can therefore emerge from overlapping
experience rather than a fixed answer table.

### Stage 4: Process-Paradigm Binding

Language fragments must be bound to AP-native process anchors, not to external
surface keywords.

Examples:

```text
low_grasp + evidence_gap:
  useful fragments: 不懂, 什么, 教我, 这个

repetition_fatigue + social_confusion:
  useful fragments: 又, 重复, 为什么, 有点怪

emotional_support + affiliation_warmth:
  useful fragments: 我在, 慢慢来, 辛苦了, 先小步
```

The same input can produce different output under different internal states.
The same internal state can reuse similar language fragments across different
external inputs.

### Stage 5: Keyword Organization

Before fluent grammar is required, AP should pass a keyword-organization stage.
If the correct high-energy fragments are recalled and arranged into a short
process-appropriate draft, the scene or paradigm may be counted as locally
learned.

Example:

```text
State: low_grasp + evidence_gap
Candidate fragments: 这个, 不懂, 教我
Acceptable early reply: 这个 不懂 教我
```

```text
State: recent episode subject recall
Candidate fragments: 仓鼠, 想起, 刚才
Acceptable early reply: 仓鼠 想起 刚才
```

The case / paradigm is not considered learned until this stage passes under
teacher-off or feedback-only conditions.

### Stage 6: Grammar And Style Refinement

Only after keyword organization is stable should the teacher refine grammar,
particles, politeness, tone, and continuity.

Example:

```text
Keyword draft: 仓鼠 想起 刚才
Refined: 我想起来了, 刚才说的是仓鼠。
```

Fluency must not come from a student-side LLM, hidden solver, or full-sentence
template action. The process trace before and after refinement should remain
consistent.

### Course Requirements

For each common sentence / scene / paradigm, a course should include:

- at least 3 reply variants per common input where applicable;
- at least 3 different external inputs for the same internal process;
- at least 2 different internal states for the same external input;
- at least 1 delayed-recall test;
- at least 1 repetition / fatigue test when dialogue continuity is involved;
- at least 1 no-evidence honesty test.

Required flags:

- `language_learning_ladder_loaded=true`;
- `multi_reply_variants_per_prompt>=3` where applicable;
- `process_paradigm_binding_tested=true`;
- `keyword_organization_stage_passed=true` before claiming a scene learned;
- `student_side_llm=false`;
- `full_sentence_action=false`;
- `answer_table_lookup=false`.

The detailed cold-save reference is:

`docs/ColdSave_APV21_LanguageLearning_ImitationSuccessorAggregation_20260609.md`

## 2026-06-08 Addendum: Process-Grounded Emotion Channels as Slow Modulators

Cognitive feelings and emotion channels are both first-class SA material, but
they should not be collapsed into the same thing.

Working distinction:

- cognitive feelings are event-level or short-window process signals, such as
  surprise, low grasp, dissonance, evidence gap, time interval feeling, draft
  mismatch, repetition, closure, reward verification, and pressure;
- emotion channels are slow variables integrated from those process signals.
  They remain present in the state pool with changing intensity, and can be
  perceived, recalled, and learned like other SA.

This matches the AP philosophy better than a keyword route. The outside world
does not directly set an emotion. External text such as `I am happy`, `hurry`,
or `this is scary` may enter as ordinary text SA or teacher material. The
emotion channel changes only through AP process evidence, learned self-report
mapping, reward / punishment, expectation pressure, action feedback, memory
recall, and slow decay.

Allowed emotion-channel design:

- `emotion::reward_tone` from reward, correctness, expectation verification,
  and successful closure;
- `emotion::arousal_pressure` from expectation pressure, urgency, high residual
  pressure, high surprise, and high action stakes;
- `emotion::curiosity_drive` from surprise plus low grasp plus evidence gap
  when the focus remains learnable;
- `emotion::confidence_stability` from high B/C support, low dissonance,
  repeated successful recall, and stable feedback;
- `emotion::caution_hesitation` from punishment history, unresolved conflict,
  low confidence, failed readback, or high consequence risk;
- `emotion::affiliation_warmth` from social reward, accepted help, successful
  user teaching, and low conflict in interaction memory;
- `emotion::fatigue_repetition` from repeated same action parameters,
  repeated failed drafts, long buffer pressure, or low novelty;
- `emotion::calm_settling` from low residual pressure, low dissonance, stable
  closure, and low urgency.

These names are not claims about exact human neurobiology. Dopamine-like,
adrenaline-like, or calm-like channels are design analogies. AP may define
custom channels if each channel has a clear process source, update rule, decay
rule, and observable modulation target.

Example update shape:

```text
emotion_channel[t+1] =
  clamp(decay * emotion_channel[t]
        + weighted cognitive feelings
        + weighted action feedback
        + weighted reward / punishment expectation
        + memory recall contribution)
```

Emotion channels may modulate, but must not command:

- action threshold and action drive;
- attention breadth or focus narrowing;
- exploration versus exploitation;
- wait / ask / act tendency;
- output length pressure;
- friendliness, softness, or directness of wording;
- reread / revise patience;
- risk caution and help-seeking tendency.

All such effects must be soft biases. They are learned and tuneable, not fixed
scripts. For example, a high `emotion::affiliation_warmth` may bias AP toward
gentler words and slightly longer supportive replies only if past memories and
feedback made that useful. A high `emotion::arousal_pressure` may lower some
low-risk action thresholds or narrow attention, but it must not force a
dangerous action or bypass readback / permission gates.

Training protocol:

- include current emotion-channel values as state items in teaching episodes;
- co-store cognitive feelings, action choices, action feedback, and
  reward/punishment outcomes with those emotion values;
- teach language/action paradigms under varied emotional states so AP learns
  that the same content can lead to different tones or thresholds;
- evaluate teacher-off behavior by checking whether emotion channels change
  action and language tendencies without becoming keyword branches.

Counterexamples:

- `if "happy" in text: set emotion::reward_tone = 1`;
- `if "urgent" in text: lower all action thresholds`;
- `if emotion::happy > 0.8: always reply with a friendly template`;
- a custom channel named after an external intention with no cognitive-process
  source;
- hiding style selection in an emotion label while still using an answer table.

Required flags for courses using this layer:

- `emotion_channel_process_grounded=true`;
- `emotion_channel_slow_modulation=true`;
- `emotion_channel_first_class_sa=true`;
- `emotion_channel_not_keyword_set=true`;
- `emotion_modulates_but_does_not_command=true`.

## 2026-06-09 Addendum: Successor-Peak Gating And Infant-Stage Dialogue Scoring

For GL/DPP dialogue learning, the current AP student may be evaluated as an
early language learner. Echoing, rehearsing, successor completion, keyword
fragments, and immature grammar can be valid when the internal process trace is
plausible.

The basic gate is:

```text
no clear successor virtual-energy peak
  -> echo / rehearse / reread the newest high-energy input

clear successor virtual-energy peak
  -> continue / complete / aggregate predicted language fragments

process anchors and emotion channels
  -> modulate which tendency wins
```

The gate must be based on AP-native process variables, not text routes:

- successor peak strength, margin, and coherence;
- current input real-energy dominance;
- low grasp and evidence gap;
- repetition fatigue and social confusion;
- reward, punishment, correction, and closure history;
- emotion channels such as curiosity, caution, reward tone, and affiliation
  warmth.

Valid infant-stage behavior:

- repeat or partially echo an unfamiliar phrase;
- output high-energy fragments before grammar is mature;
- ask `不懂 / 教我 / 什么` when evidence is weak;
- continue a learned successor when a clear successor peak exists;
- shift tone under fatigue, punishment, recovery, or relationship valence.

Invalid evidence:

- full-sentence answer macros;
- answer table lookup;
- student-side LLM wording;
- hard-coded keyword route;
- mature semantic fabrication, such as pretending to have seen, tasted, or
  known something without memory evidence.

DPP / GL reports should label maturity explicitly:

- `infant_echo_stage`;
- `successor_stage`;
- `keyword_organization_stage`;
- `grammar_refinement_stage`.

Adult-level abilities such as polished self-boundaries, stable autobiographical
self-models, tool-aware explanations, and rich semantic reasoning should be
treated as later-stage targets unless the course explicitly teaches and audits
them.

Detailed reference:

`docs/ColdSave_APV21_LanguageLearning_ImitationSuccessorAggregation_20260609.md`

## 2026-06-10 Addendum: Successor-Peak Gate And Developmental Scoring

When there is no clear successor virtual-energy peak, AP should bias toward echo, rehearsal, or rereading the latest high-energy input. When a clear successor peak exists, AP should bias toward continuation, completion, or keyword aggregation.

This is a developmental gate, not a hard keyword route. In early language stages, short echoes, partial continuations, and child-like "接着说" behavior may pass if the process trace is coherent and the learner is still inside the imitation / successor-learning stage.

Daily dialogue, desktop-pet dialogue, and similar open-ended language tasks should be judged by developmental stage rather than adult semantic polish. For the current DPP / Skill37 line, early imitation and successor learning are valid evidence when the internal process trace is consistent, even if the output is still child-like and not yet fluent.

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
