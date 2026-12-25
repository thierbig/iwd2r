"""0x7D3600 soundSetFileIO.

The seven functions a sound reads its data with.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundSetFileIO', 0x7D3600, returns='u32')
build = mm.build_sound(CASE)

SETS = {
    'not-ready': dict(sound=dict(), state=dict(driverInit=0), args=('open', 'close', 'read', 'write', 'seek', 'tell', 'filesize')),
    'null': dict(sound=None, args=('open', 'close', 'read', 'write', 'seek', 'tell', 'filesize')),
    'deleted': dict(sound=dict(deleted=1), args=('open', 'close', 'read', 'write', 'seek', 'tell', 'filesize')),
    'no-buffer': dict(sound=dict(buffer=False), args=('open', 'close', 'read', 'write', 'seek', 'tell', 'filesize')),
    'set': dict(sound=dict(), args=('filesize', 'tell', 'seek', 'write', 'read', 'close', 'open')),
    'some': dict(sound=dict(), args=(0, 0, 'read', 0, 0, 0, 0)),
}
