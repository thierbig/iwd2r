"""0x4D4000 CUIManager::GetPanel(nID) -- linear scan of m_lPanels by CUIPanel
m_nID.

Exe (listing at docs/evidence/4D4000.md): `mov eax, [ecx+4]` -- m_bInitia-
lized guard, NULL -> return 0; head read inline at [ecx+0xB2] (m_lPanels
0xAE + m_pNodeHead 4), NULL -> return 0; per node: data [node+8], compare
`cmp dword [data+0x20], nID` (CUIPanel::m_nID at 0x20, exe read as a DWORD),
cursor advance `mov ecx, [ecx]` BEFORE the je -- match returns eax = data;
walk falls off the tail to `xor eax, eax`.

Ours (src/CUIManager.cpp GetPanel) is the same body walking through ours'
real out-of-line compat GetHeadPosition/GetNext (?GetHeadPosition@?$CTypedP-
trList@VCPtrList@@PAVCUIPanel@@@@QAEPAU__POSITION@@XZ / ?GetNext@...) on the
planted 7-dword compat list layout (vptr, head, tail, count, free, blocks,
blocksize) -- both run for real, no stubs (Task 203 precedent).  m_nID is
read at ours' live offset via layout.our_offsets (ours' CUIPanel.h pins it
at 0x20 like the exe; the literal is used exe-side only).

No stubs, no calls on either side.  Sets cover: hit-first / hit-second /
miss on a two-panel list, empty list, and the m_bInitialized == 0 early
exit (both sides return 0 with zero panel reads).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIManager::GetPanel(UINT)',
    'short': 'CUIManager::GetPanel',
    'exe': 0x4D4000,
    'ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    script = blk_alloc(CASE['this_size'])
    ids = inp.get('panels', [])
    panels = [blk_alloc(0x40) for _ in ids]
    nodes = [blk_alloc(12) for _ in ids]
    vid = blk_alloc(4)                     # 'val' arg: block holds the dword
    m = Machine(side, pe, addrs[side], 'thiscall', script, CASE['this_size'],
                [('nID', vid, 4, 'val')])
    m.uc.mem_write(vid, struct.pack('<I', inp['nID']))

    # m_bInitialized dword at this+4 (exe reads [ecx+4] as a dword)
    m.uc.mem_write(script + 4, struct.pack('<I', 1 if inp.get('init', 1) else 0))
    # m_lPanels at 0xAE: full compat list layout (vptr, head, tail, count,
    # free, blocks, blocksize) so ours' real GetHeadPosition/GetNext walk it;
    # the exe only ever reads the head at +0xB2
    m.uc.mem_write(script + 0xAE, struct.pack(
        '<7I', 0, nodes[0] if nodes else 0,
        nodes[-1] if nodes else 0, len(nodes), 0, 0, 10))
    for i, panel in enumerate(panels):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, panel))
    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        off, _sz = our_offsets(pdb, 'CUIPanel')['m_nID']
    else:
        off = 0x20
    for panel, nid in zip(panels, ids):
        m.uc.mem_write(panel + off, struct.pack('<I', nid))
    # re-snapshot so the planted list is the initial state
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    # two panels, nID matches the first node -> return panel1
    'two-hit-first': dict(panels=[0x11, 0x22], nID=0x11),
    # nID matches the second node -> one full walk, return panel2
    'two-hit-second': dict(panels=[0x11, 0x22], nID=0x22),
    # miss: walk falls off the tail, return 0
    'miss': dict(panels=[0x11, 0x22], nID=0x33),
    # empty list: head NULL, return 0
    'empty': dict(panels=[], nID=0x11),
    # m_bInitialized == 0 early exit, list planted to prove it is not read
    'not-init': dict(panels=[0x11], nID=0x11, init=0),
}
