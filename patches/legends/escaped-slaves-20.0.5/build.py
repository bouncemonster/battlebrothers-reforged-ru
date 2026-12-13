#!/usr/bin/env python3
"""Build the Russian Escaped Slaves events using the established Legends pipeline."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent / 'camp-events-20.0.4-20.0.5' / 'build.py'
PIPELINE_SHA256 = 'ae2e407bce055c684d48ec14afb76178e0fd45cc92fac15c602be30e4819343c'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core', type=Path, required=True)
    parser.add_argument('--companion', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--pipeline', type=Path, default=PIPELINE)
    args = parser.parse_args()

    source = args.pipeline.read_bytes()
    if hashlib.sha256(source).hexdigest() != PIPELINE_SHA256:
        parser.error('unexpected Legends camp events pipeline revision')

    spec = importlib.util.spec_from_file_location('legends_camp_events_build', args.pipeline)
    pipeline = importlib.util.module_from_spec(spec)
    exec(compile(source, str(args.pipeline), 'exec'), pipeline.__dict__)
    report = pipeline.build('20.0.5', args.core, args.companion, args.out,
                            data_path=HERE / 'translations.json')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
