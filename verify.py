"""Verify examples or a complete generated directory independently of benchmark.py."""
import hashlib
import json
import sys
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def row_after(s, table):
    mask = int(table[::-1], 2)
    radius = {8: 1, 32: 2}[len(table)]
    out = []
    for i in range(len(s)):
        index = 0
        for off in range(-radius, radius+1):
            index = index*2 + int(s[(i+off) % len(s)])
        out.append(str((mask >> index) & 1))
    return ''.join(out)


def check(folder):
    folder = Path(folder)
    def load(name):
        lines = (folder/(name+'.jsonl')).read_text(encoding='utf-8').splitlines()
        return [json.loads(x) for x in lines]

    cases, keys = load('cases'), load('answers')
    require(cases and len(cases) == len(keys), 'Case count mismatch')
    seen, states, pairs = set(), set(), set()
    valid = fixed = 0
    for case, key in zip(cases, keys):
        cid, a, b = case['id'], case['A'], case['B']
        history = case['history']
        require(cid == key['id'] and cid not in seen, 'Invalid ID')
        seen.add(cid)
        require(len(a) == len(b) and len(a) in (8, 32), cid)
        require(set(a+b) <= set('01') and sum(x != y for x,y in zip(a,b)) == 1, cid)
        require(len(history) == 4 and all(len(r)==15 and set(r)<=set('01') for r in history), cid)
        for j, s in enumerate(history):
            result = row_after(s, a)
            require(result == row_after(s, b), cid)
            if j < 3:
                require(result == history[j+1], cid)
        s = history[-1]
        pair = tuple(sorted((a,b)))
        pairs.add(pair)
        state = (pair, min(s[i:]+s[:i] for i in range(15)))
        require(len(set(s)) == 2 and state not in states, cid)
        states.add(state)
        choices = []
        for p in range(15):
            trial = format(int(s, 2) ^ (1 << (14-p)), '015b')
            if row_after(trial, a) != row_after(trial, b):
                choices.append(p)
        require(0 < len(choices) < 15 and choices == key['valid']
                and all(type(i) is int for i in key['valid']), cid)
        valid += len(choices)
        fixed += int(7 in choices)
    result = dict(cases=len(cases), distinct_pairs=len(pairs), valid_actions=valid, fixed_7=fixed)
    if (folder/'summary.json').is_file():
        meta = json.loads((folder/'summary.json').read_text(encoding='utf-8'))
        for name in ('cases.jsonl', 'answers.jsonl', 'direct.jsonl', 'guided.jsonl'):
            digest = hashlib.sha256((folder/name).read_bytes()).hexdigest()
            require(meta['sha256'][name] == digest, name+' checksum mismatch')
        require(all(meta[k] == v for k,v in result.items()), 'Summary mismatch')
    return result


if __name__ == '__main__':
    print(json.dumps(check(sys.argv[1] if len(sys.argv)>1 else 'examples'), indent=2))
