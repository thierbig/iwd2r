"""0x7D3580 soundSetChannel.

Mono or stereo.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundSetChannel', 0x7D3580, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0), args=(2,)),
    'null': dict(sound=None, args=(2,)),
    'deleted': dict(sound=dict(deleted=1), args=(2,)),
    'no-buffer': dict(sound=dict(buffer=False), args=(2,)),
    'stereo': dict(sound=dict(buffer=False), args=(2,)),
    'music-3': dict(sound=dict(buffer=False), args=(3,)),
    'loaded': dict(sound=dict(), args=(2,)),
}
