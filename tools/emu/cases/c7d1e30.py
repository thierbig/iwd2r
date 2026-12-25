"""0x7D1E30 soundLoad.

Opens the data of a sound and fills its buffer.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundLoad', 0x7D1E30, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0), args=('snd',)),
    'null': dict(sound=None, args=('snd',)),
    'deleted': dict(sound=dict(deleted=1), args=('snd',)),
    'stream': dict(sound=dict(type=0x26, soundFlags=0x0A), args=('snd',), filesize=0x7FFFFFFF, reads=[(0x100,)]),
    'missing': dict(sound=dict(type=0x26, soundFlags=0x0A), args=('snd',), open=-1),
}
