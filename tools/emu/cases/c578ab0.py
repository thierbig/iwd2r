"""0x578AB0 CProjectileSingleTarget::AIUpdate() -- the per-tick projectile
walk (evidence docs/evidence/578AB0.md; decoder family, c580b30 carries
the G2 seam rationale, c5300e0 the field_mapped shape).

Vanilla (exe disasm /tmp/task97/578ab0.asm): SEH frame; time-stop gate
`mov ecx,[game+0x4B40]` != 0 -> caster check [game+0x4B44] vs m_id
(0x5C); other caster = bare skip to epilogue (NO FrameAdvance, empty
call log is the detector).  FrameAdvance `call [edx]` on m_animation
(0x192) slot 0; cell check x/16 (cdq/and 0xf/sar 4 round-to-zero) and
y/12 (0x2AAAAAAB >> 32 >> 1, 0x578B26/0x578B3B) over m_pos(6) vs
m_targetPos(0xC8); equal -> OnArrival `call [edx+0x70]`.  Distance dist = ((ty-py)^2<<4)/9 (0x38E38E39) +
(tx-px)^2 vs step = (short)m_speed(0x70)+1 squared; dist <= step^2 ->
OnArrival.  m_nStartDistance(0x170) == 0 -> OnArrival.  Lifetime
word 0x29E: decrement stored UNCONDITIONALLY (0 wraps to 0xFFFF) then
test the ORIGINAL -- zero -> RemoveSelf `call [edx+0x74]`.  Target ==
INVALID_INDEX [0x851878] -> UBTP `call [edx+0x84]` with m_targetPos
and fall into sparkle.  GetShare 0x599A50(targetId, byte[0x851873],
&out@E+0xC, -1) over the G2 array; miss (al != [0x85186c] SUCCESS) ->
RemoveSelf, NO ReleaseShare.  Area mismatch [pobj+0x12] vs m_pArea(0xEA)
-> RemoveSelf + ReleaseShare 0x599E70, NO GetPos.  GetPos vcall
[pobj vt+0x1C] -> x=ebp, y saved @E+0x14 (ebp PUSHED here, popped only
at 0x578E13 -- the whole track tail runs at esp=E-4).  m_bTrackTarget-
Height(0xC4) == 0 -> interp arm: (short)m_nStartHeight(0x16C)*dist /
m_nStartDistance, delta vs m_nCurrentHeight(0x16E) added into
m_posZ(0xE), current height stored (16-bit).  Non-sprite pobj (Get-
ObjectType vcall slot +4 vs [0x84c507] TYPE_SPRITE) -> skip to tail.
Track path: GetDeny 0x599C70(&out@E+0xC, targetId, flag, -1); SHARED
[0x851870] retries the SAME call (stub 'rets' sequence); != SUCCESS ->
tail.  CalculateFxRect vcall [ani vt+4](&CRect@E+0x20, &CPoint@E+0x18,
posZ=[pobj+0xE]) -- payload = (CRect.bottom - CRect.top) >> 1, BOTH
read back from the first stack arg ([esp+0x30]/[esp+0x28] at esp=E-4
= E+0x2C/E+0x24).  ReleaseDeny 0x59A010; step arm: posZ == payload ->
skip; else posZ-1 (startHeight >= 0) or posZ+1 (< 0) stored at
0x578DD4/0x578DCC then 0x578DDA `mov [esi+0xE],eax` RESTORES the old
value -- exe net no-op (ours stores the old value directly at its
step; net identical, NOT a finding -- pinned here so a future "fix"
on either side DENIES).  Common tail 0x578DDD: ReleaseShare; UBTP
`call [eax+0x84]`(x=ebp, y=[esp+0x18]); sparkle if m_bSparkle(0xE2):
op-new 0x7FC95B(0xCA), ctor 0x51AE40(colour=[esi+0x9A], type
[0x84d600]=1, puffs [0x84d5f0]=25), AddToArea vcall [SP vt+8]
(m_pArea, &m_pos, posZ, listType [0x84c50c]=0); SetCoordinates
0x7AA5E0(&m_sound(0xEE), x=[esi+6], y=[esi+0xA], z=[esi+0xE]).
Ours (src/CProjectileSingleTarget.cpp CProjectileSingleTarget::AIUpdate,
read again instruction by instruction 2026-12-28): same arm set; ours reads pobj's area via native CGameObject::GetArea and posZ
directly at its own CGameObject offsets -- dual-planted below.

Interception (fake vtables, NOT code patches -- patching the exe's
3-byte `ff 52 08` at 0x578EA2 with a 5-byte E8 would clobber the
`mov edx,[esi+0xe]` at 0x578EA5, which is BOTH SetCoordinates' first
setup and the sparkle-off `je 0x578ea5` target): [this]=vt_this with
+0x70 OnArrival / +0x74 RemoveSelf / +0x84 UBTP; [m_animation]=vidvt
slot 0 FrameAdvance; [pobj]=sprvt with +0x04 GetObjectType / +0x1C
GetPos; [ani]=anivt slot 1 CalculateFxRect; [SP]=spvt slot 2
AddToArea.  The animation ECX is masked on the CFX stub: the exe
dispatches virtually on [pobj+0x50F0] while ours calls the static
CGameAnimation::CalculateFxRect on native GetAnimation(pobj)
(0x5C6A60 = `lea eax,[ecx+0x4870]; ret`, no deref -- runs native
in-emulation) -- a fixture-level abstraction, not a proven divergence.

Deliberately undriven: the UtilAssert arm 0x578D5F (pobj+0x50F0 ==
0 -> 0x780C00) -- we plant a non-null ani; and the op-new null return
arm 0x578E4B -> 0x578E7C -> 0x578E7E dereferences the null SP (UB --
never copied).

Seams (c580b30/c405f60 G2 rule): exe seeds [chitin+0x1C54]=game and
reads the array at [game+0x372C]; ours seeds [chitin +
CBaldurChitin::m_pObjectGame] = game + game_pad with game_pad =
0x372C - ours CInfGame m_cObjectArray (both live via
layout.our_offsets), and runs its real native accessor chain, so
GetShare/GetDeny/ReleaseDeny/ReleaseShare's `this` (game+0x372C)
compares unmasked.  Time-stop is DUAL-planted: exe at
[game+0x4B40]/[+0x4B44], ours at [game+game_pad + m_nTimeStop/
m_nTimeStopCaster] (names live; header comments are exe offsets).
pobj's area and posZ are DUAL-planted too (exe direct reads at
+0x12/+0xE vs ours native GetArea / direct read at ours' CGameObject
offsets) -- only the `this` blob is state-compared, auxiliary blobs
are exempt (c580b30 precedent), so per-side plants at different
offsets are safe.  The whole allocation sequence is inp-independent,
so every blob lands at the same address on both sides.  game/chitin/
pobj exceed machine.py's 32 KB bump area and live in a per-case aux
region 0x13000000 (mem_map'ed in build, 'other'-region exempt); all
small blobs stay in the bump area.

op-new size: exe pushes 0xCA, ours 0xD8 (kept divergence, documented
at the sparkle port) -- arg0 masked.  m_pArea name shadowing: both
CGameObject (0x12) and CProjectile (0xEA) carry an m_pArea in the
field tables; the orig side asserts the CProjectile resolution
(0xEA, the 0x578C6E listing literal) and the area-mismatch set is the
detector if ours ever resolves the shadow wrong.

SETS cover: full walk with sparkle; time-stop other-caster (empty
log); time-stop own-caster; same-cell arrivals (positive and
negative coords); distance arrival (dist 73 <= step^2), the equal
edge (dist == step^2: jg 0x578BA0 not taken -> OnArrival) and one
step^2 over (walk goes on); start-distance 0; lifetime 0 (RemoveSelf
+ 0xFFFF wrap store); INVALID target (UBTP from m_targetPos, no array
calls); GetShare miss (RemoveSelf, NO ReleaseShare); area mismatch
(RemoveSelf + ReleaseShare, NO GetPos); interp cross-negative; interp
negative start height; track with non-sprite object type; deny retry
(SHARED then SUCCESS); deny immediate; deny fails outright (rc 2: no
CFX, no ReleaseDeny); deny skip (posZ == payload); sparkle off.

HISTORY (task 259): until 2026-12-28 the table's base point was
(0,0) -> target (9,3), with the note claiming "cells differ (y arm)".
3/12 == 0 is the SAME cell, so every walk set ended after FrameAdvance
with OnArrival (2 calls, icount 62/76 -- the same-cell record); no
arm behind the cell check had ever run under emulation, and
'dist-arrive' (0,0)->(3,6) arrived through the cell check too.  The
base point is now (32,21) -> (41,24): x cells equal, y cells 1 and 2,
the same distance 97, so every set's call count above was re-read
from the verbose log (walk 9, deny 13/14, sparkle off 6).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 578AB0.md)
EXE_G_GAME_MEMBER = 0x1C54
EXE_ARRAY_OFF = 0x372C
EXE_TIMESTOP = 0x4B40
EXE_TIMESTOP_CASTER = 0x4B44
EXE_THIS_M_PAREA = 0xEA          # `cmp dword ptr [esi + 0xea]` @0x578C6E
EXE_POBJ_AREA = 0x12             # `mov eax, [ecx + 0x12]` @0x578C6B
EXE_POBJ_POSZ = 0xE              # `mov ebx, [eax + 0xE]` @0x578D51

# fake-vtable slot targets (STUB_PAGE + 0x10 spacing)
V_FRAMEADV = 0x100
V_ONARRIVAL = 0x110
V_REMOVESELF = 0x120
V_UBTP = 0x130
V_GETOBJTYPE = 0x140
V_GETPOS = 0x150
V_CFX = 0x160                    # exe side's CalculateFxRect vcall target
V_ADDTOAREA = 0x170

# Big-blob arena.  machine.py's bump area is 32 KB (blk_alloc asserts
# BLK_PTR < SENT['anim'] at BLK_LO+0x8000); this row's exe-mandated
# minimums ALONE (game >= 0x4B48, pobj >= 0x50F4, chitin >= 0x1C58)
# overflow it, so the three big blobs move to a per-case aux region.
# Writes there classify as the 'other' region (machine.py _region()),
# which final_state never replays or compares -- exactly like bump-area
# auxiliary blobs, so per-side plants at different offsets are safe.
# mem_map inside build() has precedent (c44ba90/c45e870).
AUX_LO, AUX_SZ = 0x13000000, 0x20000
AUX_PTR = [AUX_LO]
GAME_SZ = 0x4B60                 # exe time-stop reads up to +0x4B44+4
CHITIN_SZ = 0x1C60               # chitin member at +0x1C54
POBJ_SZ = 0x5100                 # exe ani at +0x50F0


def aux_alloc(size):
    size = (size + 0xF) & ~0xF
    assert AUX_PTR[0] + size <= AUX_LO + AUX_SZ, hex(AUX_PTR[0])
    out = AUX_PTR[0]
    AUX_PTR[0] += size
    return out


CASE = {
    'name': 'CProjectileSingleTarget::AIUpdate',
    'short': 'CProjectileSingleTarget::AIUpdate',
    'exe': 0x578AB0,
    'ours': 'CProjectileSingleTarget::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'this_size': 0x2A0,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_speed', 'm_targetId',
                'm_nSparkleColour', 'm_bTrackTargetHeight', 'm_targetPos',
                'm_bSparkle', 'm_pArea', 'm_sound', 'm_nStartHeight',
                'm_nCurrentHeight', 'm_nStartDistance', 'm_animation',
                'm_nLifetime'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'share_orig': 0x599A50,
        'share_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'deny_orig': 0x599C70,
        'deny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_orig': 0x59A010,
        'releasedeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'release_orig': 0x599E70,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'setcoords_orig': 0x7AA5E0,
        'setcoords_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'ctor_orig': 0x51AE40,
        'ctor_ours': ('map', '??0CGameObject84D624@@QAE@GGG@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'cfx_ours': ('map', '?CalculateFxRect@CGameAnimation@@QAEXAAVCRect@@AAVCPoint@@H@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    AUX_PTR[0] = AUX_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_map(AUX_LO, AUX_SZ)
    off = ctx['off'][side]
    if side == 'orig':
        # m_pArea is shadowed (CGameObject 0x12 vs CProjectile 0xEA); the
        # exe listing literal pins the CProjectile one
        assert off['m_pArea'] == EXE_THIS_M_PAREA, off['m_pArea']

    # --- blobs (inp-independent order -> identical addresses both sides) ---
    vt_this = blk_alloc(0x100)
    area = blk_alloc(0x40)
    parea = blk_alloc(0x40)       # the mismatching area for area-mismatch
    vidcell = blk_alloc(0x40)
    vidvt = blk_alloc(0x40)
    game = aux_alloc(GAME_SZ)     # covers exe +0x4B44 and ours' dual plants
    chitin = aux_alloc(CHITIN_SZ)
    pobj = aux_alloc(POBJ_SZ)     # >= exe 0x50F4 and ours' anim +0x4874
    sprvt = blk_alloc(0x40)
    ani = blk_alloc(0x40)
    anivt = blk_alloc(0x40)
    cpt = blk_alloc(8)
    sp = blk_alloc(0xD8)          # ours' op-new size; exe asks 0xCA (masked)
    spvt = blk_alloc(0x40)

    # this blob: fake vtable + member seeds (per-side offsets via field map)
    m.uc.mem_write(vt_this + 0x70, struct.pack('<I', STUB_PAGE + V_ONARRIVAL))
    m.uc.mem_write(vt_this + 0x74, struct.pack('<I', STUB_PAGE + V_REMOVESELF))
    m.uc.mem_write(vt_this + 0x84, struct.pack('<I', STUB_PAGE + V_UBTP))
    m.uc.mem_write(this, struct.pack('<I', vt_this))
    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posZ']))
    m.set_this(off['m_id'], struct.pack('<I', inp['mid'] & 0xFFFFFFFF))
    m.set_this(off['m_speed'], struct.pack('<h', inp['speed']))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['target'] & 0xFFFFFFFF))
    m.set_this(off['m_nSparkleColour'], struct.pack('<H', inp['colour']))
    m.set_this(off['m_bTrackTargetHeight'], struct.pack('<I', inp['track']))
    m.set_this(off['m_targetPos'], struct.pack('<ii', inp['tx'], inp['ty']))
    m.set_this(off['m_bSparkle'], struct.pack('<I', inp['sparkle']))
    m.set_this(off['m_nStartHeight'], struct.pack('<h', inp['startH']))
    m.set_this(off['m_nCurrentHeight'], struct.pack('<h', inp['curH']))
    m.set_this(off['m_nStartDistance'], struct.pack('<i', inp['startD']))
    m.set_this(off['m_animation'], struct.pack('<I', vidcell))
    m.set_this(off['m_nLifetime'], struct.pack('<H', inp['lifetime']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.uc.mem_write(vidvt + 0x00, struct.pack('<I', STUB_PAGE + V_FRAMEADV))
    m.uc.mem_write(vidcell, struct.pack('<I', vidvt))

    # G2 seam: chitin -> game -> CGameObjectArray (c580b30 docstring)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, struct.pack('<I', game))
        m.uc.mem_write(game + EXE_TIMESTOP, struct.pack('<i', inp['tstop']))
        m.uc.mem_write(game + EXE_TIMESTOP_CASTER,
                       struct.pack('<I', inp['tcast'] & 0xFFFFFFFF))
        game_pad = 0
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        cg = layout.our_offsets(pdb, 'CInfGame')
        arr = cg['m_cObjectArray'][0]     # m_pObjectGame is chitin's (= ch)
        ts = cg['m_nTimeStop'][0]
        tsc = cg['m_nTimeStopCaster'][0]
        game_pad = EXE_ARRAY_OFF - arr
        assert ch + 4 <= CHITIN_SZ, hex(ch)
        assert game_pad + max(ts, tsc) + 4 <= GAME_SZ, hex(game_pad)
        m.uc.mem_write(chitin + ch, struct.pack('<I', game + game_pad))
        m.uc.mem_write(game + game_pad + ts, struct.pack('<i', inp['tstop']))
        m.uc.mem_write(game + game_pad + tsc,
                       struct.pack('<I', inp['tcast'] & 0xFFFFFFFF))
    arrobj = game + EXE_ARRAY_OFF        # self-referential: load or lea agree
    m.uc.mem_write(game + EXE_ARRAY_OFF, struct.pack('<I', arrobj))

    # the shared sprite: GetObjectType (+4) and GetPos (+0x1C) slots; its
    # area and posZ are dual-planted (exe direct reads vs ours native
    # GetArea / direct read at ours' CGameObject offsets)
    m.uc.mem_write(sprvt + 0x04, struct.pack('<I', STUB_PAGE + V_GETOBJTYPE))
    m.uc.mem_write(sprvt + 0x1C, struct.pack('<I', STUB_PAGE + V_GETPOS))
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))
    # pobj's area and posZ are DUAL-planted (exe direct reads at +0x12/
    # +0xE vs ours native GetArea / direct read at ours' CGameObject
    # offsets); pobj is an aux blob, exempt from the state compare, so
    # the per-side plants at different offsets are safe.  planted_area
    # flips to parea for the area-mismatch set.
    planted_area = parea if not inp.get('area_same', True) else area
    if side == 'orig':
        m.uc.mem_write(pobj + EXE_POBJ_AREA, struct.pack('<I', planted_area))
        m.uc.mem_write(pobj + EXE_POBJ_POSZ, struct.pack('<i', inp['tposZ']))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        assert go['m_posZ'][0] + 4 <= POBJ_SZ, hex(go['m_posZ'][0])
        m.uc.mem_write(pobj + go['m_pArea'][0], struct.pack('<I', planted_area))
        m.uc.mem_write(pobj + go['m_posZ'][0], struct.pack('<i', inp['tposZ']))
    # exe reads the animation at [pobj+0x50F0] (UtilAssert arm if null);
    # ours resolves it via native GetAnimation(pobj) -- plant ani on OURS
    # too, defensively (a null there would hit any null-check/deref;
    # aux-blob plant, exempt from the compare).
    if side == 'orig':
        m.uc.mem_write(pobj + 0x50F0, struct.pack('<I', ani))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ganim = layout.our_offsets(pdb, 'CGameSprite')['m_animation'][0]
        assert ganim + 4 <= POBJ_SZ, hex(ganim)
        m.uc.mem_write(pobj + ganim, struct.pack('<I', ani))
    m.uc.mem_write(anivt + 0x04, struct.pack('<I', STUB_PAGE + V_CFX))
    m.uc.mem_write(ani, struct.pack('<I', anivt))
    m.uc.mem_write(cpt, struct.pack('<ii', inp['cx'], inp['cy']))
    m.uc.mem_write(spvt + 0x08, struct.pack('<I', STUB_PAGE + V_ADDTOAREA))
    m.uc.mem_write(sp, struct.pack('<I', spvt))

    # --- stubs ---
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': STUB_PAGE + V_FRAMEADV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    m.add_stub({'name': 'CProjectileSingleTarget::OnArrival', 'kind': 'code',
                'addr': STUB_PAGE + V_ONARRIVAL, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    m.add_stub({'name': 'CProjectileSingleTarget::RemoveSelf', 'kind': 'code',
                'addr': STUB_PAGE + V_REMOVESELF, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    # UBTP(x, y): exe pushes y then x -> arg0 = x; all compare
    m.add_stub({'name': 'CProjectileSingleTarget::UpdateBeamTargetPoint',
                'kind': 'code', 'addr': STUB_PAGE + V_UBTP,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'default': {}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + V_GETOBJTYPE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp.get('objtype', 0x31)}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + V_GETPOS, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})
    # (CRect&, CPoint&, posZ): ECX and both refs are per-side (masked);
    # posZ = [pobj + posZ-offset] planted equal -> compared.  The CRect
    # layout {left,top,right,bottom} is the payload source: the exe reads
    # bottom/top back from arg0, payload = (30-10)>>1 = 10.
    cfx = addrs['cfx_ours'] if side == 'ours' else STUB_PAGE + V_CFX
    m.add_stub({'name': 'CGameAnimation::CalculateFxRect', 'kind': 'code',
                'addr': cfx, 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, None],
                'default': {'writes': [(0, [1, 10, 2, 30]), (1, [7, 9])]}})
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['share_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'default': ({'ret': 2} if inp.get('share_miss') else
                            {'writes': [(2, [pobj])], 'ret': 0})})
    deny = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
            'addr': addrs['deny_' + side], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16,
            'arg_masks': [None, None, 0xFF, 0, None]}
    if inp.get('deny_retry'):
        # SHARED (4) then SUCCESS (0); the out slot gets pobj both times
        deny['rets'] = [4, 0]
        deny['rets_writes'] = [[(2, [pobj])], [(2, [pobj])]]
    elif inp.get('deny_fail'):
        # neither SHARED (4) nor SUCCESS (0): out slot untouched
        deny['default'] = {'ret': 2}
    else:
        deny['default'] = {'writes': [(2, [pobj])], 'ret': 0}
    m.add_stub(deny)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # ECX = &m_sound (per-side offset, masked); x/y/z compare
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': addrs['setcoords_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # sparkle ctor(colour, type, puffs): ECX = SP compared, all args compare
    m.add_stub({'name': 'CGameObject84D624::CGameObject84D624', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'ret': 'ecx'})
    # operator new(size) -- cdecl, CALLER-cleaned (exe `add esp,4` at
    # 0x578E42): the stub must pop 0 or ESP ends +4 and the whole sparkle
    # tail runs shifted (the epilogue ret would read the fs-save slot).
    # arg_masks index 0 IS the size arg for non-thiscall; sizes 0xCA vs
    # 0xD8 are the documented kept divergence -> masked.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0], 'default': {'ret': sp}})
    # AddToArea(pArea, &m_pos, posZ, listType): ECX = SP compared; &m_pos
    # per-side (exe this+6, ours this+ours-off) masked; listType low byte
    m.add_stub({'name': 'CGameObject84D624::AddToArea', 'kind': 'code',
                'addr': STUB_PAGE + V_ADDTOAREA, 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, 0xFF],
                'default': {'ret': 1}})
    return m


W = dict(mid=0xBEEF, target=0x1234, px=32, py=21, posZ=50, tx=41, ty=24,
         speed=6, startH=10, curH=5, startD=50, lifetime=100, colour=3,
         track=0, sparkle=1, tstop=0, tcast=0, cx=700, cy=480, tposZ=25,
         share_miss=False, deny_retry=False, deny_fail=False, objtype=0x31,
         area_same=True)

SETS = {
    # dist 97 > (6+1)^2, startD 50, lifetime 100: interp (10*97)/50 = 19,
    # delta 14 -> posZ 64; sparkle on.  The cells MUST differ or the walk
    # ends after FrameAdvance: x cells 32/16 == 41/16, y cells 21/12 = 1
    # and 24/12 = 2 (y arm).  The first version of this table used
    # (0,0)->(9,3): 3/12 == 0 is the SAME cell, so every walk set arrived
    # at once and no arm behind the cell check ever ran.
    'full-walk-sparkle': dict(W),
    # time-stop held by another caster: NOTHING runs (empty call log)
    'tstop-other-caster': dict(W, tstop=1, tcast=0x999),
    # time-stop held by THIS projectile: normal walk
    'tstop-own-caster': dict(W, tstop=1, tcast=0xBEEF),
    # same cell both axes -> OnArrival, nothing else
    'same-cell-arrive': dict(W, px=32, py=6, tx=40, ty=7),
    # negative coords through the round-to-zero cell math -> OnArrival
    'same-cell-neg': dict(W, px=-17, py=-3, tx=-16, ty=-3),
    # dist 73 <= 21^2 -> OnArrival via the distance arm (y cells 1 and 2)
    'dist-arrive': dict(W, px=32, py=21, tx=35, ty=27, speed=20),
    # dist == step^2 exactly (x cell differs, 0^2*16/9 + 16^2 == (15+1)^2):
    # the jg at 0x578BA0 is not taken -> OnArrival via the distance arm
    'dist-eq-arrive': dict(W, tx=16, ty=0, speed=15),
    # dist one step^2 over (256 > 15^2): the walk goes on (interp arm)
    'dist-over-walk': dict(W, tx=16, ty=0, speed=14),
    # start distance 0 -> OnArrival via the start-distance arm
    'startdist-0-arrive': dict(W, startD=0),
    # lifetime 0: 0-1 wraps to 0xFFFF in the member, RemoveSelf fires
    'lifetime-0': dict(W, lifetime=0),
    # INVALID target: UBTP(m_targetPos) then sparkle, no array calls
    'target-invalid': dict(W, target=-1),
    # GetShare misses: RemoveSelf, NO ReleaseShare
    'share-miss': dict(W, share_miss=True),
    # shared sprite lives in another area: RemoveSelf + ReleaseShare,
    # NO GetPos
    'area-mismatch': dict(W, area_same=False),
    # startHeight 0: interp (0*97)/50 = 0, delta -5 -> posZ 45, curH 0
    'interp-cross-neg': dict(W, startH=0),
    # startHeight -10: (-970)/50 = -19, delta -24 -> posZ 26, curH -19
    'interp-startneg': dict(W, startH=-10),
    # track on but pobj is not a TYPE_SPRITE: skip to tail (ReleaseShare
    # + UBTP(cpt) + sparkle + SetCoordinates), NO GetDeny/CFX
    'track-nonsprite': dict(W, track=1, objtype=0x20),
    # GetDeny returns SHARED then SUCCESS: two calls, CFX, ReleaseDeny,
    # step arm computes then the 0x578DDA restore keeps posZ at 50
    'deny-retry': dict(W, track=1, deny_retry=True),
    # GetDeny succeeds first try
    'deny-once': dict(W, track=1),
    # GetDeny fails outright (rc 2, no retry): NO CFX, NO ReleaseDeny,
    # straight to the tail (ReleaseShare + UBTP + sparkle + SetCoordinates)
    'deny-fail': dict(W, track=1, deny_fail=True),
    # posZ already equals the payload (10): the je skips the step stores
    'deny-skip': dict(W, track=1, posZ=10),
    # sparkle off: no new/ctor/AddToArea; SetCoordinates still runs
    'sparkle-off': dict(W, sparkle=0),
}
