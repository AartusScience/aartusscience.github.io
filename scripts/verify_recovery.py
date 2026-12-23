"""Verify changed public files after a recovery push."""
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen

def output(*args):
    return subprocess.check_output(['git',*args],text=True).strip()

sha = output('rev-parse','HEAD')
changed = output('diff','--name-only','--diff-filter=AM','HEAD^','HEAD').splitlines()
pending = set(changed)
for attempt in range(14):
    for name in list(pending):
        try:
            url = 'https://aartusscience.org/'+name+'?recovery='+sha
            with urlopen(url,timeout=8) as response:
                if response.read()==Path(name).read_bytes():
                    pending.remove(name)
        except OSError as exc:
            print(name,exc)
    if not pending:
        break
    time.sleep(10)
if pending:
    raise SystemExit('Verify deployment manually: '+', '.join(sorted(pending)))
