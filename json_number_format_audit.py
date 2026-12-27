"""Inspect JSON number lexemes without converting them to binary floats."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

NUMBER_TOKEN = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?")
MEMBER_SHORTHAND = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
MAX_EXACT_INTEGER = "9007199254740991"
@dataclass(frozen=True)
class NumberToken:
    raw: str

def _member_path(path: str, key: str) -> str:
    if MEMBER_SHORTHAND.fullmatch(key):
        return f"{path}.{key}"
    return f"{path}[{json.dumps(key, ensure_ascii=True)}]"

def collect(value: object, path: str = "$") -> list[dict[str, object]]:
    found = []
    if isinstance(value, NumberToken):
        raw = value.raw
        integer_part = raw.split(".", 1)[0].split("e", 1)[0].split("E", 1)[0]
        integer_text = integer_part.lstrip("-")
        integer_digits = len(integer_text)
        decimal = re.search(r"\.(\d+)", raw)
        exponent = re.search(r"[eE]([+-]?\d+)", raw)
        normalized_integer = integer_text.lstrip("0") or "0"
        beyond_exact_integer_range = (
            decimal is None
            and exponent is None
            and (
                len(normalized_integer) > len(MAX_EXACT_INTEGER)
                or (
                    len(normalized_integer) == len(MAX_EXACT_INTEGER)
                    and normalized_integer > MAX_EXACT_INTEGER
                )
            )
        )
        found.append({"path": path, "raw": raw, "integerDigits": integer_digits,
                      "fractionDigits": len(decimal.group(1)) if decimal else 0,
                      "exponent": exponent.group(1) if exponent else None,
                      "usesExponent": exponent is not None,
                      "beyondExactIntegerRange": beyond_exact_integer_range})
    elif isinstance(value, dict):
        for key, item in value.items(): found.extend(collect(item, _member_path(path, key)))
    elif isinstance(value, list):
        for index, item in enumerate(value): found.extend(collect(item, f"{path}[{index}]"))
    return found

def _constant_position(text: str, token: str) -> int:
    in_string = False
    escaped = False
    for index, char in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            continue
        if not text.startswith(token, index):
            continue
        before = text[index - 1] if index else ""
        after_index = index + len(token)
        after = text[after_index] if after_index < len(text) else ""
        if (not before or before in " \t\r\n[:,") and (
            not after or after in " \t\r\n,]}"
        ):
            return index
    return 0

def inspect(text: str) -> dict[str, object]:
    def reject_constant(token: str) -> None:
        position = _constant_position(text, token)
        raise json.JSONDecodeError(f"non-standard JSON constant {token}", text, position)

    try:
        value = json.loads(
            text,
            parse_int=NumberToken,
            parse_float=NumberToken,
            parse_constant=reject_constant,
        )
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
