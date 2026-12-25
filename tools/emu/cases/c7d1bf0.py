"""0x7D1BF0 soundAllocate.

A new Sound with the default stream, format and buffer flags.

DSBCAPS_CTRLVOLUME follows soundFlags & 2 (always set by then), not the type:
0x7D1D0D reads back what 0x7D1CE8 stored.  The stream functions are compared by
the table they come from.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundAllocate', 0x7D1BF0, returns='ptr')
build = mm.build_sound(CASE)

def alloc(kind, flags, **more):
    return dict(no_sound_arg=True, args=(kind, flags), **more)


SETS = {
    'not-ready': alloc(0x26, 0x0A, state=dict(driverInit=0)),
    'music': alloc(0x26, 0x0A),
    'type0': alloc(0, 0x0A),
    '8bit-no-volume': alloc(1, 0x10),
    'pan-frequency': alloc(1, 0x4C),
    'infinite': alloc(0x12, 0x0A),
    'second-in-the-list': alloc(0x26, 0x0A, sound=dict(), listed=True),
}
