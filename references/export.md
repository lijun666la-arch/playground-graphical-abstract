# Editable source and export

**Input.** Required editable format, original assets, target formats, dimensions, DPI, font and print requirements.

**At intake.** Confirm available editable inputs and actual renderer, required fonts or coverage, dimensions and output profile. Distinguish required specifications from defaults and identify unavailable tools or assets.

**Record.** Return edited or newly composed editable source and real exports, with source hash, paths, requested versus observed dimensions/DPI, font checks, color/print profile and any format limitation.

**Final check.** Open the editable source and actual export. Verify named layers, editable text, required format, measured dimensions, font/profile checks and visual agreement. For an edit also check the authorized scope.

## Method and tooling

Use semantic groups and stable IDs. Preserve editable text, paths, axes and legends in the source. Use `compose.py SCENE SVG LEDGER` for new composer scenes. For simple edits use `edit_svg.py ORIGINAL REQUEST EDITED RECORD` with ID/scope, original and new values and edit authority. For more involved edits use the native representation and record which objects changed. Render the exact resulting source with `export.py SVG PREFIX --dpi DPI` when it matches the requested output contract. Run `--backend browser` to check composer text bounds when Chromium is available. Confirm actual physical page size, raster pixel size and DPI, fonts, source editability, and the color or print profile. The exporter produces RGB. Use a profile-aware output tool for required CMYK or PDF/X and verify the resulting profile and font embedding before claiming conformity. Consult [runtime and export checks](runtime.md#check-on-disk) for inspection commands. [W3C SVG 2](https://www.w3.org/TR/SVG2/)

For the local edit helper, `field: "style.fill"` targets the literal fill declaration of an existing SVG element with an inline style. It also supports simple existing stroke, stroke width, dash array, font size, weight, style and opacity properties. Each operation compares the old value and preserves surrounding declarations and optional importance. For stylesheet or inherited edits, inspect all affected elements in the source-native editor and compare the protected parts. Open both baseline and final preview.
