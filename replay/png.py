"""Lossless search over PNG filter policies, preserving non-IDAT chunks.

Scope: standard noninterlaced 8-bit RGB PNGs. Use trusted benchmark files.
Only filtered bytes and lengths are kept during search. A final encoding
materializes the winner and is verified separately by Pillow.
"""
import argparse
from pathlib import Path
from struct import pack, unpack
import zlib

import numpy as np
from PIL import Image
from io import BytesIO

from .planner import rank
from .curve import fast_plan


def chunks(data):
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('not a PNG')
    pos = 8
    while pos < len(data):
        n, tag = unpack('>I4s', data[pos:pos+8])
        end = pos+n+12
        if (end > len(data) or zlib.crc32(data[pos+4:end-4])
                != int.from_bytes(data[end-4:end], 'big')):
            raise ValueError('invalid chunk')
        yield tag, data[pos:end]
        pos = end


def replace_payload(source, data):
    result = [source[:8]]
    emitted = False
    for tag, chunk in chunks(source):
        if tag != b'IDAT':
            result.append(chunk)
        elif not emitted:
            result.extend((pack('>I', len(data)), tag, data,
                           pack('>I', zlib.crc32(tag+data))))
            emitted = True
    return b''.join(result)


def policies(source):
    """All five standard filters and a per-row minimum-absolute-sum rule."""
    parts = list(chunks(source))
    if (parts[0][0] != b'IHDR' or parts[0][1][16:21] != bytes([8, 2, 0, 0, 0])
            or any(tag in (b'acTL', b'dSIG') for tag, _ in parts)):
        raise ValueError('expected a noninterlaced 8-bit RGB PNG')
    with Image.open(BytesIO(source)) as im:
        x = np.asarray(im, dtype=np.int16)
    h = len(x)
    a, b, c = (np.zeros_like(x) for _ in range(3))
    a[:, 1:] = x[:, :-1]
    b[1:] = x[:-1]
    c[1:, 1:] = x[:-1, :-1]
    da, db, dc = abs(b-c), abs(a-c), abs(a+b-2*c)
    paeth = np.where((da <= db) & (da <= dc), a, np.where(db <= dc, b, c))
    rows = np.empty((5, h, x.shape[1]*3+1), dtype=np.uint8)
    for tag, predictor in enumerate((0, a, b, (a+b)//2, paeth)):
        rows[tag, :, 0] = tag
        rows[tag, :, 1:] = (x-predictor).reshape(h, -1)
    scores = abs(rows[:, :, 1:].view(np.int8).astype(np.int16)).sum(axis=2)
    adaptive = rows[scores.argmin(axis=0), np.arange(h)]
    return [r.tobytes() for r in rows]+[adaptive.tobytes()], h


def bands(streams, height, count):
    if not 1 <= count <= min(12, height):
        raise ValueError('choose 1 to 12 nonempty bands')
    stride = len(streams[0])//height
    return [(streams[5][lo:hi], streams[4][lo:hi])
            for i in range(count)
            for lo, hi in [(stride*(height*i//count), stride*(height*(i+1)//count))]]


def schedule(blocks, slots, fixed=None):
    depth = len(blocks)
    n = 2**(depth+1)-1
    children = [(2*i+1, 2*i+2) if 2*i+2 < n else () for i in range(n)]
    cost = [0]+[len(blocks[(v+1).bit_length()-2][0]) for v in range(1, n)]
    if fixed is None:
        total, forest = fast_plan(children, cost, slots)
    else:
        if slots != 1 or not 1 <= fixed < depth:
            raise ValueError('fixed split requires one slot and an internal level')

        def routes(v, start, stop):
            for code in range(1 << (stop-start)):
                path = []
                parent = v
                for shift in reversed(range(stop-start)):
                    parent = 2*parent+1+((code >> shift) & 1)
                    path.append(parent)
                tail = () if stop == depth else tuple(routes(parent, stop, depth))
                for node in reversed(path):
                    tail = ((node, tail),)
                yield tail[0]
        forest = tuple(routes(0, 0, fixed))
        total = sum(len(pair[0])*(1 << (fixed if i < fixed else depth))
                    for i, pair in enumerate(blocks))
    if max(map(rank, forest)) > slots:
        raise AssertionError('too many saved states')
    return total, forest


def evaluate(blocks, forest, level=6):
    """Stream each occurrence into a compressor. Clone once per nonfinal child."""
    lengths = [None]*(1 << len(blocks))
    byte_count = copies = 0

    def visit(node, stream, used):
        nonlocal byte_count, copies
        v, children = node
        j = (v+1).bit_length()-2
        data = blocks[j][(v+1) & 1]
        byte_count += len(data)
        used += len(stream.compress(data))
        if not children:
            index = v+1-len(lengths)
            if index < 0 or lengths[index] is not None:
                raise AssertionError('invalid or duplicate terminal')
            lengths[index] = used+len(stream.flush())
        else:
            for child in children[:-1]:
                copies += 1
                visit(child, stream.copy(), used)
            # The last branch consumes the parent. No saved copy remains.
            visit(children[-1], stream, used)
    for tree in forest:
        visit(tree, zlib.compressobj(level), 0)
    if None in lengths:
        raise AssertionError('missing terminal')
    return lengths, byte_count, copies


def materialize(source, blocks, index, level=6):
    bits = format(index, f'0{len(blocks)}b')
    data = b''.join(pair[int(bit)] for pair, bit in zip(blocks, bits))
    output = replace_payload(source, zlib.compress(data, level))
    with Image.open(BytesIO(source)) as a, Image.open(BytesIO(output)) as b:
        if a.mode != b.mode or a.size != b.size or a.tobytes() != b.tobytes():
            raise AssertionError('pixel mismatch')
    return output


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


def optimize(source, count=4, slots=1, *, exhaustive=True):
    streams, height = policies(source)
    blocks = bands(streams, height, count)
    def smallest(candidate):
        # The restricted search can miss a cheap whole-file policy.
        output = min(source, candidate, key=len)
        for stream in streams:
            other = replace_payload(source, zlib.compress(stream, 6))
            if len(other) < len(output):
                output = other
        with Image.open(BytesIO(source)) as x, Image.open(BytesIO(output)) as y:
            if (x.mode, x.size, x.tobytes()) != (y.mode, y.size, y.tobytes()):
                raise AssertionError('pixel mismatch')
        return output

    if not exhaustive:
        if slots < 1:
            raise ValueError('greedy trials require one slot')
        index = greedy(blocks)
        candidate = materialize(source, blocks, index)
        # Two trials and one advance per band, excluding final emission.
        return smallest(candidate), index, 3*sum(len(b[0]) for b in blocks), 2*count
    total, forest = schedule(blocks, slots)
    scores, work, copies = evaluate(blocks, forest)
    index = scores.index(min(scores))
    candidate = materialize(source, blocks, index)
    if total != work:
        raise AssertionError('plan mismatch')
    return smallest(candidate), index, work, copies


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--bands', type=int, default=4)
    parser.add_argument('--slots', type=int, default=1)
    parser.add_argument('--exact', action='store_true',
                        help='certify the smallest IDAT among all policy strings')
    args = parser.parse_args()
    original = args.source.read_bytes()
    output, winner, work, copies = optimize(original, args.bands, args.slots, exhaustive=args.exact)
    with args.output.open('xb') as f:
        f.write(output)
    print('band policy', format(winner, f'0{args.bands}b'), 'input bytes', len(original),
          'output bytes', len(output), 'search bytes processed', work, 'clones', copies)
