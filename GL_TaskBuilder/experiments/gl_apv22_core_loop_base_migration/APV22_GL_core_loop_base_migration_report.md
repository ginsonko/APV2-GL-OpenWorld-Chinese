# GL APV2.2 Core-Loop Base Migration Report

- generated_at: `2026-06-11T02:54:57`
- schema_id: `gl_apv22_core_loop_base_migration/v1`
- passed: `True`
- migration_check_pass: `9`
- migration_check_fail: `0`
- GL learning validation done: `False`
- AP-Core proof claimed by GL: `False`

## Scope

This artifact imports the APV2.2 core-loop base into the GL experiment environment.
It does not run Skill37 live training and does not claim GL learning maturity.

## Checks

### APCoreAcceptanceImport-GL

- verdict: `pass`
- design: GL can import and rerun the APV2.2 AP-Core acceptance suite.

### FeedbackRepairState-GL

- verdict: `pass`
- design: Punished text is imported as a reward/punishment-derived repair state, not as positive text payload.

### ShortTermSlotPacket-GL

- verdict: `pass`
- design: Tick-level narrative slot packets remain readable from GL through state-pool and memory traces.

### ShortTermSlotSkeletonGuard-GL

- verdict: `pass`
- design: GL imports the latest AP short-term-slot builder: even under low capacity, the packet keeps a bounded narrative skeleton instead of dropping order or continuity channels.

### ResidualBRecall-GL

- verdict: `pass`
- design: One-B-per-round residual recall exposes absorbed and unabsorbed query mass for later learning experiments.

### SuccessorLagShape-GL

- verdict: `pass`
- design: Lag-shaped C/Cn successor prediction remains available for GL successor-stage experiments.

### OpenLoopAblationReference-GL

- verdict: `pass`
- design: GL receives an ablation-ready base; later learning claims still need per-task GL ablations.

### LearningPhaseBlueprint-0-6

- verdict: `pass`
- design: The imported base is mapped to protocol stages before any new GL training run.

### BoundaryGuard-GL

- verdict: `pass`
- design: The migration artifact keeps AP-Core, GL learning validation, and product shell claims separate.

## Phase Blueprint

The next GL work should split learning experiments into these protocol stages:

### Stage 0 - 被动观察 / 社会感知

- purpose: 先验证开放输入作为普通 SA 进入状态池，并通过 short-term slot 形成可读的焦点包。
- minimal_domain: 小范围中文对话观察，先不要求回复正确，只观察主体、顺序、低把握与场景焦点。
- expected_growth: 观察时间更长，回读更多，能保留主体和顺序粗印象。
- failure_boundary: 如果外部文本直接触发最终回复或动作，就不是 Stage 0 学习证据。

### Stage 1 - Echo Imitation

- purpose: 验证看到或听到的材料能绑定到低粒度动作，而不是整句动作宏。
- minimal_domain: 2-4 字中文短片段复述、未知词词面复述。
- expected_growth: 先能复现局部片段，错误后出现修订机会，而不是直接生成成熟解释。
- failure_boundary: 整句一次性提交、答案表命中或 regex route 均判为失败。

### Stage 2 - Successor Prediction

- purpose: 验证前件到后件的 C/Cn 后继压力，并观察 lag-shaped successor 是否产生近后继峰。
- minimal_domain: 问候后继、用户教学后继、短问短答后继。
- expected_growth: 同一前件多次出现后，后继 family 稳定抬升；Δt=1 比远后继更强。
- failure_boundary: 只记住一条黄金答案但没有后继分布，不能算通过。

### Stage 3 - Multi-Reply Aggregation

- purpose: 验证同一前件可聚合多个合理后继，重叠片段升能，冲突片段保留竞争。
- minimal_domain: 问候、低把握求教、安静陪伴三类 response family。
- expected_growth: 不再一对一死绑；能看到多个候选 family 的残余竞争。
- failure_boundary: 把 prompt 绑死到单一回复，或把教师句子原文照抄成唯一答案。

### Stage 4 - Process-Paradigm Binding

- purpose: 验证内在认知感受和情绪慢量能调制表达范式，而不是由外部词面硬开关控制。
- minimal_domain: 低把握、重复疲劳、安静陪伴、关系缓和四类状态。
- expected_growth: 同一句外部输入在不同内态下进入不同回复 family；同一内态跨输入复用相近范式。
- failure_boundary: 情绪或认知感受由关键词直接设置，或直接命令最终答案。

### Stage 5 - Keyword Organization

- purpose: 验证早期可迁移材料能组织成短草稿，允许不够流畅但必须过程相关。
- minimal_domain: 未知词、边界诚实、请求补充、低把握修订。
- expected_growth: teacher-off 能输出过程相关关键词，如不懂、教我、这个、再说一下。
- failure_boundary: 只追求成人流畅度却失去过程 anchor，判为过拟合或外部修饰。

### Stage 6 - Grammar and Style Refinement

- purpose: 在保留过程 grounding 的前提下，把关键词草稿修成更自然的中文表达。
- minimal_domain: 短答自然度、低把握求助、轻陪伴、关系语气。
- expected_growth: 表达更自然，但仍能回溯到 SA、B/Cn、感受、反馈和低粒度动作链。
- failure_boundary: 表面成熟但靠答案表、整句宏、学生侧 LLM 或隐藏 solver 生成。

## Boundary

GL 后续仍需按正式学习协议做 teacher-off、cold retest、ablation、no-leakage/no-solver 审计。
继续禁止 answer table、regex route、full-sentence macro、student-side LLM 和 hidden solver。
