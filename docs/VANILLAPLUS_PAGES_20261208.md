# Vanilla+ Pages · 8 декабря 2026

Base: 342d4f60392e281def929abc61d2e6ed9ba86e21. Owner: isolated source contributor; deployment remains with the release integrator.

1. Reconcile current installed versions with exact local manifests; preserve previous histories and public-release boundaries.
2. Update the existing root, Legends page/guide and matching two metadata catalogs; keep canonical routes and Steam IDs.
3. Run the existing focused project-state verifier and inspect the diff for public-only content.
4. Commit on the isolated docs branch and hand the exact commit to independent review. No push, Pages deployment or Steam edit in this task.

Inputs: RU010 activation manifest 783fcecafa23527c79bf4b0d257f25f2f8f41dfb81c9cec282ab6872d2132a6c; installed configuration 9f7d71eaad0a41df02a6e693c5f526e3a91b7907571c83ffbba7a26d62af432c; official 20.0.2 tag 792a7d054fb8389c2ec563861f3e7f236ebdf4c2. The public page contains no host paths, account identity or raw operational logs.

Verification: existing project-state verifier passed. Fourteen existing metadata tests passed after two negative fixtures were made independent of the old installed=false baseline; verifier logic is unchanged. git diff --check passed. No native game tests or public deployment were performed.

## Reviewed follow-up: RU011 activation and releases-page correction

The c3eff4c source review found one stale current-status paragraph in `/releases/` (026/027 and Legends19.4.23). This delta replaces it with the installed20.0.2/RU20.011 entry and explicit absence of a public installer; Reforged052 artifact metadata remains unchanged.

Actual activation:2026-12-08T14:39:34.817234Z; manifest `b4f2f7df357cac28ab22810e44159d41246866312c900e44b4fbf9ce71565b12`; profile `f4b00467ade487ec5272cd41fead4864e4f04433a9cacbb458443a467ab0acfe`; module0.2.10 `a1445afb88eaee6c808fc06deb52fcf5f968716336dc3fe1016b3f7536a3d2be`. Three campaign-related files were preserved on install. RU011 main-menu startup at1920×1080 and normal exit are now accepted; finish readback2026-12-08T14:48:21.678915Z, game log54f9c24d969f7017ec489b8278280c8bb925dc819e905e557c4d2ce32e2cec50. Saved campaign unchanged. Scope does not include a new campaign or all73 text positions. The RU010 result stays explicitly historical. The five chosen blacksmith events cover66/66 source positions and7/7 shared/reward fields; this is not whole-game Russian coverage.
