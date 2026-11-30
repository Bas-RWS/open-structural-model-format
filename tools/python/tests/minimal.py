"""A small, complete OSMF package for the tests: one simply supported Beam.

build_package(folder) writes the package as a folder, an .smf and an .smr next
to it. Tests change the dictionaries before writing to make faulty packages.
"""

from __future__ import annotations

import copy
import hashlib
import json
import zipfile
from pathlib import Path

import numpy as np

PROJECT = "00000000-0000-4000-8000-000000000001"
N1 = "10000000-0000-4000-8000-000000000001"
N2 = "10000000-0000-4000-8000-000000000002"
MAT = "20000000-0000-4000-8000-000000000001"
SEC = "20000000-0000-4000-8000-000000000002"
BPROP = "20000000-0000-4000-8000-000000000003"
BEAM = "30000000-0000-4000-8000-000000000001"
LC = "40000000-0000-4000-8000-000000000001"
LOAD = "40000000-0000-4000-8000-000000000002"
AM = "50000000-0000-4000-8000-000000000001"
AN1 = "51000000-0000-4000-8000-000000000001"
AN2 = "51000000-0000-4000-8000-000000000002"
AN3 = "51000000-0000-4000-8000-000000000003"
AE1 = "52000000-0000-4000-8000-000000000001"
AE2 = "52000000-0000-4000-8000-000000000002"
ALOAD = "53000000-0000-4000-8000-000000000001"
TASK = "60000000-0000-4000-8000-000000000001"
CASE = "60000000-0000-4000-8000-000000000002"
COMB = "60000000-0000-4000-8000-000000000003"
SMR_FILE = "70000000-0000-4000-8000-000000000001"


def contents() -> dict:
    project = {"id": PROJECT, "type": "Project", "name": "Minimal beam", "gravity": [0, 0, -9.81]}
    structural = {
        "nodes": [
            {"id": N1, "type": "Node", "number": 1, "position": [0, 0, 0],
             "support": {"x": "fixed", "y": "fixed", "z": "fixed", "xx": "fixed"}},
            {"id": N2, "type": "Node", "number": 2, "position": [10, 0, 0], "support": {"y": "fixed", "z": "fixed"}},
        ],
        "materials": [
            {"id": MAT, "type": "Material", "number": 1, "name": "S355",
             "general": {"category": "steel", "grade": "S355"},
             "properties": {"elastic_modulus": 2.1e11, "poisson_ratio": 0.3, "density": 7850,
                            "thermal_expansion": 1.2e-5}},
        ],
        "sections": [
            {"id": SEC, "type": "Section", "number": 1, "name": "HEA300", "definition": "explicit",
             "properties": {"area": 0.01125, "i_y": 1.826e-4, "i_z": 6.31e-5, "i_t": 8.517e-7,
                            "shear_area_y": 0.00748, "shear_area_z": 0.00253}},
        ],
        "beam_properties": [
            {"id": BPROP, "type": "BeamProperty", "number": 1, "element_type": "beam",
             "material": MAT, "section_i": SEC},
        ],
        "beams": [
            {"id": BEAM, "type": "Beam", "number": 1, "group": "G1", "node_i": N1, "node_j": N2,
             "beam_property": BPROP},
        ],
        "loadcases": [{"id": LC, "type": "Loadcase", "number": 1, "name": "Point load", "category": "variable"}],
        "loads": [
            {"id": LOAD, "type": "BeamPointLoad", "number": 1, "loadcase": LC, "beam": BEAM,
             "coordinate_system": "global", "position": 0.5, "values": {"fz": -10000.0}},
        ],
    }
    axes = {"x_axis": [1, 0, 0], "y_axis": [0, 1, 0]}
    analysis = {
        "analysis_model": {"id": AM, "type": "AnalysisModel", "number": 1, "name": "Mesh", "status": "current"},
        "analysis_nodes": {
            "id": [AN1, AN2, AN3],
            "number": [1, 2, 3],
            "position": [[0, 0, 0], [10, 0, 0], [5, 0, 0]],
            "support": [{"x": "fixed", "y": "fixed", "z": "fixed", "xx": "fixed"}, {"y": "fixed", "z": "fixed"}, None],
            "source": [N1, N2, None],
        },
        "analysis_elements": {
            "id": [AE1, AE2],
            "number": [2, 3],
            "shape": ["beam2", "beam2"],
            "nodes": [[AN1, AN3], [AN3, AN2]],
            "property": [BPROP, BPROP],
            "x_axis": [axes["x_axis"]] * 2,
            "y_axis": [axes["y_axis"]] * 2,
            "source": [BEAM, BEAM],
            "positions": [[0, 0.5], [0.5, 1]],
        },
        "loads": [
            {"id": ALOAD, "type": "NodeLoad", "number": 1, "loadcase": LC, "node": AN3,
             "coordinate_system": "global", "values": {"fz": -10000.0}, "source": LOAD},
        ],
    }
    calculations = {
        "analysis_tasks": [
            {"id": TASK, "type": "AnalysisTask", "number": 1, "name": "Linear", "analysis_model": AM,
             "analysis_type": {"kind": "linear_static"}, "cases": [CASE]},
        ],
        "analysis_cases": [
            {"id": CASE, "type": "AnalysisCase", "number": 1, "name": "Point load",
             "loads": [{"loadcase": LC, "factor": 1.0}]},
        ],
        "combinations": [
            {"id": COMB, "type": "Combination", "number": 1, "name": "ULS", "terms": [{"case": CASE, "factor": 1.5}]},
        ],
    }
    return {
        "project.json": project,
        "structural/model.json": structural,
        f"analysis/{AM}.json": analysis,
        "calculations/calculations.json": calculations,
    }


