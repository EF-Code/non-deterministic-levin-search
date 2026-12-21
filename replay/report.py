"""Audit frozen scores and times. Optionally recompute from the source files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

DATA = Path(__file__).with_name('kodak.jsonl')


def summarize(path=DATA, inputs=None):
    meta, *rows = (json.loads(line) for line in path.read_text().splitlines())
    if [r['name'] for r in rows] != [f'kodim{i:02d}.png' for i in range(1, 25)]:
        raise ValueError('not the complete Kodak set')
    expected = {'restart': (64, 0), 'fixed': (40, 8), 'planned': (36, 12), 'dfs': (30, 14)}
    timing = {key: [] for key in expected}
    for row in rows:
        if inputs is not None:
            verify(row, inputs)
        scores = row['scores']
        if (len(scores) != 16 or scores.index(min(scores)) != row['winner']
                or scores[0] != row['controls'][5] or scores[-1] != row['controls'][4]
                or row['output_bytes'] != min(row['candidate_bytes'], row['original_bytes'])):
            raise ValueError('score mismatch')
        band = (768*512*3+row['height'])//4
        for method, (edges, copies) in expected.items():
            samples = [s for s in row['samples'] if s['method'] == method]
            if ([s['repetition'] for s in samples] != [0, 1, 2] or
                    any(s['work'] != edges*band or s['copies'] != copies for s in samples)):
                raise ValueError('invalid work ledger')
            timing[method].append(median(s['wall_ns'] for s in samples)/1e6)
    print(meta)
    print('method | median ms | median paired time/planned | slower than planned')
    for method, series in timing.items():
        ratios = [t/p for t, p in zip(series, timing['planned'])]
        print(method, round(median(series), 2), round(median(ratios), 4),
              sum(v > 1 for v in ratios))
    print('greedy ms', median(r['greedy_time']['wall_ns'] for r in rows)/1e6)
    for label, key in [('greedy', lambda r:r['scores'][r['greedy']]),
                       ('adaptive', lambda r:r['scores'][0]),
                       ('best single policy', lambda r:min(r['controls']))]:
        diff = [key(r)-min(r['scores']) for r in rows]
        print(label, 'bytes saved, wins, ties, losses:', sum(diff),
              sum(x > 0 for x in diff), diff.count(0), sum(x < 0 for x in diff))
    print('files improved', sum(r['original_bytes'] > r['output_bytes'] for r in rows))
    print('original bytes, fallback bytes:', sum(r['original_bytes'] for r in rows),
          sum(r['output_bytes'] for r in rows))


def verify(row, inputs):
    import zlib
    from .png import bands, evaluate, greedy, materialize, policies, schedule
    source = (inputs/row['name']).read_bytes()
    if sha256(source).hexdigest() != row['sha256']:
        raise ValueError('source mismatch')
    streams, h = policies(source)
    blocks = bands(streams, h, 4)
    # One-shot encoding has no saved compressor state.
    independent = [len(zlib.compress(b''.join(blocks[j][(i >> (3-j)) & 1]
                                              for j in range(4)), 6)) for i in range(16)]
    _, forest = schedule(blocks, 1)
    scores, work, clones = evaluate(blocks, forest)
    if (independent != row['scores'] or scores != independent or clones != 12
            or work != 36*len(blocks[0][0]) or greedy(blocks) != row['greedy']
            or [len(zlib.compress(s, 6)) for s in streams] != row['controls']
            or len(materialize(source, blocks, row['winner'])) != row['candidate_bytes']):
        raise ValueError('score or work mismatch, check zlib version')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path)
    parser.add_argument('--log', type=Path, default=DATA)
    args = parser.parse_args()
    summarize(args.log, args.inputs)
