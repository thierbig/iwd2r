"""0x77F4E0 CResCell::Demand() -- demand + lazy BAM parse of a cell res.

exe (listing /tmp/task208/77f4e0.txt): calls CRes::Demand (0x77e390)
for pData; if (!m_bParsed || GetDemands() <= 1) calls CResCell::Parse
(0x77f940, arg pData) and returns NULL if m_bParsed ([esi+0x50]) still
reads 0; otherwise returns pData.  ours (src/CResCell.cpp Demand) is
the same shape calling the same out-of-line Parse(void*) overload
(?Parse@CResCell@@QAEHPAX@Z, verified in the build map) plus our
deliberate CSingleLock(&field_20) guard (exe has no lock here --
DEVIATION comment in the source).

Fixture: this = CResCell block; field_40 (demands) / m_bParsed
preseeded per set; CRes::Demand stubbed BOTH sides returning the
planted pData (shared scratch block -- same address both sides);
Parse stubbed BOTH sides (nargs 1 pop 4) whose store_this action
plants m_bParsed=1 exactly when the set says the parse succeeds; exe
reads [esi+0x40] inline where ours calls CRes::GetDemands -- GetDemands
add_stub'ed BOTH sides (inline_ok, default ret = the planted demand
count); ours' CSingleLock Lock/Unlock virtual
calls go through a planted fake CCriticalSection vtable at field_20 to
shared STUB_PAGE vstubs (c405e00 pattern), inline_ok (deliberate
deviation).

Not compared / not driven:
- ours' lock/unlock calls (deliberate deviation, src/CResCell.cpp).
- Parse's real body (BAM decode) -- the stub's m_bParsed store is the
  contract under test (Demand's re-check after Parse).
- CRes::Demand's real body -- stubbed; its return value is compared.
Sets: cdm-skip, cdm-reparse, cdm-fresh-ok, cdm-parse-fail,
cdm-null-skip, cdm-null-parse.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCell::Demand',
    'short': 'ResCell::Demand',
    'exe': 0x77F4E0,
    'ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x82,
    'members': ('field_40', 'm_bParsed'),
    'field_mapped': False,
    'extra': {
        'dem_orig': 0x77E390,           # frozen: CRes::Demand
        'dem_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'pars_orig': 0x77F940,          # frozen: CResCell::Parse(void*)
        'pars_ours': ('map', '?Parse@CResCell@@QAEHPAX@Z'),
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

    # ours' unconstructed embedded CCriticalSection: fake vtable ->
    # shared Lock/Unlock vstubs.  exe never touches field_20 here.
    m.uc.mem_write(this + off['field_20'], struct.pack('<I', critvt))
    m.uc.mem_write(critvt + 0x04, struct.pack('<I', LOCKV))
    m.uc.mem_write(critvt + 0x08, struct.pack('<I', UNLOCKV))
    m.uc.mem_write(critvt + 0x0C, struct.pack('<I', LOCKV))
    m.uc.mem_write(critvt + 0x14, struct.pack('<I', UNLOCKV))

    m.add_stub({'name': 'CRes::Demand', 'kind': 'code',
                'addr': addrs['dem_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': pdata}})
    m.add_stub({'name': 'CResCell::Parse', 'kind': 'code',
                'addr': addrs['pars_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'action': 'store_this',
                'stores': [(off['m_bParsed'], 4, 1)] if inp['parse_ok'] else [],
                'ret': pdata if inp['parse_ok'] else 0})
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


def S(parsed, demands, parse_ok, pdata=True):
    return {'parsed': parsed, 'demands': demands, 'parse_ok': parse_ok,
            'pdata': pdata}


SETS = {
    'cdm-skip': S(1, 2, False),
    'cdm-reparse': S(1, 1, True),
    'cdm-fresh-ok': S(0, 1, True),
    'cdm-parse-fail': S(0, 2, False),
    'cdm-null-skip': S(1, 2, False, pdata=False),
    'cdm-null-parse': S(0, 1, False, pdata=False),
}
