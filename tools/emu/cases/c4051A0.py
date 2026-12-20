"""0x4051A0 CMessage::MarshalMessage -- pure-virtual base null marshal.

exe decode (0x4051A0-0x4051B4, /tmp/t154/msg.txt): eax=[esp+4]
(pData), ecx=[esp+8] (dwSize), dword [eax]=0 (0x4051A8), dword [ecx]=0
(0x4051AE), `ret 8` (0x4051B4).  `this` (ECX) is never read; the
override is the CMessage base that derived classes replace, so the
observable result is both caller dwords forced to 0/NULL.

Ours (src/CMessage.cpp 10384): *pData = NULL; *dwSize = 0 -- same two
dword stores.  The caller buffers are planted in `this` at +4/+8 (the
m_targetId/m_sourceId slots -- the callee never reads ECX), so the
stores land in the compared this region; set2 poisons `this` 0xAA to
prove both dwords are fully overwritten on both sides.

Returns 'void' (exe pops the 8 stack bytes at 0x4051B4, EAX dead).
"""

import struct

CASE = {
    'name': 'CMessage::MarshalMessage',
    'short': 'Message::MarshalMessage',
    'exe': 0x4051A0,
    'ours': 'CMessage::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {},
}

SETS = {
    'set1-fresh': dict(poison=False),
    'set2-poison': dict(poison=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    this = blk_alloc(0xC)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC,
                [('pData', this + 4, 4, 'val'),
                 ('dwSize', this + 8, 4, 'val')])
    if inp['poison']:
        m.uc.mem_write(this, b'\xaa' * 0xC)
    m.set_arg('pData', 0, struct.pack('<I', this + 4))
    m.set_arg('dwSize', 0, struct.pack('<I', this + 8))
    return m
