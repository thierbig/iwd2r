"""0x4670C0 CMessageMoveGlobal::~CMessageMoveGlobal -- scalar dtor body.

Vanilla 0x4670C0-0x467103 (annotate): SEH frame (fs:[0] TIB stores --
stack/tib writes are dropped by keep()), `lea ecx,[esi+0xC]` then
`call 0x7FCC1A` (CString_Destruct) at 0x4670E8 releasing m_sArea, and
`mov [esi], 0x847B40` at 0x4670F1 -- the empty CMessage base dtor
(0x4051F0's body) INLINED as one vtable store; `ret` with no stack
cleanup (thiscall, no stack args).  m_ptStart (+0x10) is POD, no code.
Ours (compiler-emitted ??1CMessageMoveGlobal@@UAE@XZ at the map name):
same `lea ecx,[esi+0xC]` + a REAL call to ??1CString@@QAE@XZ, the
CMessageMoveGlobal vtable stored FIRST (MSVC emits the vptr store at
function entry), then a tail-jmp through the ILT thunk to the real
??1CMessage@@UAE@XZ (`mov [ecx],vtable; ret` -- 672F10).

Stub/watch contract:
  CString_dtor -- real compared call on BOTH sides (exe literal
      0x7FCC1A, ours map-named ??1CString@@QAE@XZ), plain no-write
      stub: the real bodies are not runnable here (exe VC6 COW
      release machinery, ours compat/mfc_string.cpp Release/free of
      the bump-allocated blob) and their contract on this path --
      "the m_sArea blob is released; nothing observable in `this`" --
      is identical.  Precedent: c44ba90's Detach/Tidy stubs.
  CMessage::dtor -- ours-only add_watch (inline_ok=True) at the real
      ??1CMessage@@UAE@XZ: the watch RECORDS the call for the
      inline-ok note but does NOT intercept, so ours' genuine 2-store
      base dtor runs and the base-vtable write is measured for real.
      The exe has no matching call (it inlined the store), which is
      exactly what the inline-ok lane documents.

Verdict: EQUAL(state), not EQUAL -- the write ORDER diverges (ours
stores the derived vtable before the CString call, exe stores the
base vtable after it, so ours records 2 vptr writes to this+0 vs the
exe's 1).  vptr_norm zeroes every image-pointer store into this+0, so
the final state compares 0 == 0 regardless of which vtable survives;
that is the engine's per-image contract, not a stepped-around
difference.  this_size 0x18 both sides (CString is one m_pchData
pointer in compat/mfc_string.h, VC6-shaped; m_sArea +0xC, m_ptStart
+0x10 from the verified /* 000C */ / /* 0010 */ comments).

Returns 'void' -- scalar dtors return nothing.  The body has one arm
(no branches), so sets vary only the planted state: blob
content/refcount, a NULL m_sArea, and boundary CPoint coordinates.
"""

import struct

CASE = {
    'name': 'CMessageMoveGlobal::~CMessageMoveGlobal',
    'short': 'MoveGlobal::dtor',
    'exe': 0x4670C0,
    'ours': '??1CMessageMoveGlobal@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CMessageMoveGlobal',
    'this_size': 0x18,
    'members': ('m_sArea', 'm_ptStart'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'strdtor_orig': 0x7FCC1A,
        'strdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'basedtor_ours': ('map', '??1CMessage@@UAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18, [])
    if inp['sbuf']:                            # locked/shared area-name blob
        area = m.preseed_heap(inp['sbuf'], inp['content'], inp['rc'])
    else:
        area = 0                               # NULL m_sArea edge
    m.set_this(ctx['off'][side]['m_sArea'], struct.pack('<I', area))
    m.set_this(ctx['off'][side]['m_ptStart'],
               struct.pack('<ii', inp['x'], inp['y']))
    m.add_stub({'name': 'CString_dtor', 'kind': 'code',
                'addr': addrs['strdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        # record ours' real base-dtor call; do NOT intercept -- its
        # genuine `mov [ecx],vtable` must run (see docstring)
        m.add_watch({'name': 'CMessage::dtor', 'conv': 'thiscall',
                     'addr': addrs['basedtor_' + side], 'nargs': 0,
                     'inline_ok': True})
    return m


SETS = {
    # shared blob (rc 2) with an area resref, ordinary start point
    'set1-normal': dict(sbuf=12, content=b'AR1000', rc=2,
                        x=100, y=200),
    # locked empty blob (rc -1): CString() singleton shape
    'set2-empty': dict(sbuf=8, content=b'', rc=-1 & 0xFF,
                       x=0, y=0),
    # NULL m_sArea (never dereferenced before the stubbed release)
    'set3-null-area': dict(sbuf=0, content=b'', rc=0,
                           x=1, y=2),
    # LONG_MIN/LONG_MAX coordinates, fresh blob
    'set4-pt-edge': dict(sbuf=10, content=b'AR4000', rc=1,
                         x=-0x80000000, y=0x7FFFFFFF),
}
