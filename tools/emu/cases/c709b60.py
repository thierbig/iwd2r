"""0x709B60 CGameSprite::UpdateSpriteEffect, in a made-up world (tools/emu/world.py).

24 search sets (214/238 blocks) + 8 hand-built fx sets that drive the
particle region (regenerate memset, spawn loop, move loop with break /
both out-of-bounds arms / bSaved save, and the m_animation-NULL assert
arm) that the search could not reach: ours' ctor leaves
m_pSpriteEffectArray NULL, so every search set bailed at the array NULL
check.  The fx sets plant the array + position tables through the 'fx'
extra key handled in build() below.  The CalculateFxRect vcall (exe
70a3e4 call [eax+4] out of the inlined CGameAnimation wrapper, ours the
out-of-line wrapper CGameAnimation.cpp:22) is answered by world.py's
default no-op, which is byte-for-byte what the real target does: the
base CGameAnimationType::CalculateFxRect is a bare `ret 0xC` at exe
0x78E750 (dis.py; ours' body is `{}`, src/CGameAnimationType.cpp:148)
and leaves rFx/ptRef as the caller's deterministic stack garbage on both
sides.  0x78E750 is a shared bare-ret slot tagged by six classes
(CGameObject x2, CChitin, CProjectileBAM, here x2), so CASE['real']
cannot name it - labelled() keeps one sig per address and the vcall
fallback would KeyError; the equivalence above is the honest substitute.
The noanim set zeroes the animtype pointer (exe this+0x50F0, ours
this+m_animation.m_animation) so the m_animation != NULL assert fires
symmetrically: the exe inlined it at the call site (70a3b8 arm, push
0x817 = line 2071), ours runs the real out-of-line wrapper whose
UTIL_ASSERT carries the same __LINE__ 2071 (src/CGameAnimation.cpp:24).
NOTE: do NOT --emit this case - emit serializes only seed/set/fix and
would silently drop the 'fx' keys.
"""
import world

