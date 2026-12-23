"""Offline parity and benchmark. Operates exclusively on synthetic windows."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import numpy as np
from train import ROOT, LABELS, window, train, features, rules, cpp, fixture

project = ROOT.parent
os.chdir(project)
tools = Path("D:/msys64/ucrt64/bin")
if not shutil.which("g++") and (tools/"g++.exe").exists():
    os.environ["PATH"] = str(tools) + os.pathsep + os.environ["PATH"]
data = [window(json.loads(line)) for line in (ROOT/'synthetic.jsonl').read_text().splitlines()]
assert data == list(fixture())
model = train(data, {'sim8', 'sim9'})
assert cpp(model) == Path("firmware/include/gesture_model.h").read_text()
assert model['metrics'] == json.loads((ROOT/'metrics.json').read_text())
for invalid in [dict(source='unknown'), dict(session='?'), dict(hz=40),
                dict(rows=[[float('nan'),0,1,0]]*32), dict(rows=[[0,0,1,252]]*32), dict(rows=[])]:
    try:
        window({**data[0],**invalid})
    except ValueError:
        continue
    raise AssertionError(invalid)
try:
    train(data+[{**data[0], 'source':'device'}], {'sim8'})
except ValueError:
    pass
else:
    raise AssertionError('Mixed provenance')
print("PASS regenerated synthetic data, export parity, provenance, bounds and grouped split")
cases, vectors = [], []
for r in data:
    f = features(r['rows'])
    y = int(np.argmin(np.linalg.norm(f*np.array(model['scales'])-model['centers'], axis=1))//2)
    vectors.append(str(y)+' '+' '.join(str(v) for row in r['rows'] for v in row)+'\n')
    cases.append([LABELS[y],LABELS[rules(f)],f])
binary = Path('firmware/.pio/awakening-host.exe').resolve()
binary.parent.mkdir(exist_ok=True)
subprocess.run([os.getenv("CXX", "g++"),"-std=c++11","-O2","-Wall","-Wextra","-Werror",
                "-DNOVA_AWAKENING=1","-Ifirmware/include","firmware/test/awakening.cpp","-o",str(binary)], check=True)
subprocess.run([str(binary)],input=''.join(vectors),check=True,text=True)
subprocess.run(['node','ml/verify.cjs'],input=json.dumps(cases),check=True,text=True)
