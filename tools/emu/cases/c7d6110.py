"""0x7D6110 musicGetSectionPlaying.

What is heard now: the play position looked up in the list of queued sections.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicGetSectionPlaying', 0x7D6110, 'musicGetSectionPlaying', 'u32', more=mm.callees('soundGetDirectSoundBufferPosition', 'sectionsizeGetSection'))
build = mm.build_play(CASE, more=('soundGetDirectSoundBufferPosition', 'sectionsizeGetSection'))

SETS = {
    'silent': dict(),
    'playing': dict(sound=mm.sound_struct(sectionsizes=0x1234), position=0x777),
}
