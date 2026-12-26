"""emu case 0x4E6FB0 CImmunitiesAIType::OnList(const CAIObjectType&).

exe (listing /tmp/t199/d_4E6FB0.txt, 22 instrs): esi = [ecx+4] = list head;
walk nodes at [esi] (next link at node+0), reading the CAIObjectType* at
node+8; per node: `push 0 / push 0 / push <type*> / mov ecx, <other>` then
`call 0x40AFE0` (CAIObjectType::OfType(this=other, type, 0, 0), 3 stack
args); first TRUE short-circuits to al=1; empty list -> al=0; `ret 4`.

ours (src/CImmunities.cpp:231): same walk calling the OfType overload
(?OfType@CAIObjectType@@QBEHABV1@HH@Z) with the same two extra 0 args.

The walked list is CImmunitiesAIType's CPtrList-of-owned-CAIObjectType*
(list head at this+4, CNode {next, prev, data} -- 0xC bytes per node,
c4e6eb0 fixture).  OfType is stubbed (it is the subject of its own row);
arg_masks compare all three stack args so a short-circuit ordering bug
(wrong arg pushed, or OfType called on the wrong receiver) shows as a
DIFF; the ret drives the compared return value, so flipping cmp across
sets proves both sides short-circuit on the same node.
"""

import struct

CASE = {
    'name': 'CImmunitiesAIType::OnList',
    'short': 'AIType-OnList',
    'exe': 0x4E6FB0,
    'ours': ('map', '?OnList@CImmunitiesAIType@@QAEHABVCAIObjectType@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'oft': 0x40AFE0,
        'oft_ours': ('map', '?OfType@CAIObjectType@@QBEHABV1@HH@Z'),
    },
}

REC = 0x3C  # sizeof CAIObjectType in the exe


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    other = blk_alloc(REC)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('other', other, REC, 'ref')])
    m.uc.mem_write(other, struct.pack('<III', inp['cmp'], 0, 0) + b'\x77' * (REC - 0xC))

    chain = [blk_alloc(0xC) for _ in inp['vals']]
    recs = [blk_alloc(REC) for _ in inp['vals']]
    for node, rec, v in zip(chain, recs, inp['vals']):
        m.uc.mem_write(rec, struct.pack('<III', v, 0, 0) + b'\x88' * (REC - 0xC))
    for i, node in enumerate(chain):
        nxt = chain[i + 1] if i + 1 < len(chain) else 0
        prv = chain[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, recs[i]))
    m.uc.mem_write(this, struct.pack('<IIII', 0, chain[0] if chain else 0,
                                     chain[-1] if chain else 0, len(chain)))
    m.add_stub({'name': 'CAIObjectType::OfType', 'kind': 'code',
                'addr': a('oft'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None],
                'default': {'ret': inp['cmp']}, 'inline_ok': True})
    return m


SETS = {
    # (cmp ret, vals the list holds -- case name says which node should hit)
    'empty0': dict(cmp=0, vals=[]),
    'first1': dict(cmp=1, vals=[7]),
    'second1': dict(cmp=0, vals=[7, 9]),
    'none': dict(cmp=0, vals=[3, 5]),
    'three2': dict(cmp=1, vals=[2, 4, 6]),
}
