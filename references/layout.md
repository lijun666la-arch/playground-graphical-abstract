# Layout and visual hierarchy

**Input.** Work-order orientation, target dimensions and language, planned panels or original canvas.

**At intake.** Identify target size, reading order, focal point and supporting detail. Locate potential crowding or size constraints. Record any defaults separately from explicit requirements.

**Record.** Return a panel and reading-order map, visual focus, minimum legibility target and checks of title, panel labels, gutter and margins.

**Final check.** Open the final render at the target size and confirm reading path, visible hierarchy and focal result. Check fit, label collisions and gutters. Geometry alone is insufficient evidence of visual hierarchy.

## Method and tooling

Plan a one-page reading path at the stated output dimensions. Default to question, method, core result, then conclusion. Use a clear focal result, adjacent labels and legends, consistent alignment and panel gutters, and a shared hierarchy of study title, panel title, label and footnote. Bring graph or mechanism details close enough to be read at the target display/print size. Follow prescribed panel order, language or orientation when supplied. Avoid laying graphic arrows over panel titles or crossing unrelated panels.

Use `check_interfaces.py layout SCENE REPORT` and optionally `--reading-direction rtl` for a right-to-left reading path. It checks canvas bounds, panel boxes, panel overlap and duplicate IDs and reports a coarse geometric order. Open the actual target-size render and verify reading order, glyphs, margins, focal point, label collisions and legend placement. Geometry and text-bound checks complement the rendered inspection. [Rougier, Droettboom and Bourne, Ten Simple Rules for Better Figures](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003833)
