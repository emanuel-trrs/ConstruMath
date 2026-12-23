import base64
import math
import os
import re
import subprocess
import sys
import uuid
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


def img_to_data_uri(path: Path) -> str:
    ext = path.suffix.lstrip(".").lower()
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/{mime};base64,{b64}"


LOGO_PATH = find_asset("logo")

st.set_page_config(
    page_title="ConstruMath · Studio",
    page_icon=str(LOGO_PATH) if LOGO_PATH else None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Ícones Duotone SVG (inspirados no estilo outline branco + acento deslocado)
# ---------------------------------------------------------------------------
DUOTONE_ICONS = {
    "text": """
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none">
            <rect x="6" y="4" width="14" height="5" rx="2" fill="#00A9D5" opacity="0.55"/>
            <path d="M5 6.5H19M12 6.5V19M8.5 19H15.5" stroke="#F8FAFC" stroke-width="1.7" stroke-linecap="round"/>
        </svg>
    """,
    "math": """
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none">
            <circle cx="14.5" cy="12" r="5.5" fill="#00A9D5" opacity="0.5"/>
            <path d="M18 5H7L13.5 12L7 19H18" stroke="#F8FAFC" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
    """,
    "cancel": """
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none">
            <circle cx="13.5" cy="11.5" r="5.5" fill="#FFCE00" opacity="0.5"/>
            <path d="M5 19L19 5M7 9H17M7 15H17" stroke="#F8FAFC" stroke-width="1.7" stroke-linecap="round"/>
        </svg>
    """,
    "graph": """
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none">
            <path d="M6 17C9 17 10.5 7 14 7C16.5 7 17.5 13 20 13V18H6V17Z" fill="#00A9D5" opacity="0.45"/>
            <path d="M4 4V19H20" stroke="#F8FAFC" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M6.5 15.5C9 15.5 10.5 7.5 13.5 7.5C16 7.5 17 12.5 19.5 12.5" stroke="#F8FAFC" stroke-width="1.7" stroke-linecap="round"/>
        </svg>
    """,
}

STEP_META = {
    "text": ("Texto", ":material/title:"),
    "math": ("Equação", ":material/functions:"),
    "cancel": ("Riscar", ":material/ink_eraser:"),
    "graph": ("Gráfico", ":material/show_chart:"),
}

# ---------------------------------------------------------------------------
# CSS — Dark Minimalista, Glassmorphism, Sem Sidebar e Toasts Customizados
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap');

    :root {
        --cm-bg: #090A0F;
        --cm-surface: rgba(20, 22, 30, 0.78);
        --cm-surface-solid: #13151D;
        --cm-surface-hover: rgba(30, 34, 46, 0.92);
        --cm-border: rgba(255, 255, 255, 0.08);
        --cm-border-strong: rgba(255, 255, 255, 0.16);
        --cm-cyan: #00A9D5;
        --cm-yellow: #FFCE00;
        --cm-danger: #EF4444;
        --cm-text: #F8FAFC;
        --cm-muted: #94A3B8;
    }

    html, body, .stApp, button, input, select, textarea, h1, h2, h3, h4, p, label, span {
        font-family: 'Montserrat', sans-serif;
    }
    .katex, .katex * {
        font-family: KaTeX_Main, 'Times New Roman', serif !important;
    }

    /* Remove completamente sidebar e chrome padrão do Streamlit */
    section[data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"],
    #MainMenu,
    footer {
        display: none !important;
    }
    [data-testid="stHeader"] {
        background: transparent !important;
        height: 0.5rem !important;
    }

    /* Fundo dark clean com brilho ambiente sutil */
    .stApp,
    [data-testid="stAppViewContainer"] {
        background-color: var(--cm-bg) !important;
        background-image:
            radial-gradient(ellipse 65% 45% at 15% 0%, rgba(0, 169, 213, 0.13), transparent 60%),
            radial-gradient(ellipse 50% 40% at 88% 5%, rgba(255, 206, 0, 0.07), transparent 55%) !important;
        color: var(--cm-text);
    }

    .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1380px !important;
    }

    /* Barra superior estilo SaaS dark glass */
    .cm-brand {
        display: flex;
        align-items: center;
        gap: 0.9rem;
        padding: 0.25rem 0;
    }
    .cm-brand-logo {
        width: 82px;
        height: 82px;
        border-radius: 13px;
        object-fit: cover;
        border: 1.5px solid rgba(0, 169, 213, 0.55);
        box-shadow: 0 0 22px rgba(0, 169, 213, 0.32), 0 4px 12px rgba(0, 0, 0, 0.45);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .cm-brand-logo:hover {
        transform: scale(1.04);
        box-shadow: 0 0 28px rgba(0, 169, 213, 0.5), 0 6px 16px rgba(0, 0, 0, 0.5);
    }
    .cm-brand-name {
        font-size: 1.6rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        color: #FFFFFF;
        line-height: 1;
    }
    .cm-brand-name span {
        color: var(--cm-cyan);
    }
    .cm-version-pill {
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--cm-yellow);
        background: rgba(255, 206, 0, 0.10);
        border: 1px solid rgba(255, 206, 0, 0.28);
        padding: 0.2rem 0.55rem;
        border-radius: 999px;
    }
    .cm-divider {
        height: 1px;
        background: linear-gradient(90deg, rgba(255,255,255,0.02), rgba(255,255,255,0.12), rgba(255,255,255,0.02));
        margin: 0.65rem 0 1.35rem 0;
    }

    /* Cabeçalho discreto de painel */
    .cm-panel-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 0.85rem;
    }
    .cm-panel-title {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: var(--cm-muted);
    }
    .cm-panel-count {
        font-size: 0.74rem;
        font-weight: 600;
        color: var(--cm-cyan);
        background: rgba(0, 169, 213, 0.10);
        border: 1px solid rgba(0, 169, 213, 0.25);
        padding: 0.15rem 0.6rem;
        border-radius: 999px;
    }

    /* Faixa visual de ícones duotone acima dos botões */
    .cm-tool-strip {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 0.6rem;
        margin-bottom: 0.35rem;
    }
    .cm-tool-icon-box {
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 0.4rem 0 0.15rem 0;
        opacity: 0.92;
    }

    /* Botão primário (Gerar Vídeo) — pill limpa com destaque */
    button[kind="primary"] {
        background: linear-gradient(135deg, #FFCE00 0%, #FFB800 100%) !important;
        color: #090A0F !important;
        border: none !important;
        border-radius: 999px !important;
        font-weight: 800 !important;
        font-size: 0.85rem !important;
        letter-spacing: 0.04em !important;
        padding: 0.65rem 1.25rem !important;
        box-shadow: 0 4px 20px rgba(255, 206, 0, 0.22) !important;
        transition: all 0.18s ease !important;
    }
    button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 8px 26px rgba(255, 206, 0, 0.34) !important;
    }

    /* Botões secundários e popovers — dark glass limpo */
    button[kind="secondary"],
    div[data-testid="stPopover"] > button {
        background-color: var(--cm-surface) !important;
        color: var(--cm-text) !important;
        border: 1px solid var(--cm-border) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 0.82rem !important;
        transition: all 0.16s ease !important;
    }
    button[kind="secondary"]:hover,
    div[data-testid="stPopover"] > button:hover {
        background-color: var(--cm-surface-hover) !important;
        border-color: rgba(0, 169, 213, 0.55) !important;
        color: #FFFFFF !important;
    }

    /* Cartões de passo (Expanders) */
    div[data-testid="stExpander"] {
        background: var(--cm-surface) !important;
        backdrop-filter: blur(12px);
        border: 1px solid var(--cm-border) !important;
        border-radius: 12px !important;
        margin-bottom: 0.65rem !important;
        transition: border-color 0.16s ease;
    }
    div[data-testid="stExpander"]:hover {
        border-color: var(--cm-border-strong) !important;
    }
    div[data-testid="stExpander"] summary {
        font-weight: 600 !important;
        font-size: 0.86rem !important;
        color: var(--cm-text) !important;
        padding: 0.65rem 0.9rem !important;
    }

    /* Inputs e selects */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        background-color: rgba(9, 10, 15, 0.72) !important;
        border: 1px solid var(--cm-border) !important;
        border-radius: 8px !important;
    }
    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within {
        border-color: var(--cm-cyan) !important;
        box-shadow: 0 0 0 1px rgba(0, 169, 213, 0.3) !important;
    }

    /* Preview de vídeo */
    .stApp video {
        border: 1px solid var(--cm-border-strong) !important;
        border-radius: 14px !important;
        box-shadow: 0 18px 42px rgba(0, 0, 0, 0.55), 0 0 0 1px rgba(0, 169, 213, 0.18) !important;
        background-color: #050609 !important;
        width: 100%;
    }
    .cm-empty-preview {
        border: 1px dashed var(--cm-border-strong);
        border-radius: 14px;
        background: rgba(20, 22, 30, 0.42);
        padding: 3.5rem 1.5rem;
        text-align: center;
        color: var(--cm-muted);
        font-size: 0.86rem;
        line-height: 1.6;
    }
    .cm-video-meta {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: var(--cm-surface);
        border: 1px solid var(--cm-border);
        border-radius: 10px;
        padding: 0.55rem 0.9rem;
        font-size: 0.76rem;
        font-weight: 600;
        color: var(--cm-muted);
        margin-bottom: 0.75rem;
    }
    .cm-video-meta strong {
        color: var(--cm-cyan);
    }

    /* Estilização do Toast nativo do Streamlit */
    div[data-testid="stToastContainer"] {
        top: 1.1rem !important;
        right: 1.25rem !important;
        bottom: auto !important;
    }
    div[data-testid="stToast"] {
        background: rgba(17, 20, 29, 0.94) !important;
        backdrop-filter: blur(14px) !important;
        color: #F8FAFC !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        border-left: 4px solid var(--cm-cyan) !important;
        border-radius: 12px !important;
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.55) !important;
        padding: 0.85rem 1.05rem !important;
        font-size: 0.84rem !important;
        font-weight: 500 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Estado inicial
