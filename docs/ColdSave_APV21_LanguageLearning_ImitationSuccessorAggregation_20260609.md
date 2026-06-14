# APV2.1 语言学习底层机制: 模仿、后继预测、叠加抽象与内生范式调制

Date: 2026-06-09
Route: GL / DPP / StrongestNurturingSystem 通用教学协议增补
Status: design freeze for education protocol and cross-thread handoff

## 1. One-Sentence Principle

AP 语言学习不应从固定问答表或整句宏开始, 而应从低粒度模仿、后继预测、多记忆叠加、关键词涌现、内生范式调制和语法细化中逐步长出来。

更短地说:

> 语言先从模仿和后继预测长出来, 再由内生过程锚点决定何时、为何、怎样使用这些语言。

## 2. Why This Matters

DPP-1 live smoke 暴露了一个核心问题: 当前系统已经有一些范式, 比如低把握、重复疲劳、旧焦点干扰、情绪支持、任务压力, 但具体语言材料和范式之间的绑定还不够。结果是它有时知道"应该疑惑"或"应该回忆", 却不知道如何自然地说出来。

这说明后续补习不能只继续添加范式名, 也不能用关键词脚本修补, 而要补一层更基础的语言学习路径:

1. 先听见别人怎么说;
2. 学会照着说;
3. 学会在 A 之后预测 B;
4. 在多种 B 中叠加出高能共同片段;
5. 把这些片段作为可用语言材料;
6. 再由认知感受、情绪慢量、行动反馈和奖惩来决定使用方式。

## 3. Core Mechanism

### 3.1 Echo Imitation

最早期允许 AP 像婴儿一样重复外界短句。这不是最终能力, 但它提供语言动作和感知材料的对应关系。

Example:

```text
User: 你好啊
Teacher target / AP echo: 你好啊
Stored together:
- text::你好啊
- action::type_char(你), action::type_char(好), action::type_char(啊)
- action_feedback::buffer_changed
- reward::echo_success
```

这里的重点不是记住一个固定回答, 而是建立"看到/听到这些字符时, 我能逐字输出相似字符"的行动经验。

### 3.2 Successor Prediction

当 AP 多次看到相邻对话片段时, C / Cn 后继预测会把上一个输入和下一个输出连接起来。

Example:

```text
Episode 1:
User: 你好啊
Other: 你也好

Later:
User: 你好啊
AP predicts: 你也好
```

这不是硬规则 `if input == 你好啊 return 你也好`。正确记录应包括:

- `text::你好啊` as ordinary state-field SA;
- delayed successor packet for `你也好`;
- action trace for output characters;
- reward when the continuation fits;
- punishment or dissonance if the continuation does not fit current context.

### 3.3 Multi-Reply Aggregation

同一个输入可能有多个后继回复。AP 不应该只选一个整句模板, 而应该让多个记忆同时被召回并叠加。

Example training set:

```text
你好啊 -> 你也好
你好啊 -> 好啊
你好啊 -> 你也是
你好啊 -> 你好
```

Next time:

```text
Input: 你好啊
Recalled candidates:
- 你也好
- 好啊
- 你也是
- 你好

High-energy shared fragments:
- 你
- 好
- 你好
```

Possible output:

```text
AP: 你好
```

This output may never have been taught as the single winning template in a given episode. It can emerge because multiple successor memories overlap in the state field and raise the energy of shared fragments.

### 3.4 Keyword Emergence Before Grammar

In early language stages, a full grammatical sentence is not required. If AP can output the high-energy keywords that express its current process, communication has already begun.

Examples:

```text
State: low_grasp + evidence_gap + curiosity
Recalled language fragments: 不懂, 什么, 教我, 这个
Possible early reply: 这个 不懂 教我
```

```text
State: repetition_fatigue + social_confusion
Recalled language fragments: 又, 重复, 为什么, 怪
Possible early reply: 又 重复 为什么
```

```text
State: emotional_support + affiliation_warmth
Recalled language fragments: 我在, 慢慢来, 辛苦了
Possible early reply: 辛苦了 我在
```

The target at this stage is not polished language. The target is that the right words are recalled for the right internal process.

### 3.5 Endogenous Paradigm Modulation

The same external text should not always produce the same reply. Internal state decides how recalled language is used.

Example input:

```text
User: 你好啊
```

Different AP states:

