"""0x45FC80 CGameAIBase::DoubleClickRButtonObject(target) -> SHORT.

Right-double-click on a world object: NULL target -> word ds:0x8485ca
(ACTION_ERROR, exe 0x45fc8d; ours computes lea eax,[ecx-2] at its map
0x4CF8DD -- same AX under returns 'u16'), else target->GetPos() (virtual
slot +0x1c returning the CPoint through sret, exe 0x45fc9b / ours
0x4CF8E9 -- src/CGameObject.h GetPos is slot 001C on both), speed =
(SHORT)m_curAction.m_specificID, MoveCursor 0x45f6d0, and only when it
returns ACTION_DONE (cmp ax, word ds:0x8485c4, exe 0x45fcb7 / ours
cmp ax,-1 0x4CF905) the double-click is delivered to the world engine:
g_pBaldurChitin -> m_pEngineWorld, the RIGHT button's four slots --
+0x90 down (exe 0x45fccf), +0x94 up (0x45fce4), +0x8C double click
(0x45fcf9), +0x94 up (0x45fd0e) -- CPoint by value pushed y then x,
then ax = word ds:0x8485c4 (ACTION_DONE).  Non-DONE passes MoveCursor's
word straight out.  Fix f082b0556 changed ours from the left button's
slots to these (evidence 45FC80.md Notes).

exe INLINES the engine-world tail into 0x45FC80 (0x45fcc0-0x45fd14);
ours keeps DoubleClickRButton out-of-line (source NOTE: Uninline; ours'
map body calls it via the ILT at 0x4CF90F -> 0x4CF840) but the
out-of-line body is the same shape: [g_pBaldurChitin] -> +0x1c88 ->
[ecx] slots +0x90 / +0x94 / +0x8C / +0x94, y then x, or eax,-1 -- so
with the same fixtures the recorded stub call stream matches.  Both the
bridge MoveCursor AND ours' out-of-line DoubleClickRButton run REAL
(c45f6d0 covers MoveCursor's math; here they are the steering bridge
and the tail deliverer), so the case drives MoveCursor's full
periphery: GetViewPosition (discarded), SetViewPosition (the observable
on non-DONE arms), GetCursorPos, and ours' out-of-line GetArea/
GetInfinity (inline_ok, receiver routed to area+0x4cc so both sides
hand CInfinity the same `this`).

PINNED (sets 5/6): the exe loads the speed argument as the full DWORD
[m_curAction.m_specificID] (0x45fc9e mov ecx,[ebx+0x52c]) while ours
zero-extends the low WORD (0x4CF8F3 movzx eax,word ptr [esi+0x52c]).
The difference is dead through the callee -- MoveCursor consumes speed
as a SHORT on both sides (c45f6d0 docstring, movsx/cwde) -- and sets
5/6 prove it: negative specificId and an upper-word-nonzero specificId
reach MoveCursor with identical 16-bit speeds and identical stub
streams.  No arg masks anywhere.

Fixtures: fake chitin so BOTH sides read their own m_pEngineWorld
offset (exe src /* 1C88 */ comment; ours read live from the build PDB)
and land on one shared world object with a fake vtable (slots +0x90 /
+0x94 / +0x8C, CScreenWorld : CBaldurEngine -- src/CScreenWorld.h
matches the exe listing bytes on both images); fake target with GetPos
at fake vtable +0x1c returning a shared CPoint cell seeded per set;
this seeding per side like c45f6d0 (m_pArea exe 0x12 / ours 0x14;
m_curAction.m_specificID inner 0xB6 BOTH SIDES -- CAIAction is
#pragma pack(push,2) with static_asserts pinning inner 0xB6 and size
0xD6 (src/CAIAction.h:110-115), live build PDB confirms ours
m_specificID 0xB6 size 4 -- so the totals agree at 0x52c on both
sides, the exact address exe 0x45fc9e (mov ecx,dword) and ours
0x4CF8F3 (movzx eax,word) both read).
"""

import struct

VT_ONRB = 0x800
VT_ONRU = 0x900
VT_GETPOS = 0xA00
VT_ONDBC = 0xB00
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
                'CBaldurChitin', src)['m_pEngineWorld']}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _GEO[side] = {'world': layout.our_offsets(
                pdb, 'CBaldurChitin')['m_pEngineWorld'][0]}
    return _GEO[side]


CASE = {
    'name': 'CGameAIBase::DoubleClickRButtonObject',
    'short': 'AIBase::DoubleClickRButtonObject',
    'exe': 0x45FC80,
    'ours': 'CGameAIBase::DoubleClickRButtonObject',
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
    m.uc.mem_write(vt_world + 0x8C, struct.pack('<I', STUB_PAGE + VT_ONDBC))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    # m_curAction.m_specificID at each side's own live offset -- exe
    # 0x476+0xB6 = 0x52c (0x45fc9e mov ecx,dword), ours same total
    # (0x4CF8F3 movzx eax,word reads the low half).
    m.set_this(off['m_curAction'] + geo_spec(side, pe),
               struct.pack('<i', inp['specificId']))

    # world-engine virtuals (slots +0x90/+0x94/+0x8C, CPoint by value:
    # the recorded args are the observable -- engine this + x + y).
    m.add_stub({'name': 'CScreenWorld::OnRButtonDown', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONRB, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::OnRButtonUp', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONRU, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::OnRButtonDblClk', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONDBC, 'conv': 'thiscall',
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


_GSPEC = {}


def geo_spec(side, pe):
    """CAIAction m_specificID inner offset: exe 0xB6 from the packed
    header static_asserts; ours live from the build PDB."""
    if side not in _GSPEC:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _GSPEC[side] = layout.exe_offsets_dir(
                'CAIAction', src)['m_specificID']
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _GSPEC[side] = layout.our_offsets(
                pdb, 'CAIAction')['m_specificID'][0]
    return _GSPEC[side]


SETS = {
    # 1. NULL target -> ACTION_ERROR, zero calls
    's01-null-target': dict(target=False, pt=(0, 0), mouse=(0, 0),
                            specificId=7),
    # 2. done-window interior (mouse == GetPos point) -> tail fires the
    #    four right-button slots, returns ACTION_DONE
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
    # 8. zero GetPos point, mouse snapped onto it -> tail with (0, 0)
    's08-zero-point': dict(target=True, pt=(0, 0), mouse=(0, 0),
                           specificId=7),
}
