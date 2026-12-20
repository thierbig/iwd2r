"""0x4025D0 CResGame::Demand() -> void* -- demand + one-shot GAME parse.

exe decode (0x4025d0 listing, this=ebp): call CRes::Demand 0x77e390
0x4025d4 (ebx = pData); if [this+0x50] (m_bParsed) == 0 skip the
GetDemands gate, else call CRes::GetDemands 0x77e550 0x4025e4 and
`cmp eax,1 / jg 0x402659` skips the parse when demands > 1.  Parse
(INLINED): pData == NULL -> 0x40264b; [pData] != "GAME" 0x454d4147 ->
0x40264b; 8-byte `repe cmpsd` x2 against "GAMEV2.2" 0x8a64a8 /
"GAMEV2.1" 0x8a649c / "GAMEV2.0" 0x8a6490 / "GAMEV9.1" 0x8a6484 ->
match sets [this+0x50] = 1 @0x402644; then !m_bParsed -> pop/xor
eax/ret (NULL) else return pData.

Ours (?Demand@CResGame@@QAEPAXXZ, map-resolved; src CResGame.cpp):
same shape; our Parse is a real static callee but its body compiles to
the same inline compares (constant-size memcmp is compiler-inlined).

Stubbed compared both sides: CRes::Demand (returns the planted pData
-- real body walks g_pChitin->cDimm, un-plantable) and
CRes::GetDemands (returns the set's demand count).  No other stubs:
exe's version compares are inline `repe cmpsd`, ours' constant-size
memcmp calls are compiler-inlined (no memcmp IAT entry in our build;
c4022e0 precedent).  Data block allocated FIRST so both sides' stub
rets reference the same bump address.

Sets cover: each of the four accepted version strings fresh (m_bParsed
0), the !m_bParsed short-circuit with demands 5, the demands > 1 skip,
the demands == 1 boundary re-parse, bad magic fresh (NULL result) and
with the flag already set (flag KEPT -- returns pData), and pData NULL
with demands == 1 (NULL result).
"""

import struct

CASE = {
    'name': 'CResGame::Demand',
    'short': 'CResGame::Demand',
    'exe': 0x4025D0,
    'ours': ('map', '?Demand@CResGame@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResGame',
    'this_size': 0x60,
    'members': ('m_bParsed',),
    'field_mapped': True,
    'extra': {'demand_orig': 0x77E390,       # CRes::Demand
              'getdem_orig': 0x77E550,       # CRes::GetDemands
              'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
              'getdem_ours': ('map', '?GetDemands@CRes@@QAEHXZ')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # Data block FIRST: identical bump address on both sides, so the
    # CRes::Demand stub can return the same pointer value.
    data = blk_alloc(0x10)
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    m.uc.mem_write(data, inp['magic'])
    off = ctx['off'][side]
    m.set_this(off['m_bParsed'], struct.pack('<I', inp['parsed']))

    # -- compared on both sides --
    m.add_stub({'name': 'CRes::Demand', 'kind': 'code',
                'addr': addrs['demand_orig'] if side == 'orig'
                else addrs['demand_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': data if inp['data']
                                              else 0}})
    m.add_stub({'name': 'CRes::GetDemands', 'kind': 'code',
                'addr': addrs['getdem_orig'] if side == 'orig'
                else addrs['getdem_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['demands']}})
    return m


def _s(magic, parsed=0, demands=0, data=1):
    return dict(magic=magic, parsed=parsed, demands=demands, data=data)


V22 = b'GAMEV2.2\x00'
V21 = b'GAMEV2.1\x00'
V20 = b'GAMEV2.0\x00'
V91 = b'GAMEV9.1\x00'
BAD = b'GAMXV2.2\x00'

SETS = {
    'set1-v22-fresh':       _s(V22),
    'set2-v21-fresh':       _s(V21),
    'set3-v20-fresh':       _s(V20),
    'set4-v91-shortcircuit': _s(V91, demands=5),
    'set5-skip-demands2':   _s(V22, parsed=1, demands=2),
    'set6-reparse-demands1': _s(V22, parsed=1, demands=1),
    'set7-bad-magic-null':  _s(BAD),
    'set8-bad-magic-kept':  _s(BAD, parsed=1, demands=1),
    'set9-null-data':       _s(b'\0' * 8, parsed=0, demands=1, data=0),
}