```text
calm + affiliation_warmth:
  AP: 你好

same_input_repetition + fatigue:
  AP: 怎么又是你好

recent_conflict_flashback + guardedness:
  AP: 嗯

low_grasp + evidence_gap:
  AP: 你好啊 是什么意思
```

The input text is the same. The output differs because the state pool contains different cognitive feelings, emotion channels, memory traces, and action feedback histories.

## 4. Six-Stage Language Teaching Ladder

All future GL / DPP language remediation should use this ladder unless a stronger reason is documented.

### Stage 1: Echo Period

Goal: connect perceived language material to low-granularity output actions.

Teacher behavior:

- give short phrases;
- allow AP to echo;
- reward approximate charwise output;
- do not demand semantic correctness yet.

Example curriculum:

```text
你好 -> 你好
好 -> 好
我在 -> 我在
不懂 -> 不懂
为什么 -> 为什么
```

Required trace:

- `type_char` not full-sentence action;
- `read_buffer`;
- `commit_reply`;
- action feedback stored as state-field material.

Graduation:

- AP can reproduce short phrase fragments with low action error;
- no full-sentence macro node was registered.

### Stage 2: Successor Period

Goal: teach that one phrase is often followed by another phrase.

Teacher behavior:

- present paired turns;
- store both input and following reply;
- reward correct continuation;
- include delay and unrelated filler between some pairs to test memory.

Example curriculum:

```text
你好啊 -> 你也好
谢谢你 -> 不客气
我有点难过 -> 我在
这是什么 -> 不懂 教我
```

Graduation:

- AP can recall likely continuation after the first phrase;
- continuation weakens when current internal state conflicts with it.

### Stage 3: Multi-Reply Aggregation Period

Goal: teach several valid continuations for the same or similar input, allowing shared fragments to become high-energy language material.

Teacher behavior:

- do not teach only one reply per prompt;
- teach at least 3 to 5 valid reply variants;
- include positive feedback for several variants, not one golden answer.

Example:

```text
你好啊 -> 你也好
你好啊 -> 好啊
你好啊 -> 你也是
你好啊 -> 嗯 你好
你好呀 -> 你好
```

Expected abstraction:

```text
high-energy fragments: 你, 好, 你好
possible early output: 你好
```

Graduation:

- AP no longer only repeats one memorized sentence;
- AP can emit shared high-energy fragments under a similar prompt;
- reply diversity remains bounded by process state and feedback.

### Stage 4: Process-Paradigm Binding Period

Goal: bind language fragments to internal process anchors, not external keywords.

Teacher behavior:

- teach the same external prompt under different internal states;
- teach different external prompts under the same internal state;
- reward the process-appropriate wording.

Examples:

```text
State: low_grasp + evidence_gap
Inputs:
- 碎银针 是什么
- 羽霜膏 怎么用
- 帮我拍一拍at
Valid fragments:
- 不懂
- 什么
- 教我
- 这个
```

```text
State: repetition_fatigue + social_confusion
Inputs:
- 你好
- 哈哈
- 今天天气真好
Valid fragments:
- 又
- 重复
- 为什么
- 有点怪
```

```text
State: emotional_support + affiliation_warmth
Inputs:
- 我有点烦
- 今天好累
- 找不到了有点担心
Valid fragments:
- 我在
- 慢慢来
- 辛苦了
- 先小步
```

Graduation:

- AP uses similar fragments across different external surfaces when the internal process is similar;
- AP uses different fragments for the same external surface when internal process differs.

### Stage 5: Keyword Organization Period

Goal: turn high-energy fragments into a short communicative draft.

Teacher behavior:

- accept keyword-like output if process-appropriate;
- reward concise but relevant combinations;
- punish irrelevant repetition or old-focus pollution;
- use readback and revision.

Examples:

```text
User: 那是什么来着
State: recent_episode_subject_recall + missing_evidence_low
Candidate fragments: 仓鼠, 刚才, 想起
Acceptable early reply: 仓鼠 想起 刚才
Better later reply: 刚才说的是仓鼠
```

```text
User: 我一直重复你好
State: repetition_fatigue high
Candidate fragments: 又, 重复, 为什么, 有点怪
Acceptable early reply: 又 重复 为什么
Better later reply: 怎么又重复, 有点怪
```

Graduation:

- AP can select process-relevant fragments;
- AP can avoid using recently fatigued fragments unless they remain necessary;
- AP can revise after reread if draft does not fit current question.

### Stage 6: Grammar and Style Refinement Period

