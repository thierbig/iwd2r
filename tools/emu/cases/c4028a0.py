"""0x4028A0 CResEffect::Demand -- base Demand, then gate on the EFF V2.0
signature; return the data pointer only once m_bParsed is set.

Vanilla (docs/evidence/4028A0.md): thiscall; calls CRes::Demand 0x77E390
(scripted data pointer / NULL); early return when [this+0x50] != 0 AND
CRes::GetDemands 0x77E550 > 1 (short-circuit: GetDemands only called when
the flag is set); otherwise the INLINED CResEffect::Parse compares the
buffer header little-endian 'EFF ' (0x20464645, 0x4028C2) and 'V2.0'
(0x302E3256, 0x4028CA) and sets [this+0x50] = 1 on a hit; returns the
pointer when the flag is set, else NULL.  Ours (src/CResEffect.cpp):
same structure -- call CRes::Demand, `if (!m_bParsed || GetDemands() <= 1)`
calls the OUTLINED Parse (real ?Parse@CResEffect@@QAEHPAX@Z bytes run),
then `m_bParsed ? pData : NULL`.

KNOWN LAYOUT DRIFT, reported NEEDS-STATE (CRes packing): our compiled
CResEffect keeps m_bParsed at this+0x64 (objdump 0x6ec429
`cmpl $0x0,0x64(%edi)`, Parse 0x6ec47b `movl $0x1,0x64(%ecx)`) while the
exe keeps it at this+0x50 (docs/evidence/4028A0.md; our CResEffect.h
comment says 0050 -- the drift is behind CRes base members, our CRes
compiles 0x14 larger, CCriticalSection-family packing precedent).  The
field is WRITTEN on a signature hit, so the rows-1/2 dual-preseed trick
(read-only m_sourceId +0x72/+0x7C) does not apply: the two sides write
different addresses and the write sequence cannot match.  Reconciliation:
this_size = 0x50 covers the fields both sides share below the flag, so
the exe's +0x50 write and ours' +0x64 write both land outside the state
snapshot; both offsets are preseeded with the same initial flag value so
the branch logic sees identical state, and the drift shows only as a
write-sequence difference -- signature-hit sets land EQUAL(state), all
other sets EQUAL.  Fixing the layout means resizing CRes (base of every
resource class) -- coordinator scope, not a row fix.

Stubbed both sides, NOT inline_ok: CRes::Demand (scripted ret -- the
buffer address or 0) and CRes::GetDemands (scripted ret).  Ours' Parse
runs as real bytes (no stub; its m_bParsed write is the measured
divergence).  Returns 'u32' (the data pointer / NULL).
"""

import struct

CASE = {
    'name': 'CResEffect::Demand',
    'short': 'ResEffect::Demand',
    'exe': 0x4028A0,
    'ours': ('map', '?Demand@CResEffect@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResEffect',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {'demand_orig': 0x77E390,
              'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
              'gd_orig': 0x77E550,
              'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x70)      # flag lives at +0x50 (exe) / +0x64 (ours)
    buf = blk_alloc(0x10)       # resource header stand-in
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x50, [])

    flag = inp.get('parsed', 0)
    # Same initial flag at both offsets (packing drift; see docstring).
    m.uc.mem_write(this + 0x50, struct.pack('<I', flag))
    m.uc.mem_write(this + 0x64, struct.pack('<I', flag))

    data = 0
    if inp['hdr'] is not None:
        m.uc.mem_write(buf + 0, struct.pack('<I', inp['hdr'][0]))
        m.uc.mem_write(buf + 4, struct.pack('<I', inp['hdr'][1]))
        data = buf

    m.add_stub({'name': 'CRes::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': [data]})
    m.add_stub({'name': 'CRes::GetDemands', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': [inp['demands']]})
    return m


EFF = (0x20464645, 0x302E3256)

SETS = {
    'set1-null-buffer':        dict(hdr=None, demands=0, parsed=0),
    'set2-bad-magic':          dict(hdr=(0x12345678, 0x9ABCDEF0), demands=0, parsed=0),
    'set3-valid-magic':        dict(hdr=EFF, demands=0, parsed=0),
    'set4-parsed-demands2':    dict(hdr=None, demands=2, parsed=1),
    'set5-parsed-demands0':    dict(hdr=(0xDEADBEEF, 0), demands=0, parsed=1),
    'set6-demands2-bad-magic': dict(hdr=(0x20464645, 0), demands=2, parsed=0),
    'set7-magic-first-only':   dict(hdr=(EFF[0], 0x12345678), demands=0, parsed=0),
    'set8-magic-second-only':  dict(hdr=(0x12345678, EFF[1]), demands=0, parsed=0),
}
