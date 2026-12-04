# Synthetic training example — ceramic filtration

This is a fictional instrument workflow. Its table illustrates the interface.

## Question

Can a layered ceramic filter lower outlet turbidity compared with a plain filter at matched flow?

## Methods

Feed water is passed through one replaceable ceramic cartridge, then sampled at the outlet. The cartridge sits in a dedicated filter housing. Plain and layered cartridges are tested at equal nominal flow. An optical turbidity meter measures each outlet sample. Feed-to-cartridge, cartridge-to-outlet, and outlet-to-meter represent sample flow.

## Results

See measurements.csv. Plain and layered are cartridge groups. Flow is in mL/min and turbidity is in NTU. The reported error is the sample standard deviation of three runs for each group and condition.

## Interpretation

Layered cartridges had lower measured outlet turbidity at the three tested flow settings. Performance outside those settings was not evaluated.

## Authorized revision

Update the sampled stream label from “Outlet sample” to “Filtrate”. Keep all other graphic objects.

## Synthetic scatter exercise

For a separate fictional bench check, compare turbidity versus water temperature in scatter.csv. The rows are observations in acquisition order, so two observations share 35 °C. The low and high columns are supplied asymmetric intervals for each observation. Their confidence level is unspecified. A missing layered observation at 50 °C has no interval. No trend or interpolation was supplied.

## Authorized style revision

For the separate outlet drawing, change the sample point fill from teal #188787 to blue #355b96 and retain the label, its outline and all other styles and geometry.

## Synthetic section calibration

The demonstration cartridge section uses 0.1 mm per local SVG unit. The vessel section contains an inner cartridge region and that region contains a ceramic core. The drawing includes a 10 mm scale bar to represent 100 local units. This calibration applies only to this separate section.