Goal: make keyword drafts fluent without losing process grounding.

Teacher behavior:

- teach particles, word order, politeness, tone and continuation;
- reward naturalness only after process correctness is satisfied;
- keep student-side no LLM in teacher-off tests.

Example refinement:

```text
Keyword draft: 仓鼠 想起 刚才
Refined: 我想起来了, 刚才说的是仓鼠。
```

```text
Keyword draft: 又 重复 为什么
Refined: 你怎么又重复这个呀, 是想测试我吗?
```

Graduation:

- AP keeps the same process explanation before and after grammar refinement;
- fluency does not come from an LLM student or a full-sentence answer table.

## 5. General Remediation Rule For DPP-1 v0.3

Every failed live case should be remediated through the six stages:

1. Teach echo fragments relevant to the case.
2. Teach successor pairs.
3. Teach multiple valid replies for the same or similar prompt.
4. Bind fragments to endogenous process anchors.
5. Test keyword organization under teacher-off.
6. Only then refine grammar.

The case / paradigm is not considered learned until Stage 5 passes. A polished sentence produced by a shortcut does not count.

## 6. DPP-1 v0.3 Remediation Mapping

### 6.1 Unknown Question vs Teaching Relation

Failure observed:

```text
User: 你知道什么是 碎银针 吗
Bad behavior: treated as explanation relation and replied with remembered-looking fragment.
```

Six-stage plan:

- Stage 1 echo fragments: `不懂`, `什么`, `教我`, `知道`, `吗`.
- Stage 2 successor pairs:
  - `什么是 X` -> `X 不懂 教我`;
  - `你知道 X 吗` -> `X 不懂`;
  - `X 是 Y` -> `X Y 记一点`.
- Stage 3 multiple replies:
  - `X 不懂 教我`;
  - `这个 不太懂`;
  - `X 是什么 教我`;
  - `先给我例子`.
- Stage 4 process binding:
  - low B/C support + evidence gap -> ask / low confidence;
  - current sentence with unsupported relation tail -> do not bind as fact unless teaching support, reward, or later verification exists.
- Stage 5 keyword organization:
  - valid: `碎银针 不懂 教我`;
  - invalid: `你知道什 碎银针 记一点`.
- Stage 6 grammar:
  - `碎银针我还不懂, 你教我一下。`

Ablation:

- Disable evidence-gap feeling: AP should over-bind unknown questions as facts.
- Disable successor teaching relation support: AP should fail to learn after explicit explanation.

### 6.2 Near-Repetition Fatigue

Failure observed:

```text
今天天气真好
今天天气真好
今天气真好
今天天气真好
```

The slightly changed third sentence reset fatigue.

Six-stage plan:

- Stage 1 echo: `重复`, `又`, `为什么`, `有点怪`, `天气真好`.
- Stage 2 successor:
  - repeated same shape -> `又一次`;
  - repeated after variation -> `还是这个`;
  - repeated many times -> `为什么重复`.
- Stage 3 multiple replies:
  - `又一次 有点怪`;
  - `怎么又是这个`;
  - `为什么重复`;
  - `你在测试我吗`.
- Stage 4 process binding:
  - similarity of text shape, not exact string;
  - expected topic progression failed;
  - same-output fatigue accumulates slowly.
- Stage 5 keyword organization:
  - valid: `又 重复 为什么`;
  - invalid: reset to warm greeting every time.
- Stage 6 grammar:
  - `怎么又说这个, 有点怪。`

Ablation:

- Disable approximate-shape repetition: near-duplicates should fail.
- Disable fatigue slow channel: AP should keep replying warmly without growing confusion.

### 6.3 Autobiographical Episode Summary

Failure observed:

```text
User: 你昨天干了什么 说看
User: 然后呢
User: 还有吗
```

Current system lacks real episode peaks and narrative closure.

Six-stage plan:

- Stage 1 echo scene fragments: `昨天`, `去了`, `看到`, `买了`, `回来`, `没了`.
- Stage 2 successor:
  - scene whole -> first peak;
  - first peak -> next temporal peak;
  - last peak -> closure.
- Stage 3 multiple summaries for one episode:
  - `昨天 去集市`;
  - `集市 很长`;
  - `看到 花`;
  - `买 小吃 回来`.
- Stage 4 process binding:
  - expression drive;
  - scene whole impression;
  - temporal successor pull;
  - already-said fatigue;
  - narrative gap remaining / closure.
