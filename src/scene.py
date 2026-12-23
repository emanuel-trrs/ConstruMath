import os
import re
from pathlib import Path

import numpy as np
import yaml
from manim import *

from components import (
    build_math_function,
    create_dark_grid_background,
    create_graph_axes,
    create_pencil,
    draw_curves_with_pencil,
    expr_to_latex,
    find_visible_x_intervals,
    parse_highlight_points,
    pick_axis_step,
    place_label_avoiding_collisions,
    sample_curve_screen_points,
    write_with_pencil,
)

QUALITY_PRESETS = {
    "low": (540, 960, 30),
    "medium": (720, 1280, 30),
    "high": (1080, 1920, 60),
}

preset = QUALITY_PRESETS.get(os.environ.get("MATH_QUALITY", "high"), (1080, 1920, 60))
config.pixel_width, config.pixel_height, config.frame_rate = preset
config.frame_width = 9.0
config.frame_height = 16.0
config.background_color = "#111111"
config.disable_caching = True


def find_tex_parts(mob: VMobject, latex_content: str, term: str, font_size: int = 56):
    # Usa \phantom para isolar ocorrências mesmo dentro de \frac, raízes e expoentes
    mob_glyphs = [m for m in mob.family_members_with_points() if m.has_points()]
    if not mob_glyphs or not term:
        return []

    mob_centers = [g.get_center() for g in mob_glyphs]
    mob_sizes = [(g.width, g.height) for g in mob_glyphs]
    found_groups = []

    for match in re.finditer(re.escape(term), latex_content):
        masked = (
            latex_content[: match.start()]
            + r"\phantom{"
            + term
            + "}"
            + latex_content[match.end() :]
        )
        try:
            ref = MathTex(masked, font_size=font_size)
        except Exception:
            continue

        ref_glyphs = [m for m in ref.family_members_with_points() if m.has_points()]
        if not ref_glyphs:
            found_groups.append(VGroup(*mob_glyphs))
            continue

        ref_centers = [g.get_center() for g in ref_glyphs]
        ref_sizes = [(g.width, g.height) for g in ref_glyphs]

        best_matched = None
        best_score = -1
        r0_c, r0_s = ref_centers[0], ref_sizes[0]

        for m_c, m_s in zip(mob_centers, mob_sizes):
            if abs(m_s[0] - r0_s[0]) > 0.03 or abs(m_s[1] - r0_s[1]) > 0.03:
                continue

            shift = m_c - r0_c
            matched_indices = set()
            score = 0

            for rc, rs in zip(ref_centers, ref_sizes):
                shifted = rc + shift
                for mi, (mc, ms) in enumerate(zip(mob_centers, mob_sizes)):
                    if mi in matched_indices:
                        continue
                    if (
                        np.linalg.norm(mc - shifted) < 0.03
                        and abs(ms[0] - rs[0]) < 0.03
                        and abs(ms[1] - rs[1]) < 0.03
                    ):
                        matched_indices.add(mi)
                        score += 1
                        break

            if score > best_score:
                best_score = score
                best_matched = matched_indices
                if score == len(ref_glyphs):
                    break

        if best_matched is not None:
            missing = [
                mob_glyphs[i] for i in range(len(mob_glyphs)) if i not in best_matched
            ]
            if missing:
                found_groups.append(VGroup(*missing))

    return found_groups


