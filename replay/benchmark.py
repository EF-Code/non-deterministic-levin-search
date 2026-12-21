"""Benchmark the four-band workload on the 24 Kodak PNGs; see replay/README.md."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
from time import perf_counter_ns, process_time_ns
import zlib

import PIL
import numpy as np

from .png import bands, chunks, evaluate, materialize, policies, schedule

METHODS = {'restart': (0, None), 'fixed': (1, 3), 'planned': (1, None), 'dfs': (3, None)}


def timed(function, *args):
    wall, cpu = perf_counter_ns(), process_time_ns()
    result = function(*args)
    return result, dict(cpu_ns=process_time_ns()-cpu, wall_ns=perf_counter_ns()-wall)


def greedy(blocks):
    # Pick each next band by finishing each trial prefix. Keep one live parent.
    stream = zlib.compressobj(6)
    index = 0
    for pair in blocks:
        def size(data):
            trial = stream.copy()
            return len(trial.compress(data))+len(trial.flush())
        choice = min(range(2), key=lambda j: size(pair[j]))
        stream.compress(pair[choice])
        index = index*2+choice
    return index


def search(blocks, method):
    total, forest = schedule(blocks, *METHODS[method])
    lengths, work, copies = evaluate(blocks, forest)
    if work != total:
        raise AssertionError('accounting mismatch')
    return lengths, work, copies


def run(path):
    source = path.read_bytes()
    (streams, height), prep = timed(policies, source)
    blocks = bands(streams, height, 4)
    # Common preparation and cheap controls warm up the compressor.
    controls = [len(zlib.compress(stream, 6)) for stream in streams]
    quick, quick_time = timed(greedy, blocks)
    rng = random.Random(path.name)
    scores, samples = None, []
    for repetition in range(3):
        order = list(METHODS)
        rng.shuffle(order)
        for method in order:
            (lengths, work, copies), metrics = timed(search, blocks, method)
            if scores is None:
                scores = lengths
            if scores != lengths:
                raise AssertionError('method disagreement')
            samples.append(dict(repetition=repetition, method=method, work=work,
                                copies=copies, **metrics))
    if scores[0] != controls[5] or scores[-1] != controls[4]:
        raise AssertionError('standalone stream mismatch')
    winner = scores.index(min(scores))
    output, finish = timed(materialize, source, blocks, winner)
    if sum(len(c)-12 for tag, c in chunks(output) if tag == b'IDAT') != scores[winner]:
        raise AssertionError('final stream mismatch')
    return dict(name=path.name, sha256=sha256(source).hexdigest(), height=height,
                original_bytes=len(source), candidate_bytes=len(output),
                output_bytes=min(len(output), len(source)), winner=winner,
                identical_bands=sum(a == b for a, b in blocks),
                scores=scores, controls=controls, greedy=quick, greedy_time=quick_time,
                preparation=prep, finish_verify=finish, samples=samples)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('results', type=Path)
    args = parser.parse_args()
    files = [args.inputs / f'kodim{i:02d}.png' for i in range(1, 25)]
    meta = dict(python=platform.python_version(), system=platform.platform(),
                zlib=zlib.ZLIB_RUNTIME_VERSION, numpy=np.__version__, pillow=PIL.__version__,
                workers=2, repetitions=3, level=6)
    with args.results.open('x') as out, ProcessPoolExecutor(2) as pool:
        print(json.dumps(meta), file=out, flush=True)
        for record in pool.map(run, files):
            print(record['name'], record['winner'], record['output_bytes'], flush=True)
            print(json.dumps(record), file=out, flush=True)
