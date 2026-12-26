"""0x45FB70 CGameAIBase::ClickRButtonObject(target) -> SHORT.

Right-click on a world object: NULL target -> word ds:0x8485ca
(ACTION_ERROR, exe 0x45fb7d; ours computes lea eax,[ecx-2] at its map
0x4C07DD -- same AX under returns 'u16'), else target->GetPos() (virtual
slot +0x1c, exe 0x45fb8b / ours 0x4C07E9 -- src/CGameObject.h GetPos is
slot 001C on both), speed = (SHORT)m_curAction.m_specificID, MoveCursor
0x45f6d0, and only when it returns ACTION_DONE (word ds:0x8485c4, exe
0x45fba7 / ours cmp ax,-1 0x4C0805) the click is delivered to the world
engine: g_pBaldurChitin -> m_pEngineWorld -> OnRButtonDown / OnRButtonUp
(vtable slots +0x90 / +0x94, CPoint by value pushed y then x), return
ACTION_DONE.  Non-DONE passes MoveCursor's word straight out.

exe INLINES the engine-world tail into 0x45FB70 (0x45fbb0-0x45fbdf);
ours keeps ClickRButton out-of-line (its source NOTE: Uninline; ours'
map body calls it via the ILT at 0x4C080F) but the out-of-line body at
map 0x4C0780 is the same shape: [g_pBaldurChitin] -> +0x1c88 ->
[ecx] slot +0x90 then +0x94, y then x, or eax,-1 -- so with the same
fixtures the recorded stub call stream matches.  MoveCursor itself runs
REAL on both sides (c45f6d0 covers its math; here it is the bridge
whose return steers the tail), so the case drives its full periphery:
GetViewPosition (discarded), SetViewPosition (the observable on
non-DONE arms), GetCursorPos, and ours' out-of-line GetArea/GetInfinity
(inline_ok, receiver routed to area+0x4cc so both sides hand
CInfinity the same `this`).

PINNED (sets 5/6): the exe loads the speed argument as the full DWORD
[m_curAction.m_specificID] (0x45fb8e mov ecx,[esi+0x52c]) while ours
zero-extends the low WORD (0x4C07F3 movzx eax,word ptr [esi+0x52c]).
The difference is dead through the callee -- MoveCursor consumes speed
as a SHORT on both sides (c45f6d0 docstring, movsx/cwde) -- and sets
5/6 prove it: negative specificId and an upper-word-nonzero specificId
reach MoveCursor with identical 16-bit speeds and identical stub
streams.  No arg masks anywhere.

Fixtures: fake chitin so BOTH sides read their own m_pEngineWorld
offset (exe src /* 1C88 */ comment; ours read live from the build PDB)
and land on one shared world object with a fake vtable (slots +0x90 /
+0x94, CScreenWorld : CBaldurEngine -- src/CScreenWorld.h matches the
exe listing bytes on both images); fake target with GetPos at fake
vtable +0x1c returning a shared CPoint cell seeded per set; this
seeding per side like c45f6d0 (m_pArea exe 0x12 / ours 0x14;
m_curAction.m_specificID inner 0xB6 BOTH SIDES -- CAIAction is
#pragma pack(push,2) with static_asserts pinning inner 0xB6 and
size 0xD6 (src/CAIAction.h:110-115; the header comment at lines
15-21 describing an old unpacked 0xB8 layout is historical), live
build PDB confirms ours m_specificID 0xB6 size 4 -- so the totals
agree at 0x52c on both sides, the exact address exe 0x45fb8e
(mov ecx,dword) and ours 0x4C07F3 (movzx eax,word) both read, and
ours' MoveCursor arm-1 too (cmp dword ptr [esi+0x52c],0 at map
0x4D68A7 -- c45f6d0's docstring prose 0x560/0xB8 is stale but its
snap discrimination is insensitive: its seed lands inside
m_specificID either way).
"""

import struct

VT_ONRB = 0x800
VT_ONRU = 0x900
VT_GETPOS = 0xA00
INF_DELTA = 0x4CC        # exe CGameArea m_cInfinity, src /* 04CC */ comment

_GEO = {}                # side -> {'world': chitin m_pEngineWorld offset}


def _geo(side, pe):
    """CBaldurChitin m_pEngineWorld per side: exe from the src /* XXXX */
    comment (vanilla literal, never rots); ours live from the build PDB
    so a main-side layout move fails loudly instead of silently."""
    if side not in _GEO:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _GEO[side] = {'world': layout.exe_offsets_dir(
                'CBaldurChitin', src)['m_pEngineWorld'],
                # CAIAction m_specificID inner (0xB6, packed exe layout)
                'spec': layout.exe_offsets_dir(
                    'CAIAction', src)['m_specificID']}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _GEO[side] = {'world': layout.our_offsets(
                pdb, 'CBaldurChitin')['m_pEngineWorld'][0],
                # live from the build PDB (pack(2) pins it to 0xB6,
                # same as the exe -- but read it, don't assume it)
                'spec': layout.our_offsets(
                    pdb, 'CAIAction')['m_specificID'][0]}
    return _GEO[side]


