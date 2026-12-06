"""0x402940 CResBinary::Demand() -- demand the resource and latch the
payload pointer.

exe (docs/evidence/402940.md): 0x402944 call CRes::Demand -> pData eax;
[esi+0x54] != 0 and GetDemands() > 1 -> return pData untouched; else
pData != 0 latches [esi+0x50] = pData+4 then [esi+0x54] = 1; returns
NULL when 0x54 is still 0 after that.  ours src/CResBinary.cpp:14
(marker 0x402940); ours ?Demand@CResBinary@@QAEPAXXZ keeps both callee
boundaries real (Demand 0x6e8ff0, GetDemands 0x6e9220 in this build,
reached through the 0x40ba5f / 0x411ef0 incremental-link jmps).

Callees:
  CRes::Demand -- STUBBED both sides (exe 0x77E390 / ours the map
    symbol): the real bodies walk g_pChitin->cDimm->Demand, the BIFC
    decompression path and CCriticalSection locks, none of which exist
    under the emulator.  The stub returns the per-set payload pointer
    (a preseeded heap block, compared as heap+off through 'ptr') or
    NULL for the miss sets.
  CRes::GetDemands -- runs REAL on both sides (exe 0x77E550 / ours
    ?GetDemands@CRes@@QAEHXZ: `mov eax,[this+0x40]; ret` on both), the
    call recorded per side with add_watch under one name.

Layout: this seeded through ctx['off'][side] (exe offsets from the
src/CRes.h + src/CResBinary.h comments, ours live from the build PDB;
they agree: CRes 0x50 bytes + field_50/field_54).  field_50 is
pre-seeded with the 0xDEADC0DE sentinel so the shared-earlyout sets
prove it is left untouched.  Known compiler deviation, accepted: ours
stores field_54 (0x6e95b4) BEFORE field_50 (0x6e95bb), the exe writes
0x50 (0x402965) then 0x54 (0x402968) -- same final memory, so these
sets land as EQUAL(state) (write-seq order only).

Undriven arms, by design: none -- every exe branch above is driven
(the je 0x40295E both ways, the jg 0x40297B both ways, both pData
polarities, the final je 0x402976 both ways).
"""

import struct

CASE = {
    'name': 'CResBinary::Demand',
    'short': 'CResBinary::Demand',
    'exe': 0x402940,
    'ours': ('map', '?Demand@CResBinary@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResBinary',
    'this_size': 0x58,
    'members': ('field_40', 'field_50', 'field_54'),
    'field_mapped': False,
    'extra': {
        'cd_orig': 0x77E390,
        'cd_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'gd_orig': 0x77E550,
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(0x58, ctx['our_end'])
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    m.set_this(off['field_50'], struct.pack('<I', inp['f50']))
    m.set_this(off['field_54'], struct.pack('<i', inp['f54']))
    m.set_this(off['field_40'], struct.pack('<i', inp['f40']))

    payload = 0
    if inp['demand']:
        payload = m.preseed_heap(0x24, bytes(range(0x24)), 0)

    m.add_stub({'name': 'CRes::Demand', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': payload}})
    m.add_watch({'name': 'CRes::GetDemands', 'addr': addrs['gd_' + side],
                 'conv': 'thiscall', 'nargs': 0})
    return m


W = dict(f50=0xDEADC0DE, f54=0, f40=0, demand=True)

SETS = {
    # field_54 0 + demand hit: the full latch (0x50 = payload+4, 0x54=1),
    # GetDemands never called.
    'hit-first-latch': dict(W),
    # field_54 0 + demand miss: no latch, return NULL.
    'null-first': dict(W, demand=False),
    # Already latched with demands 2: earlyout at 0x40295C -- field_50
    # keeps the 0xDEADC0DE sentinel, return pData.
    'shared-demands2': dict(W, f54=1, f40=2),
    # demands INT_MAX: same earlyout through the signed > compare.
    'shared-demands-max': dict(W, f54=1, f40=0x7FFFFFFF),
    # Latched but demands 1: NOT > 1, falls through and re-latches from
    # the new payload.
    'demands1-relatch': dict(W, f54=1, f40=1, f50=0x11111111),
    # demands -1 (negative edge): -1 > 1 false -> re-latch arm.
    'demands-negative': dict(W, f54=1, f40=-1, f50=0x11111111),
    # pData NULL while field_54 stays 1 (no overwrite possible): the
    # function still returns pData, i.e. NULL, through the 0x402974 arm.
    'nulldata-latched': dict(W, f54=1, f40=1, demand=False),
}
