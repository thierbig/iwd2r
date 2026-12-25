"""0x7D6100 musicGetSection.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicGetSection', 0x7D6100, 'musicGetSection', 'u32')
build = mm.build_play(CASE)

SETS = {'section': dict(state=dict(currentSection=5)), 'end': dict(state=dict(currentSection=-2))}
