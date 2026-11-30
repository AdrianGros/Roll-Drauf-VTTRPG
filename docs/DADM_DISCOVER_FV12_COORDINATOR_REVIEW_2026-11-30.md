# FV12 source inventory · coordinator qualifications

Status: bounded review only30Nov, permanent. Source report remains immutable; no implementation.
The absence of raster fill, triangle/random-polygon/roughness tips and coast-following waves
is supported by the cited source. Sea-background strokes and the existing light coast halo
are not the requested waves. The64MiB history cap, before/after8Bperpixel cost and need to
preflight before mutation are real design constraints, not reasons to clear history silently.

**Correct the hidden-layer implication.** targetLayer first chooses a visible compatible layer,
or finds a hidden candidate when none is visible, but subsequently returnsnull for that hidden
candidate on every nonquiet write (app.js765–769). quiet calls support display/read-only target
inspection. Existing writes already refuse hidden layers; this is not evidence of a hidden
painting defect. Any fill must preserve that refusal and explicitly target the intended layer.

**Correct dependency status.** FV06 is delivered/liveverified, not partial; retain all shortcuts,
recent colors, palette, image-brush semantics and controls. The source inventory uses some
historical proposal wording; the updated full-version register is current delivery authority.

A new tips/roughness slice can keep all state transient and preserve pixels in the existing
v1raster format. A fill needs its explicit region/edge/clip/history budget contract. Persisted
wave parameters require all format consumers, or an explicit raster-output contract. No choice
is made by this review, no settings/data are invented and no owner approval gate is inferred.
Next: separate boundedApply using these constraints and actual input semantics. No new art,
Ducky generation, production data access or source code change in this review.
