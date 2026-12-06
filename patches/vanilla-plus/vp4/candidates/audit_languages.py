#!/usr/bin/env python3
"""Run the pinned author's translation checker; retain its actual limitations."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TOOL = ROOT / "toolchain/rosetta/rosetta.py"
PACK = ROOT / "toolchain/rosetta/rosetta/pack_ru.nut"


def inspect(key: str, dictionary: str, source_path: str) -> dict:
    mod = ROOT / "work/build-a" / key / key
    spec = importlib.util.spec_from_file_location("candidate_rosetta_" + key, TOOL)
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    checker.OPTS["quiet"] = True
    warnings = io.StringIO()
    with contextlib.redirect_stderr(warnings), contextlib.redirect_stdout(warnings):
        checker.load_ref(PACK, silent=True)
        checker.load_ref(mod / dictionary)
        new, unmatched, partial = checker.check(mod / source_path)
    command = [sys.executable, str(TOOL), "-qc", dictionary, source_path]
    cli = subprocess.run(command, cwd=mod, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = ROOT / "logs" / f"{key}-rosetta-shipping-audit.log"
    log.write_text(cli.stdout)
    return {
        "key": key, "dictionary": dictionary, "scan_path": source_path,
        "reference_entries": len(checker.REF_BLOCKS),
        "new_count": len(new), "unmatched_count": len(unmatched), "partial_count": len(partial),
        "duplicates": len(checker.DUP_BLOCKS), "duplicate_captures": len(checker.DUP_CAPTURE_BLOCKS),
        "bad_patterns": len(checker.BAD_PATTERN_BLOCKS),
        "empty_ru_literal_matches": len(re.findall(r'\bru\s*=\s*""', (mod / dictionary).read_text())),
        "new": list(new), "unmatched": [str(x) for x in unmatched], "partial": [str(x) for x in partial],
        "cli_exit_code": cli.returncode, "cli_log": str(log.relative_to(ROOT)),
        "parser_warnings": warnings.getvalue(),
    }


def main() -> None:
    mods = [
        inspect("standout_enemies", "scripts/standout_enemies_rosetta_ru.nut", "scripts"),
        inspect("retinue_ups", "retinue_ups/rosetta_ru.nut", "."),
        inspect("AC", "scripts/companions/rosetta_ru.nut", "."),
    ]
    output = {
        "tool": "Suor/battle-brothers-rosetta@0.5.0 / dde98e99fd95ed0e7474a4328555144b4e913678",
        "coverage_limit": "Squirrel extractor/checker plus independent manual source review; not an exhaustive runtime or JavaScript/UI translation test.",
        "mods": mods,
        "independent_manual_standout_review": {
            "scope": "Exact standout-enemies-1.4.1 shipping scripts and Rosetta 0.5.0 common pack; no game run.",
            "confirmed_visible_gap_count": 1,
            "confirmed_visible_gaps": [{
                "english": "Cursed", "context": "Single-stack curse effect title, Count=1",
                "source": "scripts/skills/cursed_effect.nut", "source_lines": [12, 21, 22, 38],
                "reason": "Only the pattern 'Cursed <s:str>' is present; its required space makes it miss exact 'Cursed'. The common pack has no exact entry. Stacked Cursed (x2) matches the pattern.",
                "suggested_ru": "Проклят",
                "action": "Add an exact entry in a separate RU overlay during integration; vendor ZIP payload remains untouched.",
            }],
            "editorial_issues": [{"source": "scripts/standout_enemies_rosetta_ru.nut", "lines": [167, 168, 169], "actual": "Эффект выветриться", "correction": "Эффект выветрится"}],
            "covered_by_dynamic_patterns": ["Agile", "Huge", "Fearless", "Furious", "Dreadful", "Headshot", "Quickshot", "Sly", "Stubborn", "Masterwork", "Skilled", "Cursed <name>"],
            "also_covered": ["Curse duration plural forms", "Both curse event log messages", "Four debuff-stat tooltip patterns via Rosetta common pack", "Hidden curse skill description"],
            "not_counted_as_gameplay_translation_gaps": ["English mod brand in MSU/registry", "Internal IDs and sprite names", "Debug output", "Standalone guarded test assertions", "English ShortNames lookup keys"],
            "false_positive_warning": "NEW/UNMATCHED are extractor diagnostics, not counts of missing user-visible translations. Dynamic prefixes/nouns are joined with names at runtime, which the extractor does not reconstruct.",
        },
        "manual_ui_source_review": {
            "files": ["retinue_ups/ui/mods/retinue_ups.js", "retinue_ups/ui/mods/i_retinue_ups_levelup_changes.js", "AC/ui/mods/companions_tooltip.js", "AC/ui/mods/companions_tooltip.css"],
            "confirmed_additional_visible_english_literals": 0,
            "observation": "Retinue's English failure message is console.error diagnostics. Popup text is supplied by the Squirrel data model. Other strings are selectors, CSS, asset paths and type names.",
            "shared_helper_note": "Retinue and Hackflow ship LevelUpChanges 0.4. The Squirrel include version-guards itself and filters previously registered *_levelup_changes.js; combined queue verification should assert a single registered JS file.",
            "limits": "Source review only; JavaScript not executed in the native game renderer and image-embedded text not audited.",
        },
        "game_runtime_test": "not_run",
    }
    (ROOT / "language-audit.json").write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps([{k: item[k] for k in ("key", "reference_entries", "new_count", "unmatched_count", "partial_count", "cli_exit_code")} for item in mods], indent=2))


if __name__ == "__main__":
    main()
