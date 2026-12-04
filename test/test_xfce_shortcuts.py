import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from gdo.jingle import xfce_shortcuts


class TestXfceShortcuts(unittest.TestCase):
    def test_does_not_touch_headless_or_root(self):
        with patch.dict(os.environ, {'DISPLAY': '', 'DBUS_SESSION_BUS_ADDRESS': 'unix:path=/tmp/bus'}), \
             patch.object(xfce_shortcuts.os, 'geteuid', return_value=1000), \
             patch.object(xfce_shortcuts, '_query') as query:
            xfce_shortcuts.install_xfce_shortcuts('/path/to/pygdo.py')
            query.assert_not_called()
        with patch.dict(os.environ, {'DISPLAY': ':0', 'DBUS_SESSION_BUS_ADDRESS': 'unix:path=/tmp/bus'}), \
             patch.object(xfce_shortcuts.os, 'geteuid', return_value=0), \
             patch.object(xfce_shortcuts, '_query') as query:
            xfce_shortcuts.install_xfce_shortcuts('/path/to/pygdo.py')
            query.assert_not_called()

    def test_respects_conflicts_uses_locale_comma_and_removes_only_own_bare_binding(self):
        with TemporaryDirectory() as temporary:
            script = Path(temporary) / 'pygdo.py'
            script.touch()
            own = f"/bin/python3 {script} '.jingle.toggle 9'"
            properties = '\n'.join((
                '/xfwm4/custom/<Control>KP_1 OtherAction',
                '/commands/custom/KP_5 /bin/other-command',
                f'/commands/custom/KP_9 {own}',
                f'/commands/custom/<Primary>KP_9 {own}',
            ))

            def query(*args):
                if args[:2] == ('xprop', '-root'):
                    return '_NET_SUPPORTING_WM_CHECK(WINDOW): window id # 0x123\n'
                if args[:2] == ('xprop', '-id'):
                    return '_NET_WM_NAME(UTF8_STRING) = "Xfwm4"\n'
                if args[0] == 'xmodmap':
                    return 'keycode 91 = KP_Delete KP_Separator KP_Delete KP_Separator\n'
                return properties if args[-1] == '-lv' else ''

            with patch.dict(os.environ, {'DISPLAY': ':0', 'DBUS_SESSION_BUS_ADDRESS': 'unix:path=/tmp/bus'}), \
                 patch.object(xfce_shortcuts.os, 'geteuid', return_value=1000), \
                 patch.object(xfce_shortcuts, '_query', side_effect=query) as run:
                xfce_shortcuts.install_xfce_shortcuts(str(script))
        written = {call.args[4]: call.args[-1] for call in run.call_args_list if '-s' in call.args}
        removed = [call.args[4] for call in run.call_args_list if '-r' in call.args]
        self.assertEqual(14, len(written))
        self.assertNotIn('/commands/custom/<Primary>KP_1', written)
        self.assertNotIn('/commands/custom/<Primary>KP_9', written)
        self.assertIn('.jingle.toggle COMMA', written['/commands/custom/<Primary>KP_Separator'])
        self.assertEqual(['/commands/custom/KP_9'], removed)
