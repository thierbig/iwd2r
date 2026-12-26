"""0x7D5850 musicSoundFilesize.

The music stream has no end: INT_MAX.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicSoundFilesize', 0x7D5850, 'musicSoundFilesize', 'u32')
build = mm.build_play(CASE)

SETS = {'size': dict(args=(0x18181818,))}
