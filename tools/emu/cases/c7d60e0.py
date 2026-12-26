"""0x7D60E0 musicForceSection.

forceSong (0x7D5D00) under its public name; it runs for real.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicForceSection', 0x7D60E0, 'musicForceSection', 'u32')
build = mm.build_play(CASE)

SETS = {
    'starts': dict(songs=mm.SONGS, args=(1, 1, 5)),
    'switches': dict(songs=mm.SONGS, sound=True, args=(0, 3, 7)),
}
