import numpy as np
import re
from manim import *


def create_dark_grid_background(width=10, height=40, step=0.45):
    line_style = {
        "stroke_color": "#1E293B",
        "stroke_width": 1.1,
        "stroke_opacity": 0.65,
    }
    return NumberPlane(
        x_range=[-width / 2, width / 2, step],
        y_range=[-height, height / 2, step],
        background_line_style=line_style,
        axis_config={**line_style, "include_ticks": False},
    )


def create_pencil(color="#FFFFFF", scale=0.72):
    tip_anchor = Dot(ORIGIN, radius=0.001, fill_opacity=0, stroke_opacity=0)

    wood = Polygon(
        ORIGIN,
        [-0.08, 0.24, 0],
        [0.08, 0.24, 0],
        color="#FDE68A",
        fill_opacity=1,
        stroke_color="#D97706",
        stroke_width=0.8,
    )
    lead = Polygon(
        ORIGIN,
        [-0.032, 0.095, 0],
        [0.032, 0.095, 0],
        color=color,
        fill_opacity=1,
        stroke_width=0,
    )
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
    ferrule = Rectangle(
        width=0.16,
        height=0.14,
        color="#CBD5E1",
        fill_opacity=1,
        stroke_color="#64748B",
        stroke_width=1.0,
    ).move_to([0, 1.42, 0])

    eraser = RoundedRectangle(
        width=0.155,
        height=0.16,
        corner_radius=0.04,
        color="#FB7185",
        fill_opacity=1,
        stroke_color="#BE123C",
        stroke_width=0.9,
    ).move_to([0, 1.56, 0])

    # Índices usados por set_pencil_color / move_pencil_tip_to para compatibilidade com MoveToTarget
    pencil = VGroup(
        body_left, body_right, body_outline, wood, lead, ferrule, eraser, tip_anchor
    )
    pencil.rotate(-42 * DEGREES, about_point=ORIGIN)
    pencil.scale(scale, about_point=ORIGIN)
    pencil.set_z_index(100)
    return pencil


def set_pencil_color(pencil: VGroup, color: str):
    pencil[0].set_fill(color, opacity=1.0)
    pencil[1].set_fill(color, opacity=0.75)
    pencil[4].set_fill(color, opacity=1.0)


def move_pencil_tip_to(pencil: VGroup, point):
    pencil.shift(point - pencil[7].get_center())


class PencilWrite(Animation):
    def __init__(self, mobject: VMobject, pencil: VGroup, **kwargs):
        self.pencil = pencil
        super().__init__(mobject, **kwargs)

    def begin(self):
        self.submobs = [
            m for m in self.mobject.family_members_with_points() if m.has_points()
        ]
        self.originals = [m.copy() for m in self.submobs]

        lengths = [max(orig.get_arc_length(), 0.25) for orig in self.originals]
        total = sum(lengths) or 1.0

        self.intervals = []
        acc = 0.0
        for length in lengths:
            start = acc / total
            acc += length
            self.intervals.append((start, acc / total))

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
                local_t = float(np.clip((alpha - start) / max(end - start, 1e-6), 0.0, 1.0))

                if orig.get_fill_opacity() > 0.05:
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

SAFE_MATH_ENV = {
    "__builtins__": {},
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "arcsin": np.arcsin,
    "arccos": np.arccos,
    "arctan": np.arctan,
    "sqrt": np.sqrt,
    "exp": np.exp,
    "ln": np.log,
    "log": np.log10,
    "abs": np.abs,
    "pi": np.pi,
    "e": np.e,
}


def normalize_math_expr(expr: str) -> str:
    s = expr.strip().replace("^", "**").replace(",", ".")
    # Multiplicação implícita: 2x -> 2*x, 3(x+1) -> 3*(x+1), (x+1)(x-1) -> (x+1)*(x-1)
    s = re.sub(r"(\d)\s*([a-zA-Z(])", r"\1*\2", s)
    s = re.sub(r"(\))\s*([a-zA-Z\d(])", r"\1*\2", s)
    return s


def build_math_function(expr: str):
    normalized = normalize_math_expr(expr)
    code = compile(normalized, "<graph_expr>", "eval")

    def fn(x):
        val = eval(code, SAFE_MATH_ENV, {"x": x})
        return float(val)

    # Testa em um ponto para validar sintaxe antes de renderizar
    fn(0.5)
    return fn