class MathVideoScene(MovingCameraScene):
    def __init__(self, script_path=None, **kwargs):
        default_path = os.environ.get("MATH_SCRIPT_PATH", "examples/demo_equacao.yaml")
        self.script_path = Path(script_path or default_path)
        super().__init__(**kwargs)

    def construct(self):
        with open(self.script_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        cfg = data.get("config", {})
        default_pause = cfg.get("default_pause", 0.5)
        steps = data.get("steps", [])

        self.add(create_dark_grid_background())
        pencil = create_pencil()

        left_margin = -3.7
        cursor_y = 6.2
        line_spacing = 1.15
        rendered_objects = []
        step_contents = []

        for step in steps:
            stype = step.get("type", "text")
            color = step.get("color", "#FFFFFF")
            duration = float(step.get("duration", 1.5))
            pause_after = float(step.get("pause_after", default_pause))

            if stype == "cancel":
                target_idx = int(step.get("target_step", len(rendered_objects) - 1))
                target = rendered_objects[target_idx]
                target_latex = step_contents[target_idx]
                tex_filter = step.get("tex")

                if tex_filter and target_latex:
                    parts = find_tex_parts(target, target_latex, str(tex_filter), font_size=56)
                    indices = step.get("indices")
                    if indices is not None:
                        parts = [parts[i] for i in indices if i < len(parts)]
                    elif not parts:
                        parts = [target]
                else:
                    parts = [target]

                slashes = VGroup()
                per_slash_time = duration / max(len(parts), 1)

                for part in parts:
                    slash = Line(
                        part.get_corner(DL) + LEFT * 0.08 + DOWN * 0.06,
                        part.get_corner(UR) + RIGHT * 0.08 + UP * 0.06,
                        color=color,
                        stroke_width=4.5,
                    )
                    write_with_pencil(self, slash, pencil, color, per_slash_time)
                    slashes.add(slash)

                rendered_objects.append(slashes)
                step_contents.append("")
                self.wait(pause_after)
                continue

            if stype == "graph":
                expr = step.get("content", "x^2")
                x_min = float(step.get("x_min", -5))
                x_max = float(step.get("x_max", 5))
                y_min = float(step.get("y_min", -5))
                y_max = float(step.get("y_max", 5))

                x_step = pick_axis_step(x_min, x_max)
                y_step = pick_axis_step(y_min, y_max)

                axes, labels = create_graph_axes(
                    x_range=(x_min, x_max, x_step),
                    y_range=(y_min, y_max, y_step),
                )
                graph_frame = VGroup(axes, labels)
                graph_frame.move_to([0, cursor_y - graph_frame.height / 2, 0])

                cam_bottom = self.camera.frame.get_bottom()[1]
                if graph_frame.get_bottom()[1] < cam_bottom + 2.2:
                    shift_down = (cam_bottom + 3.4) - graph_frame.get_bottom()[1]
                    self.play(
                        self.camera.frame.animate.shift(DOWN * shift_down),
                        run_time=0.6,
                    )

                self.play(Create(axes), FadeIn(labels), run_time=0.75)

                fn = build_math_function(expr)
                intervals = find_visible_x_intervals(fn, x_min, x_max, y_min, y_max)

                curves = VGroup()
                for x0, x1 in intervals:
                    seg = axes.plot(
                        fn,
                        x_range=[x0, x1],
                        color=color,
                        stroke_width=4.0,
                        use_smoothing=True,
                    )
                    curves.add(seg)

                if len(curves) > 0:
                    draw_curves_with_pencil(self, curves, pencil, color, duration)

                graph_objects = VGroup(axes, labels, curves)

                if step.get("show_area") and len(curves) > 0:
                    a = max(float(step.get("area_min", max(x_min, -2))), x_min)
                    b = min(float(step.get("area_max", min(x_max, 2))), x_max)
                    if b > a:
                        clipped_curve = axes.plot(
                            lambda x: float(np.clip(fn(x), y_min, y_max)),
                            x_range=[a, b],
                        )
                        area = axes.get_area(
                            clipped_curve,
                            x_range=[a, b],
                            color=step.get("area_color", "#FFCE00"),
                            opacity=0.35,
                        )
                        self.play(FadeIn(area), run_time=0.55)
                        graph_objects.add(area)

                if step.get("show_label", True):
                    try:
                        fn_label = MathTex(
                            f"f(x) = {expr_to_latex(expr)}",
                            font_size=26,
                            color=color,
                        )
                    except Exception:
                        fn_label = Text(f"f(x) = {expr}", font_size=20, color=color)

                    # Posiciona fora da área da curva, acima do canto superior direito dos eixos
                    fn_label.move_to(
                        [
                            axes.get_right()[0] - fn_label.width / 2,
                            axes.get_top()[1] + fn_label.height / 2 + 0.18,
                            0,
                        ]
                    )
                    fn_bg = BackgroundRectangle(
                        fn_label, color="#0B0F14", fill_opacity=0.82, buff=0.06
                    )
                    fn_tag = VGroup(fn_bg, fn_label)
                    self.play(FadeIn(fn_tag), run_time=0.4)
                    graph_objects.add(fn_tag)

                points = parse_highlight_points(str(step.get("points", "")))
                if points:
                    curve_pts = sample_curve_screen_points(axes, fn, intervals)
                    placed_boxes = []
                    pts_group = VGroup()
                    for px, py in points:
                        if x_min <= px <= x_max and y_min <= py <= y_max:
                            dot_pos = axes.c2p(px, py)
                            dot = Dot(dot_pos, color="#FFCE00", radius=0.075)
                            pt_label = MathTex(
                                f"({px:g},\\,{py:g})",
                                font_size=20,
                                color="#FFCE00",
                            )
                            place_label_avoiding_collisions(
                                pt_label, dot_pos, curve_pts, axes, placed_boxes
                            )
                            pt_bg = BackgroundRectangle(
                                pt_label, color="#0B0F14", fill_opacity=0.82, buff=0.04
                            )
                            pts_group.add(dot, pt_bg, pt_label)
                    if len(pts_group) > 0:
                        self.play(FadeIn(pts_group, scale=0.8), run_time=0.5)
                        graph_objects.add(pts_group)

                rendered_objects.append(graph_objects)
                step_contents.append(expr)
                cursor_y = graph_frame.get_bottom()[1] - line_spacing
                self.wait(pause_after)
                continue

            content = step.get("content", "")
            if stype == "math":
                mob = MathTex(content, color=color, font_size=56)
            else:
                mob = Text(content, color=color, font_size=38, weight=MEDIUM)

            mob.move_to([left_margin + mob.width / 2, cursor_y - mob.height / 2, 0])

            cam_bottom = self.camera.frame.get_bottom()[1]
            if mob.get_bottom()[1] < cam_bottom + 3.2:
                shift_down = (cam_bottom + 4.5) - mob.get_bottom()[1]
                self.play(
                    self.camera.frame.animate.shift(DOWN * shift_down),
                    run_time=0.6,
                )

            write_with_pencil(self, mob, pencil, color, duration)

            if step.get("highlight") == "box":
                box = SurroundingRectangle(
                    mob, color=color, buff=0.18, corner_radius=0.12, stroke_width=3
                )
                write_with_pencil(self, box, pencil, color, run_time=0.55)

            rendered_objects.append(mob)
            step_contents.append(content)
            cursor_y = mob.get_bottom()[1] - line_spacing
            self.wait(pause_after)

        self.play(FadeOut(pencil, run_time=0.3))
        self.wait(1.0)