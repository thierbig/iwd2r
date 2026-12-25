"""0x7D5860 musicFade.

With a song playing it is remembered and the old one fades out; without one it
starts at once.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicFade', 0x7D5860, 'musicFade', 'void', more=mm.callees('soundFadePause'))
build = mm.build_play(CASE, more=('soundFadePause',))

SETS = {
    'playing': dict(sound=True, songs=mm.SONGS, args=(1, 2, 3, 1500)),
    'playing-stop': dict(sound=True, songs=mm.SONGS, args=(-1, 0, 0, 500)),
    'silent': dict(songs=mm.SONGS, args=(1, 1, 64, 1500)),
    'silent-stop': dict(songs=mm.SONGS, args=(-1, 0, 0, 500)),
}
