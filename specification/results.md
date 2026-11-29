# OSMF Results

**Status:** Draft. All rules restate Agreed decisions from [`decisions.md`](decisions.md). The decision IDs are given in brackets.

Result values are always stored in external result files, whatever their size [P1]. They are HDF5 files with the extension `.smr`, next to the package [G3]. The description of each result is stored only in the `.smr` file, as attributes. The JSON of the package holds no result objects. The manifest records which Case is in which file, with a checksum [P8, G4a].

## 1. File layout

```
/                                   root attributes [G4]
├─ entities/<analysis-model-UUID>/  entity list of one Analysis Model
├─ cases/<case-UUID>/               one Analysis Case or plain Combination
│   ├─ [1/, 2/, …]                  sub-results, only when they exist [R6]
│   └─ <quantity>/                  positions, values
└─ envelopes/<UUID>/                Envelope, Combination with choices or Scaled Modes
    ├─ configurations
    └─ <quantity>/                  positions, values, accompanying, governing
```

- The root attributes are the format version, project UUID, file UUID, generator and creation date [G4].
- An entity list holds the UUIDs of the Analysis Model nodes and elements as 36-character text. It is stored once per file. Datasets index into it [G4, P2].
- Results refer to Analysis Model UUIDs, never to solver numbers [P2].
- By default there is one `.smr` file per Analysis Task. Combinations and Envelopes may use their own file [G4a].

## 2. Case group

`cases/<case-UUID>/` has these attributes [G4, P2]:

| Attribute | Content |
|---|---|
| `label` | Name of the Case |
| `task`, `analysis_model`, `structural_state` | UUIDs, as in the snapshot of the Case [R19] |
| `analysis_type` | The `kind` of the Analysis Type |

A response spectrum Case is stored as a Case group with the peak values, all ≥ 0 [R26]. A Combination without ranges, `either`, Scaled Modes or a response spectrum Case is a plain sum. It is stored as a Case group under its own UUID [P10].

## 3. Quantity group

Each quantity group holds [G4, P2]:

| Item | Content |
|---|---|
| `values` | float64 array: entities × [positions] × components. Chunked and compressed. |
| `positions` | Optional: Beam positions, section points or shell layers; see §5 |
| attribute `components` | The component names, in the order of the last axis |
| attribute `units` | The SI unit of each component, for information only. Values are always in the units of [`conventions.md`](conventions.md) §3 [U1]. |
| attribute `coordinate_system` | `global`, `element_local` or `node_local` [P2] |
| attribute `location_type` | `node`, `element_node`, `element_centroid`, `beam_position` or `evaluation_point` [P3] |
| attribute `entities` | The Analysis Model UUID of the entity list |

Element-node values are stored unaveraged. Averaging at nodes is postprocessing [P4].

An entity without a value, for example in a Combination over different Analysis Models [R17], has NaN. The application reports it with a `warning` [P11].

## 4. Quantities

The names are short and follow the components of the Loads [P9, L17]:

| Quantity | Components | Location | Axes |
|---|---|---|---|
| `node_displacement` | `ux uy uz rx ry rz` | node | global [P5] |
| `node_reaction` | `fx fy fz mx my mz` | node | global [P5] |
| `beam_force` | `n vy vz mt my mz` | Beam positions | element local [P5] |
| `beam_section` | `sx ex epl` | Beam positions × section points | section axes [P5a] |
| `spring_force` | `fx fy fz mx my mz` | element | element local [P5, K6] |
| `spring_deformation` | `dx dy dz rx ry rz` | element | element local [P5, K6] |
| `shell_force` | `nx ny nxy mx my mxy qx qy` | element node or centroid | element local [P6] |
| `shell_stress` | `sx sy txy s1 s2 von_mises` | element node or centroid × layers | element local [P6] |
| `solid_stress` | `sx sy sz txy tyz tzx s1 s2 s3 von_mises tmax` | element node or centroid | global [P7, V4] |
| `solid_strain` | `ex ey ez gxy gyz gzx` | element node or centroid | global [P7] |

Sign conventions:

- Beam forces act on the cut face with outward normal +x. They are positive in the positive local directions, so `n` > 0 is tension [P5].
- A reaction is the sum of the Simple Support and the Ground Springs at the node [P5].
- Spring deformation is u_J − u_I in local axes, positive for elongation. Ground Spring deformation is the node displacement along the local axis [K6].
- `beam_section` is required for Nonlinear static with material nonlinearity and optional otherwise [P5a].
- `sx` of `beam_section` and `sx`, `sy` of `shell_stress` include the self-equilibrating stress of a temperature profile ([`loads.md`](loads.md) §2.4) [L24, L25]. The principal and Von Mises stresses are computed from these totals.
- Warping bimoment, Solid plastic strain, energy and damage are stored in an extension [P5, P7].

## 5. Positions

- Beam positions are relative, 0 to 1 from Node I [P3, P5].
- Section points are `(y, z)` in section axes, in m. The solver chooses the points or fibres [P5a].
- Shell layers: at least top (+z), middle and bottom; any number is allowed [P6]. A layer position is relative through the thickness, from −1 at the bottom face to +1 at the top face, so that it stays valid where the thickness varies [H7, P12].

## 6. Extremes

Envelopes, Combinations with choices and Scaled Modes are stored under `envelopes/<UUID>/` [G4, P10]. Each quantity group holds:

| Item | Shape | Content |
|---|---|---|
| `values` | entities × [positions] × components × 2 | Maximum and minimum of each component [R5] |
| `accompanying` | entities × [positions] × components × 2 × components | For the maximum and the minimum of each component, all components in the governing situation [P10] |
| `governing` | entities × [positions] × components × 2, integer | Row of `configurations` that governs [R5, P10] |

`configurations` lists each governing situation once [P10]. It is a one-dimensional array of JSON text [P13]. Each row is one of:

- `{ "case": UUID, "sub_index": n }` for an Envelope member; `sub_index` only for a Case with sub-results.
- `{ "terms": [{ "case": UUID, "factor": f }, …], "modes": [{ "scaled_modes": UUID, "sub_index": n, "sign": 1 or -1 }] }` for a Combination: the factor chosen for each Case and the mode and sign chosen for each Scaled Modes term [R15, R18].
- `{ "sub_index": n, "sign": 1 or -1 }` for Scaled Modes.

For a nested Envelope, the row refers to the underlying Case or Combination situation, not to the nested Envelope.
