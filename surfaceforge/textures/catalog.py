# SPDX-License-Identifier: GPL-3.0-or-later
"""Built-in 42+ procedural texture catalog across 6 categories and runtime pack registry."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ParamSpec:
    """Semantic parameter exposed on a procedural texture preset (2-6 per preset)."""

    name: str
    label: str
    default: float
    min_val: float
    max_val: float
    description: str = ""


@dataclass(frozen=True)
class TexturePreset:
    """Declarative specification for a built-in procedural preset or Texture Pack entry."""

    id: str
    name: str
    category: str
    description: str
    generator: str
    default_projection: str = "TRIPLANAR"
    default_depth_mm: float = 0.30
    default_scale_mm: float = 4.0
    recommended_profiles: tuple[str, ...] = ("FDM_STANDARD", "RESIN_SLA")
    tags: tuple[str, ...] = ()
    params: tuple[ParamSpec, ...] = ()
    thumbnail: str = ""
    source_type: str = "procedural"
    heightmap_file: str = ""
    pack_id: str = "surfaceforge-core"
    extra_params: dict[str, float | int | bool | str] = field(default_factory=dict)


def _p(
    name: str,
    label: str,
    default: float,
    min_val: float = 0.0,
    max_val: float = 1.0,
    desc: str = "",
) -> ParamSpec:
    return ParamSpec(
        name=name,
        label=label,
        default=default,
        min_val=min_val,
        max_val=max_val,
        description=desc,
    )


BUILTIN_PRESETS: tuple[TexturePreset, ...] = (
    # =========================================================================
    # 1. FABRICS (8)
    # =========================================================================
    TexturePreset(
        id="plain_linen_weave",
        name="Plain Linen Weave",
        category="fabrics",
        description="Crisp over-under woven linen threads ideal for miniature cloaks and fabric grips.",
        generator="weave",
        default_projection="TRIPLANAR",
        default_depth_mm=0.14,
        default_scale_mm=2.4,
        recommended_profiles=("FDM_FINE", "RESIN_SLA"),
        tags=("linen", "cloth", "weave", "textile"),
        params=(
            _p("density", "Thread Density", 2.0, 0.5, 8.0, "Warp/weft repeat density"),
            _p("thread_width", "Thread Thickness", 0.55, 0.2, 0.9, "Thread fill ratio"),
            _p("micro_slub", "Fiber Slub", 0.15, 0.0, 1.0, "Natural organic thread irregularity"),
        ),
    ),
    TexturePreset(
        id="denim_twill",
        name="Denim Twill",
        category="fabrics",
        description="Diagonal 2/1 twill weave characteristic of heavy denim and canvas trousers.",
        generator="twill",
        default_projection="TRIPLANAR",
        default_depth_mm=0.15,
        default_scale_mm=2.5,
        recommended_profiles=("FDM_FINE", "RESIN_SLA"),
        tags=("denim", "twill", "diagonal", "cloth"),
        params=(
            _p("density", "Rib Density", 3.0, 0.5, 10.0, "Diagonal twill spacing"),
            _p("angle_deg", "Twill Angle", 45.0, 15.0, 75.0, "Diagonal weave angle in degrees"),
            _p("roughness", "Weave Grit", 0.25, 0.0, 1.0, "Subtle yarn surface roughness"),
        ),
    ),
    TexturePreset(
        id="canvas_coarse",
        name="Canvas Coarse",
        category="fabrics",
        description="Heavy-duty basketweave duck canvas with pronounced thread intersections.",
        generator="weave",
        default_projection="TRIPLANAR",
        default_depth_mm=0.22,
        default_scale_mm=3.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("canvas", "heavy", "backpack", "tent"),
        params=(
            _p("density", "Weave Density", 1.5, 0.5, 6.0, "Coarse basketweave frequency"),
            _p("thread_width", "Yarn Thickness", 0.65, 0.3, 0.95, "Yarn thickness ratio"),
            _p("micro_slub", "Coarse Fiber", 0.30, 0.0, 1.0, "Surface fiber noise"),
        ),
    ),
    TexturePreset(
        id="knit_sweater",
        name="Knit Sweater",
        category="fabrics",
        description="Interlocking V-shaped knitted wool loops for cozy props and figurines.",
        generator="knit",
        default_projection="TRIPLANAR",
        default_depth_mm=0.25,
        default_scale_mm=4.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("knit", "wool", "sweater", "stitch"),
        params=(
            _p("density", "Stitch Density", 1.5, 0.5, 6.0, "Knit stitch frequency"),
            _p("loop_depth", "Loop Contrast", 0.70, 0.1, 1.0, "Sharpness of V-loop ridges"),
            _p("fuzz", "Wool Fuzz", 0.18, 0.0, 1.0, "Soft fiber fuzz"),
        ),
    ),
    TexturePreset(
        id="carbon_fiber_weave",
        name="Carbon Fiber Weave",
        category="fabrics",
        description="Technical 2x2 twill carbon fiber weave for RC parts, drones, and enclosures.",
        generator="twill",
        default_projection="TRIPLANAR",
        default_depth_mm=0.18,
        default_scale_mm=4.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("carbon", "twill", "tech", "enclosure"),
        params=(
            _p("density", "Tow Density", 2.0, 0.5, 8.0, "Carbon tow repeat frequency"),
            _p("angle_deg", "Weave Angle", 45.0, 20.0, 70.0, "Twill offset angle"),
            _p("roughness", "Micro Sheen", 0.05, 0.0, 0.5, "Surface noise amount"),
        ),
    ),
    TexturePreset(
        id="burlap_jute",
        name="Burlap / Jute",
        category="fabrics",
        description="Loose rustic burlap weave with irregular spacing and frayed fibers.",
        generator="weave",
        default_projection="TRIPLANAR",
        default_depth_mm=0.28,
        default_scale_mm=4.8,
        recommended_profiles=("FDM_STANDARD", "RESIN_SLA"),
        tags=("burlap", "jute", "sack", "rustic"),
        params=(
            _p("density", "Mesh Density", 1.2, 0.4, 5.0, "Open weave density"),
            _p("thread_width", "Cord Width", 0.42, 0.2, 0.8, "Loose thread width"),
            _p("micro_slub", "Jute Irregularity", 0.45, 0.0, 1.0, "Organic distortion"),
        ),
    ),
    TexturePreset(
        id="microfiber_felt",
        name="Microfiber Felt",
        category="fabrics",
        description="Soft directional matte felt texture for plush surfaces and grip liners.",
        generator="fuzzy_directional",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.14,
        default_scale_mm=2.5,
        recommended_profiles=("FDM_FINE", "RESIN_SLA"),
        tags=("felt", "matte", "soft", "velvet"),
        params=(
            _p("density", "Fiber Density", 4.0, 1.0, 12.0, "Fine fiber frequency"),
            _p("stretch", "Fiber Length", 2.5, 1.0, 8.0, "Directional fiber stretch"),
            _p("roughness", "Matte Roughness", 0.70, 0.2, 1.0, "Multi-octave roughness"),
        ),
    ),
    TexturePreset(
        id="quilted_diamond",
        name="Quilted Diamond",
        category="fabrics",
        description="Padded diamond-stitched upholstery pattern for armor padding and pouches.",
        generator="quilted_diamond",
        default_projection="TRIPLANAR",
        default_depth_mm=0.40,
        default_scale_mm=8.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("quilt", "padded", "diamond", "leather"),
        params=(
            _p("density", "Cell Density", 1.0, 0.3, 5.0, "Diamond repeat frequency"),
            _p("pillow", "Puffiness", 0.65, 0.1, 1.0, "Pillow dome rounding"),
            _p("seam_width", "Seam Crease", 0.15, 0.02, 0.45, "Stitch groove width"),
        ),
    ),
    # =========================================================================
    # 2. WOOD & ORGANIC (8)
    # =========================================================================
    TexturePreset(
        id="wood_grain_fine",
        name="Wood Grain Fine",
        category="wood_organic",
        description="Continuous 3D timber grain with annual rings and fine wood fibers.",
        generator="wood_grain",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.25,
        default_scale_mm=12.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("wood", "timber", "grain", "organic"),
        params=(
            _p("ring_density", "Ring Frequency", 2.5, 0.5, 10.0, "Growth ring spacing"),
            _p("distortion", "Knot Warp", 1.8, 0.0, 6.0, "Organic grain waviness"),
            _p("stretch", "Grain Elongation", 4.0, 1.0, 12.0, "Axial fiber stretch"),
        ),
    ),
    TexturePreset(
        id="rough_bark",
        name="Rough Bark",
        category="wood_organic",
        description="Deeply fissured vertical tree bark for bases, terrain, and natural props.",
        generator="bark",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.55,
        default_scale_mm=10.0,
        recommended_profiles=("FDM_STANDARD", "RESIN_SLA"),
        tags=("bark", "tree", "terrain", "organic"),
        params=(
            _p("fissure_density", "Fissure Density", 2.0, 0.5, 8.0, "Vertical ridge frequency"),
            _p("stretch", "Vertical Stretch", 4.5, 1.0, 10.0, "Bark furrow elongation"),
            _p("roughness", "Crumbly Detail", 0.75, 0.2, 1.0, "Fine bark surface grit"),
        ),
    ),
    TexturePreset(
        id="driftwood",
        name="Driftwood",
        category="wood_organic",
        description="Weathered sun-bleached wood ridges eroded along directional grain lines.",
        generator="driftwood",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.38,
        default_scale_mm=14.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE"),
        tags=("driftwood", "weathered", "plank", "wood"),
        params=(
            _p("density", "Ridge Density", 2.0, 0.5, 8.0, "Eroded ridge spacing"),
            _p("erosion", "Erosion Warp", 2.4, 0.2, 6.0, "Weathered grain distortion"),
            _p("stretch", "Grain Stretch", 5.0, 1.5, 12.0, "Longitudinal stretch"),
        ),
    ),
    TexturePreset(
        id="pebbled_leather",
        name="Pebbled Leather",
        category="wood_organic",
        description="Classic full-grain pebbled leather cells for grips, holsters, and miniatures.",
        generator="pebbled_leather",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.18,
        default_scale_mm=2.8,
        recommended_profiles=("FDM_FINE", "RESIN_SLA"),
        tags=("leather", "pebble", "grip", "organic"),
        params=(
            _p("density", "Cell Density", 2.2, 0.5, 8.0, "Leather pebble frequency"),
            _p("randomness", "Cell Irregularity", 0.85, 0.0, 1.0, "Voronoi jitter"),
            _p("crease_sharpness", "Crease Depth", 0.65, 0.1, 1.0, "Tightness of grain valleys"),
        ),
    ),
    TexturePreset(
        id="reptile_dragon_scales",
        name="Reptile / Dragon Scales",
        category="wood_organic",
        description="Overlapping directional scales suited for creatures, armor, and fantasy vases.",
        generator="scales",
        default_projection="TRIPLANAR",
        default_depth_mm=0.35,
        default_scale_mm=6.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("scales", "dragon", "reptile", "fantasy"),
        params=(
            _p("density", "Scale Density", 1.5, 0.4, 6.0, "Scale count per unit"),
            _p("randomness", "Natural Variation", 0.35, 0.0, 1.0, "Scale size randomness"),
            _p("ridge", "Scale Sharpness", 0.70, 0.1, 1.0, "Tip bevel contrast"),
        ),
    ),
    TexturePreset(
        id="coral_reaction_diffusion",
        name="Coral / Reaction-Diffusion",
        category="wood_organic",
        description="Labyrinthine brain-coral folds for artistic planters, lamps, and organic art.",
        generator="coral",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.45,
        default_scale_mm=8.0,
        recommended_profiles=("FDM_STANDARD", "RESIN_SLA"),
        tags=("coral", "turing", "organic", "vase"),
        params=(
            _p("density", "Fold Frequency", 1.8, 0.5, 6.0, "Turing ridge scale"),
            _p("warp", "Labyrinth Warp", 2.5, 0.2, 6.0, "Maze fold distortion"),
            _p("ridge_width", "Ridge Contrast", 0.65, 0.1, 1.0, "Ridge vs valley balance"),
        ),
    ),
    TexturePreset(
        id="organic_cell_voronoi",
        name="Organic Cell / Voronoi Skin",
        category="wood_organic",
        description="Smooth cellular organic domes reminiscent of chitin, sponge, or alien skin.",
        generator="voronoi_organic",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.30,
        default_scale_mm=5.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("cell", "voronoi", "skin", "alien"),
        params=(
            _p("density", "Cell Density", 1.6, 0.4, 6.0, "Cell repeat frequency"),
            _p("randomness", "Cell Randomness", 0.90, 0.0, 1.0, "Voronoi cell irregularity"),
            _p("smoothness", "Dome Smoothness", 0.45, 0.0, 1.0, "Smooth F1 cell rounding"),
        ),
    ),
    TexturePreset(
        id="hammered_bone",
        name="Hammered Bone",
        category="wood_organic",
        description="Irregular dimpled facets simulating carved bone, antler, or hammered metal.",
        generator="hammered",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.25,
        default_scale_mm=6.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("bone", "hammered", "carved", "facet"),
        params=(
            _p("density", "Indent Density", 1.8, 0.5, 6.0, "Hammered facet size"),
            _p("randomness", "Facet Irregularity", 0.75, 0.0, 1.0, "Cell shape randomness"),
            _p("micro_grain", "Bone Striation", 0.25, 0.0, 1.0, "Fine directional streaks"),
        ),
    ),
    # =========================================================================
    # 3. INDUSTRIAL & GRIP (8)
    # =========================================================================
    TexturePreset(
        id="diamond_knurling",
        name="Diamond Knurling",
        category="industrial_grip",
        description="Precision 45-degree diamond knurling for tool handles, knobs, and ergonomic grips.",
        generator="knurling_diamond",
        default_projection="TRIPLANAR",
        default_depth_mm=0.40,
        default_scale_mm=3.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("knurling", "diamond", "grip", "handle"),
        params=(
            _p("density", "Pitch Density", 1.0, 0.3, 5.0, "Knurl diamond frequency"),
            _p("angle_deg", "Cross Angle", 45.0, 20.0, 75.0, "Diagonal groove angle"),
            _p("groove_width", "Groove Sharpness", 0.40, 0.1, 0.85, "Valley vs pyramid plateau"),
        ),
    ),
    TexturePreset(
        id="straight_knurling",
        name="Straight Knurling",
        category="industrial_grip",
        description="Linear axial ridges for thumbwheels, dials, and cylindrical mechanical grips.",
        generator="knurling_straight",
        default_projection="CYLINDRICAL",
        default_depth_mm=0.35,
        default_scale_mm=2.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE"),
        tags=("knurling", "straight", "knob", "dial"),
        params=(
            _p("density", "Tooth Density", 1.5, 0.4, 8.0, "Linear ridge frequency"),
            _p("angle_deg", "Ridge Angle", 0.0, -45.0, 45.0, "Helical tilt angle"),
            _p("groove_width", "Ridge Flatness", 0.45, 0.1, 0.9, "Crest-to-valley ratio"),
        ),
    ),
    TexturePreset(
        id="hexagon_grip",
        name="Hexagon Grip",
        category="industrial_grip",
        description="Tactile hexagonal cells engineered for high-traction handles and cases.",
        generator="hex_cells",
        default_projection="TRIPLANAR",
        default_depth_mm=0.35,
        default_scale_mm=4.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("hex", "grip", "tactical", "case"),
        params=(
            _p("density", "Hex Density", 1.4, 0.4, 6.0, "Hexagon repeat density"),
            _p("gap_width", "Channel Width", 0.25, 0.05, 0.65, "Gap between raised hexes"),
            _p("bevel", "Edge Bevel", 0.50, 0.05, 1.0, "Wall slope softness"),
        ),
    ),
    TexturePreset(
        id="micro_dimples",
        name="Micro-Dimples",
        category="industrial_grip",
        description="Uniform golf-ball style spherical dimples for sleek ergonomic grip.",
        generator="dimples",
        default_projection="TRIPLANAR",
        default_depth_mm=0.28,
        default_scale_mm=3.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("dimples", "golf", "dots", "grip"),
        params=(
            _p("density", "Dimple Density", 1.5, 0.4, 6.0, "Dimple spacing"),
            _p("radius", "Dimple Radius", 0.42, 0.15, 0.75, "Relative dimple diameter"),
            _p("randomness", "Jitter", 0.05, 0.0, 1.0, "Grid regularity vs randomness"),
        ),
    ),
    TexturePreset(
        id="brushed_metal",
        name="Brushed Metal",
        category="industrial_grip",
        description="Fine anisotropic brushed streaks for aluminum-like enclosures and faceplates.",
        generator="brushed",
        default_projection="TRIPLANAR",
        default_depth_mm=0.08,
        default_scale_mm=5.0,
        recommended_profiles=("FDM_FINE", "RESIN_SLA"),
        tags=("metal", "brushed", "anisotropic", "plate"),
        params=(
            _p("density", "Streak Density", 3.5, 0.8, 12.0, "Brush line fineness"),
            _p("stretch", "Brush Length", 14.0, 2.0, 30.0, "Directional streak elongation"),
            _p("roughness", "Micro Grit", 0.45, 0.0, 1.0, "Secondary surface noise"),
        ),
    ),
    TexturePreset(
        id="cast_iron_sandcast",
        name="Cast Iron / Sandcast",
        category="industrial_grip",
        description="Authentic sand-cast metallic grain for industrial brackets and machinery.",
        generator="sandcast",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.22,
        default_scale_mm=3.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("cast", "iron", "metal", "industrial"),
        params=(
            _p("density", "Grain Density", 2.5, 0.5, 8.0, "Sand pit frequency"),
            _p("roughness", "Pit Roughness", 0.72, 0.2, 1.0, "Multi-scale pitting detail"),
            _p("pitting", "Deep Pits", 0.35, 0.0, 1.0, "Occasional deeper casting voids"),
        ),
    ),
    TexturePreset(
        id="tread_plate_checker",
        name="Tread Plate / Checker",
        category="industrial_grip",
        description="Alternating industrial diamond tread lugs for diorama floors and rugged cases.",
        generator="tread_plate",
        default_projection="TRIPLANAR",
        default_depth_mm=0.45,
        default_scale_mm=6.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE"),
        tags=("tread", "diamond plate", "floor", "rugged"),
        params=(
            _p("density", "Lug Density", 1.2, 0.4, 5.0, "Tread pattern repeat"),
            _p("lug_length", "Lug Elongation", 0.65, 0.2, 0.95, "Tread bar length"),
            _p("bevel", "Lug Slope", 0.35, 0.05, 0.9, "Printable side slope"),
        ),
    ),
    TexturePreset(
        id="ribbed_grip",
        name="Ribbed Grip",
        category="industrial_grip",
        description="Bold parallel friction ribs for tool handles, bottle sleeves, and latches.",
        generator="ribbed",
        default_projection="TRIPLANAR",
        default_depth_mm=0.45,
        default_scale_mm=4.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE"),
        tags=("ribbed", "grip", "grooves", "handle"),
        params=(
            _p("density", "Rib Density", 1.2, 0.3, 6.0, "Rib spacing frequency"),
            _p("angle_deg", "Rib Angle", 0.0, -90.0, 90.0, "Orientation angle"),
            _p("rib_ratio", "Rib Width", 0.50, 0.15, 0.85, "Flat rib vs valley width"),
        ),
    ),
    # =========================================================================
    # 4. STONE & CONCRETE (7)
    # =========================================================================
    TexturePreset(
        id="raw_concrete",
        name="Raw Concrete",
        category="stone_concrete",
        description="Poured architectural concrete with fine aggregate roughness and air pockets.",
        generator="concrete",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.28,
        default_scale_mm=8.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("concrete", "cement", "architectural", "urban"),
        params=(
            _p("density", "Aggregate Scale", 2.0, 0.5, 8.0, "Concrete grain scale"),
            _p("roughness", "Surface Grit", 0.68, 0.2, 1.0, "Fine concrete roughness"),
            _p("pockmarks", "Air Voids", 0.35, 0.0, 1.0, "Small cast air-bubble pits"),
        ),
    ),
    TexturePreset(
        id="chipped_plaster_stucco",
        name="Chipped Plaster / Stucco",
        category="stone_concrete",
        description="Troweled stucco plaster with organic chipped patches for terrain walls.",
        generator="plaster",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.35,
        default_scale_mm=10.0,
        recommended_profiles=("FDM_STANDARD", "RESIN_SLA"),
        tags=("plaster", "stucco", "wall", "terrain"),
        params=(
            _p("density", "Patch Scale", 1.5, 0.4, 6.0, "Trowel & chip scale"),
            _p("roughness", "Trowel Grit", 0.60, 0.1, 1.0, "Fine granular surface"),
            _p("chipping", "Chip Contrast", 0.55, 0.0, 1.0, "Thresholded flake pockets"),
        ),
    ),
    TexturePreset(
        id="sandstone",
        name="Sandstone",
        category="stone_concrete",
        description="Stratified sedimentary sandstone with fine granular bedding planes.",
        generator="sandstone",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.30,
        default_scale_mm=9.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("sandstone", "rock", "strata", "desert"),
        params=(
            _p("strata_density", "Strata Density", 2.0, 0.5, 8.0, "Sedimentary layer frequency"),
            _p("grit", "Sand Grit", 0.50, 0.1, 1.0, "Fine sandstone grain"),
            _p("warp", "Layer Wave", 1.4, 0.0, 5.0, "Bedding wave distortion"),
        ),
    ),
    TexturePreset(
        id="slate_layered_rock",
        name="Slate / Layered Rock",
        category="stone_concrete",
        description="Stepped cleaving slate shelves ideal for diorama cliff faces and stone bases.",
        generator="slate",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.50,
        default_scale_mm=12.0,
        recommended_profiles=("FDM_STANDARD", "RESIN_SLA"),
        tags=("slate", "cliff", "rock", "base"),
        params=(
            _p("density", "Shelf Density", 1.6, 0.4, 6.0, "Fracture shelf scale"),
            _p("steps", "Layer Steps", 5.0, 2.0, 12.0, "Stepped cleavage terraces"),
            _p("warp", "Rock Distortion", 1.2, 0.0, 4.0, "Fracture irregularity"),
        ),
    ),
    TexturePreset(
        id="cobblestone_cracked",
        name="Cobblestone / Cracked",
        category="stone_concrete",
        description="Rounded Voronoi stone blocks separated by deep mortar or dry-earth cracks.",
        generator="cobblestone",
        default_projection="TRIPLANAR",
        default_depth_mm=0.55,
        default_scale_mm=10.0,
        recommended_profiles=("FDM_STANDARD", "RESIN_SLA"),
        tags=("cobblestone", "paving", "cracked", "base"),
        params=(
            _p("density", "Stone Density", 1.3, 0.4, 5.0, "Stone count per unit"),
            _p("randomness", "Stone Shape", 0.78, 0.0, 1.0, "Irregularity of stone layout"),
            _p("mortar_width", "Gap Width", 0.22, 0.05, 0.6, "Mortar/crack width"),
        ),
    ),
    TexturePreset(
        id="pumice_porous",
        name="Pumice / Porous",
        category="stone_concrete",
        description="Volcanic vesicular sponge texture filled with varied natural pores.",
        generator="pumice",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.35,
        default_scale_mm=5.0,
        recommended_profiles=("FDM_STANDARD", "RESIN_SLA"),
        tags=("pumice", "porous", "volcanic", "sponge"),
        params=(
            _p("density", "Pore Density", 2.2, 0.5, 8.0, "Vesicle pore frequency"),
            _p("pore_ratio", "Porosity", 0.55, 0.1, 0.9, "Fraction of surface pitted"),
            _p("roughness", "Micro Grit", 0.65, 0.1, 1.0, "Fine volcanic grit"),
        ),
    ),
    TexturePreset(
        id="travertine",
        name="Travertine",
        category="stone_concrete",
        description="Linearly banded limestone with characteristic elongated mineral cavities.",
        generator="travertine",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.25,
        default_scale_mm=10.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("travertine", "limestone", "architectural", "stone"),
        params=(
            _p("density", "Band Density", 1.8, 0.5, 6.0, "Linear band frequency"),
            _p("stretch", "Cavity Stretch", 5.5, 1.5, 12.0, "Elongation of stone pores"),
            _p("cavity_depth", "Cavity Amount", 0.45, 0.1, 1.0, "Pitted fissure prominence"),
        ),
    ),
    # =========================================================================
    # 5. GEOMETRIC (6)
    # =========================================================================
    TexturePreset(
        id="voronoi_crackle",
        name="Voronoi Crackle",
        category="geometric",
        description="Crisp polygonal Voronoi ridge network for geometric planters and sci-fi armor.",
        generator="voronoi_crackle",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.38,
        default_scale_mm=7.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("voronoi", "crackle", "geometric", "planter"),
        params=(
            _p("density", "Cell Density", 1.5, 0.4, 6.0, "Polygonal cell scale"),
            _p("randomness", "Jitter", 0.85, 0.0, 1.0, "Cell regularity"),
            _p("edge_width", "Crack Width", 0.25, 0.05, 0.7, "Groove thickness"),
        ),
    ),
    TexturePreset(
        id="hexagonal_honeycomb",
        name="Hexagonal Honeycomb",
        category="geometric",
        description="Clean regular honeycomb cells for sci-fi panels, trays, and mechanical covers.",
        generator="hex_cells",
        default_projection="TRIPLANAR",
        default_depth_mm=0.38,
        default_scale_mm=6.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("honeycomb", "hex", "scifi", "geometric"),
        params=(
            _p("density", "Cell Density", 1.2, 0.3, 5.0, "Honeycomb cell frequency"),
            _p("gap_width", "Wall Thickness", 0.20, 0.05, 0.6, "Raised rib thickness"),
            _p("bevel", "Wall Slope", 0.35, 0.05, 1.0, "Chamfered print slope"),
        ),
    ),
    TexturePreset(
        id="concentric_ripples",
        name="Concentric Ripples",
        category="geometric",
        description="Smooth radial concentric wave rings centered around layer origin or Gizmo.",
        generator="concentric_ripples",
        default_projection="TRIPLANAR",
        default_depth_mm=0.35,
        default_scale_mm=8.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("ripples", "rings", "radial", "decorative"),
        params=(
            _p("density", "Ring Frequency", 1.5, 0.3, 6.0, "Ripple wavelength"),
            _p("distortion", "Wave Warp", 0.15, 0.0, 2.0, "Organic wave modulation"),
            _p("sharpness", "Crest Sharpness", 0.50, 0.1, 1.0, "Sine vs sharp crest"),
        ),
    ),
    TexturePreset(
        id="wave_fluting",
        name="Wave Fluting",
        category="geometric",
        description="Architectural fluted sine waves ideal for lampshades, vases, and columns.",
        generator="wave_fluting",
        default_projection="TRIPLANAR",
        default_depth_mm=0.50,
        default_scale_mm=6.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE"),
        tags=("fluting", "wave", "vase", "architectural"),
        params=(
            _p("density", "Flute Density", 1.2, 0.3, 6.0, "Flute wave frequency"),
            _p("angle_deg", "Flute Angle", 0.0, -90.0, 90.0, "Flute orientation"),
            _p("distortion", "Undulation", 0.25, 0.0, 2.5, "Gentle wave modulation"),
        ),
    ),
    TexturePreset(
        id="square_grid_emboss",
        name="Square Grid Emboss",
        category="geometric",
        description="Crisp technical square tile emboss with beveled mortar grooves.",
        generator="square_grid",
        default_projection="TRIPLANAR",
        default_depth_mm=0.32,
        default_scale_mm=5.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("grid", "square", "tiles", "scifi"),
        params=(
            _p("density", "Grid Density", 1.2, 0.3, 6.0, "Tile frequency"),
            _p("gap_width", "Groove Width", 0.14, 0.02, 0.45, "Channel width between tiles"),
            _p("bevel", "Edge Softness", 0.25, 0.01, 0.8, "Slope for clean overhangs"),
        ),
    ),
    TexturePreset(
        id="triangular_tessellation",
        name="Triangular Tessellation",
        category="geometric",
        description="Low-poly faceted triangular tessellation for modern geometric designs.",
        generator="triangular_grid",
        default_projection="TRIPLANAR",
        default_depth_mm=0.38,
        default_scale_mm=6.5,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("triangle", "tessellation", "lowpoly", "geometric"),
        params=(
            _p("density", "Facet Density", 1.2, 0.3, 5.0, "Triangle cell repeat"),
            _p("bevel", "Edge Width", 0.25, 0.05, 0.75, "Triangle ridge crispness"),
            _p("variation", "Height Jitter", 0.35, 0.0, 1.0, "Per-triangle depth variation"),
        ),
    ),
    # =========================================================================
    # 6. FUZZY & NOISE (5)
    # =========================================================================
    TexturePreset(
        id="classic_fuzzy_skin",
        name="Classic Fuzzy Skin (Controlled)",
        category="fuzzy_noise",
        description="Controlled 3D print fuzzy skin noise that respects Base Z, Overhang, and Edge guards.",
        generator="fuzzy_classic",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.25,
        default_scale_mm=1.2,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE"),
        tags=("fuzzy", "skin", "slicer", "matte"),
        params=(
            _p("density", "Point Density", 2.0, 0.5, 8.0, "Fuzzy bump frequency"),
            _p("roughness", "Jaggedness", 0.65, 0.1, 1.0, "High-frequency detail"),
            _p("detail", "Octaves", 3.0, 1.0, 8.0, "Noise octave depth"),
        ),
    ),
    TexturePreset(
        id="directional_fuzzy",
        name="Directional Fuzzy",
        category="fuzzy_noise",
        description="Anisotropic fuzzy texture for brushed prints and tactile directional grip.",
        generator="fuzzy_directional",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.22,
        default_scale_mm=1.8,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("fuzzy", "directional", "grip", "matte"),
        params=(
            _p("density", "Grain Density", 2.5, 0.5, 8.0, "Base fuzzy frequency"),
            _p("stretch", "Direction Stretch", 4.0, 1.0, 12.0, "Axial elongation factor"),
            _p("roughness", "Roughness", 0.60, 0.1, 1.0, "Micro roughness"),
        ),
    ),
    TexturePreset(
        id="micro_stipple_resin",
        name="Micro-Stipple (Resin)",
        category="fuzzy_noise",
        description="Ultra-fine anti-glare stippling tailored for 4K-12K SLA/MSLA resin prints.",
        generator="micro_stipple",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.08,
        default_scale_mm=0.8,
        recommended_profiles=("FDM_FINE", "RESIN_SLA"),
        tags=("stipple", "resin", "sla", "anti-glare"),
        params=(
            _p("density", "Stipple Density", 3.0, 0.8, 10.0, "Micro-dot frequency"),
            _p("randomness", "Dot Irregularity", 0.90, 0.0, 1.0, "Uniform vs organic stipple"),
            _p("sharpness", "Dot Contrast", 0.60, 0.1, 1.0, "Peak crispness"),
        ),
    ),
    TexturePreset(
        id="paper_matte_grain",
        name="Paper / Matte Grain",
        category="fuzzy_noise",
        description="Subtle fine-art cold-press paper tooth that hides FDM layer lines.",
        generator="paper_grain",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.14,
        default_scale_mm=1.6,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("paper", "matte", "layer-hiding", "grain"),
        params=(
            _p("density", "Tooth Density", 2.5, 0.5, 8.0, "Paper fiber tooth scale"),
            _p("roughness", "Fiber Detail", 0.55, 0.1, 1.0, "Fine matte tooth"),
            _p("distortion", "Fiber Twist", 0.40, 0.0, 2.0, "Organic paper weave twist"),
        ),
    ),
    TexturePreset(
        id="perlin_eroded_noise",
        name="Perlin Eroded Noise",
        category="fuzzy_noise",
        description="Multi-scale warped Perlin relief for organic terrain, rust, and worn surfaces.",
        generator="perlin_eroded",
        default_projection="PROCEDURAL_3D",
        default_depth_mm=0.35,
        default_scale_mm=6.0,
        recommended_profiles=("FDM_STANDARD", "FDM_FINE", "RESIN_SLA"),
        tags=("perlin", "eroded", "terrain", "organic"),
        params=(
            _p("density", "Noise Scale", 1.8, 0.4, 6.0, "Macro erosion scale"),
            _p("distortion", "Domain Warp", 1.6, 0.0, 5.0, "Erosion curl intensity"),
            _p("roughness", "Erosion Detail", 0.65, 0.1, 1.0, "Fine surface detail"),
        ),
    ),
)

_BUILTIN_MAP: dict[str, TexturePreset] = {p.id: p for p in BUILTIN_PRESETS}
_EXTERNAL_MAP: dict[str, TexturePreset] = {}


def register_external_presets(presets: list[TexturePreset]) -> None:
    """Register validated community Texture Pack presets alongside built-ins."""
    for preset in presets:
        if preset.id not in _BUILTIN_MAP:
            _EXTERNAL_MAP[preset.id] = preset


def clear_external_presets() -> None:
    """Clear all externally loaded community Texture Pack presets."""
    _EXTERNAL_MAP.clear()


def get_all_presets() -> list[TexturePreset]:
    """Return all built-in and loaded community Texture Pack presets."""
    return list(BUILTIN_PRESETS) + list(_EXTERNAL_MAP.values())


def get_preset(preset_id: str) -> TexturePreset | None:
    """Lookup a preset by ID across built-in and community presets."""
    return _BUILTIN_MAP.get(preset_id) or _EXTERNAL_MAP.get(preset_id)


def get_presets_by_category(category: str = "ALL", search: str = "") -> list[TexturePreset]:
    """Filter presets by category slug and optional case-insensitive search query."""
    query = search.strip().lower()
    results: list[TexturePreset] = []
    for preset in get_all_presets():
        if category != "ALL" and preset.category != category:
            continue
        if query:
            haystack = " ".join((preset.id, preset.name, preset.description, *preset.tags)).lower()
            if query not in haystack:
                continue
        results.append(preset)
    return results


def preset_param_values(preset: TexturePreset, layer: object | None = None) -> dict[str, float]:
    """Extract active parameter values from a layer PG or fall back to preset defaults."""
    values: dict[str, float] = {}
    for idx, spec in enumerate(preset.params[:6], start=1):
        if layer is not None and hasattr(layer, f"param_{idx}"):
            raw = float(getattr(layer, f"param_{idx}"))
            values[spec.name] = max(spec.min_val, min(spec.max_val, raw))
        else:
            values[spec.name] = spec.default
    return values
