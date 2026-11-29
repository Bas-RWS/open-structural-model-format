# OSMF Prestress

**Status:** Draft. All rules restate Agreed decisions from [`decisions.md`](decisions.md). The decision IDs are given in brackets.

Machine-readable schema: [`schemas/prestress.schema.json`](../schemas/prestress.schema.json).

A Tendon is a prestressing cable or bar. The core stores what does not depend on a design code: the path, the steel, the jacking force and the data for the short-term losses from friction and anchor slip. Long-term losses from creep, shrinkage and relaxation depend on the code and are stored in an extension [PT1].

Tendons are stored in `structural/model.json` in the array `tendons`.

## 1. Tendon

A Tendon is an element. It has a `number` in the element sequence [O3], a `group` label [O12] and the `inactive` flag [E1]; see [`beams.md`](beams.md) §1.

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"Tendon"`, `number`, `name`, `extensions`, `group`, `inactive` | | | See [`beams.md`](beams.md) §1. |
| `path` | array of Path Point | yes | At least 2, from the start to the end of the Tendon; §1.1 |
| `material` | UUID → Material | yes | The prestressing steel. A Material with another `category` than `prestressing_steel` gives a `warning`. |
| `area` | number > 0 | yes | Steel area in m² |
| `duct_diameter` | number > 0 | no | Outer diameter of the duct in m |
| `bonding` | enum | no, default `bonded` | `bonded`, `unbonded` or `external` |
| `loadcase` | UUID → Loadcase | yes | The Loadcase in which the prestress acts. A Loadcase with another `category` than `prestress` gives a `warning` [L13]. |
| `jacking_force` | number > 0 | yes | Force at the jack in N, before losses |
| `jacking_end` | enum | yes | `start`, `end` or `both` |
| `friction` | number ≥ 0 | no, default 0 | Friction coefficient μ |
| `wobble` | number ≥ 0 | no, default 0 | Unintentional angular change k in rad/m |
| `anchor_slip` | number ≥ 0 | no, default 0 | Anchor slip (draw-in) in m at each jacking end |

### 1.1 Path

The path is a polyline through its points. A Path Point is one of:

| Form | Meaning |
|---|---|
| `{ "point": [x, y, z] }` | A global position in m |
| `{ "beam": UUID, "position": t, "y": e_y, "z": e_z }` | A point in a Beam: relative position t (0 to 1 from Node I, as [`loads.md`](loads.md) §2.3) and eccentricities in m along local y and z from the Beam axis |
| `{ "shell": UUID, "point": [x, y, z], "z": e_z }` | A point in a Shell: the global point projected onto the Shell Surface, with an eccentricity in m along local z |

Rules [PT1]:

- Two consecutive Path Points MUST NOT coincide within 1e-6 m (`error`).
- A curved tendon is given with enough points. Free forms such as parabolas and splines are approximated, as for Beams [B2].
- An eccentricity that places the point outside the Section or the thickness gives a `warning`.
- A Beam or Shell that a Path Point refers to is the host of that part of the Tendon. A `bonded` Tendon acts together with its host after grouting.

### 1.2 Force along the Tendon

The force at a distance x along the path from a jacking end follows from the jacking force and the friction [PT1]:

P(x) = P₀ · e^(−μ (θ(x) + k·x))

where θ(x) is the sum of the angle changes of the path up to x. With `both`, the force at each point is the larger of the values from the two ends. Anchor slip reduces the force near the jacking end over the length where the slip is taken up. Elastic shortening of the structure follows from the analysis.

## 2. Structural States and analysis

- A Tendon is stressed in the State in which it is added with an `add` delta, as other elements [T3, T7]. Without an `add`, it is stressed in State 0.
- The Analysis Model holds the Tendon as Loads in its `loadcase`, with `source` the Tendon, as for Free Loads [AM5]. The resultant force and moment can then be checked afterwards. A solver that models tendons as elements may use the Tendon itself instead; `generation.tendons` records which was used, `loads` or `elements`.
- Long-term losses and relaxation are calculated in a staged Task with `time_dependent` [R27]. Their parameters are in an extension.

## 3. Example

The [`examples/prestress.example.json`](../examples/prestress.example.json) file shows a bonded Tendon in the main girder with a draped path, jacked at both ends.
