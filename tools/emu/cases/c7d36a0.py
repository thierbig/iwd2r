"""0x7D36A0 soundGetDirectSoundBufferPosition.

The play position in the DirectSound buffer.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundGetDirectSoundBufferPosition', 0x7D36A0, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0)),
    'null': dict(sound=None),
    'deleted': dict(sound=dict(deleted=1)),
    'no-buffer': dict(sound=dict(buffer=False)),
    'playing': dict(sound=dict(), pos=0x55),
    'fails': dict(sound=dict(), pos=0x55, ds={'GetCurrentPosition': [0x88780032]}),
}
