"""0x4D45E0 CUIManager::InvalidateRect(const CRect* rect) -- walk the
panel list and forward the rect to every panel.

Exe listing (0x4D45E0, 22 instrs, end 0x4D4611): three independent null
guards -- `mov eax,[ecx+4] / test` (m_bInitialized), `mov eax,[ecx+0x18]
/test` (field_18), `mov esi,[ecx+0xb2] / test` (m_lPanels head; CPtrList
head at list+4 = 0xAE+4, i.e. GetHeadPosition INLINED) -- any null jumps
to the shared tail 0x4d4610 (pop esi / ret 4).  Walk loop 0x4d45fe:
`mov eax,esi / mov ecx,[eax+8] / mov esi,[esi] / push edi / call
0x4d3810 / test esi,esi / jne 0x4d45fe` -- MFC CPtrList node {pNext@0,
pPrev@4, data@8}: data (panel this) into ecx for the thiscall, next into
esi as loop cursor, rect arg re-pushed each iteration, callee
CUIPanel::InvalidateRect.  The callee return is DISCARDED (void).

Ours (src/CUIManager.cpp:431) shapes identically: m_bInitialized gate,
field_18 gate, then m_lPanels.GetHeadPosition()/GetNext(pos) through the
instantiated compat CTypedPtrList (runs REAL code on the planted node
chain, same {next@0,prev@4,data@8} node) forwarding
pPanel->InvalidateRect(rect).  Both sides' CUIPanel::InvalidateRect are
STUBBED (internals out of scope for this row): exe stub at the literal
callee 0x4D3810, ours stub at the map symbol.  Manager member offsets
resolve live from the build PDB ours-side (m_bInitialized, field_18,
m_lPanels); exe side uses the frozen listing literals 0x04/0x18/0xB2.
The rect blob contents are never dereferenced by the function under test
and the callee args are not compared (arg_masks None), so the blob only
needs to exist at a stable pushed address.  The callee return is void on
both images, so the sensitivity proof is the gate matrix plus the call
count: each gate set plants the OTHER gates live (2 panels) and the call
list collapses to zero calls.

Sets cover the full gate matrix (each set flips exactly one gate),
the empty-list guard, and walk-order/count stress at five panels.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIManager::InvalidateRect',
    'short': 'CUIManager::InvalidateRect',
    'exe': 0x4D45E0,
    'ours': '?InvalidateRect@CUIManager@@QAEXPBVCRect@@@Z',
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': (),
    'field_mapped': False,
    'extra': {
        'inv_orig': 0x4D3810,
        'inv_ours': ('map', '?InvalidateRect@CUIPanel@@QAEXPBVCRect@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO

    panels = inp['panels']
    this = blk_alloc(CASE['this_size'])
    rect = blk_alloc(16)
    nodes = [blk_alloc(12) for _ in panels]
    pblobs = [blk_alloc(8) for _ in panels]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('rect', rect, 16, 'ref')])
    # CRect blob (left/top/right/bottom) -- written after Machine exists
    # because _build prezeroes every arg block.
    m.uc.mem_write(rect, struct.pack('<4i', 11, 22, 333, 444))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CUIManager')
        init_off = off['m_bInitialized'][0]
        f18_off = off['field_18'][0]
        head_off = off['m_lPanels'][0] + 4
    else:
        init_off, f18_off, head_off = 0x04, 0x18, 0xB2

    chain = nodes + [0]
    for i, (node, blob) in enumerate(zip(nodes, pblobs)):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0, blob))
    m.uc.mem_write(this + init_off, struct.pack('<I', inp['init']))
    m.uc.mem_write(this + f18_off, struct.pack('<I', inp['f18'] & 0xFFFFFFFF))
    head = nodes[0] if panels else 0
    m.uc.mem_write(this + head_off, struct.pack('<I', head))

    inv = addrs['inv_orig'] if side != 'ours' else addrs['inv_ours']
    m.add_stub({'name': 'CUIPanel::InvalidateRect',
                'kind': 'code', 'addr': inv,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    return m


SETS = {
    # full pass: both gates live, two panels walked in order
    'pass-two-panels': dict(init=1, f18=7, panels=[1, 2]),
    # m_bInitialized == 0: first gate, no calls
    'not-initialized': dict(init=0, f18=7, panels=[1, 2]),
    # field_18 == 0: second gate, no calls
    'field18-zero': dict(init=1, f18=0, panels=[1, 2]),
    # empty list: head null -- exe's third guard / GetHeadPosition NULL
    'empty-list': dict(init=1, f18=7, panels=[]),
    # walk order and count stress: five panels, one forwarded rect each
    'five-panels': dict(init=1, f18=-3, panels=[1, 2, 3, 4, 5]),
}
