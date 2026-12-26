"""0x79B010 CVidInf::~CVidInf.

Differential check for the CVidInf destructor (thiscall, 0 stack args,
plain ret).  exe shape (0x79b010-0x79b0f4, SEH frame handler 0x844e7a):

  * [this]=0x85df88 vtable restore @0x79b02f (norm_vptr masks the
    value).
  * pSurfaces [this+0xa0]: NULL -> skip @0x79b04a-0x79b052; else free
    via CRT free 0x7e9689, pointer zeroed @0x79b052.
  * m_nSurfaces [this+0x9c] = 0 @0x79b05e.
  * CString dtor 0x7fcc1a on [this+0x73a] @0x79b064; CVidBitmap dtor
    0x7b2db0 on [this+0x680] @0x79b074; CVidFont dtor 0x792d10 on
    [this+0x178] @0x79b083.
  * base ~CVidMode teardown INLINED in the row body: [this]=0x85de58
    vtable restore @0x79b088, static [0x8fb968]=0 @0x79b099 (the
    disposable-texture-id list global), CTypedPtrList dtor 0x7fb298 on
    [this+0x6a] @0x79b09f, then per CCriticalSection member (+0x4a and
    +0x28): [this+off]=0x848218 vtable store, DeleteCriticalSection
    (IAT 0x8472d0) on &member+8, teardown helper 0x7e6c89(this)
    @0x79b0a8-0x79b0de.  fs restore @0x79b0ea, plain ret @0x79b0f4.

ours (src/CVidInf.cpp:110, marker // 0x79B010): the two owned-body
statements match 1:1 (guarded free + NULL, m_nSurfaces = 0); the member
teardowns go through real CVidInf::~CVidInf member-dtor calls and the
base teardown is the out-of-line ~CVidMode (0x402711 thunk into
??1CVidMode@@UAE@XZ, map 0x839090): vtable restore (zapped), static
clear (its own .data slot), CList dtor (??1?$CList@PAXPAX@@UAE@XZ
through the 0x410ad2 ILT thunk), and per CCriticalSection member a
sized operator delete ??3@YAXPAXI@Z(ptr, 0x30) through the 0x404b33
thunk.  The source NOTE above the marker ("Parent destructor is not
inlined ... difference in unwind stack") records this inlined-vs-
called shape divergence; ours has no SEH frame (stack/tib writes are
dropped by keep(), so it never reaches the compare).

Stub plan (all member/base teardowns are sub-member semantics, not
this row's claim -- c56e580 pattern):
  * free -- COMPARED under one name: exe kind 'code' on CRT free
    0x7e9689, ours kind 'iat' on the ('import', 'free') slot, cdecl
    pop 0, action 'free' (c79bdf0 form).  Its arg is the released
    pointer, identical both sides via the deterministic blk_alloc
    reset.
  * CString/CVidBitmap/CVidFont dtors -- one name both sides, no
    action, inline_ok: real bodies are full sub-member teardowns
    (exe CVidBitmap/CVidFont dtors walk zeroed members; ours' compat
    CString dtor), and the CString member drifts (+0x73a exe vs
    +0x73c ours) so the thiscall arg cannot match (c56e580 KEPT
    DIVERGENCE lane).
  * CTypedPtrList dtor -- one name both sides (exe 0x7fb298, ours
    CList<PAX,PAX> via map), inline_ok no-action.
  * CCriticalSection teardown -- exe splits it into DeleteCriticalSection
    (IAT, exe-only 'iat' stub) + helper 0x7e6c89, ours into one sized
    operator delete ??3@YAXPAXI@Z(ptr, 0x30) (c56e580 sized-delete
    precedent; the 0x404b33 thunk lands straight in the delete, NOT in
    ??1CCriticalSection@@UAE@XZ).  All stubbed inline_ok no-action --
    ours' sized delete must not run, its real body free()s through the
    same IAT slot the compared 'free' stub watches.
The static image-slot clears ([0x8fb968] exe vs ours' own .data slot)
land in the image region -- kept in the write sequence, invisible to
final state -- so verdicts read EQUAL(state) by design.

SET COVERAGE: 'empty' (pSurfaces NULL -> free skipped) and 'live'
(pSurfaces a heap block -> the compared free fires, m_nSurfaces 4 ->
0).  CHECK REACH: 'empty' -> no compared calls; 'live' -> exactly one
compared 'free' call per side, equal arg.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::~CVidInf',
    'short': 'c79b010',
    'exe': 0x79B010,
    'ours': 'CVidInf::~CVidInf',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'strings': [{'orig': 0x73A, 'ours': 0}],  # ours live-patched in build()
    'extra': {
        'free_orig': 0x7E9689,
        'free_ours': ('import', 'free'),
        'cstr_orig': 0x7FCC1A,
        'cstr_ours': ('map', '??1CString@@QAE@XZ'),
        'bitmap_orig': 0x7B2DB0,
        'bitmap_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
        'font_orig': 0x792D10,
        'font_ours': ('map', '??1CVidFont@@QAE@XZ'),
        'list_orig': 0x7FB298,
        'list_ours': ('map', '??1?$CList@PAXPAX@@UAE@XZ'),
        'csh_orig': 0x7E6C89,
        'delcrit_orig': 0x8472D0,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}

SETS = {
    # pSurfaces NULL: the free branch is skipped, m_nSurfaces still zeroed.
    'empty': dict(ps=0, nsurf=0),
    # pSurfaces a live heap block: the compared free fires, nsurf 4 -> 0.
    'live': dict(ps=1, nsurf=4),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [])

    if side == 'orig':
        o = {'nsurf': 0x9C, 'psurf': 0xA0}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CVidInf')
        o = {
            'nsurf': oo['m_nSurfaces'][0],
            'psurf': oo['pSurfaces'][0],
        }
        CASE['strings'][0]['ours'] = oo['field_73A'][0]

    m.uc.mem_write(vm + o['nsurf'], pack('<I', inp.get('nsurf', 0)))
    ps = blk_alloc(16) if inp.get('ps') else 0
    m.uc.mem_write(vm + o['psurf'], pack('<I', ps))

    for stub in (
        # the row's core claim: the guarded pSurfaces release, COMPARED
        # (not inline_ok) -- arg identical both sides via the reset
        # deterministic allocator.
        {'name': 'free',
         'kind': 'code' if side == 'orig' else 'iat',
         'addr': addrs['free_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'action': 'free', 'ret': 0},
        # member teardowns: one name both sides, sub-member semantics are
        # not this row's claim; the CString member drifts (+0x73a exe /
        # +0x73c ours) so args are incomparable -> inline_ok.
        {'name': 'CString::~CString', 'kind': 'code',
         'addr': addrs['cstr_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
        {'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code',
         'addr': addrs['bitmap_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
        {'name': 'CVidFont::~CVidFont', 'kind': 'code',
         'addr': addrs['font_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
        # base ~CVidMode teardown (exe inlines it, ours calls out-of-line):
        # the disposable-texture-id list dtor under one name.
        {'name': 'CTypedPtrList::~CTypedPtrList', 'kind': 'code',
         'addr': addrs['list_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
        # exe: inlined helper 0x7e6c89 per CCriticalSection member; ours:
        # one sized operator delete(ptr, 0x30) per member (the 0x404b33
        # thunk lands straight in ??3@YAXPAXI@Z, bypassing
        # ??1CCriticalSection@@UAE@XZ).  All inline_ok no-action -- the
        # sized-delete stub MUST not run: its real body calls free(NULL)
        # through the same IAT slot the compared 'free' stub watches.
        {'name': 'CCriticalSection::~CCriticalSection', 'kind': 'code',
         'addr': addrs['csh_orig'], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
    ):
        m.add_stub(stub)
    if side == 'ours':
        m.add_stub({'name': 'operator delete (sized)', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'ret': 0, 'inline_ok': True})
    if side == 'orig':
        # exe-only: the Win32 critical-section release behind IAT
        # 0x8472d0 (ours folds it into the sized operator delete call).
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['delcrit_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'ret': 0, 'inline_ok': True})
    return m
