"""0x7D5240 musicSoundOpen.

The stream handle of the music: a constant.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicSoundOpen', 0x7D5240, 'musicSoundOpen', 'u32')
build = mm.build_play(CASE)

SETS = {'open': dict(args=('empty', 0x8000))}
