"""Verify archived outcomes, allocations and aggregates. Run from repo root."""
import argparse
import csv
import json
from pathlib import Path
from .bench import search, POLICIES, tasks, truth, verify, summarize, menu, allocate
from .residual import audit as mass
from .transport import audit as transport
from .skew import check as skew
from .deeper import check as deeper
from .frontier import audit as frontier

DATA = Path(__file__).with_name("data")


def read(name):
    return json.loads((DATA/name).read_text())


def records(file):
    with (DATA/file).open() as f:
        for row in csv.DictReader(f):
            for field in row.keys() - {"task","profile","policy","allocations"}:
                row[field] = int(row[field]) if row[field] else None
            yield row


def check_rows(rows, policies, cap, replay):
    problems = {(k,i): (data,truth(k,data)) for k,i,data in tasks()}
    found = set()
    for row in rows:
        key = row["task"],row["case"]
        policy = row["policy"]
        trial = (*key,row["profile"],policy,row["repeat"])
        assert trial not in found and policy in policies and row["cap"] == cap
        assert row["repeat"] in range(3) and row["profile"] in ("unique","skew","balanced")
        found.add(trial)
        data, answers = problems[key]
        assert len(answers) == row["solutions"]
        if row["witness"] is not None:
            assert row["witness"] in answers and verify(key[0],data,row["witness"])
        else:
            assert row["steps"] == cap
        allocation = list(map(int,row['allocations'].split('/')))
        assert len(allocation) == 4 and min(allocation) >= 0
        assert sum(allocation)+row["proof"] == row["steps"] <= cap
        if replay and row["repeat"] == 0:
            programs = menu(row["profile"])
            if policy == "canonical":
                reps = {p.mask:p for p,_ in allocate(programs,"pool")[0]}
                programs = tuple(reps[p.mask] for p in programs)
                policy = "logical"
            actual = search(key[0], data, programs, policy, cap)
            for field,value in actual.items():
                if not field.endswith("_ns"):
                    assert value == row[field], (trial, field, value, row[field])
        assert row["verify_ns"]+row["plan_ns"] <= row["wall_ns"]
    assert len(found) == len(problems)*3*len(policies)*3
    return summarize(rows)


def main():
    if not __debug__:
        raise RuntimeError("checks require assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true", help="rerun every distinct trial")
    args = parser.parse_args()
    for profile in ("unique","balanced","skew"):
        programs = menu(profile)
        assert len(set(programs)) == len(programs)
        for mode in ("pool","first","equal"):
            plan, cost = allocate(programs, mode)
            assert cost == len(programs)
            assert len(plan) == len({p.mask for p in programs})
            assert all(p in programs for p,_ in plan)
            for p,w in plan:
                if mode != 'first':
                    assert p.padding == 0
                assert w == (1 if mode=='equal' else sum(q.mask == p.mask for q in programs))
    for cap in (8192,32768):
        rows = list(records(f"trials-{cap}.csv"))
        result = check_rows(rows, POLICIES, cap, args.replay)
        assert read(f"summary-{cap}.json")['summary'] == result
        extra = [r for r in records("controls.csv") if r['cap']==cap]
        follow = check_rows(extra, ("logical","canonical","pool","equal"),cap, args.replay)
        for group in result:
            for policy in ("logical","pool","equal"):
                for k in ("solved","feasible","steps","checks"):
                    assert result[group][policy][k] == follow[group][policy][k]
        print(cap,len(rows)+len(extra),"trials verified")
    assert mass() == read("residual.json")
    assert frontier() == read("frontier.json")
    assert transport() == read("transport.json")
    assert [skew(n,g) for n in (4,8,12,16,24,32) for g in (1,n//2,n)] == read("skew.json")
    assert [deeper(h,t) for h in range(2,7) for t in (6,8,10,12)] == read("deeper.json")
    print("Finite certificates and timing constructions reproduced")


if __name__ == "__main__":
    main()
