import asyncio

from gdo.audio.PlaybackTasks import PlaybackTasks
from gdo.audio.module_audio import module_audio
from gdo.audio.session import audio_session_command
from gdo.base.process_label import labeled_command
from gdo.base.Logger import Logger


SLOTS = range(5, 13)
SUFFIXES = {'.mp3', '.ogg', '.wav'}


def jingle_files(directory, slot):
    if slot not in SLOTS:
        raise ValueError('Choose F5–F12.')
    folder = directory / f'F{slot}'
    if folder.is_symlink():
        return []
    try:
        return [path for path in folder.iterdir()
                if path.suffix.lower() in SUFFIXES and not path.is_symlink() and path.is_file()]
    except FileNotFoundError:
        return []


def jingle_path(directory, slot):
    matches = jingle_files(directory, slot)
    if len(matches) > 1:
        raise ValueError('Keep only one audio file in this slot folder.')
    return matches[0] if matches else None


def jingle_command(path):
    audio = module_audio.instance()
    target = audio.cfg_output_device()
    if not target:
        raise ValueError('Dog audio output is not configured.')
    return audio_session_command(labeled_command([
        'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-re',
        '-i', str(path), '-vn', '-f', 'pulse', '-device', target, 'jingle',
    ], 'dog-jingle-key', 'keyboard-jingle-playback'), audio.get_config_val('audio_output_session_user') or None)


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

    async def toggle(self, slot, directory):
        if slot not in SLOTS:
            raise ValueError('Choose F5–F12.')
        async with self._lock:
            active_slot, task = self._active or (None, None)
            active = task is not None and not task.done()
            if active and active_slot == slot:
                await self._stop(task)
                return
            path = jingle_path(directory, slot)
            if path is None:
                return
            command = jingle_command(path)
            if active:
                await self._stop(task)
            self._active = (slot, PlaybackTasks.start(play_jingle(command)))

    async def _stop(self, task):
        if not task.cancelling():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        self._active = None
