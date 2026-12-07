"""Package the one-field Russian display fix. Never install a game profile."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import zipfile


def build(output):
    output = Path(output)
    source = Path(__file__).parent / "scripts/!mods_preload/mod_bbru_vp41_ru.nut"
    data = source.read_bytes()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with output.open("xb") as stream:
        with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            item = zipfile.ZipInfo("scripts/!mods_preload/mod_bbru_vp41_ru.nut", (1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            item.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
        assert archive.read(item.filename) == data
    body = output.read_bytes()
    return {"file": output.name, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
            "source_sha256": hashlib.sha256(data).hexdigest(), "translated_fields": 1,
            "installed": False, "native_verified": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output), ensure_ascii=False, indent=2))
