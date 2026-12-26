"""0x7D42F0 deleteSound.

The song sound reports: it is gone (1), its fade is over (0x4000), it has played
out (0x8000).

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('deleteSound', 0x7D42F0, 'deleteSound', 'void', more=mm.callees('soundFadeContinue'))
build = mm.build_play(CASE, more=('soundFadeContinue',))

def event(action, sound=True, **state):
    return dict(songs=mm.SONGS, sound=sound, user=True, args=(0, action), state=state)


SETS = {
    'gone': event(1, currentSong=1),
    'fade-over-next': event(0x4000, fadeSong=1, fadeSection=1, fadePosition=7),
    'fade-over-stop': event(0x4000, fadeSong=-1, currentSectionFile=0),
    'fade-over-nothing': event(0x4000, fadeSong=-3),
    'fade-over-fade-in': event(0x4000, fadeSong=-2),
    'played-out': event(0x8000, currentSong=1),
    'played-out-fade': event(0x8000, fadeSong=1, fadeSection=1, fadePosition=7),
    'played-out-resume': event(0x8000, nextSong=1, nextSection=1, nextPosition=9),
    'played-out-no-position': event(0x8000, nextSong=1, nextSection=1),
    'unknown': event(2),
}
