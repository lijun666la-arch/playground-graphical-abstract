# Scientific entities and spatial relationships

**Input.** Source figures, descriptions, legends, scale information and editable original if supplied.

**At intake.** List distinct entities and aliases. Check containment, adjacency, direction, sign, extent and evidence for scale. Record any unknown endpoints, ambiguous aliases or inconsistent scale information.

**Record.** Return an entity/region table and edge list with stable IDs, relation type, direction and source location. State schematic or calibrated scale per view and record changes to the supplied original.

**Final check.** Check the rendered endpoints, arrow semantics, enclosure, labels and scale against the source. A structurally valid arrow can still be scientifically wrong. Report ambiguous or unsupported relations as unresolved.

## Method and tooling

Record canonical names, aliases, entity type, level, compartment, spatial contact and whether geometry is schematic or measured. Keep the entity and material levels explicit, such as a cartridge inside a housing, or a cell inside a tissue. For every relation, record from/to, sign or direction, type, source and uncertainty. Flag ambiguous names, conflicting directions and unknown positions. Use the scale bar and unit only when the material supports a spatial calibration. Where a case requires multiscale views, label each scale and connect an inset to the correct parent structure.

For a simple composer panel, run `check_interfaces.py entities SCENE REPORT`. The report contains regions, nodes, directional edges and source locators. It checks entity placement, region containment, overlapping entities, edge endpoints and paths. Compare the report to the source for biological or physical meaning. For complex drawings, use the source's own notation or an appropriate documented convention and prepare an equivalent object/edge audit. The simple composer is a general diagram tool. Reserve a claim of SBGN compliance for a diagram that implements the relevant notation and passes the applicable validation. [Le Novère et al., The Systems Biology Graphical Notation](https://doi.org/10.1038/nbt.1558)