CASE = world.case(0x709B60, 3246, 'CGameSprite', 'CGameSprite::UpdateSpriteEffect', real=('CGameObject::GetPos', 'CGameObject::GetAIType', 'CVidCell::GetCurrentSequenceId'), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6), 'm_nCurrentSequence$': (0, 1, 2, 3)})

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 458752,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-1': {'seed': 2, 'set': {
        'this.m_spriteEffectSequenceLength': 1,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {}},
    'draw-2': {'seed': 5, 'set': {
        'this.m_derivedStats.m_visualEffects': 256,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-3': {'seed': 8, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 4128768,
        'IsSoundPlaying#0.ret': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-4': {'seed': 5, 'set': {
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectRandomIntensity': 2,
    }, 'fix': {}},
    'draw-5': {'seed': 10, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 65536,
        'IsSoundPlaying#0.ret': 0,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 1,
        'this.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-7': {'seed': 4, 'set': {
        'this.m_derivedStats.m_visualEffects': 0,
        'this.m_spriteEffectDuration': 1,
        'this.m_spriteEffectRandomIntensity': 0,
    }, 'fix': {}},
    'draw-8': {'seed': 3, 'set': {'this.m_spriteEffectDuration': 0}, 'fix': {}},
    'draw-9': {'seed': 8, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'IsSoundPlaying#0.ret': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-10': {'seed': 4, 'set': {
        'this.m_derivedStats.m_visualEffects': 67108864,
        'IsEndOfSequence#0.ret': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-11': {'seed': 9, 'set': {
        'this.m_derivedStats.m_visualEffects': 268435456,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-12': {'seed': 2, 'set': {
        'this.m_derivedStats.m_visualEffects': 0,
        'IsEndOfSequence#0.ret': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 5, 'set': {
        'this.m_derivedStats.m_visualEffects': 256,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-14': {'seed': 8, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 4128768,
        'IsSoundPlaying#0.ret': 0,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-15': {'seed': 2, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 458752,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-16': {'seed': 10, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 65536,
        'IsSoundPlaying#0.ret': 0,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-17': {'seed': 1, 'set': {'this.m_pSpriteEffectArray': 0}, 'fix': {}},
    'draw-18': {'seed': 3, 'set': {
        'this.m_derivedStats.m_visualEffects': 2,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-19': {'seed': 5, 'set': {
        'this.m_derivedStats.m_visualEffects': 67108864,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-20': {'seed': 10, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 8323072,
        'IsSoundPlaying#0.ret': 0,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-21': {'seed': 5, 'set': {
        'this.m_derivedStats.m_visualEffects': 256,
        'IsEndOfSequence#0.ret': 1,
        'GetNumberSequences#0.ret': 0,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-22': {'seed': 1, 'set': {
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-23': {'seed': 2, 'set': {
        'this.m_spriteEffectSequenceLength': 1,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # fx sets: the particle region (exe 70a3a3..70a7fd).  m_gameTime
    # fixture default 0, so remainder = (0>>1) % length = 0 and the
    # regenerate arm fires only at bIndex 0.  CalculateFxRect is stubbed
    # to write rFx = {0,0,66,60} / ptRef = {2,3}: with pos fill (0,0)
    # every particle is out-low on both axes (x < 66/3-2 = 20, y < 60 -
    # 60*4/5 - 3 - 1 = 8... 9), with (30,30) in range on both, with
    # (50,60) out-high on both (x > 2*66/3-2 = 42, y > 60-3 = 57... 58).
    'fx-batch3': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 20,
        'this.m_spriteEffectSequenceLength': 3,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 1,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}, 'fx': {}},
    'fx-repd': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 1,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectBaseIntensity': 4,
        'this.m_spriteEffectRandomIntensity': 0,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}, 'fx': {}},
    'fx-break': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 20,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}, 'fx': {'arr_words': {3: 0xFFFF}}},
    'fx-break-mid': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 20,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}, 'fx': {'arr_words': {4: 0xFFFF}}},
    'fx-spawn-skip': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 20,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectBaseIntensity': 0,
        'this.m_spriteEffectRandomIntensity': 1,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}, 'fx': {}},
    'fx-inrange': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 20,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}, 'fx': {'pos': (30, 30)}},
    'fx-outhigh': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 20,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}, 'fx': {'pos': (50, 60)}},
    'fx-assert': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 20,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 1,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}, 'fx': {'noanim': 1}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    fx = inp.get('fx')
    if fx:
        import struct

        # Particle array (WORD[32], 0xFFFF = dead slot marker for the
        # break arm) and position table (POINT[32] read/written by the
        # move arm); preseed order arr,pos is identical on both builds so
        # the bump allocator hands out the same addresses.  The buffers
        # live in the BLK heap, mapped at machine init - but the this
        # slot lives in the OBJ arena and is only demand-mapped by
        # world.make() at the CPU's first touch, so the two member
        # pointers (and the zeroed animtype pointer of the noanim set)
        # must NOT be mem_written here (UC_ERR_WRITE_UNMAPPED at build
        # time); they are planted as 'set' pins keyed by exe member path
        # ('this.m_pSpriteEffectArray', 'this.m_animation.m_animation'),
        # which world.make() folds into the object image at first touch
        # on both sides (value() returns int pins verbatim for pointer
        # members, preempting the sh.place object it would otherwise
        # create).  Every fx set carries an explicit 'set' dict, so
        # inp['set'] is the same dict Shared.set captured at construction.
        words = fx.get('arr_words', {})
        arr = m.preseed_heap(64, b''.join(struct.pack('<H', words.get(i, 0))
                                          for i in range(32)), 0)
        px, py = fx.get('pos', (0, 0))
        pos = m.preseed_heap(256, b''.join(struct.pack('<ii', px, py)
                                           for _ in range(32)), 0)
        st = inp['set']
        st['this.m_pSpriteEffectArray'] = arr
        st['this.m_pSpriteEffectArrayPosition'] = pos
        if fx.get('noanim'):
            # Zero the animtype pointer so the m_animation != NULL assert
            # fires symmetrically: the exe inlined it at the call site
            # (70a3b8 arm, push 0x817 = line 2071), ours runs the real
            # out-of-line wrapper whose UTIL_ASSERT carries the same
            # __LINE__ 2071 (src/CGameAnimation.cpp:24-25).
            st['this.m_animation.m_animation'] = 0
    return m
