"""0x7D4510 musicClose().

Stops the song, closes its file and frees the song list.

Compared: the statics of music.cpp and the calls (soundDelete, audioCloseFile,
free, audioClose).
"""

import music_model as mm

CASE = mm.music_case('musicClose', 0x7D4510, 'musicClose', 'void', {
    **mm.PLAY_EXTRA, 'free_orig': 0x7E9689, 'free_ours': ('import', 'free'),
    'audioClose_orig': 0x7DA0A0, 'audioClose_ours': ('map', '?audioClose@@YAXXZ')})


def build(side, inp, pe, addrs, ctx):
    m, st = mm.music_machine(CASE, side, inp, pe, addrs, ctx)
    mm.audio_files(m, addrs, mm.SONG_FILES, inp.get('opened'))
    mm.players(m, addrs, st, inp)
    mm.stub(m, addrs, 'free', 1, lambda mm_, r: (0, [mm_._norm(r[0])]))
    m.add_stub({'name': 'audioClose', 'kind': 'code', 'addr': addrs['audioClose_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'action': lambda mm_, r: (0, [])})
    return m


SETS = {
    'not-ready': dict(state=dict(musicInited=0)),
    'nothing-loaded': dict(),
    'loaded': dict(songs=mm.SONGS),
    'playing': dict(songs=mm.SONGS, sound=True, opened='M/SPC1.acm', state=dict(currentSectionFile=1)),
}
