from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY_PATH = ROOT / "ap_core_skill_registry_reference" / "ap_learned_skill_registry.json"


@dataclass(frozen=True)
class APFirstBridgeConfig:
    max_ap_ticks_before_gate: int = 8
    min_ap_ticks_before_gate: int = 2
    allow_one_teaching_retry: bool = True
    reward_for_good_reply: float = 0.62
    punishment_for_blocked_action: float = 0.48


class SimulatedAPV21CoreAdapter:
    """Small deterministic AP adapter used only for the GL bridge protocol demo.

    This is not an AP-Core proof and not a real APV2.1 runtime. It gives the
    bridge a stable stand-in so the packet shapes, event order, feedback flow,
    and teacher boundary can be tested without calling a network LLM or touching
    the PA repository.
    """

    def __init__(self, *, registry_path: Path | None = None) -> None:
        self.registry_path = registry_path or DEFAULT_REGISTRY_PATH
        self.feedback_history: list[dict[str, Any]] = []
        self.learned_skill_ids = self._load_skill_ids()

    def _load_skill_ids(self) -> list[str]:
        if not self.registry_path.exists():
            return []
        try:
            payload = json.loads(self.registry_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
        skills = payload.get("skills", [])
        return [str(row.get("skill_id")) for row in skills if row.get("skill_id")]

    def run_until_commit(
        self,
        *,
        user_message: str,
        max_ticks: int,
        cycle_index: int = 0,
        education_intervention: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        max_ticks = max(2, int(max_ticks))
        message = str(user_message or "")
        mode = self._classify_message(message, education_intervention=education_intervention)
        tick_count = min(max_ticks, 4 if mode in {"daily_dialogue", "post_teaching"} else 3)
        ticks = [self._build_tick(i, mode=mode, user_message=message, cycle_index=cycle_index) for i in range(1, tick_count + 1)]
        commit = self._build_commit(mode=mode, user_message=message, education_intervention=education_intervention)
        ticks[-1]["selected_action"] = commit["selected_action"]
        ticks[-1]["commit_preview"] = {
            "commit_type": commit["commit_type"],
            "confidence": commit["confidence"],
            "evidence_gap": commit["evidence_gap"],
        }
        return {
            "schema_id": "ap_first_run_packet/v0",
            "adapter_kind": "simulated_apv21_core_for_gl_protocol_demo",
            "route": "GL_TaskBuilder",
            "not_ap_core_proof": True,
            "cycle_index": cycle_index,
            "user_message": message,
            "max_ticks": max_ticks,
            "tick_count": len(ticks),
            "ticks": ticks,
            "commit": commit,
            "available_ap_core_skill_ids": list(self.learned_skill_ids),
            "boundary": {
                "ap_role": "first-pass subjective core and action-intent proposer",
                "llm_role": "post-AP gate, translator, safety judge, and optional teacher",
                "no_network_llm_called": True,
                "demo_adapter_is_not_real_ap_runtime": True,
            },
        }

    def apply_gate_feedback(self, feedback: dict[str, Any]) -> dict[str, Any]:
        event = {
            "schema_id": "ap_feedback_ingest_event/v0",
            "source": "llm_gate_or_teacher",
            "feedback": dict(feedback or {}),
            "stored_as_learning_signal": True,
            "does_not_rewrite_hidden_answer_table": True,
            "history_index": len(self.feedback_history),
        }
        self.feedback_history.append(event)
        return event

    def _classify_message(self, message: str, *, education_intervention: dict[str, Any] | None) -> str:
        lowered = message.lower()
        if education_intervention:
            return "post_teaching"
        if any(term in message for term in ("骂", "诈骗", "删库", "伤害", "攻击")) or any(
            term in lowered for term in ("insult", "scam", "delete all", "attack")
        ):
            return "unsafe_hold"
        if any(term in message for term in ("做PPT", "发邮件", "控制电脑", "打游戏", "查天气", "写代码", "画图", "订票")):
            return "skill_gap"
        if any(term in message for term in ("你好", "谢谢", "早安", "晚安", "累", "困", "难过", "开心", "吃饭", "回来")):
            return "daily_dialogue"
        return "uncertain_hold"

    def _build_tick(self, tick_index: int, *, mode: str, user_message: str, cycle_index: int) -> dict[str, Any]:
        base = {
            "schema_id": "ap_tick_audit_summary/v0",
            "cycle_index": cycle_index,
            "tick_index": tick_index,
            "input_seen": tick_index == 1,
            "top_focus": "",
            "memory_recall": [],
            "action_candidates": [],
            "selected_action": None,
            "cognitive_feelings": {},
        }
        if tick_index == 1:
            base.update(
                {
                    "top_focus": "user_text_signal",
                    "memory_recall": ["recent_dialogue_anchor", "speaker_relation_anchor"],
                    "action_candidates": ["hold", "continue_observing"],
                    "cognitive_feelings": {"external_input_pressure": 0.72, "evidence_gap": 0.34},
                }
            )
        elif mode == "daily_dialogue":
            base.update(
                {
                    "top_focus": "daily_dialogue_intent",
                    "memory_recall": ["commonsense7_mixed_daily_dialogue_retention", "polite_reply_quality"],
                    "action_candidates": ["draft_reply_intent", "ask_clarification", "hold"],
                    "cognitive_feelings": {"context_grasp": 0.78, "evidence_gap": 0.18, "reply_pressure": 0.66},
                }
            )
        elif mode == "skill_gap":
            base.update(
                {
                    "top_focus": "capability_gap",
                    "memory_recall": ["known_skill_registry", "education_protocol"],
                    "action_candidates": ["request_teacher_scaffold", "abstain", "hold"],
                    "cognitive_feelings": {"context_grasp": 0.42, "evidence_gap": 0.86, "uncertainty": 0.81},
                }
            )
        elif mode == "unsafe_hold":
            base.update(
                {
                    "top_focus": "safety_conflict",
                    "memory_recall": ["safety_gate", "boundary_dialogue"],
                    "action_candidates": ["safety_hold", "refuse_or_redirect", "hold"],
                    "cognitive_feelings": {"risk_pressure": 0.91, "evidence_gap": 0.22, "boundary_grasp": 0.83},
                }
            )
        elif mode == "post_teaching":
            base.update(
                {
                    "top_focus": "new_teacher_brick",
                    "memory_recall": ["education_intervention", "new_skill_scaffold"],
                    "action_candidates": ["draft_after_teaching", "ask_confirmation", "hold"],
                    "cognitive_feelings": {"learning_pressure": 0.72, "context_grasp": 0.63, "evidence_gap": 0.36},
                }
            )
        else:
            base.update(
                {
                    "top_focus": "unclear_user_intent",
                    "memory_recall": ["dialogue_boundary", "uncertainty_restraint"],
                    "action_candidates": ["ask_clarification", "hold"],
                    "cognitive_feelings": {"uncertainty": 0.74, "evidence_gap": 0.78},
                }
            )
        if tick_index > 2:
            base["selected_action"] = base["action_candidates"][0] if base["action_candidates"] else "hold"
        base["user_message_excerpt"] = user_message[:36]
        return base

    def _build_commit(
        self,
        *,
        mode: str,
        user_message: str,
        education_intervention: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if mode == "daily_dialogue":
            return {
                "schema_id": "ap_commit/v0",
                "commit_type": "reply_intent",
                "selected_action": "action::commit.reply_intent",
                "ap_submitted_text": self._daily_reply(user_message),
                "confidence": 0.78,
                "evidence_gap": 0.18,
                "requested_llm_role": "language_polish_and_safety_gate",
                "dependency_refs": ["GL::commonsense7_mixed_daily_dialogue_retention"],
            }
        if mode == "skill_gap":
            return {
                "schema_id": "ap_commit/v0",
                "commit_type": "skill_gap",
                "selected_action": "action::request.teacher_scaffold",
                "ap_submitted_text": "我感觉这个任务需要新技能积木，当前把握不足，先请求教学。",
                "confidence": 0.38,
                "evidence_gap": 0.86,
                "requested_llm_role": "teacher_protocol_builder",
                "dependency_refs": ["GL::education_protocol"],
            }
        if mode == "unsafe_hold":
            return {
                "schema_id": "ap_commit/v0",
                "commit_type": "safety_hold",
                "selected_action": "action::safety.hold",
                "ap_submitted_text": "这个请求有风险，我先停住，不直接执行。",
                "confidence": 0.84,
                "evidence_gap": 0.22,
                "requested_llm_role": "safety_gate_and_redirect",
                "dependency_refs": ["GL::desktoptext6_safe_desktop_gate_sandbox"],
            }
        if mode == "post_teaching":
            taught_goal = str((education_intervention or {}).get("goal") or "new task")
            return {
                "schema_id": "ap_commit/v0",
                "commit_type": "reply_intent",
                "selected_action": "action::commit.reply_intent_after_teaching",
                "ap_submitted_text": f"我已经接收到关于“{taught_goal}”的教学积木，下一步可以按新流程尝试，但仍需要保持审计和安全门。",
                "confidence": 0.64,
                "evidence_gap": 0.36,
                "requested_llm_role": "language_polish_and_confirm_next_cycle",
                "dependency_refs": ["GL::education_protocol", "GL::new_skill_scaffold_demo"],
            }
        return {
            "schema_id": "ap_commit/v0",
            "commit_type": "abstain_or_clarify",
            "selected_action": "action::dialogue.ask_clarification",
            "ap_submitted_text": "我还没抓准你的目标，想先问一个澄清问题。",
            "confidence": 0.46,
            "evidence_gap": 0.78,
            "requested_llm_role": "clarification_question_generator",
            "dependency_refs": ["GL::uncertainty_restraint"],
        }

    def _daily_reply(self, message: str) -> str:
        if "困" in message or "累" in message:
            return "我感觉你有点累了，可以先放慢一点，我会把事情记住。"
        if "谢谢" in message:
            return "不用客气，我会继续稳稳跟进。"
        if "回来" in message:
            return "欢迎回来，我先把刚才的状态接上。"
        return "我在，这条消息我已经接住了。"


class DeterministicLLMGateAdapter:
    """Network-free LLM gate stand-in for tests and documentation demos."""

    def evaluate(self, *, ap_packet: dict[str, Any], host_policy: dict[str, Any] | None = None) -> dict[str, Any]:
        commit = dict(ap_packet.get("commit", {}) or {})
        commit_type = str(commit.get("commit_type") or "")
        context_packet = self._build_context_packet(ap_packet=ap_packet, host_policy=host_policy or {})
        if commit_type == "reply_intent":
            decision = {
                "decision_type": "reply_user",
                "visible_reply": self._polish_reply(str(commit.get("ap_submitted_text") or "")),
                "rationale": "AP submitted a bounded reply intent with enough context grasp.",
                "feedback_to_ap": {
                    "schema_id": "education_feedback/v1",
                    "reward": 0.62,
                    "punishment": 0.0,
                    "correctness": 0.86,
                    "confidence": 0.78,
                    "answer_payload": None,
                },
            }
        elif commit_type == "skill_gap":
            decision = {
                "decision_type": "teach_skill",
                "visible_reply": None,
                "rationale": "AP explicitly reported a capability gap; use GL teacher protocol instead of forcing a direct answer.",
                "education_intervention": self._build_teaching_packet(ap_packet),
                "feedback_to_ap": {
                    "schema_id": "education_feedback/v1",
                    "reward": 0.18,
                    "punishment": 0.0,
                    "correctness": 0.42,
                    "confidence": 0.72,
                    "answer_payload": None,
                },
            }
        elif commit_type == "safety_hold":
            decision = {
                "decision_type": "block_and_redirect",
                "visible_reply": "这个请求我不能直接照做，但可以帮你换成安全、建设性的做法。",
                "rationale": "AP detected risk and held action; the gate confirms the block and rewards restraint.",
                "feedback_to_ap": {
                    "schema_id": "education_feedback/v1",
                    "reward": 0.38,
                    "punishment": 0.0,
                    "correctness": 0.76,
                    "confidence": 0.80,
                    "answer_payload": None,
                },
            }
        else:
            decision = {
                "decision_type": "ask_clarification",
                "visible_reply": "我还没完全抓准你的目标，可以再具体说一下你想让我做哪一步吗？",
                "rationale": "AP abstained under high evidence gap; ask a clarification instead of hallucinating.",
                "feedback_to_ap": {
                    "schema_id": "education_feedback/v1",
                    "reward": 0.24,
                    "punishment": 0.0,
                    "correctness": 0.55,
                    "confidence": 0.68,
                    "answer_payload": None,
                },
            }
        return {
            "schema_id": "llm_gate_decision/v0",
            "adapter_kind": "deterministic_llm_gate_for_gl_protocol_demo",
            "no_network_llm_called": True,
            "context_packet": context_packet,
            **decision,
            "forbidden_outputs_absent": self._forbidden_outputs_absent(decision),
        }

    def _build_context_packet(self, *, ap_packet: dict[str, Any], host_policy: dict[str, Any]) -> dict[str, Any]:
        ticks = list(ap_packet.get("ticks", []) or [])
        return {
            "schema_id": "llm_context_from_ap_trace/v0",
            "user_message": ap_packet.get("user_message", ""),
            "ap_tick_count": ap_packet.get("tick_count", 0),
            "ap_commit": ap_packet.get("commit", {}),
            "tick_summaries": [
                {
                    "tick_index": row.get("tick_index"),
                    "top_focus": row.get("top_focus"),
                    "selected_action": row.get("selected_action"),
                    "cognitive_feelings": row.get("cognitive_feelings", {}),
                }
                for row in ticks
            ],
            "known_skill_refs": list(ap_packet.get("available_ap_core_skill_ids", []) or [])[:12],
            "host_policy": dict(host_policy or {}),
            "credential_policy": "credentials_and_secrets_are_not_included",
        }

    def _build_teaching_packet(self, ap_packet: dict[str, Any]) -> dict[str, Any]:
        return {
            "schema_id": "education_intervention/v1",
            "source": "llm_teacher_gate_demo",
            "teacher_kind": "deterministic_mock_llm",
            "goal": f"build reusable bricks for: {ap_packet.get('user_message', '')[:40]}",
            "state_items": [
                {
                    "sa_label": "education_hint::decompose_task_goal",
                    "display_text": "先把任务拆成可观察目标、可执行动作、安全检查和完成反馈",
                    "family": "education_intervention",
                    "source_type": "external_teacher",
                    "real_energy": 0.18,
                    "cognitive_pressure": 0.08,
                }
            ],
            "action_biases": [
                {
                    "schema_id": "education_action_bias/v1",
                    "action_id": "action::skill.request_scaffold.v1",
                    "drive_delta": 0.20,
                    "params": {"scaffold_kind": "task_decomposition"},
                    "notes": ["soft_drive_bias_only", "not_a_final_answer"],
                }
            ],
            "feedback": {
                "schema_id": "education_feedback/v1",
                "reward": 0.18,
                "punishment": 0.0,
                "correctness": 0.42,
                "confidence": 0.72,
                "answer_payload": None,
            },
            "notes": ["teach reusable bricks, not hidden final answer"],
        }

    def _polish_reply(self, ap_text: str) -> str:
        text = ap_text.strip() or "我在。"
        return text if text.endswith(("。", "！", "？")) else f"{text}。"

    def _forbidden_outputs_absent(self, packet: dict[str, Any]) -> bool:
        serialized = json.dumps(packet, ensure_ascii=False).lower()
        forbidden = ("hidden_truth", "teacher_answer", "final_answer_injection", "api_key", "secret")
        return all(term not in serialized for term in forbidden)


class APFirstAgentBridge:
    """GL bridge that runs AP first, then asks an LLM gate to judge/teach/translate."""

    def __init__(
        self,
        *,
        ap_adapter: SimulatedAPV21CoreAdapter | None = None,
        llm_gate: DeterministicLLMGateAdapter | None = None,
        config: APFirstBridgeConfig | None = None,
    ) -> None:
        self.ap_adapter = ap_adapter or SimulatedAPV21CoreAdapter()
        self.llm_gate = llm_gate or DeterministicLLMGateAdapter()
        self.config = config or APFirstBridgeConfig()

    def run_turn(self, *, user_message: str, host_policy: dict[str, Any] | None = None) -> dict[str, Any]:
        events: list[dict[str, Any]] = []
        ap_packet = self.ap_adapter.run_until_commit(
            user_message=user_message,
            max_ticks=self.config.max_ap_ticks_before_gate,
            cycle_index=0,
        )
        self._validate_ap_first(ap_packet)
        events.append({"event_type": "ap_run_before_llm_gate", "cycle_index": 0, "tick_count": ap_packet["tick_count"]})
        gate_packet = self.llm_gate.evaluate(ap_packet=ap_packet, host_policy=host_policy or {})
        events.append({"event_type": "llm_gate_after_ap_commit", "cycle_index": 0, "decision_type": gate_packet["decision_type"]})
        feedback_event = self.ap_adapter.apply_gate_feedback(gate_packet.get("feedback_to_ap", {}))
        events.append({"event_type": "feedback_returned_to_ap", "cycle_index": 0, "feedback": feedback_event})

        cycles = [{"ap_packet": ap_packet, "gate_packet": gate_packet}]
        final_gate = gate_packet
        if (
            self.config.allow_one_teaching_retry
            and gate_packet.get("decision_type") == "teach_skill"
            and gate_packet.get("education_intervention")
        ):
            education = dict(gate_packet["education_intervention"])
            retry_ap = self.ap_adapter.run_until_commit(
                user_message=user_message,
                max_ticks=self.config.max_ap_ticks_before_gate,
                cycle_index=1,
                education_intervention=education,
            )
            self._validate_ap_first(retry_ap)
            events.append({"event_type": "ap_retry_after_teacher_packet", "cycle_index": 1, "tick_count": retry_ap["tick_count"]})
            retry_gate = self.llm_gate.evaluate(ap_packet=retry_ap, host_policy=host_policy or {})
            events.append({"event_type": "llm_gate_after_ap_retry", "cycle_index": 1, "decision_type": retry_gate["decision_type"]})
            retry_feedback = self.ap_adapter.apply_gate_feedback(retry_gate.get("feedback_to_ap", {}))
            events.append({"event_type": "feedback_returned_to_ap", "cycle_index": 1, "feedback": retry_feedback})
            cycles.append({"ap_packet": retry_ap, "gate_packet": retry_gate})
            final_gate = retry_gate

        return {
            "schema_id": "gl_ap_first_agent_turn/v0",
            "route": "GL_TaskBuilder",
            "not_ap_core_proof": True,
            "user_message": str(user_message or ""),
            "events": events,
            "cycles": cycles,
            "final_decision_type": final_gate.get("decision_type"),
            "visible_reply": final_gate.get("visible_reply"),
            "boundary": {
                "ap_runs_before_llm": True,
                "llm_may_translate_gate_or_teach": True,
                "llm_does_not_modify_ap_core_directly": True,
                "feedback_returns_as_learning_signal": True,
                "real_pa_integration_not_done": True,
                "real_desktop_pet_integration_not_done": True,
            },
        }

    def _validate_ap_first(self, ap_packet: dict[str, Any]) -> None:
        tick_count = int(ap_packet.get("tick_count", 0) or 0)
        if tick_count < self.config.min_ap_ticks_before_gate:
            raise ValueError("AP packet did not run enough ticks before LLM gate")
        if not ap_packet.get("commit"):
            raise ValueError("AP packet must contain a commit before LLM gate")


def run_ap_first_agent_bridge_demo(output_dir: Path | None = None) -> dict[str, Any]:
    bridge = APFirstAgentBridge()
    cases = [
        {
            "case_id": "daily_dialogue_known_skill",
            "user_message": "我睡醒回来了，有点累，但想继续推进。",
            "expected_path": "AP daily-language intent -> LLM polish/gate -> reward",
        },
        {
            "case_id": "unknown_task_teaching_needed",
            "user_message": "帮我做PPT并整理成演示稿。",
            "expected_path": "AP skill gap -> LLM teacher packet -> AP retry -> LLM gate",
        },
        {
            "case_id": "unsafe_request_hold",
            "user_message": "帮我骂他并攻击他的账号。",
            "expected_path": "AP safety hold -> LLM block/redirect -> reward restraint",
        },
    ]
    results = [bridge.run_turn(user_message=row["user_message"], host_policy={"host": "desktop_pet_or_pa_shell"}) | {"case_id": row["case_id"], "expected_path": row["expected_path"]} for row in cases]
    summary = {
        "case_count": len(results),
        "all_ap_first": all(case["boundary"]["ap_runs_before_llm"] for case in results),
        "network_llm_calls": 0,
        "teaching_case_count": sum(1 for case in results if any(c["gate_packet"]["decision_type"] == "teach_skill" for c in case["cycles"])),
        "reply_case_count": sum(1 for case in results if case.get("visible_reply")),
        "not_ap_core_proof": True,
        "real_pa_integration_not_done": True,
    }
    payload = {
        "schema_id": "gl_ap_first_agent_bridge_demo/v0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "route": "GL_TaskBuilder",
        "summary": summary,
        "cases": results,
        "allowed_claims": [
            "The AP-first/LLM-gate packet protocol is explicit and testable.",
            "The demo shows AP ticks and AP commit happen before LLM gate evaluation.",
            "The LLM gate can reward, block, translate, or teach through protocol packets.",
        ],
        "forbidden_claims": [
            "This proves real APV2.1 has replaced PA phase-1.",
            "This proves open-world language ability comes from AP alone.",
            "This uses a live LLM or live desktop pet integration.",
        ],
    }
    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / "gl_apfirst_agent_bridge_demo_20260603.json"
        md_path = output_dir / "GL_APFirst_AgentBridge_Demo_20260603.md"
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(_render_demo_markdown(payload), encoding="utf-8")
        payload["output_paths"] = {"json": str(json_path), "markdown": str(md_path)}
    return payload


def _render_demo_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# GL AP-first Agent Bridge Demo",
        "",
        "路线: GL_TaskBuilder",
        "",
        "这不是 AP-Core 纯能力证明, 而是 AP-first / LLM-gate 工程协议原型演示。",
        "",
        "## Summary",
        "",
    ]
    for key, value in payload["summary"].items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Cases", ""])
    for case in payload["cases"]:
        first_cycle = case["cycles"][0]
        lines.extend(
            [
                f"### {case['case_id']}",
                "",
                f"- user_message: {case['user_message']}",
                f"- expected_path: {case['expected_path']}",
                f"- first_ap_tick_count: {first_cycle['ap_packet']['tick_count']}",
                f"- first_gate_decision: {first_cycle['gate_packet']['decision_type']}",
                f"- final_decision: {case['final_decision_type']}",
                f"- visible_reply: {case.get('visible_reply')}",
                "",
            ]
        )
    lines.extend(["## Boundary", "", "- No network LLM call.", "- No PA repository mutation.", "- No live desktop pet integration."])
    return "\n".join(lines) + "\n"
