"""Manim scenes for the Matmul Pseudocode page, one per algorithm.
Render: cd scenes && manim -qm algos.py  (all scenes), see build.sh."""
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


# 1 ------------------------------------------------------------------
class Schoolbook(Base):
    def construct(self):
        self.title("Schoolbook: one dot product per entry")
        n = 4
        A, B, C = grid(n, 0.55, BLU), grid(n, 0.55, TEA), grid(n, 0.55, YEL, 0.05)
        times, eq = M(r"\times"), M("=")
        row = VGroup(A, times, B, eq, C).arrange(RIGHT, buff=0.45).shift(UP * 0.2)
        labels = VGroup(M("A", 40, BLU).next_to(A, UP), M("B", 40, TEA).next_to(B, UP), M("C", 40, YEL).next_to(C, UP))
        self.play(LaggedStart(*[FadeIn(m) for m in [A, times, B, eq, C]], lag_ratio=0.15), FadeIn(labels))
        count = ValueTracker(0)
        ctr = always_redraw(lambda: VGroup(T("multiplications:", 26, MUTED), Integer(int(count.get_value()), color=YEL, font_size=40))
                            .arrange(RIGHT).next_to(row, DOWN, buff=0.5))
        self.add(ctr)
        self.caption("Entry (1,1): row 1 of A times column 1 of B")

        def cell(i, j, slow):
            ra = VGroup(*[A[i * n + k] for k in range(n)])
            cb = VGroup(*[B[k * n + j] for k in range(n)])
            self.play(ra.animate.set_fill(opacity=0.45), cb.animate.set_fill(opacity=0.45), run_time=0.3 if slow else 0.12)
            for k in range(n):
                a, b = A[i * n + k], B[k * n + j]
                if slow:
                    dot = Dot(a.get_center(), color=YEL)
                    self.play(a.animate.set_fill(opacity=0.95), b.animate.set_fill(opacity=0.95),
                              dot.animate.move_to(C[i * n + j].get_center()), count.animate.increment_value(1), run_time=0.45)
                    self.remove(dot)
                else:
                    count.increment_value(1)
            self.play(C[i * n + j].animate.set_fill(opacity=0.8), ra.animate.set_fill(opacity=0.12), cb.animate.set_fill(opacity=0.12),
                      run_time=0.3 if slow else 0.1)

        cell(0, 0, True)
        self.caption("That's n multiplications for one entry")
        cell(0, 1, True)
        self.caption("Now do it for all n² entries")
        for r0 in range(n):
            with self.group():
                for idx in range(max(2, r0 * n), (r0 + 1) * n):
                    cell(idx // n, idx % n, False)
        self.play(Indicate(ctr))
        res = M(r"n^2 \text{ entries} \times n = n^3", 44, YEL).next_to(ctr, DOWN, buff=0.3)
        self.caption("Total work grows like n³")
        self.play(Write(res))
        self.wait(1.5)


# 2 ------------------------------------------------------------------
# Strassen's 7 products, as (A-side {block: sign}, B-side {block: sign}, expansion [(sign, a, b)])
STRASSEN_M = [
    ({"11": 1, "22": 1}, {"11": 1, "22": 1}, [(1, "11", "11"), (1, "11", "22"), (1, "22", "11"), (1, "22", "22")]),
    ({"21": 1, "22": 1}, {"11": 1}, [(1, "21", "11"), (1, "22", "11")]),
    ({"11": 1}, {"12": 1, "22": -1}, [(1, "11", "12"), (-1, "11", "22")]),
    ({"22": 1}, {"21": 1, "11": -1}, [(1, "22", "21"), (-1, "22", "11")]),
    ({"11": 1, "12": 1}, {"22": 1}, [(1, "11", "22"), (1, "12", "22")]),
    ({"21": 1, "11": -1}, {"11": 1, "12": 1}, [(1, "21", "11"), (1, "21", "12"), (-1, "11", "11"), (-1, "11", "12")]),
    ({"12": 1, "22": -1}, {"21": 1, "22": 1}, [(1, "12", "21"), (1, "12", "22"), (-1, "22", "21"), (-1, "22", "22")]),
]
STRASSEN_TEX = [
    r"M_1=(A_{11}+A_{22})(B_{11}+B_{22})", r"M_2=(A_{21}+A_{22})\,B_{11}", r"M_3=A_{11}\,(B_{12}-B_{22})",
    r"M_4=A_{22}\,(B_{21}-B_{11})", r"M_5=(A_{11}+A_{12})\,B_{22}", r"M_6=(A_{21}-A_{11})(B_{11}+B_{12})",
    r"M_7=(A_{12}-A_{22})(B_{21}+B_{22})"]
# Output blocks: (name, [(sign, M index)], target expansion tex)
STRASSEN_C = [
    ("C_{11}", [(1, 0), (1, 3), (-1, 4), (1, 6)], r"A_{11}B_{11}+A_{12}B_{21}"),
    ("C_{12}", [(1, 2), (1, 4)], r"A_{11}B_{12}+A_{12}B_{22}"),
    ("C_{21}", [(1, 1), (1, 3)], r"A_{21}B_{11}+A_{22}B_{21}"),
    ("C_{22}", [(1, 0), (-1, 1), (1, 2), (1, 5)], r"A_{21}B_{12}+A_{22}B_{22}"),
]


class Strassen(Base):
    auto = False
    def blocks(self, name, color, side=0.95):
        sq = VGroup(*[Square(side, stroke_color=color, fill_color=color, fill_opacity=0.12) for _ in range(4)]).arrange_in_grid(2, 2, buff=0.05)
        keys = ["11", "12", "21", "22"]
        labs = VGroup(*[M(f"{name}_{{{k}}}", 30, color).move_to(sq[i]) for i, k in enumerate(keys)])
        g = VGroup(sq, labs)
        g.cell = {k: sq[i] for i, k in enumerate(keys)}
        return g

    def construct(self):
        ttl = self.title("Strassen: 7 block products instead of 8")

        # --- Part 1: the obvious way --------------------------------------
        A, B = self.blocks("A", BLU), self.blocks("B", TEA)
        C = self.blocks("C", YEL)
        top = VGroup(A, M(r"\times"), B, M("="), C).arrange(RIGHT, buff=0.35).shift(UP * 1.5)
        self.play(FadeIn(top))
        self.caption("Split each matrix into four blocks")
        rows = VGroup(*[M(s, 36) for s in [r"C_{11}=A_{11}B_{11}+A_{12}B_{21}", r"C_{12}=A_{11}B_{12}+A_{12}B_{22}",
                                            r"C_{21}=A_{21}B_{11}+A_{22}B_{21}", r"C_{22}=A_{21}B_{12}+A_{22}B_{22}"]])
        rows.arrange_in_grid(2, 2, buff=(0.8, 0.3)).shift(DOWN * 1.2)
        self.caption("Each output block is a sum of two block products")
        for i, r in enumerate(rows):
            if i:
                self.step(f"row {i}")
            self.play(FadeIn(r, shift=UP * 0.1), Indicate(C[0][i], color=YEL), run_time=0.8)
            self.wait(0.5)
        n8 = T("4 blocks × 2 products = 8 multiplications", 28, RED_).next_to(rows, DOWN, buff=0.35)
        self.play(FadeIn(n8))
        self.caption("Strassen found a way to use only 7")
        self.play(FadeOut(VGroup(rows, n8, C, top[3])))

        # --- Part 2: build each M_i on the blocks ---------------------------
        ab = VGroup(A, top[1], B)
        self.play(ab.animate.scale(0.8).to_corner(UL, buff=0.5).shift(DOWN * 0.7))
        mlist = VGroup()
        self.caption("Each product multiplies a sum of A blocks by a sum of B blocks")
        for i, (aside, bside, _) in enumerate(STRASSEN_M):
            if i > 1:
                self.step(f"M{i + 1}")
            # One play sets every block: lit for this product, back to plain otherwise.
            # (Un-lighting the previous product happens here, at the start of the step,
            # so each step ENDS fully lit with its formula showing.)
            lights = []
            for k, c in A.cell.items():
                sg = aside.get(k)
                lights.append(c.animate.set_fill(BLU if sg is None else (YEL if sg > 0 else RED_), 0.12 if sg is None else 0.75))
            for k, c in B.cell.items():
                sg = bside.get(k)
                lights.append(c.animate.set_fill(TEA if sg is None else (YEL if sg > 0 else RED_), 0.12 if sg is None else 0.75))
            lights += [t.animate.set_opacity(0.5) for t in mlist]
            tex = M(STRASSEN_TEX[i], 32)
            tex[0][:2].set_color(YEL)
            if mlist:
                tex.next_to(mlist, DOWN, aligned_edge=LEFT, buff=0.16)
            else:
                tex.next_to(ab, RIGHT, buff=0.6).align_to(ab, UP)
            self.play(*lights, run_time=0.5)
            self.play(FadeIn(tex, shift=LEFT * 0.2), run_time=0.6)
            self.wait(0.6)
            mlist.add(tex)
            if i == 0:
                self.caption("Yellow = add the block, red = subtract it")
        self.caption("Only 7 multiplications. Now combine them")
        self.play(*[c.animate.set_fill(BLU, 0.12) for c in A.cell.values()], *[c.animate.set_fill(TEA, 0.12) for c in B.cell.values()],
                  *[t.animate.set_opacity(1) for t in mlist], run_time=0.5)
        self.wait(0.8)
        self.play(FadeOut(VGroup(ab, mlist)))

        # --- Part 3: expand each C block and watch terms cancel --------------
        def term_tex(sign, a, b):
            return M(("+" if sign > 0 else "-") + f"A_{{{a}}}B_{{{b}}}", 36)

        for ci, (cname, combo, target) in enumerate(STRASSEN_C):
            head_s = (cname + "=" + "".join(("+" if s > 0 else "-") + f"M_{{{m + 1}}}" for s, m in combo)).replace("=+", "=")
            head = M(head_s, 42, YEL).next_to(ttl, DOWN, buff=0.35)
            self.play(Write(head))
            if ci == 0:
                self.caption("Write out each M and expand the products")
            # rows of expanded terms
            rws = VGroup()
            terms = []  # (signed, a, b, mobject)
            for s, m in combo:
                lab = M(("+" if s > 0 else "-") + f"M_{{{m + 1}}}:", 36, MUTED)
                ts = [term_tex(s * t[0], t[1], t[2]) for t in STRASSEN_M[m][2]]
                row = VGroup(lab, *ts).arrange(RIGHT, buff=0.25)
                rws.add(row)
                for t, mob in zip(STRASSEN_M[m][2], ts):
                    terms.append([s * t[0], t[1], t[2], mob])
            rws.arrange(DOWN, aligned_edge=LEFT, buff=0.28).next_to(head, DOWN, buff=0.4)
            if rws.width > 12.5:
                rws.scale_to_fit_width(12.5)
            for ri, row in enumerate(rws):
                if ci == 0 and ri:
                    self.step("row")
                self.play(FadeIn(row, shift=UP * 0.1), run_time=0.6)
                self.wait(0.3)
            if ci == 0:
                self.caption("Matching + and − terms cancel")
            else:
                self.step(cname + " cancel")
            # cancel pairs
            used = set()
            for i, tt in enumerate(terms):
                si, ai, bi, mi = tt[:4]
                if i in used:
                    continue
                for j in range(i + 1, len(terms)):
                    sj, aj, bj, mj = terms[j][:4]
                    if j not in used and ai == aj and bi == bj and si == -sj:
                        used |= {i, j}
                        if ci == 0 and len(used) > 2:
                            self.step("cancel")
                        l1 = Line(mi.get_left(), mi.get_right(), color=RED_, stroke_width=4)
                        l2 = Line(mj.get_left(), mj.get_right(), color=RED_, stroke_width=4)
                        self.play(Indicate(mi, color=RED_), Indicate(mj, color=RED_), run_time=0.5 if ci == 0 else 0.35)
                        self.play(Create(l1), Create(l2), mi.animate.set_opacity(0.25), mj.animate.set_opacity(0.25),
                                  run_time=0.5 if ci == 0 else 0.35)
                        self.add(l1, l2)
                        terms[i].append(l1); terms[j].append(l2)
                        break
            if ci:
                self.step(cname + " result")
            keep = [t[3] for k, t in enumerate(terms) if k not in used]
            self.play(*[k.animate.set_color(TEA) for k in keep])
            res = M(cname + "=" + target, 42, TEA).next_to(rws, DOWN, buff=0.45)
            check = T("matches", 28, TEA).next_to(res, RIGHT, buff=0.3)
            self.caption("What's left is exactly the right answer" if ci == 0 else f"Only the right terms survive", None)
            self.play(TransformFromCopy(VGroup(*keep), res[0]), run_time=1.0)
            self.play(FadeIn(check))
            self.wait(1.5)
            leftover = VGroup(head, rws, res, check, *[x for t in terms for x in t[4:]])
            if ci < len(STRASSEN_C) - 1:
                self.step(STRASSEN_C[ci + 1][0])   # the clear-out starts the next block's step
                self.play(FadeOut(leftover))

        # --- Part 4: recursion ------------------------------------------------
        self.caption("Then do the same trick inside each of the 7 products")
        self.play(FadeOut(leftover))
        root = Dot(UP * 2.2, radius=0.12, color=YEL)
        lvl1 = VGroup(*[Dot(radius=0.09, color=YEL) for _ in range(7)]).arrange(RIGHT, buff=1.2).shift(UP * 0.9)
        e1 = VGroup(*[Line(root.get_center(), d.get_center(), stroke_color=MUTED, stroke_width=2) for d in lvl1])
        self.play(FadeIn(root), Create(e1), FadeIn(lvl1))
        lvl2, e2 = VGroup(), VGroup()
        for d in lvl1:
            kids = VGroup(*[Dot(radius=0.05, color=YEL) for _ in range(7)]).arrange(RIGHT, buff=0.12).move_to(d.get_center() + DOWN * 1.3)
            lvl2.add(*kids)
            e2.add(*[Line(d.get_center(), k.get_center(), stroke_color=MUTED, stroke_width=1) for k in kids])
        self.play(Create(e2), FadeIn(lvl2), run_time=1.2)
        cnt = M(r"1 \;\to\; 7 \;\to\; 49 \;\to\; \dots \;\to\; 7^k", 40).next_to(lvl2, DOWN, buff=0.4)
        self.play(Write(cnt))
        res = M(r"n = 2^k \;\Rightarrow\; 7^k = n^{\log_2 7} \approx n^{2.807}", 46, YEL).move_to(cnt)
        self.caption("Saving one product per level changes the exponent")
        self.play(ReplacementTransform(cnt, res))
        self.wait(0.5)


# 3 ------------------------------------------------------------------
class Pan(Base):
    auto = False   # hand-placed steps; each ends on its key picture

    def construct(self):
        ttl = self.title("Pan: one product, three useful terms")
        n = 3

        # --- Part A: every multiplication is a triple (i, j, k) -------------
        def mgrid(name, color):
            g = grid(n, 0.8, color)
            labs = VGroup(*[M(f"{name}_{{{r + 1}{c + 1}}}", 30, color).move_to(g[r * n + c]) for r in range(n) for c in range(n)])
            return VGroup(g, labs)
        A, B, C = mgrid("a", BLU), mgrid("b", TEA), mgrid("C", YEL)
        row = VGroup(A, M(r"\times"), B, M("="), C).arrange(RIGHT, buff=0.35).shift(UP * 0.9)
        self.play(FadeIn(row))
        self.caption("Matrix multiplication C = AB, here 3×3")
        self.play(A[0][1].animate.set_fill(YEL, 0.85), B[0][5].animate.set_fill(YEL, 0.85), C[0][2].animate.set_fill(YEL, 0.85),
                  A[1][1].animate.set_color(BG), B[1][5].animate.set_color(BG), C[1][2].animate.set_color(BG))
        t1 = M(r"a_{12}\,b_{23} \;\longrightarrow\; \text{added into } C_{13}", 40).shift(DOWN * 1.5)
        self.play(Write(t1))
        self.caption("Each multiplication a_ij · b_jk lands in one entry, C_ik")
        gen = M(r"a_{ij}\,b_{jk} \longrightarrow C_{ik}", 44, YEL).next_to(t1, DOWN, buff=0.35)
        self.play(Write(gen))

        self.caption("So every multiplication is named by three indices (i, j, k)")
        self.play(FadeOut(VGroup(row, t1, gen)))
        trip = [(i, j, k) for i in range(1, 4) for j in range(1, 4) for k in range(1, 4)]
        boxes = VGroup(*[VGroup(Square(0.78, stroke_color=MUTED, stroke_width=1.5, fill_color=BLU, fill_opacity=0.15),
                                T(f"{i}{j}{k}", 24, FG)) for i, j, k in trip]).arrange_in_grid(3, 9, buff=0.08).shift(UP * 0.4)
        self.play(LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.03))
        cnt = M(r"n^3 = 27 \text{ multiplications (schoolbook)}", 38).next_to(boxes, DOWN, buff=0.4)
        self.play(Write(cnt))

        self.caption("Pan's idea: group them in threes by rotating the indices")
        grp = [trip.index(t) for t in [(1, 2, 3), (2, 3, 1), (3, 1, 2)]]
        self.play(*[boxes[g][0].animate.set_fill(YEL, 0.75) for g in grp])
        rot = M(r"(i,j,k)\;\to\;(j,k,i)\;\to\;(k,i,j)", 40, YEL).next_to(boxes, DOWN, buff=0.4)
        self.play(ReplacementTransform(cnt, rot))

        # --- Part B: the aggregate product -----------------------------------
        self.caption("These are three terms we need, in three different entries")
        self.play(FadeOut(VGroup(boxes, rot)))
        need = M(r"a_{12}b_{23}\to C_{13},\quad a_{23}b_{31}\to C_{21},\quad a_{31}b_{12}\to C_{32}", 36, TEA).shift(UP * 2.65)
        self.play(Write(need))

        self.caption("Pan adds up their a's and their b's and multiplies once")
        P = M(r"P=(a_{12}+a_{23}+a_{31})\,(b_{23}+b_{31}+b_{12})", 40, YEL).shift(UP * 1.85)
        self.play(Write(P))

        self.caption("Then P is added into all three entries")
        add = M(r"C_{13} \mathrel{+}= P,\quad C_{21} \mathrel{+}= P,\quad C_{32} \mathrel{+}= P", 36).shift(UP * 1.1)
        self.play(Write(add))

        self.caption("Multiplied out, P puts 9 products into each entry: 27 terms")
        a_l, b_l, outs = ["a_{12}", "a_{23}", "a_{31}"], ["b_{23}", "b_{31}", "b_{12}"], ["C_{13}", "C_{21}", "C_{32}"]
        panels = VGroup()
        for o in outs:
            cells = VGroup(*[Square(0.62, stroke_color=MUTED, stroke_width=1, fill_color=RED_, fill_opacity=0.45) for _ in range(9)])
            cells.arrange_in_grid(3, 3, buff=0.05)
            cl = VGroup(*[M(b, 28, MUTED).next_to(cells[c], UP, buff=0.08) for c, b in enumerate(b_l)])
            head = M(r"\text{into } " + o, 32, YEL).next_to(cl, UP, buff=0.1)
            panels.add(VGroup(cells, cl, head))
        panels.arrange(RIGHT, buff=0.8).shift(DOWN * 1.2 + RIGHT * 0.5)
        rl = VGroup(*[M(a, 28, MUTED).next_to(panels[0][0][r * 3], LEFT, buff=0.1) for r, a in enumerate(a_l)])
        self.play(FadeIn(panels), FadeIn(rl))

        self.caption("Exactly 3 of them are terms we need (green)")
        good = [panels[0][0][0 * 3 + 0], panels[1][0][1 * 3 + 1], panels[2][0][2 * 3 + 2]]
        self.play(*[g.animate.set_fill(TEA, 0.95) for g in good])

        self.caption("The other 24 are junk (red) that must be cancelled")
        junk = VGroup(*[c for p in panels for c in p[0] if all(c is not g for g in good)])
        self.play(junk.animate.set_fill(RED_, 0.85))

        self.caption("3 of them (blue) mix all three indices; Pan cancels these with a mirrored second set of products")
        # A_ij B_ki -> C_kj, A_jk B_ij -> C_ik, A_ki B_jk -> C_ji  (i,j,k = 1,2,3)
        diag = [panels[2][0][0 * 3 + 1], panels[0][0][1 * 3 + 2], panels[1][0][2 * 3 + 0]]
        self.play(*[d.animate.set_fill(BLU, 0.9) for d in diag])

        self.caption("The other 21 reuse an index pair, which makes them cheap to cancel")
        rest = VGroup(*[c for c in junk if all(c is not d for d in diag)])
        self.play(rest.animate.set_stroke(YEL, width=2))

        self.caption("Still, one multiplication did the work of three")
        third = M(r"\approx n^3/3 \text{ multiplications}", 34, YEL).next_to(panels, DOWN, buff=0.12)
        self.play(Write(third))

        # --- Part C: junk is cheap to cancel ----------------------------------
        self.caption("Take one junk term: a12 · b31 landing in C13")
        jc = panels[0][0][0 * 3 + 1]
        ring = SurroundingRectangle(jc, color=YEL, buff=0.04, stroke_width=4)
        self.play(Create(ring))

        self.caption("Its b and its entry share the same pair (1, 3); the middle index is free")
        self.play(FadeOut(VGroup(panels, rl, ring, third, add, P, need)))
        j1 = M(r"a_{1\,\mathbf{2}}\,b_{31} \longrightarrow C_{13}", 44, RED_).shift(UP * 2.2)
        jg = M(r"\text{pattern: } a_{i\,j}\,b_{ki} \longrightarrow C_{ik}\quad (j \text{ free})", 38).next_to(j1, DOWN, buff=0.35)
        self.play(Write(j1))
        self.play(Write(jg))

        self.caption("Every group (1, j, 3) leaves the same kind of junk in C13")
        stack = VGroup(*[M(fr"a_{{1{j}}}\,b_{{31}} \to C_{{13}}", 40, RED_) for j in (1, 2, 3)]).arrange(DOWN, buff=0.25).shift(DOWN * 0.6 + LEFT * 2.8)
        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.2) for s in stack], lag_ratio=0.3))

        self.caption("One product cancels all of them at once")
        br = Brace(stack, RIGHT, color=YEL)
        Q = M(r"Q=(a_{11}+a_{12}+a_{13})\,b_{31}", 40, YEL).next_to(br, RIGHT, buff=0.3)
        Q2 = M(r"C_{13} \mathrel{-}= Q", 40, YEL).next_to(Q, DOWN, buff=0.25)
        self.play(GrowFromCenter(br), Write(Q))
        self.play(Write(Q2), *[s.animate.set_opacity(0.3) for s in stack],
                  *[Create(Line(s.get_left(), s.get_right(), color=RED_, stroke_width=4)) for s in stack])

        self.caption("That's one product per pair (i, k): about n² per kind of junk")
        sq = M(r"\text{junk cost} \sim n^2 \;\ll\; n^3", 44, TEA).to_edge(DOWN, buff=1.25)
        self.play(Write(sq))

        # --- Part D: the count -------------------------------------------------
        self.caption("Pan's exact count for n × n")
        self.play(FadeOut(Group(*[m for m in self.mobjects if m is not ttl and m is not self.cap])))
        tot = M(r"\frac{n^3 - 4n}{3} \;+\; 6n^2", 56, YEL).shift(UP * 1.9)
        tl = VGroup(T("grouped products", 22, MUTED).next_to(tot, DOWN, buff=0.25).shift(LEFT * 1.3),
                    T("junk corrections", 22, MUTED).next_to(tot, DOWN, buff=0.25).shift(RIGHT * 1.7))
        self.play(Write(tot))
        self.play(FadeIn(tl))

        self.caption("At n = 70 that beats the schoolbook count")
        L = 7.5
        b1 = Rectangle(width=L, height=0.5, fill_color=MUTED, fill_opacity=0.7, stroke_width=0)
        b2 = Rectangle(width=L * 143640 / 343000, height=0.5, fill_color=YEL, fill_opacity=0.9, stroke_width=0)
        VGroup(b1, b2).arrange(DOWN, aligned_edge=LEFT, buff=0.45).shift(DOWN * 0.7 + LEFT * 1.2)
        l1 = M(r"70^3 = 343{,}000", 32).next_to(b1, RIGHT, buff=0.3)
        l2 = M(r"143{,}640", 32, YEL).next_to(b2, RIGHT, buff=0.3)
        self.play(GrowFromEdge(b1, LEFT), FadeIn(l1))
        self.play(GrowFromEdge(b2, LEFT), FadeIn(l2))

        self.caption("Use it on 70 × 70 blocks, recursively, like Strassen")
        res = M(r"\omega \le \log_{70} 143{,}640 \approx 2.795", 46, YEL).to_edge(DOWN, buff=1.2)
        self.play(Write(res))
        self.wait(0.5)


