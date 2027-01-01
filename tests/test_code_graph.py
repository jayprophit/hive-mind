import os, tempfile, unittest
from pathlib import Path
from core.code_graph import CodeGraph, GraphError


class CodeGraphTests(unittest.TestCase):
    def test_scan_python_symbols_and_imports(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "sample.py")
            Path(p).write_text("import os\nfrom json import dumps\n\nclass A:\n    def method(self):\n        pass\n\ndef top():\n    pass\n", encoding="utf-8")
            g = CodeGraph()
            g.scan_python(p, root=d)
            out = g.export()
            ids = {n["id"] for n in out["nodes"]}
            self.assertIn("module:sample.py", ids)
            self.assertIn("class:sample.py:A", ids)
            self.assertIn("function:sample.py:method", ids)
            self.assertIn("function:sample.py:top", ids)
            rels = {(e["src"], e["dst"], e["relation"]) for e in out["edges"]}
            self.assertIn(("module:sample.py", "class:sample.py:A", "contains"), rels)
            self.assertIn(("module:sample.py", "import:os", "imports"), rels)
            self.assertIn(("module:sample.py", "import:json", "imports"), rels)

    def test_deterministic_export_and_digest(self):
        g = CodeGraph()
        g.add_node("a", "module", "a.py", "a.py")
        g.add_edge("a", "b", "imports")
        a = g.export(); b = g.export()
        self.assertEqual(a, b)
        self.assertEqual(len(a["digest"]), 64)

    def test_missing_fields_rejected(self):
        g = CodeGraph()
        with self.assertRaises(GraphError):
            g.add_node("", "module", "x", "x")
        with self.assertRaises(GraphError):
            g.add_edge("a", "", "imports")

    def test_sqlite_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "g.sqlite")
            g = CodeGraph(db)
            g.add_node("n1", "module", "m", "m.py")
            g.close()
            g2 = CodeGraph(db)
            self.assertEqual(g2.export()["nodes"][0]["id"], "n1")
            g2.close()


if __name__ == "__main__":
    unittest.main()
