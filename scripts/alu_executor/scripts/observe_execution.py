"""Observe an SoC or AMBA controller once using the existing native enclosure."""
import argparse
from pathlib import Path
import sys
from execution_evidence import observe


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--cwd', type=Path, required=True)
    p.add_argument('--budget', type=float, required=True)
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    command = a.command[1:] if a.command[:1] == ['--'] else a.command
    return observe(command, a.cwd, a.output, a.budget)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('OBSERVED_EXECUTION_FAIL ' + repr(exc), flush=True)
        sys.exit(1)
