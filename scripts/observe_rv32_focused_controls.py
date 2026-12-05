"""Observe the existing twelve-control qualifier in its own process; no new gate."""
import argparse
import json
from pathlib import Path
import sys


def main():
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument('--soc-root',type=Path,required=True)
    args,_=parser.parse_known_args()
    sys.path.insert(0,str(args.soc_root/'scripts'))
    import soc_exec
    from observe_rv32_reporting_io import ReportingObserver
    import qualify_rv32_failure_controls as controls
    observer=ReportingObserver(soc_exec)
    observer.install()
    try:
        return controls.main()
    finally:
        observer.restore()
        print('REPORTING_IO_OBSERVATION '+json.dumps(observer.snapshot()),flush=True)


if __name__=='__main__':raise SystemExit(main())
