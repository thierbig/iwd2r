"""0x553D00 CVisibilityMap::BltFogOWar3d(x, y, rDest, tileCode) — static, cdecl.

Shape (exe 0x553D00..0x553E90, caller cleans 16; rDest is a DEAD argument
on both sides — exe never reads [esp+0xC] past the prologue, ours' body
never names rDest):
  * vidmode chain INLINED in the exe (g_pChitin 0x8CF6D8 -> [eax+0x3C4]
    pActiveEngine -> test/je NULL path -> [eax+4] pVidMode); ours calls
    g_pChitin->GetCurrentVideoMode() (src/CChitin.cpp:2437, same chain).
    ApplyFadeAmount(COLORREF) then runs REAL both sides (exe 0x795FB0 /
    ours ?ApplyFadeAmount@CVidMode@@QAEII@Z): both gate on the CHITIN's
    m_bIs3dAccelerated (exe [g_pChitin+0x91C] @0x795F17; ours
    g_pChitin->cVideo.m_bIs3dAccelerated, src/CVidMode.cpp:637) so a NULL
    vidmode is never dereferenced while is3d != 0.
  * shade statics: three floats per channel, (byte(rgb)*255^-1) — the
    input color is the LITERAL RGB(0,0,0) (exe push 0 @0x553d6a) so every
    shade float is 0.0f on both sides whatever is3d/m_nFade say; stored to
    FOGOWARSHADE / EXPLORESHADE / CLEARSHADE (image lane, 16 bytes each —
    the untouched 4th POLYCOLOR dword is the exe's compiled-in 0.5f/1.0f
    sentinel, byte-identical in ours' .data, so an overrun store shows).
  * loop nQuad 0..3: bl = (byte & [0x84edee]=0xf0) >> [0x84edef]=4 (HIGH
    nibble -> fogWar), al = (byte & [0x84edec]=0xf) >> [0x84eded]=0 (LOW
    nibble -> explored); r.SetRect(cx, cy, cx+32, cy+32) via the exe's
    IAT slot 0x8474cc = user32!SetRect (call ebp @0x553e60), ours inlines
    CRect::SetRect to four stores (no call — verified in the built exe);
    the exe's import call is an inline_ok stub so the unequal call
    streams compare clean; fogWar != explored -> BltVisibility3d(fogWar, &r)
    (0x554170); always BltExploration3d(explored, &r) (0x553EA0).
    Ours: same constants (src/CVisibility.cpp:89-98) and the same order
    (src/CVisibility.cpp:1336-1350).

Stubs: the two 3d blitters are stubbed BOTH sides (their bodies walk the
software surface stack).  arg0 is compared at the BYTE (arg_masks 0xFF):
the exe pushes the dword at [esp+0x50]/[esp+0x48] whose upper three bytes
are stale stack (only `mov byte` wrote them @0x553e46/0x553e4a).  arg1
(&r) is compared by arg_cstr — the pointed-to rect bytes, not the pointer
(the two images place their stack locals at different addresses): the
token is the rect's first nonzero run, so a wrong cx shows up as a
different token in every set with x != 0 (the +32/y arms are pinned by
the listings above).

Fixture mirrors c795f10: chitin block at BLK_LO+0x2000 with g_pChitin ->
chitin; chitin+0x3C4 (exe) / CChitin::pActiveEngine (ours, static_assert
pinned) -> engine block; engine+4 (exe) / CWarp::pVidMode (ours) ->
vidmode block; m_bIs3dAccelerated at exe +0x91C / ours nested
CChitin.cVideo; m_nFade byte at exe vidmode+0x49 / ours CVidMode::m_nFade
(read only on the is3d == 0 arm: 0 * fade / 20 == 0 either way).

Sets cover: differing nibbles (both blitters fire), equal nibbles
(exploration only), zero codes, negative coords, NULL rDest (dead arg),
NULL pActiveEngine (vidmode NULL, is3d=1 keeps ApplyFadeAmount
this-free), is3d=0 (fade arm runs, m_nFade/NUM_FADE_FRAMES read).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVisibilityMap::BltFogOWar3d',
    'short': 'VisMap::BltFogOWar3d',
    'exe': 0x553D00,
    'ours': 'CVisibilityMap::BltFogOWar3d',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'image': [
        {'name': 'FOGOWARSHADE', 'orig': 0x8AE818,
         'ours': ('map', '?FOGOWARSHADE@CVisibilityMap@@2UPOLYCOLOR@@A'),
         'size': 16},
        {'name': 'EXPLORESHADE', 'orig': 0x8AE828,
         'ours': ('map', '?EXPLORESHADE@CVisibilityMap@@2UPOLYCOLOR@@A'),
         'size': 16},
        {'name': 'CLEARSHADE', 'orig': 0x8E1810,
         'ours': ('map', '?CLEARSHADE@CVisibilityMap@@2UPOLYCOLOR@@A'),
         'size': 16},
    ],
    'extra': {
        'gpchitin': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'blv': 0x554170,   # exe BltVisibility3d (call @0x553e72)
        'blv_ours': ('map', '?BltVisibility3d@CVisibilityMap@@SAXEABVCRect@@@Z'),
        'blx': 0x553EA0,   # exe BltExploration3d (call @0x553e84)
        'blx_ours': ('map', '?BltExploration3d@CVisibilityMap@@SAXEABVCRect@@@Z'),
    },
    'returns': 'void',
}

_OFFS = {}

_EXE_OFFS = {
    'pae': 0x3C4,   # CChitin::pActiveEngine ([eax+0x3c4])
    'pvm': 4,       # CWarp::pVidMode ([eax+4])
    'is3d': 0x91C,  # CChitin m_bIs3dAccelerated (0x795F17)
    'fade': 0x49,   # CVidMode m_nFade (in_ECX+0x49, 795FB0)
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'pae': layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0],
            'pvm': layout.our_offsets(pdb, 'CWarp')['pVidMode'][0],
            'is3d': layout.nested_offset(pdb, 'CChitin',
                                         ('cVideo', 'm_bIs3dAccelerated')),
            'fade': layout.our_offsets(pdb, 'CVidMode')['m_nFade'][0],
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    off = _build_offsets(side, pe)
    BLK_PTR[0] = BLK_LO

    xcell = blk_alloc(4)
    ycell = blk_alloc(4)
    rdcell = blk_alloc(4)
    rdest = blk_alloc(16) if inp['rDest'] else 0
    tc = blk_alloc(4)
    engine = blk_alloc(0x10)
    vidmode = blk_alloc(0x100)
    chitin = BLK_LO + 0x2000
    dummy = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'cdecl', dummy, 0x10,
                [('x', xcell, 4, 'val'), ('y', ycell, 4, 'val'),
                 ('rDest', rdcell, 4, 'val'), ('tileCode', tc, 4, 'ref')])
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 1, struct.pack('<i', inp['y']))
    # rDest is pushed as a raw pointer value ('val' cell holding the
    # address): NULL in the null-rdest set, a real block otherwise — the
    # argument is dead on both sides, nothing ever reads through it.
    m.set_arg('rDest', 2, struct.pack('<I', rdest))
    m.uc.mem_write(tc, struct.pack('<4B', *inp['tc']))

    # g_pChitin -> chitin -> engine -> vidmode; seed the 3D flag (gates
    # ApplyFadeAmount's early-out on both sides) and m_nFade.
    m.uc.mem_write(a('gpchitin'), struct.pack('<I', chitin))
    if inp['engine']:
        m.uc.mem_write(chitin + off['pae'], struct.pack('<I', engine))
        m.uc.mem_write(engine + off['pvm'], struct.pack('<I', vidmode))
    m.uc.mem_write(chitin + off['is3d'], struct.pack('<I', inp['is3d']))
    m.uc.mem_write(vidmode + off['fade'], struct.pack('<B', inp['fade']))

    # the two 3d blitters: compared void stubs, BYTE arg0 (stale upper
    # bytes in the exe's push), rect contents as the arg1 token.
    m.add_stub({'name': 'BltVisibility3d', 'kind': 'code', 'addr': a('blv'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0xFF, None], 'arg_cstr': [False, True]})
    m.add_stub({'name': 'BltExploration3d', 'kind': 'code', 'addr': a('blx'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0xFF, None], 'arg_cstr': [False, True]})
    if side == 'orig':
        # the exe reaches Win32 SetRect through its IAT (mov ebp,
        # [0x8474cc] @0x553d97, call ebp @0x553e60); without a stub the
        # emu executes the slot's bound-thunk image content as code.
        # ours' compiled body inlines CRect::SetRect into four stores
        # (compat CRect::SetRect is itself inline) — no ours-side call
        # exists, so the exe's import calls are inline_ok and leave the
        # compared call stream.
        m.add_stub({'name': 'user32!SetRect@20', 'kind': 'iat',
                    'addr': 0x8474CC, 'conv': 'stdcall', 'nargs': 5,
                    'pop': 20, 'action': 'write_args', 'inline_ok': True})
    return m


_BASE = dict(x=96, y=64, tc=(0x3A, 0x55, 0x10, 0xAF), rDest=1,
             engine=1, is3d=1, fade=200)

SETS = {k: dict(_BASE, **v) for k, v in {
    # differing nibbles in all four quadrants -> BltVisibility3d fires
    # 4x (codes 3/A, 5/5-equal skipped, 1/0, A/F) + BltExploration3d 4x.
    'mixed':        dict(),
    # all four quadrants equal-nibble (0x55) -> BltVisibility3d never
    # fires, BltExploration3d 4x with code 5.
    'equal-nibble': dict(tc=(0x55, 0x55, 0x55, 0x55)),
    # zero codes everywhere: equal, exploration-only, code 0.
    'zero-codes':   dict(tc=(0, 0, 0, 0), x=0, y=0),
    # negative coords exercise the signed quadrant math (cx=-32, cy=-64,
    # cx+32=0, cy+32=-32).
    'neg-coords':   dict(x=-32, y=-64, tc=(0x27, 0x99, 0x40, 0xC3)),
    # dead argument: NULL rDest changes nothing on either side.
    'null-rdest':   dict(rDest=0),
    # pActiveEngine NULL -> GetCurrentVideoMode() NULL; is3d=1 keeps
    # ApplyFadeAmount this-free on both sides (gate reads the chitin).
    'null-engine':  dict(engine=0),
    # 3D flag clear: the fade arm runs (0 * fade / 20 == 0), m_nFade and
    # NUM_FADE_FRAMES are actually read on both sides.
    'is3d-0':       dict(is3d=0, fade=137),
}.items()}
