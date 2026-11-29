#!/usr/bin/env python3
"""Write the About build date, in UTC; honor reproducible-build timestamps."""
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def build_date():
    epoch = os.environ.get('SOURCE_DATE_EPOCH')
    if epoch is None:
        return datetime.now(timezone.utc).strftime('%Y-%m-%d')
    if not epoch.isascii() or not epoch.isdigit():
        raise ValueError('SOURCE_DATE_EPOCH must be a nonnegative integer')
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime('%Y-%m-%d')


def write_header(path):
    path = Path(path)
    content = '#define Z7_BUILD_DATE "' + build_date() + '"\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != content:
        path.write_text(content)


if __name__ == '__main__':
    write_header(sys.argv[1])
