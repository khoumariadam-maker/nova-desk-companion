"""Compare a fresh kicad-cli exported netlist to the design manifest."""
from pathlib import Path
import json
from xml.etree import ElementTree as ET

hw = Path(__file__).resolve().parents[1]/'hardware'
parts = json.loads((hw/'bom'/'parts.json').read_text())
actual = ET.parse(hw/'previews'/'NOVA.xml')
footprints = {node.get('ref'):node.findtext('footprint') for node in actual.findall('components/comp')}
assert footprints=={p['ref']:p['footprint'] for p in parts}, footprints
expected = {(p['ref'],pin):net for p in parts for pin,net in p['pins'].items()}
observed = {}
for wire in actual.findall('nets/net'):
    name = wire.get('name')
    nodes = wire.findall('node')
    if name.startswith('unconnected-'):
        assert len(nodes)==1,name
        name = None
    for node in nodes:
        pair=node.get('ref'),node.get('pin')
        assert pair not in observed,pair
        observed[pair]=name
errors = [(p,n,observed.get(p)) for p,n in expected.items() if p not in observed or observed[p]!=n]
assert not errors,errors
assert not observed.keys()-expected.keys(),observed.keys()-expected.keys()
print(f'Netlist matches {len(footprints)} footprints, {sum(bool(v) for v in expected.values())} connected pins, {sum(v is None for v in expected.values())} NC, {len(set(expected.values())-{None})} named nets.')
