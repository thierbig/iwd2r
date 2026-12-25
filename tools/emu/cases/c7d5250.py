"""0x7D5250 musicSoundClose.

Close, write and tell of the music stream: 0.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicSoundClose', 0x7D5250, 'musicSoundClose', 'u32')
build = mm.build_play(CASE)

SETS = {'close': dict(args=(0x18181818,), state=dict(currentSectionFile=1), opened='M/SPC1.acm')}
