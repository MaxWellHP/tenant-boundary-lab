import unittest

from boundary.review import candidate_a, candidate_b, score


class ReviewTests(unittest.TestCase):
    def test_cross_company_example(self):
        errors = score(candidate_a)
        self.assertEqual(len(errors), 6)
        self.assertIn(("North", "David", "INV-202", "overgrant"), errors)

    def test_same_company_example(self):
        errors = score(candidate_b)
        self.assertEqual(len(errors), 5)
        self.assertIn(("North", "David", "INV-102", "overgrant"), errors)

    def test_combined_policy_matches_read_contract(self):
        self.assertEqual(score(lambda same, owner, reviewer: same and (owner or reviewer)), [])
