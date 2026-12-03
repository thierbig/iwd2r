"""0x52B6B0 CProjectileBAM::CalculateFxRect(this, CRect& rFx, CPoint& ptRef, CVidCell* pVidCell).

FX bounding-rectangle geometry over the current animation frame and its
shadow/mirror twin.  Ghidra's decompile drops the third argument (exe
`ret 0xc` at 0x52b8f2) and hides `this` (in_ECX = CProjectileBAM: gates
[+0x1c6]/[+0x1d4], shadow receiver [+0x196], m_posZ [+0xe], mirror
clamp fields [+0x1ca]/[+0x1ce], flip direction WORD [+0x1da]); arg3
pVidCell NULL -> m_animation [+0x192] (0x52b6b9 test / 0x52b6c1).

Arms (exe):
  1. plain, no shadow (+0x1d4==0, +0x1c6==0): GetCurrentCenterPoint into
     ptRef, GetCurrentFrameSize, SetRect(rFx, 0, 0, w, h) (0x52b6e8..0x52b70a).
  2. shadow (+0x1d4): centre raised by m_posZ, shadow centre via receiver
     [+0x196] (0x52b735), ptRef = per-axis max of the two, SetRect over
     the frame, then the shadow frame widened by the reference delta
     clamps rFx.right/bottom upward (0x52b71e..0x52b7ee).
  3. mirror (+0x1c6): centre, frame, flip centre.y to cy-y when the
     signed WORD +0x1da is strictly between the byte globals DIR_W
     [0x85bb3a] and DIR_E [0x85bb3e] (0x52b81b..0x52b83e), then m_posZ,
     ptRef at least (+0x1ca,+0x1ce), SetRect, and right/bottom raised to
     ref - field + 2*field (0x52b7ff..0x52b8e8).
  2 and 3 are independent ifs: both set -> both run, ptRef overwritten
  by the mirror arm last.

Stubbing: the CVidCell getters are called on TWO receivers in one run
(pVidCell and m_shadow), so the stubs key responses by ECX with
'ret_by_ecx' -- both sides receive the same fake block pointers (seeded
arg value and this-field), so the keys and the recorded receiver args
match by construction.  SetRect is exe-only (user32 via IAT 0x8474cc,
three (rFx,0,0,w,h) call sites) and marked inline_ok: ours' MSVC build
inlines CRect::SetRect as direct stores of the same four dwords in the
same order -- sanctioned compiler-inlining reconciliation, the writes
themselves still compare through the write tracker.

Layout seeding is per side through ctx['off'] (exe vs ours PDB): ours'
compiled CProjectileBAM is shifted relative to the exe -- verified in
the disassembly m_animation 0x192->0x1a8 (6dcbcc), m_shadow
0x196->0x1ac (6dcc42), m_posZ 0xe->0x10 (6dcc39/6dcd3a), field_1C6
0x1c6->0x1dc (6dcbd5), field_1d4 0x1d4->0x1ec (6dcbe4), field_1ca
0x1ca->0x1e0 (6dcd4a), field_1ce 0x1ce->0x1e4 (6dcd59), field_1da on
the same +0x16 pattern.  The flip gate itself differs only in operand
form (exe byte globals vs ours immediates, signed WORD compares on both
sides; for +0x8000..+0xffff exe sees negative and ours sees >10 --
both skip the flip), which the sets pin at both boundaries.

returns 'void' (exe `ret 0xc`, EAX leftover).
"""

import struct

CASE = {
    'name': 'CProjectileBAM::CalculateFxRect',
    'short': 'ProjBAM::CalculateFxRect',
    'exe': 0x52B6B0,
    'ours': 'CProjectileBAM::CalculateFxRect',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2C0,
    'members': ('m_animation', 'm_shadow', 'm_posZ', 'field_1C6',
                'field_1CA', 'field_1CE', 'field_1D4', 'field_1DA'),
    'field_mapped': True,
    'extra': {'cp_orig': 0x7AD520,
              'cp_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
              'fs_orig': 0x7AD800,
              'fs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
              'setrect_orig': 0x8474CC},   # exe IAT: USER32!SetRect
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x2C0)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    vcobj = blk_alloc(0x40)             # fake CVidCell, only a receiver key
    shobj = blk_alloc(0x40)             # fake shadow CVidCell
    vcptr = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2C0,
                [('rFx', rfx, 16, 'ref'), ('ptRef', ptref, 8, 'ref'),
                 ('pVidCell', vcptr, 4, 'val')])
    m.set_arg('rFx', 0, b'\0' * 16)
    m.set_arg('ptRef', 0, b'\0' * 8)
    m.set_arg('pVidCell', 0, struct.pack('<I', 0 if inp['pvid_null'] else vcobj))

    cx, cy = inp['vc_center']
    sx, sy = inp['sh_center']
    fw, fh = inp['vc_frame']
    sw, sh = inp['sh_frame']
    m.set_this(off['m_animation'], struct.pack('<I', vcobj))
    m.set_this(off['m_shadow'], struct.pack('<I', shobj))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posZ']))
    m.set_this(off['field_1C6'], struct.pack('<I', inp['c6']))
    m.set_this(off['field_1CA'], struct.pack('<i', inp['ca']))
    m.set_this(off['field_1CE'], struct.pack('<i', inp['ce']))
    m.set_this(off['field_1D4'], struct.pack('<I', inp['d4']))
    m.set_this(off['field_1DA'], struct.pack('<H', inp['dir'] & 0xFFFF))

    def pt(x, y):
        return {'ret': 1, 'writes': [(0, [x, y])]}

    def sz(w, h):
        return {'ret': 1, 'writes': [(0, [w, h])]}

    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {vcobj: pt(cx, cy), shobj: pt(sx, sy)},
                'default': pt(0, 0)})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {vcobj: sz(fw, fh), shobj: sz(sw, sh)},
                'default': sz(0, 0)})
    if side == 'orig':
        # ours inlines the four stores; inline_ok drops the call entry while
        # the recorded writes still compare (docstring).
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': addrs['setrect_orig'],
                    'conv': 'cdecl', 'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True})
    return m


