# Battle Brothers RU — working entry

Read [README.md](README.md), the current section of [docs/NEXT_ROUNDS.md](docs/NEXT_ROUNDS.md), and [delivery rules](docs/DELIVERY_ROUNDS.md) before changing this project. Dated recovery notes and changelog entries preserve their own observations; they are not competing current queues.

- Confirm repository identity, the current remote revision, local changes and the existing coordinator before writing. Preserve concurrent changes and use an expected-head check for publication.
- Original + DLC, Vanilla+, Reforged and Legends are separate products. Keep their existing pages, profiles, source areas and release permissions.
- `patches/` owns authored fixes, recipes and scoped checks. `site/product_catalog.json` owns declared product state; `site/status.json` is its public summary. Compare current candidates separately from older installed candidates.
- `docs/original/` owns the maintained Original documents. Its three copies under `site/guides/original/` are publication outputs with stable URLs; update them together and verify exact bytes.
- Keep author game archives, saves, private profiles and raw operational logs outside the public repository. Do not copy complete repositories or make new status ledgers to resume a chat.
- Preserve the active project's private checkpoint and ownership mechanism. In a public checkout without that access, report the missing private evidence and continue independent source work; no private path is needed to understand or check this repository.
- Run `python3 -B tools/verify_project_state.py`, the changed component's focused tests and `git diff --check`. Run the full-site HTTP manifest check after deployment. Source checks are distinct from installation and actual game acceptance.
- Before any game write, recheck current ownership, both existing locks, the accepted rollback and the installer-specific resource reserve. Preserve the recorded delivery order. A policy denial is not retried through another executor.
- Save the exact result, source revision, acceptance scope and one next action in the existing checkpoint. Never mark a prepared archive installed or claim complete translation from a partial inventory.
