import unittest

from check import compare_normalizations, recurrence, verify_rank


class CheckTests(unittest.TestCase):
    def test_finite_recurrence_two_ways(self):
        terms = recurrence(127)
        self.assertEqual(terms, [1, 2, 3, 5, 11, 31, 127])
        self.assertTrue(verify_rank(terms, block_size=13))
        self.assertEqual(len(compare_normalizations(terms)), 2)

    def test_rank_verifier_rejects_a_changed_term(self):
        self.assertFalse(verify_rank([1, 2, 3, 7]))
        self.assertFalse(verify_rank([1, 2, 3, 6]))


if __name__ == "__main__":
    unittest.main()
