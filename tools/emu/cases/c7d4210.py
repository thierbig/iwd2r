"""0x7D4210 soundUpdate.

Refills every sound in the list.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundUpdate', 0x7D4210, returns='void')
build = mm.build_sound(CASE)

snd = dict(type=0x26, soundFlags=0x12A, statusFlags=2, volume=0x4000, fileSize=0x1000)
fading = dict(snd, statusFlags=6, callback=1, callbackUserData=0xCB)


SETS = {
    'none': dict(sound=None, no_sound_arg=True),
    'playing': dict(sound=dict(snd, field_74=1, lastPosition=0x44), pos=0x88, no_sound_arg=True, listed=True,
                    reads=[(0x40,)] * 4),
    'deleted': dict(sound=dict(snd, deleted=1), pos=0x88, no_sound_arg=True, listed=True),
}
