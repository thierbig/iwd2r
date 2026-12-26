"""0x4F60E0 CMessageSetPath::~CMessageSetPath [thiscall].

Conditional-delete dtor, no stack args.  exe (SEH frame): entry stores
the destroying vptr 0x84d018; `mov eax,[esi+0xe]; test eax,eax` --
m_pPath (LONG* at +0xE, unaligned after SHORT m_nPath) -- nonzero:
push eax / call operator_delete 0x7FC984 / add esp,4 (cdecl, caller
cleans) at 0x4f60f8ish; then `lea ecx,[esi+0x20]` call CString_Destruct
0x7FCC1A (m_sAreaString); base CMessage vptr 0x847b40; bare ret.  Ours
(src/CMessage.cpp:18665): same guard `if (m_pPath != NULL) delete
m_pPath;` -> real ??3@YAXPAX@Z, compiler adds m_sAreaString dtor
(??1CString@@QAE@XZ) + real base ??1CMessage@@UAE@XZ (empty, vptr only).

Stubs (shared names, both sides, recorded -- NOT inline_ok):
- 'operator delete': exe thunk 0x7FC984 / ours map ??3@YAXPAX@Z,
  cdecl nargs=1 pop=0 (caller's `add esp,4` cleans).  Scalar-delete/free machinery is out of scope;
  the calls lane pins the arg token (the heap pointer, same fixture
  allocation both sides -> same 'heap+0x..' norm) and that NULL skips
  it entirely.
- 'CString::dtor': exe 0x7FCC1A / ours ??1CString@@QAE@XZ, thiscall
  nargs=0 pop=0 -- one call each side (same shape as c4f6060).

Fixture this (0x24 = CMessageSetPath: m_nPath +0xC, m_pPath +0xE,
m_currPath +0x12, m_currDest CPoint +0x14, m_position +0x1C,
m_sAreaString CString +0x20).  m_pPath -> heap path block (2 LONGs),
m_sAreaString pch -> heap CStringData; never dereferenced while the
stubs hold, but real teardown on either side would surface as kept
writes/errors rather than a silent pass.

Sets: delete-taken (heap path), NULL branch (no delete call either
side), wild pointer (delete called with 0xFFFFFFFF; stub no-op).
"""

import struct

EXE_DELETE = 0x7FC984           # operator delete (exe thunk)
EXE_CSDTOR = 0x7FCC1A           # CString::~CString (exe thunk)

CASE = {
    'name': 'CMessageSetPath::~CMessageSetPath',
    'short': 'SetPath dtor: guarded delete of m_pPath + CString teardown',
    'exe': 0x4F60E0,
    'ours': ('map', '??1CMessageSetPath@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetPath',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'odel_orig': EXE_DELETE,
        'odel_ours': ('map', '??3@YAXPAX@Z'),
        'csdtor_orig': EXE_CSDTOR,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    path = blk_alloc(8)                     # the deleted LONG[2]
    sdata = blk_alloc(0x10)                 # fake m_sAreaString buffer
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    m.uc.mem_write(path, struct.pack('<II', 0x13579BDF, 0x2468ACE0))
    m.uc.mem_write(sdata, struct.pack('<iii', 1, 0, 0))
    pch = sdata if inp['area'] == 'heap' else inp['area']
    # unaligned members exactly as the header lays them out
    m.uc.mem_write(this + 0xC, struct.pack('<HH', inp['nPath'], inp['curr']))
    ppath = path if inp['pPath'] == 'heap' else inp['pPath']
    m.uc.mem_write(this + 0xE, struct.pack('<I', ppath & 0xFFFFFFFF))
    m.uc.mem_write(this + 0x14, struct.pack('<ii', 100, 200))
    m.uc.mem_write(this + 0x1C, struct.pack('<I', 0x11111111))
    m.uc.mem_write(this + 0x20, struct.pack('<I', pch & 0xFFFFFFFF))

    m.add_stub({'name': 'operator delete',
                'addr': addrs['odel_orig'] if side == 'orig'
                else addrs['odel_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::dtor',
                'addr': addrs['csdtor_orig'] if side == 'orig'
                else addrs['csdtor_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    return m


SETS = {
    'set1-delete-taken': dict(pPath='heap', nPath=2, curr=1, area='heap'),
    'set2-null-path':    dict(pPath=0, nPath=0, curr=0, area='heap'),
    'set3-wild-path':    dict(pPath=0xFFFFFFFF, nPath=5, curr=9, area=0),
}
