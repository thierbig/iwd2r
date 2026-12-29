"""emu case 0x428AD0 CProjectorSubtitles::LoadLines
(static; const CResRef&, COLORREF*, int -> CProjectorSubtitlesLine*).

Builds the subtitle line table for one movie: constructs a local
C2DArray + CSound, Load()s the movie's TAB resource, Demand/Release,
new[]s an array of (height-2) CProjectorSubtitlesLine slots {LONG;
CString} (inline count cookie + construct_array), reads three color
cells through C2DArray::GetAtLong and composes one COLORREF through
the out param, then fills rows 0..height-4 from (x, y) cell reads
(Long -> row.value, Fetch(strref) -> row.str) and terminates the
array with a zero-LONG sentinel row + operator=(LPCSTR) before the
teardown chain returns the array pointer.

Drives three paths: success (height 6, three rows + sentinel),
C2DArray::Demand failure (bails to NULL before any allocation), and
operator new[] returning NULL (colors still read and stored through
pnColor, then NULL; the exe's post-new `cmp ebp,ebx` tests the
pointer, not the out param).

Waivers:

1. REPRESENTATION stubs, c47b330 precedent: CString::~CString
   (inline_ok -- the exe destroys by-value CString temps and an extra
   local in its tail; call counts are compiler traffic), both
   CString::operator= overloads (inline_ok; their ACTIONS still plant
   and compare the row-str and sentinel stores), the CProjector-
   SubtitlesLine elem ctor/dtor inside construct_array/array-
   destruct, and ours-only CString default ctors (the exe inlines
   empty-init from its global empty string).  CSound ctor/dtor stay
   COMPARED (not inline_ok).

2. C2DArray teardown: the exe inlines its guarded member frees (nil
   members skip, listing 0x428edb/0x428f00 `cmp eax,ebx; je`) and a
   final helper 0x7b5370 whose bodies are nil-guarded on the planted
   zero members; ours calls its real dtor 0x468cd0 whose three
   `test eax,eax; je` guards are nil-silent.  Both left REAL and
   un-stubbed -- neither side records a call on the driven paths.

3. UNDRIVEN -- the exe's Fetch-fail arm (0x428dee: new[](9) + resref
   + Format + UtilAssert 0x780c00 then FALLS THROUGH to the loop
   back-edge) is drivable on the exe but ours ends in UtilAssert +
   int3 (noreturn).  Resolved, NOT a tolerance difference: UtilAssert
   0x780c00 is NORETURN in the exe -- its body ends 0x780C6D jmp
   0x7E9BB9 with 0x780C72..0x780C7F nop-padded (next fn 0x780C80),
   and 0x7E9BB9 raises SIGABRT (push 0x16, IAT 0x847200 = ExitProcess)
   then exits 3 via the CRT abort chain 0x7E9DEE/0x7E9DFF.  The exe's
   post-assert "fallthrough" to the back-edge is DEAD CODE the VC6
   compiler emitted because it did not know the callee is noreturn --
   exactly like ours' assert+int3.  Both sides terminate; all sets
   keep Fetch returning 1.  Ours' two cmovb new[]-size overflow guards
   have no exe counterpart and are not driven (36-byte request).

4. RECEIVER masking: the C2DArray/CSound/CString receivers and the
   STR_RES out-refs are frame locals at per-side offsets; Fetch's
   index arg is kept unmasked (same scripted value proves the GAL
   data flow).  The Fetch receiver is the per-side global table
   (exe g_pBaldurChitin+0x1CAC, ours +0x1CA8) -- masked, known
   divergence, and thunk-mediated ours calls (ILT E9 -> real symbol)
   resolve because stubs sit at the real symbol addresses.
"""

import struct

CASE = {
    'name': 'CProjectorSubtitles::LoadLines',
    'short': 'LoadLines',
    'exe': 0x428AD0,
    'ours': ('map', '?LoadLines@CProjectorSubtitles@@SAPAUCProjectorSubtitlesLine@@VCResRef@@PAHH@Z'),
    'convention': 'cdecl', 'this_class': None, 'this_size': 0,
    'members': (), 'field_mapped': False,
    'returns': 'ptr', 'vptr_norm': True,
    'extra': {
        'load': 0x402B70,
        'load_ours': ('map', '?Load@C2DArray@@QAEXABVCResRef@@@Z'),
        'demand': 0x402B10,
        'demand_ours': ('map', '?Demand@C2DArray@@QAEHXZ'),
        'release': 0x402B50,
        'release_ours': ('map', '?Release@C2DArray@@QAEHXZ'),
        'gal': 0x403440,
        'gal_ours': ('map', '?GetAtLong@C2DArray@@QBEHABVCPoint@@@Z'),
        'fetch': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??_U@YAPAXI@Z'),
        'elemctor': 0x428F70,
        'elemctor_ours': ('map', '??0CProjectorSubtitlesLine@@QAE@XZ'),
        'elemdtor': 0x428F80,
        'elemdtor_ours': ('map', '??1CProjectorSubtitlesLine@@QAE@XZ'),
        'snd': 0x7A8BB0,
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd': 0x7A8E20,
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto0_ours': ('map', '??0CString@@QAE@XZ'),
        'cto': 0x7FCD07,
        'cto_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctostr': 0x7FCD57,
        'ctostr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
    },
}

