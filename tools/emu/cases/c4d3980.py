"""0x4D3980 CUIPanel::SetActive(BOOL) - differential emu case.

Exe shape (objdump 0x4D3980-0x4D39A6):
  edi = arg [esp+0xC] (bActive); [this+0xF4] (m_bActive) = edi
  esi = [this+0x8] (m_lControls head); walk HEAD-first with GetNext:
    per iter: ecx = [pos+8] (node->data = control); eax = [ecx] (vt);
    next pos = [pos] (node->pNext)
    push edi; call [vt+0x04] SetActive - thiscall, callee pops the
    one stack arg (pop 4); the forward value edi is the compared lane
  ret 4 (eax never set - void)

Ours (src/CUIPanel.h:36 / src/CUIPanel.cpp) is the same store +
head-walk shape through the compat CTypedPtrList (runs real on the
planted layout, c552590 precedent).

Fixture: panel 0x12A zero-seeded with initial m_bActive = act (0), the
embedded list planted with 0/1/2 controls, each control behind a fake
CUIControlBase vtable (+0x04 SetActive, slot order frozen in
CUIControlBase.h and verified identical to the exe); the bActive
argument pushed by value from a val arg block.  walk-both pins the
head-first direction through call-list order (ctl1 then ctl2).

'void': the exe never touches eax, so only the store (this write
lane), stub args and sequence are compared.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::SetActive(BOOL)',
    'short': 'CUIPanel::SetActive: store + head walk forwarding',
    'exe': 0x4D3980,
    'ours': ('map', '?SetActive@CUIPanel@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}

# Fake CUIControlBase vtable vstubs (0x61000200 = c4d2cc0 stub page).
SETA = 0x61000210
ISOV = 0x61000214
MMV = 0x61000218
LBV = 0x6100021C
DCV = 0x61000220
RBV = 0x61000224


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    panel = blk_alloc(CASE['this_size'])
    ctl1 = blk_alloc(0x40)
    ctl2 = blk_alloc(0x40)
    cvt = blk_alloc(0x40)
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    ab = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', panel, CASE['this_size'],
                [('bactive', ab, 4, 'val')])

    bact = inp.get('bact', 1)
    act = inp.get('act', 0)
    nctl = inp.get('nctl', 2)

    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        cp = our_offsets(pdb, 'CUIPanel')
        p_act = cp['m_bActive'][0]
    else:
        p_act = 0xF4

    m.set_this(0, b'\x00' * CASE['this_size'])
    m.uc.mem_write(panel + p_act, struct.pack('<I', act))

    nctl_list = {0: (0, 0), 1: (n1, n1), 2: (n1, n2)}[nctl]
    m.uc.mem_write(panel + 8, struct.pack('<I', nctl_list[0]))
    m.uc.mem_write(panel + 0xC, struct.pack('<I', nctl_list[1]))
    m.uc.mem_write(panel + 0x10, struct.pack('<I', nctl))
    m.uc.mem_write(n1, struct.pack('<III', n2 if nctl == 2 else 0, 0, ctl1))
    m.uc.mem_write(n2, struct.pack('<III', 0, n1, ctl2))

    for ctl in (ctl1, ctl2):
        m.uc.mem_write(ctl, struct.pack('<I', cvt))
    for off, val in ((0x04, SETA), (0x08, ISOV), (0x14, MMV),
                     (0x18, LBV), (0x20, DCV), (0x24, RBV)):
        m.uc.mem_write(cvt + off, struct.pack('<I', val))
    m.uc.mem_write(ab, struct.pack('<I', bact))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CUIControlBase::SetActive', 'kind': 'code',
                'addr': SETA, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 0}})
    return m


SETS = {
    # No controls: the store is the whole observable.
    'empty':      dict(nctl=0),
    # One control forwarded the new value.
    'single':     dict(nctl=1),
    # Two controls, call order ctl1 -> ctl2 pins the HEAD-first walk.
    'walk-both':  dict(),
    # Deactivation path forwards 0.
    'deactivate': dict(bact=0, nctl=1),
    # Non-0/1 BOOL value keeps the arg lane honest.
    'arg-0x55':   dict(bact=0x55, nctl=1),
}
