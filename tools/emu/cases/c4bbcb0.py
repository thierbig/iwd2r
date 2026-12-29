"""0x4BBCB0 CGameEffectVisualSpellHit::ApplyEffect, in a made-up world (tools/emu/world.py).

27 sets, found by the search in that module (+4 deciding sets for the
UtilAssert lanes, the outer-ja default's inner default, and the 0x23/0x25
arms).

draw-24 (first tried as flags=0x30) first ran DIFF: the
exe calls CProjectile::DetermineHeight twice on the same unchanged sprite
(once as the CMessageFireProjectile ctor arg at 0x4bc1c2, once as Fire's
height arg at 0x4bc24c), ours calls it once (the message is the documented
NOTE deviation, src/CGameEffect.cpp ~14398 -- deliberate, keep). The stub
draws per CALL ORDINAL (`DetermineHeight#0.ret` vs `#1.ret`, world.py
next()/answer()), so exe's second call drew 0x0 while ours' only call drew
0xffffffff -> the compared Fire-height arg differed for a reason that is
not in either binary. The real function is a lookup on the sprite, i.e.
pure; pure=('CProjectile::DetermineHeight',) makes the tag
receiver+args-based so both calls to it draw the SAME value and the height
arg compares equal again.

flags=48=0x30 had landed in the outer-switch default (exe 0x4bbd07
`cmp eax,0x7 / ja` then 0x4bc12f `cmp ecx,0x1e / ja 0x4bc24b`; ours: outer
switch default -> inner switch default -> `switch (m_dwFlags & 3)`) with
0x30 % 4 == 0, i.e. the one family of values this case can never compare:
the exe builds its labels there (CString::Format 0x7fd114 with
'0'+(flags>>2), 0x4bc28a) AND still sends CMessageFireProjectile (ctor
0x500470 called at 0x4bc3b1) + AddMessage (0x4f7500 at 0x4bc3ce) before
Fire, while ours' outer default leaves nProjectile = -1 and sends no
message (the NOTE deviation at src/CGameEffect.cpp ~14398 -- deliberate,
keep: the exe keeps the projectile type in its sprite argument, an
address-dependent value, inert in single player). That DIFF is the
documented deviation itself, not a bug, so no set drives a default value
with flags % 4 != 3; `mute=` cannot express it either -- it stubs the orig
side only (world.py callees()), and in the 21 ordinary sets BOTH sides
send and compare the identical message, so muting broke all of them. The
compared message stream (MsgCtor + AddMessage + Fire + changed + returns)
stays compared and EQUAL in every other arm. draw-24 instead drives the
default arm's own inner default: flags=43=0x2b (>= 0x28, % 4 == 3) hits
UtilAssert(19999) at exe 0x4bc326 and ours' inner-default UTIL_ASSERT --
both sides terminate 'assert' with no calls yet, the same EQUAL shape as
draw-23 but reached through the outer `ja` default instead of a
jump-table case.

BLOCKED-LAYOUT (player-inert, not fixed): sizeof(CProjectile84E9C0) exe
0x32C vs ours 0x330 -- everything after the CVidBitmap m_palette base at
0x26c sits 2 higher in ours: exe m_dwFlags 0x326 (ctor 0x535f20, store at
0x536256 `mov [esi+0x326],edx`, unaligned => exe pack(2)), m_nTransValue
0x32b (0x53624f); ours m_dwFlags 0x328 (ctor 0x70e750, store at 0x70e9f1
`mov %ecx,0x328(%ebx)`), m_nTransValue 0x32d (0x70e9e8), m_bPalette 0x32c
(0x70e8c4). Ours' compiled CVidBitmap region is 0xBC vs the exe's 0xBA
while CVidBitmap.h's own trailing members (pack(2), m_nBitCount 0xb0 /
CString 0xb2 / m_bDoubleSize 0xb6) end at 0xba => the +2 lives in ours'
compiled CVidImage or CResHelper<CResBitmap,1> base, not here. Every
offset stays self-consistent inside each binary (all ours' code uses
0x328; the emu compares field-by-field, never raw dumps), projectiles are
transient heap objects with no cross-binary overlay => no player-visible
difference. Struct layouts are off-limits per task rules.
"""
import world

CASE = world.case(0x4BBCB0, 1961, 'CGameEffectVisualSpellHit', 'CGameEffectVisualSpellHit::ApplyEffect', real=('CGameObject::GetPos',), clean=True, pure=('CProjectile::DetermineHeight',))

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_dwFlags': 17}},
    'draw-1': {'seed': 22, 'set': {'this.m_dwFlags': 38}},
    'draw-2': {'seed': 9, 'set': {'this.m_dwFlags': 36}},
    'draw-3': {'seed': 3, 'set': {'this.m_dwFlags': 32}},
    'draw-4': {'seed': 0, 'set': {'this.m_dwFlags': 28}},
    'draw-5': {'seed': 5, 'set': {'this.m_dwFlags': 22}},
    'draw-6': {'seed': 4, 'set': {'this.m_dwFlags': 0}},
    'draw-7': {'seed': 10, 'set': {'this.m_dwFlags': 39}},
    'draw-8': {'seed': 2, 'set': {'this.m_dwFlags': 12}},
    'draw-9': {'seed': 3, 'set': {'this.m_dwFlags': 4}},
    'draw-10': {'seed': 6, 'set': {'this.m_dwFlags': 14}},
    'draw-11': {'seed': 8, 'set': {'this.m_dwFlags': 2}},
    'draw-12': {'seed': 11, 'set': {'this.m_dwFlags': 29}},
    'draw-13': {'seed': 12, 'set': {'this.m_dwFlags': 26}},
    'draw-14': {'seed': 13, 'set': {'this.m_dwFlags': 16}},
    'draw-15': {'seed': 14, 'set': {'this.m_dwFlags': 18}},
    'draw-16': {'seed': 20, 'set': {'this.m_dwFlags': 21}},
    'draw-17': {'seed': 23, 'set': {'this.m_dwFlags': 6}},
    'draw-18': {'seed': 4, 'set': {'this.m_dwFlags': 10}},
    'draw-19': {'seed': 5, 'set': {'this.m_dwFlags': 9}},
    'draw-20': {'seed': 5, 'set': {'this.m_dwFlags': 1}},
    'draw-21': {'seed': 7, 'set': {'this.m_dwFlags': 28}},
    'draw-22': {'seed': 15, 'set': {'this.m_dwFlags': 17}},
    # deciding sets: no earlier set drove flags % 4 == 3 (the &3 switch
    # default -> UtilAssert(19999) at 0x4bc326), the outer-switch `ja`
    # default (> 0x27) re-scoped to 0x2b because every non-assert default
    # value is the NOTE-deviation lane (exe sends the message, ours does
    # not -- see above), the 0x23 FlmStrk shaft arm, or the 0x25 SHAir7
    # arm.
    'draw-23': {'seed': 16, 'set': {'this.m_dwFlags': 15}},
    'draw-24': {'seed': 17, 'set': {'this.m_dwFlags': 43}},
    'draw-25': {'seed': 18, 'set': {'this.m_dwFlags': 35}},
    'draw-26': {'seed': 19, 'set': {'this.m_dwFlags': 37}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
