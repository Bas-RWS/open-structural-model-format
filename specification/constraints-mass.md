# OSMF Constraints and Mass

**Status:** Draft. All rules restate Agreed decisions from [`decisions.md`](decisions.md). The decision IDs are given in brackets.

Machine-readable schema: [`schemas/constraints-mass.schema.json`](../schemas/constraints-mass.schema.json).

## 1. Constraint

A Constraint is a kinematic coupling between a source and a target [C1]. It is an element: it has a `number` in the element sequence [O3], a `group` label [O12] and the `inactive` flag [E1]. There is no Constraint Property; each Constraint stores its own settings [C2].

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"Constraint"`, `number`, `name`, `extensions`, `group`, `inactive` | | | See [`beams.md`](beams.md) §1. |
| `topology` | enum | yes | `point_to_point`, `line_to_line` or `point_to_line` [C1] |
| `coupling` | enum | yes | `rigid` (with lever arm) or `equal` (selected DOFs equal, no lever arm) [C3] |
| `coordinate_system` | enum | yes | `global` or `local` [C2] |
| `dofs` | object | yes | Coupled, free and spring DOFs [C11, C12]; see §1.2 |
| `source`, `target` | Point or Line | yes | The source (master) and target (slave) [C1]; see §1.1 |
| `node_matching` | enum | no | Only for `line_to_line`: `none`, `source_from_target`, `target_from_source` or `both`. Default `source_from_target` [C9]; see §1.1 |
| `reverse_target` | boolean | no, default `false` | Only for `line_to_line`: t on the source maps to 1 − t on the target; see §1.5 [C13] *(Proposed)* |

### 1.1 Source and target

A Point is `{ "node": <UUID> }`. A Line is `{ "beam": <UUID> }` or `{ "shell": <UUID>, "edge": <integer ≥ 1> }` [C5, C10]. Each Constraint has exactly one source and one target [C10]. A Beam used as a Line may have no Beam Property [B4].

| `topology` | `source` | `target` |
|---|---|---|
| `point_to_point` | Point | Point |
| `line_to_line` | Line | Line |
| `point_to_line` | Point | Line [C8] |

The order matters: the target follows the source [C1].

Mapping:

- `line_to_line`: a target node at relative position t along the target Line couples to the source point at the same t. t = 0 is at the start of each Line. Lines of different length are allowed [C6]. With `reverse_target`, the target position is 1 − t [C13] *(Proposed)*.
- `point_to_line`: every node on the target Line couples to the single source Node [C8]. The Node is the master, so the nodes of the Line follow it. With `rigid`, the Line moves as a rigid body with the Node. No projection is involved, and the Node may lie anywhere.

`node_matching` controls which nodes the Analysis Model generator adds for a `line_to_line` Constraint [C9]:

| Value | Effect |
|---|---|
| `none` | No extra nodes. A target node whose position t has no source node is coupled to the source displacement interpolated between the neighbouring source nodes. |
| `source_from_target` | The source Line gets a node at the position t of every target node. This is the default. |
| `target_from_source` | The target Line gets a node at the position t of every source node. |
| `both` | Both Lines get a node at the position t of every node of the other Line. |

A Beam that gets extra nodes is split into analysis elements, numbered as in [`core-objects.md`](core-objects.md) §3.1 [O16]. A Shell edge that gets extra nodes keeps them as fixed nodes in the mesh. The Structural Model is not changed.

### 1.2 DOFs

`dofs` has one key per DOF (`x`, `y`, `z`, `xx`, `yy`, `zz`) with the value `"coupled"`, `"free"` or a DOF Behaviour [C11, C12]. A missing key means free. At least one DOF MUST be coupled or have a DOF Behaviour (`error`).

*Example:* a rigid link that transfers all forces is

```json
"dofs": { "x": "coupled", "y": "coupled", "z": "coupled", "xx": "coupled", "yy": "coupled", "zz": "coupled" }
```

A DOF Behaviour makes that DOF a spring between source and target, with the form of [`springs.md`](springs.md) §4.1 [C12]:

- It is only allowed with `coupling` `equal` (`error` with `rigid`).
- Its deformation is the target displacement minus the source displacement in the axes of the Constraint, with the sign convention of [`springs.md`](springs.md) §4.2.
- With a Point target, `k`, yield and curve forces are per point, as for a Spring. With a Line target they are per m of the target Line, so N/m per m and N·m/rad per m for `k`.
- `fixed` is the same as `coupled` and `free` the same as a missing key.
- A `line_to_line` Constraint with a DOF Behaviour MUST NOT have `node_matching` `none` (`error`), so that every target node has a source node opposite it.

### 1.3 Local axes

With `coordinate_system` = `local` [C4]:

- `point_to_point`: local axes follow from the vector source → target with the Beam rule [B7]. If source and target coincide (closer than 1e-6 m), only `global` is allowed (`error`).
- `line_to_line`: the axes of the source Line.

The axes of a Line are the local axes of the Beam [B8]. For a Shell edge, local x runs along the edge from corner k to corner k + 1, local z is the local z of the Shell [H10], and local y = z × x [C12].
- `point_to_line`: the axes of the target Line, because the source is a Node [C8].

### 1.4 Rules

- Releases act between element end and Node; Constraints act on Nodes. They do not conflict [C7].
- The same target DOF as a target in two Constraints is invalid (`error`) [C7].
- A target DOF that also has a Simple Support on that DOF is invalid (`error`) [C7].

### 1.5 Line hinge between plates

OSMF has no separate line hinge object. A line hinge between two plates is two Shells, each with its own edge at the same place, and a `line_to_line` Constraint with `equal` between the edges [C12]. In the local axes of the edge, x runs along the edge, so the rotation about the edge is `xx`.

*Example:* a hinge that transfers forces but no bending moment about the edge:

```json
{
  "type": "Constraint",
  "topology": "line_to_line",
  "coupling": "equal",
  "coordinate_system": "local",
  "dofs": { "x": "coupled", "y": "coupled", "z": "coupled", "yy": "coupled", "zz": "coupled" },
  "source": { "shell": "<deck slab>", "edge": 3 },
  "target": { "shell": "<cantilever slab>", "edge": 1 },
  "reverse_target": true
}
```

A partially fixed hinge with a rotational stiffness of 2 MN·m/rad per m replaces the missing `xx` with `"xx": { "behaviour": "linear", "k": 2.0e6 }`.

Two neighbouring Shells with their local z on the same side have outlines that run in opposite directions along the shared edge. t = 0 of the source edge is then at the far end of the target edge. *(Proposed)* [C13] `reverse_target` (boolean, default `false`, only for `line_to_line`) maps a source point at t to the target point at 1 − t, so that the example above has `"reverse_target": true`.

## 2. Mass

Mass is translational only. There is no rotational mass or mass moment of inertia [S1]. A Mass has a `number` in its own sequence [O3] and no Group [O12].

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"Mass"`, `number`, `name`, `extensions` | | | See [`core-objects.md`](core-objects.md) §1. |
| `value` | number > 0 | yes | Total mass in kg [S2] |
| `node` | UUID → Node | one of | Concentrated mass at a Node [S5] |
| `beam` | UUID → Beam | one of | Mass spread uniformly over the Beam. `value` is the total, not per length [S2]. |

Rules:

- Exactly one of `node` and `beam` (`error` otherwise) [S5].
- Mass on an inactive Beam is skipped with a `warning` [E1].
- Mass can also be generated during Analysis Model generation from self-weight or Loadcases with factors. Generated mass is not duplicated as explicit Mass [S4]. The generation settings are specified with the Analysis Model.

## 3. Example

The [`examples/constraints-mass.example.json`](../examples/constraints-mass.example.json) file shows a rigid Point-to-Point Constraint, a Line-to-Line Constraint between a Beam and a Shell edge with `node_matching`, a Point-to-Line Constraint from a Node to a Beam, the line hinge of §1.5, and two Masses.
