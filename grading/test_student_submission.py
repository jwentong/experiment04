import ast,subprocess,sys
from pathlib import Path
def test_student_case_exists_and_runs():
    files=list(Path('student_tests').glob('test_*.py'));assert files
    tree=ast.parse('\n'.join(p.read_text(encoding='utf-8') for p in files))
    assert sum(isinstance(n,ast.FunctionDef) and n.name.startswith('test_') for n in ast.walk(tree))>=2
    assert any(isinstance(n,ast.Assert) for n in ast.walk(tree))
    assert any(isinstance(n,ast.Call) and getattr(n.func,'id',None) in {'Project','ResourcePool','resolve','make_record','summarize'} for n in ast.walk(tree))
    r=subprocess.run([sys.executable,'-m','pytest','student_tests','-q','-p','no:cacheprovider'],capture_output=True,text=True,timeout=30)
    assert r.returncode==0,r.stdout+r.stderr
