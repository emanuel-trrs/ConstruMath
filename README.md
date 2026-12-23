<p align="center">
  <img src="assets/logo.png" alt="ConstruMath" width="320" />
</p>

<h1 align="center">ConstruMath</h1>

<p align="center">
  Gerador open-source de vídeos verticais (9:16) de resolução matemática com efeito de escrita à mão em LaTeX.
</p>

<p align="center">
  <img src="[https://img.shields.io/badge/Python-3.11+-00A9D5?style=flat-square&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.11+-00A9D5?style=flat-square&logo=python&logoColor=white)" alt="Python" />
  <img src="[https://img.shields.io/badge/Manim-CE-FFCE00?style=flat-square](https://img.shields.io/badge/Manim-CE-FFCE00?style=flat-square)" alt="Manim CE" />
  <img src="[https://img.shields.io/badge/Streamlit-Studio-111111?style=flat-square&logo=streamlit&logoColor=white](https://img.shields.io/badge/Streamlit-Studio-111111?style=flat-square&logo=streamlit&logoColor=white)" alt="Streamlit" />
</p>

---

## Sobre o projeto

O **ConstruMath** automatiza a criação de vídeos curtos de matemática no formato vertical (Reels, Shorts e TikTok). Em vez de animar manualmente cada linha em editores de vídeo, você descreve o passo a passo da resolução pela interface web (ou em um arquivo YAML) e a engine renderiza a animação completa em `.mp4`.

## Demonstração

https://github.com/user-attachments/assets/b00db80d-79c2-447a-af25-afa18e4a67ff

### Recursos principais

- **Escrita à mão com rastreamento de lápis:** animação customizada (`PencilWrite`) que percorre o contorno vetorial de cada glifo SVG/LaTeX em tempo real e adapta a cor do lápis a cada etapa.
- **Cancelamento preciso de termos:** localiza ocorrências específicas dentro de frações, raízes e potências usando mascaramento por `\phantom` em LaTeX, permitindo escolher exatamente quais ocorrências riscar (ex.: cortar apenas os fatores externos em `\frac{4(x + 4)}{4}`).
- **Auto-scroll de câmera:** acompanha verticalmente resoluções longas sem cortar o conteúdo.
- **ConstruMath Studio (UI):** interface em Streamlit com preview instantâneo de LaTeX, reordenação de passos, importação/exportação de roteiros `.yaml`, presets de resolução (540p, 720p e 1080p 60fps) e download direto do vídeo.

---

## Pré-requisitos

Além do Python 3.11+, o Manim precisa de duas dependências instaladas no sistema:

- **FFmpeg** (para codificação do `.mp4`)
- **Distribuição LaTeX** — [MiKTeX](https://miktex.org/) no Windows ou TeX Live no Linux/macOS (para renderização das equações `MathTex`)

---

## Instalação

```bash
git clone https://github.com/emanuel-trrs/ConstruMath.git
cd ConstruMath

python -m venv .venv
```

Ative o ambiente virtual e instale as dependências:

**Windows (PowerShell):**
```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Como usar

### 1. Pelo Studio (interface web)

```bash
streamlit run app.py
```

Monte os passos no editor visual, ajuste cores, tempos e pausas, selecione a qualidade na barra lateral e clique em **Gerar Vídeo (.mp4)**.

### 2. Via linha de comando (CLI)

Você também pode renderizar um roteiro `.yaml` diretamente pelo Manim:

```bash
manim -pqh src/scene.py MathVideoScene
```

### Exemplo de roteiro (`examples/demo_equacao.yaml`)

```yaml
config:
  default_pause: 0.6

steps:
  - type: text
    content: "Simplifique a fração:"
    color: "#FFFFFF"
    duration: 1.4

  - type: math
    content: "\\frac{4x + 8}{4}"
    color: "#00A9D5"
    duration: 1.8

  - type: math
    content: "= \\frac{4(x + 2)}{4}"
    color: "#FFFFFF"
    duration: 2.0

  - type: cancel
    target_step: 2
    tex: "4"
    indices: [0, 1]
    color: "#FFCE00"
    duration: 0.8

  - type: math
    content: "= x + 2"
    color: "#FFCE00"
    highlight: box
    duration: 1.5
    pause_after: 1.5
```

---

## Estrutura do projeto

```text
├── .streamlit/
│   └── config.toml          # Tema dark da interface
├── assets/
│   ├── logo.jpg             # Identidade visual
│   └── bg_pattern.jpg       # Textura de fundo do Studio
├── examples/
│   └── demo_equacao.yaml    # Roteiro de demonstração
├── src/
│   ├── components.py        # Lápis vetorial, grid e animação PencilWrite
│   └── scene.py             # Engine Manim, auto-scroll e cancelamento via \phantom
├── app.py                   # Interface web (ConstruMath Studio)
└── requirements.txt
```

---

## Licença

Distribuído sob a licença MIT.
