"""Fetch pinned public benchmark inputs into a user-specified directory."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
from urllib.request import urlopen

from .chex import REV, HASHES
from .report import DATA


def fetch(path, url, expected):
    if path.exists():
        raw = path.read_bytes()
    else:
        with urlopen(url, timeout=45) as response:
            raw = response.read()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'wrong content for {path}')
    if not path.exists():
        with path.open('xb') as output:
            output.write(raw)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset', choices=('kodak', 'chex'))
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    args.folder.mkdir(exist_ok=True, parents=True)
    if args.dataset == 'kodak':
        for row in DATA.read_text().splitlines()[1:]:
            info = json.loads(row)
            name = info['name']
            fetch(args.folder/name, 'https://r0k.us/graphics/kodak/kodak/'+name,
                  info['sha256'])
    else:
        for name, digest in HASHES.items():
            url = f'https://raw.githubusercontent.com/radiant-systems-lab/CHEX/{REV}/data/{name}.bin'
            fetch(args.folder/(name+'.bin'), url, digest)
