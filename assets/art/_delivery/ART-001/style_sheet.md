# ART-001 / production style sheet v0.3

**Status:** art-side implementation of the existing mandate; creative review pending. No new style system or product scope change.

## Character language
- One rounded head (0.23 m radius), two small forward-facing eyes, narrow cylindrical limbs, compact shoulder/pelvis shapes, dark simple footwear. Nominal 1.75 m; all variants use uniform scale, never modify joint offsets. A-pose with down-out arms. Root at feet, +Y up, +Z forward.
- Muted colors distinguish roles and silhouette without making figures photoreal or anatomically detailed. Preserve slender limbs and round head when adding accessories. Keep accessory geometry economical and close to the body; no independent skeletons.
- Base palette (sRGB hex): ink `#303B43`, body `#536671`, accent `#738E91`, face `#D8C6AA`, eye `#202A32`, shoe `#26333B`. Use existing material names for overrides. glTF PBR factors are linear RGB; JSON palette values are sRGB hex.
- Six civilian presets are included. Accessory shapes are JSON-described bone-local primitives pending runtime binding. Their rendered preview is illustrative of those exact descriptors, not a separate imported accessory mesh. No gait or personality data is authored here.

## World language
- Prioritize recognizable silhouettes: five pale sails, a tall observation saucer, brass-toned four-faced clock, compact street hardware and restrained storefront. Vancouver is fictionalized, not survey-accurate.
- Palette anchors (sRGB): sail `#F4F1E7`, concrete `#A4ABA8`, dark concrete `#66777B`, glass `#42656F`, steel `#6F8083`, bronze `#8F7251`, brass `#C2A36C`, sign `#39675E`, brick `#957165`. Opaque stylized glass; no transparent interiors. Materials use original flat-color PBR factors; no texture dependencies.
- Assets at ground origin. Kit module roots have independent local ground origins and display-only stage offsets. Each module is extracted/reset on instancing; no map or layout is implied.
- LOD0 only; simplified collision proxies provided separately. Preserve silhouette at distance, simplify mullions, dial detail, signs, small hardware and character tessellation later. No runtime budget or LOD threshold is prescribed; lead owns performance decisions.

## Approval notes
Review the character consistency and accessory read first, then landmarks at camera distance. Check readability of the clock faces and signs after engine lighting, and verify the waterfront/tower silhouette against creative direction. The previews are actual reimported model geometry, not engine screenshots. Wetness, weather, animation and runtime lighting are outside this delivery.
