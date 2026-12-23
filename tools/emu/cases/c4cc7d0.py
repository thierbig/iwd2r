"""0x4CC7D0 CGameTiledObject::~CGameTiledObject -- two guarded pointer
deletes followed by the CGameAIBase base destructor.

exe 0x4CC7D0 (thiscall, void):
  * store the CGameAIBase vtable 0x84C700 at this+0
  * if (m_pPrimarySearch [+0x5A4] != NULL) operator delete(ptr) 0x7FC984
  * if (m_pSecondarySearch [+0x5AA] != NULL) operator delete(ptr) 0x7FC984
  * CGameAIBase::~CGameAIBase (0x44D160) on this

Ours (??1CGameTiledObject@@UAE@XZ, 0x615AF0): stores its own vtable
0xC5BF30, then for each non-NULL pointer calls the MSVC2022 sized scalar
delete ??3@YAXPAXI@Z(ptr, 8) (0x404B33 thunk -> 0xB9C163), then tail-jumps
to CGameAIBase::~CGameAIBase (??1CGameAIBase@@UAE@XZ, 0x4BDE10).

The exe passes one stack arg (the pointer) to the unsized operator delete;
ours passes two (pointer, element size 8).  Both stubs read two stack args
with arg_masks [None, 0]: on the exe the ghost second slot is the saved
ESI (= 0 from the zeroed entry register), on ours it is 8; masked to 0 they
compare equal, while arg0 (the deleted pointer) is compared at full width.
The pointers are deterministic blk blocks, identical addresses on both
sides.

Boolean sets sweep primary only / secondary only / both / none so every
guard arm of both pointers fires.  vptr_norm zeroes the own-image vtable
store at this+0; one store each, same position and order.

Returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameTiledObject::~CGameTiledObject',
    'short': 'CGameTiledObject::dtor',
    'exe': 0x4CC7D0,
    'ours': ('map', '??1CGameTiledObject@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameTiledObject',
    'this_size': 0x5E8,
    'members': ('m_pPrimarySearch', 'm_pSecondarySearch'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'base_orig': 0x44D160,
        'base_ours': ('map', '??1CGameAIBase@@UAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    p1 = blk_alloc(8)
    p2 = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    m.set_this(off['m_pPrimarySearch'],
               struct.pack('<I', p1 if inp['primary'] else 0))
    m.set_this(off['m_pSecondarySearch'],
               struct.pack('<I', p2 if inp['secondary'] else 0))
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [None, 0],
                'action': 'free'})
    m.add_stub({'name': 'CGameAIBase::~CGameAIBase', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-none': dict(primary=False, secondary=False),
    'set2-primary-only': dict(primary=True, secondary=False),
    'set3-secondary-only': dict(primary=False, secondary=True),
    'set4-both': dict(primary=True, secondary=True),
}
