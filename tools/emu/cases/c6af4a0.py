"""0x6AF4A0 CGameAnimationTypeMonsterOld::NewSupport(USHORT) -- static cdecl.

Pure branch logic on animationID & 0xF00 then & 0xF (exe 0x6AF4A0-0x6AF59C,
jump tables 0x6AF5A0/0x6AF5B0/0x6AF5C8/0x6AF5DC all landing on the FALSE
exit 0x6AF522). Returns FALSE (0) or TRUE (1) in EAX; no memory writes,
no calls.

Sets walk every animation group 0x000-0xF00 with nibbles 0-6 (the exe's
largest FALSE range is 0-5), so each group's FALSE/TRUE boundary is hit
from both sides. Groups 0x200 (0-3), 0x300 (no case, TRUE) and 0xB00
(0-5) were wrong in ours before this case: animations 0x7310/0x7321 then
fell through to the MonsterOld constructor's assert (exe 0x6AE9D7).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterOld::NewSupport',
    'short': 'MonsterOld::NewSupport',
    'exe': 0x6AF4A0,
    'ours': ('map', '?NewSupport@CGameAnimationTypeMonsterOld@@SAHG@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 16,                             # cdecl: dummy, never read
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses on both sides
    this = blk_alloc(16)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 16,
                [('animationID', arg, 4, 'val')])
    m.set_arg('animationID', 0, struct.pack('<I', inp['id']))
    return m


SETS = {f'id-{0x7000 | g << 8 | n:04x}': dict(id=0x7000 | g << 8 | n)
        for g in range(16) for n in range(7)}
