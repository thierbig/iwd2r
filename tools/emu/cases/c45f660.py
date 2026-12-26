"""0x45F660 CGameAIBase::MoveViewObject(target) -> SHORT.

NULL target -> ACTION_ERROR (word ds:0x8485ca, exe 0x45f66e; ours lea
eax,[ebx-2] 0x4D6DD1 -- same AX under returns 'u16').  Otherwise:
target->GetPos() (virtual slot +0x1c, exe 0x45f67f / ours 0x4D6DE1),
copy the viewport rect from [m_pArea+0x514] (exe: inline m_pArea load
0x45f682 + `add ecx,0x514` 0x45f68a = m_cInfinity 0x4cc + rViewPort
0x48, then USER32!CopyRect through the IAT slot [0x8474d8] at
0x45f696) into a local, subtract half the Width/Height from the
destination, and call MoveView(dest, (SHORT)m_curAction.m_specificID)
0x45f6c1, returning its word.

THE HALVING IS A SHIFT, NOT A DIVISION (fixed in ours,
935a17217): the exe halves with a bare arithmetic shift -- Width
0x45f6a4 sub eax,ecx; 0x45f6aa sar eax,1, Height 0x45f6ae sub ecx;
0x45f6b8 sar ecx,1 -- with NO cdq round-toward-zero correction, i.e.
source `>> 1`, flooring negative extents (-3 -> -2).  ours' Width()/2
compiled to the corrected idiom (0x4D6E1E cdq; 0x4D6E1F sub eax,edx;
0x4D6E21 sar) and truncated (-3 -> -1); after the fix ours emits the
same bare sar and the negative-extent sets below pin the agreement.
Sibling MoveViewPoint 0x45F5D0 (0x45f604/0x45f60c/0x45f60a/0x45f60e)
had the same source bug and was fixed in the same commit.

CopyRect: the exe really imports USER32!CopyRect and the stub on the
orig side is that IAT slot (stdcall, dst=arg0 last push, writes the
seeded rect into the local).  ours INLINES the copy (movups xmm1,
[eax+rViewPort] 0x4D6DF7 straight out of the area block), so ours
reads the seeded rect directly and has no CopyRect stub
(inline_ok asymmetry -- the call streams still match because the stub
exists only where the call exists).

Speed: exe pushes the full dword [m_curAction.m_specificID]
(0x45f6b2 mov eax,[esi+0x52c]) while ours zero-extends the low word
and sign-extends back (0x4D6E37 movzx eax,word ptr [ecx+0x52c];
0x4D6E3E cwde) -- the pushed dwords agree exactly when the exe's dword
equals the sign-extension of its own low word (upper 0x0000 with a low
word < 0x8000, upper 0xFFFF with a low word >= 0x8000); sets 7/8 pin
both of those forms at the stub boundary.  Any OTHER value records a
different raw push at this boundary (exe dword vs ours' cwde), the same
class of caller-representation divergence rows 1/4 pinned with a REAL
callee -- and here it is proven dead a second way: MoveView consumes
the speed as a single BYTE on both sides (exe mov dl,[esp+0x3c]
0x45f418 -> byte store [esi+0x20],dl 0x45f428; ours static_cast<BYTE>
(speed) into CMessageStartScroll, src/CGameAIBase.cpp:3102/3122), so
the upper 24 bits never influence behavior.  (MoveView itself is
stubbed -- no c45f2a0 case, its body is out of scope -- so the stub
records raw pushed dwords and cannot see past the push.)

Fixtures: fake area block, rect seeded at area+m_cInfinity+rViewPort
per side (exe offsets from the src /* XXXX */ comments, ours live
from the build PDB); fake target with GetPos at fake vtable +0x1c
returning a shared CPoint cell; ours-only inline_ok GetArea/GetInfinity
(exe inlines both loads; ours' stubs hand the same area block so the
inlined movups lands on the seed); MoveView stubbed on BOTH sides at
its real address (exe listing 0x45f2a0 / ours build map) with the
return steered per set.
"""

import struct

VT_GETPOS = 0xA00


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
        g['spec'] = layout.exe_offsets_dir('CAIAction', src)['m_specificID']
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        g['area_inf'] = layout.our_offsets(
            pdb, 'CGameArea')['m_cInfinity'][0]
        g['rvp'] = layout.our_offsets(pdb, 'CInfinity')['rViewPort'][0]
        g['spec'] = layout.our_offsets(pdb, 'CAIAction')['m_specificID'][0]
    return g


