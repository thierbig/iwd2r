"""0x7807D0 CResTile::Release() -- drop a demand, unparse at zero.

exe (listing /tmp/task208/7807d0.txt): reads g_pChitin [0x8cf6d8],
pushes esi (this) and calls CDimm::Release(g_pChitin+0x542) via
lea ecx,[eax+0x542] / call 0x787ba0 -- its return (eax) is the row's
return; then reads [esi+0x40] (GetDemands) INLINE and if <= 0 clears
[esi+0x60]=0 (m_bParsed), [esi+0x54]=0 (m_pTileData),
[esi+0x50]=0 (m_pPalette).  Ours (src/CResTile.cpp Release) calls
CRes::Release() instead of the chitin notification, takes our
deliberate CSingleLock(&field_20) guard (exe has no lock -- DEVIATION
comment in the source), and clears the same three members in the same
order.

Fixture: this = CResTile block; field_40 (demands) per set;
m_bParsed / m_pPalette / m_pTileData planted (0x11110000-style /
0x33333333 / 0x44444444) so the clear stores are observable (the
alreadyclear set leaves them zero); the g_pChitin pointer cell AND its
pointee block planted both sides (c40a280 idiom) -- only the exe side
derefs the cell; exe-side CDimm::Release stub (nargs 1 pop 4) and
ours-side CRes::Release stub both return the same per-set rc (both
inline_ok: the images differ in callee, writes match); exe reads
[esi+0x40] inline where ours calls CRes::GetDemands -- GetDemands is
add_stub'ed BOTH sides (inline_ok, default ret = the planted demand
count); ours' CSingleLock
Lock/Unlock go through a planted fake CCriticalSection vtable at
field_20 to shared STUB_PAGE vstubs (c405e00 pattern), inline_ok
(deliberate deviation, dropped from the compared sequence).

Not compared / not driven:
- ours' lock/unlock calls (deliberate deviation, src/CResTile.cpp).
- CDimm::Release's / CRes::Release's real bodies -- stubbed; the
  compared return value (rc) is the same on both sides per set.
Sets: rel-busy3, rel-busy1, rel-free0, rel-free-1, rel-alreadyclear.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResTile::Release',
    'short': 'ResTile::Release',
    'exe': 0x7807D0,
    'ours': ('map', '?Release@CResTile@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResTile',
    'this_size': 0x64,
    'members': ('field_40', 'm_pPalette', 'm_pTileData', 'm_bParsed'),
    'field_mapped': False,
    'extra': {
        'dim_orig': 0x787BA0,           # frozen: CDimm::Release
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
        'gd_orig': 0x77E550,            # frozen: CRes::GetDemands
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    LOCKV = STUB_PAGE + 0x100
    UNLOCKV = STUB_PAGE + 0x120

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1000)
    critvt = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    m.uc.mem_write(this + off['field_40'], struct.pack('<i', inp['demands']))
    planted = 0x11110000 if inp['planted'] else 0
    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', 1 if inp['planted'] else 0))
    m.uc.mem_write(this + off['m_pPalette'],
                   struct.pack('<I', 0x33333333 if inp['planted'] else 0))
    m.uc.mem_write(this + off['m_pTileData'],
                   struct.pack('<I', 0x44444444 if inp['planted'] else 0))

    # g_pChitin: plant BOTH the pointer cell and the pointee (c40a280);
    # only the exe side derefs the cell in this row.
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # ours' unconstructed embedded CCriticalSection: fake vtable ->
    # shared Lock/Unlock vstubs.  exe never touches field_20 here.
    m.uc.mem_write(this + off['field_20'], struct.pack('<I', critvt))
    m.uc.mem_write(critvt + 0x04, struct.pack('<I', LOCKV))
    m.uc.mem_write(critvt + 0x08, struct.pack('<I', UNLOCKV))
    m.uc.mem_write(critvt + 0x0C, struct.pack('<I', LOCKV))
    m.uc.mem_write(critvt + 0x14, struct.pack('<I', UNLOCKV))

    if side == 'orig':
        m.add_stub({'name': 'CDimm::Release', 'kind': 'code',
                    'addr': addrs['dim_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': inp['rc']}})
    else:
        m.add_stub({'name': 'CRes::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['rc']}})
    m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'inline_ok': True,
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                'addr': UNLOCKV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 1}})
    # exe reads [esi+0x40] inline; ours calls GetDemands -- a one-sided
    # WATCH would DIFF, so stub it inline_ok on both sides with the same
    # value the exe's inline read sees.
    m.add_stub({'name': 'CRes::GetDemands', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': inp['demands']}})
    return m


def S(demands, planted=True):
    return {'demands': demands, 'rc': demands - 1, 'planted': planted}


SETS = {
    'rel-busy3': S(3),
    'rel-busy1': S(1),
    'rel-free0': S(0),
    'rel-free-1': S(-1),
    'rel-alreadyclear': S(0, planted=False),
}
