"""0x7D2370 soundPlayFromPosition.

Starts a sound at a position.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundPlayFromPosition', 0x7D2370, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0), args=(0x95,)),
    'null': dict(sound=None, args=(0x95,)),
    'deleted': dict(sound=dict(deleted=1), args=(0x95,)),
    'no-buffer': dict(sound=dict(buffer=False), args=(0x95,)),
    'stream': dict(sound=dict(type=0x26, soundFlags=0x12A, volume=0x4000, fileSize=0x1000), args=(0x95,), filesize=0x7FFFFFFF, reads=[(0x100,)]),
    'stream-start': dict(sound=dict(type=0x26, soundFlags=0x12A, volume=0x4000, fileSize=0x1000), args=(0,), filesize=0x7FFFFFFF, reads=[(0x100,)]),
    'memory': dict(sound=dict(type=1, soundFlags=0x0A, volume=0x4000, fileSize=0x100), args=(0,)),
    'memory-loop': dict(sound=dict(type=1, soundFlags=0x2A, volume=0x4000, fileSize=0x100), args=(0x10,)),
    'already-playing': dict(sound=dict(type=1, soundFlags=0x0A, statusFlags=2), args=(0,)),
    'paused': dict(sound=dict(type=1, soundFlags=0x0A, statusFlags=8), args=(0,)),
    'play-fails': dict(sound=dict(type=1, soundFlags=0x0A, volume=0x4000), args=(0,), ds={'Play': [0x88780032]}),
}