def pick_axis_step(vmin: float, vmax: float, max_ticks: int = 10) -> float:
    span = max(vmax - vmin, 1e-6)
    raw = span / max_ticks
    for step in (0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500):
        if raw <= step:
            return step
    return round(raw)


def create_graph_axes(x_range=(-5, 5, 1), y_range=(-5, 5, 1), width=7.2, height=5.0):
    x_step = x_range[2]
    y_step = y_range[2]
    axes = Axes(
        x_range=list(x_range),
        y_range=list(y_range),
        x_length=width,
        y_length=height,
        x_axis_config={
            "decimal_number_config": {"num_decimal_places": 1 if x_step < 1 else 0},
        },
        y_axis_config={
            "decimal_number_config": {"num_decimal_places": 1 if y_step < 1 else 0},
        },
        axis_config={
            "color": "#94A3B8",
            "stroke_width": 2.2,
            "include_numbers": True,
            "font_size": 22,
            "tip_width": 0.16,
            "tip_height": 0.18,
        },
        tips=True,
    )
    labels = axes.get_axis_labels(
        x_label=MathTex("x", font_size=30, color="#CBD5E1"),
        y_label=MathTex("y", font_size=30, color="#CBD5E1"),
    )
    return axes, labels


def expr_to_latex(expr: str) -> str:
    s = expr.strip().replace("**", "^")
    s = re.sub(r"\bsqrt\(([^()]+)\)", r"\\sqrt{\1}", s)
    for fn in ("arcsin", "arccos", "arctan", "sin", "cos", "tan", "ln", "log"):
        s = re.sub(rf"\b{fn}\b", rf"\\{fn}", s)
    s = re.sub(r"\bpi\b", r"\\pi", s)
    s = s.replace("*", r" \cdot ")
    return s


def parse_highlight_points(raw: str) -> list[tuple[float, float]]:
    if not raw:
        return []
    matches = re.findall(
        r"\(\s*([+-]?\d+(?:\.\d+)?)\s*[,;]\s*([+-]?\d+(?:\.\d+)?)\s*\)",
        raw,
    )
    return [(float(x), float(y)) for x, y in matches]


def find_visible_x_intervals(
    fn, x_min: float, x_max: float, y_min: float, y_max: float, samples: int = 800
):
    xs = np.linspace(x_min, x_max, samples)
    ys = []
    for x in xs:
        try:
            y = float(fn(x))
            ys.append(y if np.isfinite(y) else np.nan)
        except Exception:
            ys.append(np.nan)

    def interp_crossing(x1, y1, x2, y2, bound):
        if abs(y2 - y1) < 1e-12:
            return x1
        t = (bound - y1) / (y2 - y1)
        return x1 + t * (x2 - x1)

    intervals = []
    start = None
    max_jump = (y_max - y_min) * 0.8

    for i in range(len(xs)):
        x, y = xs[i], ys[i]
        inside = not np.isnan(y) and (y_min <= y <= y_max)

        if i > 0:
            px, py = xs[i - 1], ys[i - 1]
            prev_inside = not np.isnan(py) and (y_min <= py <= y_max)

            if prev_inside and inside and abs(y - py) > max_jump:
                intervals.append((start, px))
                start = x
                continue

            if not prev_inside and inside:
                if not np.isnan(py):
                    bound = y_max if py > y_max else y_min
                    start = interp_crossing(px, py, x, y, bound)
                else:
                    start = x
            elif prev_inside and not inside:
                if not np.isnan(y):
                    bound = y_max if y > y_max else y_min
                    end = interp_crossing(px, py, x, y, bound)
                else:
                    end = px
                if start is not None and end > start:
                    intervals.append((start, end))
                start = None
        elif inside:
            start = x

    if start is not None and xs[-1] > start:
        intervals.append((start, xs[-1]))

    return intervals

def sample_curve_screen_points(axes, fn, intervals, samples_per_interval: int = 120) -> np.ndarray:
    pts = []
    for x0, x1 in intervals:
        for x in np.linspace(x0, x1, samples_per_interval):
            try:
                y = float(fn(x))
                if np.isfinite(y):
                    pts.append(axes.c2p(x, y)[:2])
            except Exception:
                pass
    return np.array(pts, dtype=float) if pts else np.empty((0, 2), dtype=float)


