"""0x7D5830 musicSoundSeek.

Seeks in the section that is open, always from its start.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicSoundSeek', 0x7D5830, 'musicSoundSeek', 'u32')
build = mm.build_play(CASE)

SETS = {
    'open': dict(state=dict(currentSectionFile=1), opened='M/SPC1.acm', args=(0x18181818, 40, 2)),
    'nothing-open': dict(args=(0x18181818, 40, 0)),
}
