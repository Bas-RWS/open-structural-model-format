# OSMF Materials and Sections

**Status:** Draft. All rules restate Agreed decisions from [`decisions.md`](decisions.md). The decision IDs are given in brackets.

Machine-readable schema: [`schemas/materials-sections.schema.json`](../schemas/materials-sections.schema.json).

Materials and Sections are shared definitions. Beam Properties and other Properties reference them [O4]. They have the common object properties of [`core-objects.md`](core-objects.md) §1 and a `number` in their own sequence [O3]. They do not belong to a Group [O12].

## 1. Provenance

All library items are copied into the project on import as standalone objects. They are never live-linked [M5].

An object copied from a library carries a `provenance` object [M6]:

| Key | Type | Required | Description |
|---|---|---|---|
| `library` | string | yes | Library name, for example `"EN 10365"` or `"EN 1992-1-1"` |
| `version` | string | yes | Library version |
| `item_id` | string | yes | Identifier of the item in the library, for example `"HEA300"` or `"C30/37"` |

The values in the project are leading. A library update never changes them [M5].

## 2. Material

A Material has four parts [M1]. Each part is a nested object [M7].

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"Material"`, `number`, `name`, `extensions` | | | See [`core-objects.md`](core-objects.md) §1. |
| `general` | object | yes | §2.1 |
| `properties` | object | yes | §2.2 |
| `strength` | object | no | §2.3 |
| `additional` | object | no | §2.4 |
| `provenance` | Provenance | no | §1 |

Linear elastic behaviour is the default. Nonlinear behaviour is optional and is specified in a later document [M2]. Damping belongs to the analysis, not to the Material [M4].

### 2.1 General

| Key | Type | Required | Description |
|---|---|---|---|
| `category` | enum | yes | `concrete`, `steel`, `reinforcement`, `prestressing_steel`, `cable`, `timber`, `aluminium`, `masonry`, `glass`, `frp` or `other` [M8] |
| `grade` | string | no | Grade name, for example `"S355"` or `"C30/37"` |

### 2.2 Properties

A Material is isotropic, or orthotropic with an `orthotropic` object [M9, M17].

| Key | Unit | Required | Description |
|---|---|---|---|
| `elastic_modulus` | Pa | yes | E |
| `poisson_ratio` | – | yes | ν, with −1 < ν < 0.5 |
| `shear_modulus` | Pa | no | G. If missing, G = E / (2(1 + ν)) [M9]. |
| `density` | kg/m³ | yes | ρ. Self-weight is derived as ρ·g from the project gravity and is not stored [M3, U4]. |
| `thermal_expansion` | 1/K | no | α |
| `orthotropic` | object | no | Orthotropic constants; see §2.2.1 [M17] |

`elastic_modulus` and `poisson_ratio` are required for an isotropic Material. An orthotropic Material has `orthotropic` instead, and then MUST NOT have `elastic_modulus`, `poisson_ratio`, `shear_modulus` or `thermal_expansion` (`error`). `density` is always required. Fully anisotropic materials are outside the core and use an extension.

#### 2.2.1 Orthotropic Material

| Key | Unit | Required | Description |
|---|---|---|---|
| `e_1`, `e_2`, `e_3` | Pa | yes | Elastic moduli along the material axes 1, 2 and 3 |
| `nu_12`, `nu_13`, `nu_23` | – | yes | Poisson ratios. ν_ij = −ε_j/ε_i under a stress along axis i, so ν_ji = ν_ij · E_j/E_i. |
| `g_12`, `g_13`, `g_23` | Pa | yes | Shear moduli |
| `alpha_1`, `alpha_2`, `alpha_3` | 1/K | no | Thermal expansion along the material axes |

The compliance matrix MUST be positive definite (`error`) [M17].

The material axes follow from the element [M17]:

| Element | Axis 1, 2, 3 |
|---|---|
| Beam | Local x, y and z of the Beam [B8]. Axis 1 is along the member, for example the grain of timber. The Beam uses `e_1` for axial force and bending, `g_12` for shear along y, `g_13` for shear along z, and √(`g_12` · `g_13`) for torsion. |
| Shell | Axis 1 is local x rotated about local z by the `material_angle` of the Shell; axis 3 is local z [H10]. The Shell uses `e_1`, `e_2`, `nu_12` and `g_12` in its plane, and `g_13` and `g_23` for transverse shear. |
| Solid | The `material_axes` of the Solid, or the global axes [V4]. |

*Example:* glulam GL24h with the grain along the member is `"orthotropic": { "e_1": 1.15e10, "e_2": 3.0e8, "e_3": 3.0e8, "nu_12": 0.4, "nu_13": 0.4, "nu_23": 0.3, "g_12": 6.5e8, "g_13": 6.5e8, "g_23": 6.5e7 }`.

### 2.3 Strength

Design codes are not part of the base Material [M4]. `strength` holds characteristic values in Pa under fixed key names, without partial factors [M10]:

| Key | Description | Typical categories |
|---|---|---|
| `f_y` | yield strength | steel, reinforcement, aluminium |
| `f_u` | tensile strength (of the wires, for cables) | steel, reinforcement, prestressing_steel, cable |
| `f_p01` | 0.1 % proof stress | prestressing_steel |
| `f_ck` | compressive strength (cylinder) | concrete |
| `f_ctm` | mean tensile strength | concrete |
| `f_m` | bending strength | timber |

Other strength values MAY be added as extra keys in Pa. The minimum breaking force of a cable depends on its cross-section and belongs to the Section. Code-specific values (partial factors, `f_cd` and so on) belong in a code extension, for example `extensions.eurocode`.

### 2.4 Additional

`additional` is a free object for values that are not part of the analysis, for example colour or a supplier code.

## 3. Section

A Section is a reusable object. It is defined in one of four ways [B14]:

| `definition` | Content |
|---|---|
| `explicit` | Explicit section properties (§3.2) |
| `parametric` | A shape type and its dimensions (§3.3) |
| `library` | A profile from a library: its designation and its explicit properties, copied in (§3.4) |
| `geometry` | User-defined or composite geometry (§3.5) |

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"Section"`, `number`, `name`, `extensions` | | | See [`core-objects.md`](core-objects.md) §1. |
| `definition` | enum | yes | One of the four above |
| `properties` | Section Properties | see below | Required for `explicit` and `library`. MAY be stored for `parametric` and `geometry` as computed values. |
| `shape` | object | for `parametric` | §3.3 |
| `geometry` | object | for `geometry` | §3.5 |
| `provenance` | Provenance | for `library` | §1 |
| `design_metadata` | object | no | Information for design checks, such as fabrication type or section class [B14] |

