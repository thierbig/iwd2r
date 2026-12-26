"""0x7D3290 soundPaused.

Is the sound paused?

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundPaused', 0x7D3290, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0)),
    'null': dict(sound=None),
    'deleted': dict(sound=dict(deleted=1)),
    'no-buffer': dict(sound=dict(buffer=False)),
    'playing': dict(sound=dict(statusFlags=2)),
    'paused': dict(sound=dict(statusFlags=8)),
}
