import numpy as np
from manim import *


def create_dark_grid_background(width=10, height=40, step=0.45):
    """Cria um grid escuro infinito no eixo vertical para o auto-scroll."""
    return NumberPlane(
        x_range=[-width / 2, width / 2, step],
        y_range=[-height, height / 2, step],
        background_line_style={
            "stroke_color": "#1E293B",
            "stroke_width": 1.1,
            "stroke_opacity": 0.65,
        },
        axis_config={
            "stroke_color": "#1E293B",
            "stroke_width": 1.1,
            "stroke_opacity": 0.65,
            "include_ticks": False,
        },
    )


def create_pencil(color="#FFFFFF", scale=0.72):
    """Lápis vetorial refinado com corpo em 2 tons, virola metálica e âncora exata na ponta."""
    # Âncora invisível exatamente em ORIGIN (ponta do grafite)
    tip_anchor = Dot(ORIGIN, radius=0.001, fill_opacity=0, stroke_opacity=0)

    # Cone de madeira apontada
    wood = Polygon(
        ORIGIN,
        [-0.08, 0.24, 0],
        [0.08, 0.24, 0],
        color="#FDE68A",
        fill_opacity=1,
        stroke_color="#D97706",
        stroke_width=0.8,
    )

    # Ponta de grafite colorida
    lead = Polygon(
        ORIGIN,
        [-0.032, 0.095, 0],
        [0.032, 0.095, 0],
        color=color,
        fill_opacity=1,
        stroke_width=0,
    )

    # Corpo em duas facetas (clara + escura) para dar volume
    body_left = Polygon(
        [-0.08, 0.24, 0],
        [0.0, 0.24, 0],
        [0.0, 1.35, 0],
        [-0.08, 1.35, 0],
        color=color,
        fill_opacity=1,
        stroke_width=0,
    )
    body_right = Polygon(
        [0.0, 0.24, 0],
        [0.08, 0.24, 0],
        [0.08, 1.35, 0],
        [0.0, 1.35, 0],
        color=color,
        fill_opacity=0.78,
        stroke_width=0,
    )
    body_outline = Polygon(
        [-0.08, 0.24, 0],
        [0.08, 0.24, 0],
        [0.08, 1.35, 0],
        [-0.08, 1.35, 0],
        fill_opacity=0,
        stroke_color="#0F172A",
        stroke_width=1.2,
    )

    # Virola metálica prateada
    ferrule = Rectangle(
        width=0.16,
        height=0.14,
        color="#CBD5E1",
        fill_opacity=1,
        stroke_color="#64748B",
        stroke_width=1.0,
    ).move_to([0, 1.42, 0])

    # Borracha arredondada
    eraser = RoundedRectangle(
        width=0.155,
        height=0.16,
        corner_radius=0.04,
        color="#FB7185",
        fill_opacity=1,
        stroke_color="#BE123C",
        stroke_width=0.9,
    ).move_to([0, 1.56, 0])

    pencil = VGroup(
        body_left, body_right, body_outline, wood, lead, ferrule, eraser, tip_anchor
    )
    # Inclinação natural de escrita (~42 graus para a direita) girando em torno da ponta
    pencil.rotate(-42 * DEGREES, about_point=ORIGIN)
    pencil.scale(scale, about_point=ORIGIN)
    pencil.set_z_index(100)

    # Referências diretas para facilitar atualização de cor e posição
    pencil.body_left = body_left
    pencil.body_right = body_right
    pencil.lead = lead
    pencil.tip_anchor = tip_anchor
    return pencil


def set_pencil_color(pencil: VGroup, color: str):
    pencil[0].set_fill(color, opacity=1.0)   # body_left
    pencil[1].set_fill(color, opacity=0.75)  # body_right
    pencil[4].set_fill(color, opacity=1.0)   # lead


def move_pencil_tip_to(pencil: VGroup, point):
    pencil.shift(point - pencil[7].get_center())  # tip_anchor


