---
name: source-bound-graphical-abstract
description: Create or revise a one-page scientific graphical abstract from research sources, data, and editable originals. Use five interfaces for source extraction, entity relationships, data encoding, visual layout, and editable export.
---

# Source-bound graphical abstracts

## Read the work order

Open `/input/case.json`, the supplied `task.md` and the relevant original attachments. Resolve actual filenames, output contract, case ID, panel names, requested changes, dimensions, units and source hierarchy. Inspect original figure pages alongside extracted text when geometry or symbols matter. Preserve input files. Use `/app/work` for working files and `/app/output` for required deliverables.

## Route the work order, then deliver

List the requested outputs and protected content before choosing a route. A mixed case can use more than one route. Read the relevant parts of the five references below; apply each check to the requested scope.

| Work order | First usable output | Checks before final delivery |
| --- | --- | --- |
| New complete abstract | Draft an editable page from the source narrative, figure, caption and original data. Map question, method, result and conclusion to the page or record unresolved claims. Render a first preview. | Verify all four story roles, relationship directions, data and legend if present, layout and exports. |
| Draw or replace a data figure/panel | Read the original table and labels. Draw the requested data and save the editable chart plus its row/cell mapping and first preview. | Check values, units, uncertainty, legend, missingness and requested geometry. Check story only for any explicit role, such as a results panel with `--required-role result`. |
| Edit an existing figure in a specified scope | Open the supplied original, record the target and protected objects, render a baseline, and edit a copy. | Verify old and new values, protected content and same-size before/after views. Apply story, entities and data checks only to the affected content. Use the edit proof and baseline for the protected scope. |

Keep a brief source and issue record while drawing. Save the first usable editable source and rendered preview as early as the case allows. Complete the detailed review after rendering. Use the [five-check record format](references/audit-format.md) or an equivalent record required by the work order. Mark unavailable evidence as blocked and identify checks outside scope. Use `check_audit.py` when you create the structured five-check record.

| Interface | Agent input and output | Method and invocation |
| --- | --- | --- |
| 1. Research question and mechanism | Original material → source-backed panel-to-claim plan. Assign each claim to the figure, caption, or a documented omission or unresolved item. | [Story and source checks](references/story.md) · `check_interfaces.py story` |
| 2. Scientific entities and spatial relationships | Source figure, caption or work order → entity, compartment, relationship and scale inventory with original locations. | [Entity and relationship checks](references/entities.md) · `check_interfaces.py entities` |
| 3. Data encoding and legend | Original tables and definitions → column-to-channel map, meaningful units and matching legend, with a per-mark audit. | [Data and legend checks](references/data.md) · `check_interfaces.py data` |
| 4. Layout and visual hierarchy | Panel plan and final-size requirements → one-page reading order, panel bounds and rendered visual checks. | [Layout checks](references/layout.md) · `check_interfaces.py layout` |
| 5. Editable source and export | Approved scene or supplied editable original → native editable output, PNG/PDF and verified export record. | [Source and export checks](references/export.md) · `compose.py`, `edit_svg.py`, `export.py` |

Use the [scene format](references/methods.md#composer-contract) for supported new diagrams and charts. Recheck story target IDs against the generated ledger after composition. For unsupported sources or graphics, use a suitable source-native tool and record the same evidence. Keep distinct created and edited figures separately identified in the case result.

Write `result.json` with the original case ID and the exact output contract. Attach required artifacts, sources, uncertainty, change and export evidence as allowed by that contract. If a source is unavailable or a check fails, preserve the valid portion and record the affected scope. See the [runtime instructions](references/runtime.md).

## Run the fictional example

From this skill directory, set `work` to an existing separate directory. The [materials](examples/material.md), [CSV](examples/measurements.csv), [story plan](examples/story.json), [scene](examples/scene.json) and [scoped edit](examples/edit.json) are synthetic demonstration inputs.

```sh
python3 -B scripts/check_audit.py intake examples/intake-audit.json --root .
python3 -B scripts/compose.py examples/scene.json "$work/figure.svg" "$work/sources.json"
python3 -B scripts/export.py "$work/figure.svg" "$work/figure" --dpi 192
python3 -B scripts/check_interfaces.py story examples/scene.json "$work/story.json" --plan examples/story.json --ledger "$work/sources.json"
python3 -B scripts/check_interfaces.py entities examples/scene.json "$work/entities.json"
python3 -B scripts/check_interfaces.py data examples/scene.json "$work/data.json"
python3 -B scripts/check_interfaces.py layout examples/scene.json "$work/layout.json"
python3 -B scripts/edit_svg.py "$work/figure.svg" examples/edit.json "$work/figure-edited.svg" "$work/edit-record.json"
python3 -B scripts/export.py "$work/figure-edited.svg" "$work/figure-edited" --dpi 192
```

See the [example intake record](examples/intake-audit.json) and the [five-check record format](references/audit-format.md) to review findings before running any drawing command. The example produces a 1200 × 760 editable SVG and six measurable bar marks, a scoped change record and 2400 × 1520 px PNG at 192 dpi, plus a PDF export. Use case-specific fields and paths for evaluation.
