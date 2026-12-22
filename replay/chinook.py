"""Measure all 18 variants of a SQLite migration fixture using real state copies."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import random
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns as clock

from .__main__ import commands
from .curve import fast_plan
from .paid import paid_plan

DIGEST = '7651ba378ac2fcd0dfc3c66fb101f7a7eed3ba39a612ec642b96e20702061f15'
CREATE = """CREATE TABLE Catalog AS
SELECT t.TrackId, t.Name, t.Composer, a.Title, ar.Name AS Artist, g.Name AS Genre
FROM Track AS t JOIN Album AS a USING (AlbumId)
JOIN Artist AS ar USING (ArtistId) LEFT JOIN Genre AS g USING (GenreId)"""
STAGES = [
    [CREATE],
    [f'CREATE INDEX lookup ON Catalog ({col} COLLATE NOCASE)'
     for col in ('Name', 'Artist', 'Title')],
    [f'ALTER TABLE Catalog ADD COLUMN rating INTEGER DEFAULT {val}' for val in (0, 3)],
    [f'UPDATE Catalog SET rating = 5 WHERE rowid BETWEEN 1 AND {n}' for n in (1, 10, 100)],
]
METHODS = ('restart', 'fixed_index', 'forward', 'paid', 'rollback')


def fixture():
    nodes, sql, depth = [[]], [''], [0]
    for v, cs in enumerate(nodes):
        if depth[v] < len(STAGES):
            for statement in STAGES[depth[v]]:
                cs.append(len(nodes))
                nodes.append([])
                sql.append(statement)
                depth.append(depth[v]+1)
    return nodes, sql, depth


def step(db, image, sql):
    if sql == CREATE:
        db.deserialize(image)
    db.execute(sql)


def connect():
    return sqlite3.connect(':memory:', isolation_level=None)


def copy(db, path=None):
    target = connect() if path is None else sqlite3.connect(path, isolation_level=None)
    db.backup(target)
    return target


def write(db, folder, slot):
    path = folder/f'{slot}.db' if folder else None
    return copy(db, path)


def discard(db, folder, slot):
    db.close()
    if folder:
        (folder/f'{slot}.db').unlink()


def result(db):
    # Test the actual index and default, edited range and total rating.
    index = db.execute("PRAGMA index_info(lookup)").fetchone()[2]
    default = int(db.execute("PRAGMA table_info(Catalog)").fetchall()[-1][4])
    n, total, edited = db.execute(
        'SELECT count(*), sum(rating), sum(rating=5) FROM Catalog').fetchone()
    return index, default, n, total, edited


def profile(image, folder):
    """Learn one price per stage from the first path, including real copies."""
    db = connect()
    rows = [(0, 0, 0)]
    for i, choices in enumerate(STAGES):
        start = clock()
        step(db, image, choices[0])
        edge = clock()-start
        written = read = 0
        if i+1 < len(STAGES):
            start = clock()
            checkpoint = write(db, folder, 0)
            written = clock()-start
            start = clock()
            new = copy(checkpoint)
            db.close()
            read = clock()-start
            discard(checkpoint, folder, 0)
            db = new
        rows.append((edge, written, read))
    db.close()
    return rows


def fixed(nodes):
    """One snapshot immediately after each index, replaying ALTER per leaf."""
    return tuple((1, ((index, tuple((col, ((leaf, ()),)) for col in nodes[index]
                                    for leaf in nodes[col])),)) for index in nodes[1])


def rollback(image, nodes, sql):
    """Transaction control when per-stage commits can be waived."""
    db = connect()
    step(db, image, CREATE)
    results = {}

    def visit(v):
        if not nodes[v]:
            results[v] = result(db)
        for c in nodes[v]:
            db.execute('SAVEPOINT branch')
            step(db, image, sql[c])
            visit(c)
            db.execute('ROLLBACK TO branch')
            db.execute('RELEASE branch')
    visit(1)
    db.close()
    return results


def run(method, image, tree, prices, folder):
    nodes, sql, depth = tree
    start = clock()
    if method == 'rollback':
        results = rollback(image, nodes, sql)
        return results, [clock()-start, None, None, None]
    cost, save, restore = ([prices[d][i] for d in depth] for i in range(3))
    if method == 'fixed_index':
        forest = fixed(nodes)
    elif method == 'paid':
        _, forest = paid_plan(nodes, cost, save, restore, 2)
    else:
        _, forest = fast_plan(nodes, cost, 0 if method == 'restart' else 2)
    planned = clock()-start
    db = None
    saved = {}
    results = {}
    copies = steps = 0
    for op, *args in commands(forest):
        if op == 'reset':
            if db is not None:
                db.close()
            db = connect()
        elif op == 'step':
            step(db, image, sql[args[0]])
            steps += 1
        elif op == 'save':
            saved[args[0]] = write(db, folder, args[0])
            copies += 1
        elif op == 'restore':
            db.close()
            db = copy(saved[args[0]])
            copies += 1
        elif op == 'drop':
            discard(saved.pop(args[0]), folder, args[0])
        elif op == 'test':
            results[args[0]] = result(db)
    db.close()
    if saved:
        raise AssertionError('live checkpoint at termination')
    return results, [clock()-start, planned, steps, copies]


def bench(path, repetitions, folder):
    image = path.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError('wrong fixture')
    tree = fixture()
    rng = random.Random(41)
    expected = {(idx, d, 3503, (3503-n)*d+5*n, n) for idx in ('Name', 'Artist', 'Title')
                for d in (0, 3) for n in (1, 10, 100)}
    baseline = None
    trials = []
    for _ in range(repetitions):
        start = clock()
        prices = profile(image, folder)
        trial = dict(profile_ns=clock()-start, prices_ns=prices)
        for name in rng.sample(METHODS, len(METHODS)):
            actual, trial[name] = run(name, image, tree, prices, folder)
            if baseline is None:
                baseline = actual
            if len(actual) != 18 or set(actual.values()) != expected or actual != baseline:
                raise AssertionError((name, actual))
        trials.append(trial)
    return dict(python=platform.python_version(), sqlite=sqlite3.sqlite_version,
                system=platform.platform(), sha256=DIGEST, trials=trials)


def report(data):
    trials = data['trials']
    print('rounds', len(trials), 'median profile ms', median(t['profile_ns'] for t in trials)/1e6)
    for name in METHODS:
        times = [t[name][0] for t in trials]
        if name in ('paid', 'forward'):
            print(name, 'with shared profile ms',
                  median(t[name][0]+t['profile_ns'] for t in trials)/1e6)
        print(name, 'median ms', median(times)/1e6, 'faster than paid',
              sum(t[name][0] < t['paid'][0] for t in trials),
              'step/copy counts', sorted(set(tuple(t[name][2:]) for t in trials)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, help='pinned Chinook SQLite fixture')
    parser.add_argument('--log', type=Path, default=Path(__file__).with_suffix('.json'))
    parser.add_argument('--rounds', type=int, default=21)
    args = parser.parse_args()
    if args.input:
        with TemporaryDirectory() as temp:
            data = {key: bench(args.input, args.rounds, folder)
                    for key, folder in [('memory', None), ('file', Path(temp))]}
        with args.log.open('x') as out:
            out.write(json.dumps(data).replace('}, {"profile_ns"', '},\n{"profile_ns"'))
            out.write('\n')
    for backend, data in json.loads(args.log.read_text()).items():
        print(backend)
        report(data)
