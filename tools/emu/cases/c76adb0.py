"""CASE 0x76ADB0 CSpawn::SelectSpawnPoint(CGameArea*, const CRect&, int)

(ours ?SelectSpawnPoint@CSpawn@@QAEHPAVCGameArea@@ABVCRect@@H@Z,
src/CSpawn.cpp:1271; exe `ret 0xc` = 3 stack args + this = the same
signature; args 2/3 are read by NEITHER side -- exe never touches
[esp+0x34]/[esp+0x38], ours never names rect/a3.)  Body decode,
ghidra-exports/decompile/76ADB0.c + full exe disasm 0x76ADB0..0x76B11A:

  - explicit mode (this+0x106 == 3, 0x76ADC6): exe asserts
    mpExplicitSpawnPoint (this+0x112) non-NULL via CUtil::UtilAssert
    (0x780C00, cdecl -- fixtures keep it non-NULL so the assert call
    never fires on either side), then INLINE-EXPANDS
    CSpawnPointVar::GetValue (0x76ADF9..0x76AE24 == ours real
    0x7DE460): GetGlobalVariable(&mScope, &mLabel, 0), splits
    [gv+0x28] into x = (v >> 16) & 0xFFFF -> this+0xFA,
    y = v & 0xFFFF -> this+0xFE; facing: if this+0x116 && this+0x11A
    non-NULL, a SECOND GetGlobalVariable and [gv+0x28] & 0xF ->
    this+0x102; else 0; return TRUE.  GetGlobalVariable (exe 0x4686C0 /
    ours 0x4D4250, static cdecl, caller cleans 0xC) is the ONLY stub
    kept in the compared call lane: 2 calls per side in the explicit
    set, identical (blk, blk+4, 0) / (blk, blk, 0) args, same gv ret.
  - array path: m_nSize (this+0xE6) <= 0 exe-asserts (0x5CC) and the
    nSize < 1 arm writes this+0xFA/0xFE = 0 and returns TRUE
    (0x76AEAD..0x76AEC9) while ours returns FALSE -- UNEXERCISED
    (fixtures use nSize = 2; the exe arm sits behind the assert).
  - GetSpawnPointIndex (exe 0x76AD20 / ours 0x7DE3A0) stubbed ret 0
    both sides (rand()/global-hash machinery; ret 0 = the wrap-quirk
    baseline).  exe SAVES it at [esp+0x14]; the FINDSAFEST loop
    advances ebx past the saved copy (ours mutates PointIndex the same
    way), and the SPAWN_IGNORE_CAN_SEE tail (0x76B0D7) restores the
    ORIGINAL index while ours tail-picks mSpawnPointArray[0] --
    indistinguishable while GetSpawnPointIndex returns 0, noted in the
    evidence doc.
  - FINDSAFEST (flags & 0x200000, 0x76AEE6): pick iff
    !IsVisible(0x76BCD0) && !IsInViewport(0x76BD20) -- the exe inlines
    CSpawnPoint::IsSafeLocation here; ours calls it out-of-line
    (NOTE: Inlined., src/CSpawn.cpp:1669).  IsSafeLocation is stubbed
    OURS-ONLY with the ret the exe's inlined pair would produce.
  - main loop (0x76AF37): exe inlines CSpawnPoint::IsVisible as
    PointToTile (0x76B120) + IsTileVisible (0x553C00) and, in the
    !IsTileVisible arm, calls IsInViewport (0x76BD20) out-of-line; the
    otherwise-arm rebuilds the tile inline (area word +0x866 = the
    CVisibilityMap width, vmap at area+0x860) and the viewport RECT
    from area +0x514/0x518/0x51C/0x520/0x55C/0x560, then
    user32!PtInRect through IAT slot 0x8474F8.  pick iff
    (!IsVisible || !IsInViewport || flags & 0x40000) == ours
    (src/CSpawn.cpp:1310).  Wrap quirk matches: exe `mov ebx,1`
    (0x76B048) == ours `PointIndex = 1` (NOTE in source).
  - IsVisible / IsInViewport / IsSafeLocation / PointToTile /
    IsTileVisible / PtInRect stubs are inline_ok: the two sides reach
    the same decisions through different call SHAPES (ours NOTE:
    Uninline. comments document the on-purpose out-of-line versions),
    so only the STATE lane and the GGV call lane are compared; each
    set drives every side's predicate chain with rets that encode the
    same world (e.g. 'pick-hidden': ours IsSafe=1 == exe
    !IsTileVisible && !IsInViewport).

Fixture: sizeof(CSpawn)=0x142 receiver with mSpelectedPoint vptr and
point vptrs seeded equal (neither side stores them), 2-element
mSpawnPointArray over two 0x10 CSpawnPoint blobs {vptr, x@4, y@8,
facing@0xC}, sentinel values in this+0xFA/0xFE/0x102 (no-pick sets
must leave them untouched), 0x870-byte CGameArea stand-in (exe reads
word +0x866 and address-only vmap at +0x860), CSpawnPointVar
{CString mScope@0, CString mLabel@4}, facing CString pair, 0x54-byte
CVariable with +0x28 = 0x56781234 (x = 0x5678, y = 0x1234, facing 4).
Six sets: explicit, pick-hidden, no-pick (ret FALSE, sentinels
intact), ignore-can-see (the flag makes the main-loop condition true
on iteration 1: both sides pick point[0] and return TRUE -- the exe
tail at 0x76B0D7 / ours' mSpawnPointArray[0] fallback stay
unexercised), findsafest (pick), findsafest-nopick (FINDSAFEST wrap +
fall-through to main loop, ret FALSE, sentinels intact).
"""

