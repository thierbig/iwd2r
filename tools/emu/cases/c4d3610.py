"""0x4D3610 CUIPanel::RenderDither(const CRect&) - differential emu case.

Shape (exe 0x4D3610..0x4D3801; ours
?RenderDither@CUIPanel@@QAEXABVCRect@@Z, src/CUIPanel.cpp:411): renders
the panel's dither overlay.

  1. m_pManager->field_2E ([mgr]+0x2E both) == 0 -> return, no calls.
  2. g_pBaldurChitin->cVideo.Is3dAccelerated() inline read at
     [chitin+0x91C] on BOTH sides (exe [0x8CF6DC]+0x91C; ours
     g_pBaldurChitin->cVideo with cVideo at 0x7EA, static_assert-pinned
     in CChitin.h, + m_bIs3dAccelerated at 0x132 -> the same final
     offset; planted per set).
  3. is3d -> exe builds 4 VERTEX_DESC floats from the rect (fild/fstp,
     alpha 0.5f) and calls the static CVidMode::RenderQuad(&verts, 4)
     (caller-cleans cdecl); ours the same qualified static call.
  4. else exe INLINES GetCurrentVideoMode ([chitin+0x3C4] then [+4] =
     the CVidInf receiver); a null mode only zeroes ebx (0x4d365d
     xor ebx,ebx) avoiding the [eax+4] deref - the exe STILL calls
     BKLock with ecx=0 (0x4d3680 -> 0x4d368a), and ours' unconditional
     pVidInf->BKLock(rBack) does the same, so the null lane matches
     (receiver 0 on both sides; verified in the vidmode-null set).
     ours calls CChitin::GetCurrentVideoMode out-of-line (ours-only
     inline_ok stub, ret = the same vidinf pointer).
     BKLock(&rBack) gate (compared stub; its ret is the FLIP knob):
       CVidPoly ctor (stack local), SetPoly(&verts, 4),
       BKRenderConvexPoly(&poly, &rect, 0xFF000000, 2, &rect), BKUnlock.
     The rect arg block is planted at one deterministic address so the
     four compared lanes (rClip ref, color, flags, ptRef) are real;
     &verts/&poly/rBack are per-side stack (masked).

Exe-only tail (NOT compared, structural deviation): the exe stores -1
to poly+0x20 (0x4d371a) and calls CWarp::TimerSynchronousUpdate(&poly)
(0x4d3725, direct call); ours' CVidPoly is a plain class without the
CWarp base (src/CVidPoly.h:28, members end at the +0x14 PMF), so ours
has neither the +0x20 member nor the call -> exe-only inline_ok stub.
Recorded as a deviation in the batch report, not silently dropped.
"""

