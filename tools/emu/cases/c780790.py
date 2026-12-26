"""0x780790 CResTile::Demand() -- demand + lazy parse of a WED tile res.

exe (listing /tmp/task208/780790.txt): calls CRes::Demand (0x77e390)
for pData; if (!m_bParsed || GetDemands() <= 1) it parses INLINE --
[esi+0x50]=pData, [esi+0x54]=pData+0x400, [esi+0x60]=1 (m_pPalette,
m_pTileData, m_bParsed) -- then returns pData (NULL pData skips the
arm and returns NULL).  Ours (src/CResTile.cpp Demand) is the same
shape but calls Parse(pData) out-of-line and takes our deliberate
CSingleLock(&field_20) + Lock(INFINITE) guard (exe has no lock here --
DEVIATION comment in the source; kept per the batch rules).

Fixture: this = CResTile block; field_40 (demands) / m_bParsed
preseeded per set, m_pPalette / m_pTileData garbage (0x33333333 /
0x44444444) so the parse stores are observable; CRes::Demand stubbed
BOTH sides returning the planted pData (shared scratch block, same
address both sides via BLK_PTR reset -- the stored pointer value is
therefore comparable); ours-side Parse stub replays the three exe
stores through store_this and is inline_ok (ours calls it out-of-line,
exe inlines the stores -- shape difference, writes match); exe reads
[esi+0x40] inline where ours calls CRes::GetDemands, so GetDemands is
add_stub'ed BOTH sides (inline_ok, default ret = the planted demand
count -- shape difference, no writes to compare).  ours' CSingleLock
Lock/Unlock are virtual calls
through the embedded CCriticalSection's vptr at field_20, which no ctor
constructed in this fixture -- a fake vtable block is planted
ours-side, pointing at shared STUB_PAGE vstubs (c405e00 pattern); the
lock calls are the deliberate deviation and are inline_ok so they drop
from the compared sequence.

Not compared / not driven:
- ours' CSingleLock/CCriticalSection lock/unlock calls (deliberate
  deviation, documented in src/CResTile.cpp).
- CRes::Demand's real body (refcount/list mechanics) -- stubbed both
  sides; its per-set return value IS in the compared stream.
- CResTile::Parse's real WED-parse body -- ours-side stub replays only
  the three member stores the exe inlines.
Sets: dem-fresh-ok, dem-fresh-dem0, dem-parsed-skip, dem-reparse,
dem-fresh-null, dem-parsed-null.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResTile::Demand',
    'short': 'ResTile::Demand',
    'exe': 0x780790,
    'ours': ('map', '?Demand@CResTile@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResTile',
    'this_size': 0x64,
    'members': ('field_40', 'm_pPalette', 'm_pTileData', 'm_bParsed'),
    'field_mapped': False,
    'extra': {
        'dem_orig': 0x77E390,           # frozen: CRes::Demand
        'dem_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'pars_ours': ('map', '?Parse@CResTile@@QAEHPAX@Z'),
        'gd_orig': 0x77E550,            # frozen: CRes::GetDemands
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    LOCKV = STUB_PAGE + 0x100
    UNLOCKV = STUB_PAGE + 0x120

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pdata = blk_alloc(0x800) if inp['pdata'] else 0
    critvt = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    m.uc.mem_write(this + off['field_40'], struct.pack('<i', inp['demands']))
    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.uc.mem_write(this + off['m_pPalette'], struct.pack('<I', 0x33333333))
    m.uc.mem_write(this + off['m_pTileData'], struct.pack('<I', 0x44444444))

    # ours' unconstructed embedded CCriticalSection: fake vtable ->
    # shared Lock/Unlock vstubs.  exe never touches field_20 in this row.
    m.uc.mem_write(this + off['field_20'], struct.pack('<I', critvt))
    m.uc.mem_write(critvt + 0x04, struct.pack('<I', LOCKV))
    m.uc.mem_write(critvt + 0x08, struct.pack('<I', UNLOCKV))
    m.uc.mem_write(critvt + 0x0C, struct.pack('<I', LOCKV))
    m.uc.mem_write(critvt + 0x14, struct.pack('<I', UNLOCKV))

    m.add_stub({'name': 'CRes::Demand', 'kind': 'code',
                'addr': addrs['dem_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': pdata}})
    if side == 'ours':
        # replays the exe's inline parse stores; only called ours-side
        m.add_stub({'name': 'CResTile::Parse', 'kind': 'code',
                    'addr': addrs['pars_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'action': 'store_this',
                    'stores': ([(off['m_pPalette'], 4, pdata),
                                (off['m_pTileData'], 4, pdata + 0x400),
                                (off['m_bParsed'], 4, 1)] if pdata else []),
                    'ret': pdata})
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


def S(parsed, demands, pdata=True):
    return {'parsed': parsed, 'demands': demands, 'pdata': pdata}


SETS = {
    'dem-fresh-ok': S(0, 1),
    'dem-fresh-dem0': S(0, 0),
    'dem-parsed-skip': S(1, 2),
    'dem-reparse': S(1, 1),
    'dem-fresh-null': S(0, 1, pdata=False),
    'dem-parsed-null': S(1, 2, pdata=False),
}
