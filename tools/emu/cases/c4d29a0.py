"""0x4D29A0 CUIPanel::SetInactiveRender(BOOL b) -- store the flag on the
panel, then fan it out to every control through the virtual
CUIControlBase::SetInactiveRender slot (+0x60).

Exe listing (annotate 0x4D29A0, 18 instrs): mov [ecx+0x10a], arg
(m_bInactiveRender); walk head [ecx+8] (m_lControls head dword; the
CTypedPtrList base sits at panel+4); per node control = [node+8],
vptr = [control], push arg, call [vptr+0x60]; esi = [esi] next; ret 4.
Ours (0x817670 disasm) is instruction-for-instruction the same shape --
same store offset, same walk, same vcall slot -- so the case runs with
one SHARED vstub at STUB_PAGE+0x60 planted into a fake control vtable
(both sides call the identical planted address; c405e00 pattern).  The
vstub is action-less (default ret 0) so the compared lane is the call
list: receiver + arg must match per control, in walk order.  Panel
offsets resolve live from the build PDB ours-side (m_lControls,
m_bInactiveRender); exe side uses the frozen listing literals 8/0x10a.
Sets cover one control with flag set, two controls with flag clear,
three controls (loop advance twice), and an empty list; 'void' return.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::SetInactiveRender',
    'short': 'CUIPanel::SetInactiveRender',
    'exe': 0x4D29A0,
    'ours': '?SetInactiveRender@CUIPanel@@QAEXH@Z',
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x118,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO

    ids = inp['ids']
    b = inp['b']
    this = blk_alloc(0x118)
    vt = blk_alloc(0x100)
    nodes = [blk_alloc(12) for _ in ids]
    ctrls = [blk_alloc(0x40) for _ in ids]
    barg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x118,
                [('b', barg, 4, 'val')])
    m.uc.mem_write(barg, struct.pack('<I', b))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_off = (layout.our_offsets(pdb, 'CUIPanel')['m_lControls'][0]
                    + 4)
        flag_off = layout.our_offsets(pdb, 'CUIPanel')[
            'm_bInactiveRender'][0]
    else:
        head_off, flag_off = 8, 0x10A

    # fake control vtable: slot +0x60 is the shared SetInactiveRender
    # vstub; every control points at it so [ctrl] -> vcall resolves to
    # the same planted address on both sides.
    m.uc.mem_write(vt + 0x60, struct.pack('<I', STUB_PAGE + 0x60))
    chain = nodes + [0]
    for i, (node, ctrl) in enumerate(zip(nodes, ctrls)):
        m.uc.mem_write(ctrl, struct.pack('<I', vt))
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0, ctrl))
    m.uc.mem_write(this + flag_off, struct.pack('<I', 0))
    m.uc.mem_write(this + head_off,
                   struct.pack('<I', nodes[0] if nodes else 0))

    m.add_stub({'name': 'CUIControlBase::SetInactiveRender',
                'kind': 'code', 'addr': STUB_PAGE + 0x60,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    return m


SETS = {
    # one control, flag set
    'one-true': dict(ids=[0x11], b=1),
    # two controls, flag clear
    'two-false': dict(ids=[1, 2], b=0),
    # three controls: the walk advances two nodes
    'three-true': dict(ids=[3, 4, 5], b=1),
    # empty list: store happens, no vcalls
    'empty': dict(ids=[], b=1),
}
