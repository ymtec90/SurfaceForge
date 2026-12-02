# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure-Python 3MF Core Specification 1.2.3 exporter (zero third-party dependencies)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import bmesh

CORE_NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
CONTENT_TYPES_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
RELS_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
MODEL_REL_TYPE = "http://schemas.microsoft.com/3dmanufacturing/2015/02/3dmodel"


def _build_content_types_xml() -> bytes:
    root = ET.Element("Types", xmlns=CONTENT_TYPES_NS)
    ET.SubElement(
        root,
        "Default",
        Extension="rels",
        ContentType="application/vnd.openxmlformats-package.relationships+xml",
    )
    ET.SubElement(
        root,
        "Default",
        Extension="model",
        ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml",
    )
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8")


def _build_rels_xml() -> bytes:
    root = ET.Element("Relationships", xmlns=RELS_NS)
    ET.SubElement(
        root,
        "Relationship",
        Target="/3D/3dmodel.model",
        Id="rel0",
        Type=MODEL_REL_TYPE,
    )
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8")


def _build_model_xml(
    bm: bmesh.types.BMesh,
    unit_scale_length: float = 1.0,
    object_name: str = "SurfaceForgeMesh",
) -> tuple[bytes, int, int]:
    """Serialize triangulated ``bmesh`` coordinates in exact millimeters into ``3dmodel.model``."""
    work_bm = bm.copy()
    try:
        non_tris = [f for f in work_bm.faces if len(f.verts) != 3]
        if non_tris:
            bmesh.ops.triangulate(work_bm, faces=non_tris)

        work_bm.verts.ensure_lookup_table()
        work_bm.faces.ensure_lookup_table()

        bu_to_mm = float(unit_scale_length) * 1000.0
        model_el = ET.Element(
            "model", {"xmlns": CORE_NS, "unit": "millimeter", "xml:lang": "en-US"}
        )
        meta = ET.SubElement(model_el, "metadata", {"name": "Application"})
        meta.text = "SurfaceForge"
        title_meta = ET.SubElement(model_el, "metadata", {"name": "Title"})
        title_meta.text = object_name

        resources_el = ET.SubElement(model_el, "resources")
        obj_el = ET.SubElement(
            resources_el, "object", {"id": "1", "type": "model", "name": object_name}
        )
        mesh_el = ET.SubElement(obj_el, "mesh")
        verts_el = ET.SubElement(mesh_el, "vertices")
        tris_el = ET.SubElement(mesh_el, "triangles")

        for idx, vert in enumerate(work_bm.verts):
            vert.index = idx
            ET.SubElement(
                verts_el,
                "vertex",
                {
                    "x": f"{vert.co.x * bu_to_mm:.6f}",
                    "y": f"{vert.co.y * bu_to_mm:.6f}",
                    "z": f"{vert.co.z * bu_to_mm:.6f}",
                },
            )

        tri_count = 0
        for face in work_bm.faces:
            if len(face.verts) == 3:
                ET.SubElement(
                    tris_el,
                    "triangle",
                    {
                        "v1": str(face.verts[0].index),
                        "v2": str(face.verts[1].index),
                        "v3": str(face.verts[2].index),
                    },
                )
                tri_count += 1

        build_el = ET.SubElement(model_el, "build")
        ET.SubElement(build_el, "item", {"objectid": "1"})

        xml_bytes = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
            model_el, encoding="utf-8"
        )
        return xml_bytes, len(work_bm.verts), tri_count
    finally:
        work_bm.free()


def write_3mf_from_bmesh(
    bm: bmesh.types.BMesh,
    filepath: str | Path,
    unit_scale_length: float = 1.0,
    object_name: str = "SurfaceForgeMesh",
) -> dict[str, int]:
    """Write a valid 3MF Core Spec 1.2.3 archive (``unit="millimeter"``) from ``bm``."""
    out_path = Path(filepath)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    model_xml, vert_count, tri_count = _build_model_xml(
        bm,
        unit_scale_length=unit_scale_length,
        object_name=object_name,
    )
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _build_content_types_xml())
        zf.writestr("_rels/.rels", _build_rels_xml())
        zf.writestr("3D/3dmodel.model", model_xml)
    return {"vertices": vert_count, "triangles": tri_count}