# 4 ------------------------------------------------------------------
class Bini(Base):
    def construct(self):
        self.title("Bini: compute it approximately, then fix it")
        eps = ValueTracker(1.0)
        base = Line(LEFT * 5, LEFT * 1, stroke_color=MUTED).shift(DOWN * 1.2)
        cbar = Rectangle(width=1.0, height=2.0, fill_color=YEL, fill_opacity=0.8, stroke_width=0).next_to(base, UP, buff=0).shift(LEFT * 1)
        jbar = always_redraw(lambda: Rectangle(width=1.0, height=max(0.01, 2.2 * eps.get_value()), fill_color=RED_, fill_opacity=0.7,
                                               stroke_width=0).next_to(cbar, UP, buff=0))
        lab = M(r"C + \varepsilon \cdot \text{junk}", 40).next_to(base, DOWN).shift(LEFT * 1 + DOWN * 0.1)
        elab = always_redraw(lambda: VGroup(M(r"\varepsilon =", 38), DecimalNumber(eps.get_value(), num_decimal_places=2, font_size=38))
                             .arrange(RIGHT).move_to(LEFT * 3 + UP * 2.4))
        self.play(Create(base), FadeIn(cbar), FadeIn(lab))
        self.add(jbar, elab)
        self.caption("The products give the answer plus ε times junk")
        coef = always_redraw(lambda: VGroup(T("a coefficient 1/ε =", 26, MUTED),
                                            DecimalNumber(1 / eps.get_value(), num_decimal_places=1, font_size=36, color=RED_))
                             .arrange(RIGHT).move_to(RIGHT * 3.2 + UP * 2.4))
        for e in (0.5, 0.2, 0.05):
            self.play(eps.animate.set_value(e), run_time=1.2)
        self.add(coef)
        self.caption("Shrink ε and the junk shrinks, but 1/ε terms blow up")
        self.play(eps.animate.set_value(0.02), run_time=1.5)
        self.play(FadeOut(VGroup(base, cbar, lab)), FadeOut(jbar), FadeOut(elab), FadeOut(coef))
        self.remove(jbar, elab, coef)
        # interpolation
        ax = Axes(x_range=[0, 1.1, 0.25], y_range=[0, 4, 1], x_length=7, y_length=4, axis_config={"color": MUTED, "include_ticks": False})
        ax.shift(DOWN * 0.2)
        xl = M(r"\varepsilon", 36, MUTED).next_to(ax.x_axis, RIGHT)
        self.play(Create(ax), FadeIn(xl))
        f = lambda x: 1.2 + 1.6 * x + 0.8 * x * x
        self.caption("Instead, run it at a few values of ε")
        pts = VGroup(*[Dot(ax.c2p(x, f(x)), color=BLU, radius=0.1) for x in (0.35, 0.65, 0.95)])
        for pt in pts:
            self.play(GrowFromCenter(pt), run_time=0.6)
        curve = ax.plot(f, x_range=[0, 1.05], color=BLU)
        self.caption("Fit the polynomial through them, read off ε = 0")
        self.play(Create(curve), run_time=1.5)
        c0 = Dot(ax.c2p(0, f(0)), color=YEL, radius=0.13)
        cl = M("C", 44, YEL).next_to(c0, LEFT)
        self.play(GrowFromCenter(c0), Flash(c0, color=YEL))
        self.play(Write(cl))
        res = M(r"\text{exact answer, only a constant factor more work} \Rightarrow \omega \le 2.78", 34, YEL).next_to(ax, UP, buff=0.15)
        self.play(Write(res))
        self.wait(0.5)


