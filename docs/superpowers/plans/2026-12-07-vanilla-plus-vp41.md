# Vanilla+ VP4.1 Implementation Plan

**Goal:** Prepare a reproducible nine-mod gameplay candidate by adding Proper Druid and Proper Necromancer to the exact accepted VP4 source package, retaining Russian localization and the four independent Battle Brothers products.

**Architecture:** Preserve every one of VP4's fifteen input archives. Build two author tags with their own Makefiles, validate the actual MSU API and shared loader/localization behavior, then package the eighteen pinned archives, including one guarded display-only RU fix. Source publication uses an isolated candidate branch while another owner integrates Stronghold VP5.

**Tech stack:** Python standard library, Git, author GNU Make recipes, Squirrel 3.0.7, exact VP4 libraries and script harness.

**Spec:** Current owner request to expand Vanilla+ with substantial gameplay mods and Russian text; existing `docs/DELIVERY_ROUNDS.md` and `docs/RECOVERY_2026-12-06.md` govern delivery and recovery.

## Constraints and ownership

- Parent: `7a546ae237124f146efebff5d5f0232d60280d23`; VP4 package SHA-256 `e9c503a1edc8133d7bec83dc0f53f392b1ce96700f78e6ffd7f1d8077dc29cb6`.
- Druid tag `druid-0.5.2`, commit `3b19f145c721e21de33740586cc2eeb8d13ed368`.
- Necromancer tag `necro-0.5.2`, commit `b1e3905b20d0376315d86cedc14fa73c5bbf3432`.
- Pin Necromancer 0.5.2 deliberately: 0.5.3 switches its weak-reference API to stdlib 2.7 and changes a Reforged icon. VP4 retains stdlib 2.6. Verify the required MSU API; do not silently substitute master.
- Stronghold VP5 and public release 492 have another active integration owner. Do not change their files, ownership records, main, shared public status or production Pages during that ownership.
- Keep third-party archives, private translation regression corpus and saves out of public Git. Publish our recipe, checks, source references and accurate candidate status.
- Windows audit is a separate bounded directory, at most 32 MiB. No full game copy. Respect the established 20 GiB Deck reserve, both locks and pending Legends031-first delivery order.

## Steps and acceptance

- [x] Recover canonical project, published source, pending deliveries and current ownership. The attempted common ownership claim stopped before writes because another owner acquired it.
- [x] Select gameplay additions using author code plus review sources; retain the broader content backlog.
- [x] Reproduce each author archive twice; require identical archive and payload hashes, successful author checks, unchanged tracked source and preserved copyright notices.
- [x] Verify `MSU.asWeakTableRef` in the exact pinned archive and exercise relevant new script paths with the actual retained libraries.
- [x] Run one combined script integration: registry and dependency order, Druid/XBE uniqueness, Starting Perks/AC interactions, Necromancer weak-reference path and Russian output with unchanged numerical substitutions. Retain every failed attempt and distinguish modeled engine boundaries from native game behavior.
- [x] Assemble all eighteen inputs with the existing fail-closed ZIP rules; preserve the fifteen VP4 hashes and verify reproducibility and exact rollback to the VP4 input set.
- [x] Obtain independent review of the exact candidate, recipe, tests, scope and release claims. Fix material findings before publication.
- [x] Prepare only the isolated candidate branch and checkpoint the same candidate in the canonical local audit without changing the VP5 lane. Publication and final readback must be recorded with the actual commit in the canonical delivery receipt.
- [x] Record one future native acceptance scenario and the precise Deck delivery blocker. Do not mark the game round complete until actual installation, rollback, replay, game, save and cold-load evidence exist.

## Review focus

Review dependency version drift, replacement of an existing XBE Druid, AC aura ownership, Necromancer weak-reference semantics, global Rosetta rule interactions, archive path collisions, unauthorized third-party distribution, and inaccurate installed/native status. Successful compilation alone does not accept any of these behavioral risks.

## Measured candidate checkpoint

Nine gameplay mods, eighteen archives; two complete Windows packs, 6,675,108 bytes each, SHA-256 `b526c936b446581c5fc0c3b7ebe661f00649d24f79533be7b78b236f0768fd2a`. Final Linux and Windows cases: 60 / 219 / 226 / 1, same assertion/warning/executed-source maps; 551 collected scripts, 148 executed in the final positive scenario. Eleven packaging tests per host. Native startup, installation, saves, cold load and Deck remain unaccepted. See `patches/vanilla-plus/vp41/verification.json` and the candidate README.