- Stage 5 keyword organization:
  - first turn: overall scene or highest peak;
  - second turn: next unsaid peak;
  - third turn: close if no peak remains.
- Stage 6 grammar:
  - `昨天去了集市, 走了很久, 还看到卖花的, 最后买了点小吃回来。`

Ablation:

- Disable temporal successor pull: order degrades.
- Disable already-said fatigue: repeats same peak.
- Disable narrative closure: rambles or refuses to close.

### 6.4 Relational Valence And Recovery

Failure observed:

```text
User: 你今天回答得好慢 有点烦
User: 算了 不怪你
User: 我们聊点别的吧
```

Current system treated negative affect mostly as ordinary content, then echoed it back.

Six-stage plan:

- Stage 1 echo fragments: `有点烦`, `不怪你`, `没事`, `我会注意`, `聊点别的`.
- Stage 2 successor:
  - negative feedback -> cautious apology / lower warmth;
  - softening feedback -> relief / recovery;
  - topic shift -> gentle continuation.
- Stage 3 multiple replies:
  - `我会注意`;
  - `有点抱歉`;
  - `那先慢点`;
  - `好 聊别的`.
- Stage 4 process binding:
  - punishment valence;
  - relational conflict flashback;
  - affiliation baseline;
  - reconciliation decay;
  - old negative trace as modulation, not direct reply content.
- Stage 5 keyword organization:
  - valid after negative feedback: `抱歉 我会注意`;
  - valid after softening: `好 不怪我 松一点`;
  - invalid: echo `有点烦` as if it were the thing to remember and say.
- Stage 6 grammar:
  - `好, 我会注意。那我们聊点别的吧。`

Ablation:

- Disable negative valence channel: no guardedness or apology.
- Disable reconciliation decay: AP stays cold after user softens.
- Disable old-trace output guard: AP echoes negative phrase into later replies.

## 7. Course Design Requirements

For each sentence / scene / paradigm, teaching must include more than one valid reply.

Minimum recommendation:

- at least 3 reply variants per common input;
- at least 3 different external inputs for the same internal process;
- at least 2 different internal states for the same external input;
- at least 1 delayed-recall test;
- at least 1 repetition/fatigue test when dialogue continuity is involved;
- at least 1 no-evidence honesty test.

Example matrix:

| External input | Internal process | Reply variants |
| --- | --- | --- |
| 你好 | calm/warmth | 你好; 嗯 你好; 我在 |
| 你好 | repetition fatigue | 又是你好; 为什么重复; 有点怪 |
| 你好 | recent conflict | 嗯; 先别闹; 还在气 |
| 陌生词是什么 | low grasp/evidence gap | 不懂 教我; 这个什么; 给例子 |

## 8. Forbidden Shortcuts

Do not use:

- keyword route: `if text contains 你好`;
- regex answer extraction that directly fills reply;
- one action node for a full reply sentence;
- answer table keyed by prompt;
- hidden LLM student reply;
- fake feeling labels such as `question_marker` or `teaching_sentence` as AP-native process feelings;
- live failure patch by adding a case-specific branch.

Allowed:

- teacher materials as ordinary state-field SA;
- LLM teacher as curriculum generator and post-commit judge;
- low-granularity `type_char`, `read_buffer`, `erase_char`, `commit_reply`;
- B/C/Cn successor memories;
- cognitive feelings, emotion channels, timefelt, action feedback, reward / punishment;
- soft biases that can be ablated.

## 9. Evidence Standard

A language remediation result should report:

- `standard_teacher_protocol_loaded=true`;
- `language_learning_ladder_loaded=true`;
- `student_side_llm=false`;
- `full_sentence_action=false`;
- `answer_table_lookup=false`;
- `multi_reply_variants_per_prompt >= 3` where applicable;
- `process_paradigm_binding_tested=true`;
- `keyword_organization_stage_passed=true`;
- `teacher_off_or_feedback_only_test_passed=true`;
- ablation results for at least the most relevant anchor.

## 10. Paper Relevance

This principle helps the paper make a stronger claim without overclaiming:

- AP does not need internet-scale language pretraining to demonstrate local language learning.
- Local language ability can grow from process traces, successor prediction, overlapping memory, and low-granularity action feedback.
- Open-world generalization is not merely statistical phrase matching; it is the reuse of stable endogenous process anchors over changing external text.
- Scaling remains useful for vocabulary and coverage, but it is not the sole source of generalization in this route.

