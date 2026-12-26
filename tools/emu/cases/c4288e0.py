"""0x4288E0 CBaldurChitin::RemoveMusicPosition(area, song).

From the listing 0x4288e0..0x4289ba: the first of the 64 records with that area
and song is dropped, the later ones move up one place, and the last place is
marked free: area "XXXXXXXX" (0x428977), song -1, section 0, position 0.
Answers 1 for that, 0 with no table or no such record.  Unlike GetMusicPosition
a free record can match.

The compared stream has the answer and the whole table.
"""
import accessor
from cases.c428820 import A, B, ask as _ask, table

CASE = {
    'name': 'CBaldurChitin::RemoveMusicPosition',
    'short': 'BaldurChitin::RemoveMusicPosition',
    'exe': 0x4288E0,
    'ours': 'CBaldurChitin::RemoveMusicPosition',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'objects': {'this': 'CBaldurChitin', 'table': None},
    'size': {'table': 0x500},
    'fields': {'positions': ('this', 0x4F40, ('m_pMusicPositions',), 4)},
    'args': [('area_lo', 'val'), ('area_hi', 'val'), ('song', 'val')],
    'ret': 'u32',
    'extra': {},
}
build = accessor.builder(CASE)


def ask(*a):
    return {k: v for k, v in _ask(*a).items() if k not in ('section', 'position')}


FULL = {'r%d' % i: (b'AR%04d' % (i * 100), i + 1, i * 2, i * 1000) for i in range(64)}
SETS = {
    'no-table': ask(b'AR1000', 7),
    'free-table': ask(b'AR1000', 7, table()),
    'first': ask(b'AR1000', 7, table(r0=A, r1=B)),
    'middle': ask(b'AR2000', 9, table(r0=A, r1=B, r2=A)),
    'last': ask(b'AR6300', 64, table(**FULL)),
    'full-middle': ask(b'AR3000', 31, table(**FULL)),
    'one-before-last': ask(b'AR6200', 63, table(**FULL)),
    'other-song': ask(b'AR1000', 8, table(r0=A)),
    'low-half-only': ask(b'AR1001', 7, table(r0=A)),
    'high-half-only': ask(b'BR1000', 7, table(r0=A)),
    'twice': ask(b'AR1000', 7, table(r3=A, r9=A)),
    'free-record': ask(b'AR1000', -1, table(r0=(b'AR1000', -1, 3, 4), r1=B)),
}
