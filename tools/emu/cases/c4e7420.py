"""emu case 0x4E7420 CSelectiveBonusList::GetBonus(const CAIObjectType&).

exe (listing /tmp/task202/4E7420.txt, 0x4E7420..0x4E7457, 29 instrs):
inline CPtrList walk from [this+4] (this == ecx), node
{pNext@0, pPrev@4, data@8} with data = CSelectiveBonus* (0x40 bytes,
m_type CAIObjectType @0, m_bonus LONG @0x3C).  Per node:
`push 0; push 0; push edi; mov ecx,ebx; call 0x40AFE0`
(CAIObjectType::OfType(this=arg type, other=&pBonus->m_type, FALSE,
FALSE) -- thiscall, callee pops the 3 stack args) @0x4E743C,
`test al,al; jne` hit @0x4E7443.  Hit: `mov eax,[edi+0x3C]` (m_bonus)
@0x4E7451, `ret 4`.  Miss/empty: `xor eax,eax; ret 4` @0x4E744B.

ours (?GetBonus@CSelectiveBonusList@@QAEHABVCAIObjectType@@@Z
0x61CF80, src/CImmunities.cpp:307): identical shape -- same walk,
same 3-arg call through ILT 0x401DB6 -> ?OfType@CAIObjectType@@
QBEHABV1@HH@Z 0x474830, `test eax,eax`, same hit/miss tails.

Fixture doctrine (c403fb0): OfType is the out-of-scope contract --
its mask logic is another function -- stubbed under one shared name
on BOTH sides, rets scripted per set to flip the scan (found-first /
found-second / none).  The arg `type` and the node data blocks are
never read (OfType stubbed, m_type content untouched); only the
POINTER identity of &pBonus->m_type (= data + 0) is compared, which
matches because both sides allocate at identical pool offsets.  The
m_bonus LONG at +0x3C is read directly by both images, so it carries
distinctive values incl. negative / LONG-max to prove the 32-bit
signed return path.

Sets: found at the first node; found at the second (first OfType
call FALSE); extreme m_bonus (-1, 0x7FFFFFFF) found at second; no
match (all OfType FALSE); empty list (zero calls, returns 0).
"""

import struct

CASE = {
    'name': 'CSelectiveBonusList::GetBonus',
    'short': 'CSelectiveBonusList-GetBonus',
    'exe': 0x4E7420,
    'ours': ('map', '?GetBonus@CSelectiveBonusList@@QAEHABVCAIObjectType@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',   # LONG, raw 32-bit compare (covers -1 / 0x7FFFFFFF)
    'extra': {
        'oftype_orig': 0x40AFE0,  # exe CAIObjectType::OfType (direct call)
        'oftype_ours': ('map', '?OfType@CAIObjectType@@QBEHABV1@HH@Z'),
    },
}

THIS_SIZE = 0x10
BONUS_SIZE = 0x40
TYPE_SIZE = 0x40
BONUS_OFF = 0x3C          # exe m_bonus load 0x4E7451


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    arg = blk_alloc(TYPE_SIZE)           # const CAIObjectType& (never read)
    d1 = blk_alloc(BONUS_SIZE)
    d2 = blk_alloc(BONUS_SIZE)
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('type', arg, TYPE_SIZE, 'ref')])

    nodes = [(n1, d1, inp['b1']), (n2, d2, inp['b2'])][:inp['n']]
    for i, (node, data, bonus) in enumerate(nodes):
        nxt = nodes[i + 1][0] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, data))
        m.uc.mem_write(data + BONUS_OFF, struct.pack('<i', bonus))
    head = nodes[0][0] if nodes else 0
    m.uc.mem_write(this + 4, struct.pack('<II', head, 0))

    which = 'orig' if side == 'orig' else 'ours'
    m.add_stub({'name': 'CAIObjectType::OfType',
                'addr': addrs['oftype_' + which], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'ret': 0}, 'rets': list(inp['rets'])})
    return m


SETS = {
    'first':  dict(n=2, b1=3, b2=0x2B, rets=[1]),
    'second': dict(n=2, b1=3, b2=0x2B, rets=[0, 1]),
    'extreme': dict(n=2, b1=-1, b2=0x7FFFFFFF, rets=[0, 1]),
    'none':   dict(n=2, b1=1, b2=2, rets=[]),
    'empty0': dict(n=0, b1=0, b2=0, rets=[]),
}
