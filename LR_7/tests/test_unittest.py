import unittest
from text_utils import is_palindrome


class TestIsPalindrome(unittest.TestCase):
    def test_simple_palindrome(self):
        self.assertTrue(is_palindrome("топот"))

    def test_phrase_with_spaces_and_punctuation(self):
        self.assertTrue(is_palindrome("А роза упала, на лапу Азора!"))

    def test_not_palindrome(self):
        self.assertFalse(is_palindrome("Python"))

    def test_empty_string(self):
        self.assertTrue(is_palindrome(""))

    def test_different_case(self):
        self.assertTrue(is_palindrome("Казак"))

    def test_digits(self):
        self.assertTrue(is_palindrome("12321"))


if __name__ == "__main__":
    unittest.main()
