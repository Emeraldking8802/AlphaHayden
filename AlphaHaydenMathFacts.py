"""

AlphaHaydenMathFacts.py

A structured repository of core Euclidean geometry facts.

These are not executable rules; rather, they define the *mathematical facts*

and logical forms that a geometry engine may use. You will integrate these

into inference rules inside your own engine.

Each fact is stored as a dictionary describing:

- name:              A unique label

- type:              Category (angle, triangle, circle, parallel, etc.)

- given:             Pattern of prerequisites

- deduce:            Fact(s) that follow

- description:       Human meaning of the rule

"""

MATH_FACTS = [

    # ---------------------------------------------------------

    # FOUNDATIONS

    # ---------------------------------------------------------

    {

        "name": "angle_addition",

        "type": "angle_relation",

        "given": ["A,B,D are collinear", "C is any point"],

        "deduce": ["∠ABC + ∠CBD = 180°"],

        "description": "Linear pair angle sum is 180 degrees.",

    },

    {

        "name": "vertical_angles_equal",

        "type": "angle_relation",

        "given": ["Line AB intersects line CD"],

        "deduce": ["Vertical angles are equal"],

        "description": "Opposite angles at intersection are congruent.",

    },

    {

        "name": "collinearity_definition",

        "type": "collinearity",

        "given": ["A,B,C lie on same line"],

        "deduce": ["∠ABC = 180°"],

        "description": "Collinearity forms a straight angle.",

    },

    # ---------------------------------------------------------

    # PARALLEL LINES & ANGLES

    # ---------------------------------------------------------

    {

        "name": "parallel_corresponding_equal",

        "type": "parallel_angle",

        "given": ["l1 ∥ l2", "t is a transversal"],

        "deduce": ["Corresponding angles are equal"],

        "description": "Parallel lines give corresponding equal angles."

    },

    {

        "name": "parallel_alternate_interior_equal",

        "type": "parallel_angle",

        "given": ["l1 ∥ l2", "t intersects both"],

        "deduce": ["Alternate interior angles are equal"],

        "description": "Alternate interior angles are congruent."

    },

    {

        "name": "parallel_cointerior_sum",

        "type": "parallel_angle",

        "given": ["l1 ∥ l2", "t intersects both"],

        "deduce": ["Co-interior angles sum to 180°"],

        "description": "Interior same-side angles supplementary."

    },

    # ---------------------------------------------------------

    # TRIANGLES: CLASSIFICATIONS & BASIC FACTS

    # ---------------------------------------------------------

    {

        "name": "isosceles_base_angles",

        "type": "triangle",

        "given": ["AB = AC"],

        "deduce": ["∠ABC = ∠BCA"],

        "description": "In isosceles triangle, base angles are equal."

    },

    {

        "name": "isosceles_side_equal_from_angles",

        "type": "triangle",

        "given": ["∠ABC = ∠BCA"],

        "deduce": ["AB = AC"],

        "description": "Converse: equal angles imply equal opposite sides."

    },

    {

        "name": "sum_of_angles_triangle",

        "type": "triangle",

        "given": ["Triangle ABC"],

        "deduce": ["∠A + ∠B + ∠C = 180°"],

        "description": "Angle sum of triangle."

    },

    {

        "name": "exterior_angle_theorem",

        "type": "triangle",

        "given": ["Triangle ABC", "Extend BC to D"],

        "deduce": ["∠ACD = ∠A + ∠B"],

        "description": "Exterior angle equals sum of opposite interior angles."

    },

    # ---------------------------------------------------------

    # TRIANGLE CONGRUENCE

    # ---------------------------------------------------------

    {

        "name": "SSS_congruence",

        "type": "congruence",

        "given": ["AB = DE", "BC = EF", "CA = FD"],

        "deduce": ["△ABC ≡ △DEF"],

        "description": "Side-side-side congruence."

    },

    {

        "name": "SAS_congruence",

        "type": "congruence",

        "given": ["AB = DE", "BC = EF", "∠ABC = ∠DEF"],

        "deduce": ["△ABC ≡ △DEF"],

        "description": "Side-angle-side congruence."

    },

    {

        "name": "ASA_congruence",

        "type": "congruence",

        "given": ["∠A = ∠D", "∠B = ∠E", "AB = DE"],

        "deduce": ["△ABC ≡ △DEF"],

        "description": "Angle-side-angle congruence."

    },

    {

        "name": "AAS_congruence",

        "type": "congruence",

        "given": ["∠A = ∠D", "∠B = ∠E", "BC = EF"],

        "deduce": ["△ABC ≡ △DEF"],

        "description": "Angle-angle-side congruence."

    },

    # ---------------------------------------------------------

    # TRIANGLE SIMILARITY

    # ---------------------------------------------------------

    {

        "name": "AA_similarity",

        "type": "similarity",

        "given": ["∠A = ∠D", "∠B = ∠E"],

        "deduce": ["△ABC ~ △DEF"],

        "description": "Two equal angles give triangle similarity."

    },

    {

        "name": "SSS_similarity",

        "type": "similarity",

        "given": ["AB/DE = BC/EF = CA/FD"],

        "deduce": ["△ABC ~ △DEF"],

        "description": "Proportional corresponding sides imply similarity."

    },

    {

        "name": "SAS_similarity",

        "type": "similarity",

        "given": ["AB/DE = BC/EF", "∠ABC = ∠DEF"],

        "deduce": ["△ABC ~ △DEF"],

        "description": "Proportional sides with equal included angle."

    },

    # ---------------------------------------------------------

    # CIRCLES & ARCS

    # ---------------------------------------------------------

    {

        "name": "inscribed_angle_half_arc",

        "type": "circle",

        "given": ["A, B, C lie on circle", "Angle at point B"],

        "deduce": ["∠ABC = 1/2 arc(AC)"],

        "description": "Inscribed angle is half of its intercepted arc."

    },

    {

        "name": "inscribed_equal_arcs",

        "type": "circle",

        "given": ["Points A,B,C,D on circle", "arc(AC) = arc(BD)"],

        "deduce": ["∠ABC = ∠ABD"],

        "description": "Equal arcs give equal inscribed angles."

    },

    {

        "name": "cyclic_quadrilateral_opposite_angles",

        "type": "circle",

        "given": ["A,B,C,D lie on same circle"],

        "deduce": ["∠A + ∠C = 180°", "∠B + ∠D = 180°"],

        "description": "Opposite angles in cyclic quadrilateral sum to 180°."

    },

    {

        "name": "thales_theorem",

        "type": "circle",

        "given": ["AB is diameter of circle", "C on circle"],

        "deduce": ["∠ACB = 90°"],

        "description": "Angle in a semicircle is right angle."

    },

    # ---------------------------------------------------------

    # MIDPOINTS & SEGMENT FACTS

    # ---------------------------------------------------------

    {

        "name": "midpoint_definition",

        "type": "segment",

        "given": ["M is midpoint of AB"],

        "deduce": ["AM = MB"],

        "description": "Midpoint divides segment into equal halves."

    },

    {

        "name": "perpendicular_bisector",

        "type": "segment",

        "given": ["M midpoint of AB", "Line l ⟂ AB at M"],

        "deduce": ["l is perpendicular bisector of AB"],

        "description": "Midpoint + perpendicular → perpendicular bisector."

    },

    # ---------------------------------------------------------

    # QUADRILATERALS

    # ---------------------------------------------------------

    {

        "name": "parallelogram_opposite_sides_equal",

        "type": "quadrilateral",

        "given": ["AB ∥ CD", "BC ∥ AD"],

        "deduce": ["AB = CD", "BC = AD"],

        "description": "Opposite sides of parallelogram are equal."

    },

    {

        "name": "parallelogram_opposite_angles_equal",

        "type": "quadrilateral",

        "given": ["AB ∥ CD", "BC ∥ AD"],

        "deduce": ["∠A = ∠C", "∠B = ∠D"],

        "description": "Opposite angles equal in parallelogram."

    },

    {

        "name": "rectangle_right_angles",

        "type": "quadrilateral",

        "given": ["AB ∥ CD", "BC ∥ AD", "∠A = 90°"],

        "deduce": ["All angles = 90°"],

        "description": "One right angle in parallelogram ⇒ all right angles."

    },

    {

        "name": "rhombus_equal_sides",

        "type": "quadrilateral",

        "given": ["AB = BC = CD = DA"],

        "deduce": ["Diagonals perpendicular"],

        "description": "All sides equal ⇒ diagonals perpendicular."

    },

    {

        "name": "square_characterization",

        "type": "quadrilateral",

        "given": ["All sides equal", "All angles 90°"],

        "deduce": ["Is a square"],

        "description": "Rhombus + rectangle ⇒ square."

    },

    {

        "name": "trapezoid_one_pair_parallel",

        "type": "quadrilateral",

        "given": ["AB ∥ CD"],

        "deduce": ["ABCD is trapezoid"],

        "description": "One pair of parallel sides defines a trapezoid."

    },

    # ---------------------------------------------------------

    # RATIOS & PROPORTIONS

    # ---------------------------------------------------------

    {

        "name": "midpoint_triangle_ratio",

        "type": "triangle_ratio",

        "given": ["M midpoint of AB"],

        "deduce": ["AM/MB = 1"],

        "description": "Midpoint splits segment in 1:1."

    },

    {

        "name": "similar_triangle_ratio",

        "type": "ratio",

        "given": ["△ABC ~ △DEF"],

        "deduce": ["AB/DE = BC/EF = CA/FD"],

        "description": "Corresponding sides of similar triangles proportional."

    },

    # ---------------------------------------------------------

    # PERPENDICULAR & COLLINEAR CONDITIONS

    # ---------------------------------------------------------

    {

        "name": "perpendicular_right_angle",

        "type": "perpendicular",

        "given": ["AB ⟂ CD"],

        "deduce": ["Angle formed = 90°"],

        "description": "Perpendicular lines create right angle."

    },

    {

        "name": "three_point_collinearity",

        "type": "collinearity",

        "given": ["A,B,C are collinear"],

        "deduce": ["Slope AB = slope BC"],

        "description": "Collinear points have proportional direction vectors."

    },

    # ---------------------------------------------------------

    # ADVANCED TRIANGLE FACTS

    # ---------------------------------------------------------

    {
        "name": "altitudes_concurrent_orthocenter",
        "type": "triangle_center",
        "given": ["Triangle ABC"],
        "deduce": ["Altitudes concur at orthocenter H"],
        "description": "The three altitudes of a triangle meet at the orthocenter.",
    },

    {
        "name": "circumcenter_equidistant",
        "type": "triangle_center",
        "given": ["Triangle ABC"],
        "deduce": ["Circumcenter O equidistant from A,B,C"],
        "description": "Circumcenter is center of circumcircle; OA=OB=OC.",
    },

    {
        "name": "incenter_equidistant_sides",
        "type": "triangle_center",
        "given": ["Triangle ABC"],
        "deduce": ["Incenter I equidistant from sides AB,BC,CA"],
        "description": "Incenter is center of incircle and is equidistant from triangle sides.",
    },

    {
        "name": "nine_point_circle",
        "type": "triangle",
        "given": ["Triangle ABC"],
        "deduce": ["Midpoints, feet of altitudes, and midpoints of AH,BH,CH are concyclic"],
        "description": "The nine-point circle passes through midpoints, feet of altitudes, and midpoints of segments from orthocenter to vertices.",
    },

    {
        "name": "euler_line",
        "type": "triangle_center",
        "given": ["Triangle ABC"],
        "deduce": ["Orthocenter, circumcenter, centroid are collinear"],
        "description": "Euler line passes through centroid (G), circumcenter (O), orthocenter (H) with GH = 2*GO.",
    },

    {
        "name": "stewarts_theorem",
        "type": "segment_relation",
        "given": ["In triangle ABC, point D on BC splits into BD=m, DC=n"],
        "deduce": ["AB^2 * n + AC^2 * m = (m+n)(AD^2 + m*n)"],
        "description": "Stewart's theorem relating cevian lengths to side lengths.",
    },

    {
        "name": "median_length_formula",
        "type": "triangle",
        "given": ["Triangle ABC, median from A length m_a"],
        "deduce": ["m_a^2 = (2b^2 + 2c^2 - a^2)/4"],
        "description": "Formula for length of a median in terms of side lengths.",
    },

    {
        "name": "triangle_inequality",
        "type": "triangle_inequality",
        "given": ["Triangle ABC"],
        "deduce": ["AB + BC > AC", "BC + CA > AB", "CA + AB > BC"],
        "description": "Sum of lengths of any two sides of a triangle is greater than the third.",
    },

    {
        "name": "law_of_sines",
        "type": "trigonometry",
        "given": ["Triangle ABC"],
        "deduce": ["AB/sin(C) = BC/sin(A) = CA/sin(B) = 2R"],
        "description": "Law of sines relating sides and circumradius R.",
    },

    {
        "name": "law_of_cosines",
        "type": "trigonometry",
        "given": ["Triangle ABC"],
        "deduce": ["a^2 = b^2 + c^2 - 2bc*cos(A)"],
        "description": "Generalization of Pythagorean theorem for any triangle.",
    },

    {
        "name": "heron_formula",
        "type": "area",
        "given": ["Triangle with sides a,b,c"],
        "deduce": ["s=(a+b+c)/2", "Area = sqrt(s(s-a)(s-b)(s-c))"],
        "description": "Heron's formula computes triangle area from its side lengths.",
    },

    # ---------------------------------------------------------

    # CIRCLE & ARC ADVANCED

    # ---------------------------------------------------------

    {
        "name": "power_of_a_point_tangent",
        "type": "circle_power",
        "given": ["Point P outside circle, PT tangent"],
        "deduce": ["PT^2 = PA * PB for secant PAB"],
        "description": "Tangent-secant power relation for a point external to a circle.",
    },

    {
        "name": "internal_secant_product",
        "type": "circle_power",
        "given": ["Two secants from external point P: PAB and PCD"],
        "deduce": ["PA * PB = PC * PD"],
        "description": "Products of external and whole secant segments equal.",
    },

    {
        "name": "inscribed_angle_subtends_arc",
        "type": "circle",
        "given": ["Inscribed angle A subtends arc BC"],
        "deduce": ["angle(A) = 1/2 arc(BC)"],
        "description": "Inscribed angles measure half their intercepted arcs.",
    },

    {
        "name": "chord_perpendicular_bisector",
        "type": "circle",
        "given": ["Chord AB in circle, line through center O"],
        "deduce": ["Perpendicular from O bisects chord AB"],
        "description": "Radius to midpoint of chord is perpendicular and bisects the chord.",
    },

    {
        "name": "ptolemy_theorem",
        "type": "cyclic_quadrilateral",
        "given": ["Quadrilateral ABCD is cyclic"],
        "deduce": ["AC * BD = AB * CD + BC * AD"],
        "description": "Ptolemy's relation for cyclic quadrilaterals.",
    },

    {
        "name": "brahmagupta_area",
        "type": "cyclic_quadrilateral",
        "given": ["Cyclic quadrilateral with sides a,b,c,d"],
        "deduce": ["s=(a+b+c+d)/2", "Area = sqrt((s-a)(s-b)(s-c)(s-d))"],
        "description": "Area formula for cyclic quadrilateral (Brahmagupta).",
    },

    # ---------------------------------------------------------

    # POLYGON FACTS

    # ---------------------------------------------------------

    {
        "name": "sum_interior_angles_polygon",
        "type": "polygon",
        "given": ["n-sided polygon"],
        "deduce": ["Sum of interior angles = (n-2)*180"],
        "description": "Interior angle sum formula for polygons.",
    },

    {
        "name": "regular_polygon_central_angle",
        "type": "polygon",
        "given": ["Regular n-gon"],
        "deduce": ["Central angle = 360/n"],
        "description": "Central angle measure for a regular polygon.",
    },

    # ---------------------------------------------------------

    # COORDINATE GEOMETRY

    # ---------------------------------------------------------

    {
        "name": "line_intersection",
        "type": "coordinate",
        "given": ["Two non-parallel lines defined by equations"],
        "deduce": ["Unique intersection point (x,y) solves both equations"],
        "description": "Two non-parallel lines intersect at exactly one point.",
    },

    {
        "name": "circle_equation",
        "type": "coordinate",
        "given": ["Circle center (h,k) radius r"],
        "deduce": ["(x-h)^2 + (y-k)^2 = r^2"],
        "description": "Standard form equation of a circle in Cartesian coordinates.",
    },

    {
        "name": "area_by_determinant",
        "type": "area_coordinate",
        "given": ["Polygon vertices listed in order"],
        "deduce": ["Area = 1/2 |sum(x_i*y_{i+1} - x_{i+1}*y_i)|"],
        "description": "Shoelace formula computes polygon area from coordinates.",
    },

    # ---------------------------------------------------------

    # TRIGONOMETRIC & METRIC IDENTITIES

    # ---------------------------------------------------------

    {
        "name": "cosine_rule_rearranged",
        "type": "trigonometry",
        "given": ["Triangle ABC"],
        "deduce": ["cos(A) = (b^2 + c^2 - a^2)/(2bc)"],
        "description": "Cosine expressed in terms of side lengths.",
    },

    {
        "name": "sine_area_formula",
        "type": "area",
        "given": ["Triangle ABC"],
        "deduce": ["Area = (1/2) * b * c * sin(A)"],
        "description": "Area using two sides and included angle.",
    },

    # ---------------------------------------------------------

    # CONCURRENCY & COLLINEARITY THEOREMS

    # ---------------------------------------------------------

    {
        "name": "ceva_sufficient_condition",
        "type": "concurrency",
        "given": ["Points D,E,F on BC,CA,AB"],
        "deduce": ["(BD/DC)*(CE/EA)*(AF/FB) = 1 implies AD,BE,CF concurrent"],
        "description": "Ceva's theorem gives condition for concurrency of cevians.",
    },

    {
        "name": "menelaus_sufficient_condition",
        "type": "collinearity",
        "given": ["Line intersects extended triangle sides at X,Y,Z"],
        "deduce": ["(AX/XB)*(BY/YC)*(CZ/ZA) = -1 implies collinearity"],
        "description": "Menelaus' theorem provides collinearity condition.",
    },

    # ---------------------------------------------------------

    # FINISH: additional small helpers and known results

    # ---------------------------------------------------------

    {
        "name": "pascals_theorem_note",
        "type": "projective",
        "given": ["Six points on conic, taken in order"],
        "deduce": ["Three intersection points of opposite sides are collinear"],
        "description": "Pascal's theorem for hexagon inscribed in a conic (informational).",
    },

    {
        "name": "brianchons_theorem_note",
        "type": "projective",
        "given": ["Hexagon circumscribed about conic"],
        "deduce": ["Main diagonals are concurrent"],
        "description": "Dual of Pascal (Brianchon's theorem).",
    },

    # ---------------------------------------------------------
    # EXPLICIT PYTHAGOREAN & RIGHT-TRIANGLE FACTS
    # ---------------------------------------------------------

    {
        "name": "pythagorean_theorem",
        "type": "triangle_metric",
        "given": ["Triangle ABC is right-angled at B"],
        "deduce": ["AC^2 = AB^2 + BC^2"],
        "description": "In a right triangle, the square of the hypotenuse equals sum of squares of legs.",
    },

    {
        "name": "pythagorean_converse",
        "type": "triangle_metric",
        "given": ["Triangle ABC with AC^2 = AB^2 + BC^2"],
        "deduce": ["Triangle ABC is right-angled at B"],
        "description": "Converse of Pythagorean theorem: if squares satisfy relation then triangle is right.",
    },

    {
        "name": "30_60_90_ratios",
        "type": "right_triangle",
        "given": ["Triangle ABC is right-angled at A and ∠B = 30°"],
        "deduce": ["Opposite the 30° angle is side of length k, opposite 60° is k*√3, hypotenuse = 2k"],
        "description": "Standard ratios for 30-60-90 special right triangle.",
    },

    {
        "name": "special_3_4_5",
        "type": "integer_triangle",
        "given": ["Triangle ABC with AB=3, BC=4, AC=5"],
        "deduce": ["Triangle ABC is right-angled at B"],
        "description": "3-4-5 integer right triangle example (Pythagorean triple).",
    },

]
 