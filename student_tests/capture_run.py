"""运行实际命令并保存原始输出、时间、参数和退出码，不生成预设结果。"""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    destination, *args = sys.argv[1:]
    if not args:
        raise SystemExit('usage: capture_run.py LOG_PATH PYTHON_ARGUMENTS...')
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise SystemExit(f'evidence already exists: {path}')
    start = datetime.datetime.now().astimezone().isoformat()
    command = [sys.executable, *args]
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    result = subprocess.run(command, capture_output=True, encoding='utf-8', env=env)
    end = datetime.datetime.now().astimezone().isoformat()
    raw = result.stdout + result.stderr
    path.write_text(f'start: {start}\ncommand: {subprocess.list2cmdline(command)}\n\n{raw}\nexit_code: {result.returncode}\nend: {end}\n', encoding='utf-8')
    path.with_suffix('.json').write_text(json.dumps(dict(start=start, end=end, command=command, exit_code=result.returncode), indent=2), encoding='utf-8')
    print(raw)
    print(f'evidence: {path}; exit_code: {result.returncode}')
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