# 5 ------------------------------------------------------------------
class Schonhage(Base):
    def construct(self):
        self.title("Schönhage: two products together cost less")
        m = n = 4

        def bar(k, color):
            return VGroup(*[Square(0.36, stroke_width=0, fill_color=color, fill_opacity=0.85) for _ in range(k)]).arrange(RIGHT, buff=0.05)
        b1 = bar(m * n, BLU)
        b2 = bar((m - 1) * (n - 1), TEA)
        l1 = M(r"\text{outer product } (4\times1)(1\times4):\ 16", 32, BLU)
        l2 = M(r"\text{inner product of length } 9:\ 9", 32, TEA)
        VGroup(l1, b1, l2, b2).arrange(DOWN, aligned_edge=LEFT, buff=0.25).shift(UP * 0.9 + LEFT * 0.5)
        self.play(FadeIn(l1))
        self.play(LaggedStart(*[FadeIn(s) for s in b1], lag_ratio=0.05))
        self.play(FadeIn(l2))
        self.play(LaggedStart(*[FadeIn(s) for s in b2], lag_ratio=0.05))
        self.caption("Done separately: 16 + 9 = 25 products")
        sep = M("16 + 9 = 25", 40, RED_).next_to(b1, RIGHT, buff=0.6)
        self.play(Write(sep))
        merged = bar(m * n + 1, YEL).next_to(b2, DOWN, buff=0.9, aligned_edge=LEFT)
        lm = M(r"\text{together (approximately): } 4\cdot4+1 = 17", 34, YEL).next_to(merged, UP, aligned_edge=LEFT)
        self.caption("Done together, sharing one approximate identity: 17")
        self.play(ReplacementTransform(VGroup(b1.copy(), b2.copy()), merged), run_time=1.5)
        self.play(FadeIn(lm))
        save = M(r"25 - 17 = 8 \text{ saved}", 36, TEA).next_to(lm, RIGHT, buff=0.5)
        self.play(Write(save))
        ineq = M(r"\sum_s (k_s m_s n_s)^{\omega/3} \;\le\; r", 50, YEL).shift(DOWN * 2.3)
        self.caption("His inequality turns any cheap bundle into a bound on ω")
        self.play(Write(ineq))
        self.wait(0.6)
        res = M(r"\omega \le 2.522", 50, YEL).next_to(ineq, RIGHT, buff=0.8)
        self.play(Write(res))
        self.wait(0.5)


