> Текущая проверенная версия runner: `9d915771331316dd63817f297b40de910b74f1d0c26263fbbeae8550e8bebe38`. Финальные Linux и Windows прогоны дали 60/219/226/1. Точные актуальные квитанции и различие export/raw-archive mode — в [общем verification.json](../verification.json). Ниже сохранён журнал разработки облачного стенда; его прежние frozen SHA относятся к указанным историческим проходам. Финальная дельта меняет только метаданные платформы, см. [REVIEW_METADATA.md](REVIEW_METADATA.md).

# VP4.1 bounded Squirrel integration — implementation plan

**Goal:** execute exact VP4 script closure plus Druid 0.5.2 and Necro 0.5.2 in one Squirrel 3.0.7 process, preserving the existing VP4 positive contract.

**Architecture:** copy the existing VP4 harness and checks without changing the positive assertions; add an explicit engine fixture extension and independent VP4.1 assertions. A new runner accepts either verified exported VP4 scripts or all 15 pinned archives, verifies new archive hashes, emits a comparable source closure hash, retains every run and checks both process status and suite marker plus stderr.

**Tech stack:** Python standard library, standalone Squirrel 3.0.7, exact vendor `.nut` sources.

**Spec:** parent task dated 2026-12-07; exact sources in `../vp41-inputs` and `../vp41-candidates`.

## Global constraints

- Write only inside this directory; never edit vendor sources, translations, external installations or published branches.
- Cloud base verification covers the exported scripts and provenance manifest, not unavailable raw VP4 ZIP bytes.
- Model engine services only. Record each additional Const/MSU boundary and every untested area.
- Require marker, zero exit and acceptable stderr; never weaken positive checks to force PASS.

## Review focus

- Script-export provenance must not be relabeled as raw archive verification.
- New hook ordering must preserve the existing 65-case localization and positive VP4 checks.
- Druid single-background routing and Starting Perks additions must execute actual handlers.
- Necro weak-reference behavior must execute the exact MSU helper and a useful skill path.
- RU/Off checks must preserve numeric values and template fields.

## Tasks

- [x] 1. Pin and inspect actual scripts; copy the baseline harness/checks; implement verified `--base-export` and `--base-inputs` loading with source closure hashing.
- [x] 2. Add minimal, documented engine fixture boundaries; load both real author preloads and queues; retain failed attempts.
- [x] 3. Add actual Druid/Necro routing, perk, aura, weakref, origin and RU/Off assertions and run the complete positive suite.
- [x] 4. Review the exact implementation and receipts, reproduce the final pass, and document remaining limits.

No native game, save, campaign, UI rendering or installation result is claimed.

## Result and supported scope

The final frozen cloud run is `runs/final-cloud-frozen/receipt.json`:

| Scenario | Checks | Executed script members | 65-case XBE corpus | VM exit | stderr |
|---|---:|---:|---:|---:|---|
| `baseline14` | 60 | 130 | Not present, by design | 0 | Empty |
| `joint17` — VP4 + Druid + Necro | 219 | 147 | 65/65 | 0 | Empty |
| `joint18` — same + guarded RU spacing overlay | 226 | 148 | 65/65 | 0 | Empty |
| `missing-msu` — expanded graph | 1 | 66 | Queues deliberately not executed | 0 | Empty |

Every accepted scenario also has exactly one expected `SUITE PASS` marker and no `SUITE FAIL`. Positive scenarios have no `ERROR` log records. The runner additionally requires all 65 XBE case markers when the XBE RU source is present and the final VP4.1 check when Druid source is present. `missing-msu` proves the real dependency graph rejects MSU absence for Rosetta, Camps, Druid and Necro. The full old negative matrix is not duplicated.

`baseline14` is a fresh execution of the old source set excluding only the XBE RU overlay; its four actual foreign-pattern outputs feed the unchanged old XBE comparison. `joint17` demonstrates the unmodified author's missing-space text. `joint18` demonstrates the precise one-space correction. The entire old positive contract runs in both joint cases because the final overlay is part of the final proposed input set.

### Exact input evidence

