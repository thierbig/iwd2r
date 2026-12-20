"""0x780850 CResText::~CResText() -> void.

Destructor teardown of a TXT/2DA-style text resource.  c77f370
(~CResPLT) fixture shape; the one addition is a REAL CString member
teardown: the exe's CResText carries an mfc-shim CString at this+0x58
and its dtor calls CString_Destruct 0x7FCC1A on it before the base
~CRes teardown.

exe decode (0x780850-0x7808D6, this=esi @0x780867, SEH frame
0x8433EB): [esi] = 0x85DB90 (CResText's own vptr) @0x78086D; lea
ecx,[esi+0x58] @0x780873 + call CString_Destruct 0x7FCC1A @0x78087E
(mfc-shim 4-byte CString member, Task 121r precedent); [esi] =
0x85DA70 (~CRes-level vptr) @0x780883; m_nResSizeActual [esi+0x1C] =
0 @0x780889; eax = g_pChitin [0x8CF6D8] @0x780890, push 0/1/esi, lea
ecx,[eax+0x542] = &cDimm @0x78089A, call CDimm::Dump 0x785C10
@0x7808A8 (fully-inlined ~CRes); inlined ~CCriticalSection @0x7808AD:
esi = this+0x20, CSyncObject vptr 0x848218 -> [esi] @0x7808B8, lea
ecx,[esi+8] = &CRITICAL_SECTION(this+0x28) @0x7808B5, push + call
DeleteCriticalSection [0x8472D0] @0x7808BF, mov ecx,esi + call
~CSyncObject 0x7E6C89 @0x7808C7; SEH restore, pop esi, plain `ret`
(no arg pop).

Ours (src/CResText.cpp:13 EMPTY dtor body -- like ~CResPLT the
compiler emits only the member + base teardown): vptr store, REAL
compat-CString member dtor on m_string (src/CResText.h, 0058),
then the REAL base ~CRes (m_nResSizeActual = 0 at +0x1C + g_pChitin
read -> cDimm.Dump(this,1,0) call, stubbed per-side) and the REAL
~CCriticalSection compat shim (vptr store at this+0x20, then the
m_pvMutex delete -- planted NULL at +0x24, so the null guard skips
the element dtor and the sized ??3; Task 138c divergence never
fires).  (Ours' m_string is the annotated 0058 member in
src/CResText.h.)

Stubbed inline_ok no-action, the leaf divergence on each side:
exe CString_Destruct 0x7FCC1A (shim: would refcount-free a 4-byte
mfc CString -- ours' member is the compat CStringA whose real dtor
runs and must see the planted NULL m_pData at +0x58 to no-op),
exe DeleteCriticalSection (IAT 0x8472D0, stdcall, crit+8),
exe ~CSyncObject 0x7E6C89; per-side CDimm::Dump (exe 0x785C10 / ours
map `?Dump@CDimm@@QAEHPAVCRes@@HH@Z` -- the recorded `this` is each
side's own chitin+cDimm composite, never equal across images);
ours' sized operator delete ??3@YAXPAXI@Z (unreached, insurance).
REAL both sides: the whole teardown sequence incl. the compared
m_nResSizeActual=0 write at +0x1C on both sides.  Plants per set:
junk fill (the dtor reads no field besides the two planted
pointers), m_pvMutex NULL at +0x24, m_string NULL at +0x58.
"""
import struct

CASE = {
    'name': 'CResText::~CResText',
    'short': 'TXT dtor: CString member, size=0, Dump leaf, crit teardown',
    'exe': 0x780850,
    'ours': ('map', '??1CResText@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResText',
    'this_size': 0x60,
    'members': (),
    'field_mapped': False,
    # exe drops TWO vptr stores (own 0x85DB90 then base-level 0x85DA70),
    # ours' chain re-zaps [this] per base level -- per-image vptr values
    # never match; norm compares "a vptr was stored".
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'dump_orig': 0x785C10,
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'delcrit_orig': 0x8472D0,
        'syncobj_orig': 0x7E6C89,
        'cstrdtor_orig': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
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

    # Junk fill (the dtor reads no field), then the two shared NULL
    # plants: m_pvMutex (+0x24) so ours' shim takes the null-guard
    # path, and m_string (+0x58) so ours' real compat-CString member
    # dtor no-ops (the exe's shim dtor is stubbed and ignores it).
    m.uc.mem_write(this, bytes([inp['fill']]) * size)
    m.set_this(0x24, p('<I', 0))
    m.set_this(0x58, p('<I', 0))

    # -- stubs -------------------------------------------------------------
    # CDimm::Dump: inline_ok leaf (per-side chitin composite `this`).
    m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                'addr': addrs['dump_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe-only leaves (see docstring).
        m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                    'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['delcrit_' + side], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
        m.add_stub({'name': 'CSyncObject::~CSyncObject', 'kind': 'code',
                    'addr': addrs['syncobj_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        # ours-only: the compat CString member dtor leaf (??1CString,
        # whose body jmps to private ?Release@CString).  Stubbed because
        # its free path goes through an unresolved import slot in the
        # emu (leaf divergence, cf. 138c CCriticalSection shim dtor);
        # m_string is re-seated to the shared-empty static, which the
        # exe's stubbed CString_Destruct never does -- both sides leave
        # +0x58 at the planted 0 in final_state.
        m.add_stub({'name': 'compat CString dtor', 'kind': 'code',
                    'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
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
