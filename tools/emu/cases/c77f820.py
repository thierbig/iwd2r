"""0x77F820 CResCell::Release() -- drop the demand and clear parse state.

exe (listing /tmp/t209/77f820.txt): CDimm::Release(this) at
ecx = g_pChitin (0x8CF6D8) + 0x542 (cDimm, CRes::Release inlined),
then the demand gate read inline at this+0x40 (`jg` skip): <= 0 clears
m_bParsed (0x50) and m_pBamHeader (0x54), plus m_pBamHeaderCopy (0x58),
m_pFrames (0x5C), m_pSequences (0x60), m_pFrameList (0x64) only when
m_bCacheHeader (this+0x7E) == 0, and m_pPalette (0x6A) unconditionally.
Returns eax from CDimm::Release.  ours (src/CResCell.cpp Release) is
arm-for-arm the same, offsets pinned by static_assert.

DEVIATION (kept, see the NOTE in CResCell.cpp Demand): ours takes
CSingleLock(&field_20, FALSE) + Lock(INFINITE) around the gate; the exe
body has no lock.  Ours' compat CSingleLock runs natively on the local
stack; its virtual dispatch goes through a fake CCriticalSection vtable
planted at field_20 whose Lock/Unlock slots are STUB_PAGE vstubs
(c405e00 pattern) marked inline_ok so the ours-only lock calls stay out
of the compared call list.  The field_20 pointer itself is planted on
BOTH sides (exe never reads it) so the compared this blob matches.

CDimm::Release is stubbed both sides with the same default ret -- exe
calls it directly while ours reaches it through CRes::Release (native,
unwatched), so the single stub call matches; the gate is driven by the
this-resident demand field, flipped between sets (sensitivity proof in
place of a stub-ret flip, since no stub drives flow here).  Pointer
members are pre-seeded with a sentinel blob so the clear sets prove
real writes and the cache set proves 0x58-0x64 survive.
Layout asserted ours-side against the exe literals (0x50/0x54/0x58/
0x5C/0x60/0x64/0x6A/0x7E, field_20 0x20, field_40 0x40, cDimm 0x542).
Sets: rel-pos, rel-zero, rel-neg, rel-cached, rel-rc.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCell::Release',
    'short': 'ResCell::Release',
    'exe': 0x77F820,
    'ours': ('map', '?Release@CResCell@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x82,
    'members': ('m_bParsed', 'm_pBamHeader', 'm_pBamHeaderCopy',
                'm_pFrames', 'm_pSequences', 'm_pFrameList', 'm_pPalette',
                'm_bCacheHeader'),
    'field_mapped': False,
    'extra': {
        'rel_orig': 0x787BA0,
        'rel_ours': ('map', '?Release@CDimm@@QAEHPAVCRes@@@Z'),
        'gchitin_ours': ('map', 'g_pChitin'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO

    LOCKV = STUB_PAGE + 0x160
    UNLOCKV = STUB_PAGE + 0x180

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CResCell')
        for nm, x in (('m_bParsed', 0x50), ('m_pBamHeader', 0x54),
                      ('m_pBamHeaderCopy', 0x58), ('m_pFrames', 0x5C),
                      ('m_pSequences', 0x60), ('m_pFrameList', 0x64),
                      ('m_pPalette', 0x6A), ('m_bCacheHeader', 0x7E)):
            assert co[nm][0] == x, (nm, hex(co[nm][0]))
        assert layout.nested_offset(pdb, 'CResCell',
                                    ('field_20',)) == 0x20
        assert layout.nested_offset(pdb, 'CResCell',
                                    ('field_40',)) == 0x40
        cd = layout.nested_offset(pdb, 'CChitin', ('cDimm',))
        assert cd == 0x542, hex(cd)

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x600)
    critvt = blk_alloc(0x10)
    sent = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.set_this(0x40, p('<i', inp['demands']))
    m.set_this(0x20, p('<I', critvt))
    m.set_this(0x7E, p('<I', inp['cache']))
    m.set_this(0x50, p('<I', 1))
    for off in (0x54, 0x58, 0x5C, 0x60, 0x64, 0x6A):
        m.set_this(off, p('<I', sent))
    # ours slots only (compat CSingleLock dispatches +4 Lock / +8 Unlock);
    # written on both sides so the blk stream stays identical.
    m.uc.mem_write(critvt + 4, p('<I', LOCKV))
    m.uc.mem_write(critvt + 8, p('<I', UNLOCKV))
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, p('<I', chitin))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chitin))

    m.add_stub({'name': 'CDimm::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['rc']}})
    if side == 'ours':
        m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                    'addr': LOCKV, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True, 'default': {'ret': 1}})
        m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                    'addr': UNLOCKV, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 1}})
    return m


def _s(**kw):
    base = dict(demands=1, cache=0, rc=1)
    base.update(kw)
    return base


SETS = {
    'rel-pos': _s(demands=2),
    'rel-zero': _s(demands=0),
    'rel-neg': _s(demands=-1),
    'rel-cached': _s(demands=0, cache=1),
    'rel-rc': _s(demands=0, cache=1, rc=0x1234),
}