CASE = {
    'name': 'CUIPanel::RenderDither(const CRect&)',
    'short': 'CUIPanel::RenderDither: field_2E guard, 3d/BK lanes, exe-only warp tail',
    'exe': 0x4D3610,
    'ours': ('map', '?RenderDither@CUIPanel@@QAEXABVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': (),
    'field_mapped': False,
    'extra': {
        'polyctor': 0x7C0DB0,
        'polyctor_ours': ('map', '??0CVidPoly@@QAE@XZ'),
        'setpoly': 0x7C18D0,
        'setpoly_ours': ('map', '?SetPoly@CVidPoly@@QAEXPAUCVIDPOLY_VERTEX@@G@Z'),
        'bklock': 0x79DD50,
        'bklock_ours': ('map', '?BKLock@CVidInf@@QAEHAAVCRect@@@Z'),
        'bkrender': 0x79E2D0,
        'bkrender_ours': ('map',
                          '?BKRenderConvexPoly@CVidInf@@QAEHPAVCVidPoly@@ABVCRect@@IIABVCPoint@@@Z'),
        'bkunlock': 0x79DDE0,
        'bkunlock_ours': ('map', '?BKUnlock@CVidInf@@QAEHXZ'),
        'renderquad': 0x7BD880,
        'renderquad_ours': ('map', '?RenderQuad@CVidMode@@SAXPBUVERTEX_DESC@@H@Z'),
        'tsync': 0x799CA0,
        'gvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'chitin': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    # deterministic order both sides
    this = blk_alloc(CASE['this_size'])
    mgr = blk_alloc(0x40)
    chitin = blk_alloc(0x2000)   # covers +0x91C (exe) and cVideo+0x132 (ours)
    vm = blk_alloc(8)
    vidinf = blk_alloc(8)
    rect = blk_alloc(16)
    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'], [('rclip', rect, 16, 'ref')])

    # rect (left, top, right, bottom) - the compared BK lanes point here
    m.uc.mem_write(rect, pack('<4i', 20, 30, 80, 90))
    m.uc.mem_write(this + 0, pack('<I', mgr))            # m_pManager
    m.uc.mem_write(mgr + 0x2E, pack('<I', inp['f2e']))   # field_2E
    m.uc.mem_write(a('chitin'), pack('<I', chitin))

    if side == 'orig':
        # exe inlines GetCurrentVideoMode: [chitin+0x3C4] -> [+4]
        m.uc.mem_write(chitin + 0x3C4, pack('<I', vm if inp['vidmode'] else 0))
        m.uc.mem_write(vm + 4, pack('<I', vidinf))
        is3d_off = 0x91C
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cc = layout.our_offsets(pdb, 'CChitin')
        assert cc['cVideo'][0] == 0x7EA
        is3d_off = cc['cVideo'][0] + 0x132
    m.uc.mem_write(chitin + is3d_off, pack('<I', inp['is3d']))

    # -- compared stubs ----------------------------------------------------
    m.add_stub({'name': 'CVidPoly::CVidPoly', 'kind': 'code',
                'addr': a('polyctor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidPoly::SetPoly', 'kind': 'code',
                'addr': a('setpoly'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, 0xFFFFFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidInf::BKLock', 'kind': 'code',
                'addr': a('bklock'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': inp['bklock']}})
    m.add_stub({'name': 'CVidInf::BKRenderConvexPoly', 'kind': 'code',
                'addr': a('bkrender'), 'conv': 'thiscall', 'nargs': 5,
                'pop': 20,
                'arg_masks': [None, None, 0xFFFFFFFF, 0xFFFFFFFF,
                              0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidInf::BKUnlock', 'kind': 'code',
                'addr': a('bkunlock'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidMode::RenderQuad', 'kind': 'code',
                'addr': a('renderquad'), 'conv': 'cdecl', 'nargs': 2,
                'pop': 0, 'arg_masks': [None, 0xFFFFFFFF],
                'default': {'ret': 0}})

    # -- exe-only tail (structural deviation, not compared) ----------------
    if side == 'orig':
        m.add_stub({'name': 'CWarp::TimerSynchronousUpdate', 'kind': 'code',
                    'addr': addrs['tsync'], 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'inline_ok': True})

    # -- ours-only inline_ok (exe inlines GetCurrentVideoMode) -------------
    if side == 'ours':
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': vidinf if inp['vidmode'] else 0},
                    'inline_ok': True})
    return m


W = dict(f2e=1, is3d=0, bklock=1, vidmode=1)

SETS = {
    # field_2E 0 -> no calls, no writes on either side.
    'guard-off':    dict(W, f2e=0),
    # Full BK lane: BKLock gate true -> ctor, SetPoly, render, unlock
    # (exe's warp tail dropped by inline_ok; the docstring records it).
    'bk-full':      dict(W),
    # FLIP: BKLock false -> the lane is [BKLock] alone on both sides,
    # proving the gate drives the whole poly tail.
    'bk-lock0':     dict(W, bklock=0),
    # is3d -> both sides converge on the static RenderQuad call (exe's
    # fild/fstp vertex build runs for real; only stack is written).
    'quad':         dict(W, is3d=1),
    # vidmode NULL: exe's guard only zeroes ebx (0x4d365d, no deref)
    # and still calls BKLock(ecx=0); ours passes 0 too -- both lanes
    # call the same stubs with receiver 0.  Pins the null-receiver
    # flow as identical.
    'vidmode-null': dict(W, vidmode=0),
}
