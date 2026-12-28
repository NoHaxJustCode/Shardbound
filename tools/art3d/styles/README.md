# Style samples (Persona 5 x Monument Valley direction)

Ten looks of one street for the owner to pick from. Samples only: nothing in the town has been restyled, and none of this
has been tried in Unreal. All shapes and pictures are original.

    python geo.py <town|dream|slant> <passes>     # build the simplified street and render its passes (needs MIRA=<dir>)
    python looks.py <passes> <out> [numbers]      # draw the ten looks from those passes

`MIRA` holds the files from `art-source/characters/mira` (default `/tmp/mira`).

How each step would run in Unreal:

| In the sample | In Unreal |
|---|---|
| Flat colour per facing, height washes | Material that picks a tone from the world normal and height |
| Ink outlines, loose and thick or thin | Post-process on depth, normal and custom stencil, nudged by a noise texture |
| Hard shadow, dots, hatching | Toon shading with a screen-space pattern in the shadow (needs a custom lighting setup) |
| Cut-out border round the hero | Custom stencil post-process |
| Sunburst, moon, stars, torn shapes | Sky material |
| Cracks | Decals |
| Paper grain, print misalignment | Post-process |

## Detailed version (owner's feedback: more texture and detail, realistic colours)

    python geo.py day <passes>; python geo.py face <passes>
    python rich.py <passes> <out>      # ordinary day, danger, close-up of the Lancer

In Unreal the stone, plaster, tile and wood drawings would be world-aligned textures, the plants and belongings real
meshes, the soft background depth of field. The strokes on the Lancer would be painted onto her own textures.
