"""0x7D58B0 musicSetSong.

Queues a song; starts it when nothing plays.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicSetSong', 0x7D58B0, 'musicSetSong', 'u32')
build = mm.build_play(CASE)

SETS = {
    'not-ready': dict(state=dict(musicInited=0), args=(1, 1, 5)),
    'queued': dict(songs=mm.SONGS, sound=True, args=(1, 1, 5)),
    'queued-none': dict(songs=mm.SONGS, sound=True, args=(-1, 1, 5)),
    'queued-too-high': dict(songs=mm.SONGS, sound=True, args=(9, 1, 5)),
    'starts': dict(songs=mm.SONGS, args=(1, 1, 5)),
    'starts-too-high': dict(songs=mm.SONGS, args=(9, 1, 5)),
    'no-list': dict(args=(0, 1, 5)),
    'disabled': dict(songs=mm.SONGS, state=dict(enabled=0), args=(1, 1, 5)),
    'no-sound': dict(songs=mm.SONGS, no_sound=True, args=(1, 1, 5)),
    'load-fails': dict(songs=mm.SONGS, load=25, args=(1, 1, 5)),
}
