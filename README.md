# JSON Number Format Audit

Parse JSON while retaining each numeric token as source text, so large integers and decimal/exponent spelling are not rounded through binary floating point. Report JSON path, fraction digits, exponent use, and a conservative integer-width warning. Input is read only.

```powershell
python json_number_format_audit.py data.json
```

Requires Python 3.10+; standard library only. Run tests with `python -m unittest discover -s tests -v`.
