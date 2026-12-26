"""0x4FB4B0 CMessageContainerItems::~CMessageContainerItems (emu case)

Evidence docs/evidence/4FB4B0.md: thiscall, no args, sizeof 0x12
(pack(2)); non-owning container view -- NULLs each m_pItems[i] for
i < m_nItems, frees the array, leaves the CItem objects alive.

Shape (exe 0x4FB4B0 vs ours ??1CMessageContainerItems@@UAE@XZ
0x66F730 via iwd2r.map):
- both sides store the derived vtbl first (exe 0x4FB4B9 0x84d4a0,
  ours 0x66F738 0xc6766c) and end with the BASE CMessage vtbl
  (exe inlines 0x4FB4EA 0x847b40; ours tail-jmps 0x66F76E into the
  real base dtor, which stores ours' base vtbl).  Two image-range +0
  stores per side, all zapped by vptr_norm -- same shape, so plain
  EQUAL is reachable here (unlike the ctor, where ours' out-of-line
  base call adds one extra store).
- NULLing loop over word [this+0xC] items: exe walks unsigned
  (0x4FB4C6 and ecx,0xffff / jbe / jb), ours signed
  (0x66F747 movsx / jge / jl) -- identical for every in-scope count
  (0..0x7fff); negative/0x8000+ counts are out of comparison scope,
  same note as the ctor's size math.
- free: exe `push [esi+0xe]; call 0x7fc984; add esp,4` (1-arg cdecl
  operator delete).  ours `push 4; push [edi+0xe]; call 0x404b88
  (ILT -> ??3@YAXPAXI@Z); add esp,8` -- VC7 sized delete.  Both
  stubs are declared 1-arg (nargs 1, pop 0): ours' stub reads only
  the first stack dword (the pointer), its own `add esp, 8` cleans
  the size it pushed, so both sides record the same
  ('operator delete', [m_pItems]) call record.  The dropped size is
  static (sizeof(CItem*) == 4); the pointer itself is compared via
  the mask and transitively by the NULLing-loop writes, which read
  the same [this+0xe] field.
- m_pItems seeded with the same deterministic blk_alloc address on
  both sides, slots seeded nonzero (0x20000000+i) so every NULLing
  write changes visible bytes; m_nItems at +0xC both sides (same
  layout the ctor used, exe frozen, ours pdb-resolved there).

Sets: plain (3 items), one (1), empty (count 0, array NON-NULL ->
no loop, delete still called), zero-null (count 0, m_pItems NULL ->
no loop, no delete; the state the ctor guarantees for count 0).
Vacuity: the count flips loop iterations 3/1/0/0 and zero-null flips
the delete call off -- visible with --verbose (calls 1/1, 0/0).

returns 'void': the dtor's EAX is not part of the contract.
"""

import struct

CASE = {
    'name': 'CMessageContainerItems::~CMessageContainerItems',
    'short': 'dtor: NULL items loop + free array, non-owning',
    'exe': 0x4fb4b0,
    'ours': ('map', '??1CMessageContainerItems@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageContainerItems',
    'this_size': 0x12,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'del_orig': 0x7fc984,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pack = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    cnt = inp['count']
    arr = 0 if inp['items_null'] else blk_alloc(max(4, 4 * cnt))
    m.uc.mem_write(this + 0xC, pack('<H', cnt))   # m_nItems (SHORT)
    m.uc.mem_write(this + 0xE, pack('<I', arr))   # m_pItems (CItem**)
    for i in range(cnt):
        m.uc.mem_write(arr + 4 * i, pack('<I', 0x20000000 + i))
    m.add_stub({'name': 'operator delete', 'kind': 'func',
                'addr': addrs['del_' + side], 'conv': 'cdecl', 'nargs': 1,
                'pop': 0, 'arg_masks': [None], 'default': {'ret': 0}})
    return m


SETS = {
    'plain': dict(count=3, items_null=False),
    'one': dict(count=1, items_null=False),
    'empty': dict(count=0, items_null=False),
    'zero-null': dict(count=0, items_null=True),
}
