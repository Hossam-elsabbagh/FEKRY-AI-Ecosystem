"""Verify local source artifacts against recorded digests and publisher hashes."""

import argparse
from itertools import chain

from scripts.acquisition import safe_path, sha256
from scripts.common import ROOT, read, write
from scripts.mission_sources import REPORTS


def verify(dataset=None):
    expected = {}
    for profile in ('pilot', 'standard', 'full'):
        results = read(REPORTS / f'download_{profile}.json', {})
        for key, result in results.items():
            if dataset and key != dataset:
                continue
            for row in result.get('files', []):
                expected[row['path']] = row.get('publisher_sha256') or row['sha256']
            if 'index' in result:
                index = read(safe_path(ROOT, result['index']))
                for row in chain.from_iterable(index.values()):
                    expected[row['wav']] = row['wav_sha256']
                    expected[row['json']] = row['json_sha256']
    failures = []
    for relative, digest in sorted(expected.items()):
        path = safe_path(ROOT, relative)
        if not path.is_file() or sha256(path) != digest:
            failures.append(relative)
    result = {'dataset': dataset, 'files_checked': len(expected), 'failures': failures}
    write(REPORTS / 'integrity_metrics.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset')
    result = verify(parser.parse_args().dataset)
    print(result)
    raise SystemExit(bool(result['failures']) or not result['files_checked'])
