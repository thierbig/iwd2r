"""0x7D3D90 soundMgrDelete.

Frees a sound and all it holds.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundMgrDelete', 0x7D3D90, returns='void')
build = mm.build_sound(CASE)

snd = dict(type=0x26, soundFlags=0x12A, statusFlags=2, volume=0x4000, fileSize=0x1000)
fading = dict(snd, statusFlags=6, callback=1, callbackUserData=0xCB)


SETS = {
    'playing': dict(sound=fading, listed=True, fades=[(True, 1, 2, 3, 4, 1)]),
    'not-playing': dict(sound=dict(snd, statusFlags=0, callback=1), listed=True),
    'no-buffer': dict(sound=dict(snd, buffer=False), listed=True),
    'no-data-no-list': dict(sound=dict(snd, has_data=False, sectionsizes=0), listed=True),
    'told': dict(sound=dict(snd, deleteCallback=1, deleteUserData=8), listed=True),
    'driver-gone': dict(sound=snd, listed=True, state=dict(driverInit=0)),
}
