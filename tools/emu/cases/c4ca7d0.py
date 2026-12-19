"""0x4CA7D0 CGameStatic::~CGameStatic -- empty derived destructor with a
CVidCell member.

exe 0x4CA7D0 (thiscall, void):
  * CVidCell::~CVidCell on this+0xBA (0x7AD0F0)
  * store the CGameObject vtable 0x8486B0 at this+0
  * CGameObject::RemoveFromArea (0x4C7F60) on this
  * CAIObjectType CString destructor at this+0x20 (0x7FCC1A)

Ours (??1CGameStatic@@UAE@XZ, 0x6134B0): stores its own CGameStatic vtable
0xC5BC78 at this+0, calls CVidCell::~CVidCell (??1CVidCell@@QAE@XZ,
0x81C7C0) on this+0xBA, then tail-jumps to CGameObject::~CGameObject
(0x595700), which stores the CGameObject vtable 0xC5846C, calls
CGameObject::RemoveFromArea (0x596110) and the CAIObjectType/CString
destructor (??1CString@@QAE@XZ, 0x900B50) at this+0x20.

The calls match in order and arguments; ours has one extra vptr store
(2 vs 1) at this+0, normalized by vptr_norm.

Stubs (same names both sides, receiver compared):
  * CVidCell::~CVidCell -- thiscall on this+0xBA (no stack args)
  * CGameObject::RemoveFromArea -- thiscall on this
  * CString::~CString -- thiscall on this+0x20

Returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameStatic::~CGameStatic',
    'short': 'CGameStatic::dtor',
    'exe': 0x4CA7D0,
    'ours': ('map', '??1CGameStatic@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameStatic',
    'this_size': 0x194,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'vid_orig': 0x7AD0F0,
        'vid_ours': ('map', '??1CVidCell@@QAE@XZ'),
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
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['vid_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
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
