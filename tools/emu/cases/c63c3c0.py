"""0x63C3C0 CUIManager::KillCapture() -> void.

Exe: [ecx+0x14] (m_pFocusedControl) non-NULL: call its [vtable+0xc]
(KillFocus), then store NULL to it.

Every other vtable slot of the control trips under a different name.
"""

import struct

CASE = {
    'name': 'CUIManager::KillCapture',
    'short': 'KillCapture',
    'exe': 0x63C3C0,
    'ours': ('map', '?KillCapture@CUIManager@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0x100,
    'members': ('m_pFocusedControl',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    control = blk_alloc(0x40)
    vt = blk_alloc(0x100)
    off = ctx['off'][side]['m_pFocusedControl']
    kill, trip = STUB_PAGE + 0x400, STUB_PAGE + 0x440
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100, [])
    m.uc.mem_write(vt, struct.pack('<I', trip) * 0x40)
    m.uc.mem_write(vt + 0xC, struct.pack('<I', kill))
    m.uc.mem_write(control, struct.pack('<I', vt))
    m.uc.mem_write(this + off, struct.pack('<I', control if inp['focus'] else 0))

    def killfocus(mach, raw):
        # the pointer is still set while KillFocus runs
        focus = struct.unpack('<I', mach.uc.mem_read(this + off, 4))[0]
        return 0, [mach._norm(raw[0]), mach._norm(focus)]
    m.add_stub({'name': 'CUIControlBase::KillFocus', 'kind': 'code',
                'addr': kill, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': killfocus})
    m.add_stub({'name': 'unhooked vtable slot', 'kind': 'code',
                'addr': trip, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    return m


SETS = {
    'focused': {'focus': 1},
    'none': {'focus': 0},
}
