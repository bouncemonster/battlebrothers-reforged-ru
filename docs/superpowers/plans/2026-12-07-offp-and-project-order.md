# OFF+ packaging and project continuity — round 493

> **For agentic workers:** apply Superpowers execution and verification to the tasks below. The coordinator owns publication and the existing checkpoint; independent workers have disjoint file scopes.

**Goal:** advance the saved OFF+ candidate by making its archive reproducible and usable by strict package checks, and make the project's current state and next action unambiguous.

**Architecture:** retain the existing repository, four product routes, accepted packages, public beta and private evidence directories. A dedicated OFF+ normalizer produces a private derived archive; maintained documentation points to existing evidence instead of repeating historical reports.

**Tech stack:** Python standard library, JSON, Markdown, existing static HTML and Git.

**Spec:** [current expansion plan](../../VANILLA_PLUS_NEXT_GAMEPLAY.md), [delivery rules](../../DELIVERY_ROUNDS.md), [recovered round 492](../../RECOVERY_2026-12-07.md), and the owner's continuation/organization request of 7 December 2026.

## Global constraints

- Start from `b3a49e9e52af455db72712c307f7ec990c6274a9`; preserve later concurrent commits through an expected-head check.
- Original 471, RF472, Legends 029 installed / 031 prepared, and VP1 installed / VP5 prepared keep their actual acceptance states.
- Reuse the four existing coordinator pointers; add no parallel owner registry or new public site. Existing private evidence remains intact.
- Reuse the saved OFF+ 4.0.7 original: 2,672,922 bytes, SHA-256 `3d1df7a6bb7a84c37153b7299c381633ee53d5cf4e819e57764721b61659ba06`.
- Preserve all 238 file payloads, the original ZIP and all 16 VP5 archives. No author binaries enter the public repository.
- The normalized ZIP does not prove `.cnut` compatibility, localization, installation or gameplay. Do not increment the accepted gameplay-mod count.
- No changes to Deck, saves, other games, access policies or schedules in this source/package slice. The existing Legends031 → separate VP5 delivery order remains open.
- Native output budget: 12 MiB, retaining at least 128 MiB free on J. Do not copy complete game profiles or repositories for this task.

## Review focus

1. ZIP paths after slash normalization: traversal, absolute paths, duplicate names, case collisions, file/directory conflicts and special entries must fail before output.
2. Corrupt or mismatched source, an existing destination and write failures must preserve the input and existing output; no partial ZIP may be reported as successful.
3. Repeated builds must match across Linux and Windows; the manifest must prove every payload byte, rather than only counts.
4. A prepared newer candidate must never inherit an installed flag from an older installed candidate.
5. Historical translation inventory and Steam observations must retain their original scope; no invented current coverage or Steam publication.

## Task 1 — normalize the exact OFF+ archive

**Files:** create `patches/vanilla-plus/offp-repack/{repack.py,test_repack.py,README.md,source.json,verification.json}`. Keep the binary output outside Git in the current private audit.

**Interfaces:** `repack(source: Path, destination: Path) -> dict` checks the pinned release and returns its output identity and member manifest. `validate_members(infos: list[ZipInfo]) -> list[tuple[ZipInfo,str]]` validates normalized names without extraction. CLI accepts source and an absent destination and emits JSON evidence.

- [x] Write and run failing tests for normalized paths and exact bytes, deterministic output, source pin rejection, pre-existing output, traversal/absolute paths, separator and case collisions, file/directory conflicts, symlinks/special entries, encryption and bad CRC. Synthetic validation tests may call the lower-level validator; production repack keeps its exact source pin.
- [x] Implement a small standard-library repacker. Use fixed ZIP timestamps/permissions and ZIP_STORED so output does not depend on zlib versions. Preserve normalized directory entries as well as file payloads. Validate all source data before creating the destination, create it exclusively, and read it back.
- [x] Run `python3 -B patches/vanilla-plus/offp-repack/test_repack.py` and inspect all results. Expected: every focused test passes, with original failure evidence retained in the private checkpoint.
- [x] Build twice from the exact release, compare output hashes and every normalized member against the original. Repeat one build on Windows. Expected: 255 entries / 238 files / 17 directories / 3,102,160 payload bytes; all 238 file hashes match and output ZIPs are identical.
- [x] Record the source, output and code hashes, source-only scope, command/results and remaining integration/RU/gameplay checks. Obtain independent review before publication.

