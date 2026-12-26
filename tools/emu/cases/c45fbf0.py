"""0x45FBF0 CGameAIBase::DoubleClickRButtonPoint() -> SHORT.

Double-click at the current action's point: dest = m_curAction.m_dest
(exe 0x45fbf7/0x45fbfe load +0x540/+0x544 = m_curAction 0x476 + inner
0xCA/0xCE, src/CAIAction.h:105 static_assert), speed =
(SHORT)m_curAction.m_specificID (exe 0x45fbf0 dword load), MoveCursor
0x45f6d0(dest, speed), and only when it returns ACTION_DONE (word
ds:0x8485c4, exe 0x45fc10) the double-click is delivered to the world
engine: g_pBaldurChitin -> m_pEngineWorld -> OnRButtonDown / OnRButtonUp
/ OnRButtonDblClk / OnRButtonUp (vtable slots +0x90 / +0x94 / +0x8c /
+0x74, exe 0x45fc28/0x45fc3d/0x45fc52/0x45fc67, CPoint by value pushed
y then x), return ACTION_DONE.  Non-DONE passes MoveCursor's word
straight out (jne 0x45fc73) with the tail skipped.

exe INLINES the engine-world tail into 0x45FBF0 (0x45fc19-0x45fc6d);
ours keeps DoubleClickRButton out-of-line (src/CGameAIBase.cpp:3423
"NOTE: Inlined", called at :3434) but its body is the same four-call
shape against the same fixtures, so the recorded stub call stream
matches -- three DISTINCT vstubs (Down/Up/DblClk) prove the exe's exact
slot order 0x70, 0x74, 0x6c, 0x74 on both sides.

MoveCursor itself runs REAL on both sides (c45f6d0 covers its math;
here it is the bridge whose return steers the tail), so the case drives
its full periphery: GetViewPosition (discarded), SetViewPosition (the
observable on non-DONE arms), GetCursorPos, and ours' out-of-line
GetArea/GetInfinity (inline_ok, receiver routed to area+0x4cc so both
sides hand CInfinity the same `this`).

PINNED (sets 4/5): the exe loads the speed argument as the full DWORD
[m_curAction.m_specificID] (0x45fbf0 mov eax,[ecx+0x52c]) while ours
zero-extends the low WORD -- the same dead-through-the-callee pair
c45f980 sets 5/6 prove (MoveCursor consumes speed as a SHORT on both
sides, c45f6d0 docstring movsx/cwde).

Fixtures: fake chitin so BOTH sides read their own m_pEngineWorld
offset (exe src /* 1C88 */ comment; ours read live from the build PDB)
and land on one shared world object with a fake vtable (slots +0x6c /
+0x70 / +0x74 -- CScreenWorld : CBaldurEngine, src/CScreenWorld.h:61-63
matches the exe listing bytes on both images); dest seeded straight into
m_curAction.m_dest x/y at each side's own live offsets (exe 0x476+0xCA /
0x476+0xCE; ours the build PDB's CAIAction m_dest -- CAIAction is
#pragma pack(push,2) with static_asserts pinning inner 0xCA, so the
totals agree at 0x540/0x544 on both sides).
"""

import struct

VT_ONRB = 0x800
VT_ONRU = 0x900
VT_RDBLCLK = 0xA00
INF_DELTA = 0x4CC        # exe CGameArea m_cInfinity, src /* 04CC */ comment

_GEO = {}                # side -> {'world','spec','dx','dy'}


def _geo(side, pe):
    """Per-side offsets: chitin m_pEngineWorld and the m_curAction inner
    fields (m_specificID, m_dest.x/.y).  exe from the src /* XXXX */
    comments (vanilla literals, never rots); ours live from the build
    PDB so a main-side layout move fails loudly instead of silently."""
    if side not in _GEO:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            ai = layout.exe_offsets_dir('CAIAction', src)
            _GEO[side] = {
                'world': layout.exe_offsets_dir(
                    'CBaldurChitin', src)['m_pEngineWorld'],
                'spec': ai['m_specificID'],
                'dx': ai['m_dest'],
                'dy': ai['m_dest'] + 4}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            ai = layout.our_offsets(pdb, 'CAIAction')
            _GEO[side] = {
                'world': layout.our_offsets(
                    pdb, 'CBaldurChitin')['m_pEngineWorld'][0],
                'spec': ai['m_specificID'][0],
                'dx': ai['m_dest'][0],
                'dy': ai['m_dest'][0] + 4}
    return _GEO[side]


