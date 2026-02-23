"""
AlphaHaydenUI.py
Simple Tkinter UI for the `AlphaHayden` geometry engine.
Goals:
- Provide form-based input so users do not need to type math symbols like
 `^`, `**`, `{}` or `[]`.
- Offer buttons/menus to add points, segments, lines and circles.
- Run the engine's inference and present constraints in human-friendly text.
- Optionally (if SymPy + AlphaHaydenSymbolic are available) allow entering
 symbolic "givens" and run an algebraic solver to answer queries like:
   - segment_length(sAB)
   - prove_segment_equal(sAB,sCD)
   - prove_angle_equal(ABC,DEF)
   - prove_right_angle(ABC)
some example of givens are:
- segment_length: specify length of a segment (numeric or symbolic) (how it would be entered in the UI as a given is "sAB", "5" or "a")
- segment_equal: specify two segments are equal in length (sAB = sCD)
- angle_value: specify the value of an angle (numeric or symbolic) (how it would be entered in the UI as a given is "ABC", "60" or "x")
- lies on line / circle: specify that a point lies on a line or circle (point C lies on line lAB)(or in the ui as "C", "lAB")
an example of givens needed to prove that a triangle is 30-60-90 using these symbolic constraints:
- segment_length(sAB, 2)
- segment_length(sAC, x)
- segment_length(sBC, x * sqrt(3))
- angle_value(ABC, 60)
- prove_right_angle(ABC)
This UI now includes a "Purely theoretical mode":
- When enabled, point coordinates (X, Y) are ignored / disabled.
- All points are treated as unknown, and the symbolic solver fixes a frame
 (A = (0,0), B on x-axis) automatically if needed.

"""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
from typing import Dict, List, Optional, Tuple
import os
import sys
import importlib
import re
import json
import math
try:
   from AlphaHayden import GeometryEngine, Constraint, _register_default_rules, GeometryObject
except Exception:
   # If importing as a module fails (e.g., running file from different cwd),
   # attempt relative import fallback.
   from .AlphaHayden import GeometryEngine, Constraint, _register_default_rules  # type: ignore
# Optional symbolic layer (SymPy-based)
SYMBOLIC_AVAILABLE = False
SymbolicSolver = None  # type: ignore
try:
   # Make sure the folder containing this file is on sys.path
   here = os.path.dirname(os.path.abspath(__file__))
   if here not in sys.path:
       sys.path.insert(0, here)
   # Now import AlphaHaydenSymbolic.py sitting next to this file
   sym_mod = importlib.import_module("AlphaHaydenSymbolic")
   # Ensure the symbolic module actually has SymPy available (it may import but set sp=None)
   if getattr(sym_mod, 'sp', None) is None:
       raise ImportError("AlphaHaydenSymbolic imported but SymPy not available in that module")
   SymbolicSolver = getattr(sym_mod, "SymbolicSolver")
   print("Loaded AlphaHaydenSymbolic from:", sym_mod.__file__)
   SYMBOLIC_AVAILABLE = True
except Exception as e:
   print("Symbolic solver not available:", e)
   SYMBOLIC_AVAILABLE = False
try:
    lay_mod = importlib.import_module("AlphaHaydenLayout")
    LayoutEngine = getattr(lay_mod, "LayoutEngine")
    print("Loaded AlphaHaydenLayout from:", lay_mod.__file__)
except Exception:
    LayoutEngine = None
try:
    facts_mod = importlib.import_module("AlphaHaydenMathFacts")
    MATH_FACTS = getattr(facts_mod, "MATH_FACTS", [])
    print("Loaded AlphaHaydenMathFacts from:", facts_mod.__file__)
except Exception:
    MATH_FACTS = []

def prettify_constraint(c: Constraint) -> str:
   """Convert a Constraint into a human-friendly single-line string."""
   t = c.type
   d = c.data or {}
   note = f" ({c.note})" if getattr(c, "note", None) else ""
   # Special cases first
   if t == "midpoint":
       pt = d.get("point")
       seg = d.get("segment")
       if pt and seg:
           return f"{pt} is the midpoint of {seg}{note}"
   if t == "angle":
       pts = d.get("points", [])
       deg = d.get("degrees")
       if len(pts) == 3 and deg is not None:
           A, B, C = pts
           return f"∠{A}{B}{C} = {deg}°{note}"
   if t == "parallel":
       ls = d.get("lines", [])
       if len(ls) == 2:
           return f"{ls[0]} ∥ {ls[1]}{note}"
   if t == "perpendicular":
       ls = d.get("lines", [])
       if len(ls) == 2:
           return f"{ls[0]} ⟂ {ls[1]}{note}"
   if t == "on_line":
       pt = d.get("point")
       ln = d.get("line")
       if pt and ln:
           return f"{pt} lies on {ln}{note}"
   if t == "on_circle":
       pt = d.get("point")
       circ = d.get("circle")
       if pt and circ:
           return f"{pt} lies on circle {circ}{note}"
   if t == "triangle":
       label = d.get("label")
       verts = d.get("vertices", [])
       if label and len(verts) == 3:
           A, B, C = verts
           return f"Triangle {label} has vertices {A}, {B}, {C}{note}"
   if t == "triangle_side_class":
       tri = d.get("triangle")
       ttype = d.get("type")
       if tri and ttype:
           return f"Triangle {tri} is {ttype} by sides{note}"
   if t == "triangle_angle_class":
       tri = d.get("triangle")
       ttype = d.get("type")
       if tri and ttype:
           return f"Triangle {tri} is {ttype} by angles{note}"
   if t == "triangle_inequality":
       tri = d.get("triangle")
       valid = d.get("valid")
       if tri is not None and valid is not None:
           if valid:
               return f"Triangle {tri} satisfies the triangle inequality{note}"
           else:
               return f"Triangle {tri} violates the triangle inequality{note}"
   if t == "triangle_area":
       tri = d.get("triangle")
       area = d.get("area")
       if tri and area is not None:
           return f"Area of triangle {tri} is {area}{note}"
   if t == "centroid":
       tri = d.get("triangle")
       pt = d.get("point")
       if tri and pt:
           return f"Centroid of triangle {tri} is at {pt}{note}"
   if t == "circumcenter":
       tri = d.get("triangle")
       pt = d.get("point")
       if tri and pt:
           return f"Circumcenter of triangle {tri} is at {pt}{note}"
   if t == "incenter":
       tri = d.get("triangle")
       pt = d.get("point")
       if tri and pt:
           return f"Incenter of triangle {tri} is at {pt}{note}"
   if t == "orthocenter":
       tri = d.get("triangle")
       pt = d.get("point")
       if tri and pt:
           return f"Orthocenter of triangle {tri} is at {pt}{note}"
   if t == "similar_AA":
       tris = d.get("triangles", [])
       if len(tris) == 2:
           return f"Triangles {tris[0]} and {tris[1]} are similar by AA{note}"
   if t == "quadrilateral":
    label = d.get("label")
    verts = d.get("vertices", [])
    if label and len(verts) == 4:
        A, B, C, D = verts
        return f"Quadrilateral {label} has vertices {A}, {B}, {C}, {D}{note}"

   if t == "parallelogram":
    quad = d.get("quadrilateral")
    verts = d.get("vertices", [])
    if quad and len(verts) == 4:
        A, B, C, D = verts
        return f"Quadrilateral {quad} ({A}{B}{C}{D}) is a parallelogram{note}"

   if t == "rectangle":
    quad = d.get("quadrilateral")
    verts = d.get("vertices", [])
    if quad and len(verts) == 4:
        A, B, C, D = verts
        return f"Quadrilateral {quad} ({A}{B}{C}{D}) is a rectangle{note}"

   if t == "rhombus":
    quad = d.get("quadrilateral")
    verts = d.get("vertices", [])
    if quad and len(verts) == 4:
        A, B, C, D = verts
        return f"Quadrilateral {quad} ({A}{B}{C}{D}) is a rhombus{note}"

   if t == "square":
    quad = d.get("quadrilateral")
    verts = d.get("vertices", [])
    if quad and len(verts) == 4:
        A, B, C, D = verts
        return f"Quadrilateral {quad} ({A}{B}{C}{D}) is a square{note}"

   if t == "trapezoid":
    quad = d.get("quadrilateral")
    verts = d.get("vertices", [])
    parallel_sides = d.get("parallel_sides", [])
    if quad and len(verts) == 4:
        A, B, C, D = verts
        sides_info = f" (parallel sides: {', '.join(parallel_sides)})" if parallel_sides else ""
        return f"Quadrilateral {quad} ({A}{B}{C}{D}) is a trapezoid{sides_info}{note}"

   if t == "kite":
    quad = d.get("quadrilateral")
    verts = d.get("vertices", [])
    if quad and len(verts) == 4:
        A, B, C, D = verts
        return f"Quadrilateral {quad} ({A}{B}{C}{D}) is a kite{note}"
   if t == "right_angle_thales":
       circ = d.get("circle")
       diam = d.get("diameter", [])
       v = d.get("angle_vertex")
       if circ and len(diam) == 2 and v:
           A, B = diam
           return f"∠{A}{v}{B} is a right angle by Thales on circle {circ}{note}"
   if t == "transversal":
       pls = d.get("parallel_lines", [])
       tline = d.get("transversal")
       if len(pls) == 2 and tline:
           return f"{tline} is a transversal of parallel lines {pls[0]} and {pls[1]}{note}"
   if t == "parallel_angle_facts":
       pls = d.get("parallel_lines", [])
       tline = d.get("transversal")
       if len(pls) == 2 and tline:
           return (
               f"Angle facts for {pls[0]} ∥ {pls[1]} with transversal {tline}: "
               f"corresponding and alternate interior angles are congruent; "
               f"co-interior sum to 180°{note}"
           )
   # Symbolic/given constraint prettifiers
   if t == "segment_length":
       seg = d.get("segment")
       val = d.get("value")
       if seg and val is not None:
           return f"|{seg}| = {val}{note}"
   if t == "segment_equal":
       segs = d.get("segments", [])
       if len(segs) == 2:
           return f"Segments {segs[0]} and {segs[1]} are equal{note}"
   if t == "angle_value":
       pts = d.get("points", [])
       val = d.get("degrees")
       if len(pts) == 3 and val is not None:
           A, B, C = pts
           return f"∠{A}{B}{C} = {val}°{note}"
   if t == "angle_equal":
       angs = d.get("angles", [])
       if len(angs) == 2 and len(angs[0]) == 3 and len(angs[1]) == 3:
           A1, B1, C1 = angs[0]
           A2, B2, C2 = angs[1]
           return f"∠{A1}{B1}{C1} = ∠{A2}{B2}{C2}{note}"
   if t == "ratio_equal":
       pairs = d.get("pairs", [])
       if len(pairs) == 2 and len(pairs[0]) == 2 and len(pairs[1]) == 2:
           s1, s2 = pairs[0]
           s3, s4 = pairs[1]
           return f"|{s1}| / |{s2}| = |{s3}| / |{s4}|{note}"
   # Generic formatting
   pairs = []
   for k, v in d.items():
       pairs.append(f"{k} = {v}")
   if pairs:
       return f"{t}: " + ", ".join(pairs) + note
   return f"{t}{note}"

class AlphaHaydenApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AlphaHayden — Geometry Explorer")
        self.geometry("1024x700")
        # Main scrollable UI area (so the whole set of controls can scroll on small screens)
        self._ui_container = ttk.Frame(self)
        self._ui_container.pack(fill=tk.BOTH, expand=True)
        # Use a separate canvas for the UI (avoid colliding with diagram canvas named `self.canvas`)
        self.ui_canvas = tk.Canvas(self._ui_container, borderwidth=0, background=self.cget('bg'))
        self.ui_vscroll = ttk.Scrollbar(self._ui_container, orient=tk.VERTICAL, command=self.ui_canvas.yview)
        self.ui_hscroll = ttk.Scrollbar(self._ui_container, orient=tk.HORIZONTAL, command=self.ui_canvas.xview)
        self.ui_canvas.configure(yscrollcommand=self.ui_vscroll.set, xscrollcommand=self.ui_hscroll.set)
        self.ui_vscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.ui_hscroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.ui_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        # Content frame inside canvas where existing widgets will be created
        self.content_frame = ttk.Frame(self.ui_canvas)
        self.ui_canvas.create_window((0, 0), window=self.content_frame, anchor="nw")
        # update scrollregion when content size changes
        def _on_content_config(event):
            try:
                self.ui_canvas.configure(scrollregion=self.ui_canvas.bbox("all"))
            except Exception:
                pass
        self.content_frame.bind("<Configure>", _on_content_config)
        # Menu bar for file operations (ensures Save/Load are always visible)
        menubar = tk.Menu(self)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Save JSON...", command=lambda: getattr(self, '_on_save_json_file', lambda: None)())
        file_menu.add_command(label="Load JSON...", command=lambda: getattr(self, '_on_load_json_file', lambda: None)())
        file_menu.add_separator()
        file_menu.add_command(label="Load Example (30-60-90)", command=lambda: getattr(self, '_load_example_all_theorems', lambda: None)())
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)
        # View menu: fullscreen / maximize helpers for small screens
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Toggle Fullscreen (F11)", command=lambda: getattr(self, '_toggle_fullscreen', lambda: None)())
        view_menu.add_command(label="Maximize Window", command=lambda: getattr(self, '_maximize_window', lambda: None)())
        menubar.add_cascade(label="View", menu=view_menu)
        self.config(menu=menubar)
        self.engine = GeometryEngine()
        # Layout engine for numeric positioning / preview (optional)
        self.layout = LayoutEngine(self.engine) if LayoutEngine is not None else None
        self.symbolic_available = SYMBOLIC_AVAILABLE
        # Mode: purely theoretical (no numeric coords) or normal
        self.theoretical_mode = tk.BooleanVar(value=False)
        # Top frames: inputs and controls (built inside scrollable content)
        self._build_inputs()
        # Bottom frames: outputs
        self._build_outputs()
        # Register default rules
        try:
            _register_default_rules(self.engine)
        except Exception:
            pass
        # Load external math facts into engine (authoritative fact repository)
        try:
            if hasattr(self.engine, 'load_facts') and MATH_FACTS:
                self.engine.load_facts(MATH_FACTS)
                try:
                    self._refresh_facts_list()
                except Exception:
                    pass
        except Exception:
            pass
        # initialize layout engine from current engine state
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
        self._refresh_point_menus()
        self._refresh_summary()
        # If no points exist (fresh start), load the example to make UI features visible
        try:
            if len(self.engine.points) == 0:
                self._load_example_all_theorems()
                # Fit view so diagram is visible
                try:
                    self._fit_view()
                except Exception:
                    pass
        except Exception:
            pass
        # Bindings for fullscreen and escape
        try:
            self.bind('<F11>', lambda e: self._toggle_fullscreen())
            self.bind('<Escape>', lambda e: self._exit_fullscreen())
        except Exception:
            pass
    # ------------------------------------------------------------------
    # Input UI
    # ------------------------------------------------------------------
    def _build_inputs(self) -> None:
        parent = getattr(self, 'content_frame', self)
        frame = ttk.Frame(parent)
        frame.pack(side=tk.TOP, fill=tk.X, padx=6, pady=6)
        # UI Mode selector and simple graphing options
        mode_frame = ttk.Frame(frame)
        mode_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=6)
        ttk.Label(mode_frame, text="Mode").pack(anchor=tk.NW)
        self.mode_var = tk.StringVar(value="Advanced")
        ttk.OptionMenu(mode_frame, self.mode_var, "Advanced", "Easy", "Graphing", "Theoretical", "Proof").pack(anchor=tk.NW)
        # snap-to-grid option for graphing mode
        self.snap_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(mode_frame, text="Snap to grid (graphing)", variable=self.snap_var).pack(anchor=tk.NW, pady=(6,0))
        # ensure mode changes are handled
        try:
            self.mode_var.trace_add("write", lambda *a: self._on_mode_change())
        except Exception:
            try:
                self.mode_var.trace("w", lambda *a: self._on_mode_change())
            except Exception:
                pass
        # Points input
        point_box = ttk.LabelFrame(frame, text="Points (label, x, y)")
        point_box.pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Label(point_box, text="Label").grid(row=0, column=0, sticky=tk.W)
        ttk.Label(point_box, text="X").grid(row=0, column=1, sticky=tk.W)
        ttk.Label(point_box, text="Y").grid(row=0, column=2, sticky=tk.W)
        self.point_label_var = tk.StringVar()
        self.point_x_var = tk.StringVar()
        self.point_y_var = tk.StringVar()
        ttk.Entry(point_box, width=6, textvariable=self.point_label_var).grid(row=1, column=0)
        # store entries so we can enable/disable in theoretical mode
        self.point_x_entry = ttk.Entry(point_box, width=8, textvariable=self.point_x_var)
        self.point_y_entry = ttk.Entry(point_box, width=8, textvariable=self.point_y_var)
        self.point_x_entry.grid(row=1, column=1)
        self.point_y_entry.grid(row=1, column=2)
        ttk.Button(point_box, text="Add Point", command=self._on_add_point).grid(
            row=2, column=0, columnspan=3, pady=4
        )
        # theoretical mode toggle
        self.theoretical_check = ttk.Checkbutton(
            point_box,
            text="Purely theoretical (no numeric coordinates)",
            variable=self.theoretical_mode,
            command=self._on_mode_toggle,
        )
        self.theoretical_check.grid(row=3, column=0, columnspan=3, sticky=tk.W, pady=(2, 0))
        # Point type: Free or Midpoint of a segment
        ttk.Label(point_box, text="Type").grid(row=4, column=0, sticky=tk.W)
        self.point_type_var = tk.StringVar(value="Free")
        ttk.OptionMenu(point_box, self.point_type_var, "Free", "Free", "Midpoint").grid(row=4, column=1, columnspan=2, sticky=tk.W)
        # segment menu used when creating a midpoint via the Add Point control
        ttk.Label(point_box, text="Segment (for midpoint)").grid(row=5, column=0, sticky=tk.W)
        self.segment_choice = tk.StringVar()
        self.segment_menu = ttk.OptionMenu(point_box, self.segment_choice, "")
        self.segment_menu.grid(row=5, column=1, columnspan=2)
        # watch for point type changes to enable/disable coordinate inputs
        try:
            self.point_type_var.trace_add("write", lambda *a: self._on_point_type_change())
        except Exception:
            # Python <3.6 fallback
            self.point_type_var.trace("w", lambda *a: self._on_point_type_change())
        # Lines / Segments
        geom_box = ttk.LabelFrame(frame, text="Segments & Lines")
        geom_box.pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Label(geom_box, text="Point 1").grid(row=0, column=0)
        ttk.Label(geom_box, text="Point 2").grid(row=0, column=1)
        self.p1_choice = tk.StringVar()
        self.p2_choice = tk.StringVar()
        self.p1_menu = ttk.OptionMenu(geom_box, self.p1_choice, "")
        self.p2_menu = ttk.OptionMenu(geom_box, self.p2_choice, "")
        self.p1_menu.grid(row=1, column=0)
        self.p2_menu.grid(row=1, column=1)
        ttk.Button(geom_box, text="Add Segment", command=self._on_add_segment).grid(row=2, column=0, pady=4)
        ttk.Button(geom_box, text="Add Line", command=self._on_add_line).grid(row=2, column=1, pady=4)
        # (Construct Point area removed — midpoint creation is handled in the Points box)
        # Circle
        circle_box = ttk.LabelFrame(frame, text="Circle")
        circle_box.pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Label(circle_box, text="Center").grid(row=0, column=0)
        ttk.Label(circle_box, text="Radius").grid(row=0, column=1)
        self.center_choice = tk.StringVar()
        self.center_menu = ttk.OptionMenu(circle_box, self.center_choice, "")
        self.center_menu.grid(row=1, column=0)
        self.radius_var = tk.StringVar()
        self.radius_entry = ttk.Entry(circle_box, width=8, textvariable=self.radius_var)
        self.radius_entry.grid(row=1, column=1)
        ttk.Button(circle_box, text="Add Circle", command=self._on_add_circle).grid(
            row=2, column=0, columnspan=2, pady=4
        )
        # Quadrilateral
        quad_box = ttk.LabelFrame(frame, text="Quadrilateral")
        quad_box.pack(side=tk.LEFT, fill=tk.Y, padx=6)

        ttk.Label(quad_box, text="Vertex 1").grid(row=0, column=0, sticky=tk.W)
        ttk.Label(quad_box, text="Vertex 2").grid(row=0, column=1, sticky=tk.W)
        ttk.Label(quad_box, text="Vertex 3").grid(row=1, column=0, sticky=tk.W)
        ttk.Label(quad_box, text="Vertex 4").grid(row=1, column=1, sticky=tk.W)

        self.quad_v1_choice = tk.StringVar()
        self.quad_v2_choice = tk.StringVar()
        self.quad_v3_choice = tk.StringVar()
        self.quad_v4_choice = tk.StringVar()

        self.quad_v1_menu = ttk.OptionMenu(quad_box, self.quad_v1_choice, "")
        self.quad_v2_menu = ttk.OptionMenu(quad_box, self.quad_v2_choice, "")
        self.quad_v3_menu = ttk.OptionMenu(quad_box, self.quad_v3_choice, "")
        self.quad_v4_menu = ttk.OptionMenu(quad_box, self.quad_v4_choice, "")

        self.quad_v1_menu.grid(row=2, column=0, padx=2, pady=2)
        self.quad_v2_menu.grid(row=2, column=1, padx=2, pady=2)
        self.quad_v3_menu.grid(row=3, column=0, padx=2, pady=2)
        self.quad_v4_menu.grid(row=3, column=1, padx=2, pady=2)

        ttk.Button(quad_box, text="Add Quadrilateral", command=self._on_add_quadrilateral).grid(
            row=4, column=0, columnspan=2, pady=4
        )

        # Regular polygon helper
        reg_box = ttk.LabelFrame(frame, text="Regular Polygon")
        reg_box.pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Label(reg_box, text="Center").grid(row=0, column=0)
        ttk.Label(reg_box, text="Radius").grid(row=0, column=1)
        ttk.Label(reg_box, text="# sides").grid(row=0, column=2)
        self.reg_center_choice = self.center_choice  # reuse center choice variable
        self.reg_radius_var = tk.StringVar()
        self.reg_sides_var = tk.StringVar(value="3")
        self.reg_center_menu = ttk.OptionMenu(reg_box, self.center_choice, "")
        self.reg_center_menu.grid(row=1, column=0)
        self.reg_radius_entry = ttk.Entry(reg_box, width=6, textvariable=self.reg_radius_var)
        self.reg_radius_entry.grid(row=1, column=1)
        self.reg_sides_entry = ttk.Entry(reg_box, width=4, textvariable=self.reg_sides_var)
        self.reg_sides_entry.grid(row=1, column=2)
        ttk.Label(reg_box, text="Base label").grid(row=2, column=0)
        self.reg_base_var = tk.StringVar(value="R")
        ttk.Entry(reg_box, width=6, textvariable=self.reg_base_var).grid(row=2, column=1)
        ttk.Button(reg_box, text="Add Regular Polygon", command=self._on_add_regular_polygon).grid(row=3, column=0, columnspan=3, pady=4)

        # Symbolic givens (these don't require SymPy directly; just create constraints)
        givens_box = ttk.LabelFrame(frame, text="Givens (symbolic / geometric)")
        givens_box.pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Label(givens_box, text="Type").grid(row=0, column=0, sticky=tk.W)
        self.given_type = tk.StringVar(value="Segment length")
        ttk.OptionMenu(
            givens_box,
            self.given_type,
            "Segment length",
            "Segment length",
            "Equal segments",
            "Angle value",
            "Equal angles",
            "Ratio equal",
            "Point lies on line",
            "Point lies on circle",
            "Declare triangle",
        ).grid(row=0, column=1, columnspan=2, sticky=tk.W)
        ttk.Label(givens_box, text="Field 1").grid(row=1, column=0, sticky=tk.W)
        ttk.Label(givens_box, text="Field 2").grid(row=1, column=1, sticky=tk.W)
        ttk.Label(givens_box, text="Field 3/4").grid(row=1, column=2, sticky=tk.W)
        self.given_f1 = tk.StringVar()
        self.given_f2 = tk.StringVar()
        self.given_f3 = tk.StringVar()
        ttk.Entry(givens_box, width=10, textvariable=self.given_f1).grid(row=2, column=0)
        ttk.Entry(givens_box, width=10, textvariable=self.given_f2).grid(row=2, column=1)
        ttk.Entry(givens_box, width=12, textvariable=self.given_f3).grid(row=2, column=2)
        ttk.Button(givens_box, text="Add Given", command=self._on_add_given).grid(
            row=3, column=0, columnspan=3, pady=4
        )
        # Controls: run inference, snapshot, clear
        ctl_box = ttk.Frame(frame)
        ctl_box.pack(side=tk.RIGHT, fill=tk.Y, padx=6)
        ttk.Button(ctl_box, text="Run Inference", command=self._on_infer).pack(padx=4, pady=2)
        ttk.Button(ctl_box, text="Show JSON Snapshot", command=self._on_show_json).pack(padx=4, pady=2)
        ttk.Button(ctl_box, text="Materialize Layout", command=self._on_materialize_layout).pack(padx=4, pady=2)
        ttk.Button(ctl_box, text="Help / Usage", command=self._on_show_help).pack(padx=4, pady=2)
        ttk.Button(ctl_box, text="Clear Engine", command=self._on_clear).pack(padx=4, pady=2)
    # ------------------------------------------------------------------
    # Output UI
    # ------------------------------------------------------------------
    def _build_outputs(self) -> None:
        parent = getattr(self, 'content_frame', self)
        out_frame = ttk.Frame(parent)
        out_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.left_frame = ttk.Frame(out_frame)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ttk.Label(self.left_frame, text="Engine Summary").pack(anchor=tk.W)
        self.summary_label = ttk.Label(self.left_frame, text="(empty)")
        self.summary_label.pack(anchor=tk.W)
        ttk.Label(self.left_frame, text="Constraints (human-friendly)").pack(anchor=tk.W, pady=(6, 0))
        self.constraints_box = scrolledtext.ScrolledText(self.left_frame, height=12, wrap=tk.WORD)
        self.constraints_box.pack(fill=tk.BOTH, expand=True)
        # Algebraic / symbolic section (optional)
        if self.symbolic_available:
            title = "Algebraic Queries (SymbolicSolver enabled)"
        else:
            title = "Algebraic Queries (symbolic solver not available)"
        ttk.Label(self.left_frame, text=title).pack(anchor=tk.W, pady=(6, 0))
        query_frame = ttk.Frame(self.left_frame)
        query_frame.pack(fill=tk.X, pady=2)
        ttk.Label(query_frame, text="Query:").pack(side=tk.LEFT)
        self.algebra_query_var = tk.StringVar()
        self.algebra_entry = ttk.Entry(query_frame, textvariable=self.algebra_query_var, width=40)
        self.algebra_entry.pack(side=tk.LEFT, padx=4)
        self.algebra_run_btn = ttk.Button(query_frame, text="Run", command=self._on_algebra_query)
        self.algebra_run_btn.pack(side=tk.LEFT, padx=4)
        hint = (
            "Examples: segment_length(sAB), prove_segment_equal(sAB,sCD), "
            "prove_angle_equal(ABC,DEF), prove_right_angle(ABC)"
        )
        if not self.symbolic_available:
            hint = (
                "Symbolic solver not available (SymPy / AlphaHaydenSymbolic missing).\n"
                "Geometry UI still works; algebraic queries are disabled."
            )
        ttk.Label(self.left_frame, text=hint, wraplength=400).pack(anchor=tk.W, pady=(0, 4))
        self.algebra_box = scrolledtext.ScrolledText(self.left_frame, height=10, wrap=tk.WORD)
        self.algebra_box.pack(fill=tk.BOTH, expand=True)
        # If symbolic is not available, disable entry + button and show info
        if not self.symbolic_available:
            self.algebra_entry.configure(state=tk.DISABLED)
            self.algebra_run_btn.configure(state=tk.DISABLED)
            self.algebra_box.configure(state=tk.NORMAL)
            self.algebra_box.insert(
                tk.END,
                "Symbolic solver is not available.\n\n"
                "To enable it, install:\n"
                "- SymPy (pip install sympy)\n"
                "- AlphaHaydenSymbolic.py in the same folder as this UI.\n",
            )
            self.algebra_box.configure(state=tk.DISABLED)
        self.right_frame = ttk.Frame(out_frame)
        self.right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ttk.Label(self.right_frame, text="Objects (points, segments, lines, circles)").pack(anchor=tk.W)
        self.objects_box = scrolledtext.ScrolledText(self.right_frame, height=20, wrap=tk.WORD)
        self.objects_box.pack(fill=tk.BOTH, expand=True)
        # Facts browser: search + list + description + apply
        self.facts_frame = ttk.LabelFrame(self.right_frame, text="Facts Browser")
        self.facts_frame.pack(fill=tk.BOTH, expand=False, pady=(6,4))
        ttk.Label(self.facts_frame, text="Search facts:").grid(row=0, column=0, sticky=tk.W)
        self.fact_search_var = tk.StringVar()
        self.fact_search_entry = ttk.Entry(self.facts_frame, textvariable=self.fact_search_var, width=28)
        self.fact_search_entry.grid(row=0, column=1, sticky=tk.W, padx=(4,2))
        ttk.Button(self.facts_frame, text="Filter", command=lambda: self._on_fact_search()).grid(row=0, column=2, sticky=tk.W)
        # list of facts
        self.fact_listbox = tk.Listbox(self.facts_frame, height=6, exportselection=False)
        self.fact_listbox.grid(row=1, column=0, columnspan=3, sticky=tk.W+tk.E, pady=(4,2))
        # allow facts_frame to expand horizontally
        try:
            self.facts_frame.grid_columnconfigure(0, weight=1)
            self.facts_frame.grid_columnconfigure(1, weight=1)
            self.facts_frame.grid_columnconfigure(2, weight=1)
        except Exception:
            pass
        self.fact_list_scroll = ttk.Scrollbar(self.facts_frame, orient=tk.VERTICAL, command=self.fact_listbox.yview)
        self.fact_list_scroll.grid(row=1, column=3, sticky=tk.N+tk.S)
        self.fact_listbox.config(yscrollcommand=self.fact_list_scroll.set)
        # description and apply
        ttk.Label(self.facts_frame, text="Description:").grid(row=2, column=0, sticky=tk.W, pady=(4,0))
        self.fact_desc_text = scrolledtext.ScrolledText(self.facts_frame, height=4, wrap=tk.WORD)
        self.fact_desc_text.grid(row=3, column=0, columnspan=3, sticky=tk.W+tk.E, pady=(2,4))
        self.fact_apply_btn = ttk.Button(self.facts_frame, text="Apply Fact (add as given)", command=lambda: self._on_apply_fact())
        self.fact_apply_btn.grid(row=4, column=0, columnspan=3, sticky=tk.W)
        try:
            self.fact_listbox.bind('<<ListboxSelect>>', lambda e: self._on_fact_select())
        except Exception:
            pass
        # Proof panel (hidden by default; shown in Proof mode)
        self.proof_frame = ttk.LabelFrame(self.right_frame, text="Proof Steps")
        self.proof_text = scrolledtext.ScrolledText(self.proof_frame, height=8, wrap=tk.WORD)
        self.proof_text.pack(fill=tk.BOTH, expand=True)
        pf_btns = ttk.Frame(self.proof_frame)
        pf_btns.pack(fill=tk.X)
        # Proof controls: goal input + find-minimal-proof button
        goal_frame = ttk.Frame(pf_btns)
        goal_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(goal_frame, text="Goal:").pack(side=tk.LEFT)
        self.proof_goal_var = tk.StringVar()
        self.proof_goal_entry = ttk.Entry(goal_frame, textvariable=self.proof_goal_var, width=36)
        self.proof_goal_entry.pack(side=tk.LEFT, padx=(4, 6))
        # Small hint about goal formats
        ttk.Label(goal_frame, text="Formats: 'ABC' for ∠ABC, 'sAB sCD' for equal segments, 'sAB' for length.", foreground="#333333").pack(side=tk.LEFT, padx=(8,0))
        self.proof_goal_type = tk.StringVar(value="prove_segment_equal")
        ttk.OptionMenu(
            goal_frame,
            self.proof_goal_type,
            "prove_segment_equal",
            "prove_segment_equal",
            "prove_angle_equal",
            "prove_right_angle",
            "segment_length",
            "triangle_area",
            "triangle_type",
            "circumcenter",
            "incenter",
            "centroid",
            "right_angle_thales",
            "perpendicular_lines",
            "similar_AA",
        ).pack(side=tk.LEFT)
        # Max rounds control for deep proving
        ttk.Label(pf_btns, text="Max rounds:").pack(side=tk.LEFT, padx=(8,2))
        self.proof_max_rounds_var = tk.StringVar(value="8")
        ttk.Entry(pf_btns, width=4, textvariable=self.proof_max_rounds_var).pack(side=tk.LEFT)
        self._proof_find_btn = ttk.Button(pf_btns, text="Find Proof", command=self._find_proof_for_goal)
        self._proof_find_btn.pack(side=tk.LEFT, padx=4, pady=4)
        self._proof_step_btn = ttk.Button(pf_btns, text="Next Step", command=self._run_proof_step)
        self._proof_reset_btn = ttk.Button(pf_btns, text="Reset Proof", command=self._reset_proof)
        self._proof_step_btn.pack(side=tk.LEFT, padx=4, pady=4)
        self._proof_reset_btn.pack(side=tk.LEFT, padx=4, pady=4)
        try:
            self.proof_frame.pack_forget()
        except Exception:
            pass
        # Query widget: ask about a point/shape and get all known/implied info
        query_frame2 = ttk.Frame(self.right_frame)
        query_frame2.pack(fill=tk.X, pady=(6, 4))
        ttk.Label(query_frame2, text="Type:").pack(side=tk.LEFT)
        self.query_type_var = tk.StringVar(value="Point")
        ttk.OptionMenu(query_frame2, self.query_type_var, "Point", "Point", "Segment", "Line", "Circle", "Polygon", "Quadrilateral", "Triangle").pack(side=tk.LEFT)
        ttk.Label(query_frame2, text="Name:").pack(side=tk.LEFT, padx=(8, 0))
        self.query_var = tk.StringVar()
        self.query_entry = ttk.Entry(query_frame2, textvariable=self.query_var, width=16)
        self.query_entry.pack(side=tk.LEFT, padx=4)
        ttk.Button(query_frame2, text="Query", command=self._on_query_object).pack(side=tk.LEFT, padx=4)
        self.query_box = scrolledtext.ScrolledText(self.right_frame, height=6, wrap=tk.WORD)
        self.query_box.pack(fill=tk.BOTH, expand=True)
        ttk.Label(self.right_frame, text="Diagram").pack(anchor=tk.W, pady=(6, 0))
        self.canvas_frame = ttk.Frame(self.right_frame)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(self.canvas_frame, background="white", height=360)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        # View transform state for pan/zoom
        self.view_scale: Optional[float] = 1.0
        self.view_x_off: float = -10.0
        self.view_y_off: float = -10.0
        self._pan_last: Optional[Tuple[int, int]] = None
        # Drag state for theoretical-point snapping
        self._point_screen_positions: Dict[str, Tuple[float, float]] = {}
        self._dragging_point: Optional[str] = None
        self._drag_original_pos: Optional[Tuple[Optional[float], Optional[float]]] = None
        self._drag_candidate_world: Optional[Tuple[float, float]] = None
        self._drag_valid: bool = False
        # Virtual positions for points with unknown numeric coordinates
        self._virtual_positions: Dict[str, Tuple[float, float]] = {}
        # Preview positions produced by layout enumeration/preview (label -> (x,y))
        self._preview_positions: Dict[str, Tuple[float, float]] = {}
        # Materialize choices cache
        self._mat_choices: List[Tuple[float, Dict[str, Tuple[float,float]]]] = []
        # Bind canvas events for pan/zoom
        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        # simple controls for fit/clear
        ctl_can = ttk.Frame(self.right_frame)
        ctl_can.pack(fill=tk.X)
        ttk.Button(ctl_can, text="Fit to View", command=self._fit_view).pack(side=tk.LEFT, padx=4, pady=4)
        ttk.Button(ctl_can, text="Clear View", command=self._clear_canvas).pack(side=tk.LEFT, padx=4, pady=4)
        ttk.Button(ctl_can, text="Auto Arrange", command=self._on_auto_arrange).pack(side=tk.LEFT, padx=4)
        ttk.Button(ctl_can, text="Save JSON...", command=self._on_save_json_file).pack(side=tk.LEFT, padx=4)
        ttk.Button(ctl_can, text="Load JSON...", command=self._on_load_json_file).pack(side=tk.LEFT, padx=4)
        ttk.Button(ctl_can, text="Load Example (All Theorems)", command=self._load_example_all_theorems).pack(side=tk.LEFT, padx=8)
        # Materialize controls: button + dropdown to choose candidate positions
        self._mat_btn = ttk.Button(ctl_can, text="Materialize", command=self._on_materialize_panel_click)
        self._mat_btn.pack(side=tk.LEFT, padx=8)
        ttk.Label(ctl_can, text="Options:").pack(side=tk.LEFT, padx=(4,2))
        # Visible list of materialization options (always shown)
        self._mat_list_frame = ttk.Frame(ctl_can)
        self._mat_list_frame.pack(side=tk.LEFT, padx=(4,2))
        self._mat_listbox = tk.Listbox(self._mat_list_frame, height=4, width=48, exportselection=False)
        self._mat_listbox.pack(side=tk.LEFT, fill=tk.Y)
        self._mat_list_scroll = ttk.Scrollbar(self._mat_list_frame, orient=tk.VERTICAL, command=self._mat_listbox.yview)
        self._mat_list_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._mat_listbox.config(yscrollcommand=self._mat_list_scroll.set)
        self._mat_commit = ttk.Button(ctl_can, text="Commit", command=self._on_materialize_panel_commit)
        self._mat_commit.pack(side=tk.LEFT, padx=4)
        # initialize empty listbox
        try:
            self._mat_listbox.delete(0, tk.END)
        except Exception:
            pass
        ttk.Button(ctl_can, text="Edit JSON", command=self._on_edit_json).pack(side=tk.RIGHT, padx=4)
        # Ensure listbox selection previews when changed and enumerates on click
        try:
            self._mat_listbox.bind('<<ListboxSelect>>', lambda e: self._on_materialize_combo_select())
            # Bind mouse click to force an update of options before user inspects the list
            self._mat_listbox.bind('<Button-1>', lambda e: self._update_materialize_options())
        except Exception:
            pass
    # ------------------------------------------------------------------
    # Mode switching
    # ------------------------------------------------------------------
    def _on_mode_toggle(self) -> None:
        """Enable/disable numeric coordinate inputs when theoretical mode changes."""
        if self.theoretical_mode.get():
            # turn OFF numeric entry for points
            self.point_x_entry.configure(state=tk.DISABLED)
            self.point_y_entry.configure(state=tk.DISABLED)
            self.point_x_var.set("")
            self.point_y_var.set("")
        else:
            # allow numeric coords again
            self.point_x_entry.configure(state=tk.NORMAL)
            self.point_y_entry.configure(state=tk.NORMAL)
        # Tell the engine whether to operate in symbolic/theoretical mode.
        try:
            self.engine.allow_symbolic = bool(self.theoretical_mode.get())
        except Exception:
            pass
        # Ensure point type state remains consistent when toggling modes
        try:
            self._on_point_type_change()
        except Exception:
            pass
        self._refresh_summary()

    def _on_mode_change(self) -> None:
        """Switch UI to one of the predefined modes: Easy, Graphing, Theoretical, Proof, Advanced."""
        mode = (self.mode_var.get() or "").strip()
        # Reset some visibility defaults before applying mode-specific layout
        try:
            # ensure main panes exist and are visible by default
            try:
                self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            except Exception:
                pass
            try:
                self.right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            except Exception:
                pass
        except Exception:
            pass
        # Graphing mode: enable grid overlay
        try:
            if mode == "Graphing":
                # ensure numeric coordinates allowed
                self.theoretical_mode.set(False)
                # prefer a larger canvas and hide proof/algebra for clarity
                try:
                    self.proof_frame.pack_forget()
                except Exception:
                    pass
                try:
                    self.algebra_entry.pack_forget()
                    self.algebra_run_btn.pack_forget()
                    self.algebra_box.pack_forget()
                except Exception:
                    pass
                # show facts and canvas prominently
                try:
                    self.facts_frame.pack(fill=tk.BOTH, expand=False, pady=(6,4))
                except Exception:
                    pass
            elif mode == "Easy":
                # hide advanced panels to reduce clutter
                try:
                    self.facts_frame.pack_forget()
                except Exception:
                    pass
                try:
                    self.algebra_entry.pack_forget()
                except Exception:
                    pass
                try:
                    self.algebra_run_btn.pack_forget()
                except Exception:
                    pass
                try:
                    self.algebra_box.pack_forget()
                except Exception:
                    pass
            elif mode == "Theoretical":
                # enable purely theoretical behavior
                self.theoretical_mode.set(True)
                # Show facts and proof (compact)
                try:
                    self.facts_frame.pack(fill=tk.BOTH, expand=False, pady=(6,4))
                except Exception:
                    pass
                try:
                    self.proof_frame.pack_forget()
                except Exception:
                    pass
            elif mode == "Proof":
                # show proof panel and prepare history; bring it to the top of the
                # right pane so users don't need to scroll to find it.
                try:
                    # ensure proof frame exists
                    self.proof_frame.pack_forget()
                    # pack proof_frame before the query box so it appears near the top
                    try:
                        self.proof_frame.pack(fill=tk.BOTH, expand=False, pady=(6,4), before=self.query_box)
                    except Exception:
                        # fallback to normal pack if ordering not supported
                        self.proof_frame.pack(fill=tk.BOTH, expand=False, pady=(6,4))
                    # focus the goal entry for quick input
                    try:
                        self.proof_goal_entry.focus_set()
                    except Exception:
                        pass
                    # bring scrollable canvas to top so proof pane is visible
                    try:
                        self.ui_canvas.yview_moveto(0.0)
                    except Exception:
                        pass
                except Exception:
                    pass
                # initialize proof history view
                self._proof_history = []
                self.proof_text.configure(state=tk.NORMAL)
                self.proof_text.delete(1.0, tk.END)
                self.proof_text.insert(tk.END, "Proof mode active. Use 'Find Proof' to search for a minimal proof, or 'Next Step' to step inference.\n")
                self.proof_text.configure(state=tk.DISABLED)
            else:
                # Advanced/default: ensure everything visible
                try:
                    self.facts_frame.pack(fill=tk.BOTH, expand=False, pady=(6,4))
                except Exception:
                    pass
                try:
                    # if we previously hid algebra widgets, repack them
                    self.algebra_entry.pack(side=tk.LEFT, padx=4)
                    self.algebra_run_btn.pack(side=tk.LEFT, padx=4)
                    self.algebra_box.pack(fill=tk.BOTH, expand=True)
                except Exception:
                    pass
                try:
                    self.proof_frame.pack_forget()
                except Exception:
                    pass
        except Exception:
            pass

    def _run_proof_step(self) -> None:
        """Run one inference round and append newly-derived constraints to the proof pane."""
        try:
            before = len(self.engine.constraints)
            self.engine.infer(max_rounds=1)
            after = len(self.engine.constraints)
            new_cons = self.engine.constraints[before:after]
            if not new_cons:
                self.proof_text.configure(state=tk.NORMAL)
                self.proof_text.insert(tk.END, "No new steps derived in this round.\n")
                self.proof_text.configure(state=tk.DISABLED)
                return
            self.proof_text.configure(state=tk.NORMAL)
            for c in new_cons:
                self.proof_text.insert(tk.END, f"- {prettify_constraint(c)}\n")
            self.proof_text.configure(state=tk.DISABLED)
            self._refresh_constraints_view()
            self._refresh_objects_view()
            self._refresh_summary()
        except Exception as e:
            messagebox.showerror("Proof step error", str(e))

    def _find_proof_for_goal(self) -> None:
        """Goal-directed proof finder. Attempts to prove the goal using givens
        and inference, minimizes the set of givens, and displays a concise
        step-by-step derivation."""
        goal_type = (self.proof_goal_type.get() or "").strip()
        goal_text = (self.proof_goal_var.get() or "").strip()
        if not goal_type or not goal_text:
            messagebox.showinfo("Proof Finder", "Specify a goal and type first.")
            return
        # Prepare the list of candidate givens: include user/given/example constraints
        givens = [
            c
            for c in self.engine.constraints
            if (c.provenance or "").startswith("given")
            or (c.provenance or "").startswith("user")
            or c.provenance in ("user_fact", "example")
        ]
        # If no explicit givens, include all constraints as potential givens
        if not givens:
            givens = list(self.engine.constraints)

        # Helper to create a fresh engine with only selected givens and same points (points preserved)
        def engine_from_givens(giv_list: List[Constraint]) -> "GeometryEngine":
            from AlphaHayden import GeometryEngine, Constraint as AHConstraint
            eng = GeometryEngine()
            # copy points (keep numeric coords)
            for lbl, p in self.engine.points.items():
                if p.is_numeric():
                    eng.add_point(lbl, x=p.x, y=p.y)
                else:
                    eng.add_point(lbl)
            # copy structural objects: segments, lines, circles, polygons
            try:
                for s_label, s in getattr(self.engine, 'segments', {}).items():
                    try:
                        eng.add_segment(s_label, p1_label=s.p1, p2_label=s.p2)
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                for l_label, l in getattr(self.engine, 'lines', {}).items():
                    try:
                        eng.add_line(l_label, p1_label=l.p1, p2_label=l.p2, a=getattr(l, 'a', None), b=getattr(l, 'b', None), c=getattr(l, 'c', None))
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                for c_label, cobj in getattr(self.engine, 'circles', {}).items():
                    try:
                        eng.add_circle(c_label, center_label=cobj.center, radius=getattr(cobj, 'radius', None))
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                for poly_label, poly in getattr(self.engine, 'polygons', {}).items():
                    try:
                        eng.add_polygon(poly_label, list(getattr(poly, 'vertices', [])))
                    except Exception:
                        pass
            except Exception:
                pass
            # add givens
            for gc in giv_list:
                # shallow copy the constraint-like dict
                nc = AHConstraint(type=gc.type, data=dict(gc.data), provenance=gc.provenance, note=gc.note)
                eng.add_constraint(nc)
            # register same rules (if available) by copying from original engine
            try:
                for name, fn, desc in getattr(self.engine, '_rules', []):
                    eng.register_rule(name, fn, desc)
            except Exception:
                pass
            return eng

        # Helper to check goal on an engine instance
        def check_goal(eng: "GeometryEngine") -> Tuple[bool, str]:
            # Algebraic goals use SymbolicSolver when available
            try:
                if self.symbolic_available and SymbolicSolver is not None and goal_type.startswith("prove") or goal_type == 'segment_length':
                    solver = SymbolicSolver(eng)
                    if goal_type == "prove_segment_equal":
                        parts = [s.strip() for s in goal_text.replace(',', ' ').split()]
                        if len(parts) != 2:
                            return False, "Invalid goal format for prove_segment_equal"
                        res = solver.prove_segment_equal(parts[0], parts[1])
                        return (res.get('status') in ('proved', 'ok')), str(res)
                    if goal_type == "prove_angle_equal":
                        parts = [s.strip() for s in goal_text.replace(',', ' ').split()]
                        if len(parts) != 2 or len(parts[0]) != 3 or len(parts[1]) != 3:
                            return False, "Invalid goal format for prove_angle_equal"
                        res = solver.prove_angle_equal((parts[0][0], parts[0][1], parts[0][2]), (parts[1][0], parts[1][1], parts[1][2]))
                        return (res.get('status') in ('proved', 'ok')), str(res)
                    if goal_type == "prove_right_angle":
                        txt = goal_text.strip()
                        if len(txt) != 3:
                            return False, "Invalid format for prove_right_angle"
                        res = solver.prove_right_angle((txt[0], txt[1], txt[2]))
                        return (res.get('status') in ('proved', 'ok')), str(res)
                    if goal_type == 'segment_length':
                        seg = goal_text.strip()
                        res = solver.solve_segment_length(seg)
                        return (res.get('status') == 'ok'), str(res)
                # Non-algebraic goal: check engine constraints for matching facts.
                # Support simple patterns: "sAB sCD" for segment equality, "ABC" for angle at B, etc.
                parts = goal_text.split()
                if goal_type == 'segment_length' and len(parts) == 1:
                    seg = parts[0]
                    for c in eng.constraints:
                        if c.type == 'segment_length' and c.data.get('segment') == seg:
                            return True, str(c.data.get('value'))
                    return False, 'No numeric length found'
                if goal_type == 'prove_segment_equal' and len(parts) == 2:
                    s1, s2 = parts[0], parts[1]
                    ok = eng.knows('segment_equal', segments=[s1, s2])
                    return ok, f'segment_equal={ok}'
                if goal_type == 'prove_angle_equal' and len(parts) == 2:
                    a1, a2 = parts[0], parts[1]
                    if len(a1) == 3 and len(a2) == 3:
                        ok = eng.knows('angle_equal', angles=[[a1[0], a1[1], a1[2]], [a2[0], a2[1], a2[2]]])
                        return ok, f'angle_equal={ok}'
                    return False, 'Angle format must be triples like ABC'
                if goal_type == 'prove_right_angle' and len(parts) == 1 and len(parts[0]) == 3:
                    A, B, C = parts[0][0], parts[0][1], parts[0][2]
                    # Search for any constraint which implies the angle at B is right.
                    for c in eng.constraints:
                        if c.type in ('right_angle', 'right_angle_thales'):
                            # right_angle may use data like {'points':[A,B,C]} or right_angle_thales uses angle_vertex
                            if c.type == 'right_angle' and c.data.get('points') == [A, B, C]:
                                return True, f'{c.type} via {c.provenance}'
                            if c.type == 'right_angle_thales' and c.data.get('angle_vertex') == B:
                                # ensure diameter endpoints match A and C (in any order)
                                diam = c.data.get('diameter', [])
                                if len(diam) == 2 and set(diam) == set([A, C]):
                                    return True, f'{c.type} via {c.provenance}'
                        # perpendicular constraints can indicate right angles between lines; try to infer from points
                        if c.type == 'perpendicular':
                            ls = c.data.get('lines', [])
                            if len(ls) == 2:
                                ln1 = eng.lines.get(ls[0])
                                ln2 = eng.lines.get(ls[1])
                                if ln1 and ln2 and ln1.p1 and ln1.p2 and ln2.p1 and ln2.p2:
                                    pts1 = [ln1.p1, ln1.p2]
                                    pts2 = [ln2.p1, ln2.p2]
                                    # check if arrangement matches AB and BC around B
                                    if B in pts1 and B in pts2 and A in pts1 and C in pts2:
                                        return True, f'perpendicular via {c.provenance}'
                    return False, 'No right-angle constraint found'
            except Exception as e:
                return False, f'Error checking goal: {e}'
            return False, 'Unsupported goal or format'

        # Parse max rounds from UI
        try:
            max_rounds = int(self.proof_max_rounds_var.get())
        except Exception:
            max_rounds = 8
        max_rounds = max(1, min(200, max_rounds))

        # First ensure the goal is provable with all givens
        base_eng = engine_from_givens(givens)
        # run inference up to max_rounds
        try:
            base_eng.infer(max_rounds=max_rounds)
        except Exception:
            pass
        provable, detail = check_goal(base_eng)
        self.proof_text.configure(state=tk.NORMAL)
        self.proof_text.delete(1.0, tk.END)
        if not provable:
            self.proof_text.insert(tk.END, f"Goal not provable from current givens.\nDetail: {detail}\n")
            self.proof_text.configure(state=tk.DISABLED)
            return
        # Greedy minimization of givens
        minimal = list(givens)
        changed = True
        # Greedily remove givens while still provable within max_rounds
        while changed:
            changed = False
            for g in list(minimal):
                trial = [x for x in minimal if x is not g]
                teng = engine_from_givens(trial)
                try:
                    teng.infer(max_rounds=max_rounds)
                except Exception:
                    pass
                ok, _ = check_goal(teng)
                if ok:
                    minimal.remove(g)
                    changed = True
        # Recompute derivation steps from the minimized givens
        final_eng = engine_from_givens(minimal)
        try:
            # capture round-by-round additions by running infer one round at a time
            rounds = []
            goal_found = False
            for r in range(1, max_rounds + 1):
                before = len(final_eng.constraints)
                final_eng.infer(max_rounds=1)
                after = len(final_eng.constraints)
                if after > before:
                    new_cons = final_eng.constraints[before:after]
                    rounds.append(new_cons)
                # check if goal satisfied yet
                ok, _d = check_goal(final_eng)
                if ok:
                    goal_found = True
                    detail = _d
                    break
            if not rounds:
                # nothing derived; still show minimal givens
                rounds = []
        except Exception:
            rounds = [list(final_eng.constraints)]

        # Display minimal givens
        self.proof_text.insert(tk.END, "Minimal givens used:\n")
        for g in minimal:
            self.proof_text.insert(tk.END, f" - ({g.provenance}) {g.type}: {g.data}\n")

        # If the solver used an algebraic SymbolicSolver and no explicit goal-constraint
        # is present, show minimal givens and solver detail only.
        used_symbolic = False
        try:
            if self.symbolic_available and SymbolicSolver is not None and goal_type.startswith("prove"):
                used_symbolic = True
        except Exception:
            used_symbolic = False

        # Helper to extract labels/strings referenced by a constraint
        def _labels_in_constraint(c: Constraint) -> set:
            labels = set()
            try:
                def _walk(val):
                    if val is None:
                        return
                    if isinstance(val, str):
                        labels.add(val)
                    elif isinstance(val, (list, tuple)):
                        for x in val:
                            _walk(x)
                    elif isinstance(val, dict):
                        for x in val.values():
                            _walk(x)
                    else:
                        # ignore numbers
                        pass
                _walk(c.data)
            except Exception:
                pass
            return labels

        # If not algebraic or if we found explicit goal-constraints, attempt to prune rounds
        pruned_rounds = [[] for _ in rounds]
        goal_constraints = []
        # find goal-matching constraints in final_eng (if not using purely symbolic proof)
        if not used_symbolic:
            try:
                for c in final_eng.constraints:
                    if goal_type == 'prove_right_angle' and c.type in ('right_angle', 'right_angle_thales'):
                        parts = goal_text.split()
                        tok = parts[0] if parts else goal_text
                        if len(tok) == 3 and (c.type != 'right_angle_thales' or c.data.get('angle_vertex') == tok[1]):
                            goal_constraints.append(c)
                    if goal_type == 'prove_segment_equal' and c.type == 'segment_equal':
                        parts = [s.strip() for s in goal_text.replace(',', ' ').split()]
                        if len(parts) == 2 and set(c.data.get('segments', [])) == set(parts):
                            goal_constraints.append(c)
                    if goal_type == 'prove_angle_equal' and c.type == 'angle_equal':
                        parts = [s.strip() for s in goal_text.replace(',', ' ').split()]
                        if len(parts) == 2 and parts[0] in ''.join(parts[0]):
                            if c.data.get('angles'):
                                goal_constraints.append(c)
            except Exception:
                goal_constraints = []

        if goal_constraints:
            # backward relevance: start with labels from the goal constraints
            relevant = set()
            for gc in goal_constraints:
                relevant |= _labels_in_constraint(gc)
            # walk rounds backward to pick relevant constraints
            for i in range(len(rounds) - 1, -1, -1):
                rset = rounds[i]
                keep = []
                for c in rset:
                    labs = _labels_in_constraint(c)
                    if labs & relevant:
                        keep.append(c)
                if keep:
                    pruned_rounds[i] = keep
                    # expand relevant set to include labels from kept constraints
                    for c in keep:
                        relevant |= _labels_in_constraint(c)
        else:
            # if no explicit goal constraints or algebraic, show only constraints that reference minimal givens
            relevant_giv_labels = set()
            for g in minimal:
                relevant_giv_labels |= _labels_in_constraint(g)
            for i, rset in enumerate(rounds):
                keep = [c for c in rset if _labels_in_constraint(c) & relevant_giv_labels]
                pruned_rounds[i] = keep

        # Display pruned derivation steps
        self.proof_text.insert(tk.END, "\nDerivation steps (only relevant items per round):\n")
        step_no = 1
        for i, rset in enumerate(pruned_rounds):
            if not rset:
                continue
            self.proof_text.insert(tk.END, f"Round {i+1}:\n")
            for c in rset:
                prov = c.provenance or "rule"
                self.proof_text.insert(tk.END, f" {step_no}. ({prov}) {c.type}: {c.data}\n")
                step_no += 1

        # If symbolic was used and no explicit goal-constraint found, append solver detail
        if used_symbolic and not goal_constraints:
            self.proof_text.insert(tk.END, f"\nGoal proved algebraically. Detail: {detail}\n")
        else:
            self.proof_text.insert(tk.END, f"\nGoal proved. Detail: {detail}\n")
        self.proof_text.configure(state=tk.DISABLED)

    def _reset_proof(self) -> None:
        try:
            self._proof_history = []
            self.proof_text.configure(state=tk.NORMAL)
            self.proof_text.delete(1.0, tk.END)
            self.proof_text.insert(tk.END, "Proof history cleared.\n")
            self.proof_text.configure(state=tk.DISABLED)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Window view helpers
    # ------------------------------------------------------------------
    def _toggle_fullscreen(self) -> None:
        try:
            # Use attribute to toggle
            cur = getattr(self, '_is_fullscreen', False)
            self._is_fullscreen = not cur
            if self._is_fullscreen:
                # On Windows, state 'zoomed' is a good non-exclusive maximize; '-fullscreen' covers all platforms
                try:
                    self.attributes('-fullscreen', True)
                except Exception:
                    try:
                        self.state('zoomed')
                    except Exception:
                        pass
            else:
                try:
                    self.attributes('-fullscreen', False)
                except Exception:
                    try:
                        self.state('normal')
                    except Exception:
                        pass
        except Exception:
            pass

    def _exit_fullscreen(self) -> None:
        try:
            self._is_fullscreen = False
            try:
                self.attributes('-fullscreen', False)
            except Exception:
                try:
                    self.state('normal')
                except Exception:
                    pass
        except Exception:
            pass

    def _maximize_window(self) -> None:
        try:
            try:
                self.state('zoomed')
            except Exception:
                # fallback to fullscreen
                self.attributes('-fullscreen', True)
                self._is_fullscreen = True
        except Exception:
            pass

    def _on_auto_arrange(self) -> None:
        """Try to compute a nicer layout for points. Use LayoutEngine if available,
        otherwise perform a simple circular layout for unlabeled points."""
        try:
            if self.layout is not None:
                try:
                    self.layout.load_from_engine(self.engine)
                    ok = self.layout.solve()
                    positions = self.layout.get_positions()
                    for lbl, pos in positions.items():
                        if pos and pos[0] is not None and pos[1] is not None:
                            p = self.engine.find_point(lbl)
                            if p:
                                p.x = float(pos[0])
                                p.y = float(pos[1])
                            else:
                                self.engine.add_point(lbl, x=float(pos[0]), y=float(pos[1]))
                    self._refresh_layout_engine()
                    self._refresh_objects_view()
                    self._refresh_summary()
                    self._fit_view()
                    messagebox.showinfo("Auto Arrange", f"Layout computed (solver ok={ok}).")
                    return
                except Exception:
                    # fallback to simple layout
                    pass
            # fallback: circular layout
            pts = list(self.engine.points.keys())
            n = len(pts)
            if n == 0:
                return
            cx, cy = 0.0, 0.0
            # compute centroid of numeric points to center the layout
            numeric = [p for p in self.engine.points.values() if p.is_numeric()]
            if numeric:
                cx = sum(p.x for p in numeric) / len(numeric)
                cy = sum(p.y for p in numeric) / len(numeric)
            r = 1.0 + max(1.0, n) * 0.5
            for i, lbl in enumerate(sorted(pts)):
                ang = 2.0 * math.pi * i / max(1, n)
                x = cx + r * math.cos(ang)
                y = cy + r * math.sin(ang)
                p = self.engine.find_point(lbl)
                if p:
                    p.x = float(x)
                    p.y = float(y)
                else:
                    self.engine.add_point(lbl, x=x, y=y)
            self._refresh_layout_engine()
            self._refresh_objects_view()
            self._refresh_summary()
            self._fit_view()
            messagebox.showinfo("Auto Arrange", "Applied simple circular layout to points.")
        except Exception as e:
            messagebox.showerror("Auto Arrange Error", str(e))

    # ------------------------------------------------------------------
    # Facts browser helpers
    # ------------------------------------------------------------------
    def _refresh_facts_list(self, filter_text: Optional[str] = None) -> None:
        """Populate the facts listbox from loaded facts (engine.facts or MATH_FACTS)."""
        try:
            # prefer engine.facts (loaded), fallback to MATH_FACTS
            facts = []
            if hasattr(self.engine, 'facts') and isinstance(self.engine.facts, dict) and self.engine.facts:
                facts = list(self.engine.facts.keys())
            else:
                facts = [f.get('name') for f in MATH_FACTS if f.get('name')]
            facts = sorted([n for n in facts if n])
            if filter_text:
                ft = filter_text.lower()
                facts = [n for n in facts if ft in n.lower()]
            self.fact_listbox.delete(0, tk.END)
            for n in facts:
                self.fact_listbox.insert(tk.END, n)
        except Exception:
            pass

    def _on_fact_search(self) -> None:
        t = (self.fact_search_var.get() or "").strip()
        self._refresh_facts_list(filter_text=t)

    def _on_fact_select(self) -> None:
        sel = None
        try:
            idx = self.fact_listbox.curselection()
            if not idx:
                self.fact_desc_text.configure(state=tk.NORMAL)
                self.fact_desc_text.delete(1.0, tk.END)
                self.fact_desc_text.configure(state=tk.DISABLED)
                return
            sel = self.fact_listbox.get(idx[0])
        except Exception:
            sel = None
        if not sel:
            return
        # find fact dict
        fact = None
        if hasattr(self.engine, 'facts') and sel in getattr(self.engine, 'facts', {}):
            fact = self.engine.facts.get(sel)
        else:
            for f in MATH_FACTS:
                if f.get('name') == sel:
                    fact = f
                    break
        self.fact_desc_text.configure(state=tk.NORMAL)
        self.fact_desc_text.delete(1.0, tk.END)
        if fact is None:
            self.fact_desc_text.insert(tk.END, "(no description)")
        else:
            desc = fact.get('description', '')
            given = fact.get('given', [])
            ded = fact.get('deduce', [])
            self.fact_desc_text.insert(tk.END, f"{desc}\n\nGiven:\n")
            for g in given:
                self.fact_desc_text.insert(tk.END, f" - {g}\n")
            self.fact_desc_text.insert(tk.END, "\nDeduces:\n")
            for d in ded:
                self.fact_desc_text.insert(tk.END, f" - {d}\n")
        self.fact_desc_text.configure(state=tk.DISABLED)

    def _on_apply_fact(self) -> None:
        """Apply selected fact as a 'given' constraint in the engine."""
        try:
            idx = self.fact_listbox.curselection()
            if not idx:
                messagebox.showinfo("Apply fact", "Select a fact to apply first.")
                return
            name = self.fact_listbox.get(idx[0])
            fact = None
            if hasattr(self.engine, 'facts') and name in getattr(self.engine, 'facts', {}):
                fact = self.engine.facts.get(name)
            else:
                for f in MATH_FACTS:
                    if f.get('name') == name:
                        fact = f
                        break
            if fact is None:
                messagebox.showerror("Apply fact", "Could not find fact details")
                return
            # Add a single constraint recording that this fact was applied.
            c = Constraint(type="fact_applied", data={"fact": name, "given": fact.get('given'), "deduce": fact.get('deduce')}, provenance="user_fact", note=fact.get('description'))
            self.engine.add_constraint(c)
            self._refresh_objects_view()
            self._refresh_summary()
            messagebox.showinfo("Apply fact", f"Fact '{name}' applied as a given (recorded).")
        except Exception as e:
            messagebox.showerror("Error applying fact", str(e))

    def _on_point_type_change(self) -> None:
        """Enable/disable coordinate inputs based on point type selection."""
        try:
            typ = (self.point_type_var.get() or "").strip()
        except Exception:
            typ = "Free"
        if typ == "Midpoint":
            # disable coordinate inputs when creating midpoint
            self.point_x_entry.configure(state=tk.DISABLED)
            self.point_y_entry.configure(state=tk.DISABLED)
            self.point_x_var.set("")
            self.point_y_var.set("")
        else:
            # allow numeric coords
            if not self.theoretical_mode.get():
                self.point_x_entry.configure(state=tk.NORMAL)
                self.point_y_entry.configure(state=tk.NORMAL)
    # ------------------------------------------------------------------
    # UI callbacks: basic geometry
    # ------------------------------------------------------------------
    def _on_add_point(self) -> None:
        label = self.point_label_var.get().strip()
        x_s = self.point_x_var.get().strip()
        y_s = self.point_y_var.get().strip()
        if not label:
            messagebox.showerror("Input error", "Please provide a point label (e.g., A)")
            return
        # If user requested a midpoint via the point input, create midpoint instead
        if getattr(self, "point_type_var", None) and (self.point_type_var.get() or "") == "Midpoint":
            seg = self.segment_choice.get()
            if not seg:
                messagebox.showerror("Input error", "Choose a segment for the midpoint")
                return
            # create the named point as midpoint of seg
            segobj = self.engine.segments.get(seg)
            if not segobj:
                messagebox.showerror("Input error", "Segment not found")
                return
            p1 = self.engine.find_point(segobj.p1)
            p2 = self.engine.find_point(segobj.p2)
            if p1 and p2 and p1.is_numeric() and p2.is_numeric() and not self.theoretical_mode.get():
                mx = (p1.x + p2.x) / 2.0
                my = (p1.y + p2.y) / 2.0
                self.engine.add_point(label, x=mx, y=my)
            else:
                self.engine.add_point(label)
            self.engine.add_constraint(
                Constraint(type="midpoint", data={"point": label, "segment": seg}, provenance="user_input")
            )
            # clear inputs and refresh
            self.point_label_var.set("")
            self.point_x_var.set("")
            self.point_y_var.set("")
            self._refresh_point_menus()
            self._refresh_objects_view()
            self._refresh_summary()
            try:
                self._refresh_layout_engine()
            except Exception:
                pass
            return
        # In purely theoretical mode, ignore numeric coordinates and store as unknown
        if self.theoretical_mode.get():
            x = None
            y = None
        else:
            try:
                x = float(x_s) if x_s != "" else None
                y = float(y_s) if y_s != "" else None
            except ValueError:
                messagebox.showerror("Input error", "X and Y must be numbers")
                return
        # If in graphing mode and snap enabled, snap numeric coords to grid units
        try:
            if getattr(self, 'mode_var', None) and (self.mode_var.get() or '') == 'Graphing' and getattr(self, 'snap_var', None) and self.snap_var.get() and x is not None and y is not None:
                grid_unit = 0.5
                x = round(x / grid_unit) * grid_unit
                y = round(y / grid_unit) * grid_unit
        except Exception:
            pass
        self.engine.add_point(label, x=x, y=y)
        self.point_label_var.set("")
        self.point_x_var.set("")
        self.point_y_var.set("")
        self._refresh_point_menus()
        self._refresh_objects_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
    def _on_add_segment(self) -> None:
        p1 = self.p1_choice.get()
        p2 = self.p2_choice.get()
        if not p1 or not p2 or p1 == p2:
            messagebox.showerror("Input error", "Choose two distinct points")
            return
        label = f"s{p1}{p2}"
        self.engine.add_segment(label, p1_label=p1, p2_label=p2)
        self._refresh_segment_line_menus()
        self._refresh_objects_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
    def _on_add_line(self) -> None:
        p1 = self.p1_choice.get()
        p2 = self.p2_choice.get()
        if not p1 or not p2 or p1 == p2:
            messagebox.showerror("Input error", "Choose two distinct points")
            return
        label = f"l{p1}{p2}"
        try:
            self.engine.add_line(label, p1_label=p1, p2_label=p2)
        except Exception as e:
            messagebox.showerror("Error", f"Could not add line: {e}")
        self._refresh_segment_line_menus()
        self._refresh_objects_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
    def _on_add_circle(self) -> None:
        center = self.center_choice.get()
        r_s = self.radius_var.get().strip()
        if not center:
            messagebox.showerror("Input error", "Choose a center point")
            return
        # In theoretical mode, it's natural to leave radius blank = unknown.
        # We still allow numeric radius if user wants to mix.
        try:
            r = float(r_s) if r_s != "" else None
        except ValueError:
            messagebox.showerror("Input error", "Radius must be numeric (or left blank)")
            return
        label = f"c{center}"
        self.engine.add_circle(label, center_label=center, radius=r)
        self._refresh_objects_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
    def _on_add_quadrilateral(self) -> None:
        v1 = self.quad_v1_choice.get()
        v2 = self.quad_v2_choice.get()
        v3 = self.quad_v3_choice.get()
        v4 = self.quad_v4_choice.get()
        
        vertices = [v1, v2, v3, v4]
        
        # Check that all vertices are selected and distinct
        if not all(vertices):
            messagebox.showerror("Input error", "Please select all four vertices")
            return
        
        if len(set(vertices)) != 4:
            messagebox.showerror("Input error", "All four vertices must be distinct")
            return
        
        # Create quadrilateral label
        label = f"quad_{''.join(vertices)}"
        
        try:
            self.engine.add_quadrilateral(label, vertices)
            # Also add as a constraint so it gets detected by the inference rules
            self.engine.add_constraint(
                Constraint(
                    type="quadrilateral", 
                    data={"label": label, "vertices": vertices}, 
                    provenance="user_input",
                    note="manually created quadrilateral"
                )
            )
        except Exception as e:
            messagebox.showerror("Error", f"Could not add quadrilateral: {e}")
            return
        
        self._refresh_objects_view()
        self._refresh_constraints_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass

    def _on_add_regular_polygon(self) -> None:
        center = self.center_choice.get()
        if not center:
            messagebox.showerror("Input error", "Choose a center point")
            return
        try:
            sides = int(self.reg_sides_var.get())
            if sides < 3:
                raise ValueError()
        except Exception:
            messagebox.showerror("Input error", "Number of sides must be an integer >= 3")
            return
        try:
            r = float(self.reg_radius_var.get())
        except Exception:
            messagebox.showerror("Input error", "Radius must be numeric")
            return
        base = self.reg_base_var.get().strip() or f"R{center}"
        # determine center numeric coords
        cpt = self.engine.find_point(center)
        numeric_center = cpt and cpt.is_numeric()
        label_base = f"{base}_{center}_{sides}"
        verts = []
        for i in range(sides):
            lbl = f"{label_base}_{i+1}"
            # ensure unique
            j = 1
            orig = lbl
            while lbl in self.engine.points:
                j += 1
                lbl = f"{orig}_{j}"
            if numeric_center:
                cx, cy = cpt.x, cpt.y
                ang = 2.0 * math.pi * i / sides
                x = cx + r * math.cos(ang)
                y = cy + r * math.sin(ang)
                self.engine.add_point(lbl, x=x, y=y)
            else:
                self.engine.add_point(lbl)
            verts.append(lbl)
        poly_label = f"poly_{label_base}"
        try:
            self.engine.add_polygon(poly_label, verts)
        except Exception:
            pass
        # mark as regular polygon constraint for inference
        self.engine.add_constraint(
            Constraint(type="regular_polygon", data={"label": poly_label, "center": center, "radius": r, "sides": sides, "vertices": verts}, provenance="construct_point")
        )
        self._refresh_point_menus()
        self._refresh_objects_view()
        self._refresh_constraints_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass

    
    # ------------------------------------------------------------------
    # Symbolic givens & algebra
    # ------------------------------------------------------------------
    def _on_add_given(self) -> None:
        """Add a symbolic / geometric given based on the selected type and fields."""
        gtype = self.given_type.get()
        f1 = self.given_f1.get().strip()
        f2 = self.given_f2.get().strip()
        f3 = self.given_f3.get().strip()
        if gtype == "Segment length":
            if not f1 or not f2:
                messagebox.showerror("Input error", "Provide a segment and a value")
                return
            seg = f1
            try:
                val_num = float(f2)
                value = val_num
            except ValueError:
                value = f2  # symbolic like "a"
            self.engine.give_segment_length(seg, value, note="given segment length")
        elif gtype == "Equal segments":
            if not f1 or not f2:
                messagebox.showerror("Input error", "Provide two segment labels")
                return
            self.engine.give_equal_segments(f1, f2, note="given equal segments")
        elif gtype == "Angle value":
            if not f1 or not f2:
                messagebox.showerror("Input error", "Provide an angle triple and a value")
                return
            if len(f1) != 3:
                messagebox.showerror("Input error", "Angle triple must look like ABC (three letters)")
                return
            A, B, C = f1[0], f1[1], f1[2]
            try:
                deg_val = float(f2)
            except ValueError:
                deg_val = f2  # symbolic
            self.engine.give_angle_value((A, B, C), deg_val, note="given angle")
        elif gtype == "Equal angles":
            if not f1 or not f2:
                messagebox.showerror("Input error", "Provide two angle triples (ABC and DEF)")
                return
            if len(f1) != 3 or len(f2) != 3:
                messagebox.showerror("Input error", "Angles must be triples like ABC and DEF")
                return
            A1, B1, C1 = f1[0], f1[1], f1[2]
            A2, B2, C2 = f2[0], f2[1], f2[2]
            self.engine.give_equal_angles((A1, B1, C1), (A2, B2, C2), note="given equal angles")
        elif gtype == "Ratio equal":
            if not f1 or not f2 or not f3:
                messagebox.showerror("Input error", "Provide four segment labels (AB,CD,EF,GH)")
                return
            parts = f3.replace(",", " ").split()
            if len(parts) != 2:
                messagebox.showerror("Input error", "Field 3/4 must contain two segments (e.g. EF GH)")
                return
            s3, s4 = parts[0], parts[1]
            self.engine.give_ratio_equal((f1, f2), (s3, s4), note="given ratio")
        elif gtype == "Point lies on line":
            if not f1 or not f2:
                messagebox.showerror("Input error", "Provide a point and a line label")
                return
            pt = f1
            ln = f2
            self.engine.add_constraint(
                Constraint(type="on_line", data={"point": pt, "line": ln}, provenance="given", note="given point on line")
            )
        elif gtype == "Point lies on circle":
            if not f1 or not f2:
                messagebox.showerror("Input error", "Provide a point and a circle label")
                return
            pt = f1
            circ = f2
            self.engine.add_constraint(
                Constraint(type="on_circle", data={"point": pt, "circle": circ}, provenance="given", note="given point on circle")
            )
        elif gtype == "Declare triangle":
            # Support either: Field1 = triangle label, Field2 = vertices (A B C or A,B,C)
            # Or Field1 = vertices in a single token like "ABC" or "A,B,C"
            if not f1:
                messagebox.showerror("Input error", "Provide triangle label or vertex list")
                return
            tri_label = None
            verts = []
            if f2:
                tri_label = f1
                verts = [s.strip() for s in re.split('[,\\s]+', f2) if s.strip()]
            else:
                # f1 might be "ABC" or "A B C" or "A,B,C"
                if len(f1) == 3 and f1.isalpha():
                    verts = [f1[0], f1[1], f1[2]]
                    tri_label = f"t{''.join(verts)}"
                else:
                    parts = [s.strip() for s in re.split('[,\\s]+', f1) if s.strip()]
                    if len(parts) == 3:
                        verts = parts
                        tri_label = f"t{''.join(verts)}"
                    else:
                        messagebox.showerror("Input error", "Provide three vertex labels (ABC or A,B,C or 'Label' + 'A B C')")
                        return
            # Add polygon and triangle constraint
            try:
                self.engine.add_polygon(tri_label, verts)
            except Exception:
                # fallback: still add constraint if polygon creation fails
                pass
            self.engine.add_constraint(
                Constraint(type="triangle", data={"label": tri_label, "vertices": verts}, provenance="given", note="declared triangle")
            )
        else:
            messagebox.showerror("Error", f"Unknown given type: {gtype}")
            return
        self.given_f1.set("")
        self.given_f2.set("")
        self.given_f3.set("")
        self._refresh_constraints_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
    def _on_algebra_query(self) -> None:
        """Parse and run a symbolic algebraic query via SymbolicSolver (if available)."""
        if not self.symbolic_available or SymbolicSolver is None:
            self.algebra_box.configure(state=tk.NORMAL)
            self.algebra_box.delete(1.0, tk.END)
            self.algebra_box.insert(
                tk.END,
                "Symbolic solver is not available on this setup.\n\n"
                "Install SymPy and AlphaHaydenSymbolic.py to enable algebraic queries.\n",
            )
            self.algebra_box.configure(state=tk.DISABLED)
            return
        query = self.algebra_query_var.get().strip()
        if not query:
            return
        try:
            solver = SymbolicSolver(self.engine)
        except Exception as e:
            self.algebra_box.configure(state=tk.NORMAL)
            self.algebra_box.delete(1.0, tk.END)
            self.algebra_box.insert(tk.END, f"Error: could not initialize symbolic solver: {e}")
            self.algebra_box.configure(state=tk.DISABLED)
            return
        result_text: List[str] = []
        def show_result(title: str, res: Dict[str, object]) -> None:
            result_text.append(f"{title}:")
            for k, v in res.items():
                result_text.append(f"  {k}: {v}")
            result_text.append("")
        try:
            if query.startswith("segment_length(") and query.endswith(")"):
                inside = query[len("segment_length(") : -1].strip()
                seg = inside
                res = solver.solve_segment_length(seg)
                show_result(f"segment_length({seg})", res)
            elif query.startswith("prove_segment_equal(") and query.endswith(")"):
                inside = query[len("prove_segment_equal(") : -1].strip()
                parts = inside.replace(",", " ").split()
                if len(parts) != 2:
                    raise ValueError("Expected two segments: prove_segment_equal(sAB,sCD)")
                seg1, seg2 = parts
                res = solver.prove_segment_equal(seg1, seg2)
                show_result(f"prove_segment_equal({seg1},{seg2})", res)
            elif query.startswith("prove_angle_equal(") and query.endswith(")"):
                inside = query[len("prove_angle_equal(") : -1].strip()
                parts = inside.replace(",", " ").split()
                if len(parts) != 2 or len(parts[0]) != 3 or len(parts[1]) != 3:
                    raise ValueError("Expected two angle triples: prove_angle_equal(ABC,DEF)")
                a1, a2 = parts
                A1, B1, C1 = a1[0], a1[1], a1[2]
                A2, B2, C2 = a2[0], a2[1], a2[2]
                res = solver.prove_angle_equal((A1, B1, C1), (A2, B2, C2))
                show_result(f"prove_angle_equal({a1},{a2})", res)
            elif query.startswith("prove_right_angle(") and query.endswith(")"):
                inside = query[len("prove_right_angle(") : -1].strip()
                if len(inside) != 3:
                    raise ValueError("Expected angle triple: prove_right_angle(ABC)")
                A, B, C = inside[0], inside[1], inside[2]
                res = solver.prove_right_angle((A, B, C))
                show_result(f"prove_right_angle({inside})", res)
            else:
                raise ValueError(
                    "Unrecognized query.\n"
                    "Supported: segment_length(sAB), prove_segment_equal(sAB,sCD), "
                    "prove_angle_equal(ABC,DEF), prove_right_angle(ABC)"
                )
        except Exception as e:
            result_text.append(f"Error: {e}")
        self.algebra_box.configure(state=tk.NORMAL)
        self.algebra_box.delete(1.0, tk.END)
        self.algebra_box.insert(tk.END, "\n".join(result_text) if result_text else "(no result)")
        self.algebra_box.configure(state=tk.DISABLED)
    # ------------------------------------------------------------------
    # Engine-level callbacks
    # ------------------------------------------------------------------
    def _on_infer(self) -> None:
        self.engine.infer()
        self._refresh_objects_view()
        self._refresh_constraints_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass

    def _on_materialize_layout(self) -> None:
        """Run the LayoutEngine solver and write numeric positions back into the engine.
        This will attempt to satisfy constraints numerically and then commit solved
        coordinates to the engine's points. Runs inference afterwards.
        """
        if getattr(self, 'layout', None) is None:
            messagebox.showerror("Unavailable", "Layout engine is not available in this installation.")
            return
        try:
            # ensure layout reflects latest engine state and anchor numeric points
            self._refresh_layout_engine()
            # First, check for multiple candidate materializations
            try:
                choices = self.layout.enumerate_materializations(max_solutions=8)
            except Exception:
                choices = []
            if choices:
                # If there are multiple choices, present chooser; if exactly one, commit it.
                if len(choices) > 1:
                    dlg = tk.Toplevel(self)
                    dlg.title("Choose materialization")
                    ttk.Label(dlg, text="Choose among candidate materializations (sorted by residual):").pack(anchor=tk.W, padx=8, pady=6)
                    lb = tk.Listbox(dlg, width=80, height=8)
                    for i, (res, posmap) in enumerate(choices):
                        lb.insert(tk.END, f"Option {i+1}: residual={res:.6g}")
                    lb.pack(fill=tk.BOTH, expand=True, padx=8)
                    # default-select best (first)
                    lb.selection_set(0)
                    # preview/commit buttons
                    def on_preview():
                        sel = lb.curselection()
                        if not sel:
                            idx = 0
                        else:
                            idx = sel[0]
                        res, posmap = choices[idx]
                        # set preview positions and redraw
                        self._preview_positions = {k: v for k, v in posmap.items() if v is not None}
                        self._draw_canvas()
                    def on_commit():
                        sel = lb.curselection()
                        if not sel:
                            idx = 0
                        else:
                            idx = sel[0]
                        res, posmap = choices[idx]
                        ncommitted_local = 0
                        for lbl, xy in posmap.items():
                            if xy and xy[0] is not None and xy[1] is not None:
                                p = self.engine.find_point(lbl)
                                if p:
                                    try:
                                        p.x = float(xy[0])
                                        p.y = float(xy[1])
                                        ncommitted_local += 1
                                    except Exception:
                                        pass
                        # refresh dependent objects (e.g., update line coefficients)
                        try:
                            for l in list(self.engine.lines.values()):
                                if getattr(l, 'p1', None) and getattr(l, 'p2', None):
                                    p1 = self.engine.find_point(l.p1)
                                    p2 = self.engine.find_point(l.p2)
                                    if p1 and p2 and p1.is_numeric() and p2.is_numeric():
                                        try:
                                            l.set_from_points(p1, p2)
                                        except Exception:
                                            pass
                        except Exception:
                            pass
                        try:
                            self.engine.infer()
                        except Exception:
                            pass
                        self._preview_positions.clear()
                        self._refresh_objects_view()
                        self._refresh_constraints_view()
                        self._refresh_summary()
                        try:
                            self._refresh_layout_engine()
                        except Exception:
                            pass
                        messagebox.showinfo("Materialize", f"Committed {ncommitted_local} point positions to the engine.")
                        dlg.destroy()
                    btnf = ttk.Frame(dlg)
                    btnf.pack(fill=tk.X, pady=6)
                    ttk.Button(btnf, text="Preview", command=on_preview).pack(side=tk.LEFT, padx=8)
                    ttk.Button(btnf, text="Commit", command=on_commit).pack(side=tk.LEFT, padx=8)
                    ttk.Button(btnf, text="Cancel", command=dlg.destroy).pack(side=tk.RIGHT, padx=8)
                    return
                else:
                    # exactly one candidate: commit it directly
                    res, posmap = choices[0]
                    ncommitted_local = 0
                    for lbl, xy in posmap.items():
                        if xy and xy[0] is not None and xy[1] is not None:
                            p = self.engine.find_point(lbl)
                            if p:
                                try:
                                    p.x = float(xy[0])
                                    p.y = float(xy[1])
                                    ncommitted_local += 1
                                except Exception:
                                    pass
                    try:
                        for l in list(self.engine.lines.values()):
                            if getattr(l, 'p1', None) and getattr(l, 'p2', None):
                                p1 = self.engine.find_point(l.p1)
                                p2 = self.engine.find_point(l.p2)
                                if p1 and p2 and p1.is_numeric() and p2.is_numeric():
                                    try:
                                        l.set_from_points(p1, p2)
                                    except Exception:
                                        pass
                    except Exception:
                        pass
                    try:
                        self.engine.infer()
                    except Exception:
                        pass
                    self._refresh_objects_view()
                    self._refresh_constraints_view()
                    self._refresh_summary()
                    try:
                        self._refresh_layout_engine()
                    except Exception:
                        pass
                    messagebox.showinfo("Materialize", f"Committed {ncommitted_local} point positions to the engine.")
                    return
            else:
                ok = self.layout.solve(max_iters=500, tol=1e-6, alpha=0.6)
        except Exception as e:
            messagebox.showerror("Error", f"Layout solver failed: {e}")
            return
        if not ok:
            # show diagnostics
            conflicts = self.layout.explain_conflict(top_n=10)
            msg_lines = ["Layout solver did not fully converge. Top residuals:"]
            for res, c in conflicts:
                try:
                    msg_lines.append(f" - {res:.6g}: {getattr(c, 'type', c.get('type'))} {getattr(c, 'data', c.get('data', {}))}")
                except Exception:
                    msg_lines.append(f" - {res:.6g}: (constraint)")
            if not messagebox.askyesno("Partial Solve", "Layout did not fully converge. Commit the best-effort positions anyway?\n\nShow diagnostics?"):
                return
        # commit positions
        pos = self.layout.get_positions()
        ncommitted = 0
        for lbl, xy in pos.items():
            if xy and xy[0] is not None and xy[1] is not None:
                p = self.engine.find_point(lbl)
                if p:
                    try:
                        p.x = float(xy[0])
                        p.y = float(xy[1])
                        ncommitted += 1
                    except Exception:
                        pass
        # run inference to populate any numeric-derived facts
        try:
            self.engine.infer()
        except Exception:
            pass
        self._refresh_objects_view()
        self._refresh_constraints_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
        messagebox.showinfo("Materialize", f"Committed {ncommitted} point positions to the engine.")

    # ---------- Panel-based materialize controls (button + dropdown) ----------
    def _on_materialize_panel_click(self) -> None:
        """Called when user clicks the Materialize button beside the canvas.
        Enumerate candidate materializations and populate the dropdown for selection.
        """
        if getattr(self, 'layout', None) is None:
            messagebox.showerror("Unavailable", "Layout engine is not available.")
            return
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
        try:
            choices = self.layout.enumerate_materializations(max_solutions=12)
        except Exception as e:
            print("Materialize enumeration failed:", e)
            messagebox.showerror("Error", f"Materialize enumeration failed: {e}")
            return
        if not choices:
            print("No materialize choices returned by layout.enumerate_materializations()")
            messagebox.showinfo("Materialize", "No candidate materializations found.")
            # clear any previous choices/preview
            self._mat_choices = []
            try:
                self._mat_listbox.delete(0, tk.END)
            except Exception:
                pass
            self._preview_positions.clear()
            self._draw_canvas()
            return
        # build readable labels and store mapping
        labels = []
        self._mat_choices = choices
        for i, (res, posmap) in enumerate(choices):
            # show a short preview of up to 3 changed points
            pts = [f"{k}=({round(v[0],3)},{round(v[1],3)})" for k, v in posmap.items() if v and v[0] is not None]
            sample = ", ".join(pts[:3])
            labels.append(f"Option {i+1}: res={res:.6g} — {sample}")
        try:
            self._mat_listbox.delete(0, tk.END)
            for lbl in labels:
                self._mat_listbox.insert(tk.END, lbl)
            # select first by default
            if labels:
                self._mat_listbox.selection_clear(0, tk.END)
                self._mat_listbox.selection_set(0)
                self._mat_listbox.activate(0)
        except Exception:
            pass
            # display preview immediately (only include fully numeric coordinates)
            self._preview_positions = {k: v for k, v in choices[0][1].items() if v and v[0] is not None and v[1] is not None}
            print("Preview positions set to:", self._preview_positions)
            self._draw_canvas()
            # open a dialog showing full option strings so the user can inspect before committing
            try:
                self._open_materialize_list_dialog(choices, labels)
            except Exception as e:
                print('Could not open materialize list dialog:', e)
            try:
                self._open_materialize_list_dialog(choices, labels)
            except Exception:
                pass

    def _on_materialize_panel_commit(self) -> None:
        """Commit the currently-selected dropdown candidate into the engine."""
        # Ensure we have cached choices
        if not getattr(self, '_mat_choices', None):
            messagebox.showerror("No choices", "No materialize choices available. Click Materialize first.")
            return
        try:
            sel = self._mat_listbox.curselection()
            if not sel:
                sel_idx = 0
            else:
                sel_idx = int(sel[0])
        except Exception:
            sel_idx = 0
        try:
            res, posmap = self._mat_choices[int(sel_idx)]
        except Exception as e:
            print("Materialize commit error selecting index:", sel_idx, e)
            messagebox.showerror("Error", "Invalid selection.")
            return
        ncommitted = 0
        for lbl, xy in posmap.items():
            if xy and xy[0] is not None and xy[1] is not None:
                p = self.engine.find_point(lbl)
                if p:
                    try:
                        p.x = float(xy[0])
                        p.y = float(xy[1])
                        ncommitted += 1
                    except Exception:
                        pass
        # refresh dependent objects
        try:
            for l in list(self.engine.lines.values()):
                if getattr(l, 'p1', None) and getattr(l, 'p2', None):
                    p1 = self.engine.find_point(l.p1)
                    p2 = self.engine.find_point(l.p2)
                    if p1 and p2 and p1.is_numeric() and p2.is_numeric():
                        try:
                            l.set_from_points(p1, p2)
                        except Exception:
                            pass
        except Exception:
            pass
        try:
            self.engine.infer()
        except Exception:
            pass
        # clear preview and refresh views
        self._preview_positions.clear()
        self._refresh_objects_view()
        self._refresh_constraints_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
        self._draw_canvas()
        messagebox.showinfo("Materialize", f"Committed {ncommitted} positions from selected candidate.")

    def _on_materialize_combo_select(self) -> None:
        """Preview the currently-selected materialization choice from the combobox."""
        try:
            selt = self._mat_listbox.curselection()
            if not selt:
                return
            sel = int(selt[0])
        except Exception:
            return
        if not getattr(self, '_mat_choices', None):
            return
        if sel >= len(self._mat_choices):
            return
        res, posmap = self._mat_choices[sel]
        # Only preview fully numeric positions
        preview = {k: v for k, v in posmap.items() if v and v[0] is not None and v[1] is not None}
        self._preview_positions = preview
        self._draw_canvas()

    def _update_materialize_options(self, force_popup: bool = False) -> None:
        """Populate the materialize combobox with current candidates and preview the first.
        If force_popup is True, also open the list dialog showing full strings.
        """
        if getattr(self, 'layout', None) is None:
            self._mat_choices = []
            try:
                self._mat_listbox.delete(0, tk.END)
            except Exception:
                pass
            return
        try:
            choices = self.layout.enumerate_materializations(max_solutions=12)
        except Exception as e:
            print('Materialize enumerate error:', e)
            choices = []
        if not choices:
            self._mat_choices = []
            try:
                self._mat_listbox.delete(0, tk.END)
                self._mat_listbox.insert(tk.END, "(no materializations found)")
            except Exception:
                pass
            self._preview_positions.clear()
            self._draw_canvas()
            return
        # store and populate labels
        self._mat_choices = choices
        labels = []
        for i, (res, pos) in enumerate(choices):
            pts = [f"{k}=({round(v[0],3)},{round(v[1],3)})" for k, v in pos.items() if v and v[0] is not None]
            sample = ", ".join(pts[:4])
            labels.append(f"Option {i+1}: res={res:.6g} — {sample}")
        try:
            self._mat_listbox.delete(0, tk.END)
            for lbl in labels:
                self._mat_listbox.insert(tk.END, lbl)
            if labels:
                self._mat_listbox.selection_clear(0, tk.END)
                self._mat_listbox.selection_set(0)
                self._mat_listbox.activate(0)
        except Exception:
            pass
        # preview first
        try:
            _, pos0 = self._mat_choices[0]
            self._preview_positions = {k: v for k, v in pos0.items() if v and v[0] is not None and v[1] is not None}
            self._draw_canvas()
        except Exception:
            pass
        if force_popup:
            try:
                self._open_materialize_list_dialog(self._mat_choices, labels)
            except Exception:
                pass

    def _open_materialize_list_dialog(self, choices: List[Tuple[float, Dict[str, Tuple[float,float]]]], labels: List[str]) -> None:
        """Open a dialog with a Listbox showing full materialize option strings.
        Selecting an entry previews it; Commit applies it.
        """
        dlg = tk.Toplevel(self)
        dlg.title("Materialize Choices")
        ttk.Label(dlg, text="Choose a candidate and preview before committing:").pack(anchor=tk.W, padx=8, pady=6)
        lb = tk.Listbox(dlg, width=120, height=8)
        for s in labels:
            lb.insert(tk.END, s)
        lb.pack(fill=tk.BOTH, expand=True, padx=8)
        # default select first
        if labels:
            lb.selection_set(0)

        def on_select(evt=None):
            sel = lb.curselection()
            if not sel:
                idx = 0
            else:
                idx = sel[0]
            res, posmap = choices[idx]
            # preview only numeric coords
            self._preview_positions = {k: v for k, v in posmap.items() if v and v[0] is not None and v[1] is not None}
            print('Dialog preview positions:', self._preview_positions)
            self._draw_canvas()

        lb.bind('<<ListboxSelect>>', on_select)

        btnf = ttk.Frame(dlg)
        btnf.pack(fill=tk.X, pady=6)

        def dlg_commit():
            sel = lb.curselection()
            if not sel:
                idx = 0
            else:
                idx = sel[0]
            try:
                res, posmap = choices[idx]
            except Exception:
                messagebox.showerror('Error', 'Invalid selection')
                return
            ncommitted_local = 0
            for lbl, xy in posmap.items():
                if xy and xy[0] is not None and xy[1] is not None:
                    p = self.engine.find_point(lbl)
                    if p:
                        try:
                            p.x = float(xy[0])
                            p.y = float(xy[1])
                            ncommitted_local += 1
                        except Exception:
                            pass
            # refresh dependent objects
            try:
                for l in list(self.engine.lines.values()):
                    if getattr(l, 'p1', None) and getattr(l, 'p2', None):
                        p1 = self.engine.find_point(l.p1)
                        p2 = self.engine.find_point(l.p2)
                        if p1 and p2 and p1.is_numeric() and p2.is_numeric():
                            try:
                                l.set_from_points(p1, p2)
                            except Exception:
                                pass
            except Exception:
                pass
            try:
                self.engine.infer()
            except Exception:
                pass
            self._preview_positions.clear()
            self._refresh_objects_view()
            self._refresh_constraints_view()
            self._refresh_summary()
            try:
                self._refresh_layout_engine()
            except Exception:
                pass
            self._draw_canvas()
            messagebox.showinfo('Materialize', f'Committed {ncommitted_local} positions from selected candidate.')
            dlg.destroy()

        ttk.Button(btnf, text="Preview", command=on_select).pack(side=tk.LEFT, padx=8)
        ttk.Button(btnf, text="Commit", command=dlg_commit).pack(side=tk.LEFT, padx=8)
        ttk.Button(btnf, text="Close", command=dlg.destroy).pack(side=tk.RIGHT, padx=8)

    def _on_edit_json(self) -> None:
        """Open a JSON editor to view/edit engine snapshot (points + constraints)."""
        try:
            j = self.engine.to_json()
        except Exception as e:
            messagebox.showerror("Error", f"Could not get engine JSON: {e}")
            return
        dlg = tk.Toplevel(self)
        dlg.title("Edit Engine JSON")
        txt = scrolledtext.ScrolledText(dlg, width=100, height=40)
        txt.pack(fill=tk.BOTH, expand=True)
        txt.insert(tk.END, j)

        def on_load():
            s = txt.get('1.0', tk.END)
            try:
                data = json.loads(s)
            except Exception as e:
                messagebox.showerror("Error", f"Invalid JSON: {e}")
                return
            # Attempt to reconstruct engine: points and constraints
            try:
                new_eng = GeometryEngine()
                pts = data.get('points', {})
                for lbl, pv in pts.items():
                    x = pv.get('x')
                    y = pv.get('y')
                    if x is None or y is None:
                        new_eng.add_point(lbl, None, None)
                    else:
                        new_eng.add_point(lbl, float(x), float(y))
                for c in data.get('constraints', []):
                    typ = c.get('type')
                    dat = c.get('data', {})
                    new_eng.add_constraint(Constraint(type=typ, data=dat, provenance=c.get('provenance'), note=c.get('note')))
                # replace engine
                self.engine = new_eng
                try:
                    _register_default_rules(self.engine)
                except Exception:
                    pass
                try:
                    if hasattr(self.engine, 'load_facts') and MATH_FACTS:
                        self.engine.load_facts(MATH_FACTS)
                except Exception:
                    pass
                self._refresh_objects_view()
                self._refresh_constraints_view()
                self._refresh_summary()
                try:
                    self._refresh_layout_engine()
                except Exception:
                    pass
                messagebox.showinfo("Loaded", "Engine JSON loaded successfully.")
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load engine from JSON: {e}")

        btnf = ttk.Frame(dlg)
        btnf.pack(fill=tk.X, pady=6)
        ttk.Button(btnf, text="Load JSON", command=on_load).pack(side=tk.LEFT, padx=8)
        ttk.Button(btnf, text="Close", command=dlg.destroy).pack(side=tk.RIGHT, padx=8)

    def _on_save_json_file(self) -> None:
        try:
            j = self.engine.to_json()
        except Exception as e:
            messagebox.showerror("Error", f"Could not get engine JSON: {e}")
            return
        fn = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files","*.json"), ("All files","*.*")])
        if not fn:
            return
        try:
            with open(fn, 'w', encoding='utf-8') as f:
                f.write(j)
            messagebox.showinfo("Saved", f"Saved engine JSON to {fn}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {e}")

    def _on_load_json_file(self) -> None:
        fn = filedialog.askopenfilename(filetypes=[("JSON files","*.json"), ("All files","*.*")])
        if not fn:
            return
        try:
            with open(fn, 'r', encoding='utf-8') as f:
                s = f.read()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read file: {e}")
            return
        try:
            self._load_engine_from_json_str(s)
            messagebox.showinfo("Loaded", f"Engine loaded from {fn}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to parse/load engine JSON: {e}")

    def _load_engine_from_json_str(self, s: str) -> None:
        """Replace current engine using a JSON string produced by `GeometryEngine.to_json()`.
        This reconstructs points and constraints; other objects (lines, circles) may be added by inference rules.
        """
        data = json.loads(s)
        new_eng = GeometryEngine()
        pts = data.get('points', {})
        for lbl, pv in pts.items():
            x = pv.get('x')
            y = pv.get('y')
            if x is None or y is None:
                new_eng.add_point(lbl, None, None)
            else:
                new_eng.add_point(lbl, float(x), float(y))
        for c in data.get('constraints', []):
            typ = c.get('type')
            dat = c.get('data', {})
            new_eng.add_constraint(Constraint(type=typ, data=dat, provenance=c.get('provenance'), note=c.get('note')))
        try:
            _register_default_rules(new_eng)
        except Exception:
            pass
        try:
            if hasattr(new_eng, 'load_facts') and MATH_FACTS:
                new_eng.load_facts(MATH_FACTS)
        except Exception:
            pass
        self.engine = new_eng
        self._refresh_objects_view()
        self._refresh_constraints_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass

    def _load_example_all_theorems(self) -> None:
        """Load a 30-60-90 example: A(0,0), B(3,0), C(3,4), E midpoint of AC and circumcenter.
        E will be center of circle radius 2.5 so A,B,C lie on circle E.
        """
        eng = GeometryEngine()
        # Points (numeric)
        eng.add_point('A', 0.0, 0.0)
        eng.add_point('B', 3.0, 0.0)
        eng.add_point('C', 3.0, 4.0)
        # Midpoint / circumcenter
        eng.add_point('E', 1.5, 2.0)
        # segments
        eng.add_segment('sAB', 'A', 'B')
        eng.add_segment('sBC', 'B', 'C')
        eng.add_segment('sAC', 'A', 'C')
        # midpoint constraint: E is midpoint of AC (hypotenuse)
        eng.add_constraint(Constraint(type='midpoint', data={'point': 'E', 'segment': 'sAC'}, provenance='example'))
        # circle centered at E with radius 2.5
        eng.add_circle('cE', 'E', 2.5)
        # Ensure A,B,C are recorded as lying on that circle
        eng.add_constraint(Constraint(type='on_circle', data={'point': 'A', 'circle': 'cE'}, provenance='example'))
        eng.add_constraint(Constraint(type='on_circle', data={'point': 'B', 'circle': 'cE'}, provenance='example'))
        eng.add_constraint(Constraint(type='on_circle', data={'point': 'C', 'circle': 'cE'}, provenance='example'))
        # record triangle
        eng.add_constraint(Constraint(type='triangle', data={'label': 'T_30_60_90', 'vertices': ['A', 'B', 'C']}, provenance='example'))
        # optional: give lengths for clarity
        eng.give_segment_length('sAB', 3.0)
        eng.give_segment_length('sBC', 4.0)
        eng.give_segment_length('sAC', 5.0)
        # register rules and swap into UI
        try:
            _register_default_rules(eng)
        except Exception:
            pass
        try:
            if hasattr(eng, 'load_facts') and MATH_FACTS:
                eng.load_facts(MATH_FACTS)
        except Exception:
            pass
        self.engine = eng
        self._refresh_objects_view()
        self._refresh_constraints_view()
        self._refresh_summary()
        try:
            self._refresh_layout_engine()
        except Exception:
            pass
        # Notify user (console + GUI) so it's obvious the example loaded
        try:
            print('Example 30-60-90 scene loaded into engine (A,B,C,E).')
            messagebox.showinfo("Example Loaded", "30-60-90 example loaded: A,B,C,E.\nCheck Diagram controls to Save/Load or Materialize.")
        except Exception:
            # In non-interactive/test runs, messagebox may not be available; fallback to console only
            print('Example loaded (messagebox unavailable).')
    def _on_show_json(self) -> None:
        try:
            j = self.engine.to_json()
            dlg = tk.Toplevel(self)
            dlg.title("Engine JSON snapshot")
            txt = scrolledtext.ScrolledText(dlg, width=100, height=40)
            txt.pack(fill=tk.BOTH, expand=True)
            txt.insert(tk.END, j)
            txt.configure(state=tk.DISABLED)
        except Exception as e:
            messagebox.showerror("Error", f"Could not get JSON: {e}")

    def _on_show_help(self) -> None:
        """Show a help dialog explaining how to use the UI and its limitations."""
        dlg = tk.Toplevel(self)
        dlg.title("AlphaHayden — Help & Usage")
        dlg.geometry("700x520")
        txt = scrolledtext.ScrolledText(dlg, wrap=tk.WORD)
        txt.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        help_text = (
            "AlphaHayden — Quick Usage Guide\n"
            "================================\n\n"
            "1) Adding objects\n"
            "- Points: enter a single-letter label (e.g., A). In normal mode you may provide X,Y coordinates.\n"
            "- Segments/Lines: choose two existing points then click Add Segment / Add Line.\n"
            "- Circles: choose a center point and optionally a numeric radius; circle label is created as 'c<Center>' (e.g., cA).\n"
            "- Quadrilaterals / Polygons: use the provided controls to create polygons; labels are created automatically.\n\n"
            "2) Givens (symbolic / geometric)\n"
            "- Use the Givens pane to add symbolic facts (segment lengths, equalities, angles, points lying on lines/circles, etc.).\n"
            "- These are recorded as constraints and may be used by the inference rules or by the optional symbolic solver.\n\n"
            "3) Purely Theoretical Mode\n"
            "- Toggle 'Purely theoretical' to disable numeric coordinates. Points added in this mode are label-only.\n"
            "- The UI places label-only points at deterministic 'virtual' positions so the diagram remains navigable; these positions are for visualization only and do not change engine data.\n\n"
            "4) Running inference\n"
            "- Click 'Run Inference' to execute the engine's forward-chaining rules. New facts (Constraints) will appear in the Constraints pane.\n\n"
            "5) Querying objects\n"
            "- Use the Type dropdown and Name field to query an object (e.g., choose Circle and enter 'E' for circle cE).\n"
            "- The Query shows recorded constraints and numeric facts (e.g., a point lies on a circle numerically, a segment tangent to a circle numerically).\n\n"
            "6) Diagram navigation\n"
            "- Pan: click and drag the canvas (left mouse).\n"
            "- Zoom: mouse wheel (Windows).\n"
            "- Fit to View: fits virtual+numeric points to the canvas.\n\n"
            "Limitations & Notes\n"
            "--------------------\n"
            "- Symbolic solver (Algebraic queries) is optional. Install SymPy + the optional AlphaHaydenSymbolic.py module to enable algebraic proofs.\n"
            "- Many geometric inferences are numeric-first; some symbolic/theoretical rules are available when the UI is in theoretical mode, but they are limited.\n"
            "- Tangency and 'lies on' checks shown by the Query are numeric tests and require numeric coordinates (they are not produced symbolically by the engine unless recorded as constraints).\n"
            "- Virtual positions assigned to label-only points are UI-only and are not written back to the engine as coordinates.\n"
            "- Performance: this UI is meant for exploration and teaching. For large diagrams or many symbolic facts, the engine and UI may be slow; consider batching changes or increasing max inference rounds carefully.\n"
            "- Persistence: the UI does not automatically persist engine state to disk. Use 'Show JSON Snapshot' to copy a snapshot; add save/load features if you need persistence.\n\n"
        )
        txt.insert(tk.END, help_text)
        txt.configure(state=tk.DISABLED)
        btn = ttk.Button(dlg, text="Close", command=dlg.destroy)
        btn.pack(pady=(0, 8))
    def _on_clear(self) -> None:
        if messagebox.askyesno("Confirm", "Clear engine and remove all objects?"):
            self.engine = GeometryEngine()
            try:
                _register_default_rules(self.engine)
            except Exception:
                pass
            # preserve theoretical/symbolic flag
            try:
                self.engine.allow_symbolic = bool(self.theoretical_mode.get())
            except Exception:
                pass
            self._refresh_point_menus()
            self._refresh_objects_view()
            self._refresh_constraints_view()
            self._refresh_summary()
            try:
                self._refresh_layout_engine()
            except Exception:
                pass
    # ------------------------------------------------------------------
    # Refresh helpers
    # ------------------------------------------------------------------
    def _refresh_point_menus(self) -> None:
        pts = sorted(list(self.engine.points.keys()))
        def _reset_menu(menu: ttk.OptionMenu, var: tk.StringVar):
            menu["menu"].delete(0, "end")
            if not pts:
                var.set("")
            else:
                var.set(pts[0])
                for p in pts:
                    menu["menu"].add_command(label=p, command=tk._setit(var, p))
        
        _reset_menu(self.p1_menu, self.p1_choice)
        _reset_menu(self.p2_menu, self.p2_choice)
        _reset_menu(self.center_menu, self.center_choice)
        
        # Add quadrilateral vertex menus
        _reset_menu(self.quad_v1_menu, self.quad_v1_choice)
        _reset_menu(self.quad_v2_menu, self.quad_v2_choice)
        _reset_menu(self.quad_v3_menu, self.quad_v3_choice)
        _reset_menu(self.quad_v4_menu, self.quad_v4_choice)
        
        self._refresh_segment_line_menus()

    def _refresh_segment_line_menus(self) -> None:
        segs = sorted(list(self.engine.segments.keys()))
        lines = sorted(list(self.engine.lines.keys()))
        circs = sorted(list(self.engine.circles.keys()))
        pts = sorted(list(self.engine.points.keys()))
        def _reset(menu: ttk.OptionMenu, var: tk.StringVar, items: List[str]):
            menu["menu"].delete(0, "end")
            if not items:
                var.set("")
            else:
                var.set(items[0])
                for it in items:
                    menu["menu"].add_command(label=it, command=tk._setit(var, it))
        # segment selector remains segments only
        _reset(self.segment_menu, self.segment_choice, segs)
        # refresh regular polygon center menu if present
        try:
            _reset(self.reg_center_menu, self.center_choice, pts)
        except Exception:
            pass
    def _refresh_objects_view(self) -> None:
        out = []
        out.append("Points:")
        for k, p in sorted(self.engine.points.items()):
            coord = "" if (p.x is None or p.y is None) else f" = ({p.x}, {p.y})"
            out.append(f" - {k}{coord}")
        out.append("")
        out.append("Segments:")
        for k, s in sorted(self.engine.segments.items()):
            out.append(f" - {k}: {s.p1} - {s.p2}")
        out.append("")
        out.append("Lines:")
        for k, l in sorted(self.engine.lines.items()):
            pts = f"{l.p1} - {l.p2}" if l.p1 and l.p2 else "(coefficients)"
            out.append(f" - {k}: {pts}")
        out.append("")
        out.append("Circles:")
        for k, c in sorted(self.engine.circles.items()):
            r = f", r={c.radius}" if c.radius is not None else ""
            out.append(f" - {k}: center {c.center}{r}")
        out.append("")
        out.append("Quadrilaterals:")
        for k, q in sorted(self.engine.quadrilaterals.items()):
            verts = ", ".join(q.vertices) if q.vertices else "no vertices"
            out.append(f" - {k}: {verts}")
        self.objects_box.configure(state=tk.NORMAL)
        self.objects_box.delete(1.0, tk.END)
        self.objects_box.insert(tk.END, "\n".join(out))
        self.objects_box.configure(state=tk.DISABLED)
        self._draw_canvas()
    def _refresh_constraints_view(self) -> None:
        lines: List[str] = []
        for c in self.engine.constraints:
            lines.append(prettify_constraint(c))
        self.constraints_box.configure(state=tk.NORMAL)
        self.constraints_box.delete(1.0, tk.END)
        if lines:
            self.constraints_box.insert(tk.END, "\n".join(lines))
        else:
            self.constraints_box.insert(tk.END, "(none)")
        self.constraints_box.configure(state=tk.DISABLED)
    def _refresh_summary(self) -> None:
        base = self.engine.summarize()
        if self.theoretical_mode.get():
            base += " — THEORETICAL MODE"
        self.summary_label.configure(text=base)

    def _refresh_layout_engine(self) -> None:
        """Reload the LayoutEngine from the current GeometryEngine state.
        This prepares preview and solve operations. If no LayoutEngine is
        available (optional import failed), this is a no-op.
        """
        if getattr(self, 'layout', None) is None:
            return
        try:
            self.layout.load_from_engine(self.engine)
            # mark numeric points as fixed anchors
            for lbl, p in self.engine.points.items():
                if getattr(p, 'is_numeric', lambda: False)():
                    self.layout.set_fixed_point(lbl, float(getattr(p, 'x', 0.0)), float(getattr(p, 'y', 0.0)))
        except Exception:
            # best-effort; don't crash the UI if layout engine fails
            pass
        # update available materializations whenever the layout engine is refreshed
        try:
            self._update_materialize_options()
        except Exception:
            pass
    # ------------------------------------------------------------------
    # Canvas drawing
    # ------------------------------------------------------------------
    def _clear_canvas(self) -> None:
        self.canvas.delete("all")
    def _compute_view_transform(self, width: int, height: int, padding: int = 20):
        """Compute scale and offsets to map world coords to canvas coords."""
        xs = []
        ys = []
        for p in self.engine.points.values():
            if p.is_numeric():
                xs.append(p.x)
                ys.append(p.y)
        if not xs or not ys:
            minx, maxx, miny, maxy = -10.0, 10.0, -10.0, 10.0
        else:
            minx, maxx = min(xs), max(xs)
            miny, maxy = min(ys), max(ys)
            if abs(maxx - minx) < 1e-6:
                minx -= 1.0
                maxx += 1.0
            if abs(maxy - miny) < 1e-6:
                miny -= 1.0
                maxy += 1.0
        world_w = maxx - minx
        world_h = maxy - miny
        avail_w = max(width - 2 * padding, 10)
        avail_h = max(height - 2 * padding, 10)
        scale_x = avail_w / world_w
        scale_y = avail_h / world_h
        scale = min(scale_x, scale_y)
        x_off = minx
        y_off = miny
        return scale, x_off, y_off
    def _transform(
        self, x: float, y: float, scale: float, x_off: float, y_off: float, width: int, height: int, padding: int = 20
    ):
        cx = (x - x_off) * scale + padding
        cy = height - ((y - y_off) * scale + padding)
        return cx, cy
    def _draw_canvas(self) -> None:
        self._clear_canvas()
        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 200)
        # Ensure virtual positions exist for theoretical mode (for drawing only)
        self._ensure_virtual_positions()
        # If no explicit view transform has been set by pan/zoom, fit to view
        if self.view_scale is None:
            scale, x_off, y_off = self._compute_view_transform(w, h)
            self.view_scale, self.view_x_off, self.view_y_off = scale, x_off, y_off
        scale, x_off, y_off = self.view_scale, self.view_x_off, self.view_y_off
        # Graphing grid overlay (simple, pixel-based grid)
        try:
            if getattr(self, 'mode_var', None) and (self.mode_var.get() or '') == 'Graphing':
                grid_px = 50
                for gx in range(0, w, grid_px):
                    self.canvas.create_line(gx, 0, gx, h, fill="#f0f0f0")
                for gy in range(0, h, grid_px):
                    self.canvas.create_line(0, gy, w, gy, fill="#f0f0f0")
        except Exception:
            pass
        # draw segments
        for s in self.engine.segments.values():
            p1 = self.engine.find_point(s.p1)
            p2 = self.engine.find_point(s.p2)
            if p1 and p2:
                if p1.is_numeric() and p2.is_numeric():
                    x1w, y1w = p1.x, p1.y
                    x2w, y2w = p2.x, p2.y
                else:
                    # use virtual positions if numeric coords unavailable
                    x1w, y1w = self._virtual_positions.get(p1.label, (0.0, 0.0))
                    x2w, y2w = self._virtual_positions.get(p2.label, (0.0, 0.0))
                x1, y1 = self._transform(x1w, y1w, scale, x_off, y_off, w, h)
                x2, y2 = self._transform(x2w, y2w, scale, x_off, y_off, w, h)
                self.canvas.create_line(x1, y1, x2, y2, fill="#3333aa", width=2)
        # draw circles
        for c in self.engine.circles.values():
            center = self.engine.find_point(c.center)
            if center:
                if center.is_numeric() and c.radius is not None:
                    cxw, cyw = center.x, center.y
                    rpx = c.radius * scale
                else:
                    cxw, cyw = self._virtual_positions.get(center.label, (0.0, 0.0))
                    # If radius is unknown, draw a small placeholder circle
                    rpx = (c.radius * scale) if c.radius is not None else 20
                cx, cy = self._transform(cxw, cyw, scale, x_off, y_off, w, h)
                self.canvas.create_oval(cx - rpx, cy - rpx, cx + rpx, cy + rpx, outline="#aa3333")
        # draw quadrilaterals
        for q in self.engine.quadrilaterals.values():
            if len(q.vertices) == 4:
                points = [self.engine.find_point(v) for v in q.vertices]
                # Use numeric coords if available, otherwise virtual positions
                if all(p is not None for p in points):
                    coords = []
                    for p in points:
                        if p.is_numeric():
                            xw, yw = p.x, p.y
                        else:
                            xw, yw = self._virtual_positions.get(p.label, (0.0, 0.0))
                        x, y = self._transform(xw, yw, scale, x_off, y_off, w, h)
                        coords.extend([x, y])
                    # Close the quadrilateral by connecting back to first vertex
                    coords.extend([coords[0], coords[1]])
                    self.canvas.create_line(*coords, fill="#aa6600", width=2, smooth=False)
        # draw lines (as infinite lines)
        for l in self.engine.lines.values():
            if l.p1 and l.p2:
                p1 = self.engine.find_point(l.p1)
                p2 = self.engine.find_point(l.p2)
                if p1 and p2:
                    if p1.is_numeric() and p2.is_numeric():
                        x1, y1 = p1.x, p1.y
                        x2, y2 = p2.x, p2.y
                    else:
                        x1, y1 = self._virtual_positions.get(p1.label, (0.0, 0.0))
                        x2, y2 = self._virtual_positions.get(p2.label, (0.0, 0.0))
                    dx = x2 - x1
                    dy = y2 - y1
                    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
                        continue
                    t = 1e3
                    xa, ya = x1 - dx * t, y1 - dy * t
                    xb, yb = x1 + dx * t, y1 + dy * t
                    xa_c, ya_c = self._transform(xa, ya, scale, x_off, y_off, w, h)
                    xb_c, yb_c = self._transform(xb, yb, scale, x_off, y_off, w, h)
                    self.canvas.create_line(xa_c, ya_c, xb_c, yb_c, fill="#00aa00", dash=(4, 2))
        # draw points
        self._point_screen_positions.clear()
        for k, p in sorted(self.engine.points.items()):
            if p.is_numeric():
                xw, yw = p.x, p.y
            else:
                # prefer preview positions when present
                if self._preview_positions.get(p.label) is not None:
                    xw, yw = self._preview_positions.get(p.label)
                else:
                    xw, yw = self._virtual_positions.get(p.label, (0.0, 0.0))
            cx, cy = self._transform(xw, yw, scale, x_off, y_off, w, h)
            r = 4
            fill = "black"
            # If we're dragging this point, show bright/dull depending on validity
            if self._dragging_point == k:
                fill = "gold" if self._drag_valid else "#888888"
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fill, tags=(f"pt_{k}",))
            self.canvas.create_text(cx + 8, cy - 8, text=str(k), anchor=tk.NW, fill="#000000", tags=(f"lbl_{k}",))
            self._point_screen_positions[k] = (cx, cy)

    # ------------------------------------------------------------------
    # View / pan / zoom helpers
    def _ensure_virtual_positions(self) -> None:
        """Assign deterministic virtual positions for points missing numeric coords."""
        missing = [lbl for lbl, p in self.engine.points.items() if not p.is_numeric()]
        if not missing:
            return
        # Place missing points on a circle around the centroid of numeric points (or origin)
        num_pts = [p for p in self.engine.points.values() if p.is_numeric()]
        if num_pts:
            cx = sum(p.x for p in num_pts) / len(num_pts)
            cy = sum(p.y for p in num_pts) / len(num_pts)
            radius = max(10.0, max(math.hypot(p.x - cx, p.y - cy) for p in num_pts) + 20.0)
        else:
            cx, cy, radius = 0.0, 0.0, 50.0
        n = len(missing)
        for i, lbl in enumerate(sorted(missing)):
            ang = 2.0 * math.pi * i / max(n, 1)
            x = cx + radius * math.cos(ang)
            y = cy + radius * math.sin(ang)
            self._virtual_positions[lbl] = (x, y)

    def _fit_view(self) -> None:
        """Set the view transform to fit all (numeric + virtual) points into the canvas."""
        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 200)
        # Ensure virtual positions are present for theoretical points
        self._ensure_virtual_positions()
        xs = []
        ys = []
        for lbl, p in self.engine.points.items():
            if p.is_numeric():
                xs.append(p.x)
                ys.append(p.y)
            else:
                v = self._virtual_positions.get(lbl)
                if v:
                    xs.append(v[0])
                    ys.append(v[1])
        if not xs or not ys:
            self.view_scale, self.view_x_off, self.view_y_off = 1.0, -10.0, -10.0
            self._draw_canvas()
            return
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        if abs(maxx - minx) < 1e-6:
            minx -= 1.0
            maxx += 1.0
        if abs(maxy - miny) < 1e-6:
            miny -= 1.0
            maxy += 1.0
        world_w = maxx - minx
        world_h = maxy - miny
        padding = 20
        avail_w = max(w - 2 * padding, 10)
        avail_h = max(h - 2 * padding, 10)
        scale_x = avail_w / world_w
        scale_y = avail_h / world_h
        scale = min(scale_x, scale_y)
        self.view_scale = scale
        self.view_x_off = minx
        self.view_y_off = miny
        self._draw_canvas()

    def _on_canvas_press(self, event) -> None:
        # If theoretical mode is on, check for clicking a nearby point to drag
        if self.theoretical_mode.get():
            # ensure we have screen positions
            closest = None
            min_d = 1e9
            for lbl, (cx, cy) in self._point_screen_positions.items():
                dx = event.x - cx
                dy = event.y - cy
                d2 = dx * dx + dy * dy
                if d2 < min_d:
                    min_d = d2
                    closest = lbl
            if closest is not None and min_d <= (12 * 12):
                # start dragging this point
                self._dragging_point = closest
                p = self.engine.find_point(closest)
                self._drag_original_pos = (p.x if p else None, p.y if p else None)
                # initialize candidate pos to current world position
                if p and p.is_numeric():
                    self._drag_candidate_world = (p.x, p.y)
                else:
                    self._drag_candidate_world = self._virtual_positions.get(closest, (0.0, 0.0))
                # Evaluate validity for initial pos
                wx, wy = self._drag_candidate_world
                self._drag_valid = self._is_candidate_valid_for_point(closest, wx, wy)
                self._draw_canvas()
                return
        # Fallback: panning
        self._pan_last = (event.x, event.y)

    def _on_canvas_drag(self, event) -> None:
        # If dragging a point, update candidate position and validity
        if self._dragging_point is not None and self.view_scale is not None:
            wx, wy = self._screen_to_world(event.x, event.y)
            # choose best nearby candidate using layout sampling if available
            try:
                bx, by, best_ok = self._choose_best_candidate_near(self._dragging_point, wx, wy)
                self._drag_candidate_world = (bx, by)
                self._drag_valid = bool(best_ok)
            except Exception:
                self._drag_candidate_world = (wx, wy)
                self._drag_valid = self._is_candidate_valid_for_point(self._dragging_point, wx, wy)
            self._draw_canvas()
            return
        # Otherwise, panning
        if not self._pan_last or self.view_scale is None:
            return
        last_x, last_y = self._pan_last
        dx = event.x - last_x
        dy = event.y - last_y
        # update world offsets: moving mouse right should move view right (objects follow mouse)
        self.view_x_off -= dx / self.view_scale
        self.view_y_off += dy / self.view_scale
        self._pan_last = (event.x, event.y)
        self._draw_canvas()

    def _on_canvas_release(self, event) -> None:
        # If we were dragging a point, commit or revert
        if self._dragging_point is not None:
            lbl = self._dragging_point
            if self._drag_candidate_world and self._drag_valid:
                # Apply numeric coordinates to engine point
                p = self.engine.find_point(lbl)
                if p:
                    p.x, p.y = self._drag_candidate_world
            else:
                # revert: do nothing, keep original (no change)
                pass
            # clear drag state
            self._dragging_point = None
            self._drag_original_pos = None
            self._drag_candidate_world = None
            self._drag_valid = False
            # clear preview overlay
            self._preview_positions.clear()
            self._draw_canvas()
            return
        self._pan_last = None

    def _screen_to_world(self, sx: float, sy: float) -> Tuple[float, float]:
        """Convert canvas (screen) coords to world coordinates using current view transform."""
        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 200)
        padding = 20
        if self.view_scale is None:
            scale = 1.0
        else:
            scale = self.view_scale
        wx = self.view_x_off + (sx - padding) / scale
        wy = self.view_y_off + ((h - sy) - padding) / scale
        return wx, wy

    def _is_candidate_valid_for_point(self, label: str, xw: float, yw: float) -> bool:
        """Check whether placing point `label` at world coords (xw,yw) satisfies all positional constraints referencing it.
        This is a pragmatic validator: it handles common geometric constraints (on_circle, on_line, midpoint, intersection, segment_length, angle).
        If we cannot evaluate a constraint numerically we pessimistically return False for that constraint.
        """
        # Prefer using the LayoutEngine preview if available — it's more robust
        try:
            if getattr(self, 'layout', None) is not None:
                ok, residuals = self.layout.preview_point_move(label, (xw, yw), tol=1e-6)
                return bool(ok)
        except Exception:
            # fall back to conservative local checks below
            pass
        # Fallback: previous pragmatic validator (keeps existing behavior if layout is not available)
        tol = 1e-6
        # find constraints that mention this label
        for c in self.engine.constraints:
            if label not in json.dumps(c.data):
                continue
            t = c.type
            d = c.data or {}
            # on_circle: point must be at distance = radius from center
            if t == "on_circle":
                if d.get("point") != label:
                    continue
                circ = d.get("circle")
                circ_obj = self.engine.circles.get(circ)
                if not circ_obj:
                    return False
                center = self.engine.find_point(circ_obj.center)
                if not center or not center.is_numeric() or circ_obj.radius is None:
                    return False
                dist = math.hypot(xw - center.x, yw - center.y)
                if abs(dist - circ_obj.radius) > tol:
                    return False
            # on_line: point must be collinear with two points of the line
            elif t == "on_line":
                if d.get("point") != label:
                    continue
                line_lbl = d.get("line")
                lobj = self.engine.lines.get(line_lbl)
                if not lobj or not lobj.p1 or not lobj.p2:
                    return False
                p1 = self.engine.find_point(lobj.p1)
                p2 = self.engine.find_point(lobj.p2)
                if not p1 or not p2 or not p1.is_numeric() or not p2.is_numeric():
                    return False
                area2 = p1.x * (p2.y - yw) + p2.x * (yw - p1.y) + xw * (p1.y - p2.y)
                if abs(area2) > tol:
                    return False
            # midpoint: label must be midpoint of segment endpoints
            elif t == "midpoint":
                if d.get("point") != label:
                    continue
                seg = d.get("segment")
                s = self.engine.segments.get(seg)
                if not s:
                    return False
                pa = self.engine.find_point(s.p1)
                pb = self.engine.find_point(s.p2)
                if not pa or not pb or not pa.is_numeric() or not pb.is_numeric():
                    return False
                mx = (pa.x + pb.x) / 2.0
                my = (pa.y + pb.y) / 2.0
                if math.hypot(xw - mx, yw - my) > tol:
                    return False
            # intersection: point must lie on both objects (lines/circles)
            elif t == "intersection":
                objs = d.get("objects") or d.get("lines") or []
                for objlbl in objs:
                    if objlbl.startswith("l") and objlbl in self.engine.lines:
                        lobj = self.engine.lines.get(objlbl)
                        if not lobj or not lobj.p1 or not lobj.p2:
                            return False
                        p1 = self.engine.find_point(lobj.p1)
                        p2 = self.engine.find_point(lobj.p2)
                        if not p1 or not p2 or not p1.is_numeric() or not p2.is_numeric():
                            return False
                        area2 = p1.x * (p2.y - yw) + p2.x * (yw - p1.y) + xw * (p1.y - p2.y)
                        if abs(area2) > tol:
                            return False
                    if objlbl.startswith("c") and objlbl in self.engine.circles:
                        circ = self.engine.circles.get(objlbl)
                        center = self.engine.find_point(circ.center)
                        if not center or not center.is_numeric() or circ.radius is None:
                            return False
                        if abs(math.hypot(xw - center.x, yw - center.y) - circ.radius) > tol:
                            return False
            # segment_length: if this point is an endpoint, must satisfy distance to other endpoint
            elif t == "segment_length":
                seg = d.get("segment")
                val = d.get("value")
                s = self.engine.segments.get(seg)
                if not s:
                    continue
                other = None
                if s.p1 == label:
                    other = s.p2
                elif s.p2 == label:
                    other = s.p1
                if other:
                    pop = self.engine.find_point(other)
                    if not pop or not pop.is_numeric():
                        return False
                    try:
                        need = float(val)
                    except Exception:
                        return False
                    if abs(math.hypot(xw - pop.x, yw - pop.y) - need) > tol:
                        return False
            # angle_value: if this point participates and angle is numeric, ensure angle matches
            elif t == "angle":
                pts = d.get("points", [])
                deg = d.get("degrees")
                if len(pts) == 3 and deg is not None and label in pts:
                    A, B, C = pts
                    def coord(lbl2):
                        if lbl2 == label:
                            return (xw, yw)
                        p = self.engine.find_point(lbl2)
                        if not p or not p.is_numeric():
                            return None
                        return (p.x, p.y)
                    ca = coord(A)
                    cb = coord(B)
                    cc = coord(C)
                    if not ca or not cb or not cc:
                        return False
                    v1 = (ca[0] - cb[0], ca[1] - cb[1])
                    v2 = (cc[0] - cb[0], cc[1] - cb[1])
                    dot = v1[0] * v2[0] + v1[1] * v2[1]
                    n1 = math.hypot(v1[0], v1[1])
                    n2 = math.hypot(v2[0], v2[1])
                    if n1 == 0 or n2 == 0:
                        return False
                    ang = math.degrees(math.acos(max(-1.0, min(1.0, dot / (n1 * n2)))))
                    try:
                        need_ang = float(deg)
                    except Exception:
                        return False
                    if abs(ang - need_ang) > 1e-3:
                        return False
        return True

    def _score_candidate(self, label: str, xw: float, yw: float) -> Tuple[float,int]:
        """Return (score, satisfied_count) for candidate using layout.preview_point_move.
        Lower score is better (sum of residuals). If layout unavailable, fallback to binary valid/invalid score.
        """
        try:
            if getattr(self, 'layout', None) is not None:
                ok, residuals = self.layout.preview_point_move(label, (xw, yw), tol=1e-6)
                # sum residuals
                s = sum(float(v) for v in residuals.values()) if residuals else (0.0 if ok else 1e6)
                sat = sum(1 for v in residuals.values() if float(v) <= 1e-6) if residuals else (1 if ok else 0)
                return s, sat
        except Exception:
            pass
        # fallback: valid -> score 0, else large
        ok = self._is_candidate_valid_for_point(label, xw, yw)
        return (0.0, 1) if ok else (1e6, 0)

    def _choose_best_candidate_near(self, label: str, wx: float, wy: float, samples: int = 16) -> Tuple[float,float,bool]:
        """Sample locally around (wx,wy) to find best candidate position.
        Returns (best_x, best_y, is_good).
        Strategy: sample center plus concentric rings; pick minimal residual, break ties by satisfied_count.
        """
        # If preview positions exist for this label (from materialization preview), snap immediately.
        if self._preview_positions.get(label) is not None:
            px, py = self._preview_positions[label]
            return px, py, True
        # If the layout has a solved position for this label, prefer that as a snap target.
        try:
            if getattr(self, 'layout', None) is not None:
                lp = self.layout.get_positions().get(label)
                if lp and lp[0] is not None and lp[1] is not None:
                    return lp[0], lp[1], True
        except Exception:
            pass

        best = (wx, wy)
        best_score = 1e9
        best_sat = -1
        # sample radii (0, r, 2r) scaled by view_scale
        base_r = max(0.5 / (self.view_scale or 1.0), 0.1)
        radii = [0.0, base_r, base_r*2]
        for r in radii:
            for i in range(samples):
                ang = 2.0 * math.pi * i / samples
                cx = wx + r * math.cos(ang)
                cy = wy + r * math.sin(ang)
                score, sat = self._score_candidate(label, cx, cy)
                # prefer lower score, then higher sat
                if score < best_score or (abs(score - best_score) < 1e-9 and sat > best_sat):
                    best_score = score
                    best_sat = sat
                    best = (cx, cy)
        is_good = best_score < 1e-3 or best_sat > 0
        return best[0], best[1], is_good

    def _on_mousewheel(self, event) -> None:
        # Zoom around mouse cursor (Windows: event.delta in multiples of 120)
        if self.view_scale is None:
            return
        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 200)
        padding = 20
        # canvas coords
        cx = event.x
        cy = event.y
        # convert to world coords
        world_x = self.view_x_off + (cx - padding) / self.view_scale
        world_y = self.view_y_off + ((h - cy) - padding) / self.view_scale
        delta = getattr(event, "delta", 0)
        factor = 1.0 * (1.1 ** (delta / 120.0)) if delta else 1.0
        new_scale = max(1e-6, self.view_scale * factor)
        # update offsets so that world_x/world_y remain under cursor
        self.view_x_off = world_x - (cx - padding) / new_scale
        self.view_y_off = world_y - ((h - cy) - padding) / new_scale
        self.view_scale = new_scale
        self._draw_canvas()

    # ------------------------------------------------------------------
    # Query helpers
    def _on_query_object(self) -> None:
        name = self.query_var.get().strip()
        typ = (self.query_type_var.get() or "Point").strip()
        if not name:
            return
        name = name.strip()
        # Construct internal label based on chosen type
        target = name
        if typ == "Circle":
            # user types center label (e.g., E) -> circle label is cE
            if len(name) == 1:
                target = f"c{name}"
            else:
                target = name if name.startswith("c") else f"c{name}"
        elif typ == "Segment":
            # user types AB or A B or A,B -> normalize to sAB
            parts = [s for s in re.split('[,\\s]+', name) if s]
            if len(parts) == 1 and len(parts[0]) == 2:
                segname = parts[0]
            else:
                segname = ''.join(parts)
            target = segname if segname.startswith('s') else f"s{segname}"
        elif typ == "Line":
            parts = [s for s in re.split('[,\\s]+', name) if s]
            if len(parts) == 1 and len(parts[0]) == 2:
                linename = parts[0]
            else:
                linename = ''.join(parts)
            target = linename if linename.startswith('l') else f"l{linename}"
        elif typ == "Point":
            target = name
        elif typ == "Quadrilateral":
            # input ABCD -> quad_ABCD
            parts = [s for s in re.split('[,\\s]+', name) if s]
            if len(parts) == 1 and len(parts[0]) == 4:
                qn = parts[0]
            else:
                qn = ''.join(parts)
            target = qn if qn.startswith('quad_') else f"quad_{qn}"
        else:
            # Polygon or other: use as-is
            target = name

        lines: List[str] = []
        # Helper: add constraints mentioning label
        def related_constraints_for_label(lbl: str) -> List[str]:
            return [prettify_constraint(c) for c in self.engine.constraints if lbl in json.dumps(c.data)]

        # Point queries
        if typ == "Point":
            if target in self.engine.points:
                p = self.engine.points[target]
                coord = "unknown"
                if p.is_numeric():
                    coord = f"({p.x}, {p.y})"
                lines.append(f"Point {target}: {coord}")
                inc_segs = [k for k, s in self.engine.segments.items() if s.p1 == target or s.p2 == target]
                if inc_segs:
                    seg_entries = []
                    for segname in inc_segs:
                        segobj = self.engine.segments.get(segname)
                        seg_len = None
                        # numeric length if both endpoints numeric
                        if segobj:
                            pA = self.engine.find_point(segobj.p1)
                            pB = self.engine.find_point(segobj.p2)
                            if pA and pB and pA.is_numeric() and pB.is_numeric():
                                seg_len = math.hypot(pA.x - pB.x, pA.y - pB.y)
                        # check for given length constraint
                        given_len = None
                        for cc in self.engine.find_constraints(type="segment_length"):
                            if cc.data.get("segment") == segname:
                                given_len = cc.data.get("value")
                                break
                        entry = segname
                        details = []
                        if seg_len is not None:
                            details.append(f"len={seg_len:.6g}")
                        if given_len is not None:
                            details.append(f"given={given_len}")
                        if details:
                            entry = f"{segname} ({'; '.join(details)})"
                        seg_entries.append(entry)
                    lines.append(f" - Segments: {', '.join(seg_entries)}")
                inc_lines = [k for k, l in self.engine.lines.items() if l.p1 == target or l.p2 == target]
                if inc_lines:
                    lines.append(f" - Lines: {', '.join(inc_lines)}")
                inc_circs = [k for k, c in self.engine.circles.items() if c.center == target]
                if inc_circs:
                    lines.append(f" - Centers of circles: {', '.join(inc_circs)}")
                # explicit constraints mentioning the point
                related = related_constraints_for_label(target)
                if related:
                    lines.append(" - Constraints:")
                    for r in related:
                        lines.append(f"    {r}")
                # numeric membership tests: lies on circle
                if p.is_numeric():
                    for cname, circ in self.engine.circles.items():
                        center = self.engine.find_point(circ.center)
                        if center and center.is_numeric() and circ.radius is not None:
                            d = math.hypot(p.x - center.x, p.y - center.y)
                            if abs(d - circ.radius) < 1e-6:
                                lines.append(f" - {target} lies on circle {cname} (numeric)")
                # on_line via constraints or numeric collinearity
                for c in self.engine.find_constraints(type="on_line"):
                    if c.data.get('point') == target:
                        lines.append(f" - {target} lies on {c.data.get('line')} (constraint)")
                if p.is_numeric():
                    for lname, lobj in self.engine.lines.items():
                        if lobj.p1 and lobj.p2:
                            p1 = self.engine.find_point(lobj.p1)
                            p2 = self.engine.find_point(lobj.p2)
                            if p1 and p2 and p1.is_numeric() and p2.is_numeric():
                                area2 = p1.x * (p2.y - p.y) + p2.x * (p.y - p1.y) + p.x * (p1.y - p2.y)
                                if abs(area2) < 1e-6:
                                    lines.append(f" - {target} lies on line {lname} (numeric)")
            else:
                lines.append(f"Point {target} not found")

        # Segment queries
        elif typ == "Segment":
            if target in self.engine.segments:
                s = self.engine.segments[target]
                lines.append(f"Segment {target}: {s.p1} - {s.p2}")
                # numeric length
                p1 = self.engine.find_point(s.p1)
                p2 = self.engine.find_point(s.p2)
                if p1 and p2 and p1.is_numeric() and p2.is_numeric():
                    num_len = math.hypot(p1.x - p2.x, p1.y - p2.y)
                    lines.append(f" - Numeric length: {num_len:.6g}")
                # declared / given length facts
                for c in self.engine.find_constraints(type="segment_length"):
                    if c.data.get("segment") == target:
                        lines.append(f" - Given length: {c.data.get('value')} ({c.provenance})")
                # tangency tests: check each circle
                p1 = self.engine.find_point(s.p1)
                p2 = self.engine.find_point(s.p2)
                if p1 and p2 and p1.is_numeric() and p2.is_numeric():
                    x1, y1 = p1.x, p1.y
                    x2, y2 = p2.x, p2.y
                    # line coefficients for ax + by + c = 0
                    a = y2 - y1
                    b = -(x2 - x1)
                    ccoeff = (x2 - x1) * y1 - (y2 - y1) * x1
                    norm = math.hypot(a, b)
                    if norm == 0:
                        pass
                    else:
                        for cname, circ in self.engine.circles.items():
                            center = self.engine.find_point(circ.center)
                            if center and center.is_numeric() and circ.radius is not None:
                                # distance from center to line
                                dist = abs(a * center.x + b * center.y + ccoeff) / norm
                                if abs(dist - circ.radius) < 1e-6:
                                    lines.append(f" - {target} is tangent to {cname} (numeric)")
                                # also check if endpoints lie on circle
                                d1 = math.hypot(center.x - x1, center.y - y1)
                                d2 = math.hypot(center.x - x2, center.y - y2)
                                if abs(d1 - circ.radius) < 1e-6 or abs(d2 - circ.radius) < 1e-6:
                                    lines.append(f" - Endpoint lies on circle {cname} (numeric)")
                # constraints referencing segment
                related = related_constraints_for_label(target)
                if related:
                    lines.append(" - Constraints:")
                    for r in related:
                        lines.append(f"    {r}")
            else:
                lines.append(f"Segment {target} not found")

        # Line queries
        elif typ == "Line":
            if target in self.engine.lines:
                l = self.engine.lines[target]
                pts = f"{l.p1} - {l.p2}" if l.p1 and l.p2 else "(coefficients)"
                lines.append(f"Line {target}: {pts}")
                related = related_constraints_for_label(target)
                if related:
                    lines.append(" - Constraints:")
                    for r in related:
                        lines.append(f"    {r}")
            else:
                lines.append(f"Line {target} not found")

        # Circle queries
        elif typ == "Circle":
            if target in self.engine.circles:
                c = self.engine.circles[target]
                lines.append(f"Circle {target}: center={c.center}, radius={c.radius}")
                # list points known to lie on the circle (constraints + numeric)
                pts_on = [cc.data.get('point') for cc in self.engine.find_constraints(type='on_circle') if cc.data.get('circle') == target]
                if pts_on:
                    lines.append(f" - Points on circle (constraints): {', '.join(pts_on)}")
                # numeric detection
                center = self.engine.find_point(c.center)
                if center and center.is_numeric() and c.radius is not None:
                    for pname, p in self.engine.points.items():
                        if p.is_numeric():
                            d = math.hypot(p.x - center.x, p.y - center.y)
                            if abs(d - c.radius) < 1e-6 and pname not in pts_on:
                                lines.append(f" - {pname} lies on {target} (numeric)")
                # tangency with segments
                for sname, s in self.engine.segments.items():
                    p1 = self.engine.find_point(s.p1)
                    p2 = self.engine.find_point(s.p2)
                    if p1 and p2 and p1.is_numeric() and p2.is_numeric() and center and center.is_numeric() and c.radius is not None:
                        a = p2.y - p1.y
                        b = -(p2.x - p1.x)
                        ccoeff = (p2.x - p1.x) * p1.y - (p2.y - p1.y) * p1.x
                        norm = math.hypot(a, b)
                        if norm == 0:
                            continue
                        dist = abs(a * center.x + b * center.y + ccoeff) / norm
                        if abs(dist - c.radius) < 1e-6:
                            lines.append(f" - {sname} is tangent to {target} (numeric)")
                related = related_constraints_for_label(target)
                if related:
                    lines.append(" - Constraints:")
                    for r in related:
                        lines.append(f"    {r}")
            else:
                lines.append(f"Circle {target} not found")

        # Polygon / Quadrilateral / other
        # Triangle queries
        if typ == "Triangle":
            # normalize: user may type ABC -> tABC
            parts = [s for s in re.split('[,\s]+', name) if s]
            if len(parts) == 1 and len(parts[0]) == 3:
                tname = f"t{parts[0]}"
            else:
                tname = name if name.startswith("t") else f"t{name}"
            # try find triangle constraint
            tri_cons = [c for c in self.engine.constraints if c.type == "triangle" and (c.data.get("label") == tname or ''.join(c.data.get("vertices", [])) == (parts[0] if parts else name))]
            if tri_cons:
                c = tri_cons[0]
                verts = c.data.get("vertices", [])
                lines.append(f"Triangle {c.data.get('label')}: vertices = {', '.join(verts)}")
                # side lengths
                if len(verts) == 3:
                    A, B, C = verts
                    def maybe_len(u, v):
                        pu = self.engine.find_point(u)
                        pv = self.engine.find_point(v)
                        if pu and pv and pu.is_numeric() and pv.is_numeric():
                            return math.hypot(pu.x - pv.x, pu.y - pv.y)
                        return None
                    labs = [(A, B), (B, C), (C, A)]
                    for u, v in labs:
                        L = maybe_len(u, v)
                        if L is not None:
                            lines.append(f" - Side {u}{v} length: {L:.6g}")
                    # area if numeric
                    pA = self.engine.find_point(A)
                    pB = self.engine.find_point(B)
                    pC = self.engine.find_point(C)
                    if pA and pB and pC and pA.is_numeric() and pB.is_numeric() and pC.is_numeric():
                        area = abs((pA.x*(pB.y-pC.y) + pB.x*(pC.y-pA.y) + pC.x*(pA.y-pB.y)) / 2.0)
                        lines.append(f" - Area: {area:.6g}")
                related = related_constraints_for_label(tname)
                if related:
                    lines.append(" - Constraints:")
                    for r in related:
                        lines.append(f"    {r}")
            else:
                lines.append(f"Triangle {tname} not found")
        # Polygon / Quadrilateral / other
        else:
            found = False
            if target in self.engine.polygons:
                poly = self.engine.polygons[target]
                lines.append(f"Polygon {target}: vertices = {', '.join(poly.vertices)}")
                found = True
            if target in self.engine.quadrilaterals:
                quad = self.engine.quadrilaterals[target]
                lines.append(f"Quadrilateral {target}: vertices = {', '.join(quad.vertices)}")
                found = True
            related = related_constraints_for_label(target)
            if related:
                lines.append(" - Constraints:")
                for r in related:
                    lines.append(f"    {r}")
            if not found and not related:
                lines.append(f"Object {target} not found")

        self.query_box.configure(state=tk.NORMAL)
        self.query_box.delete(1.0, tk.END)
        self.query_box.insert(tk.END, "\n".join(lines) if lines else "(no facts)")
        self.query_box.configure(state=tk.DISABLED)
 
if __name__ == "__main__":
   app = AlphaHaydenApp()
   app.mainloop()