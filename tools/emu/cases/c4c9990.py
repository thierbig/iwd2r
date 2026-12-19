"""0x4C9990 CGameSpawning::~CGameSpawning -- empty derived destructor.

exe 0x4C9990 (thiscall, void): the source body is empty, so MSVC inlined
the base CGameObject::~CGameObject here:
  * store the CGameObject vtable 0x8486b0 at this+0
  * call CGameObject::RemoveFromArea (0x4C7F60) with this
  * destroy the CAIObjectType CString at this+0x20 (0x7FCC1A)
  * ret

Ours (??1CGameSpawning@@UAE@XZ, 0x59FD90): the empty override stores its
own CGameSpawning vtable 0xc58ff8 at this+0 and tail-jumps to the real
CGameObject::~CGameObject (0x595700), which stores the CGameObject vtable
0xc5846c again, calls CGameObject::RemoveFromArea (0x596110) and the
CAIObjectType/CString destructor at this+0x20 (??1CString@@QAE@XZ,
0x900B50 through the CAIObjectType thunk).  The extra vptr store (two
4-byte stores vs the exe's one, same final value) is the only write-seq
difference; vptr_norm zeroes both own-image vtable values.

Stubs (same names both sides, receiver compared):
  * CGameObject::RemoveFromArea -- thiscall no stack args
  * CString::~CString (exe CString_Destruct) -- thiscall on this+0x20
Both return immediately so the fixture isolates this destructor's call
contract and no base/member state is touched.

Returns 'void' -- eax differs (the exe leaves the SEH cleanup load; ours a
member-dtor result).
"""

import struct

CASE = {
    'name': 'CGameSpawning::~CGameSpawning',
    'short': 'CGameSpawning::dtor',
    'exe': 0x4C9990,
    'ours': ('map', '??1CGameSpawning@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameSpawning',
    'this_size': 0x158,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'remove_orig': 0x4C7F60,
        'remove_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['remove_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-dtor': dict(),
}
