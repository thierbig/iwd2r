"""0x4D4510 CUIManager::OnKeyDown(SHORT nKey) -- three data gates then one
virtual dispatch.

Exe listing (0x4D4510, 16 instrs): cmp [this+0x00],0 (m_bHidden BOOL
dword) -> jne fail; ecx = [this+0x14] (m_pFocusedControl) -> test/je
fail; cmp byte [this+0x2c],2 (m_nCaptureType == KEYBOARD == 2,
CUIManager.cpp:22) -> jne fail; then mov edx,[esp+4]; mov
eax,[ecx]; push edx; call [eax+0x2c] -- vtable slot 0x2c is OnKeyDown
(CUIControlBase.h:36, ours documents the same slot) -- mov eax,1; ret 4.
Fail tail: xor eax,eax; ret 4.  Both images DISCARD the callee return
(exe stores constant 1 after the call), so the sensitivity proof is the
gate matrix itself: each set flips exactly one gate field and the call
list shows the vstub appearing/disappearing.

Fixture: the focused control is a fake blob whose vptr points at a fake
vtable; slot 0x2c holds the shared KEYV vstub (same STUB_PAGE address
both images, one Machine stub table per side; c405e00 vstub pattern).
nKey is SHORT: the vstub masks arg0 at 0xFFFF (VC6 pushes sub-dword
params with dead high-word garbage, Task 165).  Manager member offsets
resolve live from the build PDB ours-side; exe side is the frozen
listing literals.  Zero comparisons on any callee return value.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIManager::OnKeyDown',
    'short': 'onkeydown',
    'exe': 0x4D4510,
    'ours': '?OnKeyDown@CUIManager@@QAEHF@Z',
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0x40,
    'members': ('m_bHidden', 'm_pFocusedControl', 'm_nCaptureType'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    # exe members are frozen listing offsets; ours resolves from the
    # build PDB (LIVE OURS OFFSETS rule).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        lay = layout.our_offsets(pdb, 'CUIManager')
        off_hidden = lay['m_bHidden'][0]
        off_focus = lay['m_pFocusedControl'][0]
        off_cap = lay['m_nCaptureType'][0]
    else:
        off_hidden, off_focus, off_cap = 0x00, 0x14, 0x2C

    KEYV = STUB_PAGE + 0x100

    this = blk_alloc(0x40)
    ctrl = blk_alloc(8)
    vt = blk_alloc(0x40)
    keycell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nKey', keycell, 4, 'val')])
    m.uc.mem_write(keycell, struct.pack('<I', inp['key'] & 0xFFFFFFFF))

    # Focused control: vptr -> fake vtable, OnKeyDown slot 0x2c -> KEYV.
    m.uc.mem_write(vt + 0x2C, struct.pack('<I', KEYV))
    m.uc.mem_write(ctrl, struct.pack('<I', vt))

    focus = 0 if inp.get('nofocus') else ctrl
    m.uc.mem_write(this + off_hidden, struct.pack('<I', inp['hidden']))
    m.uc.mem_write(this + off_focus, struct.pack('<I', focus))
    m.uc.mem_write(this + off_cap, bytes([inp['cap'] & 0xFF]))

    # Virtual callee vstub.  ret discarded by both callers; arg0 masked
    # at SHORT width.  Registered on both sides at the same KEYV.
    m.add_stub({'name': 'CUIControlBase::OnKeyDown(vstub)',
                'kind': 'code', 'addr': KEYV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0xFFFF],
                'default': {'ret': 0}})

    return m


SETS = {
    # every gate open: the vstub fires with the masked key
    'pass': dict(hidden=0, cap=2, key=0x1A5),
    # m_bHidden set: early FALSE, no virtual call
    'hidden': dict(hidden=1, cap=2, key=0x1A5),
    # m_pFocusedControl NULL: early FALSE, no virtual call
    'nofocus': dict(hidden=0, cap=2, key=0x1A5, nofocus=1),
    # m_nCaptureType != KEYBOARD: early FALSE, no virtual call
    'wrongcap': dict(hidden=0, cap=1, key=0x1A5),
}
