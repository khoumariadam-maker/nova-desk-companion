"""Train nearest prototypes on session groups. Default input is synthetic only."""
import argparse
import json
import math
import random
import re
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
LABELS = ['stationary', 'picked_up', 'shaken', 'tilted', 'tapped', 'placed_down', 'carried']
FIELDS = ['min |a|', 'max |a|', 'rms |a|-1', 'mean horizontal', 'mean |gz|',
          'peak |gz|', 'mean jerk', 'peak jerk', 'first z', 'last z', 'first |gz|', 'last |gz|']


def window(item):
    rows = item['rows']
    if (item['v'] != 1 or item['hz'] != 50 or item['label'] not in LABELS
            or not re.fullmatch(r'[A-Za-z0-9_-]{1,48}', item['session'])
            or item['source'] not in ('device', 'mock', 'simulation', 'synthetic')
            or len(rows) != 32):
        raise ValueError("Bad metadata or sample count")
    if any(len(row) != 4 or any(type(x) not in (float, int) or not -bound <= x <= bound
                                for x, bound in zip(row, (4, 4, 4, 251))) for row in rows):
        raise ValueError("Out-of-range sample")
    return item


def synth(label, rng, style):
    """One independent 640 ms trace. Jitter event phase, intensity and session bias."""
    rows = []
    event = rng.randrange(9, 22)
    gain = rng.uniform(.6, 1.4) * style[0]
    angle = rng.uniform(.38, 1.3) * rng.choice([-1, 1])
    phase = rng.uniform(0, 6.28)
    freq = rng.uniform(.58, 1.05)
    sign = rng.choice([-1, 1])
    for i in range(32):
        offset = i - event
        x, y, g = style[1:]
        z = math.sqrt(1 - x*x - y*y)
        if label == 'picked_up':
            z += .46 * gain * (math.exp(-((offset+3)/3)**2) - math.exp(-((offset-4)/4)**2))
            g += sign * gain * (19 + 9 * math.sin(phase+i*.25)) * (offset >= -4)
        elif label == 'shaken':
            x += 1.65 * gain * math.sin(phase+i*freq)
            z += .96 * gain * math.cos(phase+i*freq)
            g += 91 * gain * math.sin(phase+i*freq)
        elif label == 'tilted':
            a = angle * min(1, max(0, (offset+10)/13))
            z = math.cos(a)
            x = math.sin(a)
            g += gain * 9 * (-10 < offset < 3)
        elif label == 'tapped':
            z += gain * (1.23 * (offset == 0) - .46 * (offset == 1))
            y += .24 * sign * gain * (offset == 0)
        elif label == 'placed_down':
            z += gain * (1.03 * (offset == 0) - .24 * (-5 < offset < 0))
            g += sign * gain * 13 * (offset < 0)
        elif label == 'carried':
            x += .17 * gain * math.cos(phase+i*.22)
            z += .24 * gain * math.sin(phase+i*.29)
            g += 20 * gain * math.cos(phase+i*.24)
        rows.append([round(rng.gauss(u, .023), 4) for u in (x, y, z)] + [round(rng.gauss(g, 1.7), 3)])
    return rows


def fixture():
    rng = random.Random(20261220)
    for i in range(10):
        style = (rng.uniform(.8, 1.2), rng.uniform(-.1, .1), rng.uniform(-.1, .1), rng.uniform(-3, 3))
        for label in LABELS:
            for _ in range(6):
                yield window(dict(v=1, hz=50, source='synthetic', session=f'sim{i}', label=label,
                                  rows=synth(label, rng, style)))


def features(rows):
    r = np.asarray(rows)
    norm = np.linalg.norm(r[:, :3], axis=1)
    jerk = np.linalg.norm(np.diff(r[:, :3], axis=0), axis=1)
    g, z = abs(r[:, 3]), r[:, 2]
    return [norm.min(), norm.max(), np.sqrt(np.mean((norm-1)**2)),
            np.linalg.norm(r[:, :2], axis=1).mean(), g.mean(), g.max(),
            jerk.mean(), jerk.max(), z[:8].mean(), z[-8:].mean(), g[:8].mean(), g[-8:].mean()]


def rules(f):
    if f[6] > .51:
        return 2
    if f[7] > .55:
        return 5 if f[10] > 9 else 4
    if f[3] > .29:
        return 3
    if f[11] - f[10] > 6:
        return 1
    return 6 if f[2] > .07 or f[4] > 7 else 0