DOMAINS = {
    "project.json": "project",
    "structural/model.json": "structural",
    "calculations/calculations.json": "calculations",
}


def manifest_for(files: dict[str, bytes], smr_bytes: bytes | None) -> dict:
    manifest = {
        "format_version": "0.9.0",
        "project": PROJECT,
        "generator": "osmf-validator tests",
        "created": "2026-11-29T12:00:00+01:00",
        "files": [
            {"path": p, "domain": DOMAINS.get(p, "analysis"), "sha256": hashlib.sha256(b).hexdigest()}
            for p, b in files.items()
        ],
    }
    if smr_bytes is not None:
        manifest["external"] = [
            {"path": "minimal.smr", "kind": "results", "sha256": hashlib.sha256(smr_bytes).hexdigest(), "cases": [CASE]}
        ]
    return manifest


def write_smr(path: Path, smr_options: dict | None = None) -> None:
    """Results of the Case: displacements and Beam forces at three positions."""
    import h5py

    opt = {"components": "n vy vz mt my mz", "section_positions": None, "compression": "gzip", "entity_index": None,
           "analysis_type": "linear_static", "sub_result": None, "extra_attribute": None,
           "case_attributes": None, "path": None}
    opt.update(smr_options or {})
    comp = dict(chunks=True, shuffle=opt["compression"] == "gzip", compression=opt["compression"])
    if opt["compression"] is None:
        comp = {}
    with h5py.File(path, "w") as f:
        f.attrs["format_version"] = "0.9.0"
        f.attrs["project"] = PROJECT
        f.attrs["file"] = SMR_FILE
        f.attrs["generator"] = "osmf-validator tests"
        f.attrs["created"] = "2026-11-29T12:00:00+01:00"
        ents = [AN1, AN2, AN3, AE1, AE2]
        f.create_dataset(f"entities/{AM}", data=np.array(ents, dtype="S36"))
        case = f.create_group(f"cases/{CASE}")
        # No structural_state attribute: the Case is in State 0, which has no UUID.
        case.attrs.update(label="Point load", task=TASK, analysis_model=AM, analysis_type=opt["analysis_type"])
        if opt["case_attributes"]:
            case.attrs.update(opt["case_attributes"])  # completion, load_factor, ... [P26, P27]
        if opt["path"] is not None:
            case.create_dataset("path", data=np.array(opt["path"], dtype="f4"), **comp)
        if opt["sub_result"] is not None:
            # One sub-result group with the given attributes [R6, P22].
            sub = case.create_group("1")
            sub.attrs.update(opt["sub_result"])
            q = sub.create_group("node_displacement")
            q.create_dataset("values", data=np.zeros((3, 6), dtype="f4"), **comp)
            q.attrs.update(components="ux uy uz rx ry rz", units="m m m rad rad rad", coordinate_system="global",
                           location_type="node", entities=AM)
        q = case.create_group("node_displacement")
        q.create_dataset("values", data=np.zeros((3, 6), dtype="f4"), **comp)
        q.attrs.update(components="ux uy uz rx ry rz", units="m m m rad rad rad", coordinate_system="global",
                       location_type="node", entities=AM)
        if opt["extra_attribute"] is not None:
            q.attrs[opt["extra_attribute"]] = 1.0
        q = case.create_group("beam_force")
        q.create_dataset("positions", data=np.array([0, 0.5, 1.0], dtype="f4"), **comp)
        if opt["entity_index"] is not None:
            # Only the two beam elements: rows 3 and 4 of the entity list [P19].
            idx = np.array(opt["entity_index"], dtype="i4")
            q.create_dataset("entity_index", data=idx, **comp)
            q.create_dataset("values", data=np.zeros((len(idx), 3, 6), dtype="f4"), **comp)
        else:
            q.create_dataset("values", data=np.zeros((5, 3, 6), dtype="f4"), **comp)
        q.attrs.update(components=opt["components"], units="N N N N.m N.m N.m", coordinate_system="element_local",
                       location_type="beam_position", entities=AM)
        q = case.create_group("beam_section")
        sp = opt["section_positions"] or [0, 0.5, 1.0]
        q.create_dataset("positions", data=np.array(sp, dtype="f4"), **comp)
        q.create_dataset("values", data=np.zeros((5, len(sp), 4, 3), dtype="f4"), **comp)
        q.attrs.update(components="sx ex epl", units="Pa - -", coordinate_system="element_local",
                       location_type="beam_position", entities=AM)


def build_package(folder: Path, data: dict | None = None, *, zip_method=zipfile.ZIP_DEFLATED,
                  manifest_edit=None, smr_options: dict | None = None, with_smr: bool = True) -> Path:
    """Write <folder>/minimal.smf and <folder>/minimal.smr. Returns the .smf path."""
    folder.mkdir(parents=True, exist_ok=True)
    data = copy.deepcopy(data if data is not None else contents())
    files = {p: json.dumps(d, separators=(",", ":")).encode() for p, d in data.items()}
    smr_bytes = None
    if with_smr:
        write_smr(folder / "minimal.smr", smr_options)
        smr_bytes = (folder / "minimal.smr").read_bytes()
    manifest = manifest_for(files, smr_bytes)
    if manifest_edit:
        manifest_edit(manifest)
    smf = folder / "minimal.smf"
    with zipfile.ZipFile(smf, "w", compression=zip_method) as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        for p, b in files.items():
            zf.writestr(p, b)
    return smf
