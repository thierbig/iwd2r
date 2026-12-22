"""0x4F6060 CMessageSetLastAttacker::~CMessageSetLastAttacker [thiscall].

Trivial derived dtor, no stack args.  exe (SEH frame): inlines the
empty ~CAIObjectType down to its CString member dtor -- `lea ecx,[esi+0xc]`
call CString_Destruct 0x7FCC1A (0x4f6088) -- then stores the base CMessage
vptr 0x847b40 (0x4f6091) and bare ret.  Ours: empty user body
(src/CMessage.cpp:17990) -> compiler calls real ??1CAIObjectType@@QAE@XZ
(empty body + implicit CString member dtor -> ??1CString@@QAE@XZ) then
real ??1CMessage@@UAE@XZ (empty, vptr store only).

Stub: CString::dtor under a shared name on both sides (exe thunk
0x7FCC1A / ours map ??1CString@@QAE@XZ, nargs=0 pop=0) -- the CString
teardown itself (refcount / free) is allocator traffic out of scope.
It is NOT inline_ok: both sides reach exactly one CString dtor call
(exe's inlined chain, ours' from inside the real CAIObjectType dtor),
so the calls lane pins the one-shot member teardown.  The surrounding
CAIObjectType/CMessage dtor frames are REAL code on both sides and
write only vptrs (covered by vptr_norm) / dropped SEH+stack traffic.

Fixture: the this block (0x48 = CMessageSetLastAttacker, member
CAIObjectType at +0xC whose +0 is the m_sName CString).  The CString
object at +0xC gets three shapes: a plausible pch to a heap CStringData
header (proves no side dereferences/frees it through the stub), NULL,
and a wild pointer -- all unread by the stub on either side.

Sets: heap-pch / null-pch / wild-pch (dtor takes no inputs, so the
member state is the only varying edge).
"""

import struct

EXE_DTOR = 0x7FCC1A             # CString::~CString (exe thunk)

CASE = {
    'name': 'CMessageSetLastAttacker::~CMessageSetLastAttacker',
    'short': 'SetLastAttacker dtor: member CString teardown + base vptr',
    'exe': 0x4F6060,
    'ours': ('map', '??1CMessageSetLastAttacker@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastAttacker',
    'this_size': 0x48,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'csdtor_orig': EXE_DTOR,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # fake m_sName CString at +0xC: pch -> heap CStringData (nRefs=1,
    # len 0, alloc 0).  Never dereferenced while the dtor stub holds;
    # if either side ever runs REAL CString teardown, the read of this
    # header (and any free) shows up as a kept write / error instead of
    # a silent pass.
    data = blk_alloc(0x10)
    m.uc.mem_write(data, struct.pack('<iii', 1, 0, 0))
    pch = data if inp['pch'] == 'heap' else inp['pch']
    m.uc.mem_write(this + 0xC, struct.pack('<I', pch & 0xFFFFFFFF))
    # scalar tail of the member CAIObjectType (+0x10..): inert filler
    m.uc.mem_write(this + 0x10, struct.pack('<I', 0x11111111))

    m.add_stub({'name': 'CString::dtor',
                'addr': addrs['csdtor_orig'] if side == 'orig'
                else addrs['csdtor_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    return m


SETS = {
    'set1-heap-pch': dict(pch='heap'),    # build() resolves to the fixture
    'set2-null-pch': dict(pch=0),
    'set3-wild-pch': dict(pch=0xFFFFFFFF),
}
