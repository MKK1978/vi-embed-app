"""How the page looks: styling and the connection diagram. No app logic here."""

from html import escape

NAME = "Visual Investigator Demo Builder"

# SAS palette: midnight #032954, blue #0766D1, medium blue #4398F9, light blue #C4DEFD, slate #7E889A
BASE = """
[data-testid="stHeader"] { background: transparent; }
.dot { width: .6rem; height: .6rem; border-radius: 50%; background: #7E889A; flex: none; }
.dot.on { background: #1FA652; box-shadow: 0 0 0 4px #1FA6522B; }
.dot.saved { background: #E8A317; box-shadow: 0 0 0 4px #E8A3172B; }
.dot.lost { background: #D3352B; box-shadow: 0 0 0 4px #D3352B2B; }
"""

SET_UP = BASE + """
.block-container { max-width: none; padding: 0; }
.st-key-page > [data-testid="stHorizontalBlock"], .st-key-page [data-testid="stHorizontalBlock"]:first-child { gap: 0; }
.st-key-brand { background: #032954; min-height: 100vh; padding: clamp(2rem, 9vh, 5.5rem) clamp(1.5rem, 4vw, 4rem) 2rem; }
.brand-name { color: #fff; font-size: clamp(1.9rem, 3.1vw, 2.9rem); font-weight: 650; line-height: 1.1;
  letter-spacing: -.02em; margin: 0; text-wrap: balance; max-width: 12em; }
.brand-text { color: #C4DEFD; font-size: 1.05rem; line-height: 1.55; max-width: 34ch; margin: 1rem 0 0; }
.st-key-brand [data-testid="stImage"] { width: 100%; max-width: 460px; margin-top: clamp(1rem, 5vh, 3rem); }
.st-key-brand [data-testid="stImage"] img { width: 100%; height: auto; }
.for-screen-readers { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
.st-key-setup { max-width: 460px; width: 100%; margin: 0 auto; padding: clamp(2rem, 11vh, 7rem) 1.5rem 2.5rem; }
.setup-title { color: #032954; font-size: 1.5rem; font-weight: 650; line-height: 1.25; margin: 0; }
@media (max-width: 640px) {
  .st-key-brand { min-height: 0; padding: 2.5rem 1.5rem 1rem; }
  .st-key-brand [data-testid="stImage"] { max-width: 280px; margin: .5rem auto 0; }
  .st-key-setup { padding-top: 1.5rem; }
}
"""

CHAT = BASE + """
.block-container, [data-testid="stBottomBlockContainer"] { max-width: 860px; }
.block-container { padding-top: 1.1rem; }
[data-testid="stLayoutWrapper"]:has(> .st-key-bar) { position: sticky; top: 0; z-index: 99; }
.st-key-bar { border-bottom: 1px solid #C4DEFD; padding-bottom: .6rem; margin-bottom: .75rem; background: #fff;
  padding-top: .5rem; }
.bar-name { color: #032954; font-size: 1.05rem; font-weight: 650; line-height: 1.3; }
.bar-lights { display: flex; flex-wrap: wrap; gap: .2rem 1.25rem; margin-top: .3rem; padding-left: 4px; }
.bar-lights span.item { display: inline-flex; align-items: center; gap: .55rem; color: #4A5A74; font-size: .85rem; }
.welcome { color: #032954; font-size: clamp(1.6rem, 4vw, 2.2rem); font-weight: 650; letter-spacing: -.015em;
  line-height: 1.15; margin: 14vh 0 .5rem; }
.welcome-text { color: #4A5A74; font-size: 1.05rem; margin: 0 0 .5rem; }
[data-testid="stChatMessage"] { background: transparent; padding-left: 0; }
[class*="st-key-user-"] [data-testid="stChatMessage"] { background: #0766D1; border-radius: 18px 18px 4px 18px;
  padding: .6rem 1rem; width: fit-content; max-width: 80%; margin-left: auto; gap: 0; }
[class*="st-key-user-"] [data-testid="stChatMessage"] > *:first-child { display: none; }
[class*="st-key-user-"] [data-testid="stChatMessage"] p { color: #fff; }
"""


# Streamlit shows the diagram as a picture, so its styles have to be inside it.
DIAGRAM = """
text { font-family: "Source Sans 3", "Segoe UI", Helvetica, Arial, sans-serif; fill: #fff; font-size: 14px; font-weight: 600; text-anchor: middle; }
text.state { fill: #A9C6EA; font-size: 12px; font-weight: 400; }
line { stroke: #3D608D; stroke-width: 2; stroke-dasharray: 3 7; stroke-linecap: round; }
line.on { stroke: #4398F9; stroke-width: 3; stroke-dasharray: none; }
line.lost { stroke: #FF8A80; }
circle.node { fill: #0A3A73; stroke: #3D608D; stroke-width: 2; }
circle.node.on { fill: #0766D1; stroke: #4398F9; }
circle.node.lost { stroke: #FF8A80; }
circle.lamp { fill: #7E889A; stroke: #032954; stroke-width: 3; }
circle.lamp.on { fill: #35C46C; }
circle.lamp.saved { fill: #F2B63C; }
circle.lamp.lost { fill: #FF6257; }
path { fill: none; stroke: #fff; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
"""


def styles(css: str) -> str:
    return f"<style>{css}</style>"


def _short(text: str, limit: int = 24) -> str:
    return escape(text if len(text) <= limit else text[: limit - 1] + "…")


def diagram(server: str, server_text: str, model: str, model_text: str) -> str:
    """Two links that light up as each part connects. server and model are "", "on" or "lost"."""
    both = "on" if server == model == "on" else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="460" height="310" viewBox="0 0 400 270"><style>{DIAGRAM}</style>
<line class="{server}" x1="86" y1="82" x2="200" y2="200"/><line class="{model}" x1="314" y1="82" x2="200" y2="200"/>
<g transform="translate(0 22)">
<circle class="node {server}" cx="86" cy="60" r="28"/><circle class="node {model}" cx="314" cy="60" r="28"/>
<path d="M93 67 l8 8 M94 57 a10 10 0 1 1 -20 0 a10 10 0 1 1 20 0"/>
<path d="M314 47 q2 11 13 13 q-11 2 -13 13 q-2 -11 -13 -13 q11 -2 13 -13 z"/>
<circle class="lamp {server}" cx="107" cy="41" r="8"/><circle class="lamp {model}" cx="335" cy="41" r="8"/></g>
<circle class="node {both}" cx="200" cy="200" r="34"/><path d="M185 188 h30 v20 h-17 l-7 7 v-7 h-6 z"/>
<text x="86" y="18">Visual Investigator</text><text class="state" x="86" y="36">{_short(server_text)}</text>
<text x="314" y="18">AI model</text><text class="state" x="314" y="36">{_short(model_text)}</text>
<text x="200" y="258">Demo Builder</text></svg>"""


def lights(server: str, server_text: str, model: str, model_text: str) -> str:
    return (
        f'<div class="bar-lights" role="status">'
        f'<span class="item"><span class="dot {server}"></span>{escape(server_text)}</span>'
        f'<span class="item"><span class="dot {model}"></span>{escape(model_text)}</span></div>'
    )
