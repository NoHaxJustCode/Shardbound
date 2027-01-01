# PBR and high-fidelity surface depth — D047

**Confirmed:** The owner wants stylized 3D anime fantasy with PBR materials and hyperrealistic parallax occlusion mapping (POM). Original characters and environment architecture remain ours; the supplied image is a quality/mood reference, not an asset or exact layout to reproduce. Blender + Unreal Engine 5.9 only. Full fidelity and numerical budgets below are proposed until tested.

## Visual target

A stylized hero should look at home in a richly textured world: expressive faces, smooth readable shapes, hand-painted color variation, tactile stone and timber, warm light, cool shadow, atmosphere and foliage. PBR describes how a surface responds to light; it need not be photorealistic in shape or palette. Don't bake directional illumination into albedo. Present material roughness and indirect lighting without losing the approved silhouette or readable combat effects.

## Material contract

| Map | Convention |
|---|---|
| Base color `_D` | sRGB; diffuse pigment, no baked directional light |
| Tangent normal `_N` | DirectX/Unreal Y convention, normal-map compression, no sRGB |
| Packed `_ORM` | Linear; R ambient occlusion, G roughness, B metallic; dielectric stone/wood/plaster have metallic 0 |
| Height `_H` | Linear 16-bit source grayscale preferred; white is high, black recessed; verify engine import precision/mips |
| UV and scale | Valid tangent basis, physically consistent texel density, seamless tiling where needed; report world size per tile |

Use original Blender-authored source and document reproducible generation; no unauthorized external art or AI image generation. Prefer 2K for close-viewing materials, 4K only when justified by visible texel density and measured memory. Smaller maps are acceptable for distant or flat props. Do not resize low-resolution assets and label them high-detail.

## Selective POM strategy

- First material: original uneven cobblestone with readable mortar, edge wear, small surface detail and realistic matte roughness. Target 2 m per UV tile, ~2.5–4 cm apparent relief, height ratio ~0.015–0.020 (proposed).
- World surfaces: cobbles, stone walls, carved masonry, wood planks, brick/plaster chips and terrain patches. Evaluate one set at a time.
- Use view-dependent bounded ray march with higher steps at oblique views, refinement at height intersection, stable gradients/mips, grazing-angle and distance fade. Avoid swimming and extreme offsets. Include static/no-POM fallback. If POM is unavailable, preserve normal map and PBR appearance rather than a missing material.
- Do not force POM on faces/skin, thin leaves, hair, distant landscapes, translucent surfaces or every prop. Use actual modeled relief for visible silhouettes, steps, walkable edges and collision. POM changes shading and sampled UVs, not physical mesh shapes/collision.
- Keep self-shadowing/pixel depth offset optional and unshipped until shadow artifacts and performance are verified. Choose a limited area to test PBR under existing wild-land two-tone post-process; compare with the pass disabled in an isolated scene, and preserve the stylized look.

## Quality gates (proposed engineering acceptance, not results)

1. Reproducible source bake; correct channels/colorspace, seamless maps, normal and height agree, stable tangent basis, no artifacts or unauthorized assets.
2. Unreal 5.9 shader compile and asset import; test flat/normal-only and POM side-by-side, same geometry and lighting. Verify UE’s texture format, height precision, wrap/mip behavior and material fallback. One writer for generated Content; no binaries committed.
3. Inspect from close, standard third-person distance, grazing angle, moving camera and multiple lighting directions. Compare 1080p, native 1440p and 4K screenshots, ground relief, painted color, edge seams, shadow interaction and two-tone pass. No shimmer or obvious warping; player readability retained.
4. Measure on RTX 5080 with native 1440p, repeatable camera route, same scalability/lighting, warm shader cache. Proposed 60+ fps gameplay target (16.67 ms frame budget), target <1 ms additional GPU time for initial cobble patch; profile and reduce ray steps/coverage as needed. Capture GPU frame timings, POM on/off, VRAM and texture streaming warnings; do not infer performance from an image.
5. Approval gate: owner sees actual in-engine comparisons, not Blender render alone. Apply to tutorial village first after approval; only then expand wood, stone and other assets. Keep packaging and gameplay smoke tests passing. Cinematics remain native 30 fps (D048); higher-fidelity material changes must not slow playback.

## Work ownership

- Art: Cobble source bake, reference-guided painted palette, provenance and visual check.
- Rendering: isolated material importer/preview, angle-adaptive POM and fallback, no edits to live town assets until Editor QA.
- QA: compile/cook, compare POM off/on and post-process, profile frame pacing and capture screenshots. Verify source-generated assets can reproduce the sample.
- Coordinator: publish a focused branch, verify actual results and maintain handoff. Do not mark final art or production rollout complete before user playtest.

Status: requirement confirmed; initial material implementation in progress. No runtime comparison yet.
