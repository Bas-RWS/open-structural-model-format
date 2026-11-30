# OSMF Free Loads and Load Plane

**Status:** Draft. All rules restate Agreed decisions from [`decisions.md`](decisions.md). The decision IDs are given in brackets.

Machine-readable schema: [`schemas/free-loads.schema.json`](../schemas/free-loads.schema.json).

A Free Load is a spatial load in global coordinates. It is not attached to an element. During Analysis Model generation it is projected through a Load Plane onto the elements it hits [F1]. Element Loads are specified in [`loads.md`](loads.md). A package without Structural Model MAY also hold Free Loads and Load Planes, with the distributed analysis Loads referring to them by `source` ([`analysis-model.md`](analysis-model.md) §7) [AM13].

## 1. Load Plane

A Load Plane defines where a Free Load is projected and how it is distributed [F4]. It has the common object properties of [`core-objects.md`](core-objects.md) §1 and a `number` in its own sequence [O3]. It does not belong to a Group [O12].

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"LoadPlane"`, `number`, `name`, `extensions` | | | See [`core-objects.md`](core-objects.md) §1. |
| `points` | array of 3 points | yes | `p1`, `p2`, `p3`, global `[x, y, z]` in m [F4, F5] |
| `projection` | enum | no, default `both` | `positive`, `negative` or `both` [F11] |
| `depth` | number > 0 | yes | Search distance in m along the normal, on each searched side [F4, F11] |
| `list` | UUID → List | no | Only elements in the resolved List are loaded. Without it, all elements are eligible [F12]. |
| `beams`, `shells`, `solids` | boolean | no, default `true` | Which element types are eligible [F4, F15]. All three are `true` by default. |
| `distribution` | enum | yes | `single`, `two_way` or `multi_way` [F4] |
| `angle` | number | no, default 0 | Distribution angle in degrees, only for `single` [F5] |

### 1.1 Axes

- The x-axis runs from `p1` to `p2` [F5].
- The normal is (p2 − p1) × (p3 − p1) [F5]. The y-axis completes a right-handed system.
- The three points MUST NOT be collinear within 1e-6 m (`error`) [F10].
- `angle` is positive right-handed about the normal, measured from the x-axis [F5]. `angle` with a `distribution` other than `single` is ignored with a `warning`.

### 1.2 Eligible elements

An element is eligible when all of these hold:

- Its type is switched on by `beams`, `shells` or `solids` [F4].
- It is in the resolved `list`, if `list` is given [F12, O8]. Members of other types in the List are skipped without a `warning`.
- It is active in the Structural State of the Analysis Task [E1, T1].
- It lies within `depth` of the plane on a searched side: on the +normal side for `positive`, on the −normal side for `negative`, on both sides for `both` [F11].

## 2. Distribution

- On Beams, the load is spanned between the Beams according to `distribution` and `angle` [F4, F7].
- On Shells and Solids, the load is applied directly to the face hit along the projection, without spanning [F7].
- The distributed load MUST have the same resultant force and moment as the Free Load. The algorithm is not fixed; the Analysis Model generation settings name it [F6].
- A share of the load that lands on no eligible element is reported with a `warning` that states the lost share. It is never dropped silently [F8].

## 3. Free Loads

Every Free Load has the common object properties, a `number` in the sequence of its type [O15] and no Group [O12].

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type`, `number`, `name`, `extensions` | | | See [`core-objects.md`](core-objects.md) §1. |
| `loadcase` | UUID → Loadcase | yes | [F1] |
| `load_plane` | UUID → Load Plane | yes | [F1] |

All values are global [F1]. Force components are stored as in [`loads.md`](loads.md) §2.1 (`fx`, `fy`, `fz`; a missing key means 0) [L17]. Points are global `[x, y, z]` in m and are projected onto the Load Plane along its normal [F10].

| Type | Content |
|---|---|
| `FreePointLoad` | `position` and Force `values` in N. No moments [F2]. |
| `FreeLineLoad` | `points`: at least 2 items `{ "point": [x, y, z], "values": Force }`, values in N/m, linear between points [F13] |
| `FreeAreaLoad` | `polygon` and a distribution, §3.1 [F14] |
| `FreeTemperatureLoad` | `field`: exactly 3 items `{ "point": [x, y, z], "dt": K }` [F3, F9] |

### 3.1 Free Area Load

| Property | Type | Required | Description |
|---|---|---|---|
| `polygon` | array of points | yes | At least 3 points, without repeating the first. Closed and not self-intersecting (`error`) [F10]. |
| `distribution` | enum | yes | `uniform` or `field` [F14] |
| `values` | Force | for `uniform` | Values in N/m² |
| `field` | array of 3 Field Points | for `field` | As [`loads.md`](loads.md) §3.2 [L10, F14] |

### 3.2 Free Temperature Load

The three points define a linear temperature field. It is evaluated at the centroid of each eligible analysis element and applied as a uniform `dt`. No gradients are derived [F9]. The three points MUST NOT be collinear within 1e-6 m (`error`).

## 4. Example

The [`examples/free-loads.example.json`](../examples/free-loads.example.json) file shows a deck Load Plane with a List, and a Free Load of each type.
