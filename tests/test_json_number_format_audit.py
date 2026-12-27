import unittest
from json_number_format_audit import inspect

class NumberAuditTests(unittest.TestCase):
    def test_preserves_large_integer(self):
        result = inspect('{"n":9007199254740993}')
        self.assertEqual(result["numbers"][0]["raw"], "9007199254740993")
        self.assertTrue(result["numbers"][0]["beyondExactIntegerRange"])

    def test_exact_integer_range_boundary(self):
        cases = (
            ("9007199254740990", False),
            ("9007199254740991", False),
            ("9007199254740992", True),
            ("1000000000000000", False),
            ("-9007199254740992", True),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                result = inspect('{"n":' + raw + '}')
                self.assertEqual(result["numbers"][0]["beyondExactIntegerRange"], expected)
    def test_exponent_and_fraction(self):
        result = inspect('{"x":[1.2300e+4]}')["numbers"][0]
        self.assertEqual((result["raw"], result["fractionDigits"], result["exponent"]), ("1.2300e+4", 4, "+4"))

    def test_very_long_exponent_is_preserved_without_integer_conversion(self):
        exponent = "9" * 5000
        result = inspect("1e" + exponent)
        self.assertTrue(result["validJson"])
        self.assertEqual(result["numbers"][0]["exponent"], exponent)
    def test_nested_paths(self):
        self.assertEqual(inspect('{"a":[2]}')["numbers"][0]["path"], "$.a[0]")
    def test_member_names_with_special_characters_have_unambiguous_paths(self):
        result = inspect('{"a.b":1,"a":{"b":2},"a[0]":3,"q\\\"k":4}')
        self.assertEqual(
            [item["path"] for item in result["numbers"]],
            ['$["a.b"]', "$.a.b", '$["a[0]"]', '$["q\\\"k"]'],
        )
    def test_invalid_json(self):
        result = inspect('{"a": }')
        self.assertFalse(result["validJson"])
        self.assertIn("line", result["error"])
    def test_non_standard_json_constants_are_rejected(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            text = f'{{"label":"{constant}","value":{constant}}}'
            with self.subTest(constant=constant):
                result = inspect(text)
                self.assertFalse(result["validJson"])
                self.assertEqual(result["error"]["column"], text.rindex(constant) + 1)
    def test_constant_words_inside_strings_are_valid(self):
        result = inspect('{"label":"NaN Infinity -Infinity"}')
        self.assertTrue(result["validJson"])
    def test_no_numbers(self):
        self.assertEqual(inspect('{"s":"x"}')["numberCount"], 0)

if __name__ == "__main__": unittest.main()
