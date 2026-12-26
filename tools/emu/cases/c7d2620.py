"""0x7D2620 soundDelete.

Takes a sound out of the list and frees it.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundDelete', 0x7D2620, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0)),
    'null': dict(sound=None),
    'deleted': dict(sound=dict(deleted=1)),
    'no-buffer': dict(sound=dict(buffer=False)),
    'loaded': dict(sound=dict(type=0x26, soundFlags=0x12A), listed=True),
    'playing': dict(sound=dict(type=0x26, soundFlags=0x12A, statusFlags=2, callback=1, callbackUserData=7), listed=True),
    'delete-callback': dict(sound=dict(type=0x26, soundFlags=0x12A, deleteCallback=1, deleteUserData=8), listed=True),
}