class PencilWrite(Animation):
    """Desenha um VMobject traço a traço com a ponta do lápis travada na curva ativa."""

    def __init__(self, mobject: VMobject, pencil: VGroup, **kwargs):
        self.pencil = pencil
        super().__init__(mobject, **kwargs)

    def begin(self):
        self.submobs = [
            m for m in self.mobject.family_members_with_points() if m.has_points()
        ]
        self.originals = [m.copy() for m in self.submobs]

        # Distribui o tempo proporcionalmente ao comprimento de cada glifo/traço
        lengths = [max(orig.get_arc_length(), 0.25) for orig in self.originals]
        total = sum(lengths) or 1.0

        self.intervals = []
        acc = 0.0
        for length in lengths:
            start = acc / total
            acc += length
            end = acc / total
            self.intervals.append((start, end))

        for m in self.submobs:
            m.set_opacity(0)

        super().begin()

    def interpolate_mobject(self, alpha: float):
        if not self.submobs:
            return

        tip_target = None

        for sub, orig, (start, end) in zip(self.submobs, self.originals, self.intervals):
            if alpha <= start:
                sub.set_opacity(0)
            elif alpha >= end:
                sub.become(orig)
            else:
                local_t = (alpha - start) / max(end - start, 1e-6)
                local_t = float(np.clip(local_t, 0.0, 1.0))

                has_fill = orig.get_fill_opacity() > 0.05

                if has_fill:
                    # 0.0 -> 0.80: traça o contorno com o lápis
                    # 0.80 -> 1.00: preenche o caractere suavemente
                    if local_t <= 0.80:
                        draw_t = local_t / 0.80
                        sub.pointwise_become_partial(orig, 0.0, draw_t)
                        sub.set_stroke(orig.get_color(), width=2.4, opacity=1.0)
                        sub.set_fill(orig.get_color(), opacity=0.0)
                        tip_target = orig.point_from_proportion(draw_t)
                    else:
                        fill_t = (local_t - 0.80) / 0.20
                        sub.become(orig)
                        sub.set_fill(orig.get_color(), opacity=orig.get_fill_opacity() * fill_t)
                        sub.set_stroke(
                            orig.get_color(),
                            width=2.4 * (1.0 - fill_t) + orig.get_stroke_width() * fill_t,
                            opacity=1.0 if orig.get_stroke_width() > 0 else (1.0 - fill_t),
                        )
                        tip_target = orig.get_end()
                else:
                    # Linhas, caixas e riscos (sem preenchimento)
                    sub.pointwise_become_partial(orig, 0.0, local_t)
                    sub.set_stroke(
                        orig.get_stroke_color(),
                        width=orig.get_stroke_width(),
                        opacity=orig.get_stroke_opacity(),
                    )
                    tip_target = orig.point_from_proportion(local_t)

        if tip_target is not None:
            move_pencil_tip_to(self.pencil, tip_target)

    def finish(self):
        for sub, orig in zip(self.submobs, self.originals):
            sub.become(orig)
        if self.originals:
            move_pencil_tip_to(self.pencil, self.originals[-1].get_end())
        super().finish()


def write_with_pencil(
    scene: MovingCameraScene,
    mobject: VMobject,
    pencil: VGroup,
    color: str,
    run_time: float,
):
    """Move o lápis suavemente até o início do bloco, muda a cor e escreve traço a traço."""
    subpaths = [m for m in mobject.family_members_with_points() if m.has_points()]
    if not subpaths:
        scene.play(Write(mobject), run_time=run_time)
        return

    start_pt = subpaths[0].get_start()

    if pencil not in scene.mobjects:
        set_pencil_color(pencil, color)
        move_pencil_tip_to(pencil, start_pt)
        scene.play(FadeIn(pencil, run_time=0.18))
    else:
        pencil.generate_target()
        set_pencil_color(pencil.target, color)
        move_pencil_tip_to(pencil.target, start_pt)
        scene.play(MoveToTarget(pencil), run_time=0.22, rate_func=smooth)

    scene.play(PencilWrite(mobject, pencil), run_time=run_time, rate_func=linear)