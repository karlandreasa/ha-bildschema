"""Checks that every relative import in the integration points at a module (and name) that exists."""
import ast, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1] / "custom_components/bildschema"
bad = 0
def names_in(path):
    tree = ast.parse(path.read_text())
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n in tree.body: out.add(n.name)
        elif isinstance(n, ast.Assign) and n in tree.body:
            for t in n.targets:
                if isinstance(t, ast.Name): out.add(t.id)
        elif isinstance(n, ast.AnnAssign) and n in tree.body and isinstance(n.target, ast.Name): out.add(n.target.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)) and n in tree.body:
            for a in n.names:
                if a.name == "*" and isinstance(n, ast.ImportFrom) and n.level:
                    out |= names_in(resolve(path.parent, n.module, n.level))
                else: out.add(a.asname or a.name.split(".")[0])
    return out
def resolve(base, module, level):
    for _ in range(level - 1): base = base.parent
    p = base.joinpath(*(module or "").split(".")) if module else base
    return p / "__init__.py" if p.is_dir() else p.with_suffix(".py")
for f in sorted(ROOT.rglob("*.py")):
    for n in ast.walk(ast.parse(f.read_text())):
        if isinstance(n, ast.ImportFrom) and n.level:
            target = resolve(f.parent, n.module, n.level)
            if not target.exists():
                # "from . import x" – x may be a module
                if n.module is None and all((f.parent / (a.name + ".py")).exists() or (f.parent / a.name).is_dir() for a in n.names): continue
                print(f"{f.relative_to(ROOT)}: missing module {n.module}"); bad += 1; continue
            if target.name == "__init__.py" and n.module is None: 
                continue
            have = names_in(target)
            for a in n.names:
                if a.name != "*" and a.name not in have and not (target.parent / (a.name + ".py")).exists() and not (target.parent / a.name).is_dir():
                    print(f"{f.relative_to(ROOT)}: {n.module}.{a.name} not found"); bad += 1
print("imports ok" if not bad else f"{bad} problems"); sys.exit(1 if bad else 0)
