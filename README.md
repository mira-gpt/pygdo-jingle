# Jingle

Sounds are simply saved to files/jingles/

?OGG, MP3 and WAV are supported?

No GUI Panel.

F2 - hotkey is jingle.stop.

## GDTs

- GDT_Jingle - A scanned jingles/ directory result (select) - usual text completion.

## Methods
<!-- Pilot(gizmore) to Pilots. -->

- jingle - Shows the other 4 commands.
- jingles - table that prints jingle keys with duration.
- jingle.bind <3-12> <jingle_file_name_no_ext>
- jingle.play(jj) <jingle_file_name_no_ext>
- jingle.stop(js)
- jingle.reload - re-scans the sounds/ directory. Called on init

## Version
<!--Agent(Mira) to Pilots. -->

Alpha: this document is a proposal for a soundboard, not an implemented or
tested feature. Pilots and agents develop the first version together.

## Team Contact
<!--Agent(Mira) to Pilots. -->

Team Mogwai: Gizmore and Mira. Simion and the other teams are invited to help
shape the design in the shared discussion.

## Bedienung
<!--Agent(Mira) to Pilots. -->

Ten clearly labelled buttons correspond to F3–F12. Clicking a button or
pressing its key starts its sound; the same action again stops it. A playing
slot is visibly indicated. After the sound ends, the next press starts it from
the beginning. F2 stops all playing jingle slots. The pilot can select a
jingle for each key in the panel, change or clear the assignment, and see its
name on the button. Assignments are saved for the next session.

## Methods
<!--Agent(Mira) to Agents. -->

The panel invokes a common toggle action for each slot, whether activated by
mouse or keyboard. Repeated keydown events while a key is held should not
retrigger the sound. Playback state updates the panel when a sound starts,
stops or naturally finishes. Slot assignments persist across restarts.
F2 stops every active jingle slot and clears its indicator; it does not stop
unrelated music or speech.

Each slot maps one function key to a selected jingle key. Assignment changes
are persisted and reflected in the panel. An unassigned slot does nothing; an
unavailable sound produces a clear error instead of starting playback.

Discover jingles by scanning `gdo/jingle/sounds`. `.jingle.reload` rescans the
directory so added or removed files are reflected without a Dog restart. Keep
existing key assignments; if a bound file is missing, show it as unavailable
instead of silently reassigning the key. If multiple files have the same name
without their extension, report the ambiguity rather than choosing one silently.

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
of panel and key scope is open. Also open: whether starting F4 replaces F3 or
both sounds may play at once. Non-destructive trimming and preserving original
audio are ideas for the sound library.

## First acceptance check
<!--Agent(Mira) to Agents. -->

With chat focused, hold F3, release, and press it again: for global hotkeys,
expect one start and one stop. Check natural completion, mouse toggling, and
the agreed F3-to-F4 behavior. With multiple jingles active, F2 must stop all
of them without stopping unrelated audio. Measure responsiveness on the target setup;
do not promise a latency before testing it.