CASE = {
    'name': 'CGameAIBase::ClickRButtonObject',
    'short': 'AIBase::ClickRButtonObject',
    'exe': 0x45FB70,
    'ours': 'CGameAIBase::ClickRButtonObject',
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
    tgt_cell = blk_alloc(4)
    target = blk_alloc(0x40)
    vt_tgt = blk_alloc(0x40)
    pt = blk_alloc(8)
    chitin = blk_alloc(0x2000)
    world = blk_alloc(0x40)
    vt_world = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('target', tgt_cell, 4, 'val')])
    m.set_arg('target', 0,
              struct.pack('<I', target if inp['target'] else 0))
    m.uc.mem_write(target, struct.pack('<I', vt_tgt))
    m.uc.mem_write(vt_tgt + 0x1C, struct.pack('<I', STUB_PAGE + VT_GETPOS))
    m.uc.mem_write(pt, struct.pack('<ii', *inp['pt']))
    # chitin -> m_pEngineWorld at each side's own offset -> shared world
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['world'], struct.pack('<I', world))
    m.uc.mem_write(world, struct.pack('<I', vt_world))
    m.uc.mem_write(vt_world + 0x90, struct.pack('<I', STUB_PAGE + VT_ONRB))
    m.uc.mem_write(vt_world + 0x94, struct.pack('<I', STUB_PAGE + VT_ONRU))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    # m_curAction.m_specificID at each side's own live offset -- exe
    # 0x476+0xB6 = 0x52c (0x45fb8e mov ecx,dword), ours same total
    # (0x4C07F3 movzx eax,word reads the low half).
    m.set_this(off['m_curAction'] + geo['spec'],
               struct.pack('<i', inp['specificId']))

    # world-engine virtuals (slots +0x90/+0x94, CPoint by value: the
    # recorded args are the observable -- engine this + x + y).
    m.add_stub({'name': 'CScreenWorld::OnRButtonDown', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONRB, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::OnRButtonUp', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONRU, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # target->GetPos(): returns the shared CPoint& (slot +0x1c).
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + VT_GETPOS, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': pt}})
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
    # 1. NULL target -> ACTION_ERROR, zero calls
    's01-null-target': dict(target=False, pt=(0, 0), mouse=(0, 0),
                            specificId=7),
    # 2. done-window interior (mouse == GetPos point) -> tail fires with
    #    the object's point, returns ACTION_DONE
    's02-done-tail-fires': dict(target=True, pt=(300, 200), mouse=(300, 200),
                                specificId=7),
    # 3. chase arm: MoveCursor returns ACTION_INTERRUPTABLE, passed
    #    straight out, tail skipped
    's03-chase-passthrough': dict(target=True, pt=(300, 200), mouse=(100, 100),
                                  specificId=7),
    # 4. snap arm: specificID 0 -> SetViewPosition(pt, 1), ACTION_DONE,
    #    tail fires even with the mouse far away
    's04-snap-zero-specificid': dict(target=True, pt=(120, 90), mouse=(500, 400),
                                     specificId=0),
    # 5. negative specificId: exe pushes 0xfffffffe, ours movzx pushes
    #    0x0000fffe -- MoveCursor's SHORT consumption makes it dead
    's05-specificid-negative': dict(target=True, pt=(300, 200), mouse=(300, 200),
                                    specificId=-2),
    # 6. upper word nonzero: exe pushes 0x00010002, ours 0x00000002 --
    #    same SHORT speed through the callee
    's06-specificid-upper-word': dict(target=True, pt=(300, 200), mouse=(300, 200),
                                      specificId=0x10002),
    # 7. negative GetPos coordinates through the whole tail
    's07-negative-point': dict(target=True, pt=(-50, -70), mouse=(-50, -70),
                               specificId=3),
    # 8. done-window edges: dx == +4*speed, dy == +3*speed exactly
    's08-done-window-edge': dict(target=True, pt=(108, 103), mouse=(100, 100),
                                 specificId=2),
    # 9. quadrant arm out of the window -> interruptable, no tail
    's09-quadrant-no-tail': dict(target=True, pt=(109, 107), mouse=(100, 100),
                                 specificId=7),
    # 10. speed 16384: (SHORT)(4*speed) wraps to 0 -> diagonal chase
    's10-speed-wrap-16384': dict(target=True, pt=(101, 100), mouse=(100, 100),
                                 specificId=16384),
    # 11. zero GetPos point, mouse snapped onto it -> tail with (0, 0)
    's11-zero-point': dict(target=True, pt=(0, 0), mouse=(0, 0),
                           specificId=7),
}
