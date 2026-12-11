import re
import numpy as np
import yaml
from pathlib import Path
from manim import *
from components import create_dark_grid_background, create_pencil, write_with_pencil

# Configuração global para formato vertical 9:16 (Reels / Shorts / TikTok)
config.pixel_width = 1080
config.pixel_height = 1920
config.frame_width = 9.0
config.frame_height = 16.0
config.background_color = "#0B0F19"
config.disable_caching = True


def find_tex_parts(mob: VMobject, latex_content: str, term: str, font_size: int = 56):
    """Localiza os glifos exatos de cada ocorrência de `term` dentro de `mob` usando \\phantom."""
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
    def __init__(self, script_path="examples/demo_equacao.yaml", **kwargs):
        self.script_path = Path(script_path)
        super().__init__(**kwargs)

    def construct(self):
        with open(self.script_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        cfg = data.get("config", {})
        default_pause = cfg.get("default_pause", 0.5)
        steps = data.get("steps", [])

        # 1. Fundo quadriculado
        grid = create_dark_grid_background()
        self.add(grid)

        # 2. Lápis
        pencil = create_pencil()

        # Controle de layout vertical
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
                    if not parts:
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

            content = step.get("content", "")
            if stype == "math":
                mob = MathTex(content, color=color, font_size=56)
            else:
                mob = Text(content, color=color, font_size=38, weight=MEDIUM)

            # Posiciona o bloco alinhado à margem esquerda
            mob.move_to([left_margin + mob.width / 2, cursor_y - mob.height / 2, 0])

            # Auto-scroll suave caso o novo item passe da metade inferior da tela
            cam_bottom = self.camera.frame.get_bottom()[1]
            if mob.get_bottom()[1] < cam_bottom + 3.2:
                shift_down = (cam_bottom + 4.5) - mob.get_bottom()[1]
                self.play(
                    self.camera.frame.animate.shift(DOWN * shift_down),
                    run_time=0.6,
                )

            write_with_pencil(self, mob, pencil, color, duration)

            # Destaque opcional (ex: caixa ao redor da resposta final)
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