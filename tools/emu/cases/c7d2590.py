"""0x7D2590 soundStop.

Stops a sound.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundStop', 0x7D2590, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0)),
    'null': dict(sound=None),
    'deleted': dict(sound=dict(deleted=1)),
    'no-buffer': dict(sound=dict(buffer=False)),
    'playing': dict(sound=dict(type=1, soundFlags=0x0A, statusFlags=2)),
    'not-playing': dict(sound=dict(type=1, soundFlags=0x0A)),
    'stop-fails': dict(sound=dict(type=1, soundFlags=0x0A, statusFlags=2), ds={'Stop': [0x88780032]}),
}