- Base export: 816,216 bytes, SHA-256 `c3418f64b03cc79e9bc1807f4e7352765203195f0c2bdef35c995cbbad830ad0`.
- Base manifest: SHA-256 `482ea058d9ec9827815ea866c47ce059732671844e23c06a41c545cccf5597b8`.
- Base closure: 510 `.nut` members, SHA-256 `01e442b395a9705a4ca7b38c6c58fcff3039e6404ae32b1089bb1f8cd500eb09`.
- Druid 0.5.2 ZIP: `c8b43aa2716f7d7f9fd475ac3275588c42b8a2c0813fa44a3fc89dfd1a138e29`; supplied author source pin `3b19f145c721e21de33740586cc2eeb8d13ed368`.
- Necro 0.5.2 ZIP: `3761f05593604756b9290d59895d2c4ef256c1c51e5ec32dcabc5c0ea8811987`; supplied author source pin `b1e3905b20d0376315d86cedc14fa73c5bbf3432`.
- Separate RU spacing overlay 1.0.0 ZIP: `c20c96ea6b49f4c712feadefcfe210ea374e5555d2b4b30896fdef50bda91dfe`.
- Final 18-input script closure: 551 `.nut` members, SHA-256 `af354d9c7b828f75a05aaf543c1e2d9576db763a8a31c878e26be37136f9eaf5`.
- Private 65-case corpus: `37e8212e2e24d12279a239201d5cc2addcabd8fb997734c7577883a7ef62dd08`.
- Executed Linux x86_64 Squirrel 3.0.7 binary: `a0380c59b28159b42b469cf9eeb8b1499c4e802e804395dcf666a9ccb20bb99a`.

The original full VP4 package SHA `e9c503a1edc8133d7bec83dc0f53f392b1ce96700f78e6ffd7f1d8077dc29cb6` is provenance supplied with the export. Its raw bytes and the 15 complete base ZIPs were not available to this cloud run. The receipt therefore identifies their hashes as provenance metadata; only the exported script bytes and the three newly provided ZIP byte streams were verified here. Author commit pins are supplied build provenance; this runner checks ZIP bytes and source closure, not a reconstruction of those commits.

The closure hash is SHA-256 over UTF-8 JSON with sorted keys, compact separators and `ensure_ascii=False`; its mapping is `path -> {archive, sha256}` for every script. It does not depend on host paths or ZIP metadata. A host run with the actual 15 pinned ZIPs must emit the same base and final closure hashes before its VM behavior can be compared.

## Reproduction

Run from `/workspace/scratch/1a6d74ded98a` with a new run name:

```bash
python vp41-integration/run_integration.py \
  --base-export vp41-inputs/vp4-script-sources.json.zlib \
  --new-inputs vp41-candidates/dist \
  --corpus vp41-inputs/delivery_regression_cases.json \
  --sq vp41-candidates/toolchain/squirrel-3.0.7/SQUIRREL3/bin/sq \
  --run-name independent-cloud-replay \
  --no-msu \
  --overlay-zip vp41-inputs/mod_bbru_vp41_ru_1.0.0.zip \
  --overlay-sha256 c20c96ea6b49f4c712feadefcfe210ea374e5555d2b4b30896fdef50bda91dfe
```

The mutually exclusive `--base-inputs` option accepts a directory containing all 15 exact filenames listed in `base-lock.json`; it verifies every raw ZIP SHA and requires its extracted script map to equal the same pinned 510-member closure. This path was implemented and reviewed, but not executed against full base archives in cloud. Run names cannot be reused, so prior VM logs, harness snapshots and receipts remain intact.

Omit both overlay options to execute the unmodified 17-input author combination. An explicit overlay hash is mandatory whenever an overlay is supplied. The preflight rejects changed export, manifest, archive or corpus bytes, script collisions and unsafe member paths. Preflight exceptions after run creation are recorded in `preflight-failure.json`.

## What the new assertions execute