SETS = {
    # 1. plain arm: no shadow, no mirror, explicit pVidCell
    's01-plain': dict(c6=0, d4=0, ca=0, ce=0, dir=0, posZ=0, pvid_null=False,
                      vc_center=(64, 48), sh_center=(0, 0),
                      vc_frame=(128, 96), sh_frame=(0, 0)),
    # 2. plain arm through the NULL->m_animation substitution
    's02-plain-null-arg': dict(c6=0, d4=0, ca=0, ce=0, dir=0, posZ=0, pvid_null=True,
                               vc_center=(10, 20), sh_center=(0, 0),
                               vc_frame=(30, 40), sh_frame=(0, 0)),
    # 3. shadow arm, shadow centre above both axes (both max clamps fire)
    's03-shadow-clamps': dict(c6=0, d4=1, ca=0, ce=0, dir=0, posZ=0, pvid_null=False,
                              vc_center=(64, 48), sh_center=(90, 70),
                              vc_frame=(128, 96), sh_frame=(150, 110)),
    # 4. shadow arm, shadow centre below (no clamp, negative deltas)
    's04-shadow-below': dict(c6=0, d4=2, ca=0, ce=0, dir=0, posZ=0, pvid_null=False,
                             vc_center=(64, 48), sh_center=(30, 20),
                             vc_frame=(128, 96), sh_frame=(100, 80)),
    # 5. shadow with negative m_posZ drop and negative frame sizes
    's05-shadow-neg': dict(c6=0, d4=1, ca=0, ce=0, dir=0, posZ=-25, pvid_null=False,
                           vc_center=(64, 48), sh_center=(64, 48),
                           vc_frame=(-128, -96), sh_frame=(-150, -110)),
    # 6. mirror arm, direction strictly inside (4 < 7 < 11): flip fires
    's06-mirror-flip': dict(c6=1, d4=0, ca=0, ce=0, dir=7, posZ=0, pvid_null=False,
                            vc_center=(64, 48), sh_center=(0, 0),
                            vc_frame=(128, 96), sh_frame=(0, 0)),
    # 7. mirror arm, dir == DIR_W boundary (jle skips the flip)
    's07-mirror-dir-w': dict(c6=1, d4=0, ca=0, ce=0, dir=4, posZ=0, pvid_null=False,
                             vc_center=(64, 48), sh_center=(0, 0),
                             vc_frame=(128, 96), sh_frame=(0, 0)),
    # 8. mirror arm, dir == DIR_E boundary (jge skips the flip)
    's08-mirror-dir-e': dict(c6=1, d4=0, ca=0, ce=0, dir=11, posZ=0, pvid_null=False,
                             vc_center=(64, 48), sh_center=(0, 0),
                             vc_frame=(128, 96), sh_frame=(0, 0)),
    # 9. mirror arm, dir just outside high (12) and flip with nonzero posZ
    's09-mirror-dir-12-posz': dict(c6=1, d4=0, ca=0, ce=0, dir=12, posZ=77, pvid_null=False,
                                   vc_center=(64, 48), sh_center=(0, 0),
                                   vc_frame=(128, 96), sh_frame=(0, 0)),
    # 10. mirror arm, negative direction word (exe signed-skip path)
    's10-mirror-dir-neg': dict(c6=1, d4=0, ca=0, ce=0, dir=0xFFFF, posZ=5, pvid_null=False,
                               vc_center=(64, 48), sh_center=(0, 0),
                               vc_frame=(128, 96), sh_frame=(0, 0)),
    # 11. mirror clamp fields above the centre (both clamps fire)
    's11-mirror-clamps': dict(c6=1, d4=0, ca=90, ce=70, dir=0, posZ=0, pvid_null=False,
                              vc_center=(64, 48), sh_center=(0, 0),
                              vc_frame=(128, 96), sh_frame=(0, 0)),
    # 12. mirror clamp fields below the centre (no clamp, deltas negative)
    's12-mirror-noclamp': dict(c6=1, d4=0, ca=30, ce=20, dir=0, posZ=0, pvid_null=False,
                               vc_center=(64, 48), sh_center=(0, 0),
                               vc_frame=(128, 96), sh_frame=(0, 0)),
    # 13. both arms set: shadow then mirror, ptRef overwritten by mirror
    's13-shadow-and-mirror': dict(c6=1, d4=1, ca=90, ce=70, dir=7, posZ=13, pvid_null=False,
                                  vc_center=(64, 48), sh_center=(90, 70),
                                  vc_frame=(128, 96), sh_frame=(150, 110)),
    # 14. both arms, NULL arg (m_animation receiver everywhere)
    's14-both-null-arg': dict(c6=1, d4=1, ca=30, ce=20, dir=0, posZ=-7, pvid_null=True,
                              vc_center=(64, 48), sh_center=(30, 20),
                              vc_frame=(128, 96), sh_frame=(100, 80)),
    # 15. zero centres, zero frames, INT_MAX clamp fields (compare edges)
    's15-zero-extremes': dict(c6=1, d4=1, ca=0x7FFFFFFF, ce=0x7FFFFFFF, dir=5,
                              posZ=0x7FFFFFFF, pvid_null=False,
                              vc_center=(0, 0), sh_center=(0, 0),
                              vc_frame=(0, 0), sh_frame=(0, 0)),
}
