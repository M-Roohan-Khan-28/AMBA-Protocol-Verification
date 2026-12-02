"""Record one command under the existing locked SoC native enclosure."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--soc', type=Path, required=True)
    p.add_argument('--cwd', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--seconds', type=float, required=True)
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    command = a.command[1:] if a.command[:1] == ['--'] else a.command
    if not command:
        p.error('A command is required')
    a.output.mkdir(exist_ok=False)
    sys.path.insert(0, str(a.soc / 'scripts'))
    from soc_exec import run_owned, save_json
    receipt = run_owned(command, a.cwd, a.output / 'command.log', a.seconds)
    accepted = (receipt.get('status') == 'COMPLETE' and
                receipt.get('process_complete') is True and
                not receipt.get('unresolved_owned') and receipt.get('exit_code') == 0)
    result = {'schema': 'rv32-guarded-command-v1', 'receipt': receipt,
              'wrapper_exit': 0 if accepted else 1,
              'executor_sha256': hashlib.sha256(
                  (a.soc / 'scripts/soc_exec.py').read_bytes()).hexdigest(),
              'wrapper_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    save_json(a.output / 'supervision.json', result)
    print('GUARDED_COMMAND_RESULT ' + json.dumps({
        'status': receipt['status'], 'native_exit': receipt['exit_code'],
        'process_complete': receipt['process_complete'], 'error': receipt['error'],
        'wrapper_exit': result['wrapper_exit']}), flush=True)
    return result['wrapper_exit']


if __name__ == '__main__':
    raise SystemExit(main())
