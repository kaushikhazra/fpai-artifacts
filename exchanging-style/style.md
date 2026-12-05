# The user's legend

The user's own key to the marks on the hand-drawn pages, as drawn and said on camera in the episode. It is a record of those marks, not a template: there is nothing here for you to fill in.

The page numbers are the files in [`pages/`](pages/), in the order they were shown.

| Mark | What it means | Where |
|---|---|---|
| Oval | A concept or a target | page 2 |
| Box | A step | page 2 |
| Solid arrow | A direct relation | page 2 |
| Dashed arrow | An indirect relation | page 2 |
| Two small boxes with a big block arrow | On going or moving | page 2 |
| Hatched shadow on a box | One meaning: **important, highlighted.** A shadowed box is an important step; a plain box is a step in between. When a shadowed box says *This is discussed* (page 3) or *We discussed this* (page 5), it is an important note to the AI that the part has already been discussed, so do not process it again. The words carry that message; the shadow only says it matters. | pages 2, 3, 5 |
| Words in `{curly braces}` | An instruction to the AI, not text for the page | pages 4, 5 |

## In software diagrams

Said on camera while the software diagram on page 3 was being read back. A software diagram shows a system as it is, not a train of thought, so a few marks change.

| Mark | What it means | Where |
|---|---|---|
| Arrow with a head at both ends | Talks both ways: communication goes out and comes in | page 3 |
| Dashed vertical line | A system boundary | page 3 |
| Dotted outline | An external system: not part of the solution | page 3 |
| Small box with a circle at the bottom | A phone | page 3 |
| Tall rectangle | A server | page 3 |
| Cylinder | A database | page 3 |
| No shadows | A software diagram takes no shadows: a shadow belongs to a mind map or a thinking page | pages 3, 4 |

![The user's legend, page 2](pages/02-legend.jpg)

How the AI read each of these as it happened, including where the user corrected it, is in [`understanding.md`](understanding.md).
