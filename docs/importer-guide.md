# Importer Guide

**Status:** Informative. This guide is not part of the specification. Where it
differs from [`specification/`](../specification/), the specification wins.

This guide collects the rules that writers of importers from analysis programs
need and that the specification leaves to them. It started from the trial
import of 30 small 2D models from Oasys GSA; GSA record names are given as
examples. The same questions come up for every program.

## 1. Packages and Analysis Models

- A program model without separate members (only analysis elements) becomes an
  Analysis Model without Structural Model. This is allowed; keep the element
  and node numbers of the program [O14, O16].
- Each variant of the mesh is its own Analysis Model, for example a perfect and
  an imperfect geometry, or a 2D and a 3D calculation of the same structure
  [AM11].
- A program setting that restrains DOFs for the whole model (GSA `SPEC` with
  structure type `PLANE`) becomes `global_restraints` of the
  Analysis Model, not a support at every node ([`analysis-model.md`](../specification/analysis-model.md) §2.1).

## 2. Cases, Combinations and Envelopes

| In the program | In OSMF |
|---|---|
| Load case (GSA `LOAD_TITLE`) | Loadcase |
| Analysis case with its own load description, also with factors (GSA `ANAL`, "1.2L1 + 1.5L2") | Analysis Case in an Analysis Task, with `loads` = Loadcase × factor [R10] |
| Combination of results (GSA `COMBINATION`, "C1 + 0.84A2") | Combination |
| "A1 or A2" | `either` with two terms |
| "(0.3 or −0.3)A20" | `either` with two terms, factors 0.3 and −0.3 |
| "C11 to C13", envelope over cases | Envelope |

- An analysis case is always a Case, also when it is only a factored sum of
  load cases. For a nonlinear Task it must be, because there the loads act
  together in one calculation.
- A Combination that is a plain sum is not stored in the `.smr` [P15]. Store
  the results of the Cases and let the reader add them.
- A load case without a type (GSA `UNDEF`) gets `category` = `unknown` [L26].
  Map the other types to the nearest category, for example GSA `DEAD` to
  `permanent`.

## 3. Local axes

OSMF computes the local axes of a Beam from its nodes ([`conventions.md`](../specification/conventions.md) §4) [B25]:

- y = (Z × x) / ‖Z × x‖, horizontal;
- for a vertical member (‖Z × x‖ < 1e-6), y = +Y;
- z = x × y.

Programs agree on this for members that are not vertical. For vertical members
they differ:

| Program | Vertical member, x up | Difference from OSMF |
|---|---|---|
| GSA, RFEM, IDEA StatiCa | y = +Y | none |
| SAP2000, ETABS | axis 2 = +X, axis 3 = +Y; in OSMF terms y = −Y, z = +X | 180° about x |
| Tekla Structural Designer | y = +X | 90° about x |

- When the program axes differ from the OSMF axes by a rotation about x, add
  that rotation to the Section `rotation` of the Beam Property, so that the
  section stays in place, and turn the element results with it.
- An orientation node or angle in the program (GSA `EL` fields) gives the
  program axes. Compute them, compare with the OSMF axes and store the
  difference as the Section rotation.
- Check the axes on a few members of each direction before importing results.

## 4. Results

- Write results against the Analysis Model UUIDs, never solver numbers [P2].
- `node_reaction` is the force of the supports on the structure [P20]. Most
  programs report it so; check the sign on a support with a known load.
- Check the sign of `my` on a simple beam: with z up, the span moment is
  negative and dM/dx = `vz` [P5, B25]. An end-of-member equilibrium check
  against the reactions at the supports catches sign and axis errors.
- A program that reports a quantity for part of the entities (only the main
  nodes, only beam elements) writes `entity_index` [P19]. Do not fill the
  other rows with NaN: NaN means a value was expected and is missing [P11].
- In a geometrically nonlinear Case, element results are in the deformed
  element axes in most programs. Write `coordinate_system` = `element_deformed`
  [P21]. A program that reports them in the stored axes writes
  `element_local`. Find out which one the program does: in GSA the end forces
  differ from those in the stored axes by N × θ.
- The modes of a buckling or modal Case are sub-results `1/`, `2/`, … with
  `load_factor` or `frequency` (Hz) [R6, P22]. Do not add other attributes:
  readers ignore them with a `warning` [P23].

## 5. Imperfections

Most programs store an imperfect geometry as moved node coordinates, without
saying how it was made. Import the perfect geometry when you can, and describe
the imperfection with an Imperfection object ([`calculations.md`](../specification/calculations.md) §7). Choose the kind in this order:

1. **`sway`**: the offsets are linear in the height, in one horizontal
   direction (an inclination φ). Check that the fit is exact.
2. **`bow`**: the offsets are zero at the member ends and follow a sine or a
   parabola along the member. On a Structural Model, use a List of Beams; on
   an Analysis Model only, use the chain of `beam2` elements of the member
   [R30].
3. **`shape`**: the offsets are a mode of a buckling or modal Case **that is
   in the same package, on the same Analysis Model, with its results**. Only
   then can a reader rebuild the offsets.
4. **`offsets`**: in every other case, for example when the shape is an
   analytic function rather than the computed mode, or when the mode comes
   from another model. This kind always works.

When the program gives both the perfect and the imperfect model, import the
perfect one as the Analysis Model and put the difference in the Imperfection.
Equivalent horizontal forces are ordinary Loads, not Imperfections.

## 6. Checking an import

- Run the reference validator on every package: `python -m osmf_validator
  model.smf` ([`tools/python/`](../tools/python/)).
- An import is clean when it gives no `error` and every `warning` is
  understood. A warning that something is missing from the program (for
  example the shear-area warning [M12] for sections without shear areas) is
  correct and should stay.
- Compare a few results with the program output by hand: a reaction, a
  displacement and the moment at a known location.