# 6 ------------------------------------------------------------------
class Bundles(Base):
    def construct(self):
        self.title("Romani, Coppersmith–Winograd: better bundles")
        x0 = ValueTracker(2.522)
        ax = Axes(x_range=[2.40, 2.62, 0.05], y_range=[0, 3, 1], x_length=10, y_length=4.2,
                  axis_config={"color": MUTED, "include_ticks": True}, x_axis_config={"numbers_to_include": [2.45, 2.5, 2.55, 2.6],
                                                                                       "decimal_number_config": {"num_decimal_places": 2, "color": MUTED}})
        ax.shift(DOWN * 0.3)
        xl = M(r"\omega", 36, MUTED).next_to(ax.x_axis, RIGHT)
        self.play(Create(ax), FadeIn(xl))
        rline = DashedLine(ax.c2p(2.40, 1), ax.c2p(2.62, 1), color=TEA)
        rl = M("r", 38, TEA).next_to(rline, RIGHT)
        self.play(Create(rline), FadeIn(rl))
        curve = always_redraw(lambda: ax.plot(lambda x: np.exp(9 * (x - x0.get_value())), x_range=[2.40, 2.62], color=BLU))
        lhs = M(r"\sum (kmn)^{\omega/3}", 34, BLU).move_to(ax.c2p(2.43, 2.6))
        self.play(Create(curve))
        self.play(FadeIn(lhs))
        dot = always_redraw(lambda: Dot(ax.c2p(x0.get_value(), 1), color=YEL, radius=0.11))
        drop = always_redraw(lambda: DashedLine(ax.c2p(x0.get_value(), 1), ax.c2p(x0.get_value(), 0), color=YEL))
        self.add(drop, dot)
        self.caption("The bound on ω is where the bundle's sum reaches its cost r")
        val = always_redraw(lambda: DecimalNumber(x0.get_value(), num_decimal_places=3, font_size=40, color=YEL).next_to(dot, UR, buff=0.15))
        self.add(val)
        self.wait(1)
        self.caption("A bigger bundle for the same cost moves the crossing left")
        for v, who in [(2.517, "Romani 1982: 2.517"), (2.496, "Coppersmith–Winograd 1981: 2.496")]:
            if v < 2.5:
                self.step(who)
            self.play(x0.animate.set_value(v), run_time=1.6)
            t = T(who, 26, YEL).to_corner(UR, buff=0.9).shift(DOWN * (0.0 if v > 2.5 else 0.5))
            self.play(FadeIn(t))
        fin = M(r"\omega \le 2.496", 48, YEL).move_to(ax.c2p(2.43, 1.8))
        self.play(Write(fin))
        self.wait(0.5)


