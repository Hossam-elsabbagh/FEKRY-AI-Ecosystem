"""Inspect the registered publishers through the repeatable metadata stage."""

import argparse

from scripts.mission_sources import run


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset')
    run(parser.parse_args().dataset)
