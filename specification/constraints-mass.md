# OSMF Constraints and Mass

**Status:** Draft. All rules restate Agreed decisions from [`decisions.md`](decisions.md). The decision IDs are given in brackets. Items marked *(Proposed)* are not yet approved.

Machine-readable schema: [`schemas/constraints-mass.schema.json`](../schemas/constraints-mass.schema.json).

## 1. Constraint

A Constraint is a kinematic coupling between a source and a target [C1]. It is an element: it has a `number` in the element sequence [O3], a `group` label [O12] and the `inactive` flag [E1]. There is no Constraint Property; each Constraint stores its own settings [C2].

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"Constraint"`, `number`, `name`, `extensions`, `group`, `inactive` | | | See [`beams.md`](beams.md) §1. |
| `topology` | enum | yes | `point_to_point`, `line_to_line` or `line_to_point` [C1] |
| `coupling` | enum | yes | `rigid` (with lever arm) or `equal` (selected DOFs equal, no lever arm) [C3] |
| `coordinate_system` | enum | yes | `global` or `local` [C2] |
| `dofs` | object | yes | *(Proposed)* Coupled DOFs; see §1.2 |
| `source`, `target` | Point or Line | yes | The source (master) and target (slave) [C1]; see §1.1 |

### 1.1 Source and target

*(Proposed)* A Point is `{ "node": <UUID> }`. A Line is `{ "beam": <UUID> }` or `{ "shell": <UUID>, "edge": <integer ≥ 1> }` [C5]. A Beam used as a Line may have no Beam Property [B4].

| `topology` | `source` | `target` |
|---|---|---|
| `point_to_point` | Point | Point |
| `line_to_line` | Line | Line |
| `line_to_point` | Line | Point |

The order matters: the target follows the source [C1].

Mapping:

- `line_to_line`: a target node at relative position t along the target Line couples to the source point at the same t. t = 0 is at the start of each Line. Lines of different length are allowed [C6].
- `line_to_point`: *(Proposed)* the target Node couples to the point on the source Line closest to it (orthogonal projection). If the projection falls outside the Line, the Constraint is invalid (`error`).

### 1.2 DOFs

*(Proposed)* `dofs` has one key per DOF (`x`, `y`, `z`, `xx`, `yy`, `zz`) with the value `"coupled"` or `"free"`. A missing key means free. At least one DOF MUST be coupled (`error`).

*Example:* a rigid link that transfers all forces is

```json
"dofs": { "x": "coupled", "y": "coupled", "z": "coupled", "xx": "coupled", "yy": "coupled", "zz": "coupled" }
```

### 1.3 Local axes

With `coordinate_system` = `local` [C4]:

- `point_to_point`: local axes follow from the vector source → target with the Beam rule [B7]. If source and target coincide (closer than 1e-6 m), only `global` is allowed (`error`).
- Line constraints: the axes of the source Line.

### 1.4 Rules

- Releases act between element end and Node; Constraints act on Nodes. They do not conflict [C7].
- The same target DOF as a target in two Constraints is invalid (`error`) [C7].
- A target DOF that also has a Simple Support on that DOF is invalid (`error`) [C7].

## 2. Mass

Mass is translational only. There is no rotational mass or mass moment of inertia [S1]. A Mass has a `number` in its own sequence [O3] and no Group [O12].

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"Mass"`, `number`, `name`, `extensions` | | | See [`core-objects.md`](core-objects.md) §1. |
| `value` | number > 0 | yes | Total mass in kg [S2] |
| `node` | UUID → Node | one of | *(Proposed)* Concentrated mass at a Node |
| `beam` | UUID → Beam | one of | *(Proposed)* Mass spread uniformly over the Beam. `value` is the total, not per length [S2]. |

Rules:

- Exactly one of `node` and `beam` (`error` otherwise).
- Mass on an inactive Beam is skipped with a `warning` [E1].
- Mass can also be generated during Analysis Model generation from self-weight or Loadcases with factors. Generated mass is not duplicated as explicit Mass [S4]. The generation settings are specified with the Analysis Model.

## 3. Example

The [`examples/constraints-mass.example.json`](../examples/constraints-mass.example.json) file shows a rigid Point-to-Point Constraint, a Line-to-Line Constraint between a Beam and a Shell edge, and two Masses.