def centers(rows):
    def far(point):
        return rows[np.argmax(np.linalg.norm(rows-point, axis=1))]
    a = far(rows.mean(axis=0))
    pair = np.array([a, far(a)])
    for _ in range(16):
        groups = np.argmin(np.linalg.norm(rows[:, None]-pair, axis=2), axis=1)
        updated = np.array([rows[groups == i].mean(axis=0) if i in groups else pair[i] for i in range(2)])
        if np.array_equal(updated, pair):
            break
        pair = updated
    return pair


def evaluate(truth, pred):
    matrix = np.zeros((7, 7), dtype=int)
    np.add.at(matrix, (truth, pred), 1)
    tp = matrix.diagonal()
    found, total = matrix.sum(axis=0), matrix.sum(axis=1)
    scores = dict(precision=tp/np.maximum(1, found), recall=tp/total, f1=2*tp/(found+total))
    per_class = {s: {k: v[i] for k, v in scores.items()} for i, s in enumerate(LABELS)}
    return dict(accuracy=tp.sum()/len(truth), **{k: v.mean() for k, v in scores.items()},
                confusion=matrix.tolist(), perClass=per_class)


def train(data, test_sessions):
    sources = {r['source'] for r in data}
    if len(sources) != 1:
        raise ValueError('Choose one provenance. Synthetic and real data must stay separate.')
    if not test_sessions or not test_sessions <= {r['session'] for r in data}:
        raise ValueError('Specify valid held-out session(s)')
    labels = np.array([LABELS.index(r['label']) for r in data])
    X = np.array([features(r['rows']) for r in data])
    test = np.array([r['session'] in test_sessions for r in data])
    for i, label in enumerate(LABELS):
        if (labels[~test] == i).sum() < 2 or i not in labels[test]:
            raise ValueError(f'Need at least two training and one test windows for {label}')
    scales = 1 / np.maximum(1e-4, X[~test].std(axis=0))
    prototypes = np.vstack([centers(X[(labels == i) & ~test]*scales) for i in range(7)])
    predicted = np.argmin(np.linalg.norm(X[test, None]*scales - prototypes, axis=2), axis=1)//2
    metrics = dict(source=sources.pop(), train=int((~test).sum()), test=int(test.sum()),
                   model=evaluate(labels[test], predicted),
                   rules=evaluate(labels[test], [rules(x) for x in X[test]]))
    return dict(labels=LABELS, fields=FIELDS, scales=scales.tolist(), centers=prototypes.tolist(), metrics=metrics)


def cpp(model):
    def vector(a):
        return '{' + ', '.join(f'{v:.9e}f' for v in a) + '}'
    return '\n'.join([
        '// Generated by ml/train.py. Source: ' + model['metrics']['source'],
        '#pragma once', 'namespace nova { namespace gesture {',
        'constexpr const char* names[] = {' + ', '.join(json.dumps(k) for k in LABELS) + '};',
        'constexpr float scales[12] = ' + vector(model['scales']) + ';',
        'constexpr float centers[14][12] = {',
        *['    ' + vector(p) + ',' for p in model['centers']],
        '};', '}}', ''
    ])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input', type=Path, nargs='+', help='JSONL groups, one provenance')
    cli.add_argument('--test', nargs='+', help='held-out sessions')
    cli.add_argument('--output', type=Path, help='separate export directory required for collected data')
    args = cli.parse_args()
    if args.input and (not args.test or not args.output or args.output.resolve() == ROOT):
        cli.error('Use --test SESSION ... --output NEW_DIRECTORY for captured data')
    out = args.output or ROOT
    out.mkdir(parents=True, exist_ok=True)
    if args.input:
        data = [window(json.loads(line)) for path in args.input
                for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    else:
        data = list(fixture())
        (out/'synthetic.jsonl').write_text(''.join(json.dumps(r, separators=(',', ':'))+'\n'
                                                  for r in data), encoding='utf-8')
    model = train(data, set(args.test or ['sim8', 'sim9']))
    metrics = model['metrics']
    (out/'metrics.json').write_text(json.dumps(metrics, indent=2)+'\n', encoding='utf-8')
    if not args.input:
        model['examples'] = {label: next(r['rows'] for r in data if r['label'] == label) for label in LABELS}
    (out/'model.js').write_text('globalThis.NovaWeights = '+json.dumps(model, separators=(',', ':'))+';\n',
                                encoding='utf-8')
    header = out/'gesture_model.h' if args.output else ROOT.parent/'firmware/include/gesture_model.h'
    header.write_text(cpp(model), encoding='utf-8')
    print(metrics['source'], metrics['train'], 'train /', metrics['test'], 'held out')
    for name in ('rules', 'model'):
        print(name, *(f'{k}={metrics[name][k]:.4f}' for k in ('accuracy', 'precision', 'recall', 'f1')))
        for row in metrics[name]['confusion']:
            print(*row)


if __name__ == '__main__':
    main()
