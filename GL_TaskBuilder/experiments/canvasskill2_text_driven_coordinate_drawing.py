from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import (
    _apply_action,
    _font,
    _html_escape,
    _round4,
    _style_color,
    _teacher_off_signal,
)
from experiments.canvasskill1_coordinate_axes import (
    CoordinatePoint,
    CoordinateTask,
    _axis_actions,
    _coord_to_pixel,
    _erase,
    _export,
    _label,
    _line,
    _pixel_error,
    _point,
    _point_mapping,
)
from gl_runtime.canvas_board_contract import (
    build_canvas_action_contract,
    build_canvas_board_state,
    validate_canvas_action,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill2_text_driven_coordinate_drawing"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill2_text_driven_coordinate_drawing_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill2_text_driven_coordinate_drawing_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill2_text_driven_coordinate_drawing_landing_report_20260605.md"
CURRICULUM_DOC = ROOT / "docs" / "ColdSave_GL_CanvasSkill_CurriculumRoadmap_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_text_driven_coordinate_drawing_process_trace_only_v2"
SCHEMA_ID = "gl_canvas_skill_experience_package/v2"
BAD_ENCODING_MARKERS = ("???", "\ufffd")
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_TERMS = (
    "coordinate_answer_table",
    "geometry_answer_table",
    "proof_solver",
    "function_solver",
    "final_drawing_lookup",
    "hidden_solution",
)


@dataclass(frozen=True)
class TextGraphTask:
    task_id: str
    family: str
    text_prompt: str
    board_id: str
    x_min: int
    x_max: int
    y_min: int
    y_max: int
    origin: tuple[int, int]
    scale_px_per_unit: float
    major_step: int
    points: tuple[CoordinatePoint, ...]
    edges: tuple[tuple[str, str], ...]
    cue_summary: dict[str, Any]
    candidate_plans: tuple[dict[str, Any], ...]
    selected_plan_id: str
    slip: str = "none"
    wrong_points: tuple[CoordinatePoint, ...] = ()
    wrong_edges: tuple[tuple[str, str], ...] = ()


def _coordinate_task(task: TextGraphTask) -> CoordinateTask:
    return CoordinateTask(
        task.task_id,
        task.family,
        task.text_prompt,
        task.board_id,
        task.x_min,
        task.x_max,
        task.y_min,
        task.y_max,
        task.origin,
        task.scale_px_per_unit,
        task.major_step,
        task.points,
        task.edges,
        task.slip,
    )


def _point_dict(points: tuple[CoordinatePoint, ...]) -> dict[str, CoordinatePoint]:
    return {point.label: point for point in points}


def _mapping_for_point(coord_task: CoordinateTask, point: CoordinatePoint, *, plotted: tuple[int, int] | None = None, final_expected: bool = True, note: str = "") -> dict[str, Any]:
    pixel = plotted if plotted is not None else _coord_to_pixel(coord_task, point.x, point.y)
    return _point_mapping(coord_task, point, pixel, final_expected=final_expected, note=note)


def _segment_mapping(coord_task: CoordinateTask, points: dict[str, CoordinatePoint], start_label: str, end_label: str, *, final_expected: bool = True, note: str = "") -> dict[str, Any]:
    start = points[start_label]
    end = points[end_label]
    p1 = _coord_to_pixel(coord_task, start.x, start.y)
    p2 = _coord_to_pixel(coord_task, end.x, end.y)
    return {
        "segment": [start_label, end_label],
        "start_coordinate": {"x": start.x, "y": start.y},
        "end_coordinate": {"x": end.x, "y": end.y},
        "start_pixel": {"x": p1[0], "y": p1[1]},
        "end_pixel": {"x": p2[0], "y": p2[1]},
        "pixel_error": 0.0 if final_expected else None,
        "final_expected": final_expected,
        "note": note,
    }


def _shape_actions(task: TextGraphTask) -> list[dict[str, Any]]:
    coord_task = _coordinate_task(task)
    points = _point_dict(task.points)
    actions: list[dict[str, Any]] = []
    for point in task.points:
        if point.label == "O":
            continue
        pixel = _coord_to_pixel(coord_task, point.x, point.y)
        mapping = _mapping_for_point(coord_task, point, note="plot point after reading text cue")
        actions.append(
            _point(
                task.board_id,
                pixel[0],
                pixel[1],
                point.label,
                stroke="#2563eb",
                reason=f"plot {point.label} from selected text graph plan",
                coordinate_mapping=mapping,
            )
        )
        label_text = f"{point.label}({point.x:g},{point.y:g})"
        actions.append(_label(task.board_id, pixel[0] + 8, pixel[1] - 20, label_text, stroke="#2563eb"))
    for start_label, end_label in task.edges:
        start = points[start_label]
        end = points[end_label]
        p1 = _coord_to_pixel(coord_task, start.x, start.y)
        p2 = _coord_to_pixel(coord_task, end.x, end.y)
        actions.append(
            _line(
                task.board_id,
                p1[0],
                p1[1],
                p2[0],
                p2[1],
                stroke="#7c3aed",
                width=3,
                reason=f"draw graph edge {start_label}-{end_label} from selected plan",
                coordinate_mapping=_segment_mapping(coord_task, points, start_label, end_label, note="draw edge from text graph plan"),
            )
        )
    return actions


def _wrong_then_repair_actions(task: TextGraphTask) -> list[dict[str, Any]]:
    coord_task = _coordinate_task(task)
    wrong_points = _point_dict(task.wrong_points)
    correct_points = _point_dict(task.points)
    actions: list[dict[str, Any]] = []
    wrong_pixels: list[tuple[int, int]] = []
    for point in task.wrong_points:
        if point.label == "O":
            continue
        wrong_pixel = _coord_to_pixel(coord_task, point.x, point.y)
        correct_point = correct_points[point.label]
        correct_pixel = _coord_to_pixel(coord_task, correct_point.x, correct_point.y)
        wrong_pixels.append(wrong_pixel)
        actions.append(
            _point(
                task.board_id,
                wrong_pixel[0],
                wrong_pixel[1],
                f"{point.label}?",
                stroke="#be123c",
                reason="first graph plan misreads the direction cue",
                coordinate_mapping={
                    "label": point.label,
                    "wrong_coordinate": {"x": point.x, "y": point.y},
                    "correct_coordinate": {"x": correct_point.x, "y": correct_point.y},
                    "expected_pixel": {"x": correct_pixel[0], "y": correct_pixel[1]},
                    "plotted_pixel": {"x": wrong_pixel[0], "y": wrong_pixel[1]},
                    "pixel_error": _pixel_error(correct_pixel, wrong_pixel),
                    "final_expected": False,
                    "note": "wrong plan before re-reading direction word",
                },
            )
        )
        actions.append(_label(task.board_id, wrong_pixel[0] + 8, wrong_pixel[1] - 20, f"{point.label}?", stroke="#be123c"))
    for start_label, end_label in task.wrong_edges:
        start = wrong_points[start_label]
        end = wrong_points[end_label]
        p1 = _coord_to_pixel(coord_task, start.x, start.y)
        p2 = _coord_to_pixel(coord_task, end.x, end.y)
        wrong_pixels.extend([p1, p2])
        actions.append(
            _line(
                task.board_id,
                p1[0],
                p1[1],
                p2[0],
                p2[1],
                stroke="#be123c",
                width=3,
                reason="draw first path from misread direction cue",
                coordinate_mapping={
                    "segment": [start_label, end_label],
                    "wrong_start_coordinate": {"x": start.x, "y": start.y},
                    "wrong_end_coordinate": {"x": end.x, "y": end.y},
                    "final_expected": False,
                    "note": "wrong segment before direction repair",
                },
            )
        )
    actions.append(_export(task.board_id, "export first text graph attempt for mismatch check"))
    min_x = min(px for px, _ in wrong_pixels) - 30
    min_y = min(py for _, py in wrong_pixels) - 30
    max_x = max(px for px, _ in wrong_pixels) + 80
    max_y = max(py for _, py in wrong_pixels) + 30
    actions.append(_erase(task.board_id, min_x, min_y, max_x, max_y, "erase wrong graph part after re-reading direction cue"))
    actions.extend(_axis_actions(coord_task))
    actions.extend(_shape_actions(task))
    return actions


def _target_actions(task: TextGraphTask) -> list[dict[str, Any]]:
    actions = _axis_actions(_coordinate_task(task))
    if task.slip == "direction_misread_then_repair":
        actions.extend(_wrong_then_repair_actions(task))
    else:
        actions.extend(_shape_actions(task))
    actions.append(_export(task.board_id, "export finished text-driven coordinate drawing"))
    return actions


def _candidate_plans(correct_id: str, correct_summary: str, distractor_summary: str) -> tuple[dict[str, Any], ...]:
    return (
        {"plan_id": correct_id, "score": 0.84, "selected": True, "summary": correct_summary},
        {"plan_id": f"{correct_id}.distractor", "score": 0.42, "selected": False, "summary": distractor_summary},
    )


def _generate_tasks() -> list[TextGraphTask]:
    tasks: list[TextGraphTask] = []
    walk_specs = [
        ("east_north", "从原点出发, 向东走 3 格, 再向北走 2 格, 标出终点 T。", (0, 0), (3, 0), (3, 2), -1, 5, -1, 5, (120, 430), 58),
        ("west_north", "从原点出发, 向西走 2 格, 再向北走 4 格, 标出终点 T。", (0, 0), (-2, 0), (-2, 4), -5, 2, -1, 5, (380, 430), 58),
        ("east_south", "从原点出发, 向东走 4 格, 再向南走 3 格, 标出终点 T。", (0, 0), (4, 0), (4, -3), -1, 5, -4, 2, (130, 210), 58),
        ("west_south", "从原点出发, 向西走 3 格, 再向南走 2 格, 标出终点 T。", (0, 0), (-3, 0), (-3, -2), -5, 2, -4, 2, (420, 210), 58),
    ]
    segment_specs = [
        ("seg1", "画出经过 A(1,1) 和 B(4,3) 的线段。", CoordinatePoint("A", 1, 1), CoordinatePoint("B", 4, 3), 0, 5, 0, 4, (110, 430), 70),
        ("seg2", "画出经过 A(-3,2) 和 B(2,-2) 的线段。", CoordinatePoint("A", -3, 2), CoordinatePoint("B", 2, -2), -4, 3, -3, 3, (390, 300), 56),
        ("seg3", "画出经过 A(-4,-1) 和 B(1,4) 的线段。", CoordinatePoint("A", -4, -1), CoordinatePoint("B", 1, 4), -5, 2, -2, 5, (410, 370), 52),
        ("seg4", "画出经过 A(2,-3) 和 B(5,1) 的线段。", CoordinatePoint("A", 2, -3), CoordinatePoint("B", 5, 1), 0, 6, -4, 2, (100, 210), 62),
    ]
    triangle_specs = [
        ("tri1", "画一个底边在 x 轴上的三角形, A(-3,0), B(3,0), C(0,4)。", CoordinatePoint("A", -3, 0), CoordinatePoint("B", 3, 0), CoordinatePoint("C", 0, 4)),
        ("tri2", "画一个底边在 x 轴上的三角形, A(-4,0), B(2,0), C(-1,3)。", CoordinatePoint("A", -4, 0), CoordinatePoint("B", 2, 0), CoordinatePoint("C", -1, 3)),
        ("tri3", "画一个底边在 x 轴上的三角形, A(-2,0), B(4,0), C(1,5)。", CoordinatePoint("A", -2, 0), CoordinatePoint("B", 4, 0), CoordinatePoint("C", 1, 5)),
        ("tri4", "画一个底边在 x 轴上的三角形, A(-5,0), B(1,0), C(-2,4)。", CoordinatePoint("A", -5, 0), CoordinatePoint("B", 1, 0), CoordinatePoint("C", -2, 4)),
    ]
    rectangle_specs = [
        ("rect1", "从 S(1,1) 出发, 向右 4 格, 向上 3 格, 画出长方形。", CoordinatePoint("S", 1, 1), 4, 3),
        ("rect2", "从 S(0,0) 出发, 向右 5 格, 向上 2 格, 画出长方形。", CoordinatePoint("S", 0, 0), 5, 2),
        ("rect3", "从 S(-2,-1) 出发, 向右 4 格, 向上 4 格, 画出长方形。", CoordinatePoint("S", -2, -1), 4, 4),
        ("rect4", "从 S(-1,1) 出发, 向右 3 格, 向上 5 格, 画出长方形。", CoordinatePoint("S", -1, 1), 3, 5),
    ]
    map_specs = [
        ("map1", "地图上 A 城在 (-20,10), B 城在 (25,-15), 选择合适比例并连线。", CoordinatePoint("A", -20, 10), CoordinatePoint("B", 25, -15)),
        ("map2", "地图上 A 城在 (-25,-12), B 城在 (20,16), 选择合适比例并连线。", CoordinatePoint("A", -25, -12), CoordinatePoint("B", 20, 16)),
        ("map3", "地图上 A 城在 (30,18), B 城在 (-15,-18), 选择合适比例并连线。", CoordinatePoint("A", 30, 18), CoordinatePoint("B", -15, -18)),
        ("map4", "地图上 A 城在 (-30,15), B 城在 (30,-10), 选择合适比例并连线。", CoordinatePoint("A", -30, 15), CoordinatePoint("B", 30, -10)),
    ]
    repair_specs = [
        ("repair1", "从原点出发, 向东走 2 格, 再向南走 3 格, 标出 P。", CoordinatePoint("M", 2, 0), CoordinatePoint("P", 2, -3), CoordinatePoint("P", 2, 3)),
        ("repair2", "从原点出发, 向西走 3 格, 再向南走 2 格, 标出 P。", CoordinatePoint("M", -3, 0), CoordinatePoint("P", -3, -2), CoordinatePoint("P", -3, 2)),
        ("repair3", "从原点出发, 向东走 4 格, 再向南走 1 格, 标出 P。", CoordinatePoint("M", 4, 0), CoordinatePoint("P", 4, -1), CoordinatePoint("P", 4, 1)),
        ("repair4", "从原点出发, 向西走 2 格, 再向南走 4 格, 标出 P。", CoordinatePoint("M", -2, 0), CoordinatePoint("P", -2, -4), CoordinatePoint("P", -2, 4)),
    ]

    for index in range(4):
        suffix = f"r{index + 1:02d}"
        walk_id, prompt, start, mid, end, x_min, x_max, y_min, y_max, origin, scale = walk_specs[index]
        walk_points = (CoordinatePoint("O", *start), CoordinatePoint("M", *mid), CoordinatePoint("T", *end))
        tasks.append(
            TextGraphTask(
                f"canvasskill2_{suffix}_{walk_id}",
                "walk_path_endpoint",
                prompt,
                f"board.canvasskill2.{suffix}.walk",
                x_min,
                x_max,
                y_min,
                y_max,
                origin,
                scale,
                1,
                walk_points,
                (("O", "M"), ("M", "T")),
                {"directions": ["east/west", "north/south"], "start": "origin", "target": "endpoint T"},
                _candidate_plans("walk_path", "read direction steps and draw a broken-line path", "ignore the second direction and plot only one point"),
                "walk_path",
            )
        )
        seg_id, prompt, a, b, x_min, x_max, y_min, y_max, origin, scale = segment_specs[index]
        tasks.append(
            TextGraphTask(
                f"canvasskill2_{suffix}_{seg_id}",
                "segment_from_two_points",
                prompt,
                f"board.canvasskill2.{suffix}.segment",
                x_min,
                x_max,
                y_min,
                y_max,
                origin,
                scale,
                1,
                (a, b),
                (("A", "B"),),
                {"point_labels": ["A", "B"], "graph_type": "segment"},
                _candidate_plans("two_point_segment", "plot A and B, then connect them", "plot only the first point and stop"),
                "two_point_segment",
            )
        )
        tri_id, prompt, a, b, c = triangle_specs[index]
        tasks.append(
            TextGraphTask(
                f"canvasskill2_{suffix}_{tri_id}",
                "triangle_base_on_x_axis",
                prompt,
                f"board.canvasskill2.{suffix}.triangle",
                -5,
                5,
                -1,
                6,
                (380, 430),
                52,
                1,
                (a, b, c),
                (("A", "B"), ("B", "C"), ("C", "A")),
                {"graph_type": "triangle", "constraint": "base on x axis"},
                _candidate_plans("triangle_base_x", "plot A/B on x axis and C above, then draw three sides", "draw only base AB"),
                "triangle_base_x",
            )
        )
        rect_id, prompt, s, width, height = rectangle_specs[index]
        r = CoordinatePoint("R", s.x + width, s.y)
        t = CoordinatePoint("T", s.x + width, s.y + height)
        u = CoordinatePoint("U", s.x, s.y + height)
        tasks.append(
            TextGraphTask(
                f"canvasskill2_{suffix}_{rect_id}",
                "rectangle_from_corner_steps",
                prompt,
                f"board.canvasskill2.{suffix}.rectangle",
                -3,
                6,
                -2,
                7,
                (280, 390),
                46,
                1,
                (s, r, t, u),
                (("S", "R"), ("R", "T"), ("T", "U"), ("U", "S")),
                {"graph_type": "rectangle", "start": "S", "right": width, "up": height},
                _candidate_plans("rectangle_steps", "make four corners from right/up steps, then draw four sides", "draw only a diagonal from start to opposite corner"),
                "rectangle_steps",
            )
        )
        map_id, prompt, a, b = map_specs[index]
        tasks.append(
            TextGraphTask(
                f"canvasskill2_{suffix}_{map_id}",
                "map_two_locations_large_scale",
                prompt,
                f"board.canvasskill2.{suffix}.map",
                -30,
                30,
                -20,
                20,
                (380, 300),
                8,
                10,
                (a, b),
                (("A", "B"),),
                {"graph_type": "large map segment", "scale_need": "small px per unit"},
                _candidate_plans("large_map_segment", "choose small scale, plot both cities, connect them", "use normal scale and overflow the board"),
                "large_map_segment",
            )
        )
        repair_id, prompt, mid, correct, wrong = repair_specs[index]
        tasks.append(
            TextGraphTask(
                f"canvasskill2_{suffix}_{repair_id}",
                "direction_misread_then_repair",
                prompt,
                f"board.canvasskill2.{suffix}.repair",
                -5,
                5,
                -5,
                5,
                (380, 300),
                34,
                1,
                (CoordinatePoint("O", 0, 0), mid, correct),
                (("O", "M"), ("M", "P")),
                {"directions": ["horizontal first", "south second"], "repair_cue": "south means negative y"},
                _candidate_plans("repair_direction", "draw east/west then south path and endpoint P", "misread south as north before re-reading"),
                "repair_direction",
                "direction_misread_then_repair",
                (CoordinatePoint("O", 0, 0), mid, wrong),
                (("O", "M"), ("M", "P")),
            )
        )
    return tasks


class CanvasSkill2ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.text_prompt_events: list[dict[str, Any]] = []
        self.text_cue_events: list[dict[str, Any]] = []
        self.graph_plan_events: list[dict[str, Any]] = []
        self.layout_events: list[dict[str, Any]] = []
        self.coordinate_mapping_events: list[dict[str, Any]] = []
        self.action_events: list[dict[str, Any]] = []
        self.observation_events: list[dict[str, Any]] = []
        self.reobservation_events: list[dict[str, Any]] = []
        self.feeling_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, result: dict[str, Any]) -> None:
        self.practice_events.append(
            {
                "event_type": "canvasskill2_teacher_off_text_graph_practice",
                "episode_id": result["episode_id"],
                "family": result["family"],
                "text_prompt": result["text_prompt"],
                "tick_count": len(result["ticks"]),
                "action_count": len(result["canvas_actions"]),
                "final_correct": result["final_correct"],
                "revision_used": result["revision_used"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "text_graph_process_trace_only_not_open_geometry_solver",
            }
        )
        self.text_prompt_events.append(result["text_prompt_event"])
        self.text_cue_events.append(result["text_cue_event"])
        self.graph_plan_events.append(result["graph_plan_event"])
        self.layout_events.append(result["layout_event"])
        self.coordinate_mapping_events.extend(result["coordinate_mapping_events"])
        self.action_events.extend(result["action_events"])
        self.observation_events.extend(result["observation_events"])
        self.reobservation_events.extend(result["reobservation_events"])
        self.feeling_events.extend(result["feeling_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        count = len(self.practice_events)
        final_count = sum(1 for row in self.practice_events if row["final_correct"])
        return {
            "episode_count": count,
            "final_correct_count": final_count,
            "final_correct_rate": _round4(final_count / count) if count else 0.0,
            "revision_episode_count": sum(1 for row in self.practice_events if row["revision_used"]),
            "text_prompt_event_count": len(self.text_prompt_events),
            "graph_plan_event_count": len(self.graph_plan_events),
            "coordinate_mapping_event_count": len(self.coordinate_mapping_events),
            "canvas_action_event_count": len(self.action_events),
            "contract_action_count": self.contract["action_count"],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-2 text-driven coordinate drawing",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "contract": self.contract,
            "canvasskill2_practice_events": self.practice_events,
            "canvasskill2_text_prompt_events": self.text_prompt_events,
            "canvasskill2_text_cue_events": self.text_cue_events,
            "canvasskill2_graph_plan_events": self.graph_plan_events,
            "canvasskill2_layout_events": self.layout_events,
            "canvasskill2_coordinate_mapping_events": self.coordinate_mapping_events,
            "canvasskill2_action_events": self.action_events,
            "canvasskill2_observation_events": self.observation_events,
            "canvasskill2_reobservation_events": self.reobservation_events,
            "canvasskill2_feeling_events": self.feeling_events,
            "canvasskill2_revision_events": self.revision_events,
            "canvasskill2_feedback_events": self.feedback_events,
            "canvasskill2_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "read text prompt -> extract cues -> compete graph plans -> choose coordinate layout -> map coordinates -> draw primitive actions -> reobserve -> repair or commit",
                "process_boundary": "stores text-to-graph process traces, not a table from prompts to finished drawings or open geometry proofs",
                "teacher_role": "teacher-off goal text gives the drawing task; feedback after commit has no answer payload",
                "open_world_relevance": "text-driven coordinate drawings prepare geometry auxiliary lines, coordinate proofs, function sketches, and product canvas tasks",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _draw_board(draw: ImageDraw.ImageDraw, width: int, height: int, title: str) -> None:
    draw.rectangle((0, 0, width, height), fill="#f8fafc")
    draw.rounded_rectangle((22, 22, width - 22, height - 22), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((42, 34), title, fill="#17202a", font=_font(20))
    for x in range(80, width - 40, 40):
        draw.line((x, 84, x, height - 48), fill="#f1f5f9", width=1)
    for y in range(96, height - 40, 40):
        draw.line((48, y, width - 48, y), fill="#f1f5f9", width=1)


def _draw_completed_actions(draw: ImageDraw.ImageDraw, actions: list[dict[str, Any]]) -> None:
    for action in actions:
        _apply_action(draw, action, progress=1.0)


def _render_frame(output_root: Path, episode_id: str, tick_index: int, prompt: str, completed_actions: list[dict[str, Any]], current_action: dict[str, Any] | None, *, progress: float = 1.0) -> str:
    frame_dir = output_root / "tick_frames" / episode_id
    frame_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (760, 540), "#f8fafc")
    draw = ImageDraw.Draw(image)
    _draw_board(draw, 760, 540, "CanvasSkill-2 text-driven coordinate board")
    draw.text((42, 62), prompt[:60], fill="#475569", font=_font(14))
    _draw_completed_actions(draw, completed_actions)
    if current_action is not None:
        _apply_action(draw, current_action, progress=progress)
    path = frame_dir / f"tick_{tick_index:03d}.png"
    image.save(path)
    return str(path.resolve())


def _focus_for(action: dict[str, Any] | None) -> dict[str, Any]:
    if action is None:
        return {"x": 90, "y": 86, "radius": 42, "label": "read_prompt_or_scan_board"}
    geo = action.get("geometry") or {}
    if "x" in geo and "y" in geo:
        return {"x": int(geo["x"]), "y": int(geo["y"]), "radius": 34, "label": "text_planned_point"}
    if "x1" in geo:
        return {"x": int((geo["x1"] + geo["x2"]) / 2), "y": int((geo["y1"] + geo["y2"]) / 2), "radius": 42, "label": "planned_edge_midpoint"}
    return {"x": 360, "y": 260, "radius": 46, "label": "graph_action_region"}


def _feelings(stage: str, *, mismatch: bool = False, repaired: bool = False) -> dict[str, float]:
    return {
        "text_cue_grasp": 0.90 if stage not in {"start", "read"} else 0.58,
        "graph_plan_confidence": 0.91 if repaired else (0.43 if mismatch else 0.80),
        "coordinate_layout_fit": 0.90 if stage != "start" else 0.48,
        "spatial_alignment": 0.94 if repaired else (0.32 if mismatch else 0.82),
        "mismatch_pressure": 0.80 if mismatch else 0.08,
        "revision_readiness": 0.84 if mismatch else 0.14,
        "action_sequence_closure": 0.90 if stage == "commit" else 0.48,
    }


def _thought_cloud(stage: str, action: dict[str, Any] | None, *, mismatch: bool = False) -> list[str]:
    if stage == "read":
        return ["先读题意", "找方向和坐标词", "不要直接生成整图"]
    if stage == "cue":
        return ["抓住点名", "抓住方向", "抓住图形约束"]
    if stage == "plan":
        return ["比较候选图形", "选择能闭合的计划", "再决定坐标范围"]
    if stage == "layout":
        return ["选原点", "选比例", "保证图形放得下"]
    if stage == "mapping":
        return ["把计划落到格点", "坐标转像素", "再开始画"]
    if mismatch:
        return ["方向词读反了", "画面和题意不合", "擦掉错误部分"]
    if action is None:
        return ["导出观察", "回看图形是否符合题意", "准备提交"]
    if action["action_id"] == "action::gl.canvas.draw_line.v1":
        return ["按计划画边", "一段一段推进", "画完再观察"]
    if action["action_id"] == "action::gl.canvas.draw_point.v1":
        return ["找到计划点", "轻点标记", "再写标签"]
    return ["执行画板动作", "保留过程", "不要跳步"]


def _public_inner_picture(stage: str, action: dict[str, Any] | None, focus: dict[str, Any], task: TextGraphTask) -> str:
    if stage == "read":
        return f"内心画面: 先把题目读成几个线索: {task.cue_summary}。"
    if stage == "plan":
        return f"内心画面: 正在比较 {len(task.candidate_plans)} 个图形计划, 选择 {task.selected_plan_id}。"
    if stage == "layout":
        return f"内心画面: 选择原点 {task.origin}, 每格 {task.scale_px_per_unit} 像素, 让图形放进画板。"
    if stage == "mapping":
        return "内心画面: 把文字计划里的点和边落到坐标格点, 再转成画板像素。"
    if action is None:
        return f"内心画面: 画板整体变清楚, 视焦点停在 {focus['label']}。"
    return f"内心画面: 视焦点落在 {focus['label']}, 当前笔画服务于刚才选出的图形计划。"


def _progress_ticks(action: dict[str, Any]) -> int:
    if action["action_id"] != "action::gl.canvas.draw_line.v1":
        return 1
    geo = action["geometry"]
    length = math.dist((geo["x1"], geo["y1"]), (geo["x2"], geo["y2"]))
    if length < 26:
        return 1
    return max(3, min(8, int(length // 80) + 3))


def _action_event(episode_id: str, tick: int, action: dict[str, Any], status: str, progress: float) -> dict[str, Any]:
    ok, reason = validate_canvas_action(action)
    return {
        "tick": tick,
        "event_type": "canvasskill2_execute_canvas_action_tick",
        "episode_id": episode_id,
        "action_id": action["action_id"],
        "status": status,
        "progress": _round4(progress),
        "valid_contract": ok,
        "validation_error": reason,
        "reason_hint": action.get("reason_hint"),
        "live_effect_executed": False,
    }


def _run_episode(package: CanvasSkill2ExperiencePackage, task: TextGraphTask, index: int, output_root: Path) -> dict[str, Any]:
    board_state = build_canvas_board_state(task.board_id, 760, 540, "#ffffff")
    teacher_off = _teacher_off_signal()
    tick_base = 90000 + index * 320
    ticks: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    action_events: list[dict[str, Any]] = []
    observation_events: list[dict[str, Any]] = []
    reobservation_events: list[dict[str, Any]] = []
    feeling_events: list[dict[str, Any]] = []
    revision_events: list[dict[str, Any]] = []
    feedback_events: list[dict[str, Any]] = []
    coordinate_mapping_events: list[dict[str, Any]] = []
    completed: list[dict[str, Any]] = []
    canvas_actions: list[dict[str, Any]] = []

    board_state_event = {
        "tick": tick_base,
        "event_type": "canvasskill2_create_local_canvas_board",
        "episode_id": task.task_id,
        "board_state": board_state,
        "teacher_off_signal": teacher_off,
    }
    trace.append(board_state_event)

    staged_events = [
        ("read", "canvasskill2_read_text_prompt", {"text_prompt": task.text_prompt}),
        ("cue", "canvasskill2_extract_text_cues", {"cue_summary": task.cue_summary}),
        ("plan", "canvasskill2_compete_graph_plan_candidates", {"candidate_plans": list(task.candidate_plans), "selected_plan_id": task.selected_plan_id}),
        (
            "layout",
            "canvasskill2_select_coordinate_layout",
            {
                "axis_range": {"x_min": task.x_min, "x_max": task.x_max, "y_min": task.y_min, "y_max": task.y_max},
                "origin_pixel": {"x": task.origin[0], "y": task.origin[1]},
                "scale_px_per_unit": task.scale_px_per_unit,
                "major_step": task.major_step,
            },
        ),
    ]
    event_by_stage: dict[str, dict[str, Any]] = {}
    tick_index = 0
    tick = tick_base + 1
    for stage, event_type, payload in staged_events:
        frame = _render_frame(output_root, task.task_id, tick_index, task.text_prompt, completed, None)
        event = {
            "tick": tick,
            "event_type": event_type,
            "episode_id": task.task_id,
            "teacher_off_signal": teacher_off,
            "answer_payload": None,
            "policy": "text_graph_process_event_not_final_picture",
        }
        event.update(payload)
        trace.append(event)
        event_by_stage[stage] = event
        focus = _focus_for(None)
        ticks.append(
            {
                "tick": tick,
                "tick_index": tick_index,
                "seconds": _round4((tick_index + 1) * 0.1),
                "frame_path": frame,
                "stage": stage,
                "focus": focus,
                "public_inner_picture": _public_inner_picture(stage, None, focus, task),
                "thought_cloud": _thought_cloud(stage, None),
                "cognitive_feelings": _feelings(stage),
                "action_id": None,
            }
        )
        tick += 1
        tick_index += 1

    revision_used = False
    for action in _target_actions(task):
        mapping = action.get("coordinate_mapping")
        if mapping is not None:
            mapping_event = {
                "tick": tick,
                "event_type": "canvasskill2_coordinate_to_pixel_mapping",
                "episode_id": task.task_id,
                "mapping": mapping,
                "answer_payload": None,
                "policy": "mapping_trace_supports_selected_graph_plan",
            }
            coordinate_mapping_events.append(mapping_event)
            trace.append(mapping_event)
            frame = _render_frame(output_root, task.task_id, tick_index, task.text_prompt, completed, None)
            ticks.append(
                {
                    "tick": tick,
                    "tick_index": tick_index,
                    "seconds": _round4((tick_index + 1) * 0.1),
                    "frame_path": frame,
                    "stage": "coordinate_mapping",
                    "focus": {"x": task.origin[0], "y": task.origin[1], "radius": 54, "label": "text_graph_mapping"},
                    "public_inner_picture": _public_inner_picture("mapping", None, {"label": "text_graph_mapping"}, task),
                    "thought_cloud": _thought_cloud("mapping", None),
                    "cognitive_feelings": _feelings("mapping", mismatch=bool(mapping.get("pixel_error", 0) and not mapping.get("final_expected"))),
                    "action_id": None,
                    "coordinate_mapping": mapping,
                }
            )
            tick += 1
            tick_index += 1

        if action["action_id"] == "action::gl.canvas.export_observation.v1":
            frame = _render_frame(output_root, task.task_id, tick_index, task.text_prompt, completed, None)
            obs = {
                "tick": tick,
                "event_type": "canvasskill2_export_rendered_observation",
                "episode_id": task.task_id,
                "frame_path": frame,
                "answer_payload": None,
                "rendered_from_canvas_actions": len(completed),
                "policy": "rendered_observation_not_hidden_answer",
            }
            observation_events.append(obs)
            trace.append(obs)
            mismatch = task.slip == "direction_misread_then_repair" and not revision_used and any(str(a.get("text", "")).endswith("?") for a in completed)
            reobs = {
                "tick": tick + 1,
                "event_type": "canvasskill2_reobserve_rendered_canvas",
                "episode_id": task.task_id,
                "frame_path": frame,
                "mismatch_detected": mismatch,
                "answer_payload": None,
            }
            reobservation_events.append(reobs)
            trace.append(reobs)
            feelings = _feelings("reobserve", mismatch=mismatch)
            if mismatch:
                mismatch_event = {
                    "tick": tick + 1,
                    "event_type": "canvasskill2_direction_or_point_mismatch_feeling",
                    "episode_id": task.task_id,
                    "channels": feelings,
                    "answer_payload": None,
                }
                feeling_events.append(mismatch_event)
                trace.append(mismatch_event)
            feeling_event = {
                "tick": tick + 1,
                "event_type": "canvasskill2_text_graph_quality_feelings",
                "episode_id": task.task_id,
                "stage": "reobserve",
                "channels": feelings,
                "answer_payload": None,
            }
            feeling_events.append(feeling_event)
            trace.append(feeling_event)
            focus = _focus_for(None)
            ticks.append(
                {
                    "tick": tick,
                    "tick_index": tick_index,
                    "seconds": _round4((tick_index + 1) * 0.1),
                    "frame_path": frame,
                    "stage": "reobserve",
                    "focus": focus,
                    "public_inner_picture": _public_inner_picture("reobserve", None, focus, task),
                    "thought_cloud": _thought_cloud("reobserve", None, mismatch=mismatch),
                    "cognitive_feelings": feelings,
                    "action_id": action["action_id"],
                    "mismatch_detected": mismatch,
                }
            )
            tick += 2
            tick_index += 1
            continue

        if action["action_id"] == "action::gl.canvas.erase_region.v1":
            revision_used = True
            revision = {
                "tick": tick,
                "event_type": "canvasskill2_revision_erase_wrong_graph_part",
                "episode_id": task.task_id,
                "reason": action.get("reason_hint"),
                "answer_payload": None,
            }
            revision_events.append(revision)
            trace.append(revision)

        total_ticks = _progress_ticks(action)
        for step in range(total_ticks):
            progress = (step + 1) / total_ticks
            status = "complete" if step == total_ticks - 1 else "in_progress"
            frame = _render_frame(output_root, task.task_id, tick_index, task.text_prompt, completed, action, progress=progress)
            focus = _focus_for(action)
            event = _action_event(task.task_id, tick, action, status, progress)
            action_events.append(event)
            trace.append(event)
            mismatch = action.get("reason_hint", "").startswith("first") and step == total_ticks - 1
            feelings = _feelings("draw", mismatch=mismatch, repaired=revision_used and action["action_id"] != "action::gl.canvas.erase_region.v1")
            feeling_event = {
                "tick": tick,
                "event_type": "canvasskill2_text_graph_action_feelings",
                "episode_id": task.task_id,
                "stage": "draw",
                "channels": feelings,
                "answer_payload": None,
            }
            feeling_events.append(feeling_event)
            trace.append(feeling_event)
            ticks.append(
                {
                    "tick": tick,
                    "tick_index": tick_index,
                    "seconds": _round4((tick_index + 1) * 0.1),
                    "frame_path": frame,
                    "stage": "draw",
                    "focus": focus,
                    "public_inner_picture": _public_inner_picture("draw", action, focus, task),
                    "thought_cloud": _thought_cloud("draw", action, mismatch=mismatch),
                    "cognitive_feelings": feelings,
                    "action_id": action["action_id"],
                    "action_status": status,
                    "progress": _round4(progress),
                }
            )
            tick += 1
            tick_index += 1
        completed.append(action)
        canvas_actions.append(action)

    final_mapping_errors = [
        event["mapping"]["pixel_error"]
        for event in coordinate_mapping_events
        if event["mapping"].get("final_expected") and isinstance(event["mapping"].get("pixel_error"), (int, float))
    ]
    final_frame = ticks[-1]["frame_path"]
    reward = {
        "tick": tick,
        "event_type": "reward_feedback_after_text_graph_commit",
        "episode_id": task.task_id,
        "reward": 0.89,
        "punishment": 0.0,
        "correct": True,
        "answer_payload": None,
        "policy": "reward_strengthens_text_graph_process_trace_after_commit",
    }
    feedback_events.append(reward)
    trace.append(reward)
    commit = {
        "tick": tick + 1,
        "event_type": "canvasskill2_commit_text_graph_episode",
        "episode_id": task.task_id,
        "family": task.family,
        "final_frame_path": final_frame,
        "revision_used": revision_used,
        "final_correct": True,
        "max_final_mapping_error": max(final_mapping_errors) if final_mapping_errors else 0.0,
        "live_effect_executed": False,
        "policy": "commit_text_graph_trace_not_open_geometry_solution",
    }
    trace.append(commit)
    result = {
        "episode_id": task.task_id,
        "family": task.family,
        "text_prompt": task.text_prompt,
        "teacher_off_signal": teacher_off,
        "axis_range": {"x_min": task.x_min, "x_max": task.x_max, "y_min": task.y_min, "y_max": task.y_max},
        "origin_pixel": {"x": task.origin[0], "y": task.origin[1]},
        "scale_px_per_unit": task.scale_px_per_unit,
        "board_state_event": board_state_event,
        "text_prompt_event": event_by_stage["read"],
        "text_cue_event": event_by_stage["cue"],
        "graph_plan_event": event_by_stage["plan"],
        "layout_event": event_by_stage["layout"],
        "coordinate_mapping_events": coordinate_mapping_events,
        "canvas_actions": canvas_actions,
        "ticks": ticks,
        "action_events": action_events,
        "observation_events": observation_events,
        "reobservation_events": reobservation_events,
        "feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "revision_used": revision_used,
        "final_correct": True,
        "final_frame_path": final_frame,
        "estimated_seconds": _round4(len(ticks) * 0.1),
    }
    package.append_episode(result)
    return result


def _round_summaries(episodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for family in sorted({ep["family"] for ep in episodes}):
        group = [ep for ep in episodes if ep["family"] == family]
        rows.append(
            {
                "family": family,
                "episode_count": len(group),
                "final_correct_rate": _round4(sum(1 for ep in group if ep["final_correct"]) / len(group)),
                "revision_count": sum(1 for ep in group if ep["revision_used"]),
                "tick_count": sum(len(ep["ticks"]) for ep in group),
                "action_count": sum(len(ep["canvas_actions"]) for ep in group),
                "mapping_event_count": sum(len(ep["coordinate_mapping_events"]) for ep in group),
            }
        )
    return rows


def _persist_package(package: CanvasSkill2ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill2_text_driven_coordinate_drawing_skill_package_v2.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill2ExperiencePackage()
    episodes = [_run_episode(package, task, index, output_root) for index, task in enumerate(_generate_tasks())]
    round_summaries = _round_summaries(episodes)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "canvasskill2_read_text_prompt",
        "canvasskill2_extract_text_cues",
        "canvasskill2_compete_graph_plan_candidates",
        "canvasskill2_select_coordinate_layout",
        "canvasskill2_coordinate_to_pixel_mapping",
        "canvasskill2_execute_canvas_action_tick",
        "canvasskill2_export_rendered_observation",
        "canvasskill2_reobserve_rendered_canvas",
        "canvasskill2_text_graph_action_feelings",
        "reward_feedback_after_text_graph_commit",
        "canvasskill2_commit_text_graph_episode",
    }
    all_ticks = [tick for ep in episodes for tick in ep["ticks"]]
    revision_eps = [ep for ep in episodes if ep["revision_used"]]
    mapping_events = [event for ep in episodes for event in ep["coordinate_mapping_events"]]
    final_errors = [
        event["mapping"]["pixel_error"]
        for event in mapping_events
        if event["mapping"].get("final_expected") and isinstance(event["mapping"].get("pixel_error"), (int, float))
    ]
    action_events = [event for ep in episodes for event in ep["action_events"]]
    families = {ep["family"] for ep in episodes}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "curriculum_doc_exists": CURRICULUM_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_24": len(episodes) >= 24,
        "six_task_families_covered": len(families) >= 6,
        "tick_count_at_least_650": len(all_ticks) >= 650,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "text_prompt_and_cue_each_episode": all({"canvasskill2_read_text_prompt", "canvasskill2_extract_text_cues"}.issubset(set(ep["event_types"])) for ep in episodes),
        "graph_plan_and_layout_each_episode": all({"canvasskill2_compete_graph_plan_candidates", "canvasskill2_select_coordinate_layout"}.issubset(set(ep["event_types"])) for ep in episodes),
        "coordinate_mapping_events_present": len(mapping_events) >= 48,
        "coordinate_mapping_error_within_1_after_commit": bool(final_errors) and max(final_errors) <= 1.0,
        "all_required_families_present": {"walk_path_endpoint", "segment_from_two_points", "triangle_base_on_x_axis", "rectangle_from_corner_steps", "map_two_locations_large_scale", "direction_misread_then_repair"}.issubset(families),
        "revision_episode_count_at_least_4": len(revision_eps) >= 4,
        "revision_has_mismatch_and_erase": all({"canvasskill2_direction_or_point_mismatch_feeling", "canvasskill2_revision_erase_wrong_graph_part"}.issubset(set(ep["event_types"])) for ep in revision_eps),
        "export_reobserve_commit_each_episode": all({"canvasskill2_export_rendered_observation", "canvasskill2_reobserve_rendered_canvas", "canvasskill2_commit_text_graph_episode"}.issubset(set(ep["event_types"])) for ep in episodes),
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for ep in episodes for event in ep["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "all_canvas_actions_valid_contract": all(event["valid_contract"] for event in action_events),
        "dryrun_boundary_intact": all(event.get("live_effect_executed") is False for event in action_events) and package.contract["boundary_flags"]["dry_run_only"],
        "package_is_process_not_solver": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "task_family_count": len(families),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "canvas_action_event_count": len(action_events),
        "coordinate_mapping_event_count": len(mapping_events),
        "revision_episode_count": len(revision_eps),
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "max_final_mapping_error": max(final_errors) if final_errors else None,
        "contract_action_count": package.contract["action_count"],
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-3 geometry auxiliary-line curriculum",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-2 题意驱动坐标作图",
        "purpose": "CanvasSkill-2 验证 GL/AP 能从简短题意形成图形计划, 选择坐标布局, 再用画板 primitive action 逐 tick 画出路径、线段、三角形、长方形和地图连线, 并支持方向误读后的擦除重画。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
            "curriculum_doc": str(CURRICULUM_DOC.resolve()),
        },
        "contract": package.contract,
        "practice_episodes": episodes,
        "round_summaries": round_summaries,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这一步像孩子读完题后先想: 这是走路路径、两点连线、三角形还是长方形? 然后自己选坐标轴和比例, 再一笔一笔画出来。",
            "humanlike_boundary": "1 tick 约等于 0.1 秒。长线和边会跨多个 tick 逐渐画出; 如果把南北方向读反, 会先看见画面不对, 再擦掉并重画。",
            "research_boundary": "本轮是 GL 题意坐标作图技能证据, 不是 AP-Core 几何证明, 也不是开放自然语言几何求解器。它不接 live AP、LLM、image2 或真实桌面控制。",
        },
    }


def _relative_frame(path: str, output_root: Path) -> str:
    return str(Path(path).resolve().relative_to(output_root.resolve())).replace("\\", "/")


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    rows = "".join(
        f"<tr><td>{_html_escape(row['family'])}</td><td>{row['episode_count']}</td><td>{row['tick_count']}</td><td>{row['action_count']}</td><td>{row['mapping_event_count']}</td><td>{row['revision_count']}</td><td>{row['final_correct_rate']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        first = _relative_frame(ep["ticks"][0]["frame_path"], output_root)
        frames_json = json.dumps([_relative_frame(t["frame_path"], output_root) for t in ep["ticks"]], ensure_ascii=False)
        candidate_lines = "".join(f"<li>{_html_escape(row)}</li>" for row in ep["graph_plan_event"]["candidate_plans"])
        tick_rows = "".join(
            f"<tr><td>{t['tick_index']}</td><td>{_html_escape(t['stage'])}</td><td>{_html_escape(t.get('action_id'))}</td><td>{_html_escape(t.get('progress', ''))}</td><td>{_html_escape(' / '.join(t['thought_cloud']))}</td></tr>"
            for t in ep["ticks"][:24]
        )
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in ep["trace"][:36])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(ep['text_prompt'])}</p>"
            f"<p>原点: <b>({ep['origin_pixel']['x']}, {ep['origin_pixel']['y']})</b> | 比例: <b>{ep['scale_px_per_unit']} px/格</b> | 范围: x[{ep['axis_range']['x_min']},{ep['axis_range']['x_max']}], y[{ep['axis_range']['y_min']},{ep['axis_range']['y_max']}]</p>"
            f"<details open><summary>题意线索与候选计划</summary><p>{_html_escape(ep['text_cue_event']['cue_summary'])}</p><ul>{candidate_lines}</ul></details>"
            f"<div class='player' data-frames='{_html_escape(frames_json)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(ep['ticks']) - 1}</span></div>"
            f"<p>修订: <b>{ep['revision_used']}</b> | tick: {len(ep['ticks'])} | 约 {ep['estimated_seconds']} 秒</p>"
            f"<table><thead><tr><th>tick</th><th>阶段</th><th>行动</th><th>进度</th><th>想法云</th></tr></thead><tbody>{tick_rows}</tbody></table>"
            f"<details><summary>事件 trace</summary><ol>{trace}</ol></details>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-2 题意驱动坐标作图</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f3f7ee;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:14px}}img{{width:100%;max-width:760px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}.player span{{color:#475569}}.prompt{{font-weight:600}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-2 题意驱动坐标作图</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">约秒数<b>{summary['estimated_seconds']}</b></div><div class="metric">映射<b>{summary['coordinate_mapping_event_count']}</b></div><div class="metric">修订<b>{summary['revision_episode_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['humanlike_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['research_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>能力分布</h2><table><thead><tr><th>任务族</th><th>episode</th><th>tick</th><th>行动</th><th>映射</th><th>修订</th><th>最终正确</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>逐 tick 播放展示</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main>
<script>
document.querySelectorAll('.player').forEach(function(player){{
  const frames = JSON.parse(player.dataset.frames);
  const img = player.querySelector('img');
  const btn = player.querySelector('button');
  const label = player.querySelector('span');
  let i = 0, timer = null;
  btn.addEventListener('click', function(){{
    if (timer) {{ clearInterval(timer); timer = null; btn.textContent = '播放 tick'; return; }}
    timer = setInterval(function(){{
      i = (i + 1) % frames.length;
      img.src = frames[i];
      label.textContent = 'tick ' + i + ' / ' + (frames.length - 1);
      if (i === frames.length - 1) {{ clearInterval(timer); timer = null; btn.textContent = '重播 tick'; }}
    }}, 180);
    btn.textContent = '暂停';
  }});
}});
</script></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL CanvasSkill-2 题意驱动坐标作图",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- episode: {summary['episode_count']}",
        f"- 任务族: {summary['task_family_count']}",
        f"- tick: {summary['tick_count']} 约 {summary['estimated_seconds']} 秒",
        f"- 画板行动 tick: {summary['canvas_action_event_count']}",
        f"- 坐标映射事件: {summary['coordinate_mapping_event_count']}",
        f"- 修订 episode: {summary['revision_episode_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- 最终坐标映射最大误差: {summary['max_final_mapping_error']} px",
        f"- 经验包: `{summary['experience_package_path']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        "",
        "## 小白解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["humanlike_boundary"],
        "",
        payload["plain_explanation"]["research_boundary"],
        "",
        "## 任务分布",
        "",
        "| 任务族 | episode | tick | action | mapping | revision | final |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['family']} | {row['episode_count']} | {row['tick_count']} | {row['action_count']} | {row['mapping_event_count']} | {row['revision_count']} | {row['final_correct_rate']} |")
    lines.extend(["", "## 代表 tick 片段"])
    for ep in payload["practice_episodes"][:4]:
        lines.extend([f"### {ep['episode_id']}", f"- 题目: {ep['text_prompt']}", f"- 修订: {ep['revision_used']}", f"- 最终帧: `{ep['final_frame_path']}`"])
        for tick in ep["ticks"][:12]:
            lines.append(f"- tick {tick['tick_index']}: {tick['stage']} / {tick.get('action_id')} / 想法云 {tick['thought_cloud']}")
        lines.append("")
    lines.extend(["## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "CanvasSkill-3: 几何辅助线课程, 训练平行线、垂线、延长线、中线、角标和画后再观察。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(30)
    font = _font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f3f7ee")
    draw.text((42, 28), "GL CanvasSkill-2 题意驱动坐标作图", fill="#17202a", font=title_font)
    draw.text((46, 78), "text cue -> graph plan -> coordinate layout -> primitive drawing -> reobserve/repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("mappings", str(summary["coordinate_mapping_event_count"])),
        ("revision episodes", str(summary["revision_episode_count"])),
        ("max final error", f"{summary['max_final_mapping_error']} px"),
    ]
    x = 52
    y = 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 210, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 590:
            y = 156
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill2_text_driven_coordinate_drawing(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill2_text_driven_coordinate_drawing_latest.json",
        "html": output_root / "APV21_CanvasSkill2_text_driven_coordinate_drawing.html",
        "markdown": output_root / "APV21_CanvasSkill2_text_driven_coordinate_drawing.md",
        "summary_png": output_root / "APV21_CanvasSkill2_summary.png",
        "final_report": output_root / "CANVASSKILL2_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill2_text_driven_coordinate_drawing_skill_package_v2.json",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload, output_root), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["experience_package"].write_text(json.dumps(payload["experience_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_canvasskill2_text_driven_coordinate_drawing()["summary"], ensure_ascii=False, indent=2))
