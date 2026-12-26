"""0x4D4030 CUIManager::SetCapture(pControl, nType) -- re-seat the capture
focus.

Exe (listing at docs/evidence/4D4030.md): if m_pFocusedControl [ecx+0x14]
non-NULL, call its vtable slot +0xC (KillFocus); then read the two stack
args (pControl [esp+8], BYTE nType low byte of [esp+0xC]), store
[this+0x14] = pControl and byte [this+0x2C] = nType, then call the NEW
control's vtable slot +0x10 (SetFocus) -- pControl is dereferenced
unconditionally (`mov eax, [ecx]`), no NULL guard.  ret 8.

Ours (src/CUIManager.cpp SetCapture) is the same body.  Ours'
CUIControlBase virtual table layout matches the exe slot-for-slot
(src/CUIControlBase.h: KillFocus /* 000C */, SetFocus /* 0010 */), so the
fake vtable planted per side is byte-identical: shared STUB_PAGE stub
addresses written into slots +0xC/+0x10 (vstub pattern, c405e00).  The
stubs fire on the OLD control (KillFocus, receiver = planted
m_pFocusedControl) and the NEW control (SetFocus, receiver = pControl arg);
their receiver values in the compared call list are the routing proof.

this is seeded 0xAA then re-snapshotted after planting m_pFocusedControl,
so the state lane shows exactly the two stores (dword [0x14], byte [0x2C]).

Sets cover: full swap (KillFocus on the old control then SetFocus on the
new one, nType 1) and no old focus (only SetFocus, nType 0).
"""

import struct

CASE = {
    'name': 'CUIManager::SetCapture(CUIControlBase*, BYTE)',
    'short': 'CUIManager::SetCapture',
    'exe': 0x4D4030,
    'ours': ('map', '?SetCapture@CUIManager@@QAEXPAVCUIControlBase@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    KILLV = STUB_PAGE + 0x100
    FOCV = STUB_PAGE + 0x120
    script = blk_alloc(CASE['this_size'])
    ctl_old = blk_alloc(0x20)
    ctl_new = blk_alloc(0x20)
    vctl = blk_alloc(4)                    # 'val' args: blocks hold the values
    vnt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', script, CASE['this_size'],
                [('pControl', vctl, 4, 'val'),
                 ('nType', vnt, 1, 'val')])
    m.uc.mem_write(vctl, struct.pack('<I', ctl_new))
    m.uc.mem_write(vnt, struct.pack('<I', inp['nType']))

    # 0xAA seed proving every byte the body writes; then plant the old
    # focused control and re-snapshot so the state lane shows only the
    # two stores
    m.set_this(0, b'\xAA' * CASE['this_size'])
    if inp.get('has_focus', 1):
        m.uc.mem_write(script + 0x14, struct.pack('<I', ctl_old))
    else:
        m.uc.mem_write(script + 0x14, struct.pack('<I', 0))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # fake CUIControlBase vtables: slots +0xC KillFocus / +0x10 SetFocus,
    # shared stub addresses so both sides call the same stubs
    for ctl in (ctl_old, ctl_new):
        vt = blk_alloc(0x40)
        m.uc.mem_write(ctl, struct.pack('<I', vt))
        m.uc.mem_write(vt + 0x0C, struct.pack('<II', KILLV, FOCV))

    m.add_stub({'name': 'CUIControlBase::KillFocus', 'kind': 'code',
                'addr': KILLV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUIControlBase::SetFocus', 'kind': 'code',
                'addr': FOCV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    return m


SETS = {
    # old focus present: KillFocus(old) then SetFocus(new), byte store 1
    'swap': dict(nType=1, has_focus=1),
    # no old focus: only SetFocus(new), byte store 0
    'no-focus': dict(nType=0, has_focus=0),
}