## Task 2 — coherent current metadata and documentation

**Files:** modify `site/product_catalog.json`, `site/status.json`, `site/guides/steam/index.html`, `README.md`, `docs/NEXT_ROUNDS.md`, `docs/VANILLA_PLUS_GAMEPLAY_PLAN.md`, `docs/VANILLA_PLUS_NEXT_GAMEPLAY.md`, `docs/FULL_TRANSLATION_SCOPE.md`, `docs/full-translation-scope.json`, `docs/DELIVERY_ROUNDS.md`; add a compact `AGENTS.md` and `docs/README.md` if no equivalent entry exists. Add current project checks under `tools/` while reusing the existing Reforged verifier.

**Interfaces:** `tools/verify_project_state.py --root PATH` checks the two current catalogs, installed-versus-prepared flags, publication-copy equality, stable product routes and local links. It invokes the existing Reforged metadata check, without changing its command or historical evidence.

- [x] Capture the existing Legends contradiction and require the project verifier to reject it; test a coherent candidate and a deliberately divergent status copy in disposable fixtures.
- [x] Correct only the current Legends031 installed flag; preserve the installed029 evidence and historical runtime checks.
- [x] Give the Steam landing page current project links and the explicit limits of the saved Steam observation. Preserve all three Steam guide IDs.
- [x] Clearly mark VP4/earlier plans and the Legends030 translation baseline as historical. Keep all old counts and hashes; do not subtract the 1,052 new fields from a differently measured inventory.
- [x] Reduce README to current product entry, public installation, maintained source routes and history links. Preserve detailed evidence in existing changelog/recipe documents and verify any removed duplicate paragraphs are already represented there.
- [x] Record the role of source, website publication copies and private audit outputs in the existing delivery instructions. Add no new dated status ledger.
- [x] Run project checks, existing Reforged checks and `git diff --check`. Expected: current objects agree, Legends031 remains uninstalled, all old public URLs and three Original publication copies survive.

## Task 3 — one local continuation entry

**Files:** existing private root `README.md`, `PROJECT-CONTINUITY.md`, the four existing `owner.json` files and one bounded audit for round493.

- [x] Claim only after all four owner records are released and match the observed bytes. Preserve the prior owner once; reuse the current primary coordinator path and aliases.
- [x] Put a short current pointer at the start of the existing continuity journal. Keep its historical bytes and known paths. Replace the stale root README with a directory/continuation entry, preserving its exact previous bytes in the existing history directory.
- [ ] Record scope, source revision, verification, actual publication, unknown device state and one next action in the current audit. Read the resulting pointers and evidence back.

## Task 4 — review, publish and recover

- [ ] Independent reviewer receives exact candidate file hashes/diff, this plan, the real package evidence, failure cases and acceptance scope.
- [ ] Publish with an expected-head check; synchronize the existing Windows checkout, leaving unrelated files untouched. Read back the published source and exact changed files.
- [ ] Deploy the complete existing `site/` plus unchanged public052 through the established Pages workflow. Verify the complete output manifest and the updated current fields by actual HTTP reads.
- [ ] Save final source/package/publication receipts, read the current checkpoint from a fresh read-only context and release the same four coordinator pointers. Keep game delivery incomplete until its separate required proof exists.

## Execution notes

The owner's request already authorizes continuation and publication through the established project workflow. Work proceeds without another plan-approval round. Skill scratch-ledger defaults are replaced by the project's existing checkpoint to avoid a second task system. Substantive packaging and metadata checks use failing cases before acceptance; prose-only edits use link/content readback.

Task 1 execution: Linux 28/28; native Windows 26 passed and two filesystem-symlink privilege skips (WinError 1314), both covered on Linux. All three builds share the recorded output SHA-256. Independent code review accepted this scope; its README synchronization observation was corrected.

Task 2 review found two actual verifier gaps (an empty Vanilla+ summary and a non-boolean installed flag). The fixes were made after RED evidence; the focused suite now has 14 passing tests. Final review and publication evidence belong to the existing private round493 checkpoint.
