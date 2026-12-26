"""0x45F5D0 CGameAIBase::MoveViewPoint() -> SHORT.

The sibling of MoveViewObject 0x45F660 (c45f660): same viewport-halving
plumbing, but the destination is the action's own m_dest instead of a
target's GetPos.  exe: copies m_curAction.m_dest (this+0x540/.y +0x544,
m_curAction 0x476 + CAIAction m_dest 0xCA) into edi/ebx 0x45f5e1/0x45f5da,
CopyRect through IAT [0x8474d8] 0x45f5f2 into a local seeded from
m_pArea+0x514 (m_pArea [this+0x12] 0x45f5d7 + m_cInfinity 0x4cc +
rViewPort 0x48), halves with BARE arithmetic shifts (Width right-left:
0x45f604 sub edx,eax; 0x45f60c sar edx,1; Height bottom-top: 0x45f60a
sub eax,ecx; 0x45f60e sar eax,1 -- no cdq round-toward-zero), subtracts
from the dest 0x45f610/0x45f612, clamps x to [0, nAreaX] (nAreaX movswl
[area+0x54c] 0x45f61d), y to [0, nAreaY] ([area+0x550] 0x45f630), then
pushes the FULL dword m_curAction.m_specificID [this+0x52c] 0x45f63d and
tail-calls MoveView(dest, speed) 0x45f648 (0x45f2a0), returning its word.

THE HALVING IS A SHIFT, NOT A DIVISION here too (fixed in ours,
935a17217, same commit as the sibling): ours' Width()/2 compiled to the
corrected cdq idiom; the fix switched both axes to >> 1 and ours now
emits bare sar (Width 0x4d6eba, Height 0x4d6ec6 in ours' build, ours'
MoveViewPoint 0x4d6e70), flooring negative extents (-3 -> -2).  The
negative-extent set below pins the agreement.

Boundary asymmetry, proven dead by the sets: the exe reads nAreaX/nAreaY
as SIGN-EXTENDED 16-BIT values (movswl) while ours compares the full
int (cmp [area+0x80] 0x4d6ee9 / [area+0x84] 0x4d6f26 in ours' build) --
for any seed whose int does not equal the sign-extension of its own low
word the two sides would clamp differently.  Every set keeps the seeds
in [-0x8000, 0x7fff] where movswl and the int compare agree exactly;
CInfinity::nAreaX/nAreaY are area pixel sizes, bounded far below 32768
in any real area, so the divergent range is unreachable from game data.

Speed: exe pushes the full dword [this+0x52c] 0x45f63d while ours
zero-extends the low word and sign-extends back (movzwl 0x4d6f42 + cwtl
0x4d6f4b in ours' build) -- the pushed dwords agree exactly when the
exe's dword equals the sign-extension of its own low word; the
specificId set pins that form, and MoveView consumes the speed as a
single byte on both sides (same boundary story as c45f660 s07/s08).

CopyRect: the exe really imports USER32!CopyRect (IAT slot [0x8474d8],
stdcall, dst=arg0 last push, writes the seeded rect into the local);
ours INLINES the copy (movups 0x48(%eax) 0x4d6e93 straight out of the
area block), so ours reads the seeded rect directly and has no CopyRect
stub (inline_ok asymmetry -- the call streams still match because the
stub exists only where the call exists), same as the sibling.

Fixtures: fake area block, rect seeded at area+m_cInfinity+rViewPort
per side (exe offsets from the src /* XXXX */ comments, ours live from
the build PDB), nAreaX/nAreaY seeded the same per-side way; ours-only
inline_ok GetArea/GetInfinity (exe inlines both loads; ours' stubs hand
the same area block so the inline movups and the 0x80/0x84 compares
land on the seeds); MoveView stubbed on BOTH sides at its real address
(exe listing 0x45f2a0 / ours build map) with the return steered per
set.
"""

import struct


def _geo(side, pe):
    """Per-side offsets: exe from the src /* XXXX */ comments (vanilla
    literals, never rot); ours live from the build PDB so a main-side
    layout move fails loudly instead of silently."""
    from pathlib import Path
    import layout
    src = Path(__file__).resolve().parents[3] / 'src'
    g = {}
    if side == 'orig':
        g['area_inf'] = layout.exe_offsets_dir('CGameArea', src)['m_cInfinity']
        g['rvp'] = layout.exe_offsets_dir('CInfinity', src)['rViewPort']
        g['nax'] = layout.exe_offsets_dir('CInfinity', src)['nAreaX']
        g['spec'] = layout.exe_offsets_dir('CAIAction', src)['m_specificID']
        g['dest'] = layout.exe_offsets_dir('CAIAction', src)['m_dest']
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        g['rvp'] = layout.our_offsets(pdb, 'CInfinity')['rViewPort'][0]
        g['nax'] = layout.our_offsets(pdb, 'CInfinity')['nAreaX'][0]
        g['spec'] = layout.our_offsets(pdb, 'CAIAction')['m_specificID'][0]
        g['dest'] = layout.our_offsets(pdb, 'CAIAction')['m_dest'][0]
    return g


