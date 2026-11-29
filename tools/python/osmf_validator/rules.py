"""Specification rules on single objects that a JSON Schema cannot express."""

from __future__ import annotations

import numpy as np

from .findings import Report
from .model import Model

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


def run(model: Model, report: Report) -> None:
    check_materials(model, report)
    check_plate_stiffness(model, report)
