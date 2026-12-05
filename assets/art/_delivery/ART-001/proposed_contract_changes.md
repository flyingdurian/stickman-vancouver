# Proposed contract changes — ART-001

**No shared contract change is applied or requested in this delivery.** The four authoritative source documents remain unchanged. The v0.3 contract permits rigid segmented geometry; the one-joint-per-vertex skin is compatible with that requirement.

Lead-owned decisions before integration (not an approved schema):
- Confirm how to translate the JSON variant palette, uniform scale and bone-local accessory primitive descriptors into runtime resources. If the lead wants accessory meshes rather than descriptors, issue a versioned request and formalize that interface separately. No other role's paths or existing contract IDs were changed.
- Confirm the import conversion, collider shape adapter and bone-local coordinate mapping. Root is nonphysical and gameplay owns mass, constraints and collision layers.
- Confirm module extraction, socket direction handling and door leaf hierarchy under the selected engine importer. Socket and stage offsets are documented in existing sidecars; no runtime conventions are asserted.
