"""Specification rules on single objects that a JSON Schema cannot express."""

from __future__ import annotations

import numpy as np

from .findings import Report
from .model import ELEMENT_TYPES, Model

ISOTROPIC_KEYS = ("elastic_modulus", "poisson_ratio", "shear_modulus", "thermal_expansion")


def _positive_definite(m: np.ndarray) -> bool:
    if not np.all(np.isfinite(m)):
        return False
    sym = (m + m.T) / 2
    try:
        np.linalg.cholesky(sym)
    except np.linalg.LinAlgError:
        return False
    return True


def orthotropic_compliance(o: dict) -> np.ndarray:
    """Compliance matrix of an orthotropic Material [materials-sections.md 2.2.1]."""
    e1, e2, e3 = o["e_1"], o["e_2"], o["e_3"]
    n12, n13, n23 = o["nu_12"], o["nu_13"], o["nu_23"]
    s = np.zeros((6, 6))
    s[0, 0], s[1, 1], s[2, 2] = 1 / e1, 1 / e2, 1 / e3
    s[0, 1] = s[1, 0] = -n12 / e1
    s[0, 2] = s[2, 0] = -n13 / e1
    s[1, 2] = s[2, 1] = -n23 / e2
    s[3, 3], s[4, 4], s[5, 5] = 1 / o["g_23"], 1 / o["g_13"], 1 / o["g_12"]
    return s


def check_materials(model: Model, report: Report) -> None:
    for m in model.of_type("Material"):
        props = m.data.get("properties") or {}
        orth = props.get("orthotropic")
        if not isinstance(orth, dict):
            continue
        where = dict(file=m.file, path=f"{m.path}/properties/orthotropic", uuids=[m.id])
        present = [k for k in ISOTROPIC_KEYS if k in props]
        if present:
            report.error(
                "ORTHOTROPIC_ISOTROPIC_KEYS",
                f"an orthotropic Material MUST NOT have {', '.join(present)} [M17]",
                **where,
            )
        try:
            s = orthotropic_compliance(orth)
        except (KeyError, TypeError, ZeroDivisionError):
            continue  # missing or zero constants are reported by the schema
        if not _positive_definite(s):
            report.error(
                "ORTHOTROPIC_NOT_POSITIVE_DEFINITE",
                "the compliance matrix of the orthotropic constants is not positive definite [M17]",
                **where,
            )


def _matrix(value, n):
    a = np.asarray(value, dtype=float)
    return a if a.shape == (n, n) else None


def check_plate_stiffness(model: Model, report: Report) -> None:
    for p in model.of_type("ShellProperty"):
        st = p.data.get("stiffness")
        if not isinstance(st, dict):
            continue
        where = dict(file=p.file, path=f"{p.path}/stiffness", uuids=[p.id])
        try:
            a = _matrix(st.get("membrane"), 3)
            d = _matrix(st.get("bending"), 3)
            b = _matrix(st.get("coupling", np.zeros((3, 3))), 3)
            s = _matrix(st["shear"], 2) if "shear" in st else None
        except (TypeError, ValueError):
            continue
        if a is None or d is None or b is None:
            continue  # reported by the schema
        for name, m in (("membrane", a), ("bending", d), ("coupling", b), ("shear", s)):
            if m is None:
                continue
            scale = max(np.abs(m).max(), 1e-300)
            if np.abs(m - m.T).max() > 1e-6 * scale:
                report.error(
                    "PLATE_STIFFNESS_NOT_SYMMETRIC",
                    f"the {name} matrix is not symmetric within a relative 1e-6 [H15]",
                    **where,
                )
        full = np.block([[a, b], [b.T, d]])
        if not _positive_definite(full) or (s is not None and not _positive_definite(s)):
            report.error(
                "PLATE_STIFFNESS_NOT_POSITIVE_DEFINITE",
                "the plate stiffness is not positive definite [H15]",
                **where,
            )
        if p.data.get("alignment", "centre") != "centre":
            report.warning(
                "PLATE_STIFFNESS_ALIGNMENT",
                "alignment has no effect with a stiffness [H15]",
                **where,
            )


