"""0x6D44E0 CGameAnimationTypeCharacterOld::NewSupport(USHORT) -- static cdecl.

Pure branch logic on animationID & 0xF00 then & 0xF (exe 0x6D44E0-0x6D45E4,
jump tables 0x6D45E8/0x6D4600/0x6D4618/0x6D4630/0x6D4648). Returns FALSE (0)
or TRUE (1) in EAX; no memory writes or calls except the four assert arms.

The exe starts with `and ecx,0xFFFF` (0x6D44E4) and `and eax,0xF00`
(0x6D44EC), so the high nibble is masked off before the group switch. The
factory (0x6A1800) passes the full 0x5xxx/0x6xxx id. The case sweeps every
group 0x000-0xF00 with nibbles 0-6 (the 112-set template of c6af4a0) under
BOTH factory high nibbles: `id-6xxx` is the 0x6000 half (old-style character
ids) and `mask-5xxx` is the 0x5000 half. Every set exercises the mask: the
unfixed switch(animationID) matched none of the 0x5xxx/0x6xxx ids, so group
0x400 nibbles 0/2/3/4/5 returned TRUE instead of FALSE and the assert arms
(groups 0x000-0x300 nibble 6) never fired.

Groups 0x000-0x300 return TRUE for nibbles 0-5 and call UtilAssert for 6-15
(exe lines 0x5306/0x5338/0x536a/0x539c = 21254/21304/21354/21404); the
stub is noreturn on both sides (CUtil.h declares UtilAssert __declspec
(noreturn)), matching the c5dbc80 fix-3 contract, with the per-image line/
file/expr args masked and pText compared. Group 0x300 nibble 6 is the
assert boundary; group 0x400 nibbles 0/2/3/4/5 return FALSE and nibble 1
returns TRUE (table 0x6D4630: 0x6D45B4 vs 0x6D45DF); groups 0x500-0xF00
have no case and return TRUE.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::NewSupport',
    'short': 'CharacterOld::NewSupport',
    'exe': 0x6D44E0,
    'ours': ('map', '?NewSupport@CGameAnimationTypeCharacterOld@@SAHG@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 16,                             # cdecl: dummy, never read
    'members': (),
    'field_mapped': False,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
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
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    return m


SETS = {}
for g in range(16):
    for n in range(7):
        sid = 0x6000 | g << 8 | n
        SETS[f'id-{sid:04x}'] = dict(id=sid)
for g in range(16):
    for n in range(7):
        sid = 0x5000 | g << 8 | n
        SETS[f'mask-{sid:04x}'] = dict(id=sid)