# 7 ------------------------------------------------------------------
class Laser(Base):
    def construct(self):
        self.title("Strassen's laser method")
        n = 8
        rng = np.random.default_rng(3)
        cells = VGroup(*[Square(0.55, stroke_color=MUTED, stroke_width=1, fill_color=BLU, fill_opacity=0.2 + 0.5 * rng.random())
                         for _ in range(n * n)]).arrange_in_grid(n, n, buff=0.04).shift(UP * 0.2)
        self.caption("Take a big tensor power: lots of overlapping pieces")
        self.play(LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.01))
        xl = T("x-variables", 22, MUTED).next_to(cells, LEFT)
        yl = T("y-variables", 22, MUTED).next_to(cells, UP, buff=0.15)
        self.play(FadeIn(xl), FadeIn(yl))
        self.caption("Pieces in the same row or column share variables, so they interfere")
        r = 2
        hl = SurroundingRectangle(VGroup(*cells[r * n:(r + 1) * n]), color=RED_, buff=0.03)
        self.play(Create(hl))
        self.play(FadeOut(hl))
        perm = [3, 6, 0, 5, 1, 7, 2, 4]
        keep = {i * n + perm[i] for i in range(n)}
        self.caption("The laser zeroes out variables until no two pieces share any")
        beam = Line(UP * 3.2, DOWN * 3.2, color=RED_, stroke_width=6).next_to(cells, LEFT, buff=0.1)
        self.play(FadeIn(beam))
        for col in range(n):
            x = cells[col].get_center()[0]
            fades = [cells[i * n + col].animate.set_fill(GRY, 0.15).set_stroke(GRY) for i in range(n) if i * n + col not in keep]
            survivors = [cells[i * n + col].animate.set_fill(YEL, 0.9) for i in range(n) if i * n + col in keep]
            self.play(beam.animate.set_x(x), *fades, *survivors, run_time=0.35)
        self.play(FadeOut(beam))
        kept = VGroup(*[cells[k] for k in sorted(keep)])
        rest = VGroup(*[c for i, c in enumerate(cells) if i not in keep])
        self.caption("What survives: independent matrix products")
        self.play(FadeOut(rest), FadeOut(xl), FadeOut(yl))
        self.play(kept.animate.arrange(RIGHT, buff=0.35).move_to(UP * 0.3), run_time=1.2)
        res = M(r"M \cdot (\text{size})^{\omega/3} \le R^N \;\Rightarrow\; \omega \le 2.479", 44, YEL).shift(DOWN * 1.5)
        self.play(Write(res))
        self.wait(0.5)


