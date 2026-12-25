"""0x7D2B50 refreshSoundBuffers.

Refills the part of the DirectSound ring that has been played.

Differences found here: a read of -1 counts as too large (0x7D2E57 is
unsigned), a stop position further on still reads a whole block (0x7D2D96), and
after a lost buffer the second lock takes the default block size (0x7D2CAC).

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('refreshSoundBuffers', 0x7D2B50, returns='void')
CASE['extra'].update(errors_orig=0xA0E1C0,
                     errors_ours=('map', '?dword_A0E1C0@?1??refreshSoundBuffers@@YAXPAUtag_sound@@@Z@4HA'))
CASE['image'].append({'name': 'errors', 'orig': 0xA0E1C0, 'size': 4,
                      'ours': CASE['extra']['errors_ours']})
build = mm.build_sound(CASE)

LOOP, F80, F100, F200 = 0x20, 0x80, 0x100, 0x200


def snd(**fields):
    return dict(dict(type=0x26, soundFlags=0x0A | LOOP | F100, fileSize=0x7FFFFFFF, callback=1,
                     callbackUserData=0xCB), **fields)


def played(blocks, sound=None, **more):
    return dict(sound=sound or snd(), pos=0x40 * blocks + 4, **more)


FULL = [(0x40,)] * 8

SETS = {
    'null': dict(sound=None),
    'no-buffer': dict(sound=snd(buffer=False)),
    'finished-flag': dict(sound=snd(soundFlags=0x0A | F80)),
    'deleted': dict(sound=snd(deleted=1)),
    'position-fails': played(1, ds={'GetCurrentPosition': [0x88780032]}),
    'nothing-played': played(0),
    'one-block': played(1, reads=FULL),
    'three-blocks': played(3, reads=FULL),
    'behind-the-end-of-the-ring': played(1, sound=snd(field_74=3, lastPosition=0xC8, numBytesRead=50), reads=FULL),
    'too-few-blocks': played(1, sound=snd(field_5C=2), reads=FULL),
    'read-limit': played(3, sound=snd(readLimit=0x70), reads=FULL),
    'lock-fails': played(1, ds={'Lock': [0x88780032]}),
    'buffer-lost': played(2, ds={'Lock': [0x88780096]}, reads=FULL),
    'buffer-lost-other-default': played(2, ds={'Lock': [0x88780096]}, reads=FULL, state=dict(dataSize=0x20)),
    'buffer-lost-twice': played(2, ds={'Lock': [0x88780096, 0x88780096]}),
    'lock-gives-less': played(3, reads=FULL, grant=0x80),
    'lock-gives-too-little': played(3, sound=snd(field_5C=2), reads=FULL, grant=0x40),
    'short-read': played(1, reads=[(0x21,)]),
    'section-changes': played(3, reads=[(0x40,), (0x40, None, 0x10, 6), (0x40, None, 0, 6)]),
    'section-changes-on-the-join': played(2, reads=[(0x40, None, 0, 7), (0x40, None, 0, 7)]),
    'past-the-end': played(1, reads=[(0x40, 0x41)]),
    'past-the-end-too-often': played(3, errors=4, reads=[(0x40, 0x41)] * 3),
    'read-error': played(1, reads=[(0, -1)]),
    'silence': played(2, sound=snd(soundFlags=0x2A | F200)),
    'whole-file-played': played(1, sound=snd(type=2, fileSize=0x20), reads=FULL),
    'song-played-out': played(1, sound=snd(soundFlags=0x2A | F100 | F200)),
    'stop-position-inside': played(1, sound=snd(field_58=0x30), tell=0x10, reads=FULL),
    'stop-position-further': played(1, sound=snd(field_58=0x100), tell=0x10, reads=FULL),
    'loops-for-ever': played(1, sound=snd(soundFlags=0x2A, loops=-1, field_54=0x12),
                             reads=[(0x21,), (0x9,), (0x40,)]),
    'loops-twice': played(1, sound=snd(soundFlags=0x2A, loops=2, field_54=0x12), reads=[(0x21,), (0x40,)]),
    'last-loop': played(1, sound=snd(soundFlags=0x2A, loops=0), reads=[(0x21,), (0x1F,)]),
    'last-loop-next-section': played(1, sound=snd(soundFlags=0x2A, loops=0), reads=[(0x21,), (0x1F, None, 8, 6)]),
}