CASE = {
    'name': 'CGameAIBase::DoubleClickRButtonPoint',
    'short': 'AIBase::DoubleClickRButtonPoint',
    'exe': 0x45FBF0,
    'ours': 'CGameAIBase::DoubleClickRButtonPoint',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': ('m_pArea', 'm_curAction'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gvp_orig': 0x5CECB0,
              'gvp_ours': ('map', '?GetViewPosition@CInfinity@@QAEXAAH0@Z'),
              'svp_orig': 0x5D11F0,
              'svp_ours': ('map', '?SetViewPosition@CInfinity@@QAEHHHE@Z'),
              'gcp_orig': 0x8474D4,
              'gcp_ours': ('map', '?GetCursorPos@@YAHPAUPOINT@@@Z'),
              'getarea_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
              'getinf_ours': ('map', '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ')},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    geo = _geo(side, pe)
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x600)                # fake CGameArea, never deref'd
    pt = blk_alloc(8)
    chitin = blk_alloc(0x2000)
    world = blk_alloc(0x40)
    vt_world = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.uc.mem_write(pt, struct.pack('<ii', *inp['dest']))
    # chitin -> m_pEngineWorld at each side's own offset -> shared world
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['world'], struct.pack('<I', world))
    m.uc.mem_write(world, struct.pack('<I', vt_world))
    m.uc.mem_write(vt_world + 0x8C, struct.pack('<I', STUB_PAGE + VT_RDBLCLK))
    m.uc.mem_write(vt_world + 0x90, struct.pack('<I', STUB_PAGE + VT_ONRB))
    m.uc.mem_write(vt_world + 0x94, struct.pack('<I', STUB_PAGE + VT_ONRU))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    # m_curAction.m_dest.x/.y and .m_specificID at each side's own live
    # offsets -- exe 0x476+0xCA/0xCE/0xB6 = 0x540/0x544/0x52c.
    m.set_this(off['m_curAction'] + geo['dx'], struct.pack('<i', inp['dest'][0]))
    m.set_this(off['m_curAction'] + geo['dy'], struct.pack('<i', inp['dest'][1]))
    m.set_this(off['m_curAction'] + geo['spec'],
               struct.pack('<i', inp['specificId']))

    # world-engine virtuals (slots +0x6c/+0x70/+0x74, CPoint by value:
    # the recorded args are the observable -- engine this + x + y; the
    # three distinct stubs prove the Down,Up,DblClk,Up order).
    m.add_stub({'name': 'CScreenWorld::OnRButtonDown', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONRB, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::OnRButtonUp', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONRU, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::OnRButtonDblClk', 'kind': 'code',
                'addr': STUB_PAGE + VT_RDBLCLK, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # MoveCursor periphery, c45f6d0 verbatim.
    m.add_stub({'name': 'CInfinity::GetViewPosition', 'kind': 'code',
                'addr': addrs['gvp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::SetViewPosition', 'kind': 'code',
                'addr': addrs['svp_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'GetCursorPos', 'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['gcp_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1, 'writes': [(0, [inp['mouse'][0],
                                                      inp['mouse'][1]])]}})
    if side == 'ours':
        # exe inlines both; ours calls them (inline_ok keeps the call
        # list comparable); GetInfinity routes the receiver so both
        # sides hand CInfinity the same address.
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['getarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': area}})
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['getinf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': area + INF_DELTA}})
    return m


SETS = {
    # 1. done-window interior (mouse == dest) -> the four world calls in
    #    exe slot order +0x70,+0x74,+0x6c,+0x74, returns ACTION_DONE
    's01-done-tail-fires': dict(dest=(300, 200), mouse=(300, 200), specificId=7),
    # 2. chase arm: MoveCursor returns ACTION_INTERRUPTABLE, passed
    #    straight out, tail skipped
    's02-chase-passthrough': dict(dest=(300, 200), mouse=(100, 100), specificId=7),
    # 3. snap arm: specificID 0 -> SetViewPosition(pt, 1), ACTION_DONE,
    #    tail fires even with the mouse far away
    's03-snap-zero-specificid': dict(dest=(120, 90), mouse=(500, 400), specificId=0),
    # 4. negative specificId: exe pushes 0xfffffffe, ours movzx pushes
    #    0x0000fffe -- MoveCursor's SHORT consumption makes it dead
    's04-specificid-negative': dict(dest=(300, 200), mouse=(300, 200), specificId=-2),
    # 5. upper word nonzero: exe pushes 0x00010002, ours 0x00000002 --
    #    same SHORT speed through the callee
    's05-specificid-upper-word': dict(dest=(300, 200), mouse=(300, 200),
                                      specificId=0x10002),
    # 6. negative dest through the whole tail
    's06-negative-point': dict(dest=(-50, -70), mouse=(-50, -70), specificId=3),
    # 7. zero dest, mouse snapped onto it -> tail with (0, 0)
    's07-zero-point': dict(dest=(0, 0), mouse=(0, 0), specificId=7),
    # 8. done-window edges: dx == +4*speed, dy == +3*speed exactly
    's08-done-window-edge': dict(dest=(108, 103), mouse=(100, 100), specificId=2),
    # 9. quadrant arm out of the window -> interruptable, no tail
    's09-quadrant-no-tail': dict(dest=(109, 107), mouse=(100, 100), specificId=7),
    # 10. speed 16384: (SHORT)(4*speed) wraps to 0 -> diagonal chase
    's10-speed-wrap-16384': dict(dest=(101, 100), mouse=(100, 100), specificId=16384),
    # 11. extreme dest coordinates (SHORT edges) with the tail firing
    's11-extreme-point': dict(dest=(32767, -32768), mouse=(32767, -32768),
                              specificId=1),
}