CASE = {
    'name': 'CGameAIBase::MoveViewPoint',
    'short': 'AIBase::MoveViewPoint',
    'exe': 0x45F5D0,
    'ours': 'CGameAIBase::MoveViewPoint',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': ('m_pArea', 'm_curAction'),
    'field_mapped': True,
    'extra': {'cr_orig': 0x8474D8,
              'mv_orig': 0x45F2A0,
              'mv_ours': ('map', '?MoveView@CGameAIBase@@QAEFVCPoint@@H@Z'),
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
    area = blk_alloc(0x600)                # fake CGameArea + CInfinity
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    # viewport rect seed: exe reads it inline at area+m_cInfinity+0x48
    # (0x45f5e7 add eax,0x514); ours reads it at the block its fake
    # GetInfinity returns -- we hand ours the area block itself, so the
    # seed goes to area+rViewPort on that side's live offset.
    l, t, r, b = inp['rect']
    rect_at = area + geo['area_inf'] + geo['rvp'] if side == 'orig' \
        else area + geo['rvp']
    m.uc.mem_write(rect_at, struct.pack('<4i', l, t, r, b))
    # nAreaX/nAreaY seeds, same per-side rule as the rect (exe reads
    # them off m_pArea; ours off the fake GetInfinity block).
    nax_at = area + geo['area_inf'] + geo['nax'] if side == 'orig' \
        else area + geo['nax']
    m.uc.mem_write(nax_at, struct.pack('<ii', inp['nAreaX'], inp['nAreaY']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    cur = off['m_curAction']
    m.set_this(cur + geo['dest'], struct.pack('<ii', *inp['pt']))
    m.set_this(cur + geo['spec'], struct.pack('<i', inp['specificId']))

    if side == 'orig':
        # USER32!CopyRect through the real IAT slot: stdcall, dst is
        # arg0 (last push), writes the seeded rect into the local.
        m.add_stub({'name': 'USER32.CopyRect', 'kind': 'iat',
                    'addr': addrs['cr_orig'], 'conv': 'stdcall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 1,
                                'writes': [(0, [l, t, r, b])]}})
    else:
        # exe inlines both accessors; ours calls them (inline_ok).
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['getarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': area}})
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['getinf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': area}})
    # MoveView(dest, speed): paired stub at the real address on both
    # sides; recorded args are (this, x, y, speed) with CPoint by value
    # pushed y then x; the return steers the caller's word out.
    m.add_stub({'name': 'CGameAIBase::MoveView', 'kind': 'code',
                'addr': addrs['mv_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': inp['move_rc']}})
    return m


SETS = {
    # 1. basic: dest (300,200), rect 100,50..300,250 -> dest (200,100),
    #    inside the seeded area (1000x800), no clamp; ACTION_DONE
    's01-basic-done': dict(pt=(300, 200), rect=(100, 50, 300, 250),
                           nAreaX=1000, nAreaY=800, specificId=7,
                           move_rc=-1),
    # 2. passthrough: MoveView returns 2, word passes straight out
    's02-passthrough': dict(pt=(300, 200), rect=(100, 50, 300, 250),
                            nAreaX=1000, nAreaY=800, specificId=7,
                            move_rc=2),
    # 3. negative ODD extents: Width -3, Height -5 -> floor (-2/-3),
    #    dest = pt + (2,3); pins the 935a17217 >> 1 fix on this
    #    function's own shifts (0x45f60c/0x45f60e vs ours 0x4d6eba/
    #    0x4d6ec6) on both axes
    's03-negative-odd-extents': dict(pt=(300, 200), rect=(100, 50, 97, 45),
                                     nAreaX=1000, nAreaY=800, specificId=7,
                                     move_rc=-1),
    # 4. odd positive extents: Width 201 -> 100, Height 196 -> 98 (both
    #    sides identical floor == trunc here), pins no off-by-one either
    #    direction
    's04-odd-positive-extents': dict(pt=(300, 200), rect=(100, 50, 301, 246),
                                     nAreaX=1000, nAreaY=800, specificId=7,
                                     move_rc=-1),
    # 5. zero-size rect: dest == pt, AND the seeds sit exactly on the
    #    dest -- the jle boundary (no clamp when dest == nArea) on both
    #    axes at once
    's05-zero-rect-boundary': dict(pt=(120, 90), rect=(40, 40, 40, 40),
                                   nAreaX=120, nAreaY=90, specificId=7,
                                   move_rc=-1),
    # 6. negative pt coordinates: dest (-150,-170) -> both clamped to 0
    #    (the xor/cmov zero arms), MoveView gets (0,0)
    's06-clamp-negative-point': dict(pt=(-50, -70), rect=(100, 50, 300, 250),
                                     nAreaX=1000, nAreaY=800, specificId=7,
                                     move_rc=-1),
    # 7. x-only upper clamp: nAreaX 50 < dest.x 200, nAreaY 30000 above
    #    dest.y 100 (16-bit seeds, inside the movswl-agreement range)
    's07-clamp-x-high': dict(pt=(300, 200), rect=(100, 50, 300, 250),
                             nAreaX=50, nAreaY=30000, specificId=7,
                             move_rc=-1),
    # 8. y-only upper clamp: nAreaY 60 < dest.y 100, nAreaX 30000 above
    #    dest.x 200
    's08-clamp-y-high': dict(pt=(300, 200), rect=(100, 50, 300, 250),
                             nAreaX=30000, nAreaY=60, specificId=7,
                             move_rc=-1),
    # 9. both upper clamps at once
    's09-clamp-both-high': dict(pt=(300, 200), rect=(100, 50, 300, 250),
                                nAreaX=10, nAreaY=10, specificId=7,
                                move_rc=-1),
    # 10. negative specificId: ours movzwl+cwtl reconstructs the exact
    #     dword the exe pushes (0xfffffffe) -- same raw arg at the stub
    's10-specificid-negative': dict(pt=(300, 200), rect=(100, 50, 300, 250),
                                    nAreaX=1000, nAreaY=800, specificId=-2,
                                    move_rc=-1),
}
