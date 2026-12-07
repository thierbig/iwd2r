"""0x52F9E0 CProjectileSkullTrap::AIUpdate (SKULLTRAP/GLYPH: travel, then
timed ground bursts).

Shape (exe 0x52F9E0-0x52FC1F, pefile+capstone this segment; ours
0x6dd9b0, objdump):

    timestop gate: [chitin 0x8CF6DC]+0x1C54 game; [game+0x4B40] != 0 AND
        [game+0x4B44] != this->m_id (exe +0x5C) => exit 0x52FC0F with
        NOTHING recorded.  g2.plant_g2 dual-plants BOTH timestop dwords
        per side (exe +0x4B40/+0x4B44, ours game_pad+0x4B00/+0x4B04).
    m_nState == 0 (exe dword [0x2A8] / ours [0x2D0]) -> TRAVEL path:
      m_animation->FrameAdvance()  -- m_animation is a POINTER member
        (exe 0x52FA2C `mov ecx,[esi+0x192]; mov edx,[ecx]; call [edx]`,
        slot 0): plant = obj blob whose +0 is its vtable (c5306f0
        shape).  exe anchors slot 0 at its real CVidCell::FrameAdvance
        0x7ADFE0, ours ?FrameAdvance@CVidCell@@UAEHXZ (0x820e00).
      iso range test (0x52FA38-0x52FA7E): dy = m_targetPos.y - m_pos.y,
        dist2 = dx*dx + (dy*dy << 4)/9 -- the exe does the /9 as the
        0x38E38E39 sar-magic multiply -- vs (movsx word m_speed [0x70]
        + 1)^2, SIGNED jg 0x52FA98 -> far.
      close -> this vtable slot 0x70 OnArrival (exe 0x52D7F0 / ours
        ?OnArrival@CProjectile@@UAEXXZ 0x6d0230) and EARLY EXIT (no
        UBPT, no sparkle, no sound move).
      far -> slot 0x84 UpdateBasedOnTargetPoint(m_targetPos.x,
        m_targetPos.y) (exe 0x52BD20 push y,push x / ours
        ?UpdateBasedOnTargetPoint@CProjectileBAM@@UAEXHH@Z 0x6e0210).
      m_bSparkle (exe dword [0xE2] / ours [0x100]) -> sparkle:
        operator new(0xCA) 0x7FC95B -- OURS ASKS 0xD8 (0x6dd9b0 `push
        0xd8`): REAL sizeof drift (the preserved-UB tail of
        CGameObject84D624's members), masked raw arg 0, ret still
        compared (same scripted sparkle address both sides).
        CGameObject84D624 ctor(colour, wType, puffs) 0x51AE40 -- STUBBED
        (the exe ctor reads the game and builds jump tables), so the
        sparkle vptr is PLANTED: slot 8 = its real AddToArea (exe
        0x51C3D0 / ours ?AddToArea@CGameObject84D624@@... 0x59ab80).
        Args clean: colour = word m_nSparkleColour [0x9A]/[0xB4];
        wType = exe word static [0x84D600] == 1 == ours word static
        [0xC5657C] (pefile-verified byte-equal); puffs = exe word
        static [0x84D5F0] == 0x19 == ours LITERAL 0x19.
        sparkle->AddToArea(m_pArea, &m_pos, m_posZ, listType) through
        slot 8: &m_pos receiver-arg DRIFTS (exe lea this+6 at 0x52FA58,
        reused from the range math / ours this+8) -> mask raw idx 2;
        listType = exe byte static [0x84C50C] == 0 == ours literal 0.
        The exe's new==0 arm (xor eax,eax then `mov edx,[eax]` --
        NULL DEREF, preserved UB) is undriven: the scripted new ret is
        the sparkle address, never 0.
      CSound::SetCoordinates(m_pos.x, m_pos.y, m_posZ) 0x7AA5E0 -- the
        far path ALWAYS moves the sound (sparkle or not; 0x52FB24 is
        the join of both arms).  Receiver &m_sound drifted (exe +0xEE /
        ours +0x10C) -> mask raw idx 0.
    m_nState != 0 -> BURST path:
      m_bExplodeCell1Active [0x2F6] -> cell1->FrameAdvance() and
        m_bExplodeCell2Active [0x3D4] -> cell2->FrameAdvance().  The
        cells are EMBEDDED CVidCell objects (`CVidCell m_explodeCell1`,
        CProjectileBAM.h): exe 0x52FB56 `mov edx,[esi+0x2FA]; lea
        ecx,[esi+0x2FA]; call [edx]` -- the VTABLE POINTER LIVES AT THE
        MEMBER OFFSET, one-level plant (unlike m_animation above).
        Both sites share one stub whose raw idx 0 (receiver this+0x2FA
        / this+0x328...) is masked for the drift.
      m_lingerCountdown [0x2AE] != 0 -> dec, store, exit (0x52FC07).
      zero -> AreaEffect(0) 0x52D430 DIRECT (not virtual; ours ILT ->
        ?AreaEffect@CProjectileExploding@@QAEHE@Z 0x6ddee0).  Nonzero
        ret -> m_lingerCountdown = m_lingerPeriod [0x2AC] AND
        dec m_strikesLeft [0x2A6] (both inside the ret!=0 block).
      m_strikesLeft > 0 (exe `cmp word,0 / jg` 0x52FBAA / ours `cmp
        word,1 / jge` -- EXACTLY equivalent for every signed word) ->
        exit.  Else slot 0x48 RemoveFromArea (exe 0x4C7F60 / ours
        ?RemoveFromArea@CGameObject@@UAEXXZ 0x599810), then
        game_array->Delete(m_id, THREAD_ASYNCH, NULL, INFINITE)
        0x59A530 via chitin->game->+0x372C (array object same absolute
        address both sides -- the g2 seam plants it; ours' outlined
        accessors 0x409336 run REAL unstubbed).  Flags BYTE width
        0xFF (ours loads the THREAD_ASYNCH static [0xC5683F] into cl
        of ECX still holding the array pointer -- c574aa0 dirty-flags
        rule; exe xor-clears; statics byte-equal 00).  al ==
        byte [0x85186C] SUCCESS ([0xC56838] ours, byte-equal 00) ->
        slot 0 deleting dtor, push 1 (exe 0x52F5E0 / ours
        ??_ECProjectileSkullTrap@@UAEPAXI@Z 0x6bff30); the exe's
        `test esi,esi` guard in front of it is DEAD (esi = this was
        dereferenced all along; c529950 precedent).

LAYOUT DRIFT (real findings, reconciled by field_map + per-side
plants -- NOT waived): CGameObject family m_id 0x5C -> 0x64, m_pos 6 ->
8, m_posZ 0xE -> 0x10; CProjectile family m_speed 0x70 -> 0x7A,
m_nSparkleColour 0x9A -> 0xB4, m_bSparkle 0xE2 -> 0x100, m_pArea 0xEA
-> 0x108, m_sound 0xEE -> 0x10C, m_targetPos 0xC8 -> 0xE4;
CProjectileBAM m_animation 0x192 -> 0x1B4; CProjectileExploding block
m_strikesLeft 0x2A6 -> 0x2CE, m_nState 0x2A8 -> 0x2D0,
m_lingerPeriod 0x2AC -> 0x2D4, m_lingerCountdown 0x2AE -> 0x2D6,
m_bExplodeCell1Active 0x2F6 -> 0x324, m_explodeCell1 0x2FA -> 0x328,
m_bExplodeCell2Active 0x3D4 -> 0x404, m_explodeCell2 0x3D8 -> 0x408.
field_map bridges exactly the two members AIUpdate STORES
(m_lingerCountdown, m_strikesLeft); everything else is READ-ONLY ->
planted per side (pre-run plants never enter the compare).

Seams: g2.plant_g2 (chitin -> game -> array + per-side timestop); fake
vtable on this (slots 0 dtor / 0x48 RFA / 0x70 OnArrival / 0x84 UBPT,
matching exe vtable 0x84DD80 read this segment), on the animation blob
(slot 0 FrameAdvance), a shared cell vtable (slot 0 FrameAdvance)
planted at BOTH embedded cell offsets, and the sparkle vtable (slot 8
AddToArea).  this_size = 0x4B8 = exe sizeof(CProjectileSkullTrap)
(m_explodeSound CString at 0x4B4 + 4; the decoder's op-new 0x4B8); the
harness only ever ENLARGES the this block for ours.

Returns 'void'.

SETS cover:
  basic       state 0, far (dx 100 vs speed 3): FA + UBPT + SetCoords,
              no sparkle.
  arrival     dist2 0 <= (0+1)^2: OnArrival ONLY, early exit.
  sparkle     far + sparkle flag + area: + new + ctor + AddToArea +
              SetCoords.
  iso-dist    dy = -3 pins the 16/9 factor: dist2 = 16 > (2+1)^2 = 9
              -> far.  A 9/16 factor (5) or a swapped dx/dy weighting
              (9) would go close -> DIFF.
  tstop       another caster's time stop: NOTHING recorded.
  tstop-self  timestop held by this projectile's own id: like basic.
  linger      state 1, cell1 active, countdown 3: cell1 FA + dec,
              exit.  No cell2 FA (the per-cell gates).
  cells       state 1, both cells active, countdown 0xFFFF: both FAs +
              dec.
  burst       state 1, countdown 0, AreaEffect 1, strikes 2: AE +
              refill (countdown = period, strikes 2->1) -> still > 0,
              exit.
  burst-last  strikes 1: refill to 0 -> NOT > 0 -> RFA + Delete +
              dtor (pins the cmp 0/jg vs cmp 1/jge equivalence).
  expire      strikes 0, AreaEffect 0 (no refill): RFA + Delete +
              dtor.
  del-fail    Delete DELETED(2): RFA + Delete, NO dtor.
  edges       Delete ret 0x100 + id 0x7FFFFFFF + cell1 active: pins the
              BYTE compare -- al == 0 == SUCCESS even though the dword
              ret is nonzero, so the dtor still runs.
"""

