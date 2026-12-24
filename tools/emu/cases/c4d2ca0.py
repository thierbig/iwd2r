"""0x4D2CA0 CUIPanel::GetControl(DWORD nID) -- walk m_lControls and hand
back the control whose m_nID matches, NULL on miss.

Exe listing (annotate 0x4D2CA0, 13 instrs): head = [this+8]
(m_lControls head dword; the CTypedPtrList base sits at panel+4), loop
node.next at +0 / control at node+8, compare [control+0xa] (m_nID)
against the arg; hit -> mov eax, control, miss -> xor eax,eax; ret 4.
Ours (0x8166a0 disasm) walks the identical shape inline -- the compare
is at [ecx+0xa] too -- so the case runs with ZERO stubs (Task-208
tripwire: any callee shows up as a call DIFF).  Control offsets resolve
live from the build PDB ours-side (m_nID); exe side is the frozen
listing literal 0xa.  Sets cover hit-first, hit-second (loop advance),
and miss on both a populated and an empty list; 'ptr' return.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::GetControl',
    'short': 'CUIPanel::GetControl',
    'exe': 0x4D2CA0,
    'ours': '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z',
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x118,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    ids = inp['ids']
    this = blk_alloc(0x118)
    nodes = [blk_alloc(12) for _ in ids]
    ctrls = [blk_alloc(0x20) for _ in ids]
    want = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x118,
                [('nID', want, 4, 'val')])
    m.uc.mem_write(want, struct.pack('<I', inp['want']))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_off = (layout.our_offsets(pdb, 'CUIPanel')['m_lControls'][0]
                    + 4)
        id_off = layout.our_offsets(pdb, 'CUIControlBase')['m_nID'][0]
    else:
        head_off, id_off = 8, 0xA

    for node, ctrl, cid in zip(nodes, ctrls, ids):
        m.uc.mem_write(ctrl + id_off, struct.pack('<I', cid))
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0, ctrls[i]))
    m.uc.mem_write(this + head_off,
                   struct.pack('<I', nodes[0] if nodes else 0))
    return m


SETS = {
    # single control, direct hit
    'hit-first': dict(ids=[0x1234], want=0x1234),
    # two controls, the walk advances one node before matching
    'hit-second': dict(ids=[1, 2], want=2),
    # populated list, no id matches
    'miss': dict(ids=[1, 2], want=0xBEEF),
    # empty list: head NULL, straight xor eax,eax
    'empty': dict(ids=[], want=7),
}
