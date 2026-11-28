"""Inspect JSON number lexemes without converting them to binary floats."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

NUMBER_TOKEN = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?")
@dataclass(frozen=True)
class NumberToken:
    raw: str

def collect(value: object, path: str = "$") -> list[dict[str, object]]:
    found = []
    if isinstance(value, NumberToken):
        raw = value.raw
        integer_digits = len(raw.split(".", 1)[0].split("e", 1)[0].split("E", 1)[0].lstrip("-"))
        decimal = re.search(r"\.(\d+)", raw)
        exponent = re.search(r"[eE]([+-]?\d+)", raw)
        found.append({"path": path, "raw": raw, "integerDigits": integer_digits,
                      "fractionDigits": len(decimal.group(1)) if decimal else 0,
                      "exponent": int(exponent.group(1)) if exponent else None,
                      "usesExponent": exponent is not None,
                      "beyondExactIntegerRange": integer_digits > 15 if not decimal else False})
    elif isinstance(value, dict):
        for key, item in value.items(): found.extend(collect(item, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value): found.extend(collect(item, f"{path}[{index}]"))
    return found

def inspect(text: str) -> dict[str, object]:
    try:
        value = json.loads(text, parse_int=NumberToken, parse_float=NumberToken)
    except json.JSONDecodeError as exc:
        return {"validJson": False, "error": {"message": exc.msg, "line": exc.lineno, "column": exc.colno}}
    numbers = collect(value)
    return {"validJson": True, "numberCount": len(numbers), "numbers": numbers}

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect JSON number spelling without float rounding.")
    parser.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    try: text = args.input.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2
    result = {"file": str(args.input), **inspect(text)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["validJson"] else 1

if __name__ == "__main__": raise SystemExit(main())