### 3.1 Section axes

Each Section has its own y/z coordinate system with an **origin**. The axes are parallel to the local y and z axes of the Beam (`conventions.md` §4). The Beam axis (the line I→J plus the offset) passes through the origin [B23].

- The centroid may differ from the origin. For `geometry` it follows from the coordinates. For `explicit` and `library` it is given by `properties.centroid` (default `[0, 0]`).
- For `parametric`, the origin is at the centroid of the shape.
- Solvers account for the eccentricity between origin and centroid.
- Alignment options such as "top flush" are still converted to explicit Beam offsets [B10]. The origin is part of the Section shape, not an alignment option.

*Example:* a steel girder and the same girder with a welded cover plate both have their origin at the top of the steel. When a Structural State replaces the Section [T3], the steel stays in place and only the centroid moves.

### 3.2 Section Properties

Properties are given about axes through the centroid, parallel to the Section y and z axes, not about the principal axes. Solvers derive the principal axes from `i_yz` [M11]. This matches the local axes of Beam results [P5].

| Key | Unit | Required | Description |
|---|---|---|---|
| `area` | m² | yes | A |
| `i_y`, `i_z` | m⁴ | yes | Second moments of area about y and z |
| `i_yz` | m⁴ | no, default 0 | Product of area |
| `i_t` | m⁴ | yes | Torsion constant |
| `shear_area_y`, `shear_area_z` | m² | no | Shear areas. If missing and not computed by the application, the Section has no shear deformation in that direction. An `explicit` or `library` Section without them that a Beam with element type `beam` uses gives one `warning` per Section [M12]. |
| `i_w` | m⁶ | no | Warping constant |
| `centroid` | [y, z] in m | no, default [0, 0] | Position of the centroid relative to the Section origin [B23] |
| `shear_centre` | [y, z] in m | no, default [0, 0] | Position of the shear centre relative to the centroid |