# ---------------------------------------------------------------------------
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

if "quality_key" not in st.session_state:
    st.session_state.quality_key = "low"
if "video_bytes" not in st.session_state:
    st.session_state.video_bytes = None
if "render_info" not in st.session_state:
    st.session_state.render_info = ""
if "last_error_log" not in st.session_state:
    st.session_state.last_error_log = ""
if "pending_toast" not in st.session_state:
    st.session_state.pending_toast = None

QUALITY_OPTIONS = {
    "low": "Rascunho · 540×960 (30fps)",
    "medium": "HD · 720×1280 (30fps)",
    "high": "Full HD · 1080×1920 (60fps)",
}


def notify(message: str, kind: str = "info"):
    icons = {
        "success": ":material/check_circle:",
        "error": ":material/error:",
        "warning": ":material/warning:",
        "info": ":material/info:",
    }
    st.toast(message, icon=icons.get(kind, ":material/info:"))


# Dispara toast pendente após st.rerun()
if st.session_state.pending_toast:
    msg, kind = st.session_state.pending_toast
    st.session_state.pending_toast = None
    notify(msg, kind)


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


def validate_steps_before_render(steps: list[dict]) -> list[str]:
    issues = []
    for idx, step in enumerate(steps):
        num = idx + 1
        stype = step.get("type", "text")
        if stype in ("text", "math") and not str(step.get("content", "")).strip():
            issues.append(f"Passo {num:02d}: o conteúdo não pode ficar vazio.")
        elif stype == "graph":
            err = validate_graph_expr(str(step.get("content", "")))
            if err:
                issues.append(f"Passo {num:02d}: {err}")
            if float(step.get("x_max", 4)) <= float(step.get("x_min", -4)):
                issues.append(f"Passo {num:02d}: X máx precisa ser maior que X mín.")
            if float(step.get("y_max", 5)) <= float(step.get("y_min", -5)):
                issues.append(f"Passo {num:02d}: Y máx precisa ser maior que Y mín.")
    return issues


