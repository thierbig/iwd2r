"""0x7D5C40 musicSetVolume.

Keeps 16 bits and passes them on to the song that plays.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicSetVolume', 0x7D5C40, 'musicSetVolume', 'u32')
build = mm.build_play(CASE)

SETS = {
    'playing': dict(sound=True, args=(0x1234,)),
    'silent': dict(args=(0x7FFF,)),
    'zero': dict(sound=True, args=(0,)),
    'over-16-bits': dict(sound=True, args=(0x12345,)),
}
