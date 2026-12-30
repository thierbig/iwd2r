"""0x749FC0 CGameSprite::ProtectObject, in a made-up world (tools/emu/world.py).

30 sets, found by the search in that module; they reach 138 of the 142
basic blocks of the original.  The named sets drive the arms the plain
draws never reach: the three early Release-and-return guards, the
NOONE / NOT_SPRITE attacker shapes for the inlined Equal at 0x74a154
(same nine fields as CAIObjectType::Equal 0x40CC40), the else arm's
self-NOONE skip, the alignment switch (0x13/0x23/0x33 evil, 0x12/0x22/
0x32 neutral with both rand parities, anything else = default), the
pEnemy==NULL / pSelfAttacker==NULL selections, the NULL target, the
spell ratio arm, the attackFrame -2 -> -1 reset and the whole no-enemy
follow path with both min(nProtectRange, 6) arms.

The image_init lane (world.assemble, added for this row) plants the runtime
bytes of the CAIObjectType::NOONE/NOT_SPRITE globals into both images before
the run: the emu loads FILE bytes and never runs the CRT dynamic initializers,
so both images' globals hold stale .data garbage (exe file [0x8c770c] = 0x19,
not NOONE's 255) and the inlined Equal chains could never match -- the deep
compare arms were untestable, which is exactly what this audit row was about.

Not driven, on purpose: 0x74a3a2 (the negative-rand arm of the VC signed
modulo -- CRT rand() never returns negative, dead on both sides),
0x74a43a/0x74a46c (the UtilAssert arms for m_animation == NULL, UB the
port keeps guarded -- the three draw sets that NULL m_animation die in
the assert and compare EQUAL(assert)), 0x74a623 (the failed-new arm,
exe calls AddMessage(NULL)).  One unobservable source difference, both
sides agree at runtime: the exe's dead Set in the NOONE arm re-reads the
attacker from pTarget (+0x2002016e), ours reads pTarget->m_lAttacker --
the call lane shows it, the comparator does not care.
"""
import world

CASE = world.case(0x749FC0, 2039, 'CGameSprite', 'CGameSprite::ProtectObject', clean=True,
                  real=('CAIObjectType::Set',))

# Runtime-initialized statics: exe NOONE 0x8C7708 / NOT_SPRITE 0x8C76C8
# (dynamic initializers 0x40AB60 / 0x40ABD0), ours via the build map.  The
# emu loads FILE bytes and never runs the CRT dynamic initializers, so the
# image_init lane (world.assemble) plants the true startup bytes into both
# images before start -- without it both globals hold stale .data garbage
# (exe file [0x8c770c] = 0x19, not NOONE's 255) and the inlined Equal
# chains could never match: the deep compare arms were untestable, which is
# what this audit row was about.  What the initializers store through ctor
# 0x40AE80: args 1..8 -> +4..+8/+0x13/+0x14/+0x15 with the 0xff->0 m_nSubRace
# quirk, arg9 -> +0xa (dword), +0xe..+0x12 zeroed, arg10 -> +0x16 = [+8],
# arg11 -> +0x18 (dword).  NOONE = 0x40AB60
# (255,255,255,255,255,255,255,255,-1,0,0), so +0x16 = m_nClass = 255;
# NOT_SPRITE = 0x40ABD0 (127,...,0x80000000,0,0).  Ours' constants
# (src/CAIObjectType.cpp:435-438) are the same values at the same offsets
# (build PDB), so the field bytes plant alike on both sides.  Padding
# +9/+0x17 stays file-stale: Equal (0x40CC40) and Set (0x40B6E0) never read it.
CASE['image_init'] = [
    (0x8C7708, '?NOONE@CAIObjectType@@2V1@B',
     [(0x4, 'ffffff00ff'), (0xa, 'ffffffff0000000000'), (0x13, 'ffffffff'),
      (0x18, '00000000')]),
    (0x8C76C8, '?NOT_SPRITE@CAIObjectType@@2V1@B',
     [(0x4, '7fffff00ff'), (0xa, '000000800000000000'), (0x13, 'ffffffff'),
      (0x18, '00000000')]),
    # The type==2 spell arm (0x74a4e8) divides by CPathSearch::GRID_SQUARE_
    # SIZEX/SIZEY -- runtime-initialized on BOTH sides (exe BSS at 0x84d6a0/1,
    # ours' .data holds linker garbage f2/37 at map 0xd30334/5), so plant the
    # true 16/12 (src/CPathSearch.cpp:15-19) there too, else the idiv faults.
    (0x84D6A0, '?GRID_SQUARE_SIZEX@CPathSearch@@2EB', [(0, '10')]),
    (0x84D6A1, '?GRID_SQUARE_SIZEY@CPathSearch@@2EB', [(0, '0c')]),
]

