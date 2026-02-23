"""
AlphaHayden.py
Lightweight geometry engine scaffold intended as a foundation for a more
feature-rich geometry reasoning system (in the spirit of AlphaGeometry).
Focus:
- Clear program structure and APIs.
- A small but growing rule set for numeric geometry reasoning.
- A flexible constraint system that can also encode symbolic / "given"
 information about lengths, angles, equalities and ratios for future
 algebraic solving.
This file is intentionally dependency-free (no SymPy etc.).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple
import json
import math
import uuid

# ---------------------------------------------------------------------
# Helper: IDs
# ---------------------------------------------------------------------
def _new_id(prefix: str = "obj") -> str:
   return f"{prefix}_{uuid.uuid4().hex[:8]}"

# ---------------------------------------------------------------------
# Core geometry objects
# ---------------------------------------------------------------------






@dataclass
class GeometryObject:
   id: str = field(default_factory=lambda: _new_id("gobj"))
   label: Optional[str] = None
   meta: Dict[str, Any] = field(default_factory=dict)
   def short(self) -> str:
       return self.label or self.id

@dataclass
class Point(GeometryObject):
   x: Optional[float] = None
   y: Optional[float] = None
   def is_numeric(self) -> bool:
       return self.x is not None and self.y is not None
   def dist_to(self, other: "Point") -> Optional[float]:
       if not self.is_numeric() or not other.is_numeric():
           return None
       return math.hypot(self.x - other.x, self.y - other.y)

@dataclass
class Line(GeometryObject):
   # Represented either by two point labels or by normalized coefficients (a,b,c)
   p1: Optional[str] = None
   p2: Optional[str] = None
   a: Optional[float] = None
   b: Optional[float] = None
   c: Optional[float] = None
   def set_from_points(self, p1: Point, p2: Point) -> None:
       """
       Initialize line from two points. If numeric, also compute normalized ax + by + c = 0 form.
       """
       self.p1 = p1.label or p1.id
       self.p2 = p2.label or p2.id
       if p1.is_numeric() and p2.is_numeric():
           # line through p1 and p2: (y2-y1)x - (x2-x1)y + (x2-x1)y1 - (y2-y1)x1 = 0
           a = (p2.y - p1.y)
           b = -(p2.x - p1.x)
           c = (p2.x - p1.x) * p1.y - (p2.y - p1.y) * p1.x
           norm = math.hypot(a, b)
           if norm > 0:
               self.a = a / norm
               self.b = b / norm
               self.c = c / norm
           else:
               self.a = self.b = self.c = None

@dataclass
class Segment(GeometryObject):
   p1: Optional[str] = None
   p2: Optional[str] = None

@dataclass
class Circle(GeometryObject):
   center: Optional[str] = None
   radius: Optional[float] = None  # numeric radius if known

@dataclass
class Polygon(GeometryObject):
   vertices: List[str] = field(default_factory=list)
@dataclass
class Quadrilateral(GeometryObject):
    vertices: List[str] = field(default_factory=list)  # 4 vertices in order
def _distance_between_points(p1: Point, p2: Point) -> Optional[float]:
    """Helper to get distance between two points"""
    if not (p1.is_numeric() and p2.is_numeric()):
        return None
    return math.hypot(p1.x - p2.x, p1.y - p2.y)

def _are_parallel_segments(p1: Point, p2: Point, p3: Point, p4: Point, tol: float = 1e-9) -> Optional[bool]:
    """Check if segment p1p2 is parallel to segment p3p4"""
    if not (p1.is_numeric() and p2.is_numeric() and p3.is_numeric() and p4.is_numeric()):
        return None
    
    # Direction vectors
    d1x, d1y = p2.x - p1.x, p2.y - p1.y
    d2x, d2y = p4.x - p3.x, p4.y - p3.y
    
    # Cross product should be 0 for parallel lines
    cross = d1x * d2y - d1y * d2x
    return abs(cross) < tol

def _are_perpendicular_segments(p1: Point, p2: Point, p3: Point, p4: Point, tol: float = 1e-9) -> Optional[bool]:
    """Check if segment p1p2 is perpendicular to segment p3p4"""
    if not (p1.is_numeric() and p2.is_numeric() and p3.is_numeric() and p4.is_numeric()):
        return None
    
    # Direction vectors
    d1x, d1y = p2.x - p1.x, p2.y - p1.y
    d2x, d2y = p4.x - p3.x, p4.y - p3.y
    
    # Dot product should be 0 for perpendicular lines
    dot = d1x * d2x + d1y * d2y
    return abs(dot) < tol

def _get_quadrilateral_vertices_ordered(vertices: List[str], engine: GeometryEngine) -> Optional[List[Point]]:
    """Get vertices in proper order (counterclockwise) for a convex quadrilateral"""
    if len(vertices) != 4:
        return None
    
    points = [engine.find_point(v) for v in vertices]
    if not all(p and p.is_numeric() for p in points):
        return None
    
    # Simple ordering by angle from centroid
    cx = sum(p.x for p in points) / 4
    cy = sum(p.y for p in points) / 4
    
    def angle_from_center(p):
        return math.atan2(p.y - cy, p.x - cx)
    
    ordered_points = sorted(points, key=angle_from_center)
    return ordered_points

def _rule_detect_quadrilaterals(engine: GeometryEngine) -> Iterable[Constraint]:
    """Detect quadrilaterals from sets of 4 points"""
    pts = list(engine.points.values())
    
    # Check all combinations of 4 points
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            for k in range(j + 1, len(pts)):
                for l in range(k + 1, len(pts)):
                    vertices = [pts[i].label, pts[j].label, pts[k].label, pts[l].label]
                    
                    # In theoretical mode, assume any 4 distinct points can form a quadrilateral
                    if engine.allow_symbolic:
                        quad_label = f"quad_{''.join(vertices)}"
                        yield Constraint(
                            type="quadrilateral",
                            data={"label": quad_label, "vertices": vertices}
                        )
                        continue
                    
                    # Original numeric logic for non-theoretical mode
                    ordered_points = _get_quadrilateral_vertices_ordered(vertices, engine)
                    if ordered_points is None:
                        continue
                    
                    ordered_labels = [p.label for p in ordered_points]
                    quad_label = f"quad_{''.join(ordered_labels)}"
                    
                    yield Constraint(
                        type="quadrilateral",
                        data={"label": quad_label, "vertices": ordered_labels}
                    )


def _rule_classify_parallelogram(engine: GeometryEngine) -> Iterable[Constraint]:
    """Classify parallelograms: opposite sides are parallel"""
    for c in engine.find_constraints(type="quadrilateral"):
        vertices = c.data.get("vertices", [])
        if len(vertices) != 4:
            continue
        
        quad_label = c.data.get("label")
        
        # In theoretical mode, check for symbolic parallel constraints
        if engine.allow_symbolic:
            # Look for given parallel constraints that would make this a parallelogram
            A, B, C, D = vertices
            
            # Check if we have constraints stating opposite sides are parallel
            has_AB_CD_parallel = any(
                pc.type == "parallel" and 
                set(pc.data.get("lines", [])) == {f"l{A}{B}", f"l{C}{D}"}
                for pc in engine.constraints
            )
            
            has_BC_DA_parallel = any(
                pc.type == "parallel" and 
                set(pc.data.get("lines", [])) == {f"l{B}{C}", f"l{D}{A}"}
                for pc in engine.constraints
            )
            
            if has_AB_CD_parallel and has_BC_DA_parallel:
                yield Constraint(
                    type="parallelogram",
                    data={"quadrilateral": quad_label, "vertices": vertices},
                    note="parallelogram by given parallel constraints"
                )
                continue
        
        # Original numeric logic
        points = [engine.find_point(v) for v in vertices]
        if not all(p and p.is_numeric() for p in points):
            continue
        
        A, B, C, D = points
        
        # Check if opposite sides are parallel: AB || CD and BC || DA
        ab_cd_parallel = _are_parallel_segments(A, B, C, D)
        bc_da_parallel = _are_parallel_segments(B, C, D, A)
        
        if ab_cd_parallel and bc_da_parallel:
            yield Constraint(
                type="parallelogram",
                data={"quadrilateral": quad_label, "vertices": vertices}
            )

def _rule_classify_rectangle(engine: GeometryEngine) -> Iterable[Constraint]:
    """Classify rectangles: parallelograms with right angles"""
    for c in engine.find_constraints(type="parallelogram"):
        vertices = c.data.get("vertices", [])
        if len(vertices) != 4:
            continue
        
        quad_label = c.data.get("quadrilateral")
        
        # In theoretical mode, check for right angle constraints
        if engine.allow_symbolic:
            A, B, C, D = vertices
            
            # Look for right angle constraints at any vertex
            has_right_angle = any(
                ac.type == "angle_value" and
                ac.data.get("degrees") == 90 and
                set(ac.data.get("points", [])) in [
                    {A, B, C}, {B, C, D}, {C, D, A}, {D, A, B}
                ]
                for ac in engine.constraints
            )
            
            # Or look for perpendicular line constraints
            has_perp_sides = any(
                pc.type == "perpendicular" and
                set(pc.data.get("lines", [])) in [
                    {f"l{A}{B}", f"l{B}{C}"}, {f"l{B}{C}", f"l{C}{D}"},
                    {f"l{C}{D}", f"l{D}{A}"}, {f"l{D}{A}", f"l{A}{B}"}
                ]
                for pc in engine.constraints
            )
            
            if has_right_angle or has_perp_sides:
                yield Constraint(
                    type="rectangle",
                    data={"quadrilateral": quad_label, "vertices": vertices},
                    note="rectangle by given right angle/perpendicular constraints"
                )
                continue
        
        # Original numeric logic
        points = [engine.find_point(v) for v in vertices]
        if not all(p and p.is_numeric() for p in points):
            continue
        
        A, B, C, D = points
        ab_bc_perp = _are_perpendicular_segments(A, B, B, C)
        
        if ab_bc_perp:
            yield Constraint(
                type="rectangle",
                data={"quadrilateral": quad_label, "vertices": vertices}
            )

def _rule_classify_rhombus(engine: GeometryEngine) -> Iterable[Constraint]:
    """Classify rhombuses: parallelograms with all sides equal"""
    for c in engine.find_constraints(type="parallelogram"):
        vertices = c.data.get("vertices", [])
        if len(vertices) != 4:
            continue
        
        quad_label = c.data.get("quadrilateral")
        
        # In theoretical mode, check for equal segment constraints
        if engine.allow_symbolic:
            A, B, C, D = vertices
            
            # Look for segment equality constraints
            sides = [f"s{A}{B}", f"s{B}{C}", f"s{C}{D}", f"s{D}{A}"]
            
            # Check if all sides are declared equal (various combinations)
            equal_segments = [
                ec for ec in engine.constraints 
                if ec.type == "segment_equal" and 
                all(seg in sides for seg in ec.data.get("segments", []))
            ]
            
            # Or check for segment length constraints with same value
            segment_lengths = {}
            for sc in engine.constraints:
                if sc.type == "segment_length":
                    seg = sc.data.get("segment")
                    val = sc.data.get("value")
                    if seg in sides:
                        segment_lengths[seg] = val
            
            # Check if all sides have the same length value
            if len(segment_lengths) >= 4:
                values = list(segment_lengths.values())
                if len(set(str(v) for v in values)) == 1:  # All same value
                    yield Constraint(
                        type="rhombus",
                        data={"quadrilateral": quad_label, "vertices": vertices},
                        note="rhombus by given equal side constraints"
                    )
                    continue
            
            # Check for sufficient equal segment constraints
            if len(equal_segments) >= 3:  # If 3 pairs are equal, all 4 are equal
                yield Constraint(
                    type="rhombus",
                    data={"quadrilateral": quad_label, "vertices": vertices},
                    note="rhombus by given equal segment constraints"
                )
                continue
        
        # Original numeric logic
        points = [engine.find_point(v) for v in vertices]
        if not all(p and p.is_numeric() for p in points):
            continue
        
        A, B, C, D = points
        
        AB = _distance_between_points(A, B)
        BC = _distance_between_points(B, C)
        CD = _distance_between_points(C, D)
        DA = _distance_between_points(D, A)
        
        if all(side is not None for side in [AB, BC, CD, DA]):
            if (_is_close(AB, BC) and _is_close(BC, CD) and _is_close(CD, DA)):
                yield Constraint(
                    type="rhombus",
                    data={"quadrilateral": quad_label, "vertices": vertices}
                )

def _rule_classify_square(engine: GeometryEngine) -> Iterable[Constraint]:
    """Classify squares: shapes that are both rectangles and rhombuses"""
    rectangles = {c.data["quadrilateral"] for c in engine.find_constraints(type="rectangle")}
    rhombuses = {c.data["quadrilateral"] for c in engine.find_constraints(type="rhombus")}
    
    # A square is both a rectangle and a rhombus
    squares = rectangles.intersection(rhombuses)
    
    for quad_label in squares:
        # Find the original quadrilateral constraint to get vertices
        quad_constraint = None
        for c in engine.find_constraints(type="quadrilateral"):
            if c.data.get("label") == quad_label:
                quad_constraint = c
                break
        
        if quad_constraint:
            yield Constraint(
                type="square",
                data={"quadrilateral": quad_label, "vertices": quad_constraint.data["vertices"]},
                note="square because it's both rectangle and rhombus"
            )

def _rule_classify_trapezoid(engine: GeometryEngine) -> Iterable[Constraint]:
    """Classify trapezoids: exactly one pair of parallel sides"""
    for c in engine.find_constraints(type="quadrilateral"):
        vertices = c.data.get("vertices", [])
        if len(vertices) != 4:
            continue
        
        quad_label = c.data.get("label")
        
        # Skip if already classified as parallelogram
        if any(pc.data.get("quadrilateral") == quad_label 
               for pc in engine.find_constraints(type="parallelogram")):
            continue
        
        # In theoretical mode, check for exactly one pair of parallel constraints
        if engine.allow_symbolic:
            A, B, C, D = vertices
            
            parallel_constraints = []
            for pc in engine.constraints:
                if pc.type == "parallel":
                    lines = pc.data.get("lines", [])
                    if len(lines) == 2:
                        # Check if this parallel constraint involves opposite sides
                        if set(lines) == {f"l{A}{B}", f"l{C}{D}"}:
                            parallel_constraints.append(("AB", "CD"))
                        elif set(lines) == {f"l{B}{C}", f"l{D}{A}"}:
                            parallel_constraints.append(("BC", "DA"))
            
            # Trapezoid has exactly one pair of parallel sides
            if len(parallel_constraints) == 1:
                parallel_sides = list(parallel_constraints[0])
                yield Constraint(
                    type="trapezoid",
                    data={"quadrilateral": quad_label, "vertices": vertices, "parallel_sides": parallel_sides},
                    note="trapezoid by given parallel constraints"
                )
                continue
        
        # Original numeric logic
        points = [engine.find_point(v) for v in vertices]
        if not all(p and p.is_numeric() for p in points):
            continue
        
        A, B, C, D = points
        
        ab_cd_parallel = _are_parallel_segments(A, B, C, D)
        bc_da_parallel = _are_parallel_segments(B, C, D, A)
        
        if (ab_cd_parallel and not bc_da_parallel) or (bc_da_parallel and not ab_cd_parallel):
            parallel_sides = ["AB", "CD"] if ab_cd_parallel else ["BC", "DA"]
            yield Constraint(
                type="trapezoid",
                data={"quadrilateral": quad_label, "vertices": vertices, "parallel_sides": parallel_sides}
            )

def _rule_classify_kite(engine: GeometryEngine) -> Iterable[Constraint]:
    """Classify kites: two pairs of adjacent sides are equal"""
    for c in engine.find_constraints(type="quadrilateral"):
        vertices = c.data.get("vertices", [])
        if len(vertices) != 4:
            continue
        
        quad_label = c.data.get("label")
        
        # Skip if already classified as rhombus
        if any(rc.data.get("quadrilateral") == quad_label 
               for rc in engine.find_constraints(type="rhombus")):
            continue
        
        # In theoretical mode, check for adjacent equal sides constraints
        if engine.allow_symbolic:
            A, B, C, D = vertices
            sides = [f"s{A}{B}", f"s{B}{C}", f"s{C}{D}", f"s{D}{A}"]
            
            # Check for equal segment constraints
            equal_pairs = []
            for ec in engine.constraints:
                if ec.type == "segment_equal":
                    segs = ec.data.get("segments", [])
                    if len(segs) == 2 and all(seg in sides for seg in segs):
                        equal_pairs.append(tuple(segs))
            
            # Check for kite patterns: two pairs of adjacent equal sides
            # Pattern 1: AB=DA and BC=CD
            pattern1 = any(
                set(pair) == {f"s{A}{B}", f"s{D}{A}"} for pair in equal_pairs
            ) and any(
                set(pair) == {f"s{B}{C}", f"s{C}{D}"} for pair in equal_pairs
            )
            
            # Pattern 2: AB=BC and CD=DA  
            pattern2 = any(
                set(pair) == {f"s{A}{B}", f"s{B}{C}"} for pair in equal_pairs
            ) and any(
                set(pair) == {f"s{C}{D}", f"s{D}{A}"} for pair in equal_pairs
            )
            
            if pattern1 or pattern2:
                yield Constraint(
                    type="kite",
                    data={"quadrilateral": quad_label, "vertices": vertices},
                    note="kite by given adjacent equal side constraints"
                )
                continue
        
        # Original numeric logic
        points = [engine.find_point(v) for v in vertices]
        if not all(p and p.is_numeric() for p in points):
            continue
        
        A, B, C, D = points
        
        AB = _distance_between_points(A, B)
        BC = _distance_between_points(B, C)
        CD = _distance_between_points(C, D)
        DA = _distance_between_points(D, A)
        
        if all(side is not None for side in [AB, BC, CD, DA]):
            kite_pattern1 = _is_close(AB, DA) and _is_close(BC, CD) and not _is_close(AB, BC)

# ---------------------------------------------------------------------
# Constraints
# ---------------------------------------------------------------------
@dataclass
class Constraint:
   type: str                       # e.g. "midpoint", "triangle", "segment_equal"
   data: Dict[str, Any]            # payload, structure depends on type
   provenance: Optional[str] = None  # which rule / user action created this
   note: Optional[str] = None        # optional human explanation

# ---------------------------------------------------------------------
# Engine core
# ---------------------------------------------------------------------
class GeometryEngine:
   def __init__(self) -> None:
       self.points: Dict[str, Point] = {}
       self.lines: Dict[str, Line] = {}
       self.segments: Dict[str, Segment] = {}
       self.circles: Dict[str, Circle] = {}
       self.polygons: Dict[str, Polygon] = {}
       self.constraints: List[Constraint] = []
       self.quadrilaterals: Dict[str, Quadrilateral] = {}
       # repository of math facts (loaded from AlphaHaydenMathFacts.py)
       self.facts: Dict[str, Dict[str, Any]] = {}
       # When True, some rules will operate in a symbolic/theoretical mode
       # where numeric coordinates are not required (e.g., detect triangles
       # solely from labels). The UI can toggle this when the user enables
       # purely theoretical mode.
       self.allow_symbolic: bool = False
       # (name, fn, desc)
       self._rules: List[Tuple[str, Callable[["GeometryEngine"], Iterable[Constraint]], str]] = []
   # --- object creation helpers ---
   def add_point(self, label: str, x: Optional[float] = None, y: Optional[float] = None) -> Point:
       p = Point(label=label, x=x, y=y)
       self.points[p.label] = p
       return p
   def find_point(self, label: Optional[str]) -> Optional[Point]:
       if label is None:
           return None
       return self.points.get(label)


   def add_line(
       self,
       label: str,
       p1_label: Optional[str] = None,
       p2_label: Optional[str] = None,
       a: Optional[float] = None,
       b: Optional[float] = None,
       c: Optional[float] = None,
   ) -> Line:
       l = Line(label=label, p1=p1_label, p2=p2_label, a=a, b=b, c=c)
       if p1_label and p2_label:
           p1 = self.find_point(p1_label)
           p2 = self.find_point(p2_label)
           if p1 and p2:
               l.set_from_points(p1, p2)
       self.lines[l.label] = l
       return l
   def add_segment(self, label: str, p1_label: str, p2_label: str) -> Segment:
       s = Segment(label=label, p1=p1_label, p2=p2_label)
       self.segments[s.label] = s
       return s
   def add_circle(self, label: str, center_label: str, radius: Optional[float]) -> Circle:
       c = Circle(label=label, center=center_label, radius=radius)
       self.circles[c.label] = c
       return c
   def add_polygon(self, label: str, vertices: List[str]) -> Polygon:
       p = Polygon(label=label, vertices=vertices)
       self.polygons[p.label] = p
       return p
   def add_constraint(self, constraint: Constraint) -> None:
       self.constraints.append(constraint)
   # --- rule registration / inference ---
   def register_rule(self, name: str, fn: Callable[["GeometryEngine"], Iterable[Constraint]], desc: str = "") -> None:
       self._rules.append((name, fn, desc))
   def _same_constraint(self, a: Constraint, b: Constraint) -> bool:
       return a.type == b.type and a.data == b.data
   def infer(self, max_rounds: int = 5) -> int:
       """
       Forward-chain all registered rules up to max_rounds.
       Returns the number of newly-added constraints.
       """
       new = 0
       for _ in range(max_rounds):
           added = 0
           for name, rule, _desc in list(self._rules):
               try:
                   for c in rule(self):
                       if c.provenance is None:
                           c.provenance = name
                       if not any(self._same_constraint(c, ex) for ex in self.constraints):
                           self.add_constraint(c)
                           added += 1
               except Exception:
                   # rule errors should not kill the engine
                   continue
           if added == 0:
               break
           new += added
       return new
   def add_quadrilateral(self, label: str, vertices: List[str]) -> Quadrilateral:
       q = Quadrilateral(label=label, vertices=vertices)
       self.quadrilaterals[q.label] = q
       return q

   # --- query helpers / snapshots ---
   def summarize(self) -> str:
       return (
           f"Points:{len(self.points)} "
           f"Lines:{len(self.lines)} "
           f"Segments:{len(self.segments)} "
           f"Circles:{len(self.circles)} "
           f"Constraints:{len(self.constraints)}"
       )
   def to_json(self) -> str:
       snap = {
           "points": {k: {"x": v.x, "y": v.y} for k, v in self.points.items()},
           "constraints": [
               {"type": c.type, "data": c.data, "provenance": c.provenance, "note": c.note}
               for c in self.constraints
           ],
       }
       return json.dumps(snap)
   def find_constraints(
       self,
       type: Optional[str] = None,
       predicate: Optional[Callable[[Constraint], bool]] = None,
   ) -> List[Constraint]:
       out: List[Constraint] = []
       for c in self.constraints:
           if type is not None and c.type != type:
               continue
           if predicate is not None and not predicate(c):
               continue
           out.append(c)
       return out
   def knows(self, type: str, **data_matches: Any) -> bool:
       """Return True if a constraint of given type exists that matches all the data keys."""
       for c in self.constraints:
           if c.type != type:
               continue
           if all(c.data.get(k) == v for k, v in data_matches.items()):
               return True
       return False
   # --- "given" / symbolic geometry helpers (no solver yet) ---
   def give_segment_length(self, segment: str, value: Any, note: Optional[str] = None) -> Constraint:
       """
       Declare / record the length of a segment.
       'value' can be numeric (float) or symbolic (str, e.g. 'a', 'x+2').
       No equations are solved here; this is just a fact for the algebraic layer.
       """
       c = Constraint(
           type="segment_length",
           data={"segment": segment, "value": value},
           provenance="given",
           note=note,
       )
       self.add_constraint(c)
       return c
   def give_angle_value(self, points: Tuple[str, str, str], degrees: Any, note: Optional[str] = None) -> Constraint:
       """
       Declare / record the measure of an angle ∠ABC in degrees, where points = (A,B,C).
       'degrees' can be numeric or symbolic.
       """
       A, B, C = points
       c = Constraint(
           type="angle_value",
           data={"points": [A, B, C], "degrees": degrees},
           provenance="given",
           note=note,
       )
       self.add_constraint(c)
       return c
   def give_equal_segments(self, s1: str, s2: str, note: Optional[str] = None) -> Constraint:
       """
       Declare that two segments have equal length (AB = CD).
       """
       c = Constraint(
           type="segment_equal",
           data={"segments": [s1, s2]},
           provenance="given",
           note=note,
       )
       self.add_constraint(c)
       return c
   def give_equal_angles(self, pts1: Tuple[str, str, str], pts2: Tuple[str, str, str], note: Optional[str] = None) -> Constraint:
       """
       Declare that two angles are equal: ∠A1B1C1 = ∠A2B2C2.
       """
       A1, B1, C1 = pts1
       A2, B2, C2 = pts2
       c = Constraint(
           type="angle_equal",
           data={"angles": [[A1, B1, C1], [A2, B2, C2]]},
           provenance="given",
           note=note,
       )
       self.add_constraint(c)
       return c
   def give_ratio_equal(
       self,
       seg_pair1: Tuple[str, str],
       seg_pair2: Tuple[str, str],
       note: Optional[str] = None,
   ) -> Constraint:
       """
       Declare that AB / CD = EF / GH (two segment ratios are equal).
       seg_pair1 = (AB, CD)
       seg_pair2 = (EF, GH)
       """
       (s1, s2) = seg_pair1
       (s3, s4) = seg_pair2
       c = Constraint(
           type="ratio_equal",
           data={"pairs": [[s1, s2], [s3, s4]]},
           provenance="given",
           note=note,
       )
       self.add_constraint(c)
       return c
   def load_facts(self, facts_list: List[Dict[str, Any]]) -> None:
       """
       Load a list of fact dictionaries (as in `AlphaHaydenMathFacts.MATH_FACTS`) into
       the engine's `facts` repository. Facts are stored keyed by their `name`.
       This does not alter the inference rules directly; it provides a single
       authoritative place for the rest of the system (UI, rules) to reference
       fact metadata.
       """
       for f in facts_list:
           name = f.get("name")
           if not name:
               continue
           # shallow copy to avoid accidental external mutation
           self.facts[name] = dict(f)
   def get_fact(self, name: str) -> Optional[Dict[str, Any]]:
       """Return the fact dict for `name` if loaded."""
       return self.facts.get(name)

# ---------------------------------------------------------------------
# Numeric helpers used by rules
# ---------------------------------------------------------------------
def _is_close(a: float, b: float, tol: float = 1e-9) -> bool:
   return abs(a - b) <= tol

def _angle_between(a: Point, b: Point, c: Point) -> Optional[float]:
   """
   Angle ABC (at b) in degrees.
   """
   if not (a.is_numeric() and b.is_numeric() and c.is_numeric()):
       return None
   ux, uy = a.x - b.x, a.y - b.y
   vx, vy = c.x - b.x, c.y - b.y
   dot = ux * vx + uy * vy
   na = math.hypot(ux, uy)
   nc = math.hypot(vx, vy)
   if na == 0 or nc == 0:
       return None
   cosv = max(-1.0, min(1.0, dot / (na * nc)))
   ang = math.degrees(math.acos(cosv))
   return ang

def _intersection_of_lines(p1: Point, p2: Point, p3: Point, p4: Point) -> Optional[Tuple[float, float]]:
   """
   Lines through p1-p2 and p3-p4. Return (x,y) or None if parallel.
   """
   if not (p1.is_numeric() and p2.is_numeric() and p3.is_numeric() and p4.is_numeric()):
       return None
   x1, y1 = p1.x, p1.y
   x2, y2 = p2.x, p2.y
   x3, y3 = p3.x, p3.y
   x4, y4 = p4.x, p4.y
   den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
   if abs(den) < 1e-12:
       return None
   px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / den
   py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / den
   return px, py

def _are_collinear(a: Point, b: Point, c: Point, tol: float = 1e-9) -> Optional[bool]:
   if not (a.is_numeric() and b.is_numeric() and c.is_numeric()):
       return None
   area2 = a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y)
   return abs(area2) <= tol

def _add_constraint_if_new(engine: GeometryEngine, constraint: Constraint) -> None:
   if not any(engine._same_constraint(constraint, ex) for ex in engine.constraints):
       engine.add_constraint(constraint)

# ---------------------------------------------------------------------
# Geometry rules
# ---------------------------------------------------------------------
def _rule_detect_midpoint(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   If a numeric point lies exactly halfway between endpoints of a segment,
   record it as that segment's midpoint.
   """
   for s in engine.segments.values():
       p1 = engine.find_point(s.p1)
       p2 = engine.find_point(s.p2)
       if p1 and p2 and p1.is_numeric() and p2.is_numeric():
           mx = (p1.x + p2.x) / 2.0
           my = (p1.y + p2.y) / 2.0
           for p in engine.points.values():
               if p.is_numeric() and abs(p.x - mx) < 1e-9 and abs(p.y - my) < 1e-9:
                   yield Constraint(type="midpoint", data={"point": p.label, "segment": s.label})