def is_plain_combination(model: Model, comb_id: str, _seen=None) -> bool:
    """A Combination without ranges, either, Scaled Modes or response spectrum Cases [P15]."""
    _seen = _seen or set()
    if comb_id in _seen:
        return False
    _seen.add(comb_id)
    comb = model.objects.get(comb_id)
    if comb is None:
        return False

    def term_plain(t) -> bool:
        if not isinstance(t, dict):
            return False
        if "either" in t or "scaled_modes" in t:
            return False
        if isinstance(t.get("factor"), list):
            return False
        if "all" in t:
            return all(term_plain(x) for x in t["all"])
        if "combination" in t:
            return is_plain_combination(model, t["combination"], _seen)
        if "case" in t:
            case = model.objects.get(t["case"])
            if case is not None and _case_kind(model, case) == "response_spectrum":
                return False
        return True

    return all(term_plain(t) for t in comb.data.get("terms") or [])


def _case_kind(model: Model, case) -> str | None:
    snapshot = case.data.get("snapshot") or {}
    kind = (snapshot.get("analysis_type") or {}).get("kind")
    if kind:
        return kind
    for task in model.of_type("AnalysisTask"):
        if case.id in (task.data.get("cases") or []):
            return (task.data.get("analysis_type") or {}).get("kind")
    return None


def case_kind(model: Model, case_id: str) -> str | None:
    case = model.objects.get(case_id)
    return _case_kind(model, case) if case else None


def used_extension_namespaces(data) -> set[str]:
    found: set[str] = set()

    def walk(o):
        if isinstance(o, dict):
            ext = o.get("extensions")
            if isinstance(ext, dict):
                found.update(ext)
            elif isinstance(ext, list):  # the extensions column of an Analysis Model table
                for item in ext:
                    if isinstance(item, dict):
                        found.update(item)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(data)
    return found


def _gravity(model: Model) -> np.ndarray:
    for p in model.of_type("Project"):
        g = p.data.get("gravity")
        if isinstance(g, list) and len(g) == 3:
            return np.asarray(g, dtype=float)
    return np.array([0.0, 0.0, -9.81])


def _task_of_case(model: Model, case_id: str):
    for task in model.of_type("AnalysisTask"):
        at = task.data.get("analysis_type") or {}
        ids = list(task.data.get("cases") or []) + [s.get("case") for s in at.get("stages") or [] if isinstance(s, dict)]
        if case_id in ids:
            return task
    return None


DOF_LOAD = {"x": "fx", "y": "fy", "z": "fz", "xx": "mx", "yy": "my", "zz": "mz"}


def check_global_restraints(model: Model, report: Report) -> None:
    """Loads on globally restrained DOFs have no effect [AM11]."""
    for am in model.of_type("AnalysisModel"):
        gr = am.data.get("global_restraints") or {}
        fixed = [DOF_LOAD[d] for d, v in gr.items() if v == "fixed" and d in DOF_LOAD]
        if not fixed:
            continue
        for load in model.of_type("NodeLoad"):
            if load.analysis_model != am.id:
                continue
            values = load.data.get("values") or {}
            hit = [c for c in fixed if values.get(c, 0) not in (0, 0.0)]
            if hit:
                report.warning(
                    "LOAD_ON_GLOBAL_RESTRAINT",
                    f"NodeLoad {load.id} has {', '.join(hit)} on a DOF that the Analysis Model restrains "
                    f"globally; it has no effect [AM11]",
                    file=load.file, path=load.path, uuids=[load.id, am.id],
                )


