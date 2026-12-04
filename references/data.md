# Data encoding and legend

**Input.** Original tables, units, group and uncertainty definitions, plus any chart to be revised.

**At intake.** Identify numeric/categorical variables, their scales, missing codes, denominators and uncertainty meaning. Check whether the work order calls for quantitative marks and whether the table is available.

**Record.** Return the variable-to-channel map, units, scale/transforms, legend definitions, and raw row/column-to-mark locations. Record missing values and all derivations.

**Final check.** Compare marks and legend against the primary data. Verify exact unit, baseline and error meaning as relevant. Inspect a grayscale view; record a color-vision check when color carries important distinctions and tooling permits.

## Method and tooling

Identify dimensions, variable types, comparison groups, units, missing codes and uncertainty before selecting marks. Use position or length on a common scale for precise comparisons, ordered luminance for sequential values, and distinct patterns, shapes or dashes plus color for categories. When area is used, ensure area encodes the quantity and make that definition clear. For diverging colors identify a scientifically meaningful center. Check that category labels, glyphs, color bins, endpoints, units and missing-value cues match the marks. Render a grayscale preview and use a color-vision simulation when available for color-critical results. Inspect the reduced version and record what still distinguishes the series.

For wide-format source CSV, run `check_interfaces.py data SCENE REPORT` for the built-in bar, line or scatter mapping. The report includes original row/column references, values, uncertainty columns and missing marks. Review the axis limits and compare actual plotted marks with source values. In other renderers keep an equivalent map, including visual channel, scale transform, data source and a note on any reshaping. Re-express only defined units and report any derivation. [Crameri, Shephard and Heron, The misuse of colour in science communication](https://pmc.ncbi.nlm.nih.gov/articles/PMC7595127/)

For repeated x observations without a documented line or fit, use a scatter panel. Match legend shapes to the marks. Inspect any overlap at the target size and record it. Use explicit source columns for asymmetric bounds; describe intervals using only their reported definition. A supplied uncertainty interval does not by itself establish a confidence level. Avoid converting a missing observation into a zero or an interpolated point.