# 8 ------------------------------------------------------------------
class CW90(Base):
    def construct(self):
        self.title("Coppersmith–Winograd: hashing with a 3-AP-free set")
        N = 27
        nl = VGroup(*[Dot(radius=0.07, color=MUTED) for _ in range(N)]).arrange(RIGHT, buff=0.33).shift(UP * 1.6)
        nums = VGroup(*[Text(str(i), font_size=16, color=MUTED, font="DejaVu Sans").next_to(nl[i], DOWN, buff=0.12) for i in range(N)])
        self.play(FadeIn(nl), FadeIn(nums))
        S = [0, 1, 3, 4, 9, 10, 12, 13]
        self.caption("A set with no three numbers evenly spaced")
        self.play(*[nl[i].animate.set_color(YEL).scale(1.8) for i in S])
        self.wait(0.5)
        for a, b, c in [(0, 4, 8), (1, 9, 17), (3, 9, 15)]:
            arc1 = ArcBetweenPoints(nl[a].get_center(), nl[b].get_center(), angle=-PI / 2, color=TEA)
            arc2 = ArcBetweenPoints(nl[b].get_center(), nl[c].get_center(), angle=-PI / 2, color=RED_)
            x = Cross(nl[c], stroke_color=RED_, scale_factor=2.5)
            self.play(Create(arc1), run_time=0.5)
            self.play(Create(arc2), run_time=0.5)
            self.play(Create(x), run_time=0.4)
            self.play(FadeOut(VGroup(arc1, arc2, x)), run_time=0.3)
        self.caption("Every evenly spaced triple leaves the set")
        # hashed grid
        k = len(S)
        g = VGroup(*[Square(0.34, stroke_color=MUTED, stroke_width=1, fill_color=BLU, fill_opacity=0.5) for _ in range(k * k)])
        g.arrange_in_grid(k, k, buff=0.04).shift(DOWN * 0.6)
        xl = T("x-block hash", 22, MUTED).next_to(g, LEFT)
        yl = T("y-block hash", 22, MUTED).next_to(g, UP, buff=0.12)
        self.caption("Hash blocks; keep only those landing in the set")
        self.play(FadeOut(nums), VGroup(nl).animate.shift(UP * 0.4).set_opacity(0.4))
        self._join = True
        self.play(FadeIn(g), FadeIn(xl), FadeIn(yl))
        self.caption("Pieces fit together only when hashes form an evenly spaced triple")
        self.play(*[g[i * k + j].animate.set_fill(GRY if i != j else YEL, 0.15 if i != j else 0.9) for i in range(k) for j in range(k)],
                  run_time=1.5)
        self.caption("In the set, that forces all three equal: only the diagonal survives")
        res = M(r"\text{CW tensor, border rank } q+2 \;\Rightarrow\; \omega \le 2.3755", 36, YEL).to_edge(DOWN, buff=1.0)
        self.play(Write(res))
        self.wait(0.5)