- **Loader and queues:** exact Modern Hooks, legacy redirect/bridge/finalizers, stdlib, Rosetta, both new mod preloads, Druid/Necro configs and their author queue closures. The real registry confirms both versions as 0.5.2; the shared DynamicPerks sentinel remains a string in this Vanilla configuration.
- **Druid/XBE:** the actual Druid hook is applied through Modern Hooks to the actual XBE Druid prototype. Calling the replaced `create` produces the unchanged `background.hackflows_druid` ID with hiring cost 1400, wage 14 and the new icon. `BackgroundScript` points to `hackflows/druid_background`; the source does not install its no-XBE settlement route in this profile. Attribute methods return the authored 5–12 resolve range.
- **Starting Perks:** the nine actual probabilities are checked exactly: 33/33/50 for Pathfinder, Fortified Mind and Flesh on the Bones; 5/3/4/2/2/2 for Entangle, Hatch, Beastform, Beast Aura, Beast Rage and Venom. The actual final `VeryLate` player hook at roll 5 grants Entangle and preserves perk-point counters; roll 6 misses all six additions. Druid's actual unlock guard rejects Beastform after a Nature perk.
- **Animal Companions:** the actual AC unleash skill executes scaling, wounded health calculation (100 health, 25% wounds yields 75), once-per-battle state and Druid's actual wrapper. The exact MSU helper creates the master weak reference, and the actual pack helper gives Confident morale and installs Protect once. The actual aura effect adds 10 resolve at distance 2 and no resolve at distance 3.
- **Necro:** the exact `msu/utils/globals.nut` helper (SHA `b15f5cfe5f2420d8462a1b7aa1abd5a938ab7302892a1042f532aeca6707fbd0`) wraps a table, preserves an existing wrapper, and recognizes a released weak target. Actual raise-skill updates yield 4 AP, 15 fatigue and range 6 with the two relevant perks. `spawnUndead` writes the weak master and PlayerAnimals faction, and the engine resurrection boundary calls actual Necro `actor.onResurrected`. That calls the real generated MSU `onRaiseUndead` event, then actual Flesh of Iron: head armor 80/100 becomes 100, body armor 20/100 becomes 50. Player socket propagation and the base resurrection call are also checked.
- **Origins and localization:** both real origin files are discovered and instantiated. Their actual `create` and `isValid` methods execute. All applicable actual origin tree hooks are applied, including Retinue and Rosetta. Getters return exact Russian names and entire descriptions, then exact English when Off. Necro adds both XBE cheap-recruit backgrounds; Druid removes hunter/poacher while retaining the existing XBE Druid and Necro routes. The descriptions preserve the authored roster/combat numbers 25 and 16.
- **Text and substitutions:** five exact RU/Off samples cover numeric AP, fatigue percentage, healing value, tagged actor names and aura text. All 16 new perk names/tooltips are exercised through actual lookup in fresh Off followed by RU. Druid's actual background description retains all nine `%name%` tokens, eleven choice separators and three brace pairs. This checks template preservation; the game template-expansion engine is not executed.
- **RU overlay:** real queue corrects `нежити.Атакует` to `нежити. Атакует` in both ID and ordinary string maps. Off remains exact English. The same actual callback is exercised for repeated execution, a foreign ID translation, a foreign ordinary translation and mismatched Necro/Rosetta versions; dictionary and locale preservation are checked before restoring the intended correction.

## Explicit engine and MSU boundaries

The inherited VP4 harness provides game constants, random draws, IO discovery, class-prototype registration, world/roster/location services, UI/log sinks and graphics endpoints. It loads actual MSU utility/classes/registry/settings code but supplies six unrelated system addons (`Debug`, `ModSettings`, `Keybinds`, `Serialization`, `PersistentData`, `Tooltips`) as `registerMod` sinks. Full `msu/load` and unrelated MSU hooks remain outside the scope. The new mods did not require a replacement for MSU Skills or `asWeakTableRef`: their exact implementations are already included by the real `!msu` configuration.

`engine_vp41.nut` explicitly adds terrain, skill-order/type, faction, morale, AI and slot fixture values; path/hash identity for script metadata; missing engine member defaults; and minimal prototype/tree-dispatch helpers. Game `WeakTableRef` is modeled by an instance wrapping native Squirrel `weakref`, with table forwarding and lifetime behavior. This is an engine model, not an assertion that all native WeakTableRef behavior has been reproduced.

Within the new checks, tactical spawn, sprites, AI storage/finalization, resurrection and the base skill-container dispatch are modeled services. The synthetic resurrection invokes the actual author actor hook; the generated MSU event and Necro perk bodies stay unchanged. Engine base methods supply only absent functionality and do not replace the authored handler under test.

The copied `checks_xbe.nut` and `checks_curse.nut` are byte-identical to the previous VP4 versions. `checks_vp4.nut` changes only appearance/member fixture defaults in three lines. No original positive assertion was removed or relaxed. `harness.nut` adds includes, new configs, absent engine/player methods and a final VP4.1 check call.

## Known limitations and failed attempts

**Existing Rosetta behavior:** `translatePerk` mutates the shared perk object. `activate(null)` empties its cache and does not restore original name/tooltip fields. Consequently, an already translated perk stays Russian after RU-to-Off. The suite explicitly demonstrates this for all 16 new perks; these are characterization assertions, not claims that switching works. Fresh Off lookup, direct Off translation and the origin getters are independently checked. No framework change was made.

The untouched author Necro text contains a missing space between sentences. `joint17` records that exact defect, and `joint18` verifies only the authorized one-space overlay. No gameplay or author-archive changes are part of this harness.

All attempts are retained under `runs/`:

