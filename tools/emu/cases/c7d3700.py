"""0x7D3700 soundSetPosition.

Moves the play position.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundSetPosition', 0x7D3700, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0), args=(0x30,)),
    'null': dict(sound=None, args=(0x30,)),
    'deleted': dict(sound=dict(deleted=1), args=(0x30,)),
    'no-buffer': dict(sound=dict(buffer=False), args=(0x30,)),
    'memory': dict(sound=dict(type=1), args=(0x30,)),
    'stream': dict(sound=dict(type=2, soundFlags=0x12A, fileSize=0x1000), args=(0x95,), reads=[(0x40,)] * 8),
    'stream-start': dict(sound=dict(type=2, soundFlags=0x12A, fileSize=0x1000), args=(0,), reads=[(0x40,)] * 8),
}