# color cells return r/g/b; row cells return (LONG value, strref index)
COLOR_RETS = [0xC0, 0x40, 0x20]
SRC_CONST = 0x600DC0DE          # planted STR_RES.m_pchData the op= copies


def _gal_rets(inp):
    return list(COLOR_RETS) + [v for pair in inp['rows'] for v in pair]


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    # cMovie is an 8-byte by-value CResRef (VCResRef@@): the machine
    # pushes one dword per arg block, so it rides as two consecutive
    # stack dwords ('ARMV' at [esp0+4..12]); the callee only forms a
    # reference to that copy (stubbed Load never reads the bytes).
    cmov0 = blk_alloc(4)
    cmov1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                [('cmov0', cmov0, 4, 'val'),
                 ('cmov1', cmov1, 4, 'val'),
                 ('pnColor', blk_alloc(4), 4, 'ref'),
                 ('nWidth', blk_alloc(4), 4, 'val')])
    m.set_arg('cmov0', 0, b'ARM\x00')
    m.set_arg('cmov1', 0, b'MV\x00\x00')
    m.set_arg('nWidth', 0, struct.pack('<i', inp.get('width', 1366)))

    # C2DArray::Load: plant nSizeY (word at +0x22) = height so the
    # callers' inline GetHeight re-reads agree every loop iteration
    # (exe re-reads at 0x428e42, ours at its back-edge).
    m.add_stub({'name': 'C2DArray::Load', 'kind': 'code', 'addr': a('load'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'store_this',
                'stores': [(0x20, 4, inp['height']),
                           (0x22, 2, inp['height'])]})
    m.add_stub({'name': 'C2DArray::Demand', 'kind': 'code', 'addr': a('demand'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'rets': [inp['demand']]})
    m.add_stub({'name': 'C2DArray::Release', 'kind': 'code', 'addr': a('release'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    gal = {'name': 'C2DArray::GetAtLong', 'kind': 'code', 'addr': a('gal'),
           'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'arg_masks': [0, 0]}
    if inp.get('cell_keyed'):
        # Deciding set for the row-offset question: key each GetAtLong on
        # the CPoint it names ((x<<16)|y) instead of call order.  Order-based
        # rets cannot see a row shift; this set can.  Verdict: exe reads
        # colors at (0,0),(0,1),(0,2) then fills rows from (0,3) — its third
        # color-loop y-increment (0x428CDE inc esi / 0x428CDF store, between
        # call3 0x428CC0 and the *pnColor store 0x428CEE) leaves y=3, matching
        # ours' CPoint pt(0, 3).  Per-cell rets identical both sides; this
        # set is the regression tripwire for the row indexing.
        gal['action'] = 'point_key'
    else:
        gal['rets'] = _gal_rets(inp)
    m.add_stub(gal)
    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code', 'addr': a('fetch'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, None],
                'rets': [1] * len(inp['rows']),
                'rets_writes': [[(1, [SRC_CONST])]] * len(inp['rows'])})
    nw = {'name': 'operator_new[]', 'kind': 'code', 'addr': a('nw'),
          'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
          'action': 'bump_new'}
    if inp['new_null']:
        # rets-present overrides bump_new's retval; an EMPTY rets also
        # exhausts to 0, so the success path must omit the key entirely.
        nw['rets'] = [0]
    m.add_stub(nw)
    m.add_stub({'name': 'CProjectorSubtitlesLine::CProjectorSubtitlesLine',
                'kind': 'code', 'addr': a('elemctor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'ret': 'ecx'})
    m.add_stub({'name': 'CProjectorSubtitlesLine::~CProjectorSubtitlesLine',
                'kind': 'code', 'addr': a('elemdtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const CString&)',
                'kind': 'code', 'addr': a('cto'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'inline_ok': True, 'action': 'assign_ecx', 'deref': True,
                'ret': 'ecx'})
    m.add_stub({'name': 'CString::operator=(LPCSTR)',
                'kind': 'code', 'addr': a('ctostr'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'inline_ok': True, 'action': 'assign_ecx', 'deref': False,
                'ret': 'ecx'})
    if side == 'orig':
        m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('dl'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None]})
    else:
        m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('dl'),
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                    'arg_masks': [None, 0]})
        # ours-only: exe inlines empty CString init from its global
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto0'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    return m


SETS = {
    'success-3rows': {'height': 6, 'demand': 1, 'new_null': False,
                      'rows': ((10, 7001), (20, 7002), (30, 7003))},
    'demand-fail': {'height': 6, 'demand': 0, 'new_null': False,
                    'rows': ()},
    'new-null': {'height': 6, 'demand': 1, 'new_null': True,
                 'rows': ()},
    'cellkeyed-3rows': {'height': 6, 'demand': 1, 'new_null': False,
                        'cell_keyed': True, 'rows': ((0, 0), (0, 1), (0, 2))},
}
