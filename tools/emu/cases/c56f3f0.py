"""0x56F3F0 CProjectileArea::Render(pArea, pVidMode, a3) -- vtable slot 0x4C thunk.

Evidence docs/evidence/56F3F0.md: 43 vtable callers (0x84F210..0x850C50
rows of the CProjectile-family vtables), one callee.  The exe bytes at
0x56F3F0 are NOT a jmp thunk: `mov eax,[esp+0xC]` / `mov edx,[esp+8]` /
`push eax` / `mov eax,[esp+8]` / `push edx` / `push eax` /
`call 0x578480` -- it re-pushes the three stack args right-to-left,
passes `this` through ECX untouched, and `ret 0xC` after the call.
Ours is the same re-push wrapper (src/CProjectileArea.cpp:124, port
comment // 0x56F3F0; callee body ours ?Render@CProjectileSingleTarget@@
in the build map, exe 0x578480 per the evidence Callees list).

Nothing in the thunk dereferences `this` or either pointer, so
CProjectileSingleTarget::Render is stubbed on both sides (conv
thiscall, nargs 3, pop 12) and the comparison is the recorded call --
same `this` block address (BLK_PTR reset) and the same three dword
args -- plus the clean return.  The args ride in 4-byte 'val' blocks so
no PE-side constant is involved.

Returns 'void' -- `void Render(CGameArea*, CVidMode*, int)` (the
evidence decompile returns nothing; EAX after the stub is stub
residue).
"""

import struct

CASE = {
    'name': 'Projectile_Render',
    'short': 'Projectile::Render thunk',
    'exe': 0x56F3F0,
    'ours': 'CProjectileArea::Render',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {'r_orig': 0x578480,
              'r_ours': ('map', 'CProjectileSingleTarget::Render')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same addresses on both sides
    this = blk_alloc(8)
    area = blk_alloc(4)
    vid = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('pArea', area, 4, 'val'), ('pVidMode', vid, 4, 'val'),
                 ('a3', a3, 4, 'val')])
    m.set_arg('pArea', 0, struct.pack('<i', inp['area']))
    m.set_arg('pVidMode', 0, struct.pack('<i', inp['vid']))
    m.set_arg('a3', 0, struct.pack('<i', inp['a3']))
    m.add_stub({'name': 'CProjectileSingleTarget::Render', 'kind': 'code',
                'addr': addrs['r_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-typical':   dict(area=0x11110001, vid=0x22220002, a3=1),
    'set2-nulls':     dict(area=0, vid=0, a3=0),
    'set3-negatives': dict(area=-1, vid=-2, a3=-3),
    'set4-edges':     dict(area=0x7FFFFFFF, vid=-0x80000000, a3=-0x80000000),
}
