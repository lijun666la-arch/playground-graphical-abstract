---
name: source-bound-graphical-abstract
description: Create or revise a one-page scientific graphical abstract from research sources, data, and editable originals. Use five interfaces for source extraction, entity relationships, data encoding, visual layout, and editable export.
---

# Source-bound graphical abstracts

## Read the work order

Open `/input/case.json`, the supplied `task.md` and the relevant original attachments. Resolve actual filenames, output contract, case ID, panel names, requested changes, dimensions, units and source hierarchy. Inspect original figure pages alongside extracted text when geometry or symbols matter. Preserve input files. Use `/app/work` for working files and `/app/output` for required deliverables.

Build the [per-deliverable work order](references/work-order.md) from the actual case. Identify each requested new figure, source-data chart and original-artwork edit independently. Resolve their target paths, source priority and completion criteria before choosing a drawing tool. Save an editable source and matching preview early, then resolve the highest-priority remaining gaps.

## Check each incoming case before drawing

Read all five references below for every incoming case. Start an audit using the [record format](references/audit-format.md) before authoring the scene or applying an edit. For each interface write an intake decision, a specific finding and a locator for each supporting input. Mark absent required evidence as blocked and explain what it prevents. Mark an interface not applicable only when the work order gives a reason, such as a purely qualitative case with no quantitative marks. For scoped edits, check the affected content and identify the baseline evidence used to protect the other content.

Run `check_audit.py intake` to check coverage and evidence paths. Work on the supported portion, using individual scripts when their format matches. After rendering, revisit all five references with the actual files open. Add a final finding and evidence to each interface, then run `check_audit.py final`. The checks validate audit structure and evidence paths. The Agent verifies scientific claims and rendered quality against the originals.

| Interface | Agent input and output | Method and invocation |
| --- | --- | --- |
| 1. Research question and mechanism | Original material → source-backed panel-to-claim plan. Assign each claim to the figure, caption, or a documented omission or unresolved item. | [Story and source checks](references/story.md) · `check_interfaces.py story` |
| 2. Scientific entities and spatial relationships | Source figure, caption or work order → entity, compartment, relationship and scale inventory with original locations. | [Entity and relationship checks](references/entities.md) · `check_interfaces.py entities` |
| 3. Data encoding and legend | Original tables and definitions → column-to-channel map, meaningful units and matching legend, with a per-mark audit. | [Data and legend checks](references/data.md) · `check_interfaces.py data` |
| 4. Layout and visual hierarchy | Panel plan and final-size requirements → one-page reading order, panel bounds and rendered visual checks. | [Layout checks](references/layout.md) · `check_interfaces.py layout` |
| 5. Editable source and export | Approved scene or supplied editable original → native editable output, PNG/PDF and verified export record. | [Source and export checks](references/export.md) · `compose.py`, `edit_svg.py`, `export.py` |

For a new SVG, translate the plan to the [scene format](references/methods.md#composer-contract), run the checks, and compose from that scene. Recheck story target IDs against the generated ledger. For a source-preserving edit, open a rendered baseline, locate the exact object and old value, apply only requested edits and compare the affected and protected content. For complex panels outside the helpers' geometry or chart types, use the available source-native tool and record equivalent checks. Keep any required created and edited figures separately identified in the case result.

Write `result.json` with the original case ID and the exact output contract. Attach required artifacts, sources, uncertainty, change and export evidence as allowed by that contract. Run `scripts/check_delivery.py` using the actual case, result, and required field and artifact pointers. If a source is unavailable or a check fails, preserve the valid portion and record the affected scope. See the [runtime instructions](references/runtime.md#check-on-disk).

## Run the fictional example

From this skill directory, set `work` to an existing separate directory. The [materials](examples/material.md), [CSV](examples/measurements.csv), [story plan](examples/story.json), [scene](examples/scene.json) and [scoped edit](examples/edit.json) are synthetic demonstration inputs.

```sh
python3 -B scripts/check_audit.py intake examples/intake-audit.json --root .
python3 -B scripts/check_interfaces.py story examples/scene.json "$work/story.json" --plan examples/story.json
python3 -B scripts/check_interfaces.py entities examples/scene.json "$work/entities.json"
python3 -B scripts/check_interfaces.py data examples/scene.json "$work/data.json"
python3 -B scripts/check_interfaces.py layout examples/scene.json "$work/layout.json"
python3 -B scripts/compose.py examples/scene.json "$work/figure.svg" "$work/sources.json"
python3 -B scripts/check_interfaces.py story examples/scene.json "$work/story.json" --plan examples/story.json --ledger "$work/sources.json"
python3 -B scripts/edit_svg.py "$work/figure.svg" examples/edit.json "$work/figure-edited.svg" "$work/edit-record.json"
python3 -B scripts/export.py "$work/figure-edited.svg" "$work/figure-edited" --dpi 192
```

See the [example intake record](examples/intake-audit.json) and the [five-check record format](references/audit-format.md) to review findings before running any drawing command. The example produces a 1200 × 760 editable SVG and six measurable bar marks, a scoped change record and 2400 × 1520 px PNG at 192 dpi, plus a PDF export. Use case-specific fields and paths for evaluation.

To rehearse an edit against a supplied original, use [original-label.svg](examples/original-label.svg) and [original-edit.json](examples/original-edit.json) with `edit_svg.py`. The [delivery check example](references/work-order.md#fictional-delivery-check) verifies a result document and its actual files.

The [scatter example](examples/scatter-scene.json) illustrates repeated x values, an explicitly missing record, and asymmetric source interval endpoints. Run `compose.py` and the data check with that scene. The [separate inline-style edit](examples/style-edit.json) changes only the supplied original's sample-point fill. Verify both rendered previews and the edit proof.

The [calibrated section example](examples/scale-scene.json) shows a nested compartment and a scale bar tied to the source calibration.
