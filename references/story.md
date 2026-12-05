# Research question and mechanism

**Input.** Source narrative, results and caption or work order.

**At intake.** Find the question/comparator, method, main observed result and supported conclusion. Which missing explanation could change the reading? Which qualifiers can move to the caption without overstating the finding?

**Record.** Return one row per claim with role, source locator and disposition. Assign an actual panel or graphic object ID for claims on the figure. Write the actual caption text when used, and include it in the deliverable as the work order permits.

**Final check.** Compare the finished figure and any caption with the plan. All required claims appear in the planned locations and preserve source certainty and scope. Flag missing conclusions or unsupported causal language.

## Method and tooling

Read the original research question, comparator, method, observations and conclusion. Put only the claims needed to follow the story on the figure. Move supporting assumptions, qualifiers and details to a caption when that preserves the meaning and the work order permits it. Keep the comparison group and tested scope visible if those determine how to read the result. Distinguish hypothesis, observation and interpretation. If a mechanism appears only as a proposal, retain that level of certainty in the graphic or caption.

### Reconcile a numerical comparison with its source

When a headline compares numbers and the case provides both a published claim and underlying data, trace the claim to its exact table, caption or section. Record the grouping, units, sign, statistic definition and stated precision. Recompute the displayed comparison from the source values when feasible, retain unrounded values in the evidence, and round once at the stated precision for display. If the results disagree, show the supported result and explain the discrepancy in the caption or evidence. Avoid attributing its cause without support. Preserve the paper's claim as a separate source statement when it matters.

For a grouped table that explicitly calls for x/y means, sample SDs and Pearson correlation, `scripts/check_rounded_claim.py TABLE SPEC` reports the two sets of values and the original data record IDs. SPEC is JSON with `columns` (keys group, x, y), `groups`, `decimal_places`, optional `delimiter`, and `paper` with `locator` and `reported` (keys mean_x, mean_y, sd_x, sd_y, pearson_r). Use this helper only when the work order calls for these statistics. Other cases can use the same reconciliation with their own definitions.

Create a plan like [story.json](../examples/story.json). Each item has an ID, role, destination and concise statement. Supply `source.file` and `source.locator` for sourced items. A figure item names an actual panel ID or the conclusion `takeaway`. Use `caption` for supporting material, `omit` with a reason, and `unresolved` with a reason when the essential evidence is unavailable. Run `check_interfaces.py story SCENE REPORT --plan PLAN`. Optionally add `--ledger LEDGER` after composition to check that the planned figure targets exist. Copy the selected caption text into the actual deliverable when the work order requests a caption.

Use the Journal of Cell Biology's graphical abstract guidance for compact story selection and text economy. Use the source paper or materials for scientific claims. [Journal of Cell Biology, Guidelines for Graphical Abstracts](https://rupress.org/jcb/pages/graphical-abstract)
