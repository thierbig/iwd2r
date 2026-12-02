"""0x68BFD0 CUIPanel::OffsetPosFromOriginal(this, pt)

Evidence docs/evidence/68BFD0.md: hoists pt.y (param_1[1]), then
*(this+0x24) = *(this+0x2c) + *param_1 ; *(this+0x28) = *(this+0x30) +
pt.y -- m_ptOrigin = m_ptBaseOrigin + pt as two dword adds, nothing
else observed.  Ours (src/CUIPanel.h:34): void OffsetPosFromOriginal(
const CPoint& pt) -- the evidence checked the hoist against the C++
read-modify-write order and found no divergence even when pt ALIASES a
member the body writes (both source words are read before either
store); the alias sets here prove that under emulation.

Expected behaviour is the exe's: full-dword coordinate adds with 32-bit
wrap in both directions (set4/set5 push the boundary values through).
Returns 'void'.

Vanilla body: 0x68BFD0 (called from CScreenWorld::OnKeyDown 0x6872D0 at
0x688AC8/0x688B11).  Ours: map name CUIPanel::OffsetPosFromOriginal;
m_ptOrigin / m_ptBaseOrigin offsets come from each side's layout.
"""

import struct


CASE = {
    'name': 'CUIPanel::OffsetPosFromOriginal',
    'short': 'UIPanel::OffsetPosFromOriginal',
    'exe': 0x68BFD0,
    'ours': 'CUIPanel::OffsetPosFromOriginal',
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12C,
    'members': ('m_ptOrigin', 'm_ptBaseOrigin'),
    'field_mapped': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses on both sides
    off = ctx['off'][side]
    this = blk_alloc(0x12C)
    if inp['alias'] is None:
        pt = blk_alloc(8)
    else:                                        # pt overlaps a member this writes
        pt = this + off[inp['alias']]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x12C,
                [('pt', pt, 8, 'ref')])
    m.set_this(off['m_ptOrigin'], struct.pack('<ii', *inp['origin']))
    m.set_this(off['m_ptBaseOrigin'], struct.pack('<ii', *inp['base']))
    m.set_arg('pt', 0, struct.pack('<ii', *inp['pt']))
    return m


# The seeds describe the final memory state: in the alias sets the pt
# seed lands on the aliased member (set6: m_ptOrigin reads (5,7);
# set7: m_ptBaseOrigin IS pt, both seeds agree at (100,200)).
SETS = {
    'set1-zero-offset': dict(origin=(1000, 2000), base=(1000, 2000),
                             pt=(0, 0), alias=None),
    'set2-move':        dict(origin=(0, 0), base=(100, 200),
                             pt=(15, -7), alias=None),
    'set3-negative':    dict(origin=(9, 9), base=(-50, -60),
                             pt=(-5, -6), alias=None),
    'set4-wrap-plus':   dict(origin=(0, 0), base=(0x7FFFFFFF, 0x7FFFFFFF),
                             pt=(1, 1), alias=None),
    'set5-wrap-minus':  dict(origin=(0, 0), base=(-0x80000000, -0x80000000),
                             pt=(-1, -1), alias=None),
    'set6-alias-origin': dict(origin=(5, 7), base=(100, 200),
                              pt=(5, 7), alias='m_ptOrigin'),
    'set7-alias-base':  dict(origin=(0xEE, 0xBE), base=(100, 200),
                             pt=(100, 200), alias='m_ptBaseOrigin'),
}
