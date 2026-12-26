"""0x7D4240 soundSetDefaultFileIO.

The functions new sounds read their data with.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundSetDefaultFileIO', 0x7D4240, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'all': dict(sound=None, no_sound_arg=True, args=('filesize', 'tell', 'seek', 'write', 'read', 'close', 'open')),
    'some': dict(sound=None, no_sound_arg=True, args=(0, 'open', 0, 0, 'read', 0, 0)),
}
