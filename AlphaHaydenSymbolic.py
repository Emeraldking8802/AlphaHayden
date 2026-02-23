"""
AlphaHaydenSymbolic.py
Symbolic / algebraic layer on top of the AlphaHayden geometry engine.
- Reads objects and constraints from a GeometryEngine instance.
- Builds SymPy variables and equations for:
   * point coordinates
   * given / structural constraints (segment lengths, equal segments, ratios,
     parallel / perpendicular lines, on_line, on_circle, midpoints, some angles)
- Provides simple helper methods to:
   * solve_segment_length(segment_label)
   * prove_segment_equal(seg1, seg2)
   * prove_angle_equal(ABC, DEF)
   * prove_right_angle(ABC)
This is intentionally a "sandbox" algebraic engine:
it is NOT a complete geometry prover, but it is structured so that you can
iteratively add more equation encodings and proof helpers.
"""
from __future__ import annotations
from typing import Dict, List, Tuple, Any, Optional, Set
try:
   import sympy as sp
except ImportError:  # pragma: no cover - depends on user environment
   sp = None  # type: ignore
# Import the core geometry engine
try:
   from AlphaHayden import GeometryEngine, Constraint
except Exception:
   from .AlphaHayden import GeometryEngine, Constraint  # type: ignore

class SymbolicSolver:
   """
   Build a symbolic system from a GeometryEngine snapshot and provide
   small query helpers (solve / prove).
   Usage:
       eng = GeometryEngine()
       ... build geometry, add givens ...
       from AlphaHaydenSymbolic import SymbolicSolver
       solver = SymbolicSolver(eng)
       result = solver.solve_segment_length("sAB")
   """
   def __init__(self, engine: GeometryEngine):
       if sp is None:
           raise ImportError(
               "SymPy is required for SymbolicSolver. "
               "Install it with `pip install sympy`."
           )
       self.engine = engine
       # point label -> (x_symbol, y_symbol)
       self.point_syms: Dict[str, Tuple[sp.Symbol, sp.Symbol]] = {}
       # segment label -> length symbol (if we introduce one)
       self.segment_length_syms: Dict[str, sp.Symbol] = {}
       # List of equations (sympy Eq or expressions == 0)
       self.equations: List[sp.Eq] = []
       # Set of all symbols used (coords + length vars, etc.)
       self._all_symbols: Set[sp.Symbol] = set()
       # Build system on creation
       self._build_system()
   # ------------------------------------------------------------------
   # Core symbol helpers
   # ------------------------------------------------------------------
   def _ensure_point_symbols(self, label: str) -> Tuple[sp.Symbol, sp.Symbol]:
       """Ensure we have SymPy symbols for point 'label', e.g. 'A' -> (x_A, y_A)."""
       if label not in self.point_syms:
           x = sp.symbols(f"x_{label}")
           y = sp.symbols(f"y_{label}")
           self.point_syms[label] = (x, y)
           self._all_symbols.add(x)
           self._all_symbols.add(y)
       return self.point_syms[label]
   def _point_coords_expr(self, label: str) -> Tuple[sp.Expr, sp.Expr]:
       """Return symbolic coordinates (x_label, y_label)."""
       return self._ensure_point_symbols(label)
   def _segment_points(self, seg_label: str) -> Optional[Tuple[str, str]]:
       """
       Resolve a segment label to its endpoint point labels.
       First look in engine.segments; if not found but seg_label looks like
       two point labels concatenated (e.g. "AB"), and both points exist,
       we treat that as an implicit segment AB.
       """
       seg = self.engine.segments.get(seg_label)
       if seg and seg.p1 and seg.p2:
           return seg.p1, seg.p2
       # fallback: implicit two-letter segment "AB"
       if len(seg_label) == 2:
           a, b = seg_label[0], seg_label[1]
           if a in self.engine.points and b in self.engine.points:
               return a, b
       return None
   def _length_sq_expr(self, seg_label: str) -> sp.Expr:
       """Return symbolic expression for squared length of segment `seg_label`."""
       pts = self._segment_points(seg_label)
       if not pts:
           raise ValueError(f"Unknown segment or endpoints for label '{seg_label}'")
       A_label, B_label = pts
       xA, yA = self._point_coords_expr(A_label)
       xB, yB = self._point_coords_expr(B_label)
       return (xA - xB) ** 2 + (yA - yB) ** 2
   def _angle_cos_expr(self, A: str, B: str, C: str) -> sp.Expr:
       """cos(∠ABC) using dot product formula."""
       xA, yA = self._point_coords_expr(A)
       xB, yB = self._point_coords_expr(B)
       xC, yC = self._point_coords_expr(C)
       ux, uy = xA - xB, yA - yB
       vx, vy = xC - xB, yC - yB
       dot = ux * vx + uy * vy
       nu2 = ux ** 2 + uy ** 2
       nv2 = vx ** 2 + vy ** 2
       cos_expr = dot / (sp.sqrt(nu2) * sp.sqrt(nv2))
       return cos_expr
   # ------------------------------------------------------------------
   # System construction
   # ------------------------------------------------------------------
   def _build_system(self) -> None:
       """
       Build symbolic variables and equations from the engine snapshot.
       Steps:
       - Create symbols for each point.
       - Add equations for numeric coordinates (x = value, y = value).
       - Encode constraints (segment_length, segment_equal, ratio_equal,
         midpoint, on_line, on_circle, parallel, perpendicular, angle_value,
         angle_equal).
       - If no numeric coordinates exist, optionally fix a frame to remove
         rigid motion (A=(0,0), B on x-axis).
       """
       self.equations = []
       self.point_syms.clear()
       self.segment_length_syms.clear()
       self._all_symbols.clear()
       # 1) Symbols for all existing points
       numeric_points_exist = False
       for label, p in self.engine.points.items():
           x_sym, y_sym = self._ensure_point_symbols(label)
           if p.x is not None:
               self.equations.append(sp.Eq(x_sym, float(p.x)))
               numeric_points_exist = True
           if p.y is not None:
               self.equations.append(sp.Eq(y_sym, float(p.y)))
               numeric_points_exist = True
       # 2) If there are no numeric coordinates at all, fix a simple frame
       if not numeric_points_exist and self.engine.points:
           labels = sorted(self.engine.points.keys())
           A_label = labels[0]
           xA, yA = self._point_coords_expr(A_label)
           # Place A at (0, 0)
           self.equations.append(sp.Eq(xA, 0))
           self.equations.append(sp.Eq(yA, 0))
           if len(labels) >= 2:
               B_label = labels[1]
               xB, yB = self._point_coords_expr(B_label)
               # Constrain B to lie on x-axis (y_B = 0)
               self.equations.append(sp.Eq(yB, 0))
       # 3) Encode constraints as equations
       for c in self.engine.constraints:
           try:
               self._encode_constraint(c)
           except Exception:
               # keep robust: a failure on one constraint shouldn't kill everything
               continue
   def _encode_constraint(self, c: Constraint) -> None:
       """
       Convert a single Constraint into one or more SymPy equations where possible.
       """
       t = c.type
       d = c.data or {}
       if t == "segment_length":
           seg = d.get("segment")
           value = d.get("value")
           if seg is None:
               return
           L2 = self._length_sq_expr(seg)
           if isinstance(value, (int, float)):
               eq = sp.Eq(L2, float(value) ** 2)
               self.equations.append(eq)
           else:
               # symbolic length
               if seg not in self.segment_length_syms:
                   L_sym = sp.symbols(f"L_{seg}")
                   self.segment_length_syms[seg] = L_sym
                   self._all_symbols.add(L_sym)
               else:
                   L_sym = self.segment_length_syms[seg]
               eq = sp.Eq(L2, L_sym ** 2)
               self.equations.append(eq)
       elif t == "segment_equal":
           segs = d.get("segments", [])
           if len(segs) == 2:
               s1, s2 = segs
               L1 = self._length_sq_expr(s1)
               L2 = self._length_sq_expr(s2)
               self.equations.append(sp.Eq(L1, L2))
       elif t == "ratio_equal":
           pairs = d.get("pairs", [])
           # expecting pairs = [[s1, s2], [s3, s4]]
           if len(pairs) == 2 and len(pairs[0]) == 2 and len(pairs[1]) == 2:
               s1, s2 = pairs[0]
               s3, s4 = pairs[1]
               L1 = self._length_sq_expr(s1)
               L2 = self._length_sq_expr(s2)
               L3 = self._length_sq_expr(s3)
               L4 = self._length_sq_expr(s4)
               # L1/L2 = L3/L4  -->  L1*L4 - L2*L3 = 0
               self.equations.append(sp.Eq(L1 * L4, L2 * L3))
       elif t == "midpoint":
           # midpoint: M is midpoint of segment
           M_label = d.get("point")
           seg = d.get("segment")
           if M_label and seg:
               pts = self._segment_points(seg)
               if not pts:
                   return
               A_label, B_label = pts
               xM, yM = self._point_coords_expr(M_label)
               xA, yA = self._point_coords_expr(A_label)
               xB, yB = self._point_coords_expr(B_label)
               self.equations.append(sp.Eq(2 * xM, xA + xB))
               self.equations.append(sp.Eq(2 * yM, yA + yB))
       elif t == "on_line":
           P_label = d.get("point")
           line_label = d.get("line")
           if P_label and line_label:
               line = self.engine.lines.get(line_label)
               if not (line and line.p1 and line.p2):
                   return
               A_label = line.p1
               B_label = line.p2
               xP, yP = self._point_coords_expr(P_label)
               xA, yA = self._point_coords_expr(A_label)
               xB, yB = self._point_coords_expr(B_label)
               # collinearity: (P-A) x (B-A) = 0
               expr = (xP - xA) * (yB - yA) - (yP - yA) * (xB - xA)
               self.equations.append(sp.Eq(expr, 0))
       elif t == "parallel":
           # lines: [l1, l2]
           ls = d.get("lines", [])
           if len(ls) == 2:
               l1_label, l2_label = ls
               l1 = self.engine.lines.get(l1_label)
               l2 = self.engine.lines.get(l2_label)
               if not (l1 and l2 and l1.p1 and l1.p2 and l2.p1 and l2.p2):
                   return
               A_label, B_label = l1.p1, l1.p2
               C_label, D_label = l2.p1, l2.p2
               xA, yA = self._point_coords_expr(A_label)
               xB, yB = self._point_coords_expr(B_label)
               xC, yC = self._point_coords_expr(C_label)
               xD, yD = self._point_coords_expr(D_label)
               # parallel: cross product of direction vectors = 0
               expr = (xB - xA) * (yD - yC) - (yB - yA) * (xD - xC)
               self.equations.append(sp.Eq(expr, 0))
       elif t == "perpendicular":
           ls = d.get("lines", [])
           if len(ls) == 2:
               l1_label, l2_label = ls
               l1 = self.engine.lines.get(l1_label)
               l2 = self.engine.lines.get(l2_label)
               if not (l1 and l2 and l1.p1 and l1.p2 and l2.p1 and l2.p2):
                   return
               A_label, B_label = l1.p1, l1.p2
               C_label, D_label = l2.p1, l2.p2
               xA, yA = self._point_coords_expr(A_label)
               xB, yB = self._point_coords_expr(B_label)
               xC, yC = self._point_coords_expr(C_label)
               xD, yD = self._point_coords_expr(D_label)
               # perpendicular: dot product = 0
               expr = (xB - xA) * (xD - xC) + (yB - yA) * (yD - yC)
               self.equations.append(sp.Eq(expr, 0))
       elif t == "on_circle":
           P_label = d.get("point")
           circle_label = d.get("circle")
           if P_label and circle_label:
               circle = self.engine.circles.get(circle_label)
               if not (circle and circle.center and circle.radius is not None):
                   return
               O_label = circle.center
               r = circle.radius
               xO, yO = self._point_coords_expr(O_label)
               xP, yP = self._point_coords_expr(P_label)
               expr = (xP - xO) ** 2 + (yP - yO) ** 2 - float(r) ** 2
               self.equations.append(sp.Eq(expr, 0))
       elif t == "angle_value":
           # ∠ABC has given measure (possibly numeric)
           pts = d.get("points", [])
           deg_val = d.get("degrees")
           if len(pts) == 3 and deg_val is not None:
               A, B, C = pts
               cos_expr = self._angle_cos_expr(A, B, C)
               if isinstance(deg_val, (int, float)):
                   theta_rad = float(deg_val) * sp.pi / 180.0
                   cos_val = sp.cos(theta_rad)
                   self.equations.append(sp.Eq(cos_expr, cos_val))
               else:
                   # symbolic angle value: introduce symbol
                   ang_sym = sp.symbols(f"theta_{A}{B}{C}")
                   self._all_symbols.add(ang_sym)
                   self.equations.append(sp.Eq(cos_expr, sp.cos(ang_sym)))
       elif t == "angle_equal":
           # ∠ABC = ∠DEF
           angs = d.get("angles", [])
           if len(angs) == 2 and len(angs[0]) == 3 and len(angs[1]) == 3:
               A1, B1, C1 = angs[0]
               A2, B2, C2 = angs[1]
               cos1 = self._angle_cos_expr(A1, B1, C1)
               cos2 = self._angle_cos_expr(A2, B2, C2)
               self.equations.append(sp.Eq(cos1, cos2))
       # many other constraint types are consequences, not givens, so we skip them
   # ------------------------------------------------------------------
   # Solving / proving helpers
   # ------------------------------------------------------------------
   def _solve_system(self) -> List[Dict[sp.Symbol, Any]]:
       """Attempt to solve the entire system for all symbols."""
       if not self.equations:
           return []
       try:
           sols = sp.solve(self.equations, dict=True)
       except Exception:
           sols = []
       return sols
   def solve_segment_length(self, segment: str) -> Dict[str, Any]:
       """
       Try to compute the length of `segment`.
       Returns a dict with keys:
       - "status": "ok" | "underdetermined" | "no_solution"
       - "expression": SymPy expression (if status == "ok")
       - "numeric": float approximation (if evaluable)
       """
       L2_expr = self._length_sq_expr(segment)
       L_expr = sp.sqrt(L2_expr)
       sols = self._solve_system()
       if not sols:
           try:
               simplified = sp.simplify(L_expr)
               return {
                   "status": "ok",
                   "expression": simplified,
                   "numeric": float(simplified.evalf()) if simplified.free_symbols == set() else None,
               }
           except Exception:
               return {"status": "underdetermined"}
       sol = sols[0]
       try:
           val = sp.simplify(L_expr.subs(sol))
       except Exception:
           return {"status": "underdetermined"}
       try:
           numeric = float(val.evalf())
       except Exception:
           numeric = None
       return {"status": "ok", "expression": val, "numeric": numeric}
   def prove_segment_equal(self, seg1: str, seg2: str) -> Dict[str, Any]:
       """
       Try to decide if |seg1| = |seg2| holds in all found solutions.
       """
       L1 = self._length_sq_expr(seg1)
       L2 = self._length_sq_expr(seg2)
       diff = L1 - L2
       sols = self._solve_system()
       if not sols:
           try:
               simp = sp.simplify(diff)
               if simp == 0:
                   return {"status": "proved", "witness_difference": 0}
               else:
                   return {"status": "not_proved", "witness_difference": simp}
           except Exception:
               return {"status": "underdetermined"}
       for sol in sols:
           try:
               val = sp.simplify(diff.subs(sol))
           except Exception:
               continue
           if val != 0:
               return {"status": "not_proved", "witness_difference": val}
       return {"status": "proved", "witness_difference": 0}
   def prove_angle_equal(self, pts1: Tuple[str, str, str], pts2: Tuple[str, str, str]) -> Dict[str, Any]:
       """
       Try to decide if ∠A1B1C1 = ∠A2B2C2 (by comparing cosines).
       """
       A1, B1, C1 = pts1
       A2, B2, C2 = pts2
       cos1 = self._angle_cos_expr(A1, B1, C1)
       cos2 = self._angle_cos_expr(A2, B2, C2)
       diff = cos1 - cos2
       sols = self._solve_system()
       if not sols:
           try:
               simp = sp.simplify(diff)
               if simp == 0:
                   return {"status": "proved", "witness_difference": 0}
               else:
                   return {"status": "not_proved", "witness_difference": simp}
           except Exception:
               return {"status": "underdetermined"}
       for sol in sols:
           try:
               val = sp.simplify(diff.subs(sol))
           except Exception:
               continue
           if val != 0:
               return {"status": "not_proved", "witness_difference": val}
       return {"status": "proved", "witness_difference": 0}
   def prove_right_angle(self, pts: Tuple[str, str, str]) -> Dict[str, Any]:
       """
       Try to decide if ∠ABC is a right angle (90°) via dot product = 0.
       """
       A, B, C = pts
       xA, yA = self._point_coords_expr(A)
       xB, yB = self._point_coords_expr(B)
       xC, yC = self._point_coords_expr(C)
       ux, uy = xA - xB, yA - yB
       vx, vy = xC - xB, yC - yB
       dot = ux * vx + uy * vy
       sols = self._solve_system()
       if not sols:
           try:
               simp = sp.simplify(dot)
               if simp == 0:
                   return {"status": "proved", "witness_dot": 0}
               else:
                   return {"status": "not_proved", "witness_dot": simp}
           except Exception:
               return {"status": "underdetermined"}
       for sol in sols:
           try:
               val = sp.simplify(dot.subs(sol))
           except Exception:
               continue
           if val != 0:
               return {"status": "not_proved", "witness_dot": val}
       return {"status": "proved", "witness_dot": 0}
   # ------------------------------------------------------------------
   # Utility / debug helpers
   # ------------------------------------------------------------------
   def equations_str(self) -> str:
       """Return a multi-line string listing all equations in the system."""
       return "\n".join(str(eq) for eq in self.equations)
   def variables_str(self) -> str:
       """Return a string listing all symbols used."""
       syms = sorted(self._all_symbols, key=lambda s: s.name)
       return ", ".join(str(s) for s in syms)

if __name__ == "__main__":
   # Tiny demo / sanity check.
   from AlphaHayden import GeometryEngine  # or relative import if needed
   eng = GeometryEngine()
   eng.add_point("A", 0, 0)
   eng.add_point("B", 3, 4)
   eng.add_segment("sAB", "A", "B")
   eng.give_segment_length("sAB", 5, note="given hypotenuse")
   solver = SymbolicSolver(eng)
   print("Variables:", solver.variables_str())
   print("Equations:")
   print(solver.equations_str())
   print("Length sAB:", solver.solve_segment_length("sAB"))