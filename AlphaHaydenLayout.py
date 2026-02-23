"""
AlphaHaydenLayout.py

A lightweight, pure-Python LayoutEngine to compute point (x,y) positions
from geometric constraints. This implementation prefers minimal dependencies
and uses iterative relaxation + constructive placements where available.

API (core):
- LayoutEngine(engine=None)
- add_point(label, x=None, y=None, fixed=False)
- add_constraint(constraint)
- load_from_engine(engine)
- set_fixed_point(label, x, y)
- solve(max_iters=200, tol=1e-6)
- get_positions()
- preview_point_move(label, candidate_xy, tol=1e-6)
- explain_conflict()

Notes:
- This is a pragmatic, best-effort solver intended for UI preview, snapping, and
  materializing diagrams in the absence of a full nonlinear solver dependency.
- Constraint support is intentionally small but extensible: midpoint, segment_length,
  on_line, on_circle, intersection (line/line and circle/circle numeric),
  regular_polygon (basic), and generic "point_on" style constraints.

"""
from __future__ import annotations
from typing import Dict, List, Tuple, Optional, Any
import math
import copy
import json

# Minimal Constraint-like structure expected: objects with fields .type, .data
# If user passes raw dicts, we accept those as well.

class LayoutEngine:
    def __init__(self, engine=None):
        self.engine = engine
        # positions: label -> (x, y) (None if unknown)
        self.pos: Dict[str, Tuple[Optional[float], Optional[float]]] = {}
        self.fixed: Dict[str, bool] = {}
        self.constraints: List[Any] = []
        # auxiliary tolerance for geometric checks
        self.tol = 1e-6

    def add_point(self, label: str, x: Optional[float] = None, y: Optional[float] = None, fixed: bool = False):
        self.pos[label] = (x, y)
        self.fixed[label] = bool(fixed)

    def set_fixed_point(self, label: str, x: float, y: float):
        self.pos[label] = (x, y)
        self.fixed[label] = True

    def add_constraint(self, c: Any) -> None:
        self.constraints.append(c)

    def load_from_engine(self, engine) -> None:
        """Copy points and constraints from a GeometryEngine-like object."""
        self.engine = engine
        self.pos.clear()
        self.fixed.clear()
        self.constraints.clear()
        # points
        for lbl, p in getattr(engine, "points", {}).items():
            if getattr(p, "is_numeric", lambda: False)():
                self.add_point(lbl, float(getattr(p, "x", None)), float(getattr(p, "y", None)), fixed=False)
            else:
                self.add_point(lbl, None, None, fixed=False)
        # constraints
        for c in getattr(engine, "constraints", []):
            self.add_constraint(c)

    def get_positions(self) -> Dict[str, Tuple[Optional[float], Optional[float]]]:
        return copy.deepcopy(self.pos)

    # --------------------------- helpers ---------------------------------
    def _point_coords(self, label: str) -> Optional[Tuple[float, float]]:
        p = self.pos.get(label)
        if not p:
            return None
        x, y = p
        if x is None or y is None:
            return None
        return (x, y)

    def _set_pos(self, label: str, x: float, y: float) -> None:
        if self.fixed.get(label):
            return
        self.pos[label] = (x, y)

    def _distance(self, a: Tuple[float, float], b: Tuple[float, float]) -> float:
        return math.hypot(a[0] - b[0], a[1] - b[1])

    # --------------------------- constructive helpers ---------------------
    def _construct_midpoint(self, c: Any) -> float:
        d = c.data if hasattr(c, 'data') else c.get('data', {})
        pt = d.get('point')
        seg = d.get('segment')
        if not pt or not seg:
            return 0.0
        s = None
        if self.engine:
            s = getattr(self.engine, 'segments', {}).get(seg)
        if not s:
            return 0.0
        pa = self._point_coords(s.p1)
        pb = self._point_coords(s.p2)
        if pa and pb:
            mx = (pa[0] + pb[0]) / 2.0
            my = (pa[1] + pb[1]) / 2.0
            self._set_pos(pt, mx, my)
            return 0.0
        return 1.0

    def _construct_intersection(self, c: Any) -> float:
        d = c.data if hasattr(c, 'data') else c.get('data', {})
        pt = d.get('point')
        objs = d.get('objects') or d.get('lines') or d.get('circles')
        if not pt or not objs or len(objs) < 2:
            return 1.0
        a = objs[0]
        b = objs[1]
        # handle line-line (lAB, lCD) and circle-circle (cA, cB)
        if self.engine:
            # line-line
            if a.startswith('l') and b.startswith('l') and a in self.engine.lines and b in self.engine.lines:
                la = self.engine.lines[a]
                lb = self.engine.lines[b]
                pa1 = self._point_coords(la.p1)
                pa2 = self._point_coords(la.p2)
                pb1 = self._point_coords(lb.p1)
                pb2 = self._point_coords(lb.p2)
                if pa1 and pa2 and pb1 and pb2:
                    x1,y1 = pa1; x2,y2 = pa2; x3,y3 = pb1; x4,y4 = pb2
                    denom = (x1-x2)*(y3-y4) - (y1-y2)*(x3-x4)
                    if abs(denom) < self.tol:
                        return 1.0
                    px = ((x1*y2 - y1*x2)*(x3-x4) - (x1-x2)*(x3*y4 - y3*x4)) / denom
                    py = ((x1*y2 - y1*x2)*(y3-y4) - (y1-y2)*(x3*y4 - y3*x4)) / denom
                    self._set_pos(pt, px, py)
                    return 0.0
            # circle-circle
            if a.startswith('c') and b.startswith('c') and a in self.engine.circles and b in self.engine.circles:
                ca = self.engine.circles[a]
                cb = self.engine.circles[b]
                ctr_a = self._point_coords(ca.center)
                ctr_b = self._point_coords(cb.center)
                r1 = ca.radius
                r2 = cb.radius
                if ctr_a and ctr_b and r1 is not None and r2 is not None:
                    x0,y0 = ctr_a; x1c,y1c = ctr_b
                    dx = x1c - x0; dy = y1c - y0
                    d = math.hypot(dx, dy)
                    if d < self.tol:
                        return 1.0
                    # check for solvability
                    if d > r1 + r2 + self.tol or d < abs(r1 - r2) - self.tol:
                        return 1.0
                    a0 = (r1*r1 - r2*r2 + d*d) / (2*d)
                    h = math.sqrt(max(0.0, r1*r1 - a0*a0))
                    xm = x0 + a0 * dx / d
                    ym = y0 + a0 * dy / d
                    xs1 = xm + h * (-dy) / d
                    ys1 = ym + h * (dx) / d
                    xs2 = xm - h * (-dy) / d
                    ys2 = ym - h * (dx) / d
                    # Prefer first solution but store candidates for enumeration
                    self._set_pos(pt, xs1, ys1)
                    # attach candidates to constraint for later enumeration
                    try:
                        c._candidates = [(xs1, ys1), (xs2, ys2)]
                    except Exception:
                        pass
                    return 0.0
        return 1.0

    def _intersection_candidates(self, c: Any) -> List[Tuple[float, float]]:
        """Return possible intersection coordinates for constraint c without modifying state."""
        d = c.data if hasattr(c, 'data') else c.get('data', {})
        pt = d.get('point')
        objs = d.get('objects') or d.get('lines') or d.get('circles')
        if not pt or not objs or len(objs) < 2 or not self.engine:
            return []
        a = objs[0]; b = objs[1]
        # circle-circle
        if a.startswith('c') and b.startswith('c') and a in self.engine.circles and b in self.engine.circles:
            ca = self.engine.circles[a]
            cb = self.engine.circles[b]
            ctr_a = self._point_coords(ca.center)
            ctr_b = self._point_coords(cb.center)
            r1 = ca.radius; r2 = cb.radius
            if ctr_a and ctr_b and r1 is not None and r2 is not None:
                x0,y0 = ctr_a; x1c,y1c = ctr_b
                dx = x1c - x0; dy = y1c - y0
                d = math.hypot(dx, dy)
                if d < self.tol:
                    return []
                if d > r1 + r2 + self.tol or d < abs(r1 - r2) - self.tol:
                    return []
                a0 = (r1*r1 - r2*r2 + d*d) / (2*d)
                h = math.sqrt(max(0.0, r1*r1 - a0*a0))
                xm = x0 + a0 * dx / d
                ym = y0 + a0 * dy / d
                xs1 = xm + h * (-dy) / d
                ys1 = ym + h * (dx) / d
                xs2 = xm - h * (-dy) / d
                ys2 = ym - h * (dx) / d
                return [(xs1, ys1), (xs2, ys2)]
        # line-line may be single
        if a.startswith('l') and b.startswith('l') and a in self.engine.lines and b in self.engine.lines:
            la = self.engine.lines[a]
            lb = self.engine.lines[b]
            pa1 = self._point_coords(la.p1); pa2 = self._point_coords(la.p2)
            pb1 = self._point_coords(lb.p1); pb2 = self._point_coords(lb.p2)
            if pa1 and pa2 and pb1 and pb2:
                x1,y1 = pa1; x2,y2 = pa2; x3,y3 = pb1; x4,y4 = pb2
                denom = (x1-x2)*(y3-y4) - (y1-y2)*(x3-x4)
                if abs(denom) < self.tol:
                    return []
                px = ((x1*y2 - y1*x2)*(x3-x4) - (x1-x2)*(x3*y4 - y3*x4)) / denom
                py = ((x1*y2 - y1*x2)*(y3-y4) - (y1-y2)*(x3*y4 - y3*x4)) / denom
                return [(px, py)]
        return []

    def _angle_point_candidates(self, pt_label: str) -> List[Tuple[float, float]]:
        """Return candidate coordinates for a point referenced by multiple angle constraints.
        Strategy: find angle constraints that mention pt_label as one of the arms (not vertex),
        where the vertex and the other reference point are numeric; build rays and intersect.
        """
        candidates: List[Tuple[float, float]] = []
        # collect relevant angle constraints that mention pt_label
        angle_cons = []
        for c in self.constraints:
            t = c.type if hasattr(c, 'type') else c.get('type')
            if t != 'angle':
                continue
            d = c.data if hasattr(c, 'data') else c.get('data', {})
            pts = d.get('points') or d.get('vertices')
            if not pts or len(pts) != 3:
                continue
            A, B, C = pts
            # check if pt_label is either A or C (an arm endpoint)
            if pt_label not in (A, C):
                continue
            # vertex is the middle one
            vertex = B
            # the other arm endpoint (the one not equal to pt_label)
            other = A if pt_label == C else C
            # both vertex and other must be numeric for constructive ray
            vcoord = self._point_coords(vertex)
            ocoord = self._point_coords(other)
            if vcoord is None or ocoord is None:
                continue
            deg = d.get('degrees') or d.get('value')
            try:
                degf = float(deg)
            except Exception:
                continue
            # direction vector from vertex to other
            vx = ocoord[0] - vcoord[0]
            vy = ocoord[1] - vcoord[1]
            base_ang = math.atan2(vy, vx)
            # two possible directions for the arm pointing to pt_label
            ang1 = base_ang + math.radians(degf)
            ang2 = base_ang - math.radians(degf)
            dir1 = (math.cos(ang1), math.sin(ang1))
            dir2 = (math.cos(ang2), math.sin(ang2))
            # rays from vertex along dir1 and dir2
            angle_cons.append((vertex, vcoord, [dir1, dir2]))
        # need at least two such rays from two different vertices to intersect
        if len(angle_cons) < 2:
            return []
        # combine pairs of rays from two different constraints
        for i in range(len(angle_cons)):
            for j in range(i+1, len(angle_cons)):
                v1, v1coord, dirs1 = angle_cons[i]
                v2, v2coord, dirs2 = angle_cons[j]
                for d1 in dirs1:
                    for d2 in dirs2:
                        # compute intersection of two rays: v1 + t1*d1 = v2 + t2*d2
                        # Solve linear system for t1,t2
                        a11 = d1[0]; a12 = -d2[0]
                        a21 = d1[1]; a22 = -d2[1]
                        det = a11 * a22 - a12 * a21
                        if abs(det) < self.tol:
                            continue
                        bx = v2coord[0] - v1coord[0]
                        by = v2coord[1] - v1coord[1]
                        t1 = (bx * a22 - by * a12) / det
                        # require t1 >= 0 (on ray)
                        if t1 < -1e-9:
                            continue
                        ix = v1coord[0] + t1 * d1[0]
                        iy = v1coord[1] + t1 * d1[1]
                        candidates.append((ix, iy))
        # deduplicate near-duplicates
        uniq: List[Tuple[float,float]] = []
        for c in candidates:
            found = False
            for u in uniq:
                if math.hypot(c[0]-u[0], c[1]-u[1]) < 1e-6:
                    found = True
                    break
            if not found:
                uniq.append(c)
        return uniq

    def _segment_length_point_candidates(self, pt_label: str) -> List[Tuple[float, float]]:
        """Construct candidate points for pt_label when it appears in two segment_length constraints.
        Idea: find two segments that mention pt_label, where the other endpoints are numeric; create circles and intersect them.
        """
        centers: List[Tuple[float, float]] = []
        radii: List[float] = []
        for c in self.constraints:
            t = c.type if hasattr(c, 'type') else c.get('type')
            if t != 'segment_length':
                continue
            d = c.data if hasattr(c, 'data') else c.get('data', {})
            segname = d.get('segment')
            val = d.get('value')
            if not segname or val is None:
                continue
            # lookup segment
            if not self.engine:
                continue
            seg = getattr(self.engine, 'segments', {}).get(segname)
            if not seg:
                continue
            # determine the other endpoint (not pt_label)
            other = None
            if seg.p1 == pt_label:
                other = seg.p2
            elif seg.p2 == pt_label:
                other = seg.p1
            else:
                continue
            ocoord = self._point_coords(other)
            if ocoord is None:
                continue
            try:
                r = float(val)
            except Exception:
                continue
            centers.append(ocoord)
            radii.append(r)
        if len(centers) < 2:
            return []
        # Use first two centers/radii (we could combine more, but keep simple)
        (x0,y0),(x1,y1) = (centers[0], centers[1])
        r1 = radii[0]; r2 = radii[1]
        dx = x1 - x0; dy = y1 - y0
        d = math.hypot(dx, dy)
        if d < self.tol:
            return []
        if d > r1 + r2 + self.tol or d < abs(r1 - r2) - self.tol:
            return []
        a0 = (r1*r1 - r2*r2 + d*d) / (2*d)
        h = math.sqrt(max(0.0, r1*r1 - a0*a0))
        xm = x0 + a0 * dx / d
        ym = y0 + a0 * dy / d
        xs1 = xm + h * (-dy) / d
        ys1 = ym + h * (dx) / d
        xs2 = xm - h * (-dy) / d
        ys2 = ym - h * (dx) / d
        return [(xs1, ys1), (xs2, ys2)]

    def _line_circle_intersection(self, line_label: str, circle_label: str) -> List[Tuple[float,float]]:
        if not self.engine:
            return []
        l = self.engine.lines.get(line_label)
        c = self.engine.circles.get(circle_label)
        if not l or not c:
            return []
        # get line points
        p1 = self._point_coords(l.p1) if getattr(l, 'p1', None) else None
        p2 = self._point_coords(l.p2) if getattr(l, 'p2', None) else None
        center = self._point_coords(c.center)
        if center is None or (p1 is None and p2 is None):
            return []
        # represent line as point + direction
        if p1 and p2:
            x1,y1 = p1; x2,y2 = p2
            dx = x2 - x1; dy = y2 - y1
        else:
            return []
        # project center onto line and solve quadratic for t along line
        cx,cy = center
        # param: x = x1 + t*dx, y = y1 + t*dy
        # distance^2 to center = r^2 -> (x1 + t dx - cx)^2 + (y1 + t dy - cy)^2 = r^2
        a = dx*dx + dy*dy
        b = 2*(dx*(x1-cx) + dy*(y1-cy))
        ccoef = (x1-cx)*(x1-cx) + (y1-cy)*(y1-cy) - (c.radius if c.radius is not None else 0.0)**2
        disc = b*b - 4*a*ccoef
        if disc < -self.tol:
            return []
        disc = max(0.0, disc)
        t1 = (-b + math.sqrt(disc)) / (2*a)
        t2 = (-b - math.sqrt(disc)) / (2*a)
        pts = [(x1 + t1*dx, y1 + t1*dy), (x1 + t2*dx, y1 + t2*dy)]
        return pts

    def _collect_point_candidates(self, lbl: str) -> List[Tuple[float,float]]:
        """Aggregate many candidate generators for an unlabeled point `lbl`.
        Returns a list of candidate (x,y) pairs.
        """
        out: List[Tuple[float,float]] = []
        # 1) angle-based
        out.extend(self._angle_point_candidates(lbl))
        # 2) segment-length (circle intersection)
        out.extend(self._segment_length_point_candidates(lbl))
        # 3) analyze engine constraints mentioning lbl for line/circle combos
        if not self.engine:
            return out
        # collect on_line and on_circle constraints for this label
        lines = []
        circles = []
        for c in self.constraints:
            t = c.type if hasattr(c, 'type') else c.get('type')
            d = c.data if hasattr(c, 'data') else c.get('data', {})
            if t == 'on_line' and d.get('point') == lbl:
                ln = d.get('line')
                if ln:
                    lines.append(ln)
            if t == 'on_circle' and d.get('point') == lbl:
                circ = d.get('circle')
                if circ:
                    circles.append(circ)
        # two lines -> intersection
        if len(lines) >= 2:
            # use first pair
            la, lb = lines[0], lines[1]
            # compute intersection using engine.lines if numeric
            if la in self.engine.lines and lb in self.engine.lines:
                pts = self._intersection_candidates(type('C', (), {'data': {'point': lbl, 'objects': [la, lb]}})())
                out.extend(pts)
        # line + circle -> line-circle intersections
        if lines and circles:
            for ln in lines:
                for cc in circles:
                    pts = self._line_circle_intersection(ln, cc)
                    out.extend(pts)
        # two circles -> circle-circle intersections
        if len(circles) >= 2:
            ca, cb = circles[0], circles[1]
            # reuse intersection computation by crafting a mock constraint
            # find constraint objects for those circle labels if possible
            # fall back to geometry using centers/radii
            cobjA = self.engine.circles.get(ca)
            cobjB = self.engine.circles.get(cb)
            if cobjA and cobjB:
                ctr_a = self._point_coords(cobjA.center)
                ctr_b = self._point_coords(cobjB.center)
                if ctr_a and ctr_b and cobjA.radius is not None and cobjB.radius is not None:
                    x0,y0 = ctr_a; x1c,y1c = ctr_b
                    dx = x1c - x0; dy = y1c - y0
                    d = math.hypot(dx, dy)
                    if d >= self.tol and not (d > cobjA.radius + cobjB.radius + self.tol or d < abs(cobjA.radius - cobjB.radius) - self.tol):
                        a0 = (cobjA.radius*cobjA.radius - cobjB.radius*cobjB.radius + d*d) / (2*d)
                        h = math.sqrt(max(0.0, cobjA.radius*cobjA.radius - a0*a0))
                        xm = x0 + a0 * dx / d
                        ym = y0 + a0 * dy / d
                        xs1 = xm + h * (-dy) / d
                        ys1 = ym + h * (dx) / d
                        xs2 = xm - h * (-dy) / d
                        ys2 = ym - h * (dx) / d
                        out.extend([(xs1, ys1), (xs2, ys2)])
        # deduplicate
        uniq: List[Tuple[float,float]] = []
        for c in out:
            found = False
            for u in uniq:
                if math.hypot(c[0]-u[0], c[1]-u[1]) < 1e-6:
                    found = True
                    break
            if not found:
                uniq.append(c)
        return uniq

    def enumerate_materializations(self, max_solutions: int = 8) -> List[Tuple[float, Dict[str, Tuple[float, float]]]]:
        """Enumerate candidate materializations for ambiguous intersection constraints.
        Returns list of (residual, positions) sorted by residual (ascending). Limited to max_solutions.
        """
        # collect ambiguous intersection constraints and angle-derived candidate points
        amb_items = []  # list of dicts: {'kind': 'intersection'/'angle_point', 'obj':..., 'candidates':[...]}
        for c in self.constraints:
            if (c.type if hasattr(c, 'type') else c.get('type')) == 'intersection':
                cands = self._intersection_candidates(c)
                if len(cands) > 1:
                    amb_items.append({'kind': 'intersection', 'obj': c, 'candidates': cands})
        # also check for points that can be constructed from angle-angle intersections
        # any unlabeled/unknown point which has angle-based candidates
        for lbl, p in list(self.pos.items()):
            if p is None or p[0] is None or p[1] is None:
                # aggregate candidates from many constructive rules
                cands_all = self._collect_point_candidates(lbl)
                if cands_all:
                    amb_items.append({'kind': 'point_candidates', 'obj': lbl, 'candidates': cands_all})

        if not amb_items:
            # no ambiguity; return current solved positions
            ok = self.solve(max_iters=200, tol=self.tol)
            return [(0.0, self.get_positions())] if ok else [(1e6, self.get_positions())]

        # build cartesian product of choices (but limit size)
        choices = []

        def backtrack(i, current_choices):
            if len(choices) >= max_solutions:
                return
            if i >= len(amb_items):
                # apply this combination and test
                snap_pos = copy.deepcopy(self.pos)
                snap_fixed = copy.deepcopy(self.fixed)
                # apply chosen candidate positions
                for item, choice_idx in zip(amb_items, current_choices):
                    cand = item['candidates'][choice_idx]
                    if item['kind'] == 'intersection':
                        cobj = item['obj']
                        ptlbl = (cobj.data if hasattr(cobj, 'data') else cobj.get('data', {})).get('point')
                        if ptlbl:
                            self._set_pos(ptlbl, cand[0], cand[1])
                    elif item['kind'] == 'angle_point':
                        lbl = item['obj']
                        self._set_pos(lbl, cand[0], cand[1])
                    elif item['kind'] == 'seglen_point':
                        lbl = item['obj']
                        self._set_pos(lbl, cand[0], cand[1])
                    elif item['kind'] == 'point_candidates':
                        lbl = item['obj']
                        self._set_pos(lbl, cand[0], cand[1])
                # run solver to refine
                try:
                    ok = self.solve(max_iters=200, tol=self.tol)
                except Exception:
                    ok = False
                # compute max residual
                res = 0.0
                for r, _ in self.explain_conflict(top_n=100):
                    if r > res:
                        res = r
                choices.append((res, copy.deepcopy(self.pos)))
                # restore
                self.pos = snap_pos
                self.fixed = snap_fixed
                return
            item = amb_items[i]
            for j in range(len(item['candidates'])):
                current_choices.append(j)
                backtrack(i+1, current_choices)
                current_choices.pop()
                if len(choices) >= max_solutions:
                    break

        backtrack(0, [])
        # sort
        choices.sort(key=lambda x: x[0])
        return choices

    # --------------------------- residuals & enforcement ------------------
    def _residual_and_enforce(self, c: Any, alpha: float = 1.0) -> float:
        """Compute scalar residual for constraint c and apply a corrective adjustment
        with step size alpha (0..1). Returns absolute residual value.
        """
        t = c.type if hasattr(c, 'type') else c.get('type')
        d = c.data if hasattr(c, 'data') else c.get('data', {})
        if t == 'midpoint':
            pt = d.get('point')
            seg = d.get('segment')
            if not pt or not seg:
                return 0.0
            s = None
            if self.engine:
                s = getattr(self.engine, 'segments', {}).get(seg)
            if not s:
                return 0.0
            pa = self._point_coords(s.p1)
            pb = self._point_coords(s.p2)
            pc = self._point_coords(pt)
            if not pa or not pb:
                return 1.0
            mx = (pa[0] + pb[0]) / 2.0
            my = (pa[1] + pb[1]) / 2.0
            res = math.hypot((pc[0] - mx) if pc else mx, (pc[1] - my) if pc else my)
            if pc and not self.fixed.get(pt):
                nx = pc[0] + alpha * (mx - pc[0])
                ny = pc[1] + alpha * (my - pc[1])
                self._set_pos(pt, nx, ny)
            elif not pc:
                self._set_pos(pt, mx, my)
            return res
        if t == 'segment_length':
            seg = d.get('segment')
            val = d.get('value')
            if not seg or val is None:
                return 0.0
            s = None
            if self.engine:
                s = getattr(self.engine, 'segments', {}).get(seg)
            if not s:
                return 0.0
            pA = self._point_coords(s.p1)
            pB = self._point_coords(s.p2)
            if not pA or not pB:
                return 1.0
            try:
                need = float(val)
            except Exception:
                # symbolic length unknown
                return 0.0
            cur = self._distance(pA, pB)
            res = abs(cur - need)
            if res < self.tol:
                return res
            # move endpoints proportionally (if not fixed)
            if not self.fixed.get(s.p1) and not self.fixed.get(s.p2):
                # move each along the line to reach target
                dx = (pB[0] - pA[0])
                dy = (pB[1] - pA[1])
                if cur == 0:
                    return res
                ux = dx / cur; uy = dy / cur
                # desired midpoint and half-length
                midx = (pA[0] + pB[0]) / 2.0
                midy = (pA[1] + pB[1]) / 2.0
                half = need / 2.0
                targA = (midx - ux * half, midy - uy * half)
                targB = (midx + ux * half, midy + uy * half)
                na = (pA[0] + alpha * (targA[0] - pA[0]), pA[1] + alpha * (targA[1] - pA[1]))
                nb = (pB[0] + alpha * (targB[0] - pB[0]), pB[1] + alpha * (targB[1] - pB[1]))
                self._set_pos(s.p1, na[0], na[1])
                self._set_pos(s.p2, nb[0], nb[1])
            else:
                # one endpoint fixed: move the other
                if self.fixed.get(s.p1) and not self.fixed.get(s.p2):
                    # move p2 to be at distance need from p1 along existing direction
                    ux = (pB[0] - pA[0]) / cur if cur else 1.0
                    uy = (pB[1] - pA[1]) / cur if cur else 0.0
                    targ = (pA[0] + ux * need, pA[1] + uy * need)
                    nb = (pB[0] + alpha * (targ[0] - pB[0]), pB[1] + alpha * (targ[1] - pB[1]))
                    self._set_pos(s.p2, nb[0], nb[1])
                elif self.fixed.get(s.p2) and not self.fixed.get(s.p1):
                    ux = (pA[0] - pB[0]) / cur if cur else 1.0
                    uy = (pA[1] - pB[1]) / cur if cur else 0.0
                    targ = (pB[0] + ux * need, pB[1] + uy * need)
                    na = (pA[0] + alpha * (targ[0] - pA[0]), pA[1] + alpha * (targ[1] - pA[1]))
                    self._set_pos(s.p1, na[0], na[1])
            return res
        if t == 'on_circle':
            pt = d.get('point')
            circ = d.get('circle')
            if not pt or not circ:
                return 0.0
            if not self.engine:
                return 1.0
            cobj = getattr(self.engine, 'circles', {}).get(circ)
            if not cobj:
                return 1.0
            center = self._point_coords(cobj.center)
            if center is None or cobj.radius is None:
                return 1.0
            p = self._point_coords(pt)
            if p is None:
                # create at correct radius in virtual spot if possible
                # put at angle 0
                self._set_pos(pt, center[0] + cobj.radius, center[1])
                return 0.0
            cur = self._distance(center, p)
            res = abs(cur - cobj.radius)
            if res < self.tol:
                return res
            if not self.fixed.get(pt):
                # move radially toward/away to hit radius
                ux = (p[0] - center[0]) / cur if cur else 1.0
                uy = (p[1] - center[1]) / cur if cur else 0.0
                targ = (center[0] + ux * cobj.radius, center[1] + uy * cobj.radius)
                nx = p[0] + alpha * (targ[0] - p[0])
                ny = p[1] + alpha * (targ[1] - p[1])
                self._set_pos(pt, nx, ny)
            return res
        if t == 'on_line':
            pt = d.get('point')
            line = d.get('line')
            if not pt or not line or not self.engine:
                return 0.0
            lobj = getattr(self.engine, 'lines', {}).get(line)
            if not lobj or not lobj.p1 or not lobj.p2:
                return 1.0
            p1 = self._point_coords(lobj.p1)
            p2 = self._point_coords(lobj.p2)
            if not p1 or not p2:
                return 1.0
            p = self._point_coords(pt)
            # project p onto line p1-p2
            x1,y1 = p1; x2,y2 = p2
            dx = x2 - x1; dy = y2 - y1
            if abs(dx) < self.tol and abs(dy) < self.tol:
                return 1.0
            if p is None:
                # place point at p1 temporarily
                self._set_pos(pt, x1, y1)
                return 0.0
            # projection formula
            tnum = ( (p[0]-x1)*dx + (p[1]-y1)*dy )
            tden = dx*dx + dy*dy
            tpar = tnum / tden
            projx = x1 + tpar * dx
            projy = y1 + tpar * dy
            res = math.hypot(p[0]-projx, p[1]-projy)
            if res < self.tol:
                return res
            if not self.fixed.get(pt):
                nx = p[0] + alpha * (projx - p[0])
                ny = p[1] + alpha * (projy - p[1])
                self._set_pos(pt, nx, ny)
            return res
        if t == 'perpendicular':
            # expect data.lines = [l1, l2]
            pls = d.get('lines') or d.get('lines_pair') or d.get('lines', [])
            if not pls or len(pls) != 2 or not self.engine:
                return 0.0
            la = getattr(self.engine, 'lines', {}).get(pls[0])
            lb = getattr(self.engine, 'lines', {}).get(pls[1])
            if not la or not lb or not la.p1 or not la.p2 or not lb.p1 or not lb.p2:
                return 1.0
            pa1 = self._point_coords(la.p1)
            pa2 = self._point_coords(la.p2)
            pb1 = self._point_coords(lb.p1)
            pb2 = self._point_coords(lb.p2)
            if not pa1 or not pa2 or not pb1 or not pb2:
                return 1.0
            v1 = (pa2[0]-pa1[0], pa2[1]-pa1[1])
            v2 = (pb2[0]-pb1[0], pb2[1]-pb1[1])
            dot = v1[0]*v2[0] + v1[1]*v2[1]
            res = abs(dot)
            # attempt small corrective nudge: make second line direction orthogonal to first
            if res > self.tol and alpha > 0:
                # prefer moving the second line's movable endpoint (pb2) if it's not fixed
                if not self.fixed.get(lb.p2):
                    # remove component of v2 along v1: v2' = v2 - proj_v1(v2)
                    v1norm2 = v1[0]*v1[0] + v1[1]*v1[1]
                    if v1norm2 > 1e-12:
                        proj_scale = (v1[0]*v2[0] + v1[1]*v2[1]) / v1norm2
                        v2p = (v2[0] - proj_scale * v1[0], v2[1] - proj_scale * v1[1])
                        targ = (pb1[0] + v2p[0], pb1[1] + v2p[1])
                        nx = pb2[0] + alpha * (targ[0] - pb2[0])
                        ny = pb2[1] + alpha * (targ[1] - pb2[1])
                        self._set_pos(lb.p2, nx, ny)
                elif not self.fixed.get(lb.p1):
                    # move pb1 instead (translate line)
                    v1norm2 = v1[0]*v1[0] + v1[1]*v1[1]
                    if v1norm2 > 1e-12:
                        proj_scale = (v1[0]*v2[0] + v1[1]*v2[1]) / v1norm2
                        v2p = (v2[0] - proj_scale * v1[0], v2[1] - proj_scale * v1[1])
                        targ = (pb2[0] - v2p[0], pb2[1] - v2p[1])
                        nx = pb1[0] + alpha * (targ[0] - pb1[0])
                        ny = pb1[1] + alpha * (targ[1] - pb1[1])
                        self._set_pos(lb.p1, nx, ny)
            return res
        if t == 'parallel':
            pls = d.get('lines') or d.get('lines_pair') or d.get('lines', [])
            if not pls or len(pls) != 2 or not self.engine:
                return 0.0
            la = getattr(self.engine, 'lines', {}).get(pls[0])
            lb = getattr(self.engine, 'lines', {}).get(pls[1])
            if not la or not lb or not la.p1 or not la.p2 or not lb.p1 or not lb.p2:
                return 1.0
            pa1 = self._point_coords(la.p1)
            pa2 = self._point_coords(la.p2)
            pb1 = self._point_coords(lb.p1)
            pb2 = self._point_coords(lb.p2)
            if not pa1 or not pa2 or not pb1 or not pb2:
                return 1.0
            v1 = (pa2[0]-pa1[0], pa2[1]-pa1[1])
            v2 = (pb2[0]-pb1[0], pb2[1]-pb1[1])
            cross = abs(v1[0]*v2[1] - v1[1]*v2[0])
            res = cross
            # attempt small corrective nudge: align direction of second line to first
            if res > self.tol and alpha > 0:
                if not self.fixed.get(lb.p2):
                    # project v2 onto v1 direction
                    v1norm2 = v1[0]*v1[0] + v1[1]*v1[1]
                    if v1norm2 > 1e-12:
                        scale = (v1[0]*v2[0] + v1[1]*v2[1]) / v1norm2
                        v2p = (v1[0]*scale, v1[1]*scale)
                        targ = (pb1[0] + v2p[0], pb1[1] + v2p[1])
                        nx = pb2[0] + alpha * (targ[0] - pb2[0])
                        ny = pb2[1] + alpha * (targ[1] - pb2[1])
                        self._set_pos(lb.p2, nx, ny)
                elif not self.fixed.get(lb.p1):
                    v1norm2 = v1[0]*v1[0] + v1[1]*v1[1]
                    if v1norm2 > 1e-12:
                        scale = (v1[0]*v2[0] + v1[1]*v2[1]) / v1norm2
                        v2p = (v1[0]*scale, v1[1]*scale)
                        targ = (pb2[0] - v2p[0], pb2[1] - v2p[1])
                        nx = pb1[0] + alpha * (targ[0] - pb1[0])
                        ny = pb1[1] + alpha * (targ[1] - pb1[1])
                        self._set_pos(lb.p1, nx, ny)
            return res
        if t == 'angle':
            pts = d.get('points') or d.get('vertices')
            deg = d.get('degrees') or d.get('value')
            if not pts or len(pts) != 3 or deg is None or not self.engine:
                return 0.0
            A,B,C = pts[0], pts[1], pts[2]
            ca = self._point_coords(A)
            cb = self._point_coords(B)
            cc = self._point_coords(C)
            if not ca or not cb or not cc:
                return 1.0
            v1 = (ca[0]-cb[0], ca[1]-cb[1])
            v2 = (cc[0]-cb[0], cc[1]-cb[1])
            n1 = math.hypot(v1[0], v1[1])
            n2 = math.hypot(v2[0], v2[1])
            if n1 == 0 or n2 == 0:
                return 1.0
            dot = v1[0]*v2[0] + v1[1]*v2[1]
            cosv = dot / (n1*n2)
            cosv = max(-1.0, min(1.0, cosv))
            ang = math.degrees(math.acos(cosv))
            try:
                need = float(deg)
            except Exception:
                return 0.0
            res = abs(ang - need)
            # attempt small correction: rotate C around B (or A if C fixed) towards desired angle
            if res > 1e-3 and alpha > 0:
                # prefer moving C
                def rotate(vx, vy, theta_rad):
                    ct = math.cos(theta_rad); st = math.sin(theta_rad)
                    return (vx * ct - vy * st, vx * st + vy * ct)
                delta_deg = (need - ang)
                delta_rad = math.radians(delta_deg)
                if not self.fixed.get(C):
                    # rotate vector v2 by small fraction of delta
                    frac = min(1.0, alpha)
                    small_rad = delta_rad * frac
                    new_v2 = rotate(v2[0], v2[1], small_rad)
                    # preserve length of v2
                    ln = math.hypot(new_v2[0], new_v2[1])
                    if ln > 1e-12:
                        scale = n2 / ln
                        new_v2 = (new_v2[0] * scale, new_v2[1] * scale)
                    targ = (cb[0] + new_v2[0], cb[1] + new_v2[1])
                    nx = cc[0] + alpha * (targ[0] - cc[0])
                    ny = cc[1] + alpha * (targ[1] - cc[1])
                    self._set_pos(C, nx, ny)
                elif not self.fixed.get(A):
                    # rotate A around B in opposite direction
                    small_rad = -delta_rad * min(1.0, alpha)
                    new_v1 = rotate(v1[0], v1[1], small_rad)
                    ln = math.hypot(new_v1[0], new_v1[1])
                    if ln > 1e-12:
                        scale = n1 / ln
                        new_v1 = (new_v1[0] * scale, new_v1[1] * scale)
                    targ = (cb[0] + new_v1[0], cb[1] + new_v1[1])
                    nx = ca[0] + alpha * (targ[0] - ca[0])
                    ny = ca[1] + alpha * (targ[1] - ca[1])
                    self._set_pos(A, nx, ny)
            return res
        if t == 'regular_polygon':
            # enforce equal radius and angular spacing around center
            label = d.get('label')
            center = d.get('center')
            sides = d.get('sides')
            verts = d.get('vertices') or []
            if not center or not sides or len(verts) != sides:
                return 0.0
            ccoord = self._point_coords(center)
            if ccoord is None:
                return 1.0
            # target radius: average of existing radii if available else provided radius
            radii = []
            for v in verts:
                pc = self._point_coords(v)
                if pc:
                    radii.append(self._distance(ccoord, pc))
            if radii:
                rtarget = sum(radii)/len(radii)
            else:
                rtarget = d.get('radius') or 1.0
            # enforce positions around center with equal angles
            for i, v in enumerate(verts):
                theta = 2.0*math.pi*i / sides
                targx = ccoord[0] + rtarget*math.cos(theta)
                targy = ccoord[1] + rtarget*math.sin(theta)
                pc = self._point_coords(v)
                if pc and not self.fixed.get(v):
                    nx = pc[0] + alpha*(targx-pc[0])
                    ny = pc[1] + alpha*(targy-pc[1])
                    self._set_pos(v, nx, ny)
                elif pc is None:
                    self._set_pos(v, targx, targy)
            # residual roughly how far verts are from equal radii/angles
            res = 0.0
            for v in verts:
                pc = self._point_coords(v)
                if pc:
                    res += abs(self._distance(ccoord, pc) - rtarget)
            return res
        # fallback: unknown constraint types -> compute a simple residual if possible
        # attempt to find numeric mentions of labels and return 0
        return 0.0

    # --------------------------- solver ----------------------------------
    def solve(self, max_iters: int = 200, tol: float = 1e-6, alpha: float = 0.5) -> bool:
        """Run iterative relaxation to satisfy constraints.
        Returns True if max residual < tol.
        """
        self.tol = tol
        # perform some constructive placements first
        for c in list(self.constraints):
            if (c.type if hasattr(c, 'type') else c.get('type')) == 'midpoint':
                try:
                    self._construct_midpoint(c)
                except Exception:
                    pass
            if (c.type if hasattr(c, 'type') else c.get('type')) == 'intersection':
                try:
                    self._construct_intersection(c)
                except Exception:
                    pass
        for it in range(max_iters):
            max_res = 0.0
            for c in self.constraints:
                try:
                    res = self._residual_and_enforce(c, alpha=alpha)
                except Exception:
                    res = 1e6
                if res > max_res:
                    max_res = res
            if max_res <= tol:
                return True
        return False

    def preview_point_move(self, label: str, candidate_xy: Tuple[float, float], tol: float = 1e-6) -> Tuple[bool, Dict[str, float]]:
        """Return whether placing `label` at candidate_xy satisfies all constraints involving label within tol.
        Also return residuals per-constraint (by index) for diagnostics.
        This does not modify engine state.
        """
        # snapshot current pos
        snapshot = copy.deepcopy(self.pos)
        snapshot_fixed = copy.deepcopy(self.fixed)
        # temporarily set candidate
        self.pos[label] = (candidate_xy[0], candidate_xy[1])
        self.fixed[label] = False
        residuals: Dict[str, float] = {}
        ok = True
        for i, c in enumerate(self.constraints):
            # only evaluate constraints that mention label
            if label not in json.dumps(c.data if hasattr(c, 'data') else c.get('data', {})):
                continue
            try:
                # compute residual without enforcing (call enforcement with alpha=0 to get residual)
                res = self._residual_and_enforce(c, alpha=0.0)
            except Exception:
                res = 1e6
            residuals[f"c{i}_{getattr(c, 'type', c.get('type'))}"] = res
            if res > tol:
                ok = False
        # restore
        self.pos = snapshot
        self.fixed = snapshot_fixed
        return ok, residuals

    def explain_conflict(self, top_n: int = 10) -> List[Tuple[float, Any]]:
        """Return a sorted list of (residual, constraint) for the current layout.
        Higher residuals first.
        """
        reslist: List[Tuple[float, Any]] = []
        for c in self.constraints:
            try:
                res = self._residual_and_enforce(c, alpha=0.0)
            except Exception:
                res = 1e6
            reslist.append((res, c))
        reslist.sort(reverse=True, key=lambda x: x[0])
        return reslist[:top_n]


if __name__ == '__main__':
    # Basic smoke test
    le = LayoutEngine()
    le.add_point('A', 0.0, 0.0, fixed=True)
    le.add_point('B', 10.0, 0.0, fixed=True)
    le.add_point('C')
    # midpoint of AB
    le.add_constraint(type('Cnst', (), {'type': 'midpoint', 'data': {'point':'C','segment':'sAB'}})())
    # build a mock segments dict for engine-like behavior
    class MockSeg: pass
    s = MockSeg(); s.p1='A'; s.p2='B'
    class MockEngine: pass
    me = MockEngine(); me.segments={'sAB': s}
    le.engine = me
    ok = le.solve()
    print('solved?', ok, 'positions', le.get_positions())
