"""0x780290 CResMosaic::~CResMosaic() -> void.

Destructor teardown of a parsed/unparsed MOS resource object.  exe decode
(annotate.py 0x780290-0x7802F7, this=esi, SEH frame push -1/0x843383,
plain `ret`, no arg pop):
  vtable 0x85DA70 -> [this] @0x7802AD;  m_nResSizeActual (this+0x1C) = 0
  @0x7802B3;  ~CRes's CDimm::Dump fully inlined: eax = g_pChitin
  [0x8CF6D8], ecx = eax+0x542 (CChitin::cDimm), push 0; push 1; push esi;
  call CDimm::Dump 0x785C10 @0x7802D2;  then the inlined
  ~CCriticalSection: esi = this+0x20, CSyncObject vtable 0x848218 ->
  [esi] @0x7802E2, lea ecx,[esi+8] = &CRITICAL_SECTION(this+0x28),
  call DeleteCriticalSection [0x8472D0] @0x7802E9, call
  ~CSyncObject 0x7E6C89 @0x7802F1, ret.

Ours (src/CResMosaic.cpp: `// 0x780290 ~CResMosaic() {}` -- empty body,
implicit member + base destruction, map `??1CResMosaic@@UAE@XZ`
0x6f06c0): the compiler emits the vtable store, then calls the REAL
base ~CRes (m_nResSizeActual = 0 + g_pChitin->cDimm.Dump(this,1,0))
and the REAL ~CCriticalSection compat shim (compat/mfc_sync.h): vtable
store at this+0x20, then `delete (std::recursive_mutex*) m_pvMutex`
-- planted NULL, so MSVC's null guard skips the element dtor AND the
sized ??3 (the shim's heap-mutex divergence from Task 138c never
fires).

Stubbed inline_ok no-action, the leaf divergence on each side:
exe DeleteCriticalSection (IAT 0x8472D0, stdcall, crit+8) and
~CSyncObject 0x7E6C89 (would CloseHandle the unused m_hObj); both
sides' CDimm::Dump (exe 0x785C10 / ours map
`?Dump@CDimm@@QAEHPAVCRes@@HH@Z` -- the recorded `this` is each
side's own chitin+cDimm composite and can never match across images);
ours' sized operator delete ??3@YAXPAXI@Z (unreached with the NULL
m_pvMutex plant, kept as insurance).  REAL both sides: the whole
top-level dtor body incl. each side's ~CCriticalSection -- the vtable
store into this+0x20 is a compared state write on both sides, and
ours' base ~CRes write of m_nResSizeActual=0 must land at the same
+0x1C.  SEH frames proven OK (Task 124 ~CVidInf, c596cd0).  No member
reads anywhere in the body, so the sets only vary the fill byte plus
the shared m_pvMutex=NULL plant at this+0x24.
"""

import struct

CASE = {
    'name': 'CResMosaic::~CResMosaic',
    'short': 'MOS dtor: vtable, size=0, Dump leaf, crit teardown',
    'exe': 0x780290,
    'ours': ('map', '??1CResMosaic@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x68,
    'members': (),
    'field_mapped': False,
    # ours' out-of-line base ~CRes / ~CObject chain re-zaps [this] per
    # base level (3 stores) while the exe's fully-inlined ~CRes drops
    # the redundant zaps at retail (1 store) -- MSVC compiler traffic
    # on an unobservable dead-object field; norm compares "a vptr was
    # stored at +0 / +0x20", not the (per-image, never-equal) address.
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        # exe literals from the annotate.py listing (see docstring);
        # ours' from the build map.
        'dump_orig': 0x785C10,
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        # exe IAT slot (c782020 precedent): ('import', ...) resolves
        # through OURS' import table and can never give the exe slot.
        'delcrit_orig': 0x8472D0,
        'syncobj_orig': 0x7E6C89,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = lambda fmt, *v: struct.pack(fmt, *v)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # -- plants ------------------------------------------------------------
    # Junk fill (the dtor reads no field), then the shared NULL
    # m_pvMutex plant so ours' real ~CCriticalSection takes the
    # null-guard path (no heap mutex element, no deallocator call).
    m.uc.mem_write(this, bytes([inp['fill']]) * size)
    m.set_this(0x24, p('<I', 0))

    # -- stubs -------------------------------------------------------------
    # CDimm::Dump: inline_ok leaf (per-side chitin composite `this`).
    m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                'addr': addrs['dump_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe-only crit teardown leaves (see docstring).
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['delcrit_' + side], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
        m.add_stub({'name': 'CSyncObject::~CSyncObject', 'kind': 'code',
                    'addr': addrs['syncobj_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        # ours-only insurance: the shim's sized delete (unreached).
        m.add_stub({'name': 'operator delete sized ??3', 'kind': 'code',
                    'addr': addrs['opdel_' + side], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(fill=0x99)
    base.update(kw)
    return base


SETS = {
    'set1-zeroed': _s(fill=0x00),
    'set2-junk': _s(fill=0x99),
    'set3-dirty': _s(fill=0xEE),
}
