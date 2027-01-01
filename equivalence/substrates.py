"""Bounded checks on pinned upstream artifacts. Run with two local checkout paths."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter_ns
import zlib

CRYPTIDS = "b4d84c3c5a9561a5b5eaac611262014a367e8446"
ZIP = "4d42e075dcb80ea98b977dbd65b112cac0d5d549"


def table(path):
    lines = [r.split() for r in path.read_text().splitlines() if r and not r.startswith("#")]
    n = len(lines)
    width = (4*n).bit_length()
    code = "0"*(n.bit_length()-1) + bin(n)[2:]
    rows = []
    for row in lines:
        assert len(row) == 2
        out = []
        for cell in row:
            value = 0
            if cell != "---":
                bit, move, state = int(cell[0]), cell[1], int(cell[2:])
                assert bit in (0,1) and move in "LR" and 0 <= state < n
                value = 1 + 4*state + 2*bit + int(move == "R")
                out.append((bit, 1 if move == "R" else -1, state))
            else:
                out.append(None)
            code += format(value, f"0{width}b")
        rows.append(out)
    return rows, code


def goldbach(root, size):
    path = root / (f"artifacts/goldbach_{size}/machine.txt" if size != 25 else
                   "baselines/tables/goldbach_25.txt")
    rows, code = table(path)
    assert len(rows) == size and len(code) == 9 + 14*size
    # Upstream cumulative transition checkpoints: boot and entry to n=42,102.
    times = {19: (50, 180247, 7681657), 21: (125, 339411, 11580401),
             25: (49, 170966, 6714104)}[size]
    tape = set()
    pos = state = steps = 0
    samples = []
    start = perf_counter_ns()
    for end, n in zip(times, (4, 42, 102)):
        while steps < end:
            transition = rows[state][pos in tape]
            assert transition is not None
            mark, move, state = transition
            if mark:
                tape.add(pos)
            else:
                tape.discard(pos)
            pos += move
            steps += 1
        relative = {x-pos for x in tape}
        expected = (set(range(n-1)) | {n, n+1, n+2} if size != 25 else
                    set(range(-n, -1)) | {0})
        assert state == {19: 14, 21: 1, 25: 0}[size] and relative == expected, (
            size, n, state, sorted(relative))
        samples.append(dict(n=n, steps=end, state=state, ones=len(tape), head=pos))
    return dict(states=size, bits=len(code), samples=samples,
                wall_ns=perf_counter_ns()-start, table_sha256=sha256(path.read_bytes()).hexdigest())


def inflate(data, bound=2_000_000):
    # Only for the pinned small examples. No archive names or filesystem extraction.
    output = bytearray()
    while data:
        decoder = zlib.decompressobj(31)
        output += decoder.decompress(data, bound+1-len(output))
        if not decoder.eof or len(output) > bound or len(decoder.unused_data) >= len(data):
            raise ValueError("invalid or oversized member")
        data = decoder.unused_data
    return bytes(output)


def compression(root):
    sys.path.insert(0, str(root))
    from turingzip.machine import Machine
    from turingzip.gz.compiler import GzCompiler
    from turingzip.gz.check import check
    rows = []
    for program, tape, name, expected in [
        ("parity", "10110", "parity_10110", "ODD"),
        ("prime", "^1111|AA", "is_4_prime", "COMPOSITE"),
        ("prime", "^1111111|AA", "is_7_prime", "PRIME")]:
        start = perf_counter_ns()
        m = Machine.load(root/"programs"/(program+".tm"))
        compiler = GzCompiler(m)
        data = compiler.file(tape)
        build_ns = perf_counter_ns()-start
        start = perf_counter_ns()
        cases = check(compiler)
        assert data == (root/"examples"/(name+".gz")).read_bytes()
        check_ns = perf_counter_ns()-start
        start = perf_counter_ns()
        for steps, (_, head, state) in enumerate(m.run(tape, 1000)):
            pass
        raw_ns = perf_counter_ns()-start
        assert head < 0 and state == expected
        size = len(data)
        peak = size
        consumed = 0
        start = perf_counter_ns()
        for j in range(2*steps+2):
            assert data.startswith(b"\x1f\x8b")
            consumed += len(data)
            data = inflate(data)
            peak = max(peak, len(data))
        extract_ns = perf_counter_ns()-start
        start = perf_counter_ns()
        assert data.startswith(expected.encode()+b"\n")
        verify_ns = perf_counter_ns()-start
        rows.append(dict(name=name, source_steps=steps, extractions=2*steps+2,
                         result=expected, initial_bytes=size, peak_bytes=peak,
                         processed_input_bytes=consumed, local_cases=cases, build_ns=build_ns,
                         check_ns=check_ns, raw_ns=raw_ns, extract_ns=extract_ns, verify_ns=verify_ns))
    return rows


def revision(path):
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cryptids", type=Path)
    parser.add_argument("turing_zip", type=Path)
    args = parser.parse_args()
    assert revision(args.cryptids) == CRYPTIDS and revision(args.turing_zip) == ZIP
    print(json.dumps(dict(cryptids=CRYPTIDS, turingzip=ZIP,
                          machines=[goldbach(args.cryptids, n) for n in (19, 21, 25)],
                          gzip=compression(args.turing_zip.resolve())), indent=2))