CASE = {
    'name': 'CGameAIBase::MoveViewObject',
    'short': 'AIBase::MoveViewObject',
    'exe': 0x45F660,
    'ours': 'CGameAIBase::MoveViewObject',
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
    tgt_cell = blk_alloc(4)
    target = blk_alloc(0x40)
    vt_tgt = blk_alloc(0x40)
    pt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('target', tgt_cell, 4, 'val')])
    m.set_arg('target', 0,
              struct.pack('<I', target if inp['target'] else 0))
    m.uc.mem_write(target, struct.pack('<I', vt_tgt))
    m.uc.mem_write(vt_tgt + 0x1C, struct.pack('<I', STUB_PAGE + VT_GETPOS))
    m.uc.mem_write(pt, struct.pack('<ii', *inp['pt']))
    # viewport rect seed: exe reads it inline at area+m_cInfinity+0x48
    # (0x45f68a add ecx,0x514); ours reads it at the block its fake
    # GetInfinity returns -- we hand ours the area block itself, so the
    # seed goes to area+rViewPort on that side's live offset.
    l, t, r, b = inp['rect']
    rect_at = area + geo['area_inf'] + geo['rvp'] if side == 'orig' \
        else area + geo['rvp']
    m.uc.mem_write(rect_at, struct.pack('<4i', l, t, r, b))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_curAction'] + geo['spec'],
               struct.pack('<i', inp['specificId']))

    # target->GetPos(): returns the shared CPoint& (slot +0x1c).
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + VT_GETPOS, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': pt}})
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
    # sides; recorded args are (this, x, y, speed) with CPoint by
    # value pushed y then x; the return steers the caller's word out.
    m.add_stub({'name': 'CGameAIBase::MoveView', 'kind': 'code',
                'addr': addrs['mv_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': inp['move_rc']}})
    return m


SETS = {
    # 1. NULL target -> ACTION_ERROR, zero calls
    's01-null-target': dict(target=False, pt=(0, 0), rect=(0, 0, 0, 0),
                            specificId=7, move_rc=-1),
    # 2. basic: pt (300,200), rect 100,50..300,250 -> dest (200,100),
    #    MoveView returns ACTION_DONE
    's02-basic-done': dict(target=True, pt=(300, 200),
                           rect=(100, 50, 300, 250), specificId=7,
                           move_rc=-1),
    # 3. passthrough: MoveView returns 2 (ACTION_INTERRUPTABLE-ish),
    #    word passes straight out
    's03-passthrough': dict(target=True, pt=(300, 200),
                            rect=(100, 50, 300, 250), specificId=7,
                            move_rc=2),
    # 4. negative ODD extents: Width -3, Height -5 -> floor (-2/-3),
    #    dest = pt + (2,3); pins the 935a17217 >> 1 fix on both axes
    's04-negative-odd-extents': dict(target=True, pt=(300, 200),
                                     rect=(100, 50, 97, 45), specificId=7,
                                     move_rc=-1),
    # 5. zero-size rect: dest == pt
    's05-zero-rect': dict(target=True, pt=(120, 90), rect=(40, 40, 40, 40),
                          specificId=7, move_rc=-1),
    # 6. negative pt coordinates through the math
    's06-negative-point': dict(target=True, pt=(-50, -70),
                               rect=(100, 50, 300, 250), specificId=7,
                               move_rc=-1),
    # 7. negative specificId: ours movzx+cwde reconstructs the exact
    #    dword the exe pushes (0xfffffffe) -- same raw arg at the stub
    's07-specificid-negative': dict(target=True, pt=(300, 200),
                                    rect=(100, 50, 300, 250), specificId=-2,
                                    move_rc=-1),
    # 8. specificId 0xffff8001 (-32767): upper word 0xffff with a low
    #    word >= 0x8000 -- the second cwde-exact form; exe pushes
    #    0xffff8001, ours movzx+cwde reconstructs 0xffff8001 -- full
    #    negative-dword agreement at the boundary
    's08-specificid-0xffff8001': dict(target=True, pt=(300, 200),
                                      rect=(100, 50, 300, 250), specificId=-32767,
                                      move_rc=-1),
    # 9. odd positive extents: Width 201 -> 100 (both sides identical
    #    floor == trunc here), pins no off-by-one either direction
    's09-odd-positive-extents': dict(target=True, pt=(300, 200),
                                     rect=(100, 50, 301, 246), specificId=7,
                                     move_rc=-1),
}