# 9 ------------------------------------------------------------------
class Powers(Base):
    def construct(self):
        self.title("Higher powers of the CW tensor")
        sq = Square(2.6, stroke_color=BLU, fill_color=BLU, fill_opacity=0.15).shift(LEFT * 4.2 + UP * 0.4)
        self.play(FadeIn(sq))
        nl = NumberLine(x_range=[2.3720, 2.3760, 0.001], length=7.2, color=MUTED, include_numbers=True,
                        decimal_number_config={"num_decimal_places": 3, "color": MUTED}, font_size=22).shift(RIGHT * 2 + DOWN * 0.6)
        self.play(Create(nl))
        recs = [(2, 2.3755, "CW 1990, power 2"), (4, 2.3737, "Stothers, power 4"), (8, 2.37287, "V. Williams, power 8"),
                (32, 2.37286, "Le Gall, power 32")]
        lines = None
        mark = None
        self.caption("Apply the laser to bigger and bigger powers")
        for i, (p, v, who) in enumerate(recs):
            if 0 < i:
                self.step(who)
            k = min(p, 16)
            new = VGroup(*[Line(sq.get_corner(UL) + RIGHT * 2.6 * t / k, sq.get_corner(DL) + RIGHT * 2.6 * t / k, stroke_width=1, color=BLU)
                           for t in range(1, k)],
                         *[Line(sq.get_corner(UL) + DOWN * 2.6 * t / k, sq.get_corner(UR) + DOWN * 2.6 * t / k, stroke_width=1, color=BLU)
                           for t in range(1, k)])
            pl = M(f"\\text{{CW}}^{{\\otimes {p}}}", 40, BLU).next_to(sq, DOWN)
            m = VGroup(Triangle(color=YEL, fill_opacity=1).scale(0.12).rotate(PI).next_to(nl.n2p(v), UP, buff=0.05),
                       T(who, 20, YEL))
            m[1].next_to(m[0], UP, buff=0.1)
            m[1].shift(UP * 0.42 * [0, 1, 0, 2][i])
            anims = [Create(new), FadeIn(m)]
            if lines is not None:
                anims += [FadeOut(lines), FadeOut(plab)]
            if mark is not None:
                anims.append(mark.animate.set_opacity(0.35))
            self.play(*anims, FadeIn(pl), run_time=1.0)
            lines, mark, plab = new, m, pl
            self.wait(0.4)
        self.caption("Huge bookkeeping, solved by computer. Gains in the 4th decimal")
        self.wait(0.5)


