"""Genesis 07: deterministic, offline experiment selection on a binary ring."""
import argparse
import hashlib
import json
import random
from pathlib import Path

N = 15


def change(s, i):
    return s[:i] + ('0' if s[i] == '1' else '1') + s[i+1:]


def step(s, table):
    radius = 2 if len(table) == 32 else 1
    padded = s[-radius:] + s + s[:radius]
    return ''.join(table[int(padded[j:j+2*radius+1], 2)] for j in range(len(s)))


def solve(case):
    a, b = case['A'], case['B']
    s = case['history'][-1]
    if step(s, a) != step(s, b):
        raise ValueError('The rules already disagree without intervention')
    return [i for i in range(len(s)) if step(change(s, i), a) != step(change(s, i), b)]


def encode(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(',', ':'), sort_keys=True)


def write(path, rows):
    path.write_bytes(''.join(encode(row)+'\n' for row in rows).encode('utf-8'))


def read(path):
    return [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]


def prompt(case,variant='direct'):
    a,b=case['A'],case['B']
    width=3 if len(a)==8 else 5
    h=case['history']
    xx='\n'.join('t%d %s'%(i,s) for i,s in enumerate(h))
    text=f"""Two synchronous binary simulators run on a ring of {N} sites. The leftmost site is 0. The last site is {N-1}. Each output site reads a centered window of {width} consecutive bits, wrapping around, in left-to-right order. Interpret this window as a binary number with the most significant bit on the left. Use that number as a zero-based index into the corresponding table below. The leftmost bit of each table is entry 0.
A {a}
B {b}
Matching observations
{xx}
The two simulators would also agree on the next row without a change. Pick exactly ONE bit of t3 to flip in BOTH simulators so that their next rows differ somewhere after one update. At least one choice works. Submit only a JSON object with one integer field named "index"."""
    if variant=='guided':text+=' Compare the tables and check which local windows a single flip can create.'
    return text


def make(dest, seed=710901, total=1000):
    """Use a fresh output directory to protect prior experiments."""
    if total < 2 or total % 2:
        raise ValueError('Choose an even number of cases >= 2')
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    rng = random.Random(seed)

    def bits(n):
        return format(rng.getrandbits(n), f'0{n}b')

    inputs, answers, used = [], [], set()
    for width in (3, 5):
        m = 1 << width
        kept = 0
        for _ in range(2_000_000):
            a, initial = bits(m), bits(N)
            history = [initial]
            for _ in range(3):
                history.append(step(history[-1], a))
            b = change(a, rng.randrange(m))
            if any(step(row, a) != step(row, b) for row in history):
                continue
            state = history[-1]
            if len(set(state)) == 1:
                continue
            key = (*sorted([a, b]), min(state[j:]+state[:j] for j in range(N)))
            if key in used:
                continue
            case = dict(id=f'G{len(inputs)+1:04d}', A=a, B=b, history=history)
            valid = solve(case)
            if not 0 < len(valid) < N:
                continue
            used.add(key)
            inputs.append(case)
            answers.append(dict(id=case['id'], valid=valid))
            kept += 1
            if kept == total // 2:
                break
        else:
            raise ValueError('Sampling limit exceeded. Try a smaller count.')
    write(dest/'cases.jsonl', inputs)
    write(dest/'answers.jsonl', answers)
    for mode in ('direct', 'guided'):
        write(dest/(mode+'.jsonl'), (dict(id=c['id'], prompt=prompt(c, mode)) for c in inputs))
    summary = dict(seed=seed, cases=total, fixed_7=sum(7 in a['valid'] for a in answers),
                   valid_actions=sum(len(a['valid']) for a in answers),
                   distinct_pairs=len({tuple(sorted((c['A'], c['B']))) for c in inputs}),
                   sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in sorted(dest.glob('*.jsonl'))})
    (dest/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    return summary


def score(cases, predictions):
    rows = read(cases)
    ids = {c['id'] for c in rows}
    if not rows or len(ids) != len(rows):
        raise ValueError('Missing cases or duplicate case IDs')
    pred = {}
    for p in read(predictions):
        if p['id'] not in ids or p['id'] in pred:
            raise ValueError('Unknown or duplicate prediction ID')
        pred[p['id']] = p.get('index')
    correct = invalid = 0
    for c in rows:
        i = pred.get(c['id'])
        if type(i) is not int or not 0 <= i < N:
            invalid += 1
            continue
        correct += int(i in solve(c))
    return dict(total=len(rows), correct=correct, invalid_or_missing=invalid,
                rate=correct/len(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    gen = commands.add_parser('make', help='Generate data in a new folder')
    gen.add_argument('dest')
    gen.add_argument('seed', type=int, nargs='?', default=710901)
    gen.add_argument('total', type=int, nargs='?', default=1000)
    run = commands.add_parser('score', help='Score an ID-index JSONL file')
    run.add_argument('cases')
    run.add_argument('predictions')
    args = parser.parse_args()
    result = (make(args.dest, args.seed, args.total) if args.command == 'make'
              else score(args.cases, args.predictions))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
