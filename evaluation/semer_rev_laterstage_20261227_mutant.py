"""SEMER review 2026-12-27: remove the stage-C condition next.task == 'T2' inside engine()
of tools/engine_link1/run_engine.py, located by ast, in a DETACHED Research worktree at
54413dda. Usage: python3 -I -B this.py <research-worktree>. Restore with git checkout."""
import ast, sys, pathlib
p = pathlib.Path(sys.argv[1], 'tools/engine_link1/run_engine.py')
t = ast.parse(p.read_text())
fn = [n for n in t.body if isinstance(n, ast.FunctionDef) and n.name == 'engine'][0]
class R(ast.NodeTransformer):
    n = 0
    def visit_Compare(self, n):
        if (isinstance(n.comparators[0], ast.Constant) and n.comparators[0].value == 'T2'
                and 'next' in ast.unparse(n.left)):
            R.n += 1
            return ast.Constant(True)
        return self.generic_visit(n)
R().visit(fn)
assert R.n == 1, R.n
p.write_text(ast.unparse(t))
assert "get('task') == 'T2'" not in p.read_text()
print('mutant applied: 1 condition removed in engine()')
