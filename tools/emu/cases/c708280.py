"""0x708280 CGameSprite::StartSpriteEffect, in a made-up world (tools/emu/world.py).

23 sets: 20 found by the search plus draw-20 (case-3 COLDL with
intensityLevel 3 - the __LINE__ 10147 assert arm, drivable since the
intensity-validation fix), draw-21 (case-0 blood gate with
GetColorBlood() == 255 -> duration 0 early return) and draw-22 (case-1
with the vidcell resref already equal to "FireL" - the new==old
early-out that skips the inlined SetResRef). They reach 172 of the 192
basic blocks of the original; the 20 misses are assert bodies/dead
tails behind the noreturn UtilAssert, failed-new[] arms, the doubly-dead
second 2084 m_animation assert, the empty-new-resref arm of the inlined
SetResRef (unreachable: all case literals non-empty), and one TB-start
fallthrough artifact (7084bf, provably executed).
"""
import world

CASE = world.case(0x708280, 2741, 'CGameSprite', 'CGameSprite::StartSpriteEffect', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 17, 'set': {
        'arg0': 2,
        'arg1': 0,
        'arg3': 1,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-1': {'seed': 33, 'set': {
        'arg0': 4,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'GetSequenceLength#0.ret': 7,
        'this.m_spriteEffectBaseIntensity': 3,
    }, 'fix': {}},
    'draw-2': {'seed': 7, 'set': {
        'arg0': 3,
        'arg1': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {
        'arg0': 1,
        'arg1': 3,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-4': {'seed': 24, 'set': {
        'arg0': 0,
        'arg1': 6,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-5': {'seed': 31, 'set': {
        'arg0': 1,
        'arg1': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 12, 'set': {
        'arg0': 3,
        'arg1': 2,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-7': {'seed': 16, 'set': {
        'arg0': 0,
        'arg1': 4,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-8': {'seed': 12, 'set': {
        'arg1': 3,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-9': {'seed': 20, 'set': {
        'arg0': 0,
        'arg1': 5,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-10': {'seed': 24, 'set': {
        'arg0': 2,
        'arg1': 2,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-11': {'seed': 19, 'set': {
        'arg0': 2,
        'arg1': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-12': {'seed': 35, 'set': {
        'arg0': 4,
        'arg3': 1,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 0, 'set': {
        'arg0': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#0.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-14': {'seed': 32, 'set': {
        'arg1': 1,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-15': {'seed': 28, 'set': {
        'arg0': 2,
        'arg1': 3,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-16': {'seed': 20, 'set': {
        'arg0': 5,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-17': {'seed': 0, 'set': {
        'arg0': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 2,
        'this.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-18': {'seed': 12, 'set': {
        'arg0': 0,
        'arg1': 3,
        'arg2': 0,
        'arg3': 0,
        'GetColorBlood#0.ret': 47,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#0.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'GetSequenceLength#0.ret': 3,
        'GetNumberSequences#0.ret': 1,
        'this.m_spriteEffectBaseIntensity': 0,
        'this.m_spriteEffectRandomIntensity': 1,
        'this.m_spriteEffectVidCell.cResRef': b'',
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_spriteSplashVidCell.m_header.0x4': 'void*'}},
    'draw-19': {'seed': 16, 'set': {
        'arg0': 0,
        'arg1': 4,
        'arg2': 0,
        'arg3': 0,
        'GetColorBlood#0.ret': 47,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#0.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'GetSequenceLength#0.ret': 3,
        'GetNumberSequences#0.ret': 1,
        'this.m_spriteEffectBaseIntensity': 0,
        'this.m_spriteEffectRandomIntensity': 1,
        'this.m_spriteEffectVidCell.cResRef': b'',
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_spriteSplashVidCell.m_header.0x4': 'void*'}},
    # case 3 (COLDL) with intensityLevel 3: exe 708667-70869d accepts only
    # 0/1/2 (je x3 to the shared 7084dc base=0/rand=1 arm) and asserts
    # __LINE__ 10147 otherwise; ours now mirrors that with the switch +
    # UTIL_ASSERT(FALSE) (fix commit 39957e483) - both sides terminate in
    # their assert (EQUAL(assert)).
    'draw-20': {'seed': 7, 'set': {
        'arg0': 3,
        'arg1': 3,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    # case 0 blood gate: GetColorBlood() == 255 -> duration = 0 and the
    # early return before any BLOOD* resref work (exe 708317 mov byte
    # [esi+0x5100],0 + 70831d ret arm; ours if-chain else). Both sides
    # must skip SequenceSet/FrameSet and return with duration 0.
    'draw-21': {'seed': 16, 'set': {
        'arg0': 0,
        'arg1': 4,
        'arg2': 0,
        'arg3': 0,
        'GetColorBlood#0.ret': 255,
        'GetColorBlood#1.ret': 255,
        'CGameAnimationType->GetColorBlood#0.ret': 255,
        'CGameAnimationType->GetColorBlood#1.ret': 255,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_spriteSplashVidCell.m_header.0x4': 'void*'}},
    # case 1 with the vidcell resref ALREADY equal to the new literal
    # ("FireL"): exe 7086f4 CResRef compare 0x40f940 returns equal ->
    # 7086f9 jne 7087b8 skips the whole inlined CResHelper::SetResRef body
    # (no CancelRequest, no request, no operator=) and jumps straight to
    # SequenceSet; ours skips its out-of-line CResHelper SetResRef the
    # same way. The complementary missed arm (empty NEW resref ->
    # 70873e assign-without-request) is unreachable from here: all five
    # case literals are non-empty.
    'draw-22': {'seed': 7, 'set': {
        'arg0': 1,
        'arg1': 3,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_spriteEffectVidCell.cResRef': b'FIREL',
    }, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