NOONE = {'arg0.m_lAttacker.m_nEnemyAlly': 255, 'arg0.m_lAttacker.m_nGeneral': 255,
         'arg0.m_lAttacker.m_nRace': 255, 'arg0.m_lAttacker.m_nSubRace': 0,
         'arg0.m_lAttacker.m_nClass': 255, 'arg0.m_lAttacker.m_nSpecific': 255,
         'arg0.m_lAttacker.m_nGender': 255, 'arg0.m_lAttacker.m_nAlignment': 255,
         'arg0.m_lAttacker.m_nInstance': -1, 'arg0.m_lAttacker.m_nClassMask': 0}
SELF_NOONE = {k.replace('arg0', 'this'): v for k, v in NOONE.items()}

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 10},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 27},
    'draw-5': {'seed': 4, 'set': {'GetAbility#0.ret': 0}},
    'draw-6': {'seed': 2, 'set': {'sub_40CB20#0.ret.m_animation.m_animation': 0}},
    'draw-7': {'seed': 27, 'set': {'this.m_animation.m_animation': 0}},
    'draw-8': {'seed': 9},
    'draw-9': {'seed': 0},
    'draw-10': {'seed': 11, 'set': {'this.m_equipment.m_items[0]': 0}},
    'draw-11': {'seed': 8, 'set': {'GetAbility#0.ret': 0}},
    'draw-12': {'seed': 4, 'set': {'sub_40CB20#0.ret.m_animation.m_animation': 0}},
    'null-target': {'seed': 3, 'set': {'arg0': 0}},
    # ITEM_ABILITY plants draw as raw dwords (no exe leaf table), so pins are
    # offset keys: type WORD at +0 (low byte compared), maxUsageCount WORD at
    # +0x22 = high word of the +0x20 dword, usageFlags WORD at +0x24.
    'type-4': {'seed': 5, 'set': {'GetAbility#0.ret.0x0': 4}},
    'usage-empty': {'seed': 6, 'set': {'GetAbility#0.ret.0x24': 3,
                                       'GetAbility#0.ret.0x20': 0x00010000,
                                       'GetUsageCount#0.ret': 0}},
    'noone-attacker': {'seed': 7, 'set': dict(NOONE)},
    'notsprite-attacker': {'seed': 7, 'set': dict(NOONE) | {
        'arg0.m_lAttacker.m_nEnemyAlly': 127, 'arg0.m_lAttacker.m_nInstance': 0x80000000}},
    'self-noone': {'seed': 12, 'set': dict(SELF_NOONE) | {
        'arg0.m_lAttacker.m_nEnemyAlly': 1, 'arg0.m_lAttacker.m_nClass': 1}},
    'align-evil': {'seed': 13, 'set': {'this.m_typeAI.m_nAlignment': 0x33}},
    'align-neutral-even': {'seed': 14, 'set': {'this.m_typeAI.m_nAlignment': 0x22, 'rand#0': 0}},
    'align-neutral-odd': {'seed': 15, 'set': {'this.m_typeAI.m_nAlignment': 0x22, 'rand#0': 1}},
    'align-good': {'seed': 16, 'set': {'this.m_typeAI.m_nAlignment': 0x11}},
    'enemy-null': {'seed': 17, 'set': {'sub_40CB20#0.ret': 0}},
    'self-null': {'seed': 18, 'set': {'sub_40CB20#1.ret': 0}},
    # self attacker = NOT_SPRITE: drives the second compare-chain body
    # (0x74a2d2..0x74a31a), skipped unless this.m_lAttacker.m_nEnemyAlly==0x7f.
    'self-notsprite': {'seed': 12, 'set': dict(SELF_NOONE) | {
        'this.m_lAttacker.m_nEnemyAlly': 127, 'this.m_lAttacker.m_nInstance': 0x80000000}},
    # pAbility->type == 2 (spell): the AREA-ratio arm 0x74a4e8..0x74a521.
    'ability-spell': {'seed': 5, 'set': {'GetAbility#0.ret.0x0': 2}},
    # Both attacker resolutions return 0 -> the final enemy id is 0 and the
    # whole no-enemy follow path 0x74a65f..0x74a6ed runs: CountSquares
    # distance vs min(nProtectRange, 6), MoveToObject past it.  specificID
    # 5000 makes nProtectRange 312 > 6 (min arm 0x74a6de); 80 makes it 5
    # (min arm 0x74a6e5).
    'no-enemy-walk': {'seed': 20, 'set': {'sub_40CB20#0.ret': 0, 'sub_40CB20#1.ret': 0,
                                          'CountSquares#0.ret': 10,
                                          'this.m_curAction.m_specificID': 5000}},
    'no-enemy-norange': {'seed': 20, 'set': {'sub_40CB20#0.ret': 0, 'sub_40CB20#1.ret': 0,
                                             'CountSquares#0.ret': 10,
                                             'this.m_curAction.m_specificID': 80}},
    # attackFrame == -2 inside the near radius: the -2 -> -1 reset at
    # 0x74a643.  Ability range pinned 50 so distance 2 is inside near
    # whatever the personal-space stubs return.
    'attack-frame-reset': {'seed': 21, 'set': {'this.m_attackFrame': -2, 'CountSquares#0.ret': 2,
                                               'this.m_curAction.m_specificID': 5000,
                                               'GetAbility#0.ret.0xe': 50}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
