#!/usr/bin/env python3
import json
import sys
from pathlib import Path

from workflow_common import effective_scope, project_dir_for


def main() -> None:
    directory = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else project_dir_for(None)
    print(json.dumps(effective_scope(directory), separators=(",", ":")))


if __name__ == "__main__":
    main()
