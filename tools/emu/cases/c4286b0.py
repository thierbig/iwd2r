"""0x4286B0 CBaldurChitin::AddMusicPosition.

From the listing 0x4286b0..0x428811.  Needs the table (+0x4F40), an area name
other than "XXXXXXXX" and a song above 0 that the mixer is playing now, in a
section not below 0.  The area's record, or the last of the 64 when it has none,
is dropped, the ones before it move down one place, and the first place gets
{area, song, section, the mixer's position}.

The compared stream has the mixer calls on g_pBaldurChitin and the whole table.
"""
import accessor
from cases.c428820 import A, B, ask as _ask, table

CASE = {
    'name': 'CBaldurChitin::AddMusicPosition',
    'short': 'AddMusicPosition',
    'exe': 0x4286B0,
    'ours': ('map', '?AddMusicPosition@CBaldurChitin@@QAEXVCResRef@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'baldur': 'CBaldurChitin', 'table': None},
    'size': {'table': 0x500},
    'globals': {'gbaldur': 'baldur'},
    'fields': {
        'positions': ('this', 0x4F40, ('m_pMusicPositions',), 4),
        'mixer': ('baldur', 0x3C8, ('cSoundMixer',), 0),
    },
    'args': [('area_lo', 'val'), ('area_hi', 'val'), ('song', 'val')],
    'callees': [
        ('CSoundMixer::GetSongPlaying', 'playing', 'thiscall', []),
        ('CSoundMixer::GetSectionPlaying', 'section', 'thiscall', []),
        ('CSoundMixer::GetMusicPosition', 'position', 'thiscall', []),
    ],
    'extra': {
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'playing': 0x7ACA20,
        'playing_ours': ('map', '?GetSongPlaying@CSoundMixer@@QAEHXZ'),
        'section': 0x7AC840,
        'section_ours': ('map', '?GetSectionPlaying@CSoundMixer@@QAEHXZ'),
        'position': 0x7AC890,
        'position_ours': ('map', '?GetMusicPosition@CSoundMixer@@QAEHXZ'),
    },
}
build = accessor.builder(CASE)

def ask(area, song, rows=None, playing=None, section=4):
    out = {k: v for k, v in _ask(area, song, rows).items() if k not in ('section', 'position')}
    return dict(out, ret={'CSoundMixer::GetSongPlaying': song if playing is None else playing,
                          'CSoundMixer::GetSectionPlaying': section,
                          'CSoundMixer::GetMusicPosition': 4321})


FULL = {'r%d' % i: (b'AR%04d' % (i * 100), i + 1, i * 2, i * 1000) for i in range(64)}
SETS = {
    'no-table': ask(b'AR1000', 7),
    'free-table': ask(b'AR1000', 7, table()),
    'already-first': ask(b'AR1000', 9, table(r0=A, r1=B)),
    'second': ask(b'AR2000', 9, table(r0=A, r1=B)),
    'new-full': ask(b'BG1000', 9, table(**FULL)),
    'middle-full': ask(b'AR3000', 9, table(**FULL)),
    'last-full': ask(b'AR6300', 9, table(**FULL)),
    'one-before-last': ask(b'AR6200', 9, table(**FULL)),
    # another song of a known area takes that area's place
    'other-song': ask(b'AR1000', 70, table(r0=B, r1=A)),
    'free-name': ask(b'XXXXXXXX', 9, table(r0=A)),
    'song-zero': ask(b'AR1000', 0, table(r0=A)),
    'song-minus-one': ask(b'AR1000', -1, table(r0=A)),
    'not-playing': ask(b'AR1000', 7, table(r0=A), playing=8),
    'section-zero': ask(b'AR2000', 7, table(r0=A), section=0),
    'section-minus-one': ask(b'AR2000', 7, table(r0=A), section=-1),
    'high-half-only': ask(b'BR1000', 7, table(r0=A, r1=B)),
}
