# From work order to accepted deliverables

Use original case file names, versions and specifications. The official cases can request separate creation, data-plotting and editing operations. Inventory each operation with its deliverable ID, original evidence, required and protected parts, destination filenames, acceptance checks and current status. Start with the actual visible file inventory and the stated output contract. Open the source; labels and filenames can be misleading.

| Operation | Before drawing | Acceptance evidence |
| --- | --- | --- |
| Create a source-bound figure or mechanism | Match the named source paper, figure panel, caption and relevant methods. Record exact entity identities, location, direction, scale and evidence strength. Inspect the original page and any legend where text extraction loses the diagram's spatial meaning. Put findings tied to different conditions in separate lanes or use clear condition labels when the source requires them. | Key elements and relationships map back to precise locations; the visual agrees with direction, compartment, scope and qualifiers. Inspect final text, symbols and boundaries on the rendered page. |
| Plot provided source data | Inspect original table names, headers, units, group definitions, replicate structure and missing values. Map each requested curve/series and every data transformation. Choose a chart suited to the requested comparison and scale. | Audit at least the reported headline values and every source column or transform. Preserve the exact file, row/cell, mapping, legend, unit and error definition. Validate missing-value behavior and inspection renders. |
| Edit supplied original artwork | Open a rendered baseline, record the original hash and inventory the exact changed and protected objects. Verify that labels, legend entries and styles you propose to touch are within the authorized scope. Select unique original IDs or scoped matches. | Verify authorized changes against the original values and check protected objects, groups, geometry and dependent assets. Deliver the edited native source and genuine previews. If requested, provide baseline and edit previews at the same size for direct comparison. |

A simple work order can use one row per operation. Complex cases may need one row per panel, then an entity/relationship or data ledger. Use the [five-check record](audit-format.md) across the actual deliverables. Open a first valid preview early. Timebox font, renderer and layout recovery so one problematic panel leaves time to save the supported part of the case. Treat an unavailable source, an unresolved scientific claim and a runtime failure as distinct findings, with affected scope and the next check required.

## Closing the result contract

Keep case-specific filenames and structured fields. Read the original `output_contract`, including nested required keys, exact types and path conventions. Check every result file while it is still possible to correct it. The helper verifies case identity, JSON syntax, an explicit top-level `required` list when present, and any nested fields and artifact paths provided by the Agent. Use your own explicit pointers when the contract is written as prose or uses a different schema. Use the case's full schema validator if provided.

The helper accepts `--field /pointer=type` for JSON field types and `--artifact /pointer=kind` for artifact checks. Available artifact kinds are `svg`, `svg-text` (at least one live SVG text element), `png`, `pdf`, `json` and `file`. It checks structure and computes hashes. Open/render the exports to check actual fonts, page count, fidelity, color profile and geometry following [the runtime instructions](runtime.md#check-on-disk). When a file is unavailable, use the original contract's partial/error representation and check the files actually delivered.

## Fictional delivery check

Save the edited ceramic example's editable source, PNG and PDF in an existing `$work` directory as `figure-edited.svg`, `figure-edited.png` and `figure-edited.pdf`. The following illustrates the public demonstration case's keys. Official runs use their own contract.

```sh
cat > "$work/result.json" <<'JSON'
{"case_id":"synthetic-ceramic","status":"complete","uncertainty":["Scope is limited to the fictional example"],"artifacts":{"source":"figure-edited.svg","preview":"figure-edited.png","pdf":"figure-edited.pdf"}}
JSON
python3 -B scripts/check_delivery.py examples/case-example.json "$work/result.json" \
  --field /status=string --field /uncertainty=array \
  --artifact /artifacts/source=svg-text --artifact /artifacts/preview=png --artifact /artifacts/pdf=pdf
```