# 10 -----------------------------------------------------------------
class Refined(Base):
    def construct(self):
        self.title("Refined lasers and asymmetric hashing")
        cols = []
        for name, k, xpos in [("x", 4, -4), ("y", 6, 0), ("z", 3, 4)]:
            b = VGroup(*[RoundedRectangle(corner_radius=0.08, width=1.6, height=0.42, stroke_color=BLU, fill_color=BLU, fill_opacity=0.25)
                         for _ in range(k)]).arrange(DOWN, buff=0.12).move_to(RIGHT * xpos + UP * 0.4)
            lab = M(name, 40, BLU).next_to(b, UP)
            cols.append(VGroup(lab, b))
        self.caption("Hash x, y and z with different splits instead of the same one")
        self.play(*[FadeIn(c) for c in cols])
        self.wait(0.6)
        a = cols[0][1][1]
        b1 = cols[1][1][2]
        b2 = cols[1][1][3]
        l1 = Line(a.get_right(), b1.get_left(), color=YEL)
        l2 = Line(a.get_right(), b2.get_left(), color=RED_)
        self.play(Create(l1), Create(l2))
        self.caption("Two survivors collide on a shared block")
        self.play(a.animate.set_stroke(RED_, width=4).set_fill(RED_, 0.35))
        old = T("old: throw both away", 24, MUTED).shift(DOWN * 1.9 + LEFT * 3)
        new = T("new: zero just a sliver and keep both", 24, YEL).shift(DOWN * 1.9 + RIGHT * 2.5)
        self.play(FadeIn(old))
        self.wait(0.6)
        sliver = Rectangle(width=0.4, height=0.42, fill_color=GRY, fill_opacity=1, stroke_width=0).align_to(a, RIGHT).align_to(a, UP)
        self.play(FadeIn(new), FadeIn(sliver), l2.animate.set_color(YEL))
        self.caption("Each paper keeps a bit more of the tensor")
        self.play(FadeOut(VGroup(*cols, l1, l2, old, new, sliver)))
        nl = NumberLine(x_range=[2.3710, 2.3730, 0.0005], length=10, color=MUTED, include_numbers=True,
                        decimal_number_config={"num_decimal_places": 4, "color": MUTED}, font_size=22).shift(DOWN * 0.3)
        self.play(Create(nl))
        recs = [(2.3728596, "2020"), (2.371866, "2022"), (2.371552, "2023"), (2.371339, "2024"), (2.371177, "2026")]
        d = Dot(nl.n2p(recs[0][0]), color=YEL, radius=0.12)
        lab = T(recs[0][1], 26, YEL).next_to(d, UP)
        self.play(FadeIn(d), FadeIn(lab))
        for v, y in recs[1:]:
            self.step(y)
            ghost = d.copy().set_opacity(0.3)
            self.add(ghost)
            self.play(d.animate.move_to(nl.n2p(v)), Transform(lab, T(y, 26, YEL).next_to(nl.n2p(v), UP, buff=0.3)), run_time=0.8)
        self.caption("Slow, steady progress. Then October 2026 happened")
        self.wait(0.5)


# 11 -----------------------------------------------------------------
class Packing(Base):
    def construct(self):
        ttl = self.title("Polynomial packing: c + 2 products from c")
        # a=b=2, c=5. coefficient positions 0..7
        w = 0.7
        P = 8
        def slot(i, y):
            return np.array([(i - (P - 1) / 2) * w, y, 0])
        def strip(start, length, color, y, label=None, op=0.8, h=None):
            r = VGroup(*[Rectangle(width=w - 0.06, height=h or (w - 0.06), stroke_width=0, fill_color=color, fill_opacity=op)
                         .move_to(slot(start + t, y)) for t in range(length)])
            if label:
                l = M(label, 26, color).next_to(r, LEFT, buff=0.2)
                return VGroup(r, l)
            return VGroup(r)
        axis = VGroup(*[Text(str(i), font_size=18, color=MUTED, font="DejaVu Sans").move_to(slot(i, 2.7)) for i in range(P)])
        al = T("coefficient position", 20, MUTED).next_to(axis, UP, buff=0.1)
        self.play(FadeIn(axis), FadeIn(al))
        self.caption("Multiply A by c = 5 encoded polynomials  E_j = P_j − z·P_{j+1}")
        rows = VGroup()
        for j in range(1, 6):
            y = 2.35 - 0.5 * j
            pos = strip(j - 1, 3, BLU, y + 0.11, h=0.2)
            neg = strip(j, 3, RED_, y - 0.11, op=0.6, h=0.2)
            lab = M(f"W_{j}", 26, FG).move_to(slot(-1.2, y))
            rows.add(VGroup(pos, neg, lab))
        for r in rows:
            r[1].set_z_index(1)
        for r in rows:
            self.play(FadeIn(r, shift=RIGHT * 0.1), run_time=0.5)
        self.caption("Shift and add: each −A·P_{j+1} cancels the next +A·P_{j+1}")
        self.wait(0.5)
        sumy = -0.95
        first = strip(0, 3, BLU, sumy, r"A P_1")
        last = strip(5, 3, TEA, sumy)
        last_l = M(r"-z^5 A P_6", 26, TEA).next_to(last, RIGHT, buff=0.2)
        self.play(ReplacementTransform(rows.copy(), VGroup(first, last)), FadeIn(last_l), rows.animate.set_opacity(0.2), run_time=1.5)
        gap = VGroup(*[Square(w - 0.06, stroke_color=YEL, stroke_width=2, fill_opacity=0).move_to(slot(i, sumy)) for i in (3, 4)])
        self.caption("Look: an empty gap of zero coefficients in the middle")
        self.play(Create(gap))
        self.play(Indicate(gap, color=YEL))
        q = strip(2, 4, YEL, sumy - 0.7, op=0.35)
        ql = M(r"\varepsilon z^b A Q", 26, YEL).next_to(q, LEFT, buff=0.2)
        self.caption("Add ε·Q into the encodings: its middle lands exactly in the gap")
        self.play(FadeIn(q), FadeIn(ql))
        mid = VGroup(q[0][1], q[0][2])
        self.play(mid.animate.move_to(gap.get_center()).set_fill(opacity=0.95), run_time=1.2)
        res = M(r"5 \text{ multiplications} \to 6 \text{ full} + 1 \text{ middle} = 7 \text{ outputs}", 34, YEL).shift(DOWN * 2.5)
        self.play(Write(res))
        self.wait(1.2)
        self.play(FadeOut(Group(*[m for m in self.mobjects if m is not ttl and m is not self.cap])))
        # amplification
        self.caption("Run it in many variables at once: 6×6 inputs become 4×4 products")
        big = grid(6, 0.42, BLU, 0.5).shift(LEFT * 3.5 + UP * 0.2)
        small = grid(4, 0.42, YEL, 0.7).shift(RIGHT * 3.5 + UP * 0.2)
        arr = Arrow(big.get_right(), small.get_left(), color=MUTED, buff=0.4)
        self.play(FadeIn(big))
        self.play(GrowArrow(arr), ReplacementTransform(big.copy(), small), run_time=1.5)
        g = M(r"\left(\tfrac{c+2}{c}\right)^{2d} \text{ gain} \;\Longrightarrow\; \omega \le \tfrac{9}{4}", 48, YEL).shift(DOWN * 2.0)
        self.caption("The savings multiply, down to a 9/4 block identity")
        self.play(Write(g))
        self.wait(0.5)