def check_imperfections(model: Model, report: Report) -> None:
    """Rules of [calculations.md 7] that the schema cannot express [R28, R29]."""
    users: dict[str, list] = {}
    for task in model.of_type("AnalysisTask"):
        for iid in task.data.get("imperfections") or []:
            users.setdefault(iid, []).append(task)
        init = task.data.get("initial_case")
        if init:
            other = _task_of_case(model, init)
            if other is not None and set(other.data.get("imperfections") or []) != set(task.data.get("imperfections") or []):
                report.error(
                    "IMPERFECTION_INITIAL_CASE",
                    f"AnalysisTask {task.id} has other imperfections than the Task of its initial Case [R28]",
                    file=task.file, path=task.path, uuids=[task.id, other.id],
                )
    g = _gravity(model)
    gn = np.linalg.norm(g)
    for imp in model.of_type("Imperfection"):
        d = imp.data
        where = dict(file=imp.file, path=imp.path, uuids=[imp.id])
        kind = d.get("kind")
        if kind == "sway":
            v = np.asarray(d.get("direction") or [0, 0, 0], dtype=float)
            if abs(np.linalg.norm(v) - 1) > 1e-6:
                report.error("IMPERFECTION_DIRECTION", f"Imperfection {imp.id}: direction is not a unit vector [R29]", **where)
            elif gn > 0 and abs(float(v @ g) / gn) > 1e-6:
                report.error("IMPERFECTION_DIRECTION", f"Imperfection {imp.id}: sway direction is not perpendicular to gravity [R29]", **where)
        elif kind == "shape":
            case_id = d.get("case")
            ctask = _task_of_case(model, case_id) if case_id else None
            kind_c = case_kind(model, case_id) if case_id else None
            has_sub = kind_c in ("modal", "linear_buckling")
            if kind_c is not None and has_sub != ("sub_index" in d):
                report.error(
                    "IMPERFECTION_SUB_INDEX",
                    f"Imperfection {imp.id}: sub_index is {'required' if has_sub else 'not allowed'} for a {kind_c} Case [R29]",
                    **where,
                )
            if has_sub and ctask is not None and "sub_index" in d:
                modes = (ctask.data.get("analysis_type") or {}).get("modes")
                if isinstance(modes, int) and d["sub_index"] > modes:
                    report.error("IMPERFECTION_SUB_INDEX", f"Imperfection {imp.id}: sub_index {d['sub_index']} is above the {modes} modes of the Case [R29]", **where)
            for task in users.get(imp.id, []):
                if ctask is not None and ctask.data.get("analysis_model") != task.data.get("analysis_model"):
                    report.error("IMPERFECTION_MODEL", f"Imperfection {imp.id}: its Case is on another Analysis Model than Task {task.id} [R29]", **where)
                if case_id in (task.data.get("cases") or []):
                    report.error("IMPERFECTION_CYCLE", f"Imperfection {imp.id}: its Case is a Case of Task {task.id} itself [R29]", **where)
        elif kind == "bow" and "list" in d and not model.fragments:
            members = resolve_list(model, d["list"])
            other = [m for m in members if model.objects[m].type != "Beam"]
            if other:
                report.warning(
                    "IMPERFECTION_LIST_MEMBER",
                    f"Imperfection {imp.id}: {len(other)} member(s) of its List are not Beams and get no bow [R29, O8]",
                    file=imp.file, path=imp.path, uuids=[imp.id] + other[:10],
                )
            if not members or len(other) == len(members):
                report.warning(
                    "IMPERFECTION_LIST_MEMBER",
                    f"Imperfection {imp.id}: its List holds no Beams, so the bow has no effect [R29]",
                    **where,
                )
        elif kind == "bow" and "elements" in d:
            am = d.get("analysis_model")
            prev = None
            for eid in d.get("elements") or []:
                o = model.objects.get(eid)
                if o is None or o.type != "AnalysisElement":
                    continue
                if o.analysis_model != am or o.data.get("shape") != "beam2":
                    report.error("IMPERFECTION_CHAIN", f"Imperfection {imp.id}: element {eid} is not a beam2 of Analysis Model {am} [R30]", **where)
                    break
                nodes = set(o.data.get("nodes") or [])
                if prev is not None and not (prev & nodes):
                    report.error("IMPERFECTION_CHAIN", f"Imperfection {imp.id}: element {eid} does not share a node with the element before it [R30]", **where)
                    break
                prev = nodes
            for task in users.get(imp.id, []):
                if task.data.get("analysis_model") != am:
                    report.error("IMPERFECTION_MODEL", f"Imperfection {imp.id} is on another Analysis Model than Task {task.id} [R30]", **where)
        elif kind == "offsets":
            nodes, offs = d.get("nodes") or [], d.get("offsets") or []
            if len(nodes) != len(offs):
                report.error("IMPERFECTION_OFFSETS", f"Imperfection {imp.id}: {len(nodes)} nodes but {len(offs)} offsets [R29]", **where)
            am = d.get("analysis_model")
            for n in nodes:
                o = model.objects.get(n)
                if o is not None and o.type == "AnalysisNode" and o.analysis_model != am:
                    report.error("IMPERFECTION_MODEL", f"Imperfection {imp.id}: node {n} is not in Analysis Model {am} [R29]", **where)
                    break
            for task in users.get(imp.id, []):
                if task.data.get("analysis_model") != am:
                    report.error("IMPERFECTION_MODEL", f"Imperfection {imp.id} is on another Analysis Model than Task {task.id} [R29]", **where)


