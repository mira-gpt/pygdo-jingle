"""Install conflict-free keypad shortcuts for the current Xfwm session."""

import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

from gdo.jingle.Hotkeys import SLOTS


CHANNEL = 'xfce4-keyboard-shortcuts'
KEYS = dict(zip(SLOTS, (
    *(f'KP_{digit}' for digit in range(10)), 'KP_Divide', 'KP_Multiply',
    'KP_Add', 'KP_Subtract', 'KP_Enter', 'KP_Decimal',
), strict=True))


def _query(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=3).stdout


def _is_local_xfwm() -> bool:
    if (os.geteuid() == 0 or not re.fullmatch(r':\d+(?:\.\d+)?', os.getenv('DISPLAY', ''))
            or not os.getenv('DBUS_SESSION_BUS_ADDRESS', '').startswith('unix:')):
        return False
    root = _query('xprop', '-root', '_NET_SUPPORTING_WM_CHECK')
    if match := re.search(r'window id # (0x[0-9a-fA-F]+)', root):
        name = _query('xprop', '-id', match[1], '_NET_WM_NAME')
        return bool(re.search(r'=\s*"Xfwm4"\s*$', name, re.IGNORECASE))
    return False


def _decimal_key() -> str:
    try:
        mapping = _query('xmodmap', '-pke')
    except (OSError, subprocess.SubprocessError):
        return 'KP_Decimal'
    for line in mapping.splitlines():
        keysyms = line.partition('=')[2].split()
        if keysyms[:1] == ['KP_Delete'] and len(keysyms) > 1:
            if keysyms[1] in ('KP_Separator', 'KP_Decimal'):
                return keysyms[1]
    return 'KP_Decimal'


def _is_ours(value: str, script: Path, slot: str) -> bool:
    try:
        command = shlex.split(value)
    except ValueError:
        return False
    return (len(command) == 3 and command[1] == str(script)
            and command[2] in (f'.jingle.toggle {slot}', f'.jingle.toggle {slot.removeprefix("NUM_")}'))


def install_xfce_shortcuts(pygdo_script: str) -> None:
    try:
        if not _is_local_xfwm():
            return
        script = Path(pygdo_script).absolute()
        if not script.is_file():
            return
        query = ('xfconf-query', '-c', CHANNEL)
        properties = dict(line.split(None, 1) for line in _query(*query, '-lv').splitlines()
                          if len(line.split(None, 1)) == 2)
        keys = {**KEYS, 'NUM_COMMA': _decimal_key()}
        for slot, key in keys.items():
            command = shlex.join((sys.executable, str(script), f".jingle.toggle {slot.removeprefix('NUM_')}"))
            property_name = f'/commands/custom/<Primary>{key}'
            conflicting = [value for name, value in properties.items()
                           if name.rsplit('/', 1)[-1] in (f'<Primary>{key}', f'<Control>{key}')]
            if conflicting and any(not _is_ours(value, script, slot) for value in conflicting):
                continue
            if not conflicting:
                _query(*query, '-p', property_name, '-n', '-t', 'string', '-s', command)
            bare = f'/commands/custom/{key}'
            if _is_ours(properties.get(bare, ''), script, slot):
                _query(*query, '-p', bare, '-r')
    except (OSError, subprocess.SubprocessError):
        # Optional desktop setup must not block module installation.
        return