def _rule_measure_angles(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   For every triple of numeric points, measure ∠ABC and record it.
   """
   pts = list(engine.points.values())
   for a in pts:
       for b in pts:
           for c in pts:
               if a.label == b.label or b.label == c.label or a.label == c.label:
                   continue
               ang = _angle_between(a, b, c)
               if ang is not None:
                   yield Constraint(
                       type="angle",
                       data={"points": [a.label, b.label, c.label], "degrees": round(ang, 6)},
                   )

def _rule_vertical_angles(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   When two lines intersect, opposite angles are congruent (numeric check).
   """
   lines = list(engine.lines.values())
   for i in range(len(lines)):
       for j in range(i + 1, len(lines)):
           l1 = lines[i]
           l2 = lines[j]
           if not (l1.p1 and l1.p2 and l2.p1 and l2.p2):
               continue
           p1, p2 = engine.find_point(l1.p1), engine.find_point(l1.p2)
           p3, p4 = engine.find_point(l2.p1), engine.find_point(l2.p2)
           if not (p1 and p2 and p3 and p4):
               continue
           ipt = _intersection_of_lines(p1, p2, p3, p4)
           if ipt is None:
               continue
           ix, iy = ipt
           P = Point(label="__I__", x=ix, y=iy)
           ang1 = _angle_between(p1, P, p3)
           ang2 = _angle_between(p2, P, p4)
           ang3 = _angle_between(p1, P, p4)
           ang4 = _angle_between(p2, P, p3)
           if ang1 is not None and ang2 is not None and _is_close(ang1, ang2, 1e-6):
               yield Constraint(
                   type="vertical_angles",
                   data={
                       "angles": [[p1.label, l1.label, p3.label], [p2.label, l1.label, p4.label]],
                       "degrees": round(ang1, 6),
                   },
               )
           if ang3 is not None and ang4 is not None and _is_close(ang3, ang4, 1e-6):
               yield Constraint(
                   type="vertical_angles",
                   data={
                       "angles": [[p1.label, l1.label, p4.label], [p2.label, l1.label, p3.label]],
                       "degrees": round(ang3, 6),
                   },
               )

def _rule_linear_pairs(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   If A, B, C are collinear and D is any point, then ∠ABD and ∠DBC form a linear pair
   if their numeric measures sum to 180°.
   """
   pts = list(engine.points.values())
   for a in pts:
       for b in pts:
           for c in pts:
               if a.label == b.label or b.label == c.label or a.label == c.label:
                   continue
               col = _are_collinear(a, b, c)
               if col is not True:
                   continue
               for d in pts:
                   if d.label in (a.label, b.label, c.label):
                       continue
                   ang1 = _angle_between(a, b, d)
                   ang2 = _angle_between(d, b, c)
                   if ang1 is not None and ang2 is not None and _is_close(ang1 + ang2, 180.0, 1e-6):
                       yield Constraint(
                           type="linear_pair",
                           data={"points": [a.label, b.label, c.label, d.label], "sum": round(ang1 + ang2, 6)},
                       )


def _rule_parallel_and_angle_relations(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   Detect parallel lines from numeric direction vectors.
   """
   lines = list(engine.lines.values())
   for i in range(len(lines)):
       for j in range(i + 1, len(lines)):
           l1 = lines[i]
           l2 = lines[j]
           if not (l1.p1 and l1.p2 and l2.p1 and l2.p2):
               continue
           p1, p2 = engine.find_point(l1.p1), engine.find_point(l1.p2)
           p3, p4 = engine.find_point(l2.p1), engine.find_point(l2.p2)
           if not (p1 and p2 and p3 and p4 and p1.is_numeric() and p2.is_numeric() and p3.is_numeric() and p4.is_numeric()):
               continue
           d1x, d1y = p2.x - p1.x, p2.y - p1.y
           d2x, d2y = p4.x - p3.x, p4.y - p3.y
           if abs(d1x * d2y - d1y * d2x) < 1e-9:
               yield Constraint(type="parallel", data={"lines": [l1.label, l2.label]})

def _rule_perpendicular_detection(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   Detect perpendicular lines using dot product ≈ 0.
   """
   lines = list(engine.lines.values())
   for i in range(len(lines)):
       for j in range(i + 1, len(lines)):
           l1 = lines[i]
           l2 = lines[j]
           if not (l1.p1 and l1.p2 and l2.p1 and l2.p2):
               continue
           p1, p2 = engine.find_point(l1.p1), engine.find_point(l1.p2)
           p3, p4 = engine.find_point(l2.p1), engine.find_point(l2.p2)
           if not (p1 and p2 and p3 and p4 and p1.is_numeric() and p2.is_numeric() and p3.is_numeric() and p4.is_numeric()):
               continue
           d1x, d1y = p2.x - p1.x, p2.y - p1.y
           d2x, d2y = p4.x - p3.x, p4.y - p3.y
           if abs(d1x * d2x + d1y * d2y) < 1e-9:
               yield Constraint(type="perpendicular", data={"lines": [l1.label, l2.label]})

def _rule_angle_bisector_detection(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   If a point D satisfies ∠ABD = ∠DBC numerically, D lies on the angle bisector at B.
   """
   pts = list(engine.points.values())
   for a in pts:
       for b in pts:
           for c in pts:
               if a.label == b.label or b.label == c.label or a.label == c.label:
                   continue
               for d in pts:
                   if d.label in (a.label, b.label, c.label):
                       continue
                   ang1 = _angle_between(a, b, d)
                   ang2 = _angle_between(d, b, c)
                   if ang1 is not None and ang2 is not None and _is_close(ang1, ang2, 1e-6):
                       yield Constraint(
                           type="angle_bisector",
                           data={"vertex": b.label, "point_on_bisector": d.label, "sides": [a.label, c.label]},
                       )

def _rule_triangle_detection_and_classification(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   Detect triangles from triples of non-collinear points, classify by sides and angles,
   and compute their numeric angles.
   """
   pts = list(engine.points.values())
   for i in range(len(pts)):
       for j in range(i + 1, len(pts)):
           for k in range(j + 1, len(pts)):
               a, b, c = pts[i], pts[j], pts[k]
               col = _are_collinear(a, b, c)
               # In numeric mode, _are_collinear returns True/False; when points
               # are non-numeric it returns None. If the engine is operating in
               # symbolic/theoretical mode (engine.allow_symbolic == True), we
               # still want to register triangle constraints for triples of
               # distinct points even without numeric coordinates. Otherwise,
               # skip non-numeric triples.
               if col is True:
                   continue
               if col is None and not getattr(engine, "allow_symbolic", False):
                   continue
               label = f"t{a.label}{b.label}{c.label}"
               yield Constraint(type="triangle", data={"label": label, "vertices": [a.label, b.label, c.label]})
               if a.is_numeric() and b.is_numeric() and c.is_numeric():
                   ab = a.dist_to(b)
                   bc = b.dist_to(c)
                   ca = c.dist_to(a)
                   sides = [ab, bc, ca]
                   etype = "scalene"
                   if _is_close(ab, bc) and _is_close(bc, ca):
                       etype = "equilateral"
                   elif _is_close(ab, bc) or _is_close(bc, ca) or _is_close(ca, ab):
                       etype = "isosceles"
                   yield Constraint(
                       type="triangle_side_class",
                       data={"triangle": label, "type": etype, "sides": [round(s, 6) for s in sides]},
                   )
                   A = _angle_between(b, a, c)
                   B = _angle_between(a, b, c)
                   C = _angle_between(a, c, b)
                   if A is not None and B is not None and C is not None:
                       sum_angles = A + B + C
                       yield Constraint(
                           type="triangle_angles",
                           data={
                               "triangle": label,
                               "angles": [round(A, 6), round(B, 6), round(C, 6)],
                               "sum": round(sum_angles, 6),
                           },
                       )
                       if any(_is_close(x, 90.0, 1e-6) for x in (A, B, C)):
                           yield Constraint(type="triangle_angle_class", data={"triangle": label, "type": "right"})
                       elif all(x < 90.0 for x in (A, B, C)):
                           yield Constraint(type="triangle_angle_class", data={"triangle": label, "type": "acute"})
                       else:
                           yield Constraint(type="triangle_angle_class", data={"triangle": label, "type": "obtuse"})

def _rule_triangle_congruence_sss(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   Naive SSS congruence detection: if two triangles have numerically equal side sets.
   """
   triangles = [c for c in engine.constraints if c.type == "triangle"]
   tri_sides: Dict[str, List[float]] = {}
   for t in triangles:
       verts = t.data.get("vertices", [])
       if len(verts) != 3:
           continue
       A, B, C = (engine.find_point(v) for v in verts)
       if not (A and B and C and A.is_numeric() and B.is_numeric() and C.is_numeric()):
           continue
       ab = A.dist_to(B)
       bc = B.dist_to(C)
       ca = C.dist_to(A)
       tri_sides[t.data.get("label")] = sorted([ab, bc, ca])
   labels = list(tri_sides.keys())
   for i in range(len(labels)):
       for j in range(i + 1, len(labels)):
           l1 = labels[i]
           l2 = labels[j]
           s1 = tri_sides[l1]
           s2 = tri_sides[l2]
           if all(_is_close(x, y, 1e-6) for x, y in zip(s1, s2)):
               yield Constraint(type="congruent_SSS", data={"triangles": [l1, l2]})

def _rule_triangle_inequality(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   For each numeric triangle, check the triangle inequality.
   """
   for t in [c for c in engine.constraints if c.type == "triangle"]:
       verts = t.data.get("vertices", [])
       if len(verts) != 3:
           continue
       A, B, C = (engine.find_point(v) for v in verts)
       if not (A and B and C and A.is_numeric() and B.is_numeric() and C.is_numeric()):
           continue
       ab = A.dist_to(B)
       bc = B.dist_to(C)
       ca = C.dist_to(A)
       valid = (ab + bc > ca - 1e-9) and (bc + ca > ab - 1e-9) and (ca + ab > bc - 1e-9)
       yield Constraint(type="triangle_inequality", data={"triangle": t.data.get("label"), "valid": bool(valid)})

def _rule_triangle_centers_and_area(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   Compute centroid, incenter, circumcenter, orthocenter, and area for numeric triangles.
   """
   for t in [c for c in engine.constraints if c.type == "triangle"]:
       verts = t.data.get("vertices", [])
       if len(verts) != 3:
           continue
       A, B, C = (engine.find_point(v) for v in verts)
       if not (A and B and C and A.is_numeric() and B.is_numeric() and C.is_numeric()):
           continue
       # centroid
       gx = (A.x + B.x + C.x) / 3.0
       gy = (A.y + B.y + C.y) / 3.0
       yield Constraint(
           type="centroid",
           data={"triangle": t.data.get("label"), "point": [round(gx, 6), round(gy, 6)]},
       )
       # circumcenter via perpendicular bisectors
       midAB = ((A.x + B.x) / 2.0, (A.y + B.y) / 2.0)
       midBC = ((B.x + C.x) / 2.0, (B.y + C.y) / 2.0)
       ux1, uy1 = B.x - A.x, B.y - A.y
       ux2, uy2 = C.x - B.x, C.y - B.y
       p_mid1 = Point(label="_m1", x=midAB[0], y=midAB[1])
       p_mid1b = Point(label="_m1b", x=midAB[0] - uy1, y=midAB[1] + ux1)
       p_mid2 = Point(label="_m2", x=midBC[0], y=midBC[1])
       p_mid2b = Point(label="_m2b", x=midBC[0] - uy2, y=midBC[1] + ux2)
       circ = _intersection_of_lines(p_mid1, p_mid1b, p_mid2, p_mid2b)
       if circ is not None:
           cx, cy = circ
           yield Constraint(
               type="circumcenter",
               data={"triangle": t.data.get("label"), "point": [round(cx, 6), round(cy, 6)]},
           )
       # incenter using side-length weights
       ab = A.dist_to(B)
       bc = B.dist_to(C)
       ca = C.dist_to(A)
       per = ab + bc + ca
       if per != 0:
           ix = (ab * C.x + bc * A.x + ca * B.x) / per
           iy = (ab * C.y + bc * A.y + ca * B.y) / per
           yield Constraint(
               type="incenter",
               data={"triangle": t.data.get("label"), "point": [round(ix, 6), round(iy, 6)]},
           )
       # orthocenter via altitudes intersection
       pA1 = Point(label="_a1", x=A.x, y=A.y)
       pA2 = Point(label="_a2", x=A.x + (B.y - C.y), y=A.y - (B.x - C.x))
       pB1 = Point(label="_b1", x=B.x, y=B.y)
       pB2 = Point(label="_b2", x=B.x + (C.y - A.y), y=B.y - (C.x - A.x))
       orth = _intersection_of_lines(pA1, pA2, pB1, pB2)
       if orth is not None:
           ox, oy = orth
           yield Constraint(
               type="orthocenter",
               data={"triangle": t.data.get("label"), "point": [round(ox, 6), round(oy, 6)]},
           )
       # area via Heron's formula
       s = (ab + bc + ca) / 2.0
       area = math.sqrt(max(s * (s - ab) * (s - bc) * (s - ca), 0.0))
       yield Constraint(
           type="triangle_area",
           data={"triangle": t.data.get("label"), "area": round(area, 6)},
       )

def _rule_point_on_circle(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   If a point is at distance r from a circle's center, mark it as lying on that circle.
   """
   for circle in engine.circles.values():
       center = engine.find_point(circle.center) if circle.center else None
       if not (center and center.is_numeric() and circle.radius is not None):
           continue
       for p in engine.points.values():
           if not p.is_numeric():
               continue
           d = center.dist_to(p)
           if d is not None and _is_close(d, circle.radius, 1e-6):
               yield Constraint(type="on_circle", data={"point": p.label, "circle": circle.label})

def _rule_point_on_line(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   For each line defined by two numeric points, detect all numeric points collinear with them.
   """
   for l in engine.lines.values():
       if not (l.p1 and l.p2):
           continue
       p1 = engine.find_point(l.p1)
       p2 = engine.find_point(l.p2)
       if not (p1 and p2 and p1.is_numeric() and p2.is_numeric()):
           continue
       for p in engine.points.values():
           if p.label in (p1.label, p2.label) or not p.is_numeric():
               continue
           col = _are_collinear(p1, p2, p)
           if col is True:
               yield Constraint(type="on_line", data={"point": p.label, "line": l.label})

def _rule_parallel_transversal(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   For each pair of parallel lines and a third line that intersects both,
   add symbolic 'transversal' and 'parallel_angle_facts' constraints.
   This does not enumerate individual angle labels yet; it's a high-level fact:
   - Corresponding & alternate interior angles are congruent.
   - Co-interior angles are supplementary (sum 180°).
   """
   parallel_constraints = [c for c in engine.constraints if c.type == "parallel"]
   if not parallel_constraints:
       return []
   for cpar in parallel_constraints:
       lines = cpar.data.get("lines", [])
       if len(lines) != 2:
           continue
       l1_label, l2_label = lines
       l1 = engine.lines.get(l1_label)
       l2 = engine.lines.get(l2_label)
       if not (l1 and l2 and l1.p1 and l1.p2 and l2.p1 and l2.p2):
           continue
       p1a, p1b = engine.find_point(l1.p1), engine.find_point(l1.p2)
       p2a, p2b = engine.find_point(l2.p1), engine.find_point(l2.p2)
       if not (p1a and p1b and p2a and p2b and p1a.is_numeric() and p1b.is_numeric() and p2a.is_numeric() and p2b.is_numeric()):
           continue
       for t_label, t in engine.lines.items():
           if t_label in (l1_label, l2_label):
               continue
           if not (t.p1 and t.p2):
               continue
           tp1, tp2 = engine.find_point(t.p1), engine.find_point(t.p2)
           if not (tp1 and tp2 and tp1.is_numeric() and tp2.is_numeric()):
               continue
           ip1 = _intersection_of_lines(p1a, p1b, tp1, tp2)
           ip2 = _intersection_of_lines(p2a, p2b, tp1, tp2)
           if ip1 is None or ip2 is None:
               continue
           yield Constraint(
               type="transversal",
               data={"parallel_lines": [l1_label, l2_label], "transversal": t_label},
               note="line intersects both parallel lines",
           )
           yield Constraint(
               type="parallel_angle_facts",
               data={"parallel_lines": [l1_label, l2_label], "transversal": t_label, "sum_cointerior": 180.0},
               note="corresponding & alternate interior angles are congruent; co-interior angles are supplementary",
           )

def _rule_triangle_similarity_AA(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   If two triangles have the same three angle measures (within tolerance),
   mark them as similar by AA (really AAA numerically).
   """
   tri_to_angles: Dict[str, List[float]] = {}
   for c in engine.constraints:
       if c.type != "triangle_angles":
           continue
       tri = c.data.get("triangle")
       angs = c.data.get("angles", [])
       if tri and len(angs) == 3:
           tri_to_angles[tri] = angs
   labels = list(tri_to_angles.keys())
   for i in range(len(labels)):
       for j in range(i + 1, len(labels)):
           t1 = labels[i]
           t2 = labels[j]
           a1 = sorted(tri_to_angles[t1])
           a2 = sorted(tri_to_angles[t2])
           if len(a1) != 3 or len(a2) != 3:
               continue
           if all(_is_close(x, y, 1e-3) for x, y in zip(a1, a2)):
               yield Constraint(
                   type="similar_AA",
                   data={"triangles": [t1, t2], "angles": [a1, a2]},
                   note="all three angles numerically match (AA similarity)",
               )

def _rule_thales_theorem(engine: GeometryEngine) -> Iterable[Constraint]:
   """
   Thales' theorem (numeric version):
   If A and B are endpoints of a diameter of a circle (AB ≈ 2r) and C is any
   other point on the circle, then ∠ACB is a right angle.
   """
   # circle -> points known on that circle
   circle_points: Dict[str, List[str]] = {}
   for c in engine.constraints:
       if c.type == "on_circle":
           circ = c.data.get("circle")
           pt = c.data.get("point")
           if circ and pt:
               circle_points.setdefault(circ, []).append(pt)
   for circ_label, pts in circle_points.items():
       circle = engine.circles.get(circ_label)
       if not circle or circle.radius is None:
           continue
       r = circle.radius
       if r is None or len(pts) < 3:
           continue
       for i in range(len(pts)):
           for j in range(i + 1, len(pts)):
               A_label = pts[i]
               B_label = pts[j]
               A = engine.find_point(A_label)
               B = engine.find_point(B_label)
               if not (A and B and A.is_numeric() and B.is_numeric()):
                   continue
               AB = A.dist_to(B)
               if AB is None or not _is_close(AB, 2.0 * r, 1e-6):
                   continue  # not a diameter
               for k in range(len(pts)):
                   C_label = pts[k]
                   if C_label in (A_label, B_label):
                       continue
                   C = engine.find_point(C_label)
                   if not (C and C.is_numeric()):
                       continue
                   # We rely primarily on the theorem, not the numeric angle.
                   yield Constraint(
                       type="right_angle_thales",
                       data={"circle": circ_label, "diameter": [A_label, B_label], "angle_vertex": C_label},
                       note="∠ACB is a right angle by Thales' theorem",
                   )

# ---------------------------------------------------------------------
# Rule registration
# ---------------------------------------------------------------------
def _register_default_rules(engine: GeometryEngine) -> None:
   # original + extended numeric rules
   engine.register_rule("midpoint_rule", _rule_detect_midpoint, "Detect numeric midpoints on segments")
   engine.register_rule("measure_angles", _rule_measure_angles, "Measure numeric angles for triples of points")
   engine.register_rule("vertical_angles", _rule_vertical_angles, "Detect vertical congruent angles from intersecting lines")
   engine.register_rule("linear_pairs", _rule_linear_pairs, "Detect linear pair supplementary angles")
   engine.register_rule("parallel_relations", _rule_parallel_and_angle_relations, "Detect parallel lines")
   engine.register_rule("perpendicular_detection", _rule_perpendicular_detection, "Detect perpendicular lines")
   engine.register_rule("angle_bisector", _rule_angle_bisector_detection, "Detect angle bisectors by point equality")
   engine.register_rule("triangle_detection", _rule_triangle_detection_and_classification, "Detect triangles and classify them")
   engine.register_rule("triangle_inequality", _rule_triangle_inequality, "Check triangle inequality")
   engine.register_rule("triangle_congruence_sss", _rule_triangle_congruence_sss, "Naive SSS congruence detection")
   engine.register_rule("triangle_centers_area", _rule_triangle_centers_and_area, "Compute triangle centers and area where numeric")
   engine.register_rule("point_on_circle", _rule_point_on_circle, "Detect when points lie on a circle")
   engine.register_rule("point_on_line", _rule_point_on_line, "Detect when points lie on a line defined by two points")
   # new higher-level rules
   engine.register_rule("parallel_transversal", _rule_parallel_transversal, "Detect transversals of parallel lines; symbolic angle families")
   engine.register_rule("triangle_similarity_AA", _rule_triangle_similarity_AA, "Detect similar triangles via angle equality")
   engine.register_rule("thales_theorem", _rule_thales_theorem, "Right angle in a semicircle (Thales' theorem)")
   _register_quadrilateral_rules(engine)

def _register_quadrilateral_rules(engine: GeometryEngine) -> None:
    """Register all quadrilateral detection and classification rules"""
    engine.register_rule("detect_quadrilaterals", _rule_detect_quadrilaterals, "Detect quadrilaterals from 4 points")
    engine.register_rule("classify_parallelogram", _rule_classify_parallelogram, "Classify parallelograms")
    engine.register_rule("classify_rectangle", _rule_classify_rectangle, "Classify rectangles")
    engine.register_rule("classify_rhombus", _rule_classify_rhombus, "Classify rhombuses")
    engine.register_rule("classify_square", _rule_classify_square, "Classify squares")
    engine.register_rule("classify_trapezoid", _rule_classify_trapezoid, "Classify trapezoids")
    engine.register_rule("classify_kite", _rule_classify_kite, "Classify kites")

# ---------------------------------------------------------------------
# Small demo
# ---------------------------------------------------------------------
if __name__ == "__main__":
   # Small demo showcasing the scaffold usage.
   eng = GeometryEngine()
   A = eng.add_point("A", x=0.0, y=0.0)
   B = eng.add_point("B", x=2.0, y=0.0)
   M = eng.add_point("M", x=1.0, y=0.0)
   seg = eng.add_segment("sAB", p1_label=A.label, p2_label=B.label)
   _register_default_rules(eng)
   print("Before infer:", eng.summarize())
   eng.infer()
   print("After infer:", eng.summarize())
   print("Constraints:")
   for c in eng.constraints:
       print("-", c.type, c.data, "| prov:", c.provenance, "| note:", c.note)
   print("Engine JSON snapshot (truncated):")
   j = eng.to_json()
   print(j[:600])