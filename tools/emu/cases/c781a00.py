"""0x781A00 CAliasList::~CAliasList vs ours ??1CAliasList@@UAE@XZ.

CAliasList derives from MFC CStringList (exe 0x70 bytes, ours 0x1C - same
7-dword layout: vt, head, tail, count, free, blocks, blockSize). The dtor:

  1. [this+0] = vtable (exe 0x85dbc0 / ours 0xc4a2a4; ours additionally ends
     with a base-vtable store - modern-MSVC two-phase teardown)
  2. node loop over head (+4): per node walk next(+0), take value(+8), and if
     non-NULL call its virtual scalar deleting dtor with flag 1:
     `mov eax,[ecx]; push 1; call [eax+4]` (exe guard je 0x781a3c /
     ours je 0x489d38) -> lands in the REAL ??_GCAlias on both sides
     (exe 0x781790 / ours 0x489720), which runs the REAL ~CAlias body
     (row 7's function) over the alias fixture
  3. base teardown: exe calls 0x7fb278 (block RemoveAll - zeroes
     +4/+8/+0xC/+0x10/+0x14 and walks the pBlocks chain through 0x7fb7c8,
     NULL-safe at 0) then 0x7fbe0c (base dtor, idempotent second RemoveAll);
     ours inlines the node-free block walk + zeroes +4/+8/+0xC only (exe's
     extra +0x10/+0x14 zero-stores land on zero-seeded cells - state equal)

Fixtures: this = 0x1C blk zero-seeded then seeded like a live list (head/tail/
count). Node = 12-byte blk {next, 0, value}. Value = a 0x28 CAlias fixture:
[+0] = a BLK vtable whose slot +4 holds the per-side ??_GCAlias address (heap
-> heap pointer, compared by value, NOT image-range so vptr_norm leaves it).
Inner list of each alias stays empty and pBlocks stays 0 (block chunks are
allocated lazily; 0x7fb7c8(0) is NULL-safe; a non-empty value-list would
compare exe MFC m_pNodeFree linking against ours' inline_ok node frees).

Stubs (same-direction exclusions, both sides):
  - ~CString: recorded no-op (fires once per alias via the real ~CAlias body;
    string teardown is the 0x781800 trio's domain)
  - operator delete: exe 0x7FC984 plain cdecl / ours ??3@YAXPAXI@Z sized -
    inline_ok no-op. ours' one stub serves two call-site kinds (??_GCAlias's
    0x28 alias free + ~CAliasList's 12-byte node frees), so per-side counts
    are not comparable; the frees themselves are allocator traffic.

EQUAL(state), not EQUAL, by construction: ours loads head before the vtable
store, exe stores the vtable first; ours zeroes +0x10/+0x14? no - exe does,
ours leaves them (zero-seeded so states still match); all vtable stores zap.
"""

CASE = {
    'name': 'CAliasList::~CAliasList',
    'short': 'AliasListDtor',
    'exe': 0x781A00,
    'ours': ('map', '??1CAliasList@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'vptr_norm': True,
    'extra': {
        'cdt_orig': 0x7FCC1A,
        'cdt_ours': ('map', '??1CString@@QAE@XZ'),
        'gdel_orig': 0x7FC984,
        'gdel_ours': ('map', '??3@YAXPAXI@Z'),
        'g_orig': 0x781790,
        'g_ours': ('map', '??_GCAlias@@UAEPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x1C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C, [])

    # ~CString on each alias's +8 (via the real ~CAlias body) - recorded noop
    m.add_stub({
        'name': 'CString::~CString',
        'kind': 'code',
        'addr': addrs['cdt_' + side],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'default': {'ret': 0},
    })
    # operator delete - inline_ok noop both sides (ours' stub serves both the
    # 0x28 alias free and the 12-byte node frees; counts not comparable)
    m.add_stub({
        'name': 'operator delete',
        'kind': 'code',
        'addr': addrs['gdel_' + side],
        'conv': 'cdecl',
        'nargs': 2 if side == 'ours' else 1,
        'pop': 0,
        'inline_ok': True,
        'default': {'ret': 0},
    })

    n = inp.get('n', 0)
    null_value = inp.get('null_value', False)

    # CAlias fixture vtable: BLK memory, slot +4 = scalar deleting dtor
    vtbl = blk_alloc(8)
    m.uc.mem_write(vtbl + 4, pack('<I', addrs['g_' + side]))

    aliases = []
    for _ in range(n):
        a = blk_alloc(0x28)          # zero-seeded; +0 vt, +4 flag, +8 CString,
        aliases.append(a)            # +0xC empty CStringList, blocks 0
        m.uc.mem_write(a, pack('<II', vtbl, 0))

    # node chain {next, prev, value}
    nodes = [blk_alloc(12) for _ in range(n)]
    for i, nd in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else 0
        val = 0 if null_value else aliases[i]
        m.uc.mem_write(nd, pack('<III', nxt, 0, val))
    if n:
        m.uc.mem_write(this + 4, pack('<I', nodes[0]))
        m.uc.mem_write(this + 8, pack('<I', nodes[-1]))
    m.uc.mem_write(this + 0xC, pack('<I', n))
    return m


SETS = {
    'empty': {'n': 0},
    'one-alias': {'n': 1},
    'two-aliases': {'n': 2},
    'null-value': {'n': 1, 'null_value': True},
}
