"""0x4026B0 CResStore::Demand() -- demand the STOR resource, parse, latch.

exe (0x4026B0): call CRes::Demand -> pData; `!m_bParsed ||` short-circuits
the GetDemands call when [esi+0x50] is 0 (je 0x4026CE before 0x77E550),
else GetDemands() > 1 jumps straight to the return-pData tail.  The parse
walk is inlined in the exe (0x4026D2-0x4026EB): NULL pData skips it,
header[0] must be 0x524F5453 ("STOR") or 0x4F4F5453 ("STOO") and
header[1] must be 0x302E3956 ("V9.0"), then [esi+0x50] = 1.  Final test:
m_bParsed != 0 returns pData, else NULL.  ours src/CResStore.cpp:15 keeps
the same short-circuit and the same signature compares, but calls Parse
out-of-line (?Parse@CResStore@@QAEHPAX@Z) where the exe inlined it.

Callees:
  CRes::Demand -- STUBBED both sides (exe 0x77E390 / ours the map
    symbol): the real bodies walk g_pChitin->cDimm->Demand and the BIFC
    decompression path, none of which exist under the emulator.  The stub
    returns the per-set payload pointer (a preseeded heap block holding
    the 8-byte header, compared as heap+off through 'ptr') or NULL for
    the miss sets.
  CRes::GetDemands -- runs REAL on both sides (exe 0x77E550 / ours the
    map symbol: `mov eax,[this+0x40]; ret` on both), recorded per side
    with add_watch under one name; never called in the m_bParsed=0 sets
    (both sides short-circuit identically).
  CResStore::Parse -- ours-only frame (exe inlined it): watched real with
    inline_ok so the unequal frame nesting leaves the compared streams;
    it runs our real signature walk over the same preseeded header.

Layout: this seeded through ctx['off'][side] (exe offsets from the
src/CRes.h + src/CResStore.h comments -- m_bParsed at 0x50, demands at
0x40; ours live from the build PDB).  Every set drives Parse or proves
the earlyout: signature hit (STOR), second signature (STOO), signature
miss, version miss, NULL pData unparsed and parsed, the GetDemands > 1
earlyout at 2 / INT_MAX, and the re-parse arm at demands 1 / -1.
"""

import struct

CASE = {
    'name': 'CResStore::Demand',
    'short': 'Demand',
    'exe': 0x4026B0,
    'ours': ('map', '?Demand@CResStore@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResStore',
    'this_size': 0x54,           # m_bParsed annotated at 0x0050
    'members': ('field_40', 'm_bParsed'),
    'field_mapped': False,
    'extra': {
        'cd_orig': 0x77E390,
        'cd_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'gd_orig': 0x77E550,
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
        'parse_ours': ('map', '?Parse@CResStore@@QAEHPAX@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    m.set_this(off['m_bParsed'], struct.pack('<i', inp['f50']))
    m.set_this(off['field_40'], struct.pack('<i', inp['f40']))

    payload = 0
    if inp['hdr'] is not None:
        payload = m.preseed_heap(8, inp['hdr'], 0)

    m.add_stub({'name': 'CRes::Demand', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': payload}})
    m.add_watch({'name': 'CRes::GetDemands', 'addr': addrs['gd_' + side],
                 'conv': 'thiscall', 'nargs': 0})
    if side == 'ours':
        m.add_watch({'name': 'CResStore::Parse',
                     'addr': addrs['parse_ours'], 'conv': 'thiscall',
                     'nargs': 1, 'inline_ok': True})
    return m


HDR = dict(stor=b'STORV9.0', stoo=b'STOOV9.0', badsig=b'XXXXV9.0',
           badver=b'STORV1.0')

SETS = {
    # m_bParsed 0 + STOR header: full parse, latch 0x50=1, return pData.
    'parse-hit-stor': dict(f50=0, f40=0, hdr=HDR['stor']),
    # Second accepted signature: same latch through the STOO compare.
    'parse-hit-stoo': dict(f50=0, f40=0, hdr=HDR['stoo']),
    # Signature miss: m_bParsed stays 0 -> return NULL.
    'parse-miss-sig': dict(f50=0, f40=0, hdr=HDR['badsig']),
    # STOR but wrong version: m_bParsed stays 0 -> return NULL.
    'parse-miss-ver': dict(f50=0, f40=0, hdr=HDR['badver']),
    # NULL pData while unparsed: Parse's NULL earlyout -> return NULL.
    'nulldata-unparsed': dict(f50=0, f40=0, hdr=None),
    # Already parsed, demands 2: GetDemands > 1 earlyout -- m_bParsed and
    # the payload header are never touched.
    'parsed-demands2': dict(f50=1, f40=2, hdr=HDR['badsig']),
    # demands INT_MAX: same earlyout through the signed > compare.
    'parsed-demands-max': dict(f50=1, f40=0x7FFFFFFF, hdr=None),
    # Parsed but demands 1: NOT > 1, falls through and re-parses the
    # (good) payload.
    'parsed-demands1-relatch': dict(f50=1, f40=1, hdr=HDR['stor']),
    # demands -1: negative edge, same re-parse arm.
    'parsed-demands-negative': dict(f50=1, f40=-1, hdr=HDR['stor']),
    # NULL pData while parsed=1 and demands 1: Parse leaves m_bParsed at
    # 1, the function still returns pData, i.e. NULL, through the final
    # test's not-taken arm.
    'nulldata-parsed': dict(f50=1, f40=1, hdr=None),
}