def friendly_render_error(raw_log: str) -> str:
    low = raw_log.lower()
    if "latex error" in low or "dvisvgm" in low or "tex" in low and "error" in low:
        return "Erro de sintaxe LaTeX em uma das equações. Confira chaves e comandos."
    if "ffmpeg" in low:
        return "FFmpeg não encontrado ou falhou ao unir o vídeo."
    if "zerodivisionerror" in low:
        return "Divisão por zero detectada ao calcular o gráfico."
    if "syntaxerror" in low or "nameerror" in low:
        return "Expressão matemática inválida em um passo de gráfico."
    return "Falha na renderização do Manim. Abra os detalhes técnicos abaixo."


# ---------------------------------------------------------------------------
# Barra Superior (sem sidebar)
# ---------------------------------------------------------------------------
nav_brand, nav_spacer, nav_cfg, nav_yaml = st.columns([2.4, 2.2, 1.0, 1.0], vertical_alignment="center")

with nav_brand:
    logo_html = (
        f'<img src="{img_to_data_uri(LOGO_PATH)}" class="cm-brand-logo" />'
        if LOGO_PATH
        else ""
    )
    st.markdown(
        f"""
        <div class="cm-brand">
            {logo_html}
            <div class="cm-brand-name">Constru<span>Math</span></div>
            <span class="cm-version-pill">v1.1</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

with nav_cfg:
    with st.popover("Configurações", icon=":material/tune:", use_container_width=True):
        st.session_state.quality_key = st.selectbox(
            "Qualidade de renderização",
            options=list(QUALITY_OPTIONS.keys()),
            format_func=lambda k: QUALITY_OPTIONS[k],
            index=list(QUALITY_OPTIONS.keys()).index(st.session_state.quality_key),
        )
        st.session_state.default_pause = st.slider(
            "Pausa padrão entre passos (s)",
            0.0,
            3.0,
            st.session_state.default_pause,
            0.1,
        )
        if st.button("Aplicar pausa a todos os passos", use_container_width=True):
            for i, s in enumerate(st.session_state.steps):
                s["pause_after"] = st.session_state.default_pause
                st.session_state[f"pause_{i}"] = float(st.session_state.default_pause)
            st.session_state.pending_toast = (
                f"Pausa de {st.session_state.default_pause:.1f}s aplicada a todos os passos.",
                "success",
            )
            st.rerun()

with nav_yaml:
    with st.popover("Roteiro", icon=":material/folder_open:", use_container_width=True):
        uploaded = st.file_uploader("Importar roteiro (.yaml)", type=["yaml", "yml"])
        if uploaded is not None:
            try:
                loaded = yaml.safe_load(uploaded.read().decode("utf-8"))
                if isinstance(loaded, dict) and "steps" in loaded:
                    st.session_state.steps = loaded["steps"]
                    st.session_state.default_pause = float(
                        loaded.get("config", {}).get("default_pause", 0.6)
                    )
                    notify("Roteiro YAML importado com sucesso.", "success")
                else:
                    notify("O arquivo YAML não contém a chave 'steps'.", "warning")
            except Exception as exc:
                notify(f"Erro ao ler YAML: {exc}", "error")

        yaml_text = yaml.dump(build_yaml_dict(), sort_keys=False, allow_unicode=True)
        st.download_button(
            "Exportar roteiro (.yaml)",
            data=yaml_text,
            file_name="roteiro_construmath.yaml",
            mime="text/yaml",
            icon=":material/download:",
            use_container_width=True,
        )

st.markdown('<div class="cm-divider"></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Área Principal — Editor (esquerda) + Preview (direita)
# ---------------------------------------------------------------------------
col_editor, col_preview = st.columns([1.4, 1.0], gap="large")

with col_editor:
    st.markdown(
        f"""
        <div class="cm-panel-head">
            <span class="cm-panel-title">Roteiro e Ferramentas</span>
            <span class="cm-panel-count">{len(st.session_state.steps)} passos</span>
        </div>
        <div class="cm-tool-strip">
            <div class="cm-tool-icon-box">{DUOTONE_ICONS["text"]}</div>
            <div class="cm-tool-icon-box">{DUOTONE_ICONS["math"]}</div>
            <div class="cm-tool-icon-box">{DUOTONE_ICONS["cancel"]}</div>
            <div class="cm-tool-icon-box">{DUOTONE_ICONS["graph"]}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    b1, b2, b3, b4 = st.columns(4)
    if b1.button("Texto", icon=":material/add:", use_container_width=True):
        st.session_state.steps.append(
            {"type": "text", "content": "Novo texto", "color": "#FFFFFF", "duration": 1.4}
        )
        st.session_state.pending_toast = ("Passo de texto adicionado.", "info")
        st.rerun()
    if b2.button("Equação", icon=":material/add:", use_container_width=True):
        st.session_state.steps.append(
            {"type": "math", "content": "x = 2", "color": "#00A9D5", "duration": 1.6}
        )
        st.session_state.pending_toast = ("Passo de equação adicionado.", "info")
        st.rerun()
    if b3.button("Riscar", icon=":material/add:", use_container_width=True):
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
        st.session_state.pending_toast = ("Cancelamento de termo adicionado.", "info")
        st.rerun()
    if b4.button("Gráfico", icon=":material/add:", use_container_width=True):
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
        st.session_state.pending_toast = ("Passo de gráfico adicionado.", "info")
        st.rerun()

    st.markdown("<div style='height: 0.75rem'></div>", unsafe_allow_html=True)

    to_delete = None

    for idx, step in enumerate(st.session_state.steps):
        stype = step.get("type", "text")
        type_title, type_icon = STEP_META.get(stype, (stype.upper(), ":material/layers:"))
        preview_snippet = str(step.get("content", step.get("tex", ""))).strip()
        if len(preview_snippet) > 34:
            preview_snippet = preview_snippet[:34] + "…"
        label = (
            f"{idx + 1:02d}  ·  {type_title}  —  {preview_snippet}"
            if preview_snippet
            else f"{idx + 1:02d}  ·  {type_title}"
        )

        with st.expander(label, expanded=(idx == len(st.session_state.steps) - 1), icon=type_icon):
            top_c1, top_c2, top_c3, top_c4 = st.columns([2.5, 0.55, 0.55, 0.55])
            new_type = top_c1.selectbox(
                "Tipo",
                ["text", "math", "cancel", "graph"],
                index=["text", "math", "cancel", "graph"].index(stype),
                format_func=lambda t: STEP_META[t][0],
                key=f"type_{idx}",
                label_visibility="collapsed",
            )
            step["type"] = new_type

            if top_c2.button(
                "",
                icon=":material/arrow_upward:",
                key=f"up_{idx}",
                disabled=(idx == 0),
                use_container_width=True,
                help="Mover para cima",
            ):
                move_step(idx, -1)
                st.rerun()
            if top_c3.button(
                "",
                icon=":material/arrow_downward:",
                key=f"down_{idx}",
                disabled=(idx == len(st.session_state.steps) - 1),
                use_container_width=True,
                help="Mover para baixo",
            ):
                move_step(idx, 1)
                st.rerun()
            if top_c4.button(
                "",
                icon=":material/delete:",
                key=f"del_{idx}",
                use_container_width=True,
                help="Remover passo",
            ):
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
                    st.caption(f":red[{err}]")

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
                    "Rótulo f(x)",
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

            else:
                c_t1, c_t2 = st.columns(2)
                max_steps = max(len(st.session_state.steps), 1)
                current_target = min(int(step.get("target_step", 0)) + 1, max_steps)
                target_display = c_t1.number_input(
                    "Passo alvo",
                    min_value=1,
                    max_value=max_steps,
                    value=current_target,
                    step=1,
                    key=f"target_{idx}",
                )
                step["target_step"] = int(target_display) - 1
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

            p1, p2, p3, p4 = st.columns([0.85, 1.2, 1.2, 1.15])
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
                    "Destaque",
                    value=(step.get("highlight") == "box"),
                    key=f"box_{idx}",
                ):
                    step["highlight"] = "box"
                else:
                    step.pop("highlight", None)

    if to_delete is not None:
        st.session_state.steps.pop(to_delete)
        st.session_state.pending_toast = (f"Passo {to_delete + 1:02d} removido.", "warning")
        st.rerun()

