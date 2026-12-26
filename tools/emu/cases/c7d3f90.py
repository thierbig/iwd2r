"""0x7D3F90 internalSoundFade.

Fades are entries (sound, change per tick, target, first, current, what to do
at the end: 0 stop or delete, 1 pause, 2 nothing), 25 ticks a second.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('internalSoundFade', 0x7D3F90, returns='u32')
build = mm.build_sound(CASE)

snd = dict(type=0x26, soundFlags=0x12A, statusFlags=2, volume=0x4000, fileSize=0x1000)
fading = dict(snd, statusFlags=6, callback=1, callbackUserData=0xCB)


def fade(millis, end, pause, sound=snd, **more):
    return dict(sound=sound, args=(millis, end, pause), **more)


SETS = {
    'not-ready': fade(1500, 0x7000, 2, state=dict(deviceInit=0)),
    'null': fade(1500, 0x7000, 2, sound=None),
    'no-memory-needed': fade(1500, 0x7000, 2, free_fade=True),
    'first': fade(1500, 0x7000, 2),
    'up-from-silence': fade(1500, 0x7000, 2, sound=dict(snd, volume=0)),
    'second-of-two': fade(1500, 0x7000, 2, fades=[(False, 5, 0, 9, 9, 1)]),
    'already-fading': fade(1500, 0x7000, 2, sound=dict(snd, statusFlags=6),
                           fades=[(False, 5, 0, 9, 9, 1), (True, 7, 1, 2, 3, 0)]),
    'timer-runs': fade(1500, 0x7000, 2, state=dict(fadeEventHandle=5)),
    'not-started': fade(1500, 0x7000, 2, sound=dict(type=1, soundFlags=0x0A, volume=0x4000)),
    'driver-gone': fade(1500, 0x7000, 2, state=dict(driverInit=0)),
    'no-buffer': fade(1500, 0x7000, 2, sound=dict(snd, buffer=False)),
}
