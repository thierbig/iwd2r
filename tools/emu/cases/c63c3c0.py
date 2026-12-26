"""0x63C3C0 CUIManager::KillCapture

A focused control (+0x14) gets its virtual at slot 0xC (CUIControlBase::
KillFocus) and the pointer is dropped; every slot of the control's vtable has
its own stub name, so another slot would be a difference.
"""
CASE = {
    'name': 'CUIManager::KillCapture',
    'short': 'CUIManager::KillCapture',
    'exe': 0x63C3C0,
    'ours': ('map', '?KillCapture@CUIManager@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xb6,
    'members': ('m_pFocusedControl',),
    'field_mapped': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke, stub
    from machine import STUB_PAGE
    m, addr = make(CASE, side, pe, addrs, ctx,
                   blocks=[('control', 0x10), ('vtable', 0x100)])
    for slot in range(0x40):
        poke(m, addr['vtable'] + 4 * slot, STUB_PAGE + 0x400 + 0x10 * slot)
        stub(m, 'control slot %#x' % (4 * slot), STUB_PAGE + 0x400 + 0x10 * slot,
             'thiscall', 0)
    poke(m, addr['control'], addr['vtable'])
    at = ctx['off'][side]['m_pFocusedControl']
    poke(m, m.this_addr + at, addr['control'] if inp['focused'] else 0)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    'none':    dict(focused=False),
    'focused': dict(focused=True),
}
