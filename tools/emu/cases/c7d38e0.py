"""0x7D38E0 fadeSounds.

One tick of every fade.

Fades are entries (sound, change per tick, target, first, current, what to do
at the end: 0 stop or delete, 1 pause, 2 nothing), 25 ticks a second.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('fadeSounds', 0x7D38E0, returns='void')
build = mm.build_sound(CASE)

snd = dict(type=0x26, soundFlags=0x12A, statusFlags=2, volume=0x4000, fileSize=0x1000)
fading = dict(snd, statusFlags=6, callback=1, callbackUserData=0xCB)


def tick(*fades, sound=fading, **more):
    return dict(sound=sound, no_sound_arg=True, fades=list(fades), state=dict(fadeEventHandle=5), listed=True,
                **more)


SETS = {
    'none': tick(),
    'down': tick((True, -100, 0, 0x4000, 0x3000, 1)),
    'up': tick((True, 100, 0x7000, 0, 0x3000, 2)),
    'arrives-up': tick((True, 100, 0x7000, 0, 0x6FF0, 2)),
    'arrives-down-not-silent': tick((True, -100, 0x100, 0x4000, 0x120, 1)),
    'silent-pauses': tick((True, -100, 0, 0x4000, 50, 1)),
    'silent-nothing': tick((True, -100, 0, 0x4000, 50, 2)),
    'silent-stops': tick((True, -100, 0, 0x4000, 50, 0), sound=dict(fading, type=1, soundFlags=0x0A)),
    'no-change-per-tick': tick((True, 0, 0x7000, 0x3000, 0x3000, 2)),
    'no-callback': tick((True, 100, 0x7000, 0, 0x6FF0, 2), sound=dict(snd, statusFlags=6)),
}