### 3.3 Parametric

`shape` has a `kind` and dimensions in m [M13]:

| `kind` | Dimensions |
|---|---|
| `rectangle` | `h`, `b` |
| `circle` | `d` |
| `circular_hollow` | `d`, `t` |
| `rectangular_hollow` | `h`, `b`, `t` (optional `r` outer corner radius) |
| `i_section` | `h`, `b`, `t_w`, `t_f` (optional `r` root radius); doubly symmetric |
| `i_section_asymmetric` | `h`, `t_w`, `b_top`, `t_f_top`, `b_bottom`, `t_f_bottom`; unequal flanges, for example plate girders |
| `t_section` | `h`, `b`, `t_w`, `t_f` |
| `channel` | `h`, `b`, `t_w`, `t_f` |
| `angle` | `h`, `b`, `t` |

`h` is measured along local z and `b` along local y. Other shapes use `geometry`.

### 3.4 Library profile

A library Section is copied in with its explicit `properties` and its `provenance` [M5]. Its shape MAY be stored in `shape` for drawing. A library Section cannot taper; convert it to `parametric` first [B13].

### 3.5 Geometry

`geometry` holds one or more `parts` and optional `bars` [M14]. Each part has:

| Key | Type | Required | Description |
|---|---|---|---|
| `outline` | array of [y, z] | yes | Closed polygon, counterclockwise, without repeating the first point |
| `holes` | array of polygons | no | Polygons inside the outline, in either direction [M16] |
| `material` | UUID → Material | no | For composite Sections. Without it, the part uses the Material of the Beam Property. |
| `active_from` | UUID → Structural State | no | The State from which the part carries load [M15]; see §3.6. |

Each bar (reinforcement or prestressing steel as a point) has:

| Key | Type | Required | Description |
|---|---|---|---|
| `position` | [y, z] in m | yes | Centre of the bar |
| `area` | m² | yes | Cross-sectional area |
| `material` | UUID → Material | yes | For example a Material with category `reinforcement` or `prestressing_steel` |
| `active_from` | UUID → Structural State | no | The State from which the bar carries load [M15]; see §3.6. |

The coordinates are relative to the Section origin, through which the Beam axis passes (§3.1). The centroid and the section properties are computed from the parts and bars, weighted by elastic modulus. Overlapping parts are invalid (`error`). A bar that lies outside every part is reported with a `warning`, because it may be intended (for example external prestressing in a box girder) [M14].

*Note:* bars contribute to the stiffness of the Section. Prestressing (tendon geometry along the Beam, prestress force, losses) is not a Section property. It is a Tendon; see [`prestress.md`](prestress.md) [PT1].

### 3.6 Construction stages within a Section

Parts and bars of a geometry Section MAY be activated in a later construction stage [M15]:

- Without `active_from`, a part or bar is active in the base model (State 0) and in every State.
- With `active_from`, it is active in that State and in every State that has it as an ancestor [T2]. It is inactive in parallel branches.
- The Section describes the final composition. For each State, the solver uses only the active parts and bars. Because the Beam axis passes through the Section origin [B23], the existing parts keep their position when the centroid moves.
- Stress history, such as stresses locked into the steel before the slab acts compositely, belongs to the analysis type, not to the Section [T4].
- An `active_from` that references a missing State is invalid (`error`). If no part is active in a State where the Beam is used, that is an `error`.

*Example:* a steel girder with a concrete slab. The steel part has no `active_from`. The slab part and its bars have `active_from` set to the State "Slab hardened". Before that State the girder carries load as steel alone, and after it as a composite section.

## 4. Taper

Taper rules are given in [`beams.md`](beams.md) §3.4 [B13].

## 5. Example

The [`examples/materials-sections.example.json`](../examples/materials-sections.example.json) file shows a steel and a concrete Material, a library HEA300, a parametric rectangle, an explicit Section and a composite geometry Section.
