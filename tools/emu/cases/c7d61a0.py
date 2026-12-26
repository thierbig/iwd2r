"""0x7D61A0 musicFadeIn.

From silence up to the music volume.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicFadeIn', 0x7D61A0, 'musicFadeIn', 'void', more=mm.callees('soundFadeContinue'))
build = mm.build_play(CASE, more=('soundFadeContinue',))

SETS = {'playing': dict(sound=True, args=(5000,)), 'silent': dict(args=(5000,))}
