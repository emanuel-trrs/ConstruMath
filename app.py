import base64
import os
import re
import subprocess
import sys
import uuid
import math
from pathlib import Path

import streamlit as st
import yaml

ROOT_DIR = Path(__file__).parent
DEMO_YAML = ROOT_DIR / "examples" / "demo_equacao.yaml"
TMP_DIR = ROOT_DIR / ".render_tmp"
ASSETS_DIR = ROOT_DIR / "assets"


def find_asset(stem: str) -> Path | None:
    for ext in ("png", "jpg", "jpeg", "webp"):
        path = ASSETS_DIR / f"{stem}.{ext}"
        if path.exists():
            return path
    return None


def render_static_image(path: Path):
    ext = path.suffix.lstrip(".").lower()
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    st.markdown(
        f'<img src="data:image/{mime};base64,{b64}" style="width:100%; border-radius:6px; display:block; pointer-events:none;" />',
        unsafe_allow_html=True,
    )


def get_bg_style() -> str:
    path = find_asset("bg_pattern")
    if not path:
        return "background-color: #111111 !important;"

    ext = path.suffix.lstrip(".").lower()
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"""
        background-color: #080808 !important;
        background-image: url("data:image/{mime};base64,{b64}") !important;
        background-size: cover !important;
        background-position: top center !important;
        background-repeat: no-repeat !important;
        background-attachment: fixed !important;
    """


LOGO_PATH = find_asset("logo")
BG_STYLE = get_bg_style()

