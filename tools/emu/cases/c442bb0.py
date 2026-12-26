"""0x442BB0 CChatBuffer::~CChatBuffer vs ours ??1CChatBuffer@@QAE@XZ.

VC6 thiscall dtor of a CObList-derived chat buffer (no own members).
Layout: vt +0 / head +4 / tail +8 / count +0xC / free +0x10 / blocks
+0x14, size 0x18 (CPtrList shape, row-10 precedent).  Node = 12-byte
{next, prev, value} where value = heap CString object (sizeof 4,
single m_pchData - ours' sized delete(ptr, 4) says so).  Both sides:

  1. walk the chain from head +4: per node value(+8); when non-null,
     destroy the CString then delete it (exe 0x442bde-f5: value
     [esi+8], je-skip on null, CString_Destruct 0x7fcc1a thiscall
     ecx=value, plain operator delete 0x7fc984; ours 0x49a7a0-b6:
     same je-skip @0x49a7a3, CString dtor via ILT 0x420266 ->
     ??1CString@@QAE@XZ, then SIZED ??3@YAXPAXI@Z(ptr, 4) -- sized
     vs plain is allocator signature traffic, noop-stubbed)
  2. empty the list: exe RemoveAll 0x7fb278 REAL @0x442bfe (zeroes
     head/tail/count/free/blocks, frees nodes via the Plex chain,
     NULL-safe at blocks=0); ours FULLY INLINES it 0x49a7c0-dd (walks
     the chain freeing 0xc nodes individually, zeroes only
     head/tail/count)
  3. base teardown: exe ~CObList 0x7fb298 REAL @0x442c0d (vtable
     store 0x85f9a0 zapped + idempotent second RemoveAll over
     already-zero cells); exe dtor itself stores NO vtable.  ours
     re-zeroes the same cells and stores derived 0xc498a8 then base
     0xc49894 markers at +0 (both image-span, zapped)

Fixtures: this = 0x18 blk zero-seeded, then seeded like a live list
(head/tail/count per set; free/blocks stay 0 so exe's extra
zero-stores land on equal cells and the Plex walk is NULL-safe).
Node chain {next, 0, value}; value = 4-byte CString blk whose
content is never read (both dtors noop-stubbed).

Stubs (both sides, inline_ok noop, paired names): 'CString dtor' -
exe 0x7FCC1A thiscall / ours ??1CString@@QAE@XZ thiscall (would free
the buffer unless it is the shared empty string - allocator leaf,
per row-10 precedent the deletes are noop); 'operator delete' - exe
0x7FC984 plain cdecl 1-arg / ours ??3@YAXPAXI@Z sized 2-arg.  Counts
not comparable (exe frees nodes via the Plex chain which stays 0
here, ours frees values AND nodes).  RemoveAll and ~CObList run REAL
exe-side (their state effects ARE the comparison); ours inlines the
equivalents.

EQUAL(state), not EQUAL: all vtable stores zap; ours' extra
zero-re-stores hit cells exe already zeroed.
"""

CASE = {
    'name': 'CChatBuffer::~CChatBuffer',
    'short': 'ChatBuffer dtor: destroy CStrings, empty the list',
    'exe': 0x442BB0,
    'ours': ('map', '??1CChatBuffer@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'cstrdt_ours': ('map', '??1CString@@QAE@XZ'),
        'gdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x18)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18, [])

    if side == 'ours':
        cstrdt = addrs['cstrdt_ours']
        gdel = addrs['gdel_ours']
        gdel_nargs = 2
    else:
        cstrdt = 0x7FCC1A
        gdel = 0x7FC984
        gdel_nargs = 1

    # 'CString dtor' + 'operator delete' - inline_ok noop both sides,
    # paired names so calls_eq sees the pair
    m.add_stub({
        'name': 'CString dtor',
        'kind': 'code',
        'addr': cstrdt,
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [0],
        'inline_ok': True,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'operator delete',
        'kind': 'code',
        'addr': gdel,
        'conv': 'cdecl',
        'nargs': gdel_nargs,
        'pop': 0,
        'inline_ok': True,
        'default': {'ret': 0},
    })

    n = inp.get('n', 0)
    null_last = inp.get('null_last', False)

    # node chain {next, prev, value}; value = 4-byte CString object blk
    nodes = [blk_alloc(12) for _ in range(n)]
    for i, nd in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else 0
        val = 0 if (null_last and i == n - 1) else blk_alloc(4)
        m.uc.mem_write(nd, pack('<III', nxt, 0, val))
    if n:
        m.uc.mem_write(this + 4, pack('<I', nodes[0]))
        m.uc.mem_write(this + 8, pack('<I', nodes[-1]))
    m.uc.mem_write(this + 0xC, pack('<I', n))
    return m


SETS = {
    'empty': {},
    'one': {'n': 1},
    'two': {'n': 2},
    'null-value': {'n': 1, 'null_last': True},
    'mixed-null': {'n': 2, 'null_last': True},
}
