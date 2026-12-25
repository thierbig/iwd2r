"""0x7D61E0 musicGetSecondSectionSize.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicGetSecondSectionSize', 0x7D61E0, 'musicGetSecondSectionSize', 'u32')
build = mm.build_play(CASE)

SETS = {'size': dict(state=dict(gSecondSectionSize=0x1234))}
