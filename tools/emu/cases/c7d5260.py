"""0x7D5260 musicSoundRead.

The block the music stream asks for: the current section, then what follows
it (repeat, jump, tag file, end) in the rest of the block.

The set tag-then-position is the difference found here: only the bytes after
the tag are cleared (0x7D5805..0x7D5819).  The original also reads section[-1]
or stream 0 in some states; ours answers with silence, and those are left out.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicSoundRead', 0x7D5260, 'musicSoundRead', 'u32')
build = mm.build_play(CASE)

def read(state, size=128, **more):
    return dict(songs=mm.SONGS, sound=True, state=state, args=(0x18181818, bytearray(b'\xEE' * size), size),
                **more)


A, B, C = 'M/SONGA/SONGAA.acm', 'M/SONGA/SONGAB.acm', 'M/SONGA/SONGAC.acm'
TAG = 'M/SONGA/SONGATB.acm'

SETS = {
    'after-the-end': read(dict(currentSection=-2)),
    'opens-first-section': read(dict(currentSection=0)),
    'opens-missing-file': read(dict(currentSection=0), files={}),
    'opens-spc': read(dict(currentSection=3), size=64),
    'opens-mx0000a': read(dict(currentSection=2, currentSong=1, nextSong=1), size=32),
    'no-list': dict(read(dict(currentSection=0)), songs=[dict(mm.SONGS[0], list=[])]),
    'full-block': read(dict(currentSection=0, currentSectionFile=1), opened=A),
    'goes-on-to-next-section': read(dict(currentSection=0, currentSectionFile=1), size=200, opened=A),
    'repeats-itself': read(dict(currentSection=1, currentSectionFile=1), opened=B),
    'jumps-to-other-song': read(dict(currentSection=0, currentSectionFile=1, nextSong=1), size=200, opened=A),
    'tag-then-other-song': read(dict(currentSection=1, currentSectionFile=1, nextSong=1), opened=B),
    'tag-when-stopping': read(dict(currentSection=1, currentSectionFile=1, nextSong=2, nextSection=0,
                                   nextPosition=0), opened=B),
    'tag-end': read(dict(currentSection=2, currentSectionFile=1, nextSong=2), opened=C),
    'tag-none-to-song': read(dict(currentSection=3, currentSectionFile=1, nextSong=2), opened='M/SPC1.acm'),
    'end-of-tag-to-song': read(dict(currentSection=-1, currentSectionFile=1, nextSong=1, nextSection=1),
                               opened=TAG),
    'end-of-tag-to-position': read(dict(currentSection=-1, currentSectionFile=1, nextSong=1, nextSection=1,
                                        nextPosition=0x95), opened=TAG),
    'end-of-tag-to-start': read(dict(currentSection=-1, currentSectionFile=1, nextSong=1, nextSection=0,
                                     nextPosition=0), opened=TAG),
    'no-tag-follows-list': read(dict(currentSong=1, currentSection=0, currentSectionFile=1, nextSong=2),
                                opened='M/SONGB/SONGBX.acm'),
}
