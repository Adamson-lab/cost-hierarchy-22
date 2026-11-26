import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from costhier import model, validate as V, allocate as A, render as R


class SplitTests(unittest.TestCase):
    def test_conserves_cents(self):
        for total in (0, 1, 7, 100, 99999, 1234567):
            out = A.split_cents(total, {"a": 1, "b": 1, "c": 1})
            self.assertEqual(sum(out.values()), total)

    def test_proportional(self):
        self.assertEqual(A.split_cents(1000, {"a": 3, "b": 1}), {"a": 750, "b": 250})

    def test_rejects_zero_weights(self):
        with self.assertRaises(ValueError):
            A.split_cents(10, {"a": 0})


class HierarchyTests(unittest.TestCase):
    def setUp(self):
        self.root = model.load(ROOT / "data/hierarchy.json")

    def test_sample_is_clean(self):
        self.assertFalse(V.has_errors(V.validate(self.root)))

    def test_missing_owner_is_error(self):
        bu = next(n for n in self.root.walk() if n.kind == "bu")
        bu.owner = ""
        self.assertIn("H005-owner", [f.rule for f in V.validate(self.root)])

    def test_duplicate_account_detected(self):
        accts = [n for n in self.root.walk() if n.kind == "account" and not n.is_pool]
        accts[1].attrs["account_id"] = accts[0].attrs["account_id"]
        accts[1].attrs["cloud"] = accts[0].attrs["cloud"]
        self.assertIn("H012-multi-parent", [f.rule for f in V.validate(self.root)])

    def test_bad_kind_order(self):
        prod = next(n for n in self.root.walk() if n.kind == "product")
        prod.kind = "bu"
        self.assertIn("H004-kind-order", [f.rule for f in V.validate(self.root)])


class AllocationTests(unittest.TestCase):
    def setUp(self):
        self.root = model.load(ROOT / "data/hierarchy.json")
        self.rules = json.loads((ROOT / "data/allocation_rules.json").read_text())
        self.rows = A.load_billing(ROOT / "data/billing_2026-10.csv")

    def test_conservation(self):
        res = A.allocate(self.root, self.rows, self.rules)
        self.assertTrue(res["conserved"])
        self.assertEqual(res["total_billed"], res["total_loaded"])

    def test_unmapped_goes_to_pool(self):
        res = A.allocate(self.root, self.rows, self.rules)
        self.assertGreater(res["pools"]["unallocated"], 0)

    def test_even_split_security(self):
        res = A.allocate(self.root, self.rows, self.rules)
        vals = [res["allocated"][t]["security"] for t in self.rules["targets"]]
        self.assertLessEqual(max(vals) - min(vals), 1)

    def test_pool_without_rule_flagged_not_lost(self):
        rules = json.loads(json.dumps(self.rules))
        rules["pools"] = [p for p in rules["pools"] if p["pool"] != "support"]
        res = A.allocate(self.root, self.rows, rules)
        self.assertIn("support", res["unruled_pools"])
        self.assertTrue(res["conserved"])

    def test_mermaid_renders_every_node(self):
        res = A.allocate(self.root, self.rows, self.rules)
        m = R.mermaid(self.root, res["per_account"])
        self.assertEqual(m.count('["'), sum(1 for _ in self.root.walk()))


if __name__ == "__main__":
    unittest.main()
