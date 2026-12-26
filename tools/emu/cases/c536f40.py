"""0x536F40 CProjectile::CompressTime(DWORD) -- despawn a finished projectile.

Exe (docs/evidence/536F40.md): the timescale gate loads two image bytes
(0x84EC0C = 15 msec/sec, 0x84EC0D = 60 sec/min, imul = 900) and compares
deltaTime UNSIGNED (0x536f55, ja) -- anything <= 900 first runs the
CUtil::UtilAssert block: four pushes (NULL text, cond 0x8ab284, file
0x8ad03c, line 0x279b), call 0x780C00, then `add esp,0x10` at 0x536f71
(cdecl, caller-cleans) and FALLS THROUGH into the join point 0x536f74
(which doubles as the ja target).  Then the despawn chain: g_pBaldurChitin
0x8CF6DC -> game at +0x1C54 -> CGameObjectArray at game+0x372C (lea ecx),
m_id from this+0x5C, THREAD_ASYNCH byte 0x851873 (=0), and Delete
0x59A530(m_id, THREAD_ASYNCH, NULL, INFINITE=0xffffffff) -- callee pops
16.  If the result equals the SUCCESS byte 0x85186C (=0) the projectile
deletes itself through its own vtable slot 0 (mov eax,[esi]; push 1; call
[eax] -- the deleting dtor, flag 1).  eax is zeroed unconditionally, so
the visible return is always FALSE; `ret 4`.

Ours (src/CProjectile.cpp, ?CompressTime@CProjectile@@UAEEI@Z at 0x6beae0)
has the same shape: same timescale bytes (0xc79850/51), same unsigned
compare, same chain -- ours goes through the real accessors
CBaldurChitin::GetObjectGame (0x48d420, `mov eax,[ecx+0x1c54]`) and the
+0x372C GOA accessor (0x6392b0, `lea eax,[ecx+0x372c]`), offsets identical
to the exe's inlined constants; same Delete arguments (ILT 0x40ab1e),
SUCCESS static 0xc58af4 compared byte-wide, same slot-0 delete dispatch
(0x6beb2b..31).

Known divergence, exercised by the assert sets: ours declares
`__declspec(noreturn) CUtil::UtilAssert` (src/CUtil.h:12), so ours' call
site is `call 0x4069ec; int3` (0x6beb4b..50, no stack cleanup) while the
exe's call site cleans the cdecl args and continues into the despawn chain
(0x536f6c call, 0x536f71 add esp,0x10, join 0x536f74).  With UtilAssert
stubbed as a returning cdecl call on both sides the assert sets run the
whole chain after the assert on the exe side but trap on the int3 on ours.

Symmetric plumbing stubs:
- CGameObjectArray::Delete strict and compared with all four stack
  arguments pinned exactly (m_id 0x1234abcd, THREAD_ASYNCH 0, NULL,
  INFINITE 0xffffffff) -- the record is the proof of the argument order;
  the scripted return drives the SUCCESS branch per set.
- CUtil::UtilAssert strict-present on both sides with all four arguments
  masked: the line number (exe 0x279b vs ours' own __LINE__) and the
  file/cond string pointers differ per side by construction; the record
  proves whether the assert fired at all.
- the deleting dtor behind the planted vtable slot 0, hook at STUB_PAGE,
  flag argument pinned to 1; the planted vtable is the only dispatch this
  body reads (CompressTime itself is slot 0x2C, called directly here).

Sets cover: pass + Delete SUCCESS (dtor fires), pass + Delete failure (no
dtor), and the assert boundary (dt 900 = the imul product, dt 0) crossed
with both Delete outcomes.  Every set must end eax=0 (always FALSE).
"""

import struct

CASE = {
    'name': 'CProjectile::CompressTime',
    'short': 'CProjectile-CompressTime',
    'exe': 0x536F40,
    'ours': ('map', '?CompressTime@CProjectile@@UAEEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x400,   # c51e9b0 precedent for the base-class block
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,   # slot 0 of the planted vtable is read on the
                          # SUCCESS path, so the fixture owns the vptr
    'returns': 'void',
    'extra': {
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# m_id read from this+0x5C and passed to Delete on both sides
MID = 0x1234ABCD


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vt = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4000)
    goa = blk_alloc(0x40)
    dt_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('deltaTime', dt_cell, 4, 'val')])

    dtor_hook = STUB_PAGE + 0x00

    # this fixture: vtable with slot 0 = deleting dtor hook (the SUCCESS
    # path's call [eax]); slots 1..3 are never touched; m_id at +0x5C
    m.uc.mem_write(vt, struct.pack('<4I', dtor_hook, 0, 0, 0))
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(this + 0x5C, struct.pack('<I', MID))

    # g_pBaldurChitin -> +0x1C54 game -> game+0x372C CGameObjectArray
    # (offsets identical on both sides: exe inlined at 0x536f74/7a, ours
    # in the real accessors 0x48d420 / 0x6392b0)
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))
    m.uc.mem_write(game + 0x372C, struct.pack('<I', goa))

    m.uc.mem_write(dt_cell, struct.pack('<I', inp['dt']))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # strict, compared: the Delete call (args pinned, scripted result
    # drives the SUCCESS branch), the UtilAssert presence (args masked --
    # line numbers and string pointers differ per side), and the slot-0
    # deleting dtor (flag pinned to 1)
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0xFFFFFFFF] * 4,
                'default': {'ret': inp['del_ret']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::~CProjectile (deleting, slot 0)',
                'kind': 'code', 'addr': dtor_hook, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0xFFFFFFFF],
                'default': {'ret': 0}})
    return m


SETS = {
    # over the gate: Delete succeeds -> deleting dtor fires
    's01-del': dict(dt=901, del_ret=0x0),
    # over the gate: Delete fails -> no dtor, still returns FALSE
    's02-nodel': dict(dt=5000, del_ret=0x5EC0),
    # boundary: dt == the 15*60 product -> assert fires, then SUCCESS
    's03-assert-del': dict(dt=900, del_ret=0x0),
    # dt 0 -> assert fires, Delete fails
    's04-assert-nodel': dict(dt=0, del_ret=0x5EC0),
}
