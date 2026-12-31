#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Create an optional portable ConnMan profile on the owner's CE drive."""

import argparse
import fcntl
import getpass
import os
import re
import sys
import tempfile
import warnings
from pathlib import Path

PROFILE = Path('/storage/.cache/connman/homewifi.config')
MARKER = '# Managed by jiefu-wifi\n'


def render(ssid, password):
    raw = ssid.encode('utf-8')
    if not 1 <= len(raw) <= 32 or any(c in ssid for c in '\0\r\n'):
        raise ValueError('SSID must contain 1 to 32 bytes')
    if not re.fullmatch(r'[ -~]{8,63}|[0-9A-Fa-f]{64}', password):
        raise ValueError('Use 8 to 63 printable ASCII characters or a 64-digit hex PSK')
    # ConnMan reads GLib key files. Keep leading/trailing spaces and backslashes.
    escaped = password.replace('\\', r'\\').replace(' ', r'\s')
    return (MARKER + '[service_jiefu]\nType=wifi\n'
            f'SSID={raw.hex()}\nSecurity=psk\nPassphrase={escaped}\n'
            'IPv4=dhcp\nIPv6=off\n')


def update(path, content, replace=False):
    # Serialize local invocations, including two concurrent first-time setups.
    directory = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        write_profile(path, content, replace)
    finally:
        os.close(directory)


def write_profile(path, content, replace):
    if path.is_symlink():
        raise ValueError('Refusing a symlink')
    if content is not None and not replace and path.exists():
        raise FileExistsError('Profile already exists')
    if content is None or replace:
        with path.open(encoding='utf-8') as src:
            if src.readline() != MARKER:
                raise ValueError('Existing profile is user-managed, leaving it unchanged')
    if content is None:
        path.unlink()
        return
    # Only expose the finished 0600 file to ConnMan's .config watcher.
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', encoding='utf-8',
                                     delete=False) as tmp:
        staged = Path(tmp.name)
        try:
            tmp.write(content)
            tmp.flush()
            os.fsync(tmp.fileno())
            # ConnMan loads IN_MOVED_TO immediately, but not IN_CREATE alone.
            os.replace(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--replace', action='store_true', help='replace a profile created here')
    mode.add_argument('--forget', action='store_true', help='remove a profile created here')
    args = parser.parse_args()
    if not sys.stdin.isatty():
        parser.error('Run interactively on CE, for example via ssh -t')
    warnings.simplefilter('error', getpass.GetPassWarning)
    try:
        content = None
        if not args.forget:
            if not args.replace and PROFILE.exists():
                parser.error('homewifi.config already exists, see --help')
            ssid = input('Wi-Fi SSID: ')
            password = getpass.getpass('Wi-Fi password: ')
            content = render(ssid, password)
        update(PROFILE, content, args.replace)
    except (OSError, ValueError, EOFError, getpass.GetPassWarning) as exc:
        parser.error(str(exc))
    print('Portable Wi-Fi profile removed.' if args.forget else 'Portable Wi-Fi profile saved.')


if __name__ == '__main__':
    main()
