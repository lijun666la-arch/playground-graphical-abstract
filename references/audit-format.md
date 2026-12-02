# Five-check record format

Use a single JSON file with the original string `case_id` and an `interfaces` map. The five required keys are `story`, `entities`, `data`, `layout`, `export`. Each key has an `intake` and a `final` entry. Write intake before starting the figure. Append final findings after checking the produced files. See [the synthetic intake example](../examples/intake-audit.json).

Each entry has a `status`, a specific `finding`, and a list of `evidence` objects with `file` and `locator`. Use locators such as a PDF page and panel, SVG object ID, CSV record and column, or a named JSON field. Paths must resolve under the supplied `--root`. Use `--root /` for a Harbor run and paths like `input/case.json` or `app/output/figure.svg`. Keep the audit in the work directory and reference it or copy it to output as allowed by the case contract.

- Intake statuses are `ready`, `blocked`, `not_applicable`. A ready finding identifies evidence available for the specified scope. Any required component that cannot be supported gets a blocked finding with a reason, even if other parts can proceed.
- Final statuses are `passed`, `partial`, `blocked`, `not_applicable`. Use partial for supported work with a remaining material or verification gap, identifying both the completed and unresolved scope. Pass only after the interface's dedicated final check. For blocked or not applicable, explain the reason and include available evidence.
- The script requires evidence for ready, passed and partial. It reports partial or blocked interfaces as open. A successful script exit only validates the record and file references.

```sh
python3 -B scripts/check_audit.py intake examples/intake-audit.json --root .
python3 -B scripts/check_audit.py final /app/work/audit.json --root /
python3 -B scripts/check_audit.py final /app/work/audit.json --root / --interface export
```
