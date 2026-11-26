"""Shared look + pacing for 3b1b-style manim explainers.
Copy next to your scene file and `from style import *`."""
from manim import *

BG = "#0e0f12"      # near-black blackboard
FG = "#e9e4dc"      # warm off-white text
MUTED = "#9a958d"   # axes, secondary labels
BLU = "#58c4dd"     # main object / first quantity
YEL = "#f6d860"     # the answer, the highlight, the punchline
TEA = "#5cd0b3"     # second quantity / "good"
RED_ = "#fc6255"    # junk, error, contradiction
GRY = "#2a2d35"     # zeroed-out / discarded

config.background_color = BG
FONT = "DejaVu Sans"


def T(s, size=30, color=FG):
    """Plain text (captions, labels)."""
    return Text(s, font_size=size, color=color, font=FONT)


def M(s, size=44, color=FG):
    """LaTeX math."""
    return MathTex(s, font_size=size, color=color)


def read_time(text):
    """Seconds a viewer needs to read text that just appeared: ~3 words/s + 1 s to notice."""
    return 1.0 + 0.33 * len(str(text).split())


class Base(Scene):
    """Scene with a bottom caption line and automatic reading pauses.

    - self.caption("...") replaces the caption and then WAITS read_time() so it can be read.
    - Any self.play(Write(formula)) automatically waits 1.2-3 s afterwards.
    Never stack a new caption or formula on top of one the viewer hasn't had time to read.
    """
    cap = None

    def play(self, *anims, **kw):
        super().play(*anims, **kw)
        texts = [a.mobject for a in anims if isinstance(a, Write)]
        if texts:
            n = sum(len(getattr(m, "tex_string", "") or getattr(m, "text", "") or "") for m in texts)
            self.wait(min(3.0, max(1.2, 0.05 * n)))

    def caption(self, s, wait=None):
        new = T(s, 28, FG).to_edge(DOWN, buff=0.45)
        if new.width > 12.5:
            new.scale_to_fit_width(12.5)
        if self.cap is None:
            self.play(FadeIn(new, shift=UP * 0.2), run_time=0.5)
        else:
            self.play(FadeOut(self.cap, shift=UP * 0.2), FadeIn(new, shift=UP * 0.2), run_time=0.5)
        self.cap = new
        self.wait(read_time(s) if wait is None else wait)

    def title(self, s):
        t = T(s, 34, BLU).to_edge(UP, buff=0.4)
        self.play(FadeIn(t), run_time=0.5)
        return t


def grid(n, side, color, fill=0.12):
    """n×n matrix of squares (row-major: g[i*n+j])."""
    g = VGroup(*[Square(side, stroke_color=color, stroke_width=1.5, fill_color=color, fill_opacity=fill)
                 for _ in range(n * n)])
    g.arrange_in_grid(n, n, buff=0.06)
    return g
