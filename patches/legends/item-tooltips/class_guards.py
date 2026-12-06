"""Derive current English title guards from the private frozen assignment ledger."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

LEDGER_SHA = "49e02754702d1135e4195958678e8d64716da28c2cee27774cb859dc90b9985e"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    raw = args.ledger.read_bytes()
    if hashlib.sha256(raw).hexdigest() != LEDGER_SHA:
        raise ValueError("Unexpected source assignment ledger")
    result = {}
    for item in json.loads(gzip.decompress(raw)):
        name = item["fields"]["Name"]
        owner = item["stock_member"]
        if owner in result or type(name["stock_write_pc"]) is not int or type(item["id_assignment_pc"]) is not int:
            raise ValueError(f"Unverified stock assignment in {owner}")
        result[owner] = {"id": item["item_id"], "title": name["en"], "stock_sha256": item["stock_member_sha256"]}
    if len(result) != 606:
        raise ValueError("Expected 606 stock classes")
    out = (json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    args.output.write_bytes(out)
    print(hashlib.sha256(out).hexdigest(), len(out))


if __name__ == "__main__":
    main()