with col_preview:
    st.markdown(
        f"""
        <div class="cm-panel-head">
            <span class="cm-panel-title">Preview 9:16</span>
            <span class="cm-panel-count">{QUALITY_OPTIONS[st.session_state.quality_key].split(" · ")[0]}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_btn = st.button(
        "Gerar Vídeo (.mp4)",
        type="primary",
        icon=":material/play_arrow:",
        use_container_width=True,
        disabled=(len(st.session_state.steps) == 0),
    )

    if render_btn:
        st.session_state.last_error_log = ""
        issues = validate_steps_before_render(st.session_state.steps)
        if issues:
            for issue in issues[:3]:
                notify(issue, "error")
        else:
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
            env["MATH_QUALITY"] = st.session_state.quality_key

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
                raw_err = result.stderr or result.stdout
                st.session_state.last_error_log = raw_err
                notify(friendly_render_error(raw_err), "error")
            else:
                mp4_path = next(media_dir.rglob(out_name), None)
                if mp4_path and mp4_path.exists():
                    st.session_state.video_bytes = mp4_path.read_bytes()
                    st.session_state.render_info = (
                        f"#{run_id.upper()} · {QUALITY_OPTIONS[st.session_state.quality_key]}"
                    )
                    notify("Vídeo renderizado com sucesso!", "success")
                else:
                    notify("Renderização concluída, mas o .mp4 não foi encontrado.", "error")

    st.markdown("<div style='height: 0.65rem'></div>", unsafe_allow_html=True)

    if st.session_state.last_error_log:
        with st.expander("Detalhes técnicos do último erro", expanded=False, icon=":material/bug_report:"):
            st.code(st.session_state.last_error_log)

    if st.session_state.video_bytes:
        if st.session_state.render_info:
            st.markdown(
                f'<div class="cm-video-meta"><span>Último render</span><strong>{st.session_state.render_info}</strong></div>',
                unsafe_allow_html=True,
            )
        st.video(st.session_state.video_bytes)
        st.download_button(
            "Baixar vídeo (.mp4)",
            data=st.session_state.video_bytes,
            file_name="construmath_video.mp4",
            mime="video/mp4",
            icon=":material/download:",
            use_container_width=True,
        )
    else:
        st.markdown(
            """
            <div class="cm-empty-preview">
                Monte os passos à esquerda e clique em<br/>
                <strong style="color:#F8FAFC;">Gerar Vídeo (.mp4)</strong> para visualizar aqui.
            </div>
            """,
            unsafe_allow_html=True,
        )