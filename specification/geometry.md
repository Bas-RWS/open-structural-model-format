# OSMF Geometry Model

**Status:** Draft. All rules restate Agreed decisions from [`decisions.md`](decisions.md). The decision IDs are given in brackets.

Machine-readable schema: [`schemas/geometry.schema.json`](../schemas/geometry.schema.json).

The Geometry Model is limited to imports from other applications, such as IFC files or Tekla models. OSMF does not define its own geometry modelling [GM1]. The geometry itself stays in the source file. OSMF stores a reference to the file and one Geometry Object per imported object, so that structural elements can refer to it and a later import can be compared [GM2].

The Geometry Model is stored in `geometry/geometry.json` [G1, G13]. It is optional.

## 1. Geometry Import

A Geometry Import describes one imported source file [GM2].

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"GeometryImport"`, `number`, `name`, `extensions` | | | See [`core-objects.md`](core-objects.md) §1. |
| `format` | enum | yes | `ifc`, `tekla` or `other` |
| `format_name` | string | no | For `other`: the name of the format |
| `file` | string | yes | Path of the source file, relative to the package file. The file is listed in the manifest as an external file of kind `geometry_source` [G12]. |
| `sha256` | string | yes | Checksum of the source file at import [G12] |
| `application` | string | no | The application that imported it |
| `imported_at` | string | no | Date and time, ISO 8601 with time zone |

A missing source file is reported with a `warning`. The rest of the package stays readable [G12].

## 2. Geometry Object

A Geometry Object stands for one object in the source file [GM2]. It holds no geometry.

| Property | Type | Required | Description |
|---|---|---|---|
| `id`, `type` = `"GeometryObject"`, `number`, `name`, `extensions` | | | See [`core-objects.md`](core-objects.md) §1. |
| `import` | UUID → Geometry Import | yes | The import it comes from |
| `source_id` | string | yes | The identifier in the source, for example the IFC `GlobalId` or the Tekla GUID |
| `class` | string | no | The class in the source, for example `IfcBeam` |
| `checksum` | string | no | A checksum of the object as defined in the source, computed by the importing application [GM2] |

- `source_id` MUST be unique within one Geometry Import (`error`).
- A checksum is only comparable between imports made by the same application, because each application may compute it differently.

## 3. Link to the Structural Model

Every element MAY have `geometry_source`: an array of UUIDs of the Geometry Objects it was derived from [GM3]. See [`beams.md`](beams.md) §1.

- One Geometry Object may give several elements, and one element may come from several Geometry Objects.
- A `geometry_source` that refers to a Geometry Object that does not exist is reported with a `warning`.

## 4. Updating an import

A new version of a source file is imported into the same Geometry Import or into a new one. Objects are matched on `source_id` [GM2]:

| Situation | Meaning |
|---|---|
| `source_id` only in the new file | New object |
| `source_id` only in the old import | Removed object. Elements that refer to it are reported with a `warning`. |
| Same `source_id`, different `checksum` | Changed object. Elements that refer to it are reported with an `info`. |
| Same `source_id`, same `checksum` | Unchanged |

The Structural Model is not changed automatically. The application decides what to do with new, removed and changed objects.

## 5. Example

The [`examples/geometry.example.json`](../examples/geometry.example.json) file shows one IFC import with a girder and a deck slab. The first Beam in [`examples/beams.example.json`](../examples/beams.example.json) refers to the girder with `geometry_source`.
