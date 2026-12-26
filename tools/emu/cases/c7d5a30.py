"""0x7D5A30 musicStop.

Queues the empty song after the last, which ends the music at the next join.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicStop', 0x7D5A30, 'musicStop', 'u32')
build = mm.build_play(CASE)

SETS = {
    'not-ready': dict(state=dict(musicInited=0)),
    'playing': dict(songs=mm.SONGS, sound=True),
    'silent': dict(songs=mm.SONGS),
    'disabled': dict(songs=mm.SONGS, state=dict(enabled=0)),
    'no-list': dict(),
}
