"""0x45FB10 CGameAIBase::ClickRButtonPoint() -> SHORT.

Right-click at the current action's stored point -- the no-target twin
of 0x45FB70 (c45fb70): NO stack arguments, dest = m_curAction.m_dest
(exe reads the two dwords at 0x45fb17 mov esi,[ecx+0x540] and 0x45fb1e
mov edi,[ecx+0x544] -- m_curAction+0xCA/+0xCE, m_dest static_assert
pinned at CAIAction+0xCA; ours seeds its own live m_curAction+m_dest
offsets from the build PDB), speed = m_curAction.m_specificID (exe
0x45fb10 mov eax,[ecx+0x52c] full DWORD; ours movzx word -- dead
through MoveCursor's SHORT consumption, the c45fb70 PINNED finding,
re-proven here by the negative / upper-word sets).  Push order is
ABI-forced: speed, then dest's SECOND dword (0x45fb27), then its first
(0x45fb2a), so the 8-byte CPoint lands at the low argument slot --
identical for any MSVC compile of MoveCursor(CPoint, SHORT), so same
values seed identical recorded streams.  MoveCursor 0x45f6d0 runs REAL
on both sides (c45f6d0 covers its math; here it is the bridge whose
return steers the tail); only word ds:0x8485c4 (ACTION_DONE, exe cmp
ax 0x45fb30 / ours cmp ax,-1 under returns 'u16') reaches the world
engine: g_pBaldurChitin -> m_pEngineWorld -> OnRButtonDown/OnRButtonUp
(vtable slots +0x90/+0x94, exe 0x45fb39-0x45fb5d; ours' out-of-line
ClickRButton 0x4C0780-shape helper, verified in c45fb70, same slots y
then x), return ACTION_DONE 0x45fb63.  Non-DONE passes MoveCursor's
word straight out (0x45fb37 jne).

Fixtures: fake chitin so BOTH sides read their own m_pEngineWorld
offset (exe src /* 1C88 */; ours live PDB) and land on one shared
world object with a fake vtable (+0x90/+0x94); this seeding per side
like c45fb70 (m_pArea exe 0x12 / ours 0x14; m_curAction inner
m_specificID 0xB6 both sides -- CAIAction pack(2) static_asserts,
src/CAIAction.h:110-115, live build PDB confirms; m_dest inner 0xCA
both sides, src/CAIAction.h:114).  Periphery stubs identical to
c45fb70: GetViewPosition (discarded), SetViewPosition (the observable
on non-DONE arms), GetCursorPos, and ours' out-of-line GetArea/
GetInfinity (inline_ok, receiver routed to area+0x4cc).
"""

import struct

VT_ONRB = 0x800
VT_ONRU = 0x900
INF_DELTA = 0x4CC        # exe CGameArea m_cInfinity, src /* 04CC */ comment

_GEO = {}                # side -> {'world', 'spec', 'dest'}


def _geo(side, pe):
    """m_pEngineWorld + CAIAction m_specificID/m_dest per side: exe from
    the src /* XXXX */ comments (vanilla literals, never rot); ours live
    from the build PDB so a main-side layout move fails loudly."""
    if side not in _GEO:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _GEO[side] = {'world': layout.exe_offsets_dir(
                'CBaldurChitin', src)['m_pEngineWorld'],
                'spec': layout.exe_offsets_dir(
                    'CAIAction', src)['m_specificID'],
                'dest': layout.exe_offsets_dir(
                    'CAIAction', src)['m_dest']}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _GEO[side] = {'world': layout.our_offsets(
                pdb, 'CBaldurChitin')['m_pEngineWorld'][0],
                'spec': layout.our_offsets(
                    pdb, 'CAIAction')['m_specificID'][0],
                'dest': layout.our_offsets(
                    pdb, 'CAIAction')['m_dest'][0]}
    return _GEO[side]


