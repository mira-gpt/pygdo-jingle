import asyncio
import shutil

from gdo.audio.PlaybackTasks import PlaybackTasks
from gdo.audio.module_audio import module_audio
from gdo.audio.session import audio_session_command
from gdo.base.process_label import labeled_command
from gdo.base.Logger import Logger


SLOTS = (*[f'NUM_{digit}' for digit in range(10)], 'NUM_DIV', 'NUM_MUL',
         'NUM_PLUS', 'NUM_MINUS', 'NUM_ENTER', 'NUM_COMMA')
SUFFIXES = {'.mp3', '.ogg', '.wav'}
PCM_RATE = 48000
PCM_CHANNELS = 2
MAX_PCM_BYTES = 2 * 1024 * 1024  # Per slot; at most 32 MiB retained.


def jingle_files(directory, slot):
    if slot not in SLOTS:
        raise ValueError('Choose a numeric keypad slot.')
    folder = directory / slot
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


def _playback_command(args, label):
    audio = module_audio.instance()
    target = audio.cfg_output_device()
    if not target:
        raise ValueError('Dog audio output is not configured.')
    return audio_session_command(labeled_command(args(target), label, 'keyboard-jingle-playback'),
                                 audio.get_config_val('audio_output_session_user') or None)


def jingle_command(path):
    return _playback_command(lambda target: [
        'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-re',
        '-i', str(path), '-vn', '-f', 'pulse', '-device', target, 'jingle',
    ], 'dog-jingle-key')


def jingle_pcm_command():
    return _playback_command(lambda target: [
        'paplay', '--raw', '--format=s16le', f'--rate={PCM_RATE}', f'--channels={PCM_CHANNELS}',
        '--latency-msec=35', '--stream-name=Jingle', f'--device={target}',
    ], 'dog-jingle-pcm')


async def _terminate(process):
    if process is not None and process.returncode is None:
        try:
            process.kill()
        except ProcessLookupError:
            pass
        await process.wait()


async def decode_jingle(path):
    process = None
    try:
        async with asyncio.timeout(4):
            command = labeled_command([
                'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-threads', '1',
                '-i', str(path), '-map', '0:a:0', '-vn', '-ac', str(PCM_CHANNELS),
                '-ar', str(PCM_RATE), '-f', 's16le', 'pipe:1',
            ], 'dog-jingle-dec', 'keyboard-jingle-predecode')
            process = await asyncio.create_subprocess_exec(*command, stdout=asyncio.subprocess.PIPE,
                                                           stderr=asyncio.subprocess.DEVNULL)
            try:
                await process.stdout.readexactly(MAX_PCM_BYTES + 1)
                return None  # Long clips keep the streaming path.
            except asyncio.IncompleteReadError as error:
                return error.partial if await process.wait() == 0 and error.partial else None
    except (OSError, TimeoutError):
        return None
    finally:
        if process is not None and process.returncode is None:
            # Drain the bounded pipe after killing the decoder so wait() can complete.
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.communicate()


class PCMCache:
    def __init__(self):
        self._clips = {}
        self._pending = {}
        self._worker = None

    @staticmethod
    def signature(path):
        try:
            stat = path.stat()
        except OSError:
            return None
        return path, stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns

    def get(self, slot, path):
        signature = self.signature(path) if path else None
        if entry := self._clips.get(slot):
            if entry[0] == signature:
                return entry[1]
            del self._clips[slot]
        if signature is None:
            self._pending.pop(slot, None)
        elif self._pending.get(slot) != signature:
            self._pending[slot] = signature
            if self._worker is None or self._worker.done():
                self._worker = asyncio.create_task(self._decode_pending())
        return None

    async def _decode_pending(self):
        while self._pending:
            slot, signature = next(iter(self._pending.items()))
            pcm = await decode_jingle(signature[0])
            if self._pending.get(slot) == signature:
                del self._pending[slot]
                if self.signature(signature[0]) == signature:
                    self._clips[slot] = (signature, pcm)

    async def clear(self):
        self._clips.clear()
        self._pending.clear()
        worker, self._worker = self._worker, None
        if worker is not None and not worker.done():
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)


async def play_jingle(command, pcm=None):
    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            *command, stdin=asyncio.subprocess.PIPE if pcm is not None else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
        if pcm is not None:
            await process.communicate(pcm)
        else:
            await process.wait()
        if process.returncode:
            Logger.warning('Hotkey jingle playback failed; check the file and audio output.')
    except OSError as error:
        Logger.warning(f'Hotkey jingle playback failed: {error}')
    finally:
        await _terminate(process)


class Hotkeys:
    def __init__(self):
        self._active = None
        self._lock = asyncio.Lock()
        self._pcm = PCMCache() if shutil.which('paplay') else None

    def warm(self, directory):
        if self._pcm:
            for slot in SLOTS:
                try:
                    path = jingle_path(directory, slot)
                except (OSError, ValueError):
                    path = None
                self._pcm.get(slot, path)

    async def clear_cache(self):
        if self._pcm:
            await self._pcm.clear()

    async def toggle(self, slot, directory):
        if slot not in SLOTS:
            raise ValueError('Choose a numeric keypad slot.')
        async with self._lock:
            active_slot, task = self._active or (None, None)
            active = task is not None and not task.done()
            if active and active_slot == slot:
                await self._stop(task)
                return
            path = jingle_path(directory, slot)
            pcm = self._pcm.get(slot, path) if self._pcm else None
            if path is None:
                return
            command = jingle_pcm_command() if pcm is not None else jingle_command(path)
            if active:
                await self._stop(task)
            self._active = (slot, PlaybackTasks.start(play_jingle(command, pcm)))

    async def _stop(self, task):
        if not task.cancelling():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        self._active = None
