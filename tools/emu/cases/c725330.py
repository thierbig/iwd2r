"""0x725330 CGameSprite::sub_725330(resref, class mask, level, memorized) ->
BOOLEAN, "the creature has this spell" (exe end 0x7256A3, ret 0x10).

The spell's id comes from CInfGame's list; the class lists of the masked
classes are searched, then, for a cleric, the domain lists.  A level below 9 is
searched alone (0x725359-0x725362: start = level, end = level + 1), any other
value means all nine.  With `memorized` the entry's count must not be 0, read
from the list that held the spell (0x725540-0x725547, 0x72567E-0x725687).

Until 2026-12-25 ours searched every level ABOVE the one given, looked up the
start level on every turn of the domain loop, and read the count in the innate
list; the sets named 'level-*' and 'domain-*' DIFF on that build.

Only CInfGame's list lookup is stubbed (its resref argument is compared).  The
class mask, both list searches and the counts run for real on planted lists;
`m_innateSpells` holds one entry whose count is the opposite of the domain's.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameSprite::sub_725330',
    'short': 'sub_725330',
    'exe': 0x725330,
    'ours': 'CGameSprite::sub_725330',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x4B00,
    'members': ('m_spells', 'm_domainSpells', 'm_innateSpells'),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'find_orig': 0x5CA160,
        'find_ours': ('map', '?Find@CSpellResRefList@@QAE_NABVCResRef@@AAI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u8',
}

ID = 77


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    game, chitin = BLK_LO + 0x9000, BLK_LO + 0xE000    # past the sentinels
    res, mask = blk_alloc(8), blk_alloc(4)
    level, memo = blk_alloc(4), blk_alloc(4)
    lists = [blk_alloc(0x40) for _ in range(2 + len(inp.get('also', ())))]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('res', res, 8, 'ref'), ('mask', mask, 4, 'ref'),
                 ('level', level, 4, 'val'), ('memorized', memo, 4, 'val')])
    off = ctx['off'][side]
    game_off, first = 0x1C54, 4     # VC6 vector: the allocator byte, then begin
    if side == 'ours':
        import layout
        game_off = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                      'CBaldurChitin')['m_pObjectGame'][0]
        first = 0
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_off, struct.pack('<I', game))
    m.set_arg('res', 0, b'SPPR101\0')
    m.set_arg('mask', 0, struct.pack('<I', inp['mask']))
    m.set_arg('level', 0, struct.pack('<I', inp['level']))
    m.set_arg('memorized', 0, struct.pack('<I', inp.get('memorized', 0)))

    def plant(at, block, entries):
        for i, (nid, count) in enumerate(entries):
            m.uc.mem_write(block + 16 * i, struct.pack('<IIII', nid, 3, count, 0))
        end = block + 16 * len(entries)
        m.set_this(at + first, struct.pack('<III', block, end, end))

    where = inp.get('at')
    if where:
        kind, lvl, count = where
        at = (off['m_domainSpells'] if kind == 'domain'
              else off['m_spells'] + 0x100 * kind) + 0x1C * lvl
        plant(at, lists[0], [(5, 1 - (count != 0)), (ID, count)])
        plant(off['m_innateSpells'], lists[1],
              [(5, count), (6, 0 if count else 1)])

    def find(_m, raw):
        _m.uc.mem_write(raw[2], struct.pack('<I', ID))
        return inp.get('known', 1), [bytes(_m.uc.mem_read(raw[1], 8))]

    m.add_stub({'name': 'CSpellResRefList::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': find})
    return m


BARD, CLERIC, DRUID, WIZARD = 0x2, 0x4, 0x8, 0x400
ALL = 0xFFFFFFFF
SETS = {
    'unknown': dict(mask=ALL, level=9, known=0, at=(1, 2, 1)),
    'nowhere': dict(mask=ALL, level=9),
    'any-level': dict(mask=ALL, level=9, at=(1, 2, 1)),
    'any-level-last': dict(mask=ALL, level=9, at=(6, 8, 1)),
    'wrong-class': dict(mask=DRUID, level=9, at=(1, 2, 1)),
    'level-exact': dict(mask=CLERIC, level=2, at=(1, 2, 1)),
    'level-0': dict(mask=CLERIC, level=0, at=(1, 0, 1)),
    'level-8': dict(mask=CLERIC, level=8, at=(1, 8, 1)),
    'level-above': dict(mask=CLERIC, level=2, at=(1, 5, 1)),
    'level-below': dict(mask=CLERIC, level=2, at=(1, 1, 1)),
    'memorized': dict(mask=CLERIC, level=9, memorized=1, at=(1, 3, 2)),
    'not-memorized': dict(mask=CLERIC, level=9, memorized=1, at=(1, 3, 0)),
    'domain-any': dict(mask=CLERIC, level=9, at=('domain', 4, 1)),
    'domain-level': dict(mask=CLERIC, level=4, at=('domain', 4, 1)),
    'domain-other-level': dict(mask=CLERIC, level=3, at=('domain', 4, 1)),
    'domain-memorized': dict(mask=CLERIC, level=9, memorized=1,
                             at=('domain', 0, 1)),
    'domain-memorized-high': dict(mask=CLERIC, level=9, memorized=1,
                                  at=('domain', 6, 2)),
    'domain-not-memorized': dict(mask=CLERIC, level=9, memorized=1,
                                 at=('domain', 0, 0)),
    'domain-not-a-cleric': dict(mask=DRUID, level=9, at=('domain', 4, 1)),
}