def _definitions_used(model: Model, obj) -> set[str]:
    """The Property of an element and the Material and Sections of that Property [O18]."""
    out = set()
    for key, value in obj.data.items():
        if key.endswith("property") and isinstance(value, str):
            out.add(value)
            prop = model.objects.get(value)
            if prop is not None:
                for k in ("material", "section", "section_i", "section_j"):
                    if isinstance(prop.data.get(k), str):
                        out.add(prop.data[k])
    return out


def resolve_list(model: Model, list_id: str, _seen=None) -> list[str]:
    """Members of a List as UUIDs of objects in the package [core-objects.md 5.2].

    Unknown references are left out; cycles are reported by check_lists.
    """
    seen = set() if _seen is None else _seen
    lst = model.objects.get(list_id)
    if lst is None or lst.type != "List" or list_id in seen:
        return []
    seen.add(list_id)
    include, exclude = set(), set()
    elements = [o for o in model.objects.values() if o.type in ELEMENT_TYPES]
    for term in lst.data.get("terms") or []:
        kind, ref = term.get("kind"), term.get("ref")
        if kind == "object":
            found = {ref} if ref in model.objects else set()
        elif kind == "group":
            label = term.get("label") or ""
            subs = term.get("include_subgroups", True)
            found = {o.id for o in elements
                     if o.data.get("group") == label or (subs and str(o.data.get("group", "")).startswith(label + "_"))}
        elif kind == "property":
            found = {o.id for o in elements if ref in _definitions_used(model, o)}
        elif kind == "list":
            found = set(resolve_list(model, ref, seen))
        else:
            found = set()
        (exclude if term.get("mode") == "exclude" else include).update(found)
    seen.discard(list_id)
    return sorted(include - exclude)


def check_shear_areas(model: Model, report: Report) -> None:
    """A Section without shear areas under a Beam of element type `beam` gives one warning [M12].

    Only `explicit` and `library` Sections: for the other definitions the
    application computes the shear areas.
    """
    users: dict[str, int] = {}
    for prop in model.of_type("BeamProperty"):
        if prop.data.get("element_type") != "beam":
            continue
        count = sum(1 for b in model.of_type("Beam") if b.data.get("beam_property") == prop.id)
        count += sum(1 for e in model.of_type("AnalysisElement")
                     if e.data.get("property") == prop.id and not e.data.get("source"))
        if not count:
            continue
        for key in ("section_i", "section_j"):
            sid = prop.data.get(key)
            if isinstance(sid, str) and (key == "section_i" or sid != prop.data.get("section_i")):
                users[sid] = users.get(sid, 0) + count
    for sid, count in sorted(users.items()):
        sec = model.objects.get(sid)
        if sec is None or sec.data.get("definition") not in ("explicit", "library"):
            continue
        props = sec.data.get("properties") or {}
        missing = [k for k in ("shear_area_y", "shear_area_z") if k not in props]
        if missing:
            report.warning(
                "SECTION_NO_SHEAR_AREA",
                f"Section {sid} has no {' and '.join(missing)}: {count} element(s) with element type 'beam' "
                f"get no shear deformation in that direction [M12]",
                file=sec.file, path=sec.path, uuids=[sid],
            )


def run(model: Model, report: Report) -> None:
    check_materials(model, report)
    check_plate_stiffness(model, report)
    check_global_restraints(model, report)
    check_imperfections(model, report)
    check_shear_areas(model, report)
