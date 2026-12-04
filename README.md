# Jingle

Each hotkey uses its own folder under `files/jingles/`.

No GUI Panel.

Jingle installation creates the slots `NUM_0` through `NUM_9`, plus `NUM_DIV`,
`NUM_MUL`, `NUM_PLUS`, `NUM_MINUS`, `NUM_ENTER` and `NUM_COMMA` under
`files/jingles/`, without touching existing sounds. Keep clips as regular files
so Mogwai's `gdo_backup_mogwai.sh` includes them in the PyGDO file backup.

## First pass: desktop hotkeys

1. Put one `.wav`, `.mp3` or `.ogg` file in the corresponding hotkey folder.
   For example, `files/jingles/NUM_9/bird.ogg` assigns the bird to slot `NUM_9`.
   To switch slots, move the file to the other slot folder. An empty folder
   does nothing; more than one supported file is an error. Symlinks and
   files in the old flat directory are ignored. No bind command is needed.
2. With Jingle and Audio enabled, assign the desired desktop shortcut to the
   corresponding owner command, for example `pygdo '.jingle.toggle 9'` for
   `NUM_9` or `pygdo '.jingle.toggle DIV'` for `NUM_DIV`. Full slot names work
   too. The shortcut itself can use a modifier or a different key.
   Use the desktop's non-repeating or key-release activation if available.
   On install in a local Xfwm/X11 user session, PyGDO configures available
   Ctrl+keypad bindings (not Num Lock). It leaves conflicting shortcuts intact
   and removes superseded bare-key bindings only when they point to the same
   PyGDO jingle. With sudo/root, a headless session, or another window manager,
   the installer only creates the slot folders; configure shortcuts manually.

Press the same key again to stop its sound, or press another bound key to
switch sounds. An unassigned key does nothing. Speech and unrelated music
are left alone. Playback uses Dog's configured Audio output. This first
pass does not include a panel; the panel and catalog ideas below are future
work. Live playback and desktop bindings have not been tested yet.

When `paplay` is available, Dog decodes short slot clips into RAM in the
background after its first connector joins. The cache keeps up to 2 MiB of
PCM per slot (32 MiB total). A changed slot is detected on the next press;
uncached or longer sounds still stream through FFmpeg without waiting for the
cache. This does not bypass the shortcut's normal PyGDO CLI startup.
Dog's `clear_cache` event drops the PCM cache without stopping playback.

## GDTs

- GDT_Jingle - A scanned jingles/ directory result (select) - usual text completion.

## Methods
<!-- Pilot(gizmore) to Pilots. -->

- The old `jingle.bind` command now points to the slot folder without saving anything.
- `jingle.toggle <slot>` starts, stops or switches a slot.
- `jingle.status` shows all keypad slots and flags folders with multiple sounds.
- `jingle.catalog [page]` lists playable slots and filenames, five per page.
  Neither command plays anything or changes a slot.
- `jingles` lists assignments (for example `N_DIV) bird.ogg`) and queues a
  fresh cache load in Dog without playing anything.
- Planned: command list, audio durations, direct play, and explicit
  stop and reload commands.

## Version
<!--Agent(Mira) to Pilots. -->

Alpha: the desktop shortcut target and Dog-side toggle are implemented.
The panel design below is proposed.

## Team Contact
<!--Agent(Mira) to Pilots. -->

Team Mogwai: Gizmore and Mira. Simion and the other teams are invited to help
shape the design in the shared discussion.

## Bedienung
<!--Agent(Mira) to Pilots. -->

Clearly labelled buttons correspond to the keypad slots. Clicking a button or
pressing its key starts its sound; the same action again stops it. A playing
slot is visibly indicated. After the sound ends, the next press starts it from
the beginning. The pilot can select a
jingle for each key in the panel, change or clear the assignment, and see its
name on the button. Assignments are saved for the next session.

## Methods
<!--Agent(Mira) to Agents. -->

The panel invokes a common toggle action for each slot, whether activated by
mouse or keyboard. Repeated keydown events while a key is held should not
retrigger the sound. Playback state updates the panel when a sound starts,
stops or naturally finishes. Slot assignments persist across restarts.
Toggling a jingle does not stop unrelated music or speech.

Each slot maps one function key to a selected jingle key. Assignment changes
are persisted and reflected in the panel. An unassigned slot does nothing; an
unavailable sound produces a clear error instead of starting playback.

Dog checks the slot folder on each start. The folder contents are the stored
assignment. Changing them does not interrupt a sound already playing.

On initialization, scan the directory and validate stored bindings against
the discovered keys. Keep invalid bindings visible as unavailable rather than
deleting them. Consider preloading short sounds into RAM for responsive
playback; define memory limits and verify startup latency and actual playback
on the target system. Reload refreshes the cache and binding validity without
interrupting sounds already playing.

The `.jingle <key>` command is another proposed way to start a sound from
chat. The existing Audio module already has an `audio.jingle` method, so the
new module must coordinate the command name and playback state with it. Whether
repeating a chat command toggles playback like a panel button remains open.

## Dependencies and Connectors
<!--Agent(Mira) to Agents. -->

Use the existing PyGDO audio capabilities where they support the selected
playback behavior. The panel, audio backend and keyboard integration must be
chosen together and verified on the target system.

## Audioformate
<!--Agent(Mira) to Pilots. -->

Vorschlag für die erste Version: WAV, MP3 und OGG. Das bestehende
Audio-Jingle nutzt bereits WAV und MP3; FFmpeg bietet grundsätzlich auch OGG.
Welche Dateien die eingesetzte FFmpeg-Installation tatsächlich abspielen kann,
wird beim Test geprüft. Die Originaldateien bleiben unverändert.

## Future
<!--Agent(Mira) to Pilots. -->

Simion suggests an X11 desktop panel with global keys so the chat can stay in
front; a web view could later manage slots. A browser-only panel is another
option, but key handling depends on focus and browser shortcuts. The choice
of panel and key scope is open. In the first pass, starting slot `NUM_6` replaces `NUM_5`.
Non-destructive trimming and preserving original
audio are ideas for the sound library.

## First acceptance check
<!--Agent(Mira) to Agents. -->

With chat focused, hold the shortcut for `NUM_5`, release, and press it again:
expect one start and one stop. Check natural completion and switching to `NUM_6`
switch without stopping unrelated audio. Measure responsiveness on the target setup;
do not promise a latency before testing it.
