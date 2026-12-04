import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from gdo.audio.PlaybackTasks import PlaybackTasks
from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.jingle.GDT_JingleSlot import GDT_JingleSlot
from gdo.jingle.Hotkeys import Hotkeys, PCMCache, SLOTS, jingle_path
from gdo.jingle.method.bind import bind
from gdo.jingle.method.catalog import catalog
from gdo.jingle.method.ipc_reload import ipc_reload
from gdo.jingle.method.ipc_toggle import ipc_toggle
from gdo.jingle.method.jingles import jingles
from gdo.jingle.method.status import status
from gdo.jingle.method.toggle import toggle
from gdo.jingle.module_jingle import module_jingle


class HotkeyTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.directory = Path(scratch.name)
        self.first = self.sound('NUM_0', 'bird.ogg')
        self.second = self.sound('NUM_6', 'flight.wav')

    def sound(self, slot, name):
        path = self.directory / slot / name
        path.parent.mkdir(exist_ok=True)
        path.touch()
        return path

    def test_slot_uses_only_one_regular_audio_file_in_its_folder(self):
        self.assertEqual(self.first, jingle_path(self.directory, 'NUM_0'))
        with self.assertRaises(ValueError):
            jingle_path(self.directory, 'NUM_13')
        (self.directory / 'bird.ogg').touch()
        self.assertIsNone(jingle_path(self.directory, 'NUM_5'))
        (self.first.parent / 'alias.wav').symlink_to(self.second)
        (self.directory / 'NUM_9').symlink_to(self.first.parent, target_is_directory=True)
        self.assertIsNone(jingle_path(self.directory, 'NUM_9'))
        self.sound('NUM_0', 'notes.txt')
        (self.first.parent / 'not-a-file.wav').mkdir()
        self.assertEqual(self.first, jingle_path(self.directory, 'NUM_0'))
        self.sound('NUM_0', 'second.mp3')
        with self.assertRaisesRegex(ValueError, 'only one audio file'):
            jingle_path(self.directory, 'NUM_0')

    async def test_install_creates_slot_folders_and_keeps_existing_audio(self):
        jingles = self.directory / 'files' / 'jingles'
        expected = {*(f'NUM_{n}' for n in range(10)), 'NUM_DIV', 'NUM_MUL',
                    'NUM_PLUS', 'NUM_MINUS', 'NUM_ENTER', 'NUM_COMMA'}
        module = module_jingle()
        with patch.object(Application, 'files_path', return_value=jingles) as files_path, \
             patch.object(Application, 'is_unit_test', return_value=True):
            await module.gdo_install()
            files_path.assert_called_once_with('jingles/')
            self.assertEqual(expected, {path.name for path in jingles.iterdir()})
            self.assertTrue(all((jingles / name).is_dir() for name in expected))
            bird = jingles / 'NUM_5' / 'bird.ogg'
            bird.write_bytes(b'existing jingle')
            await module.gdo_install()
            self.assertEqual(b'existing jingle', bird.read_bytes())

    def test_owner_status_reports_bindings_without_playing(self):
        self.sound('NUM_6', 'another.ogg')
        labels = {
            'msg_jingle_unassigned': 'unassigned',
            'msg_jingle_ambiguous': 'ambiguous',
        }
        with patch.object(Application, 'get_mode', return_value=Mode.render_cli):
            command = status()
        self.assertEqual('owner', command.gdo_user_permission())
        module = MagicMock()
        command.gdo_module = MagicMock(return_value=module)
        command.reply = MagicMock()
        with patch('gdo.jingle.method.status.Application.files_path', return_value=self.directory), \
                patch('gdo.jingle.method.status.t', side_effect=labels.__getitem__):
            command.gdo_execute()
        expected = {'NUM_0': 'bird.ogg', 'NUM_6': 'ambiguous'}
        command.reply.assert_called_once_with('msg_jingle_slots', (', '.join(
            f'{slot}: {expected.get(slot, "unassigned")}' for slot in SLOTS),))
        module.save_config_val.assert_not_called()
        module.hotkeys.toggle.assert_not_called()

    def test_owner_catalog_paginates_only_unambiguous_slots(self):
        for slot, name in [('NUM_5', 'alpha.wav'), ('NUM_6', 'extra.ogg'), ('NUM_7', 'Bravo.mp3'),
                           ('NUM_8', 'with spaces.wav'), ('NUM_9', 'notes.txt'), ('NUM_DIV', 'Zulu.OGG')]:
            self.sound(slot, name)
        with patch.object(Application, 'get_mode', return_value=Mode.render_cli):
            command = catalog()
        self.assertEqual('owner', command.gdo_user_permission())
        command.param_value = MagicMock(return_value=None)
        command.reply = MagicMock()
        command.err = MagicMock()
        with patch('gdo.jingle.method.catalog.Application.files_path', return_value=self.directory):
            command.gdo_execute()
            command.reply.assert_called_once_with('msg_jingle_catalog_page', (
                1, 1, 'NUM_0: bird.ogg, NUM_5: alpha.wav, NUM_7: Bravo.mp3, '
                'NUM_8: with spaces.wav, NUM_DIV: Zulu.OGG',
            ))
            self.sound('NUM_MUL', 'delta.ogg')
            command.param_value.return_value = 2
            command.gdo_execute()
            command.reply.assert_called_with('msg_jingle_catalog_page', (2, 2, 'NUM_MUL: delta.ogg'))
            command.param_value.return_value = 3
            command.gdo_execute()
            command.err.assert_called_once_with('err_jingle_catalog_page', (2,))

    def test_catalog_empty_and_unreadable_directory(self):
        with patch.object(Application, 'get_mode', return_value=Mode.render_cli):
            command = catalog()
        command.param_value = MagicMock(return_value=None)
        command.reply = MagicMock()
        command.err = MagicMock()
        with patch('gdo.jingle.method.catalog.Application.files_path', return_value=self.directory / 'missing'):
            command.gdo_execute()
        command.reply.assert_called_once_with('msg_jingle_catalog_empty')
        with patch('gdo.jingle.method.catalog.jingle_files', side_effect=PermissionError):
            command.gdo_execute()
        command.err.assert_called_once_with('err_jingle_catalog')

    def test_owner_binding_help_and_commit_deferred_toggle(self):
        with patch.object(Application, 'get_mode', return_value=Mode.render_cli):
            binding, command = bind(), toggle()
        self.assertEqual('owner', binding.gdo_user_permission())
        self.assertEqual('owner', command.gdo_user_permission())
        module = MagicMock()
        for method in (binding, command):
            method.gdo_module = MagicMock(return_value=module)
            method.param_value = MagicMock(return_value='NUM_5')
            method.reply = MagicMock()
        binding.gdo_execute()
        binding.reply.assert_called_once_with('msg_jingle_folder_binding', ('NUM_5',))
        module.save_config_val.assert_not_called()
        with patch('gdo.jingle.method.toggle.Application.db') as db, \
                patch('gdo.jingle.method.toggle.Application.defer_after_commit') as defer, \
                patch('gdo.jingle.method.toggle.IPC.send_to_dog') as send:
            db.return_value.is_in_transaction.return_value = True
            command.gdo_execute()
            defer.assert_called_once_with(send, 'jingle.ipc_toggle', ['5'])
            send.assert_not_called()

    async def test_switch_and_toggle_stop_only_the_active_jingle(self):
        hotkeys = Hotkeys()
        hotkeys._pcm = None
        playing = asyncio.Event()
        started = []
        stopped = []

        async def fake_play(path, pcm):
            self.assertIsNone(pcm)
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
                with self.assertRaises(ValueError):
                    await hotkeys.toggle('NUM_12', self.directory)
                await hotkeys.toggle('NUM_0', self.directory)
                await playing.wait()
                playing.clear()
                await hotkeys.toggle('NUM_5', self.directory)
                self.assertEqual([], stopped)
                await hotkeys.toggle('NUM_6', self.directory)
                await playing.wait()
                await hotkeys.toggle('NUM_6', self.directory)
                self.assertEqual([self.first, self.second], started)
                self.assertEqual(started, stopped)
                self.assertFalse(speech.done())
        finally:
            speech.cancel()
            await asyncio.gather(speech, return_exceptions=True)

    async def test_warmed_jingle_plays_pcm_without_redecoding(self):
        hotkeys = Hotkeys()
        hotkeys._pcm = PCMCache()
        with patch('gdo.jingle.Hotkeys.decode_jingle', new_callable=AsyncMock) as decode, \
             patch('gdo.jingle.Hotkeys.jingle_pcm_command', return_value=['paplay']) as command, \
             patch('gdo.jingle.Hotkeys.play_jingle', new_callable=AsyncMock) as play:
            decode.return_value = b'\x00' * 8
            hotkeys.warm(self.directory)
            await hotkeys._pcm._worker
            await hotkeys.toggle('NUM_0', self.directory)
            await hotkeys._active[1]
            command.assert_called_once_with()
            play.assert_awaited_once_with(['paplay'], decode.return_value)
            self.assertEqual(1, sum(call.args == (self.first,) for call in decode.await_args_list))

    async def test_pcm_cache_refreshes_changed_files_and_forgets_deleted_slots(self):
        cache = PCMCache()
        with patch('gdo.jingle.Hotkeys.decode_jingle', new_callable=AsyncMock) as decode:
            decode.side_effect = [b'old', b'new']
            self.assertIsNone(cache.get('NUM_0', self.first))
            self.assertIsNone(cache.get('NUM_0', self.first))
            await cache._worker
            self.assertEqual(b'old', cache.get('NUM_0', self.first))
            self.first.write_bytes(b'changed source')
            self.assertIsNone(cache.get('NUM_0', self.first))
            await cache._worker
            self.assertEqual(b'new', cache.get('NUM_0', self.first))
            self.assertIsNone(cache.get('NUM_0', None))
            self.assertNotIn('NUM_0', cache._clips)
            self.assertEqual(2, decode.await_count)

    async def test_unavailable_pcm_is_not_decoded_repeatedly(self):
        cache = PCMCache()
        with patch('gdo.jingle.Hotkeys.decode_jingle', new_callable=AsyncMock, return_value=None) as decode:
            self.assertIsNone(cache.get('NUM_0', self.first))
            await cache._worker
            self.assertIsNone(cache.get('NUM_0', self.first))
            decode.assert_awaited_once_with(self.first)

    async def test_desktop_shortcut_payload_reaches_dog_for_each_slot(self):
        with patch.object(Application, 'get_mode', return_value=Mode.render_cli):
            shortcut, handler = toggle(), ipc_toggle()
        module = MagicMock()
        module.hotkeys.toggle = AsyncMock()
        for slot in SLOTS:
            shortcut.gdo_module = MagicMock(return_value=module)
            shortcut.param_value = MagicMock(return_value=slot)
            shortcut.reply = MagicMock()
            with patch.object(Application, 'db') as db, \
                    patch('gdo.jingle.method.toggle.IPC.send_to_dog') as send:
                db.return_value.is_in_transaction.return_value = False
                shortcut.gdo_execute()
                send.assert_called_once_with('jingle.ipc_toggle', [slot.removeprefix('NUM_')])
                _, (sent_slot,) = send.call_args.args
            handler.gdo_module = MagicMock(return_value=module)
            handler.param_value = MagicMock(return_value=GDT_JingleSlot().val(sent_slot).get_value())
            handler.empty = MagicMock()
            with patch.object(Application, 'IS_DOG', True), \
                    patch.object(Application, 'files_path', return_value=self.directory):
                await handler.gdo_execute()
            module.hotkeys.toggle.assert_awaited_with(slot, self.directory)

    def test_keypad_parameters_resolve_exact_names_and_short_aliases(self):
        field = GDT_JingleSlot()
        for slot in SLOTS:
            self.assertEqual(slot, field.val(slot.removeprefix('NUM_')).get_value())
            self.assertEqual(slot, field.val(slot.lower()).get_value())
        for invalid in ('../../NUM_9', 'F9', 'NUM_10', 'NUM_', '9xyz'):
            self.assertIsNone(field.val(invalid).get_value())

    def test_jingles_lists_assignments_and_queues_a_reload(self):
        self.sound('NUM_DIV', 'foo.bar.ogg')
        with patch.object(Application, 'get_mode', return_value=Mode.render_cli):
            method = jingles()
        method.reply = MagicMock()
        self.assertEqual('owner', method.gdo_user_permission())
        with patch.object(Application, 'files_path', return_value=self.directory), \
             patch.object(Application, 'db') as db, \
             patch.object(Application, 'defer_after_commit') as defer:
            db.return_value.is_in_transaction.return_value = True
            method.gdo_execute()
        method.reply.assert_called_once_with('msg_jingle_reload', (
            'N_0) bird.ogg | N_6) flight.wav | N_DIV) foo.bar.ogg',
        ))
        from gdo.base.IPC import IPC
        defer.assert_called_once_with(IPC.send_to_dog, 'jingle.ipc_reload', [])

    async def test_dog_reload_clears_and_warms_without_triggering_playback(self):
        with patch.object(Application, 'get_mode', return_value=Mode.render_cli):
            handler = ipc_reload()
        module = MagicMock()
        module.hotkeys.clear_cache = AsyncMock()
        handler.gdo_module = MagicMock(return_value=module)
        handler.empty = MagicMock()
        with patch.object(Application, 'IS_DOG', True), \
             patch.object(Application, 'files_path', return_value=self.directory):
            await handler.gdo_execute()
        module.hotkeys.clear_cache.assert_awaited_once_with()
        module.hotkeys.warm.assert_called_once_with(self.directory)
        module.hotkeys.toggle.assert_not_called()

    async def test_clear_cache_event_cancels_warmup_without_stopping_jingle(self):
        from gdo.base.Events import Events

        module = module_jingle()
        module.hotkeys = Hotkeys()
        module.hotkeys._pcm = PCMCache()
        active = asyncio.create_task(asyncio.sleep(60))
        self.addAsyncCleanup(self._cancel, active)
        module.hotkeys._active = ('NUM_0', active)
        started = asyncio.Event()

        async def decode(_path):
            started.set()
            await asyncio.Future()

        events = Events()
        with patch.object(Application, 'EVENTS', events, create=True), \
             patch.object(Application, 'EVENT_COUNT', 0, create=True), \
             patch('gdo.jingle.Hotkeys.decode_jingle', decode):
            module.gdo_subscribe_events()
            module.hotkeys.warm(self.directory)
            await started.wait()
            worker = module.hotkeys._pcm._worker
            await events.publish('clear_cache')
        self.assertTrue(worker.cancelled())
        self.assertFalse(module.hotkeys._pcm._clips)
        self.assertFalse(module.hotkeys._pcm._pending)
        self.assertFalse(active.done())

    @staticmethod
    async def _cancel(task):
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
