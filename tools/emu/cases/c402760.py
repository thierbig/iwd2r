"""0x402760 CResDLG::Demand() -- demand the DLG resource, parse, latch.

Clone of c4026b0 (CResStore::Demand) with the DLG offsets walked: the exe
(0x402760) has the identical `!m_bParsed ||` short-circuit around
GetDemands (je 0x40277E before 0x77E550), the inlined parse walk accepts
one signature -- header[0] == 0x20474C44 ("DLG ") and header[1] ==
0x302E3156 ("V1.0", 0x402782-0x402793) -- then latches [esi+0x50] = 1,
and the final test returns pData or NULL.  ours src/CResDLG.cpp:15 keeps
the same compares but calls Parse out-of-line
(?Parse@CResDLG@@QAEHPAX@Z) where the exe inlined it.

Callees (same treatment as c4026b0):
  CRes::Demand -- STUBBED both sides (exe 0x77E390 / ours the map
    symbol): the real bodies walk g_pChitin->cDimm->Demand, absent under
    the emulator.  Returns the per-set preseeded 8-byte header block or
    NULL for the miss sets.
  CRes::GetDemands -- runs REAL on both sides (exe 0x77E550 / ours the
    map symbol), add_watch under one name; never called in the
    m_bParsed=0 sets (both sides short-circuit identically).
  CResDLG::Parse -- ours-only frame (exe inlined it): watched real with
    inline_ok so the unequal frame nesting leaves the compared streams.

Layout: this seeded through ctx['off'][side] (exe offsets from the
src/CRes.h + src/CResDLG.h comments -- m_bParsed 0x50, demands 0x40;
ours live from the build PDB).  Sets drive every exe branch: signature
hit, signature miss, version miss, NULL pData unparsed and parsed, the
GetDemands > 1 earlyout at 2 / INT_MAX, and the re-parse arm at
demands 1 / -1.
"""

import struct

CASE = {
    'name': 'CResDLG::Demand',
    'short': 'Demand',
    'exe': 0x402760,
    'ours': ('map', '?Demand@CResDLG@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResDLG',
    'this_size': 0x54,           # m_bParsed annotated at 0x0050
    'members': ('field_40', 'm_bParsed'),
    'field_mapped': False,
    'extra': {
        'cd_orig': 0x77E390,
        'cd_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'gd_orig': 0x77E550,
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
        'parse_ours': ('map', '?Parse@CResDLG@@QAEHPAX@Z'),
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
        m.add_watch({'name': 'CResDLG::Parse',
                     'addr': addrs['parse_ours'], 'conv': 'thiscall',
                     'nargs': 1, 'inline_ok': True})
    return m


SETS = {
    # m_bParsed 0 + "DLG " V1.0 header: full parse, latch 0x50=1, return.
    'parse-hit': dict(f50=0, f40=0, hdr=b'DLG V1.0'),
    # Signature miss: m_bParsed stays 0 -> return NULL.
    'parse-miss-sig': dict(f50=0, f40=0, hdr=b'XXXXV1.0'),
    # "DLG " but wrong version: m_bParsed stays 0 -> return NULL.
    'parse-miss-ver': dict(f50=0, f40=0, hdr=b'DLG V2.0'),
    # NULL pData while unparsed: Parse's NULL earlyout -> return NULL.
    'nulldata-unparsed': dict(f50=0, f40=0, hdr=None),
    # Already parsed, demands 2: GetDemands > 1 earlyout -- m_bParsed and
    # the payload header are never touched (bad header planted to prove
    # Parse never ran).
    'parsed-demands2': dict(f50=1, f40=2, hdr=b'XXXXV1.0'),
    # demands INT_MAX: same earlyout through the signed > compare.
    'parsed-demands-max': dict(f50=1, f40=0x7FFFFFFF, hdr=None),
    # Parsed but demands 1: NOT > 1, falls through and re-parses the
    # (good) payload.
    'parsed-demands1-relatch': dict(f50=1, f40=1, hdr=b'DLG V1.0'),
    # demands -1: negative edge, same re-parse arm.
    'parsed-demands-negative': dict(f50=1, f40=-1, hdr=b'DLG V1.0'),
    # NULL pData while parsed=1 and demands 1: Parse leaves m_bParsed at
    # 1, the function still returns pData, i.e. NULL, through the final
    # test's not-taken arm.
    'nulldata-parsed': dict(f50=1, f40=1, hdr=None),
}
