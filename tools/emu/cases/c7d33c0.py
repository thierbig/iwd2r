"""0x7D33C0 soundVolume.

Volume of one sound, scaled by the master volume.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundVolume', 0x7D33C0, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0), args=(0x4000,)),
    'null': dict(sound=None, args=(0x4000,)),
    'deleted': dict(sound=dict(deleted=1), args=(0x4000,)),
    'no-buffer': dict(sound=dict(buffer=False), args=(0x4000,)),
    'full': dict(sound=dict(soundFlags=0x0A), args=(0x7FFF,)),
    'half': dict(sound=dict(soundFlags=0x0A), args=(0x4000,)),
    'zero': dict(sound=dict(soundFlags=0x0A), args=(0,)),
    'master-half': dict(sound=dict(soundFlags=0x0A), args=(0x4000,), state=dict(masterVol=0x4000)),
    'too-high': dict(sound=dict(soundFlags=0x0A), args=(0x9000,)),
    'negative': dict(sound=dict(soundFlags=0x0A), args=(-1,)),
    'no-volume-control': dict(sound=dict(soundFlags=0x08), args=(0x4000,)),
    'directsound-fails': dict(sound=dict(soundFlags=0x0A), args=(0x4000,), ds={'SetVolume': [0x88780032]}),
}
