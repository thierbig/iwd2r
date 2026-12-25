"""0x7D5BB0 musicForceStop.

Stops at once and forgets the queue.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicForceStop', 0x7D5BB0, 'musicForceStop', 'u32')
build = mm.build_play(CASE)

SETS = {
    'not-ready': dict(state=dict(musicInited=0)),
    'silent': dict(songs=mm.SONGS),
    'playing': dict(songs=mm.SONGS, sound=True, opened='M/SPC1.acm',
                    state=dict(currentSectionFile=1, currentSong=1, currentSection=2, nextSong=1,
                               nextSection=1, nextPosition=9, fadeSong=1)),
    'playing-no-file': dict(songs=mm.SONGS, sound=True),
}
