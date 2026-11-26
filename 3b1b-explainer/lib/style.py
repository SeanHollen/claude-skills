"""Shared look, pacing and auto-stepping for 3b1b-style manim explainers. `from style import *`."""
from manim import *
from contextlib import contextmanager
import numpy as np

BG = "#0e0f12"
FG = "#e9e4dc"
MUTED = "#9a958d"
BLU = "#58c4dd"
YEL = "#f6d860"
TEA = "#5cd0b3"
RED_ = "#fc6255"
GRY = "#2a2d35"

config.background_color = BG


def T(s, size=30, color=FG):
    return Text(s, font_size=size, color=color, font="DejaVu Sans")


def M(s, size=44, color=FG):
    return MathTex(s, font_size=size, color=color)


def read_time(text):
    """Seconds a viewer needs to read text that just appeared (~3 words/s + 1 s to notice)."""
    return 0.6 + 0.12 * len(str(text).split())


class Base(Scene):
    """Every play() starts a new interactive step (a saved manim section), except:
    - the play right after title() or caption() joins that step (title/caption + its animation),
    - plays inside `with self.group():` form one step,
    - scenes with auto = False only get steps from caption() and step()."""
    cap = None
    auto = True
    _started = False
    _join = False
    _merge = 0

    def _maybe_new_step(self):
        if self._started and not self._join and self._merge == 0:
            self.next_section(name="step")
        self._join = False
        self._started = True

    def play(self, *anims, **kw):
        if self.auto and not all(isinstance(a, Wait) for a in anims):   # wait() is play(Wait()): never a step
            self._maybe_new_step()
        super().play(*anims, **kw)
        if self.auto and anims and all(isinstance(a, FadeOut) for a in anims):
            self._join = True   # don't end a step on a cleared screen
        texts = [a.mobject for a in anims if isinstance(a, Write)]
        if texts:
            n = sum(len(getattr(m, "tex_string", "") or getattr(m, "text", "") or "") for m in texts)
            self.wait(min(1.5, max(0.6, 0.03 * n)))

    @contextmanager
    def group(self):
        """All plays inside form a single step."""
        if self.auto:
            self._maybe_new_step()
            self._join = True
        self._merge += 1
        try:
            yield
        finally:
            self._merge -= 1

    def step(self, name="step"):
        """Force a new step here."""
        self.next_section(name=name)
        self._join = True
        self._started = True

    def caption(self, s, wait=None):
        if self.cap is not None and not self.auto:
            self.step(s)
        new = T(s, 28, FG).to_edge(DOWN, buff=0.45)
        if new.width > 12.5:
            new.scale_to_fit_width(12.5)
        if self.cap is None:
            self.play(FadeIn(new, shift=UP * 0.2), run_time=0.5)
        else:
            self.play(FadeOut(self.cap, shift=UP * 0.2), FadeIn(new, shift=UP * 0.2), run_time=0.5)
        self.cap = new
        self.wait(read_time(s) if wait is None else wait)
        self._join = True

    def title(self, s):
        t = T(s, 34, BLU).to_edge(UP, buff=0.4)
        self.play(FadeIn(t), run_time=0.5)
        self._join = True
        return t


def grid(n, side, color, fill=0.12):
    g = VGroup(*[Square(side, stroke_color=color, stroke_width=1.5, fill_color=color, fill_opacity=fill)
                 for _ in range(n * n)])
    g.arrange_in_grid(n, n, buff=0.06)
    return g