| Attempt | Observation and resolution |
|---|---|
| `attempt01` | Initial smoke, old positive contract + both queues passed; new behavior checks were not complete yet. |
| `attempt02` | Engine weakref fixture tried `.ref()` after Squirrel had already dereferenced the instance field; fixture corrected. |
| `attempt03` | Fixture passed the void result of `array.extend` to `acall`; argument-array construction corrected. |
| `attempt04` | Synthetic origin base lacked `isDroppedAsLoot`, required by the actual Retinue tree hook; base boundary added. |
| `attempt05`–`attempt07` | Initial perk comparison held aliases to mutable definitions and also exposed real Rosetta RU-to-Off restoration limits; final checks snapshot values, distinguish fresh Off and record the existing limitation. |
| `attempt08`–`attempt09` | Template counter reused `std.Str.split`, whose loop treats a match at offset zero as false; independent test counter now uses `find(...) != null`. Vendor stdlib was unchanged. |
| `attempt10` | Complete old/new/overlay suite passed; resurrection event dispatch still supplied by the engine fixture. |
| `attempt11` | Strengthened to execute actual Necro actor resurrection and exact whole origin descriptions; all scenarios passed. |
| `final-cloud` | Runner adds pinned manifest, runtime-version, corpus-count and final-new-check gates plus explicit limitations; all scenarios passed. |
| `final-cloud-reviewed` | Independent review fixes require overlay-guard completion and all expected scenarios before a positive receipt; all scenarios passed. |
| `final-cloud-frozen` | Same scenarios and checks; all JSON text IO explicitly uses UTF-8 for the Windows handoff. All scenarios passed. |

No native startup, rendered UI, art/sprites, long campaign, saving/loading, full battle, Reforged/DynamicPerks path, Windows/Deck reproduction or installation is certified. The pass is limited to the exact script closure and the described synthetic engine boundaries.

## Reusable verification rules

For this harness, an exit code of zero is insufficient: Squirrel 3.0.7 can emit an uncaught diagnostic and still return zero. Accept a scenario only with zero exit, empty stderr, no suite-failure marker, exactly one expected suite-pass marker, the expected final contract marker and the 65-case corpus census where applicable. Keep immutable per-run source/harness snapshots and retain every failed attempt.

When a vendor API mutates an object, capture string values before further locale or state changes. Never compare two aliases and infer independent outcomes. When testing placeholder counts, use a counter independent of the function under test and handle offset zero explicitly. These rules apply to script harness assertions; they are not modifications to vendor runtime behavior.

## Freeze and independent review

Runtime implementation is frozen at runner SHA-256 `f2e515b6267721c1f4c8943d8c922c9083cd1d9c80a803d09351b42187683c56`. Transfer these eight own runtime files together: `run_integration.py`, `base-lock.json`, `harness.nut`, `engine_vp41.nut`, `checks_vp4.nut`, `checks_curse.nut`, `checks_xbe.nut`, `checks_vp41.nut`. The private source inputs and 65-case corpus remain separate.

Read-only independent review verified the exact original assertions, receipts, hashes and engine boundaries. It also independently reran the saved `attempt11/joint18` process with identical stdout hash. Two findings were resolved before this freeze: joint18 now requires the overlay-guard completion marker, and positive overall status requires the complete expected scenario set. Exceptions also invalidate an existing partial receipt. The reviewer confirmed both changes against the final receipt; see `REVIEW.md`.

## Exact Windows raw-archive command

The parent confirmed the following paths exist. This command is supplied for the independent Windows audit; it was not executed in this cloud environment.

```powershell
python "J:/project/battlebrothers-reforged-ru/runtime-verification-043/audit_vp41_druid_necro_20261207_1a6d74/package/vm/run_integration.py" `
  --base-inputs "J:/project/battlebrothers-reforged-ru/runtime-verification-043/audit_vp4_xbe_ru_20261206_1a6d74/package-source/package/inputs" `
  --new-inputs "J:/project/battlebrothers-reforged-ru/runtime-verification-043/audit_vp41_druid_necro_20261207_1a6d74/new-inputs" `
  --corpus "J:/project/battlebrothers-reforged-ru/runtime-verification-043/audit_vp4_xbe_ru_20261206_1a6d74/checkpoint-final/editorial/delivery_regression_cases.json" `
  --sq "J:/project/battlebrothers-reforged-ru/runtime-verification-043/audit_vp3_gameplay_20261206/vm-run2/sq.exe" `
  --run-name windows-raw18 `
  --no-msu `
  --overlay-zip "J:/project/battlebrothers-reforged-ru/runtime-verification-043/audit_vp41_druid_necro_20261207_1a6d74/new-inputs/mod_bbru_vp41_ru_1.0.0.zip" `
  --overlay-sha256 c20c96ea6b49f4c712feadefcfe210ea374e5555d2b4b30896fdef50bda91dfe
```

Expected source closure remains `af354d9c7b828f75a05aaf543c1e2d9576db763a8a31c878e26be37136f9eaf5`, with 60/219/226/1 checks and 65 corpus cases in each joint scenario. Runtime binary hashes and platform paths are recorded independently; they are not required to equal the Linux executable. Every JSON read/write uses explicit UTF-8 so Russian receipts do not depend on the Windows locale.