import struct
from pathlib import Path

THIS_SIZE = 0x4B8             # exe sizeof(CProjectileSkullTrap)
ANIM_SIZE = 0x40              # m_animation pointee + its fake vtable
AREA_SIZE = 0x40              # CGameArea stand-in (opaque)

CASE = {
    'name': 'CProjectileSkullTrap::AIUpdate',
    'short': 'SkullTrap::AIUpdate',
    'exe': 0x52F9E0,
    'ours': 'CProjectileSkullTrap::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CProjectileSkullTrap',
    'this_size': THIS_SIZE,
    'members': ('m_id', 'm_pos', 'm_posZ', 'm_animation', 'm_speed',
                'm_nSparkleColour', 'm_bSparkle', 'm_pArea',
                'm_targetPos', 'm_nState', 'm_strikesLeft',
                'm_lingerPeriod', 'm_lingerCountdown',
                'm_bExplodeCell1Active', 'm_explodeCell1',
                'm_bExplodeCell2Active', 'm_explodeCell2'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,   # g_pBaldurChitin (timestop + Delete)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'fa_orig': 0x7ADFE0,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
        'onarr_orig': 0x52D7F0,
        'onarr_ours': ('map', '?OnArrival@CProjectile@@UAEXXZ'),
        'ubpt_orig': 0x52BD20,
        'ubpt_ours': ('map',
                      '?UpdateBasedOnTargetPoint@CProjectileBAM@@UAEXHH@Z'),
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'del_orig': 0x59A530,
        'del_ours': ('map',
                     '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'setcoords_orig': 0x7AA5E0,
        'setcoords_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'ae_orig': 0x52D430,
        'ae_ours': ('map', '?AreaEffect@CProjectileExploding@@QAEHE@Z'),
        # vtable slot 0: the per-class scalar deleting dtor, flag 1.
        'dtor_orig': 0x52F5E0,
        'dtor_ours': ('map', '??_ECProjectileSkullTrap@@UAEPAXI@Z'),
        # sparkle object pair (ctor stubbed -> vptr planted by hand)
        'ctor_orig': 0x51AE40,
        'ctor_ours': ('map', '??0CGameObject84D624@@QAE@GGG@Z'),
        'spadd_orig': 0x51C3D0,    # sparkle vtable slot 8
        'spadd_ours': ('map',
                       '?AddToArea@CGameObject84D624@@UAEXPAVCGameArea@@'
                       'ABVCPoint@@HE@Z'),
        'new_orig': 0x7FC95B,      # operator new (exe asks 0xCA)
        'new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'void',
}

W = dict(id=0x1234, tstop=0, tcast=0, state=0,
         px=100, py=200, pz=30, tx=200, ty=200, rng=3,
         spark=0, color=5, area=False,
         cell1=0, cell2=0, cd=0, period=7, strikes=2,
         aeret=1, delret=0)

SETS = {
    # state 0, far: FA + UBPT + SetCoords, no sparkle
    'basic':      dict(W),
    # dist2 0 vs (0+1)^2: OnArrival ONLY (early exit)
    'arrival':    dict(W, rng=0, tx=100),
    # far + sparkle: + new + ctor + AddToArea + SetCoords
    'sparkle':    dict(W, spark=1, area=True),
    # dy=-3 -> dist2 16 > (2+1)^2 9 -> far: pins the 16/9 iso factor
    'iso-dist':   dict(W, py=203, rng=2),
    # another caster's timestop: exit before anything
    'tstop':      dict(W, tstop=1, tcast=0x9999),
    # own timestop: the gate passes (caster == m_id)
    'tstop-self': dict(W, tstop=1, tcast=0x1234),
    # burst path, cell1 only, countdown 3 -> dec + exit
    'linger':     dict(W, state=1, cell1=1, cd=3),
    # burst path, both cells, countdown 0x7FFF -> dec + exit
    'cells':      dict(W, state=1, cell1=1, cell2=1, cd=0x7FFF),
    # countdown 0, AE hits, strikes 2 -> refill, still > 0, exit
    'burst':      dict(W, state=1),
    # strikes 1 -> refill to 0 -> RFA + Delete + dtor
    'burst-last': dict(W, state=1, strikes=1),
    # strikes 0, AE misses (no refill) -> RFA + Delete + dtor
    'expire':     dict(W, state=1, strikes=0, aeret=0),
    # Delete DELETED(2): no dtor
    'del-fail':   dict(W, state=1, strikes=0, aeret=0, delret=2),
    # Delete ret 0x100: BYTE cmp al == SUCCESS -> dtor still runs
    'edges':      dict(W, state=1, strikes=0, aeret=0, delret=0x100,
                       id=0x7FFFFFFF, tcast=0x7FFFFFFF, cell1=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
    else:
        g2offs = None

    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(THIS_SIZE)
    vtbl = blk_alloc(0x100)     # this: dtor / RFA / OnArrival / UBPT
    anim = blk_alloc(ANIM_SIZE)
    avtbl = blk_alloc(0x100)    # anim: slot 0 FrameAdvance
    cellvt = blk_alloc(0x100)   # BOTH embedded cells: slot 0 FrameAdvance
    sparkle = blk_alloc(0x40)   # new'd sparkle object (vptr planted)
    svtbl = blk_alloc(0x100)    # sparkle: slot 8 AddToArea
    area = blk_alloc(AREA_SIZE)

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)

    off = ctx['off'][side]
    if side == 'orig':
        # frozen exe offsets (disasm 0x52FA15/38/3B/2C/41/B0/AB/17/EA/E/
        # FA1E/B95/B9C/A3/B4C/B64 and CProjectileBAM.h comments)
        assert off['m_id'] == 0x5C
        assert off['m_pos'] == 0x6
        assert off['m_posZ'] == 0xE
        assert off['m_animation'] == 0x192
        assert off['m_speed'] == 0x70
        assert off['m_nSparkleColour'] == 0x9A
        assert off['m_bSparkle'] == 0xE2
        assert off['m_pArea'] == 0xEA
        assert off['m_targetPos'] == 0xC8
        assert off['m_nState'] == 0x2A8
        assert off['m_strikesLeft'] == 0x2A6
        assert off['m_lingerPeriod'] == 0x2AC
        assert off['m_lingerCountdown'] == 0x2AE
        assert off['m_bExplodeCell1Active'] == 0x2F6
        assert off['m_explodeCell1'] == 0x2FA
        assert off['m_bExplodeCell2Active'] == 0x3D4
        assert off['m_explodeCell2'] == 0x3D8
    else:
        # live pdb offsets; field_map bridges m_lingerCountdown and
        # m_strikesLeft (the stored pair, real drift); the rest is
        # read-only and planted per side below
        assert off['m_id'] == 0x64
        assert off['m_pos'] == 0x8
        assert off['m_posZ'] == 0x10
        assert off['m_animation'] == 0x1B4
        assert off['m_speed'] == 0x7A
        assert off['m_nSparkleColour'] == 0xB4
        assert off['m_bSparkle'] == 0x100
        assert off['m_pArea'] == 0x108
        assert off['m_targetPos'] == 0xE4
        assert off['m_nState'] == 0x2D0
        assert off['m_strikesLeft'] == 0x2CE
        assert off['m_lingerPeriod'] == 0x2D4
        assert off['m_lingerCountdown'] == 0x2D6
        assert off['m_bExplodeCell1Active'] == 0x324
        assert off['m_explodeCell1'] == 0x328
        assert off['m_bExplodeCell2Active'] == 0x404
        assert off['m_explodeCell2'] == 0x408

    # chitin -> CInfGame -> array + per-side timestop dwords
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)

    # fake vtable on this: dtor / RFA / OnArrival / UBPT, rest sentinel
    slots = {0: addrs['dtor_' + side], 0x48: addrs['rfa_' + side],
             0x70: addrs['onarr_' + side], 0x84: addrs['ubpt_' + side]}
    for s in range(0, 0x100, 4):
        m.uc.mem_write(vtbl + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.set_this(0, struct.pack('<I', vtbl))
    m.uc.mem_write(this, struct.pack('<I', vtbl))

    # fields (read-only here except the field_map-bridged countdown /
    # strikes stores, which happen at run time)
    m.set_this(off['m_id'], struct.pack('<I', inp['id']))
    m.set_this(off['m_pos'], struct.pack('<II', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<I', inp['pz']))
    m.set_this(off['m_animation'], struct.pack('<I', anim))
    m.set_this(off['m_speed'], struct.pack('<h', inp['rng']))
    m.set_this(off['m_nSparkleColour'], struct.pack('<H', inp['color']))
    m.set_this(off['m_bSparkle'], struct.pack('<I', inp['spark']))
    m.set_this(off['m_pArea'],
               struct.pack('<I', area if inp['area'] else 0))
    m.set_this(off['m_targetPos'], struct.pack('<II', inp['tx'], inp['ty']))
    m.set_this(off['m_nState'], struct.pack('<i', inp['state']))
    m.set_this(off['m_strikesLeft'], struct.pack('<h', inp['strikes']))
    m.set_this(off['m_lingerPeriod'], struct.pack('<h', inp['period']))
    m.set_this(off['m_lingerCountdown'], struct.pack('<h', inp['cd']))
    m.set_this(off['m_bExplodeCell1Active'],
               struct.pack('<I', inp['cell1']))
    m.set_this(off['m_bExplodeCell2Active'],
               struct.pack('<I', inp['cell2']))
    # EMBEDDED CVidCell explosion cells: their VTABLE POINTER lives at
    # the member offset itself (exe `mov edx,[esi+0x2FA]; lea
    # ecx,[esi+0x2FA]; call [edx]`) -- one-level plant, unlike the
    # pointer member m_animation below
    for cell in ('m_explodeCell1', 'm_explodeCell2'):
        m.set_this(off[cell], struct.pack('<I', cellvt))
    for s in range(0, 0x100, 4):
        m.uc.mem_write(cellvt + s,
                       struct.pack('<I', addrs['fa_' + side]
                                   if s == 0 else 0xDEADBEEF))

    # animation blob: POINTER member -> obj whose +0 is its vtable
    for s in range(0, 0x100, 4):
        m.uc.mem_write(avtbl + s,
                       struct.pack('<I', addrs['fa_' + side]
                                   if s == 0 else 0xDEADBEEF))
    m.uc.mem_write(anim, struct.pack('<I', avtbl))

    # sparkle object: the exe ctor is stubbed (it reads the game), so
    # the vptr is planted by hand -- slot 8 AddToArea, rest sentinel
    for s in range(0, 0x100, 4):
        m.uc.mem_write(svtbl + s,
                       struct.pack('<I', addrs['spadd_' + side]
                                   if s == 8 else 0xDEADBEEF))
    m.uc.mem_write(sparkle, struct.pack('<I', svtbl))

    # FrameAdvance(): one stub covers all three sites -- the anim
    # (clean receiver, masked harmlessly) and the two embedded cells
    # (receiver drifts this+0x2FA/0x3D8 vs this+0x328/0x408 -> mask)
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    # OnArrival(): receiver = this, no stack args
    m.add_stub({'name': 'CProjectile::OnArrival', 'kind': 'code',
                'addr': addrs['onarr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # UpdateBasedOnTargetPoint(x, y): args from m_targetPos, clean
    m.add_stub({'name': 'CProjectileBAM::UpdateBasedOnTargetPoint',
                'kind': 'code', 'addr': addrs['ubpt_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 0}})
    # operator new(size): exe asks 0xCA, ours 0xD8 -- REAL sizeof drift,
    # masked raw arg 0; ret = the scripted sparkle address (never 0, so
    # the exe's preserved-UB null arm stays undriven)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': sparkle}})
    # CGameObject84D624 ctor(colour, wType, puffs): stubbed (the exe
    # ctor reads the game); spec-level ret 'ecx' = returns-this idiom
    m.add_stub({'name': 'CGameObject84D624::ctor', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {}, 'ret': 'ecx'})
    # sparkle->AddToArea(pArea, &m_pos, posZ, listType): &m_pos drifts
    # (exe this+6 / ours this+8) -> mask raw idx 2
    m.add_stub({'name': 'CGameObject84D624::AddToArea', 'kind': 'code',
                'addr': addrs['spadd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, None],
                'default': {'ret': 0}})
    # SetCoordinates(x, y, z): receiver &m_sound drifted (exe +0xEE /
    # ours +0x10C) -> mask; x/y/z clean (same planted values)
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': addrs['setcoords_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [0, None, None, None]})
    # AreaEffect(0): direct call both sides, arg 0 clean; scripted ret
    # drives the refill block
    m.add_stub({'name': 'CProjectileExploding::AreaEffect', 'kind': 'code',
                'addr': addrs['ae_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['aeret']}})
    # RemoveFromArea(): receiver = this, no stack args
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # Delete(id, flags, ppObject, INFINITE): flags BYTE width (ours
    # pushes cl of ECX holding the array pointer, exe xor-clears); the
    # rest clean (array object same address both sides via the g2 seam,
    # id field-mapped, ppObject NULL, INFINITE -1); scripted ret drives
    # the dtor gate
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'default': {'ret': inp['delret']},
                'arg_masks': [None, None, 0xFF, None, None]})
    # scalar deleting dtor(delete flag 1): receiver = this
    m.add_stub({'name': '~CProjectileSkullTrap', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m