import struct

CASE = {
    'name': 'CSpawn::SelectSpawnPoint',
    'short': 'SelectSpawnPoint',
    'exe': 0x76ADB0,
    'ours': ('map', '?SelectSpawnPoint@CSpawn@@QAEHPAVCGameArea@@ABVCRect@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CSpawn',
    'this_size': 0x142,
    'members': ('SpawnFlags', 'mSpawnPointArray', 'mSpelectedPoint',
                'mPointSelectMode', 'mpExplicitSpawnPoint',
                'pExplicitSpawnFacingScope', 'pExplicitSpawnFacingLabel'),
    'field_mapped': True,
    'returns': 'u32',
    'vptr_norm': False,
    'extra': {
        'ggi_orig': 0x76AD20,
        'ggi_ours': ('map', '?GetSpawnPointIndex@CSpawn@@QAEHXZ'),
        'ggv_orig': 0x4686C0,
        'ggv_ours': ('map',
                     '?GetGlobalVariable@CGameAIBase@@SAPAVCVariable@@'
                     'ABVCString@@0H@Z'),
        'iv_orig': 0x76BCD0,
        'iv_ours': ('map', '?IsVisible@CSpawnPoint@@QAEHPAVCGameArea@@@Z'),
        'invp_orig': 0x76BD20,
        'invp_ours': ('map',
                      '?IsInViewport@CSpawnPoint@@QAEHPAVCGameArea@@@Z'),
        'ivsafe_ours': ('map',
                        '?IsSafeLocation@CSpawnPoint@@QAEHPAVCGameArea@@@Z'),
        'ptt_orig': 0x76B120,
        'itv_orig': 0x553C00,
        'ptin_orig': 0x8474F8,          # exe IAT slot for user32!PtInRect
        'ptin_ours': ('import', 'PtInRect'),
    },
}

SP_VPTR = 0x20000010            # planted vptr seeds, unread by either side
SEL_VPTR = 0x20000020

SETS = {
    'explicit':   {'mode': 3, 'flags': 0x00000000, 'ggv': 1},
    'pick-hidden': {'mode': 1, 'flags': 0x00000000, 'safe': 1,
                    'tilevis': 0, 'invp': 0},
    'no-pick':    {'mode': 1, 'flags': 0x00000000, 'safe': 0,
                   'iv_orig': 1, 'iv_ours': 1, 'invp': 1,
                   'tilevis': 1, 'ptin': 1},
    'ignore-can-see': {'mode': 1, 'flags': 0x00040000, 'safe': 0,
                       'iv_ours': 1, 'invp': 1, 'tilevis': 1, 'ptin': 1},
    'findsafest': {'mode': 1, 'flags': 0x00200000, 'safe': 1,
                   'iv_orig': 0, 'invp': 0},
    'findsafest-nopick': {'mode': 1, 'flags': 0x00200000, 'safe': 0,
                          'iv_orig': 0, 'iv_ours': 1, 'invp': 1,
                          'tilevis': 1, 'ptin': 1},
}

OFFS = (            # (class, (path,), exe literal) -- ours-side live check
    ('CSpawn', ('SpawnFlags',), 0xC),
    ('CSpawn', ('mSpawnPointArray',), 0xDE),
    ('CSpawn', ('mSpawnPointArray', 'm_pData'), 0xE2),
    ('CSpawn', ('mSpawnPointArray', 'm_nSize'), 0xE6),
    ('CSpawn', ('mSpelectedPoint',), 0xF6),
    ('CSpawn', ('mSpelectedPoint', 'mLocation'), 0xFA),
    ('CSpawn', ('mSpelectedPoint', 'mFacing'), 0x102),
    ('CSpawn', ('mPointSelectMode',), 0x106),
    ('CSpawn', ('mpExplicitSpawnPoint',), 0x112),
    ('CSpawn', ('pExplicitSpawnFacingScope',), 0x116),
    ('CSpawn', ('pExplicitSpawnFacingLabel',), 0x11A),
    ('CSpawnPoint', ('mLocation',), 4),
    ('CSpawnPoint', ('mFacing',), 0xC),
    ('CVariable', ('m_intValue',), 0x28),
    ('CSpawnVar', ('mScope',), 0),
    ('CSpawnVar', ('mLabel',), 4),
)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    arr = blk_alloc(8)
    pt0 = blk_alloc(0x10)
    pt1 = blk_alloc(0x10)
    area = blk_alloc(0x870)
    spvar = blk_alloc(8)
    sc2 = blk_alloc(4)
    lb2 = blk_alloc(4)
    gv = blk_alloc(0x54)
    rect = blk_alloc(0x10)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', area, 4, 'val'), ('rect', rect, 4, 'ref'),
                 ('a3', a3, 4, 'val')])
    m.set_arg('pArea', 0, struct.pack('<I', area))
    m.set_arg('a3', 0, struct.pack('<i', 7))

    if side != 'orig':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        for cls, path, off in OFFS:
            got = layout.nested_offset(pdb, cls, path)
            assert got == off, (cls, path, hex(got), hex(off))

    def dw(off, v):
        m.uc.mem_write(this + off, struct.pack('<I', v))

    dw(0xC, inp.get('flags', 0))               # SpawnFlags
    dw(0xDE + 4, arr)                   # mSpawnPointArray.m_pData
    dw(0xDE + 8, 2)                     # mSpawnPointArray.m_nSize
    m.uc.mem_write(arr, struct.pack('<II', pt0, pt1))
    for i, (vp, x, y, f) in enumerate(((SP_VPTR, 0x301, 0x401, 2),
                                       (SP_VPTR, 0x501, 0x601, 5))):
        p = pt0 if i == 0 else pt1
        m.uc.mem_write(p, struct.pack('<Iiii', vp, x, y, f))
    dw(0xF6, SEL_VPTR)                  # mSpelectedPoint vptr seed
    dw(0xFA, 0x11111111)                # sentinels: no-pick must leave
    dw(0xFE, 0x22222222)                # these untouched
    dw(0x102, 0x33)
    dw(0x106, inp.get('mode', 0))              # mPointSelectMode
    dw(0x112, spvar)                    # mpExplicitSpawnPoint
    dw(0x116, sc2)                      # pExplicitSpawnFacingScope
    dw(0x11A, lb2)                      # pExplicitSpawnFacingLabel
    m.uc.mem_write(spvar, struct.pack('<II', 0x20000040, 0x20000050))
    m.uc.mem_write(gv + 0x28, struct.pack('<i', 0x56781234))
    m.uc.mem_write(area + 0x866, struct.pack('<H', 0x40))

    # compared call lane: GetGlobalVariable, 2 calls/side in the
    # explicit set, identical args (deterministic blks) and ret.
    m.add_stub({'name': 'GGV', 'kind': 'code', 'addr': addrs['ggv_' + side],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': gv}})
    # decision stubs (dropped from the call lane -- the sides disagree
    # on SHAPE on purpose, see NOTE comments; state + GGV carry proof)
    m.add_stub({'name': 'GetSpawnPointIndex', 'kind': 'code',
                'addr': addrs['ggi_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'IsVisible', 'kind': 'code',
                'addr': addrs['iv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 1],
                'inline_ok': True,
                'default': {'ret': inp.get('iv_orig', 0) if side == 'orig'
                            else inp.get('iv_ours', 0)}})
    m.add_stub({'name': 'IsInViewport', 'kind': 'code',
                'addr': addrs['invp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 1],
                'inline_ok': True, 'default': {'ret': inp.get('invp', 0)}})
    if side != 'orig':
        m.add_stub({'name': 'IsSafeLocation', 'kind': 'code',
                    'addr': addrs['ivsafe_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 1],
                    'inline_ok': True, 'default': {'ret': inp.get('safe', 0)}})
    else:
        # exe inlines IsVisible as PointToTile + IsTileVisible in the
        # main loop, and the viewport arm as inline tile recompute +
        # user32!PtInRect via the IAT; ours reaches IsInViewport via
        # its out-of-line stub above and never calls these three.
        m.add_stub({'name': 'PointToTile', 'kind': 'code',
                    'addr': addrs['ptt_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'inline_ok': True, 'default': {'ret': 0x4242}})
        m.add_stub({'name': 'IsTileVisible', 'kind': 'code',
                    'addr': addrs['itv_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'inline_ok': True,
                    'default': {'ret': inp.get('tilevis', 0)}})
        m.add_stub({'name': 'USER32 PtInRect', 'kind': 'iat',
                    'addr': addrs['ptin_orig'], 'conv': 'stdcall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'default': {'ret': inp.get('ptin', 0)}})
    return m