st.set_page_config(
    page_title="ConstruMath",
    page_icon=str(LOGO_PATH) if LOGO_PATH else None,
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800;900&display=swap');

    :root {
        --cm-cyan: #00A9D5;
        --cm-dark: #111111;
        --cm-surface: #181818;
        --cm-yellow: #FFCE00;
        --cm-border: #2A2A2A;
        --cm-text: #F5F5F5;
        --cm-muted: #9CA3AF;
    }

    html, body, .stApp, button, input, select, textarea, h1, h2, h3, h4, p, label, span {
        font-family: 'Montserrat', sans-serif;
    }
    .katex, .katex * {
        font-family: KaTeX_Main, 'Times New Roman', serif !important;
    }

    .stApp,
    [data-testid="stAppViewContainer"] {
        __BG_STYLE__
        color: var(--cm-text);
    }
    [data-testid="stHeader"],
    [data-testid="stMain"] {
        background: transparent !important;
    }

    .stApp video {
        border: 2px solid var(--cm-cyan) !important;
        border-bottom: 3px solid var(--cm-yellow) !important;
        border-radius: 8px !important;
        box-shadow: 0 0 0 1px var(--cm-border), 0 12px 32px rgba(0, 169, 213, 0.22) !important;
        background-color: #0B0B0B !important;
        box-sizing: border-box !important;
        display: block;
        width: 100%;
    }

    section[data-testid="stSidebar"] {
        background-color: #141414;
        border-right: 2px solid var(--cm-border);
    }

    .cm-hero {
        background: linear-gradient(135deg, #161616 0%, #111111 60%, rgba(0, 169, 213, 0.14) 100%);
        border: 1px solid var(--cm-border);
        border-left: 5px solid var(--cm-cyan);
        border-bottom: 3px solid var(--cm-yellow);
        border-radius: 6px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.5rem;
    }
    .cm-badge {
        display: inline-block;
        background-color: var(--cm-yellow);
        color: #111111;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        margin-bottom: 0.55rem;
    }
    .cm-title {
        font-size: 2.15rem;
        font-weight: 900;
        letter-spacing: -0.02em;
        margin: 0;
        line-height: 1.1;
        color: #FFFFFF;
    }
    .cm-title span {
        color: var(--cm-cyan);
    }
    .cm-subtitle {
        color: var(--cm-muted);
        font-size: 0.92rem;
        font-weight: 500;
        margin: 0.45rem 0 0 0;
    }

    .cm-section-title {
        font-size: 1.50rem;
        font-weight: 800;
        text-align: center;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--cm-cyan);
        border-bottom: 2px solid var(--cm-border);
        padding-bottom: 0.45rem;
        margin-bottom: 1rem;
    }

    button[kind="primary"] {
        background-color: var(--cm-yellow) !important;
        color: #111111 !important;
        border: none !important;
        border-radius: 999px !important;
        font-weight: 800 !important;
        letter-spacing: 0.06em !important;
        text-transform: uppercase !important;
        padding: 0.65rem 1.25rem !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease !important;
    }
    button[kind="primary"]:hover {
        background-color: #FFD93B !important;
        transform: translateY(-1px);
        box-shadow: 0 6px 20px rgba(255, 206, 0, 0.28);
    }

    button[kind="secondary"] {
        background-color: var(--cm-surface) !important;
        color: var(--cm-text) !important;
        border: 1.5px solid var(--cm-cyan) !important;
        border-radius: 6px !important;
        font-weight: 700 !important;
        transition: background-color 0.15s ease, color 0.15s ease !important;
    }
    button[kind="secondary"]:hover {
        background-color: var(--cm-cyan) !important;
        color: #111111 !important;
    }

    div[data-testid="stExpander"] {
        background-color: var(--cm-surface);
        border: 1px solid var(--cm-border);
        border-left: 4px solid var(--cm-cyan);
        border-radius: 6px;
        margin-bottom: 0.75rem;
    }
    div[data-testid="stExpander"] summary {
        font-weight: 700;
        letter-spacing: 0.02em;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        background-color: #121212 !important;
        border-color: var(--cm-border) !important;
        border-radius: 4px !important;
    }
    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within {
        border-color: var(--cm-cyan) !important;
    }

    span[data-baseweb="tag"] {
        background-color: rgba(0, 169, 213, 0.18) !important;
        border: 1px solid var(--cm-cyan) !important;
        color: #FFFFFF !important;
        border-radius: 4px !important;
    }

    .cm-video-meta {
        background-color: var(--cm-surface);
        border: 1px solid var(--cm-border);
        border-left: 3px solid var(--cm-yellow);
        border-radius: 4px;
        padding: 0.5rem 0.85rem;
        font-size: 0.8rem;
        font-weight: 600;
        color: var(--cm-muted);
        margin-bottom: 0.75rem;
    }
    </style>
    """.replace("__BG_STYLE__", BG_STYLE),
    unsafe_allow_html=True,
)

if "steps" not in st.session_state:
    if DEMO_YAML.exists():
        data = yaml.safe_load(DEMO_YAML.read_text(encoding="utf-8"))
        st.session_state.steps = data.get("steps", [])
        st.session_state.default_pause = float(
            data.get("config", {}).get("default_pause", 0.6)
        )
    else:
        st.session_state.steps = []
        st.session_state.default_pause = 0.6

if "video_bytes" not in st.session_state:
    st.session_state.video_bytes = None
if "render_info" not in st.session_state:
    st.session_state.render_info = ""


def build_yaml_dict():
    return {
        "config": {"default_pause": st.session_state.default_pause},
        "steps": st.session_state.steps,
    }


def move_step(idx: int, direction: int):
    new_idx = idx + direction
    if 0 <= new_idx < len(st.session_state.steps):
        steps = st.session_state.steps
        steps[idx], steps[new_idx] = steps[new_idx], steps[idx]


def get_match_labels(latex_str: str, term: str) -> list[str]:
    if not latex_str or not term:
        return []
    labels = []
    for i, m in enumerate(re.finditer(re.escape(term), latex_str)):
        start = max(0, m.start() - 8)
        end = min(len(latex_str), m.end() + 8)
        before = latex_str[start : m.start()]
        after = latex_str[m.end() : end]
        labels.append(f"#{i + 1}: …{before}[{term}]{after}…")
    return labels

def validate_graph_expr(expr: str) -> str | None:
    if not expr or not expr.strip():
        return "Digite uma expressão para f(x)."
    s = expr.strip().replace("^", "**").replace(",", ".")
    s = re.sub(r"(\d)\s*([a-zA-Z(])", r"\1*\2", s)
    s = re.sub(r"(\))\s*([a-zA-Z\d(])", r"\1*\2", s)
    env = {
        "__builtins__": {},
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "arcsin": math.asin,
        "arccos": math.acos,
        "arctan": math.atan,
        "sqrt": math.sqrt,
        "exp": math.exp,
        "ln": math.log,
        "log": math.log10,
        "abs": abs,
        "pi": math.pi,
        "e": math.e,
    }
    try:
        code = compile(s, "<check>", "eval")
        eval(code, env, {"x": 0.5})
        return None
    except Exception as exc:
        return f"Expressão inválida: {exc}"

with st.sidebar:
    if LOGO_PATH:
        render_static_image(LOGO_PATH)
        st.divider()

    st.markdown('<div class="cm-section-title">Configurações</div>', unsafe_allow_html=True)

    quality_label = st.selectbox(
        "Qualidade de renderização",
        options=[
            ("low", "Rascunho (540×960 · 30fps)"),
            ("medium", "HD (720×1280 · 30fps)"),
            ("high", "Full HD (1080×1920 · 60fps)"),
        ],
        format_func=lambda x: x[1],
        index=0,
    )
    quality_key = quality_label[0]

    st.session_state.default_pause = st.slider(
        "Pausa padrão entre passos (s)", 0.0, 3.0, st.session_state.default_pause, 0.1
    )
    if st.button("Aplicar pausa a todos os passos", use_container_width=True):
        for i, s in enumerate(st.session_state.steps):
            s["pause_after"] = st.session_state.default_pause
            st.session_state[f"pause_{i}"] = float(st.session_state.default_pause)
        st.rerun()

    st.divider()
    st.markdown('<div class="cm-section-title">Roteiro YAML</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader("Importar roteiro (.yaml)", type=["yaml", "yml"])
    if uploaded is not None:
        loaded = yaml.safe_load(uploaded.read().decode("utf-8"))
        if isinstance(loaded, dict) and "steps" in loaded:
            st.session_state.steps = loaded["steps"]
            st.session_state.default_pause = float(
                loaded.get("config", {}).get("default_pause", 0.6)
            )
            st.success("Roteiro carregado.")

    yaml_text = yaml.dump(build_yaml_dict(), sort_keys=False, allow_unicode=True)
    st.download_button(
        "Exportar roteiro (.yaml)",
        data=yaml_text,
        file_name="roteiro_construmath.yaml",
        mime="text/yaml",
        use_container_width=True,
    )


st.markdown(
    """
    <div class="cm-hero">
        <div class="cm-badge">v1.1 · Studio 9:16</div>
        <div class="cm-title">Constru<span>Math</span></div>
        <p class="cm-subtitle">Gerador de animações matemáticas escritas à mão em formato vertical (Reels, Shorts e TikTok).</p>
    </div>
    """,
    unsafe_allow_html=True,
)

col_editor, col_preview = st.columns([1.35, 1.0], gap="large")

with col_editor:
    st.markdown('<div class="cm-section-title">ROTEIRO E ESCRITA</div>', unsafe_allow_html=True)

    b1, b2, b3, b4 = st.columns(4)
    if b1.button("+ Texto", use_container_width=True):
        st.session_state.steps.append(
            {"type": "text", "content": "Novo texto", "color": "#FFFFFF", "duration": 1.4}
        )
        st.rerun()
    if b2.button("+ Equação", use_container_width=True):
        st.session_state.steps.append(
            {"type": "math", "content": "x = 2", "color": "#00A9D5", "duration": 1.6}
        )
        st.rerun()
    if b3.button("+ Riscar", use_container_width=True):
        prev_idx = max(len(st.session_state.steps) - 1, 0)
        st.session_state.steps.append(
            {
                "type": "cancel",
                "target_step": prev_idx,
                "tex": "",
                "color": "#FFCE00",
                "duration": 0.8,
            }
        )
        st.rerun()
    if b4.button("+ Gráfico", use_container_width=True):
        st.session_state.steps.append(
            {
                "type": "graph",
                "content": "x^2 - 4",
                "x_min": -4.0,
                "x_max": 4.0,
                "y_min": -5.0,
                "y_max": 5.0,
                "show_label": True,
                "points": "",
                "show_area": False,
                "area_min": -2.0,
                "area_max": 2.0,
                "color": "#00A9D5",
                "duration": 2.0,
            }
        )
        st.rerun()

    st.markdown("<div style='height: 0.6rem'></div>", unsafe_allow_html=True)

    to_delete = None

    for idx, step in enumerate(st.session_state.steps):
        stype = step.get("type", "text")
        type_names = {
            "text": "TEXTO",
            "math": "EQUAÇÃO",
            "cancel": "CANCELAR",
            "graph": "GRÁFICO",
        }
        label = f"PASSO {idx:02d}  ·  {type_names.get(stype, stype)}"

        with st.expander(label, expanded=True):
            top_c1, top_c2, top_c3, top_c4 = st.columns([2.2, 0.7, 0.7, 0.7])
            new_type = top_c1.selectbox(
                "Tipo",
                ["text", "math", "cancel", "graph"],
                index=["text", "math", "cancel", "graph"].index(stype),
                key=f"type_{idx}",
                label_visibility="collapsed",
            )
            step["type"] = new_type

            if top_c2.button("▲", key=f"up_{idx}", disabled=(idx == 0), use_container_width=True):
                move_step(idx, -1)
                st.rerun()
            if top_c3.button(
                "▼",
                key=f"down_{idx}",
                disabled=(idx == len(st.session_state.steps) - 1),
                use_container_width=True,
            ):
                move_step(idx, 1)
                st.rerun()
            if top_c4.button("✕", key=f"del_{idx}", use_container_width=True):
                to_delete = idx

            if new_type in ("text", "math"):
                step["content"] = st.text_input(
                    "Conteúdo" if new_type == "text" else "Expressão LaTeX",
                    value=step.get("content", ""),
                    key=f"content_{idx}",
                )
                if new_type == "math" and step["content"].strip():
                    st.latex(step["content"])
            elif new_type == "graph":
                step["content"] = st.text_input(
                    "Função f(x)  (ex: x^2 - 4, 2x + 1, sin(x))",
                    value=step.get("content", "x^2 - 4"),
                    key=f"content_{idx}",
                )
                err = validate_graph_expr(step["content"])
                if err:
                    st.error(err)

                g1, g2, g3, g4 = st.columns(4)
                step["x_min"] = g1.number_input(
                    "X mín", value=float(step.get("x_min", -4.0)), step=1.0, key=f"xmin_{idx}"
                )
                step["x_max"] = g2.number_input(
                    "X máx", value=float(step.get("x_max", 4.0)), step=1.0, key=f"xmax_{idx}"
                )
                step["y_min"] = g3.number_input(
                    "Y mín", value=float(step.get("y_min", -5.0)), step=1.0, key=f"ymin_{idx}"
                )
                step["y_max"] = g4.number_input(
                    "Y máx", value=float(step.get("y_max", 5.0)), step=1.0, key=f"ymax_{idx}"
                )

                step["points"] = st.text_input(
                    "Pontos destacados (opcional, ex: (-2, 0), (2, 0), (0, -4))",
                    value=str(step.get("points", "")),
                    key=f"pts_{idx}",
                )

                a1, a2, a3, a4 = st.columns([1.2, 1.3, 0.9, 0.9])
                step["show_label"] = a1.checkbox(
                    "Exibir rótulo f(x)",
                    value=bool(step.get("show_label", True)),
                    key=f"lbl_{idx}",
                )
                step["show_area"] = a2.checkbox(
                    "Sombrear área",
                    value=bool(step.get("show_area", False)),
                    key=f"area_{idx}",
                )
                if step["show_area"]:
                    step["area_min"] = a3.number_input(
                        "De (a)", value=float(step.get("area_min", -2.0)), step=0.5, key=f"amin_{idx}"
                    )
                    step["area_max"] = a4.number_input(
                        "Até (b)", value=float(step.get("area_max", 2.0)), step=0.5, key=f"amax_{idx}"
                    )
                if step["show_area"]:
                    step["area_min"] = a2.number_input(
                        "De (a)", value=float(step.get("area_min", -2.0)), step=0.5, key=f"amin_{idx}"
                    )
                    step["area_max"] = a3.number_input(
                        "Até (b)", value=float(step.get("area_max", 2.0)), step=0.5, key=f"amax_{idx}"
                    )
            else:
                c_t1, c_t2 = st.columns(2)
                step["target_step"] = c_t1.number_input(
                    "Índice do passo alvo",
                    min_value=0,
                    max_value=max(len(st.session_state.steps) - 1, 0),
                    value=min(
                        int(step.get("target_step", 0)),
                        max(len(st.session_state.steps) - 1, 0),
                    ),
                    step=1,
                    key=f"target_{idx}",
                )
                step["tex"] = c_t2.text_input(
                    "Termo para riscar (vazio = tudo)",
                    value=str(step.get("tex", "")),
                    key=f"tex_{idx}",
                )

                target_idx = int(step["target_step"])
                target_content = (
                    st.session_state.steps[target_idx].get("content", "")
                    if target_idx < len(st.session_state.steps)
                    else ""
                )
                labels = get_match_labels(target_content, step["tex"])

                if len(labels) > 1:
                    all_indices = list(range(len(labels)))
                    saved = step.get("indices")
                    default_sel = (
                        [i for i in saved if i in all_indices]
                        if isinstance(saved, list)
                        else all_indices
                    )
                    step["indices"] = st.multiselect(
                        "Quais ocorrências riscar?",
                        options=all_indices,
                        default=default_sel,
                        format_func=lambda i: labels[i],
                        key=f"indices_{idx}_{target_idx}_{step['tex']}",
                    )
                else:
                    step.pop("indices", None)

            p1, p2, p3, p4 = st.columns([0.9, 1.2, 1.2, 1.1])
            step["color"] = p1.color_picker(
                "Cor", value=step.get("color", "#FFFFFF"), key=f"color_{idx}"
            )
            step["duration"] = p2.number_input(
                "Duração (s)",
                min_value=0.2,
                max_value=15.0,
                value=float(step.get("duration", 1.5)),
                step=0.1,
                key=f"dur_{idx}",
            )
            step["pause_after"] = p3.number_input(
                "Pausa após (s)",
                min_value=0.0,
                max_value=10.0,
                value=float(step.get("pause_after", st.session_state.default_pause)),
                step=0.1,
                key=f"pause_{idx}",
            )
            if new_type in ("text", "math"):
                if p4.checkbox(
                    "Caixa destaque",
                    value=(step.get("highlight") == "box"),
                    key=f"box_{idx}",
                ):
                    step["highlight"] = "box"
                else:
                    step.pop("highlight", None)

    if to_delete is not None:
        st.session_state.steps.pop(to_delete)
        st.rerun()

with col_preview:
    st.markdown('<div class="cm-section-title">RENDERIZAÇÃO E PREVIEW</div>', unsafe_allow_html=True)

    render_btn = st.button(
        "▶ Gerar Vídeo (.mp4)",
        type="primary",
        use_container_width=True,
        disabled=(len(st.session_state.steps) == 0),
    )

    if render_btn:
        run_id = uuid.uuid4().hex[:8]
        run_dir = TMP_DIR / run_id
        media_dir = run_dir / "media"
        run_dir.mkdir(parents=True, exist_ok=True)

        script_file = run_dir / "script.yaml"
        script_file.write_text(
            yaml.dump(build_yaml_dict(), sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )

        env = os.environ.copy()
        env["MATH_SCRIPT_PATH"] = str(script_file)
        env["MATH_QUALITY"] = quality_key

        out_name = f"render_{run_id}.mp4"
        cmd = [
            sys.executable,
            "-m",
            "manim",
            str(ROOT_DIR / "src" / "scene.py"),
            "MathVideoScene",
            "--media_dir",
            str(media_dir),
            "-o",
            out_name,
        ]

        with st.spinner("Renderizando animação..."):
            result = subprocess.run(
                cmd,
                cwd=str(ROOT_DIR),
                env=env,
                capture_output=True,
                text=True,
            )

        if result.returncode != 0:
            st.error("Erro ao renderizar o vídeo:")
            st.code(result.stderr or result.stdout)
        else:
            mp4_path = next(media_dir.rglob(out_name), None)
            if mp4_path and mp4_path.exists():
                st.session_state.video_bytes = mp4_path.read_bytes()
                st.session_state.render_info = (
                    f"RENDER #{run_id.upper()}  ·  {quality_label[1]}  ·  {len(st.session_state.steps)} passos"
                )
                st.success("Vídeo gerado.")
            else:
                st.error("Renderização concluída, mas o .mp4 não foi encontrado.")

    st.markdown("<div style='height: 0.6rem'></div>", unsafe_allow_html=True)

    if st.session_state.video_bytes:
        if st.session_state.render_info:
            st.markdown(
                f'<div class="cm-video-meta">{st.session_state.render_info}</div>',
                unsafe_allow_html=True,
            )
        st.video(st.session_state.video_bytes)
        st.download_button(
            "Baixar vídeo (.mp4)",
            data=st.session_state.video_bytes,
            file_name="construmath_video.mp4",
            mime="video/mp4",
            use_container_width=True,
        )
    else:
        st.info("Configure os passos à esquerda e clique em **▶ Gerar Vídeo (.mp4)**.")