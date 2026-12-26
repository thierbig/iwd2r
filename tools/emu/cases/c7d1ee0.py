"""0x7D1EE0 preloadBuffers.

Fills the whole DirectSound buffer before a sound starts.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('preloadBuffers', 0x7D1EE0, returns='u32')
build = mm.build_sound(CASE)

def snd(**fields):
    return dict(dict(type=0x26, soundFlags=0x0A, buffer=False, has_data=False), **fields)


SETS = {
    'deleted': dict(sound=snd(deleted=1)),
    'stream': dict(sound=snd(buffer=True), filesize=0x7FFFFFFF, reads=[(0x100,)]),
    'stream-short': dict(sound=snd(buffer=True), filesize=0x7FFFFFFF, reads=[(0x61,)]),
    'stream-two-sections': dict(sound=snd(buffer=True), filesize=0x7FFFFFFF, reads=[(0x100, None, 0x30, 6)]),
    'stream-next-section': dict(sound=snd(buffer=True), filesize=0x7FFFFFFF, reads=[(0x100, None, 0, 6)]),
    'stream-past-the-end': dict(sound=snd(buffer=True), filesize=0x7FFFFFFF, reads=[(0x100, 0x101)]),
    'stream-error': dict(sound=snd(buffer=True), filesize=0x7FFFFFFF, reads=[(0, -1)]),
    'stream-small-file': dict(sound=snd(buffer=True), filesize=0x51, reads=[(0x51,)]),
    'stream-one-block': dict(sound=snd(buffer=True), filesize=0x40, reads=[(0x40,)]),
    'stream-size-unknown': dict(sound=snd(buffer=True), filesize=-1, reads=[(0x100,)]),
    'stream-looping-small': dict(sound=snd(buffer=True, soundFlags=0x2A), filesize=0x51, reads=[(0x51,)]),
    'stream-looping-tiny': dict(sound=snd(buffer=True, soundFlags=0x2A), filesize=0x11, reads=[(0x11,)]),
    'memory': dict(sound=snd(buffer=True, type=1), filesize=0x51, reads=[(0x51,)]),
}
