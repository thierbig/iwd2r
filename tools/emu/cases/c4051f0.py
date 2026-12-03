"""0x4051F0 CMessage::~CMessage -- the scalar deleting destructor.

Vanilla 0x4051F0 (annotate): `test byte ptr [esp+4], 1; push esi; mov
esi, ecx; mov dword ptr [esi], 0x847b40; je skip; push esi; call
0x7fc984 (operator delete); add esp, 4; mov eax, esi; pop esi; ret 4`
-- the base message's complete-dtor body (just the vtable store; the
message has no owning members) INLINED into the deleting entry, the
free gated on the caller's flags bit 0, eax = this.  Ours is the
compiler's deleting destructor for `virtual ~CMessage()` (src/CMessage.h,
body empty at the 0x4051F0 marker in src/CMessage.cpp) -- the exe's
shape is the contract, ours must match whatever MSVC emits.

The operator delete is a real compared call on both sides ('free'
action, NOT inline_ok): exe literal 0x7FC984, ours the map-named
??3@YAXPAX@Z (scalar operator delete -- what a deleting dtor emits).
vptr_norm so each side's own vtable address compares as "a vptr was
stored at offset 0".  thiscall, flags bit tested from the stack dword,
callee pops it (ret 4), returns 'ptr' (mov eax, esi).

Sets cover both flags arms: 0 (no free) and 1 (free of this).
"""

import struct

CASE = {
    'name': 'CMessage::~CMessage',
    'short': 'CMessage::dtor',
    'exe': 0x4051F0,
    'ours': '??_ECMessage@@UAEPAXI@Z',
    'convention': 'thiscall',
    'this_class': 'CMessage',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'del_orig': 0x7FC984,
              'del_ours': ('map', '??3@YAXPAX@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    flags = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('flags', flags, 4, 'val')])
    m.set_arg('flags', 0, struct.pack('<I', inp['flags']))
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    'set1-flags0-no-free': dict(flags=0),
    'set2-flags1-free': dict(flags=1),
}
