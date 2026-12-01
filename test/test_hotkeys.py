import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from gdo.audio.PlaybackTasks import PlaybackTasks
from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.jingle.Hotkeys import Hotkeys, SLOTS, jingle_path
from gdo.jingle.method.bind import bind
from gdo.jingle.method.toggle import toggle


class HotkeyTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.directory = Path(scratch.name)
        self.first = self.directory / 'bird.ogg'
        self.second = self.directory / 'flight.wav'
        self.first.touch()
        self.second.touch()

    def test_only_unique_local_audio_stems_are_accepted(self):
        self.assertEqual(self.first, jingle_path(self.directory, 'bird'))
        with self.assertRaises(ValueError):
            jingle_path(self.directory, '../bird')
        (self.directory / 'alias.wav').symlink_to(self.first)
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            jingle_path(self.directory, 'alias')
        (self.directory / 'bird.mp3').touch()
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            jingle_path(self.directory, 'bird')

    async def test_owner_binding_and_commit_deferred_toggle(self):
        with patch.object(Application, 'get_mode', return_value=Mode.render_cli):
            binding, command = bind(), toggle()
        self.assertEqual('owner', binding.gdo_user_permission())
        self.assertEqual('owner', command.gdo_user_permission())
        module = MagicMock()
        module.save_config_val = AsyncMock()
        module.get_config_val.return_value = 'bird'
        for method in (binding, command):
            method.gdo_module = MagicMock(return_value=module)
            method.param_value = MagicMock(return_value=5)
            method.reply = MagicMock()
        binding.param_val = MagicMock(return_value='bird')
        with patch('gdo.jingle.method.bind.Application.files_path', return_value=self.directory):
            await binding.gdo_execute()
        module.save_config_val.assert_awaited_once_with('jingle_f5', 'bird')
        with patch('gdo.jingle.method.toggle.Application.db') as db, \
                patch('gdo.jingle.method.toggle.Application.defer_after_commit') as defer, \
                patch('gdo.jingle.method.toggle.IPC.send_to_dog') as send:
            db.return_value.is_in_transaction.return_value = True
            command.gdo_execute()
            defer.assert_called_once_with(send, 'jingle.ipc_toggle', ['5', 'bird'])
            send.assert_not_called()

    async def test_switch_and_toggle_stop_only_the_active_jingle(self):
        hotkeys = Hotkeys()
        playing = asyncio.Event()
        started = []
        stopped = []

        async def fake_play(path):
            started.append(path)
            playing.set()
            try:
                await asyncio.Future()
            finally:
                stopped.append(path)

        speech = PlaybackTasks.start(asyncio.sleep(60), speech=True)
        try:
            with patch('gdo.jingle.Hotkeys.jingle_command', side_effect=lambda path: path), \
                    patch('gdo.jingle.Hotkeys.play_jingle', fake_play):
                self.assertEqual(tuple(range(5, 13)), tuple(SLOTS))
                with self.assertRaises(ValueError):
                    await hotkeys.toggle(4, self.directory, 'bird')
                await hotkeys.toggle(5, self.directory, 'bird')
                await playing.wait()
                playing.clear()
                await hotkeys.toggle(6, self.directory, None)
                self.assertEqual([], stopped)
                await hotkeys.toggle(6, self.directory, 'flight')
                await playing.wait()
                await hotkeys.toggle(6, self.directory, 'flight')
                self.assertEqual([self.first, self.second], started)
                self.assertEqual(started, stopped)
                self.assertFalse(speech.done())
        finally:
            speech.cancel()
            await asyncio.gather(speech, return_exceptions=True)
