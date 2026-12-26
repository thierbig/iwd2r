"""CASE 0x79AF00 CVidInf::CVidInf() -> void (video-manager ctor; ours
CVidInf::CVidInf, src/CVidInf.cpp:17 marker // 0x79AF00 #binary-identical).

Branchless ctor -> one set.  Claimed here: the scalar/aggregate init the
body itself performs -- m_nSurfaces +0x9C = 0, pSurfaces +0xA0 = 0,
m_pVRamSurfaces +0x678 = 0, field_E0 = 4, m_nVRamSurfaces(+0x67C) =
field_98(+0x98) = field_94(+0x94) = 0, m_SurfaceDesc +0xF4 (0x6C bytes)
cleared, m_rLockedRect +0x160 (16 bytes) = 0,0,0,0, field_170 = 0,
field_174 = 1, and an EMPTY CString member (exe at +0x73A).

KEPT DIVERGENCE (string lane, c5319a0 pattern): exe packs the CString
member at +0x73A (frozen listing, `lea ecx,[esi+0x73a]`); ours' live PDB
puts it at +0x73C (field_73A, patched in build() from the build PDB).
Content is "" on both sides WITHOUT running any CString code: the exe body
loads [0x8c1758] (0x8c176c = the static afxDataNil CStringData, length 0)
into +0x73A and the stubbed literal operator= never overwrites it, so
_read_tstring decodes b'' from the mapped static; ours' member stays in the
zero-filled block, the zeroed 24-byte std::string shape decodes b''.  All
three CString calls are inline-ok one-sided/no-action: exe's literal
operator= 0x7fcd57 would write the afxDataNil statics in the exe image
(no ours counterpart); ours' ??0CString/??4CString run strlen through the
CRT IAT.

KEPT DIVERGENCE (order, c42e1b0/7B0B20 EQUAL(state) precedent): ours
zeroes m_rLockedRect inline TWICE (early 0x830be2 block, then again after
the memset) while the exe clears it ONCE via the SetRect IAT
[0x8474cc] (stubbed, c79e4a0 form: replays the four dword stores,
inline-ok; ours inlines the same four stores); and ours clears
m_SurfaceDesc through CRT memset via an import thunk (0xbc9259 jmp [IAT],
stubbed ('import','memset') 'fill', inline-ok, c42e1b0 form) where the exe
rep stosd's 27 dwords.  Write ORDER and store granularity therefore differ
by construction; the compared claim is the final object state + the
compared call stream.

KEPT DIVERGENCE (sub-member init, c56e580 pattern): base CVidMode ctor
(exe 0x799cb0 / ours ??0CVidMode), CVidFont member ctor at +0x178 (exe
0x792ca0 / ours ??0CVidFont) and CVidBitmap member ctor at +0x680 (exe
0x7b2a40 / ours ??0CVidBitmap) are stubbed no-action under one name on
both sides -- this-pointer args compare (same offsets both sides; the
CString drift starts above +0x680), but base/member init is not this row's
claim.  vtable stores (exe 0x85df88 @, ours 0xc7d264) and the exe's
own-image nil-CStringData pointer store are norm_vptr-masked (vptr_norm).
"""
import struct
from pathlib import Path


CASE = {
    'name': 'CVidInf::CVidInf',
    'short': 'CVidInf::CVidInf',
    'exe': 0x79AF00,
    'ours': 'CVidInf::CVidInf',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    # string lane: exe VC6 CString m-member pointer at +0x73A (frozen
    # listing); ours offset patched live in build() from the build PDB
    # (field_73A lands at +0x73C, +2 past the exe).
    'strings': [{'orig': 0x73A, 'ours': 0}],
    'extra': {
        'basector_orig': 0x799CB0,
        'basector_ours': ('map', '??0CVidMode@@QAE@XZ'),
        'font_orig': 0x792CA0,
        'font_ours': ('map', '??0CVidFont@@QAE@XZ'),
        'bitmap_orig': 0x7B2A40,
        'bitmap_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
        'strlit_orig': 0x7FCD57,
        'csd_ours': ('map', '??0CString@@QAE@XZ'),
        'csopeq_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'setrect_orig': 0x8474CC,
        # ours clears m_SurfaceDesc via CRT memset through an import thunk
        # (0xbc9259 jmp [IAT]); the emu patches the IAT slot with the stub
        # magic or the thunk jump lands in unrelocated garbage (c42e1b0)
        'msetiat_ours': ('import', 'memset'),
    },
    'returns': 'void',
}

SETS = {
    'default': {},   # branchless: one input state
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import layout
    BLK_PTR[0] = BLK_LO
    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    pdb = Path(pe.path).with_suffix('.pdb')
    m = Machine(side, pe, addrs[side], CASE['convention'], vm,
                CASE['this_size'], [])
    if side == 'ours':
        CASE['strings'][0]['ours'] = layout.our_offsets(
            pdb, CASE['this_class'])['field_73A'][0]
    for stub in (
        # base + two member ctors: compared under one name, this-pointer
        # args equal both sides (+0x178 / +0x680 / this), no action
        # (sub-member init not this row's claim, c56e580 pattern)
        {'name': 'CVidMode::CVidMode', 'kind': 'code',
         'addr': addrs['basector_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
        {'name': 'CVidFont::CVidFont', 'kind': 'code',
         'addr': addrs['font_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
        {'name': 'CVidBitmap::CVidBitmap', 'kind': 'code',
         'addr': addrs['bitmap_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
    ):
        m.add_stub(stub)
    if side == 'orig':
        # exe-only SetRect IAT [0x8474cc]: replays the four dword stores
        # through the rect pointer and returns 1 (c79e4a0); ours inlines
        # the same stores (inline-ok hides the exe-only call either way)
        m.add_stub({'name': 'SetRect', 'kind': 'iat',
                    'addr': addrs['setrect_orig'], 'conv': 'stdcall',
                    'nargs': 5, 'pop': 20, 'action': 'write_args',
                    'ret': 1, 'inline_ok': True})
        # exe-only literal operator=: must not run (it would store into the
        # afxDataNil statics in the exe image, no ours counterpart); the
        # body's nil-static store already leaves the empty CString decoded
        m.add_stub({'name': 'CString::operator=(literal)', 'kind': 'code',
                    'addr': addrs['strlit_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['msetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours-only compat CString calls: stubbed no-action (operator= runs
        # strlen through the CRT IAT); the zeroed std::string shape decodes
        # b'' which is what both sides' empty member really holds.  The
        # real default ctor does store buf[0]='\0' -- replay that one byte
        # via a flip so the raw-store symmetry check sees construction on
        # both sides (exe's counterpart is the nil-static store at +0x73A).
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['csd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True,
                    'flips': [{'nth': 1,
                               'addr': vm + CASE['strings'][0]['ours'],
                               'val': 0}]})
        m.add_stub({'name': 'CString::operator=(literal)', 'kind': 'code',
                    'addr': addrs['csopeq_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
    return m
