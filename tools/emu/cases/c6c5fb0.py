"""0x6C5FB0 CGameAnimationTypeCharacter::CalculateFxRect(rFx&, ptReference&, posZ).

FX bounding-rectangle geometry over the character's current frame plus
weapon/shield/helmet layers.  thiscall, `ret 0xc` (exe 0x6c62bb); posZ
is read off the stack by neither side's reachable body (the exe never
touches [esp+0x30]; ours never touches [ebp+0x10]) -- the exe drops it
on the floor exactly like ours (ObjAnimation.cpp:18293 UTIL_ASSERT line
constant 0x4775 both sides).

Arms (exe 0x6c5fb0-0x6c62bb, ours 0x4e40a0-0x4e43d7):
 1. charCenter = m_currentVidCell->GetCurrentCenterPoint (exe [this+0x414]
    NULL -> UtilAssert 0x780c00 arm 0x6c5fc2; ours je 0x4e43d5 -- the
    assert arm is UNDRIVEN, both sides always receive a non-NULL body
    vidcell).  ptReference = charCenter (0x6c5ff9/0x4e40db).
 2. m_renderWeapons (exe dword [this+0x1428], ours byte [this+0x1428] --
    same offset, ours' BOOLEAN field is 1 byte live) twice (the FIXME
    Redundant re-check is real in both bodies): per layer, NULL gate ->
    CResRef::IsValid on the embedded resref at vidcell+0xac (exe
    `lea ecx,[v+0xac]; call 0x78aa20`, ours `add ecx,0xac; call thunk
    0x41bee1 -> CResRef::IsValid 0x6edaf0`; both sides then
    `cmp byte [eax],0`) -> GetCurrentCenterPoint -> per-axis max into
    ptReference (0x6c603c..0x6c604f / 0x4e4125..0x4e4136), then later
    GetCurrentFrameSize + rFx.right/bottom raised to
    ptRef - center + size (0x6c6164..0x6c61ba / 0x4e4240..0x4e42be).
 3. m_renderHelmet (exe dword [this+0x142c], ours byte [this+0x1429] --
    ours' adjacent booleans pack 2 bytes tighter) same shape.

Stubbing: GetCurrentCenterPoint/GetCurrentFrameSize are called on up to
FOUR receivers in one run (body/weapon/shield/helmet fake vidcell
blocks), so the stubs key responses by ECX with 'ret_by_ecx' -- both
sides receive the same fake block pointers, so the keys and the
recorded receiver args match by construction.  The resref check stubs
exe 0x78aa20 / ours CResRef::IsValid: ret 0 = NULL resref buffer, ret
valid-ptr with a nonzero first byte = valid (the stub never writes).
SetRect is exe-only (user32 via IAT 0x8474cc, one call site 0x6c6132)
and marked inline_ok: ours' MSVC build inlines CRect::SetRect as the
same four stores in the same order ([ebx]=0, [ebx+4]=0, [ebx+8]=cx,
[ebx+0xc]=cy at 0x4e421a-0x4e422a) -- sanctioned compiler-inlining
reconciliation, the writes themselves still compare through the write
tracker.

Layout seeding is per side through ctx['off'] (exe src-comment offsets
vs ours PDB): ours' compiled CGameAnimationTypeCharacter is shifted
relative to the exe -- m_currentVidCell 0x414->0x410 (4e40ad),
m_currentVidCellWeapon 0x886->0x884 (4e40ed; the exe loads its pointer
MISALIGNED at +0x886, ours aligned at +0x884),
m_currentVidCellShield 0xc1e->0xc1c (4e4142), m_currentVidCellHelmet
0xfb6->0xfb4 (4e4197), m_renderHelmet 0x142c->0x1429 (4e418e);
m_renderWeapons sits at 0x1428 on both sides (exe dword test 6c6004,
ours byte test 4e40e0).  The render flags are planted as ONE byte on
both sides: exe's dword reads see 0x0000000n over the zeroed block, the
gate value is identical.

returns 'void' (exe `ret 0xc`, EAX leftover).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacter::CalculateFxRect',
    'short': 'Char::CalculateFxRect',
    'exe': 0x6C5FB0,
    'ours': 'CGameAnimationTypeCharacter::CalculateFxRect',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x1430,
    'members': ('m_currentVidCell', 'm_renderWeapons',
                'm_currentVidCellWeapon', 'm_currentVidCellShield',
                'm_renderHelmet', 'm_currentVidCellHelmet'),
    'field_mapped': True,
    'extra': {'cp_orig': 0x7AD520,
              'cp_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
              'fs_orig': 0x7AD800,
              'fs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
              'rr_orig': 0x78AA20,
              'rr_ours': ('map', '?IsValid@CResRef@@QBEHXZ'),
              'setrect_orig': 0x8474CC},   # exe IAT: USER32!SetRect
    'returns': 'void',
}

THIS_SIZE = 0x1430


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    body = blk_alloc(0x40)              # fake CVidCell, only a receiver key
    weapon = blk_alloc(0x40)
    shield = blk_alloc(0x40)
    helmet = blk_alloc(0x40)
    vstr = blk_alloc(4)                 # "valid" resref buffer: nonzero byte
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rFx', rfx, 16, 'ref'), ('ptRef', ptref, 8, 'ref')])
    m.set_arg('rFx', 0, b'\0' * 16)
    m.set_arg('ptRef', 0, b'\0' * 8)
    # Seed the "valid" resref buffer: blk memory starts zeroed, and the two
    # callee shapes read it differently -- exe 0x78aa20 returns char* and the
    # caller tests byte [eax] != 0 (6c6025); ours' CResRef::IsValid returns a
    # BOOL and the caller tests eax != 0.  One nonzero byte satisfies both.
    m.uc.mem_write(vstr, b'A\0\0\0')

    m.set_this(off['m_currentVidCell'], struct.pack('<I', body))
    m.set_this(off['m_renderWeapons'], struct.pack('<B', inp['rw']))
    m.set_this(off['m_renderHelmet'], struct.pack('<B', inp['rh']))
    m.set_this(off['m_currentVidCellWeapon'],
               struct.pack('<I', 0 if inp['wnull'] else weapon))
    m.set_this(off['m_currentVidCellShield'],
               struct.pack('<I', 0 if inp['snull'] else shield))
    m.set_this(off['m_currentVidCellHelmet'],
               struct.pack('<I', 0 if inp['hnull'] else helmet))

    bc, wc, sc, hc = inp['centers']
    bf, wf, sf, hf = inp['frames']

    def pt(x, y):
        return {'ret': 1, 'writes': [(0, [x, y])]}

    def sz(w, h):
        return {'ret': 1, 'writes': [(0, [w, h])]}

    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: pt(*bc), weapon: pt(*wc),
                               shield: pt(*sc), helmet: pt(*hc)},
                'default': pt(0, 0)})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: sz(*bf), weapon: sz(*wf),
                               shield: sz(*sf), helmet: sz(*hf)},
                'default': sz(0, 0)})
    m.add_stub({'name': 'CResRef::IsValid', 'kind': 'code',
                'addr': addrs['rr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {weapon + 0xac: {'ret': vstr if inp['wv'] else 0},
                               shield + 0xac: {'ret': vstr if inp['sv'] else 0},
                               helmet + 0xac: {'ret': vstr if inp['hv'] else 0}},
                'default': {'ret': 0}})
    if side == 'orig':
        # ours inlines the four stores; inline_ok drops the call entry while
        # the recorded writes still compare (docstring).
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': addrs['setrect_orig'],
                    'conv': 'cdecl', 'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True})
    return m


SETS = {
    # 1. base arm only: no weapon, no helmet layers
    's01-base-only': dict(rw=0, rh=0, wnull=1, snull=1, hnull=1, wv=0, sv=0, hv=0,
                          centers=((64, 48), (0, 0), (0, 0), (0, 0)),
                          frames=((128, 96), (0, 0), (0, 0), (0, 0))),
    # 2. weapons on, both layer vidcells NULL: both sub-arms skip
    's02-weapons-null': dict(rw=1, rh=0, wnull=1, snull=1, hnull=1, wv=0, sv=0, hv=0,
                             centers=((64, 48), (0, 0), (0, 0), (0, 0)),
                             frames=((128, 96), (0, 0), (0, 0), (0, 0))),
    # 3. weapon valid, centre above both axes: both clamps fire
    's03-weapon-clamp': dict(rw=1, rh=0, wnull=0, snull=1, hnull=1, wv=1, sv=0, hv=0,
                             centers=((64, 48), (90, 70), (0, 0), (0, 0)),
                             frames=((128, 96), (100, 80), (0, 0), (0, 0))),
    # 4. weapon valid, centre below: no clamp (negative deltas)
    's04-weapon-below': dict(rw=1, rh=0, wnull=0, snull=1, hnull=1, wv=1, sv=0, hv=0,
                             centers=((64, 48), (30, 20), (0, 0), (0, 0)),
                             frames=((128, 96), (40, 30), (0, 0), (0, 0))),
    # 5. weapon pointer valid but resref INVALID: skip the layer
    's05-weapon-bad-resref': dict(rw=1, rh=0, wnull=0, snull=1, hnull=1,
                                  wv=0, sv=0, hv=0,
                                  centers=((64, 48), (90, 70), (0, 0), (0, 0)),
                                  frames=((128, 96), (100, 80), (0, 0), (0, 0))),
    # 6. weapon NULL but shield valid: the shield sub-arm runs on its own
    's06-shield-alone': dict(rw=1, rh=0, wnull=1, snull=0, hnull=1, wv=0, sv=1, hv=0,
                             centers=((64, 48), (0, 0), (88, 66), (0, 0)),
                             frames=((128, 96), (0, 0), (110, 84), (0, 0))),
    # 7. weapon and shield both valid, shield centre above: shield clamps last
    's07-weapon-shield': dict(rw=1, rh=0, wnull=0, snull=0, hnull=1, wv=1, sv=1, hv=0,
                              centers=((64, 48), (80, 60), (100, 76), (0, 0)),
                              frames=((128, 96), (90, 70), (120, 90), (0, 0))),
    # 8. helmet on alone, valid, centre above: helmet clamp
    's08-helmet-alone': dict(rw=0, rh=1, wnull=1, snull=1, hnull=0, wv=0, sv=0, hv=1,
                             centers=((64, 48), (0, 0), (0, 0), (84, 62)),
                             frames=((128, 96), (0, 0), (0, 0), (104, 82))),
    # 9. helmet pointer valid but resref INVALID: skip
    's09-helmet-bad-resref': dict(rw=0, rh=1, wnull=1, snull=1, hnull=0,
                                  wv=0, sv=0, hv=0,
                                  centers=((64, 48), (0, 0), (0, 0), (84, 62)),
                                  frames=((128, 96), (0, 0), (0, 0), (104, 82))),
    # 10. all three layers valid, each centre higher: staged clamps
    's10-all-layers': dict(rw=1, rh=1, wnull=0, snull=0, hnull=0,
                           wv=1, sv=1, hv=1,
                           centers=((64, 48), (80, 60), (96, 72), (110, 84)),
                           frames=((128, 96), (90, 70), (110, 88), (120, 98))),
    # 11. all three layers INVALID resref: base geometry only
    's11-all-bad-resref': dict(rw=1, rh=1, wnull=0, snull=0, hnull=0,
                               wv=0, sv=0, hv=0,
                               centers=((64, 48), (90, 70), (88, 66), (84, 62)),
                               frames=((128, 96), (100, 80), (110, 84), (104, 82))),
    # 12. negative centres and frame sizes on every layer
    's12-negatives': dict(rw=1, rh=1, wnull=0, snull=0, hnull=0,
                          wv=1, sv=1, hv=1,
                          centers=((10, 10), (-30, -20), (-40, -25), (-50, -30)),
                          frames=((-128, -96), (-100, -80), (-110, -84), (-104, -82))),
    # 13. INT_MAX centres/frames everywhere (compare-edge)
    's13-extremes': dict(rw=1, rh=1, wnull=0, snull=0, hnull=0,
                         wv=1, sv=1, hv=1,
                         centers=((0x7FFFFFFF, 0x7FFFFFFF), (0x7FFFFFFF, 0x7FFFFFFF),
                                  (0x7FFFFFFF, 0x7FFFFFFF), (0x7FFFFFFF, 0x7FFFFFFF)),
                         frames=((0x7FFFFFFF, 0x7FFFFFFF), (0x7FFFFFFF, 0x7FFFFFFF),
                                 (0x7FFFFFFF, 0x7FFFFFFF), (0x7FFFFFFF, 0x7FFFFFFF))),
}
