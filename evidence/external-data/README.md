# External manuscript data exposed a source-closure defect

The public manuscript at RKovaldins/PIE revision 9e6cd748cc08bc7d2d5d13332f56c99478e5a3f6 supplies two distinct views: the undertaking expressed in prose and its mathematical equation. These are retained in one snapshot with two JSON-pointer bindings.

The existing native source-closure mechanism keyed its visited set by file and digest. After traversing the prose pointer, it suppressed the second pointer to the same snapshot. The actual first trial bound semantics.json and snapshot.json, while mathematics.json remained absent. Keying by file, digest and pointer retained all three on the actual successor. A regression control independently exercises this relation.

The pinned external excerpt, roles and equation are input data. They grant no execution authority. Codex supplied the localized code correction after the native mechanism exposed the missing dependency; this is not a claim of autonomous patch synthesis. The CI worker still uses no LLM inference. Original byte inputs and before/after returns remain in the private trial archive; the supplied snapshot uses canonical UTF-8 LF for portable reproduction.
