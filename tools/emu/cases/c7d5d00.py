"""0x7D5D00 forceSong.

Plays a section of a song now, in place of the one that plays.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('forceSong', 0x7D5D00, 'forceSong', 'u32')
build = mm.build_play(CASE)

SETS = {
    'not-ready': dict(state=dict(musicInited=0), args=(1, 1, 5)),
    'negative': dict(songs=mm.SONGS, args=(-1, 1, 5)),
    'too-high': dict(songs=mm.SONGS, args=(2, 1, 5)),
    'starts': dict(songs=mm.SONGS, args=(1, 1, 5)),
    'starts-no-list': dict(state=dict(numSongs=2), args=(1, 1, 5)),
    'starts-disabled': dict(songs=mm.SONGS, state=dict(enabled=0), args=(1, 1, 5)),
    'starts-no-sound': dict(songs=mm.SONGS, no_sound=True, args=(1, 1, 5)),
    'starts-load-fails': dict(songs=mm.SONGS, load=25, args=(1, 1, 5)),
    'switches': dict(songs=mm.SONGS, sound=True, opened='M/SPC1.acm',
                     state=dict(currentSectionFile=1, nextSection=1, nextPosition=4), args=(1, 1, 5)),
    'switches-spc': dict(songs=mm.SONGS, sound=True, args=(0, 3, 0)),
    'switches-mx0000a': dict(songs=mm.SONGS, sound=True, args=(1, 2, 0)),
    'switches-missing-file': dict(songs=mm.SONGS, sound=True, files={}, args=(1, 1, 5)),
    'switches-disabled': dict(songs=mm.SONGS, sound=True, state=dict(enabled=0), args=(1, 1, 5)),
    'switches-no-sound': dict(songs=mm.SONGS, sound=True, no_sound=True, args=(1, 1, 5)),
    'switches-load-fails': dict(songs=mm.SONGS, sound=True, load=25, args=(1, 1, 5)),
}