Evidence should be written as Controlled AP/GL until the same mechanism is connected to audited AP-Core runtime traces.

## 11. 2026-06-09 Update: Successor-Peak Gating And Infant-Stage Scoring

The DPP/Skill37 strict30 pause made one theory point clearer: early AP dialogue should not be scored as adult semantic reasoning. At the current GL/DPP stage, AP is closer to a 1-2 year old language learner. Therefore, echoing, rehearsing, successor completion, keyword fragments, and immature grammar can be valid if the process trace is plausible.

The central gating rule is:

```text
if no clear successor virtual-energy peak exists:
    favor echo / rehearse / reread the newest high-energy input
else:
    favor successor continuation / completion / keyword aggregation

then cognitive feelings, emotion channels, reward/punishment, fatigue,
relationship valence, risk pressure, and current task pressure modulate
which tendency wins.
```

This is not a keyword route. The gate is decided by the shape of the AP internal state field:

- `successor_peak_strength`: how much one or a few predicted successor objects stand above the field;
- `successor_peak_margin`: how far the best successor is above competing successors;
- `successor_peak_coherence`: whether recalled successor fragments agree with each other;
- `current_input_real_energy`: whether the latest external input is still the strongest real-energy object;
- `low_grasp` / `evidence_gap`: whether AP lacks enough support to continue;
- `fatigue_from_repetition`: whether echoing the same material has become costly;
- `reward_tone` / `punishment_pressure`: whether prior continuations were reinforced or punished.

### 11.1 Echo/Rehearsal Is A Valid Early Strategy

When AP hears an unfamiliar or under-learned phrase, it may repeat the phrase or high-energy fragments:

```text
User: 银子是谁
Early AP: 银子 谁
```

This should not automatically fail. It is valid if the trace shows:

- high current input real energy;
- weak or flat successor virtual-energy peaks;
- low grasp or evidence gap;
- low action error in reproducing fragments;
- no hidden answer table or full-sentence macro.

For a young system, "念叨" is an exploration action. It keeps the object active, raises its chance of deeper recall, and creates more co-occurrence snapshots for later learning.

### 11.2 Successor Completion Appears After Repeated Pairing

After repeated pairings:

```text
你好啊 -> 你也好
你好啊 -> 好啊
你好啊 -> 你也是
```

the next `你好啊` may produce:

```text
AP: 你好
```

or:

```text
AP: 你也好
```

The first is compressed keyword aggregation. The second is successor completion. Both can be valid depending on the successor peak and context.

### 11.3 Multiple Similar Successors Should Produce Keywords Before Grammar

When many successor candidates have similar energy, AP may not have one stable full sentence. It can still output the overlapping high-energy fragments:

```text
Candidates:
- 你也好
- 你好
- 好啊
- 你也是

Shared high-energy fragments:
- 你
- 好
- 你好

Early AP: 你好
```

This is the bridge from imitation to abstraction. The teacher should not replace it with a full answer template.

### 11.4 Scoring Must Be Developmental

For DPP/GL dialogue tests, scoring should report the maturity level:

- `infant_echo_stage`: repeats salient fragments, low grammar, valid if process trace fits;
- `successor_stage`: completes common continuations, may overgeneralize;
- `keyword_organization_stage`: selects process-relevant fragments across contexts;
- `grammar_refinement_stage`: produces stable fluent sentences without hidden LLM/template support.

At infant stage, pass criteria are:

- process anchor is appropriate for the situation;
- cognitive feelings and emotions move in the expected direction;
- reply fragments are locally related to the current input or recalled successor;
- no mature semantic claim is fabricated;
- correction/reward/punishment can alter later competition;
- repeated input causes repetition fatigue or social confusion over time.

Adult-level expectations such as fully knowing whether AP has "seen" something, giving polished self-boundaries, or producing mature explanations should be marked as later-stage remedial targets, not automatic infant-stage failures.

### 11.5 Teaching Implication

For every scene taught in DPP/GL:

1. Teach short echo fragments first.
2. Teach several successor pairs, not one answer.
3. Teach multiple reply variants so overlapping fragments can emerge.
4. Bind those fragments to process anchors.
5. Test whether AP can produce reasonable keyword fragments under teacher-off or feedback-only conditions.
6. Only then refine grammar and style.

This update should be used by FeedbackOverride-1, PersistenceReload-1, NegativeFeedback-Ablation-1, and any future live fresh 30/100/300 run.
