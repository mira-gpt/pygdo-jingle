import asyncio
import re

from gdo.audio.PlaybackTasks import PlaybackTasks
from gdo.audio.module_audio import module_audio
from gdo.audio.session import audio_session_command
from gdo.base.Logger import Logger


SLOTS = range(5, 13)
SUFFIXES = {'.mp3', '.ogg', '.wav'}


def jingle_path(directory, key):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', key):
        raise ValueError('Use a filename stem with letters, digits, hyphens or underscores.')
    matches = []
    if directory.is_dir():
        matches = [path for path in directory.iterdir() if path.stem == key
                   and path.suffix.lower() in SUFFIXES and not path.is_symlink() and path.is_file()]
    if len(matches) != 1:
        reason = 'Ambiguous' if matches else 'Unknown'
        raise ValueError(f'{reason} jingle: {key}')
    return matches[0]


def jingle_command(path):
    audio = module_audio.instance()
    target = audio.cfg_output_device()
    if not target:
        raise ValueError('Dog audio output is not configured.')
    return audio_session_command([
        'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-re',
        '-i', str(path), '-vn', '-f', 'pulse', '-device', target, 'jingle',
    ], audio.get_config_val('audio_output_session_user') or None)


async def play_jingle(command):
    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            *command, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
        if await process.wait():
            Logger.warning('Hotkey jingle playback failed; check the file and audio output.')
    except OSError as error:
        Logger.warning(f'Hotkey jingle playback failed: {error}')
    finally:
        if process is not None and process.returncode is None:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
            await process.wait()


class Hotkeys:
    def __init__(self):
        self._active = None
        self._lock = asyncio.Lock()

    async def toggle(self, slot, directory, key):
        if slot not in SLOTS:
            raise ValueError('Choose F5–F12.')
        async with self._lock:
            active_slot, task = self._active or (None, None)
            active = task is not None and not task.done()
            if active and active_slot == slot:
                await self._stop(task)
                return
            if not key:
                return
            command = jingle_command(jingle_path(directory, key))
            if active:
                await self._stop(task)
            self._active = (slot, PlaybackTasks.start(play_jingle(command)))

    async def _stop(self, task):
        if not task.cancelling():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        self._active = None
