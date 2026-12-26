"""0x428820 CBaldurChitin::GetMusicPosition(area, song, section&, position&).

64 records of 0x14 bytes {area resref, song, section, position} hang off
+0x4F40.  From the listing 0x428820..0x4288db: no table answers 0 and leaves the
two outputs alone; the first record of that area whose song is not -1 decides:
the same song copies section and position out and answers 1, another song is
marked used up in place (song 0, section -1) and answers 0; every 0 answer with a
table gives section 0 and position -1.

The compared stream has the answer, both outputs and the whole table.
"""
import struct

import accessor

CASE = {
    'name': 'CBaldurChitin::GetMusicPosition',
    'short': 'BaldurChitin::GetMusicPosition',
    'exe': 0x428820,
    'ours': 'CBaldurChitin::GetMusicPosition',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'objects': {'this': 'CBaldurChitin', 'table': None},
    'size': {'table': 0x500},
    'fields': {'positions': ('this', 0x4F40, ('m_pMusicPositions',), 4)},
    'args': [('area_lo', 'val'), ('area_hi', 'val'), ('song', 'val'),
             ('section', 'dword'), ('position', 'dword')],
    'ret': 'u32',
    'extra': {},
}
build = accessor.builder(CASE)


def table(**at):
    """64 free records, the named ones (r<index>) replaced."""
    rows = [(b'XXXXXXXX', -1, 0, 0)] * 64
    for k, row in at.items():
        rows[int(k[1:])] = row
    return b''.join(struct.pack('<8siii', *r) for r in rows)


def ask(area, song, rows=None, **kw):
    lo, hi = struct.unpack('<II', area.ljust(8, b'\0'))
    out = dict(area_lo=lo, area_hi=hi, song=song, section=0x55, position=0x66, **kw)
    if rows is None:
        return dict(out, positions=0)
    return dict(out, positions='&table', table=rows)


A, B = (b'AR1000', 7, 3, 1234), (b'AR2000', 9, 5, 77777)
SETS = {
    'no-table': ask(b'AR1000', 7),
    'free-table': ask(b'AR1000', 7, table()),
    'first': ask(b'AR1000', 7, table(r0=A, r1=B)),
    'second': ask(b'AR2000', 9, table(r0=A, r1=B)),
    'last': ask(b'AR2000', 9, table(r0=A, r63=B)),
    'other-song': ask(b'AR2000', 8, table(r0=A, r1=B)),
    'other-area': ask(b'AR3000', 7, table(r0=A, r1=B)),
    # the halves of the name are compared separately
    'low-half-only': ask(b'AR1001', 7, table(r0=A)),
    'high-half-only': ask(b'BR1000', 7, table(r0=A)),
    # song -1 marks a free record: skipped even when asked for
    'free-record': ask(b'AR1000', -1, table(r0=(b'AR1000', -1, 3, 4))),
    'free-then-used': ask(b'AR1000', 7, table(r0=(b'AR1000', -1, 3, 4), r5=A)),
    # the first record of the area ends the search
    'first-of-area': ask(b'AR1000', 7, table(r2=(b'AR1000', 8, 3, 4), r5=A)),
    'used-up': ask(b'AR1000', 0, table(r2=(b'AR1000', 0, -1, 4))),
}
