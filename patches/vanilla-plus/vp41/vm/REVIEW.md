# Independent integration review

Reviewer: separate read-only subagent `review_integration`.
Scope: own runner/harness/checks; original VP4 VM sources; exact provided VP4, Druid and Necro scripts; completed cloud receipts. No files were changed by the reviewer.

## Findings and closure

1. **P2: expected overlay could be absent yet joint18 choose the before branch.** The checks infer applied/before text from the actual registered mod, and the first runner version only required the shared final VP4.1 marker. A future incorrect overlay could therefore skip its own guards. This was not observed in the completed runs. Fixed by requiring `PASS VP4.1 exact author lookup values allow final RU correction after guard probes` for `joint18`.
2. **P3: partial receipt could be positive before the expected scenario set completed.** The runner initially aggregated only existing results. Fixed with `expected_scenarios`, `run_complete`, an aggregate requiring the full set, and invalidation of an existing receipt if an outer exception occurs.

Both findings were independently marked **resolved** against frozen runner SHA-256 `1a497bdbe7d283cb95d5ed09f504c3623c1856f1eff77f760e8f216976f1a360`. No new findings were reported in the final delta review.

## Independent evidence

- Original `checks_xbe.nut` and `checks_curse.nut` are byte-identical; `checks_vp4.nut` differs only in three synthetic-default lines. Old positive assertions are preserved.
- Saved `attempt11/joint18` was independently executed: exit 0, empty stderr, 226 PASS, 65 corpus cases, one suite marker; stdout SHA exactly matched its saved receipt.
- All 551 final VFS script hashes matched the receipt, as did executed-member hashes.
- Final `runs/final-cloud-reviewed/receipt.json` has all four expected scenarios, `run_complete=true`, `harness_checks_pass=true`, and 60/219/226/1 checks. Its stdout/stderr hashes were checked against files.
- Actual paths inspected included Druid/XBE and recruitment hooks, AC unleash and aura, exact MSU helper, and Necro raise → actual actor resurrection → generated MSU event → Flesh of Iron.
- Export/raw-ZIP distinction and modeled engine boundaries are accurately represented. The existing Rosetta RU-to-Off behavior is explicitly characterized, not represented as fixed.

The reviewer did not execute a native game, save/campaign test, full MSU startup, Windows run or Deck run. None is claimed here.

## Final Windows text-encoding delta

The final frozen runner is `f2e515b6267721c1f4c8943d8c922c9083cd1d9c80a803d09351b42187683c56`. Its only code difference from the approved version above is explicit `encoding='utf-8'` on JSON reads and writes. The reviewer independently removed only these new arguments in memory, retained the already-existing UTF-8 write in `nut()`, and recovered the prior SHA `1a497bdbe7d283cb95d5ed09f504c3623c1856f1eff77f760e8f216976f1a360` exactly.

The reviewer checked `runs/final-cloud-frozen/receipt.json`: complete true, aggregate true, 60/219/226/1 PASS, 65 corpus cases in each joint scenario, and matching stdout/stderr hashes for all four scenarios. Both findings remain resolved. This does not claim Windows execution.
