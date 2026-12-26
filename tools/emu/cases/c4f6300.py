"""0x4F6300 ~CMessageSpriteUpdate -- teardown dtor.

Vanilla 0x4F6300 (evidence): SEH frame, derived vptr store, then two
conditional deletes -- `if (in_ECX[3]) operator_delete(in_ECX[3])`
(m_pPath at +0xC, through cdecl 0x7FC984) and `if ([this+0x76])
operator_delete(...)` (field_76) -- then the CString_Destruct 0x7FCC1A
of the m_sAreaString member (+0x1C) emitted by the compiler, then the
base CMessage vptr store 0x847B40.  Ours (src/CMessage.cpp:20245) is the
same body: `if (m_pPath) delete m_pPath` (unsized ??3@YAXPAX@Z), the
same field_76 delete, and the compiler-emitted member teardown.  Exe
sizeof is 0x10C (`push 0x10c` at 0x44E191; src/CMessage.h pin).

Symmetric plumbing (the c40dba0 precedent):
- operator delete: exe 0x7FC984 cdecl 1 arg / ours ??3@YAXPAX@Z cdecl
  1 arg (a plain-pointer delete is unsized), action 'free', inline_ok.
- the CString teardown: exe CString_Destruct 0x7FCC1A / ours
  ??1CString@@QAE@XZ, thiscall no-op, inline_ok -- both are allocator
  bookkeeping of the never-touched empty member (m_sAreaString stays
  zero-seeded on both sides), so the case pins the pointer-teardown
  semantics, not the string heap.

vptr_norm is on: both dtors finish by storing their own image's BASE
CMessage vptr (exe 0x847B40, ours its own).  The two pointer slots are
planted after Machine.__init__ and this_init is re-snapshotted, so the
planted pointers are the compared initial state.

Returns 'void' -- dtors have no declared return (memory rule: void
returns for dtors); neither image hands a value back.

Sets cover: both pointers live, first live/second NULL, both NULL (the
pure vptr/string path), second live/first NULL.
"""

import struct

CASE = {
    'name': 'CMessageSpriteUpdate::~CMessageSpriteUpdate',
    'short': 'CMsgSpriteUpdate::dtor',
    'exe': 0x4F6300,
    'ours': 'CMessageSpriteUpdate::~CMessageSpriteUpdate',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAX@Z'),
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # plant the two owned pointers (m_pPath +0xC, field_76 +0x76); the
    # m_sAreaString CString at +0x1C stays zeroed on both sides
    if inp['path'] != 0:
        m.uc.mem_write(this + 0xC, struct.pack('<I', blk_alloc(0x20)))
    if inp['field76'] != 0:
        m.uc.mem_write(this + 0x76, struct.pack('<I', blk_alloc(0x20)))
    # planted pointers are the compared initial state (c40dba0 precedent)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    for spec in (('del_orig', 'del_ours'),):
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs[spec[0] if side == 'orig' else spec[1]],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'free', 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_orig' if side == 'orig' else 'cd_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    return m


SETS = {
    'set1-both-live': dict(path=1, field76=1),
    'set2-path-only': dict(path=1, field76=0),
    'set3-both-null': dict(path=0, field76=0),
    'set4-field76-only': dict(path=0, field76=1),
}