def place_label_avoiding_collisions(
    label,
    dot_pos,
    curve_pts: np.ndarray,
    axes,
    placed_boxes: list[tuple[float, float, float, float]],
    buff: float = 0.14,
):
    directions = [
        UP, DOWN, RIGHT, LEFT,
        (UP + RIGHT) / np.sqrt(2),
        (UP + LEFT) / np.sqrt(2),
        (DOWN + RIGHT) / np.sqrt(2),
        (DOWN + LEFT) / np.sqrt(2),
    ]
    ox, oy = axes.c2p(0, 0)[:2]
    ax_left, ax_right = axes.get_left()[0], axes.get_right()[0]
    ax_bottom, ax_top = axes.get_bottom()[1], axes.get_top()[1]

    best_score = -1e9
    best_pos = None
    best_box = None

    for d in directions:
        label.next_to(dot_pos, d, buff=buff)
        x0, x1 = label.get_left()[0], label.get_right()[0]
        y0, y1 = label.get_bottom()[1], label.get_top()[1]

        # 1. Distância exata da caixa do texto até a curva
        if len(curve_pts) > 0:
            dx = np.maximum(0.0, np.maximum(x0 - curve_pts[:, 0], curve_pts[:, 0] - x1))
            dy = np.maximum(0.0, np.maximum(y0 - curve_pts[:, 1], curve_pts[:, 1] - y1))
            dists = np.hypot(dx, dy)
            min_curve_dist = float(np.min(dists))
            curve_hits = int(np.sum(dists < 0.08))
        else:
            min_curve_dist = 1.0
            curve_hits = 0

        # 2. Penalidade por cruzar o eixo X ou o eixo Y (e os números dos eixos)
        axis_penalty = 0.0
        if x1 >= ax_left and x0 <= ax_right:
            dy_x = max(0.0, y0 - oy, oy - y1)
            if dy_x < 0.12:
                axis_penalty += 1.5
            elif y0 < oy and (oy - y0) < 0.42:
                # Região logo abaixo do eixo X onde ficam os números
                axis_penalty += 0.35
        if y1 >= ax_bottom and y0 <= ax_top:
            dx_y = max(0.0, x0 - ox, ox - x1)
            if dx_y < 0.12:
                axis_penalty += 1.5
            elif x1 < ox and (ox - x1) < 0.42:
                # Região logo à esquerda do eixo Y onde ficam os números
                axis_penalty += 0.35

        # 3. Penalidade por encostar em outros rótulos já posicionados
        overlap_penalty = 0.0
        for bx0, bx1, by0, by1 in placed_boxes:
            if not (x1 + 0.08 < bx0 or x0 - 0.08 > bx1 or y1 + 0.08 < by0 or y0 - 0.08 > by1):
                overlap_penalty += 5.0

        # 4. Evitar sair da margem lateral do vídeo 9:16
        bounds_penalty = 3.0 if (x0 < -4.0 or x1 > 4.0) else 0.0

        score = (
            min(min_curve_dist, 0.8) * 3.0
            - curve_hits * 1.2
            - axis_penalty
            - overlap_penalty
            - bounds_penalty
        )

        if score > best_score:
            best_score = score
            best_pos = label.get_center().copy()
            best_box = (x0, x1, y0, y1)

    label.move_to(best_pos)
    placed_boxes.append(best_box)
    return label

def draw_curves_with_pencil(scene, curves, pencil, color, duration: float):
    if len(curves) == 0:
        return

    # Mantém a mesma lógica de cor do lápis usada no seu write_with_pencil
    if hasattr(pencil, "body"):
        pencil.body.set_color(color)
    else:
        pencil[0].set_color(color)

    pencil.set_z_index(10)

    # Divide a duração proporcionalmente ao tamanho de cada trecho (útil para 1/x, tan(x), etc.)
    lengths = [max(seg.get_arc_length(), 1e-3) for seg in curves]
    total_len = sum(lengths)

    for seg, seg_len in zip(curves, lengths):
        seg_dur = max(duration * (seg_len / total_len), 0.25)

        # Leva o lápis suavemente até o início do trecho
        scene.play(
            pencil.animate.move_to(seg.get_start(), aligned_edge=DL),
            run_time=0.25,
        )

        def sync_pencil(mob, _alpha, target=seg):
            if target.has_points():
                mob.move_to(target.get_end(), aligned_edge=DL)

        # Create atualiza 'seg' primeiro; sync_pencil lê seg.get_end() no mesmo frame
        scene.play(
            Create(seg, rate_func=smooth),
            UpdateFromAlphaFunc(pencil, sync_pencil),
            run_time=seg_dur,
        )