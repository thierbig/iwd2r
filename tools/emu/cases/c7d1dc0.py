"""0x7D1DC0 soundSetBuffers.

Number and size of the blocks.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundSetBuffers', 0x7D1DC0, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0), args=(8, 0x80)),
    'null': dict(sound=None, args=(8, 0x80)),
    'deleted': dict(sound=dict(deleted=1), args=(8, 0x80)),
    'no-buffer': dict(sound=dict(buffer=False), args=(8, 0x80)),
    'set': dict(sound=dict(buffer=False), args=(8, 0x80)),
    'loaded': dict(sound=dict(), args=(8, 0x80)),
    'own-limit': dict(sound=dict(buffer=False, readLimit=0x30), args=(8, 0x80)),
}
