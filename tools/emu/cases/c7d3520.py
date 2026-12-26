"""0x7D3520 soundSetCallback.

Who is told when the sound ends or loops.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundSetCallback', 0x7D3520, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0), args=('callback', 0x1234)),
    'null': dict(sound=None, args=('callback', 0x1234)),
    'deleted': dict(sound=dict(deleted=1), args=('callback', 0x1234)),
    'no-buffer': dict(sound=dict(buffer=False), args=('callback', 0x1234)),
    'set': dict(sound=dict(), args=('callback', 0x1234)),
}