CASE = {
    'name': 'CGameAIBase::ClickRButtonPoint',
    'short': 'AIBase::ClickRButtonPoint',
    'exe': 0x45FB10,
    'ours': 'CGameAIBase::ClickRButtonPoint',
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
    # chitin -> m_pEngineWorld at each side's own offset -> shared world
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['world'], struct.pack('<I', world))
    m.uc.mem_write(world, struct.pack('<I', vt_world))
    m.uc.mem_write(vt_world + 0x90, struct.pack('<I', STUB_PAGE + VT_ONRB))
    m.uc.mem_write(vt_world + 0x94, struct.pack('<I', STUB_PAGE + VT_ONRU))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    # m_curAction.m_specificID at each side's own live offset -- exe
    # 0x476+0xB6 = 0x52c (0x45fb10 mov eax,dword), ours same total.
    m.set_this(off['m_curAction'] + geo['spec'],
               struct.pack('<i', inp['specificId']))
    # m_curAction.m_dest: two dwords at each side's own live offset --
    # exe 0x476+0xCA = 0x540 (0x45fb17) / +0x544 (0x45fb1e).
    m.set_this(off['m_curAction'] + geo['dest'],
               struct.pack('<ii', *inp['dest']))
    # GetCursorPos writes here on both sides (POINT = two LONGs).
    _ = pt

    # world-engine virtuals (slots +0x90/+0x94, CPoint by value: the
    # recorded args are the observable -- engine this + dest dwords).
    m.add_stub({'name': 'CScreenWorld::OnRButtonDown', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONRB, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::OnRButtonUp', 'kind': 'code',
                'addr': STUB_PAGE + VT_ONRU, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # MoveCursor periphery, c45fb70 verbatim.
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
    # 1. done-window interior (mouse == dest) -> tail fires with the
    #    action's point, returns ACTION_DONE
    's01-done-tail-fires': dict(dest=(300, 200), mouse=(300, 200),
                                specificId=7),
    # 2. chase arm: MoveCursor returns ACTION_INTERRUPTABLE, passed
    #    straight out, tail skipped
    's02-chase-passthrough': dict(dest=(300, 200), mouse=(100, 100),
                                  specificId=7),
    # 3. snap arm: specificID 0 -> SetViewPosition(dest, 1), ACTION_DONE,
    #    tail fires even with the mouse far away
    's03-snap-zero-specificid': dict(dest=(120, 90), mouse=(500, 400),
                                     specificId=0),
    # 4. negative specificId: exe pushes 0xfffffffe, ours movzx pushes
    #    0x0000fffe -- MoveCursor's SHORT consumption makes it dead
    's04-specificid-negative': dict(dest=(300, 200), mouse=(300, 200),
                                    specificId=-2),
    # 5. upper word nonzero: exe pushes 0x00010002, ours 0x00000002 --
    #    same SHORT speed through the callee
    's05-specificid-upper-word': dict(dest=(300, 200), mouse=(300, 200),
                                      specificId=0x10002),
    # 6. negative stored point through the whole tail
    's06-negative-dest': dict(dest=(-50, -70), mouse=(-50, -70),
                              specificId=3),
    # 7. done-window edges: dx == +4*speed, dy == +3*speed exactly
    's07-done-window-edge': dict(dest=(108, 103), mouse=(100, 100),
                                 specificId=2),
    # 8. quadrant arm out of the window -> interruptable, no tail
    's08-quadrant-no-tail': dict(dest=(109, 107), mouse=(100, 100),
                                 specificId=7),
    # 9. speed 16384: (SHORT)(4*speed) wraps to 0 -> diagonal chase
    's09-speed-wrap-16384': dict(dest=(101, 100), mouse=(100, 100),
                                 specificId=16384),
    # 10. zero stored point, mouse snapped onto it -> tail with (0, 0)
    's10-zero-dest': dict(dest=(0, 0), mouse=(0, 0), specificId=7),
}
