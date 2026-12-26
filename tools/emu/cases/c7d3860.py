"""0x7D3860 soundRemoveFadingSound.

Ends the fade of a sound.

Fades are entries (sound, change per tick, target, first, current, what to do
at the end: 0 stop or delete, 1 pause, 2 nothing), 25 ticks a second.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundRemoveFadingSound', 0x7D3860, returns='void')
build = mm.build_sound(CASE)

snd = dict(type=0x26, soundFlags=0x12A, statusFlags=2, volume=0x4000, fileSize=0x1000)
fading = dict(snd, statusFlags=6, callback=1, callbackUserData=0xCB)

SETS = {
    'first': dict(sound=fading, fades=[(True, 1, 2, 3, 4, 1), (False, 5, 6, 7, 8, 1)]),
    'last': dict(sound=fading, fades=[(False, 5, 6, 7, 8, 1), (True, 1, 2, 3, 4, 1)]),
    'only': dict(sound=fading, fades=[(True, 1, 2, 3, 4, 1)], free_fade=True),
    'not-fading': dict(sound=snd, fades=[(True, 1, 2, 3, 4, 1)]),
}
