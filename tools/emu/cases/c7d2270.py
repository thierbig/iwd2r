"""0x7D2270 soundRewind.

Back to the start.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundRewind', 0x7D2270, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0)),
    'null': dict(sound=None),
    'deleted': dict(sound=dict(deleted=1)),
    'no-buffer': dict(sound=dict(buffer=False)),
    'memory': dict(sound=dict(type=1, statusFlags=1)),
    'stream': dict(sound=dict(type=0x26, soundFlags=0x12A, statusFlags=1, numBytesRead=70, field_74=2), filesize=0x7FFFFFFF, reads=[(0x100,)]),
    'playing-stream': dict(sound=dict(type=0x26, soundFlags=0x12A, statusFlags=2), filesize=0x7FFFFFFF, reads=[(0x100,)]),
}
