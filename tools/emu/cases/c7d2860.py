"""0x7D2860 soundContinue.

Goes on after a pause.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundContinue', 0x7D2860, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0)),
    'null': dict(sound=None),
    'deleted': dict(sound=dict(deleted=1)),
    'no-buffer': dict(sound=dict(buffer=False)),
    'paused': dict(sound=dict(type=0x26, soundFlags=0x12A, statusFlags=8, pausePos=0x44), reads=[(0x40,)] * 8),
    'not-paused': dict(sound=dict(type=0x26, soundFlags=0x12A, statusFlags=2, fileSize=0x1000), reads=[(0x40,)] * 8),
    'played-out': dict(sound=dict(type=0x24, soundFlags=0x1AA, statusFlags=2, callback=1, fileSize=0x1000), listed=True),
}
