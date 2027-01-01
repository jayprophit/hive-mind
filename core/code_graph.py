"""Trusted, dependency-free Python AST code graph (knowledge-graph remediation)."""
from __future__ import annotations
import ast, hashlib, json, os, sqlite3


class GraphError(ValueError):
    pass


class CodeGraph:
    def __init__(self, db_path=":memory:"):
        self.conn = sqlite3.connect(db_path)
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS nodes(id TEXT PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL, path TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS edges(src TEXT NOT NULL, dst TEXT NOT NULL, relation TEXT NOT NULL, PRIMARY KEY(src,dst,relation));
        """)

    def add_node(self, node_id, kind, name, path):
        if not all((node_id, kind, name, path)):
            raise GraphError("node fields required")
        self.conn.execute("INSERT OR REPLACE INTO nodes VALUES(?,?,?,?)", (node_id, kind, name, path)); self.conn.commit()

    def add_edge(self, src, dst, relation):
        if not all((src, dst, relation)):
            raise GraphError("edge fields required")
        self.conn.execute("INSERT OR REPLACE INTO edges VALUES(?,?,?)", (src, dst, relation)); self.conn.commit()

    def scan_python(self, path, root="."):
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=path)
        rel = os.path.relpath(path, root)
        module_id = "module:" + rel.replace(os.sep, "/")
        self.add_node(module_id, "module", os.path.basename(path), rel)
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                kind = "class" if isinstance(node, ast.ClassDef) else "function"
                node_id = "%s:%s:%s" % (kind, rel, node.name)
                self.add_node(node_id, kind, node.name, rel)
                self.add_edge(module_id, node_id, "contains")
            elif isinstance(node, ast.Import):
                for a in node.names:
                    self.add_edge(module_id, "import:" + a.name, "imports")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.add_edge(module_id, "import:" + node.module, "imports")
        return module_id

    def export(self):
        nodes = self.conn.execute("SELECT id,kind,name,path FROM nodes ORDER BY id").fetchall()
        edges = self.conn.execute("SELECT src,dst,relation FROM edges ORDER BY src,dst,relation").fetchall()
        body = {"schema": "hive-mind.code-graph.v1",
                "nodes": [dict(zip(("id", "kind", "name", "path"), r)) for r in nodes],
                "edges": [dict(zip(("src", "dst", "relation"), r)) for r in edges]}
        body["digest"] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return body

    def close(self):
        self.conn.close()
