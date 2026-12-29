"""0x4AA6D0 CGameEffectDamage::sub_4AA6D0, in a made-up world (tools/emu/world.py).

20 sets: the 8 found by the search in that module (they stop at the
level/amount gate or at the first GetShare, whose ret drew FAIL) plus 12
hand-written sets that pin GetShare/GetObjectType/GetName/GetAt/Fetch so the
share, the EFFTEXT lookup and the whole display region run: the no-damage
line with named/unnamed/absent source (plus the empty-fetched-text skip and
the m_nLooping == 0 SetFireForget arm), the self and not-self damage lines
(26222/25040/25039 by nResisted, 26223 with the DAMAGER token), the
non-sprite and share-fail arms, the "%s (%d)" plain line, and the EFFTEXT -1
exit.

Domain note: arg0.m_baseStats.m_colors[2] indexes the 115-entry
CVidPalette::RANGE_COLORS table raw on both sides (exe 4aaea0 mov cl,
[ebp+0x5ca] / 4aaea6 mov edx,[ecx*4+0x85e8d8], no bounds check; ours
src/CGameEffect.cpp:4998, also unchecked) -- sets are kept to real palette
indexes 0..114; a corrupted index reads past the table in BOTH binaries and
the garbage differs between them (exe .data 0xaaaaaaaa/0x55555555 vs ours
.rdata), the only DIFFs the search found (7 generated sets), not a behavior
bug.  The 14 blocks the counter misses are mid-TB fallthrough entries in
regions the A1/A2/B1-B6 traces prove executed (strcmp-empty arm, the
sName=source chain, the self-arm strText select, the DAMAGER-token region) --
the known counter-fires-at-TB-starts limitation.
"""
import world

CASE = world.case(0x4AA6D0, 2500, 'CGameEffectDamage', 'CGameEffectDamage::sub_4AA6D0', clean=True,
                  structs=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_effectAmount': 5,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 1,
        'this.m_sourceID': 7,
    }},
    'draw-1': {'seed': 19, 'set': {
        'this.m_effectAmount': 5,
        'arg1': 0,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 11,
        'this.m_sourceID': -1,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.m_effectAmount': 0,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 1,
        'this.m_sourceID': 7,
    }},
    'draw-3': {'seed': 11, 'set': {
        'this.m_effectAmount': 9,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 3,
        'this.m_sourceID': 1,
    }},
    'draw-4': {'seed': 14, 'set': {
        'this.m_effectAmount': 5,
        'arg1': 0,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 4,
        'this.m_sourceID': 7,
    }},
    'draw-5': {'seed': 3, 'set': {
        'this.m_effectAmount': 9,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 0,
        'arg0.m_baseStats.m_colors[2]': 11,
        'this.m_sourceID': 7,
    }},
    'draw-6': {'seed': 9, 'set': {
        'this.m_effectAmount': 9,
        'arg1': 0,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7,
    }},
    'draw-7': {'seed': 18, 'set': {
        'this.m_effectAmount': 5,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 5,
        'this.m_sourceID': 1,
    }},
    # -- the share accepted, the source a sprite: no-damage line ---------
    # Source unnamed: strcmp("", "") hits, release and return (0x4AA8B1).
    'A1-nodamage-unnamed': {'seed': 2, 'set': {
        'this.m_effectAmount': 0,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7001,
        'GetShare#0.ret': 0,
        'GetShare#0.out2': '&src0:CGameSprite',
        'CGameSprite->GetObjectType#0.ret': 49,
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'GetName#2.ret': b'',
    }},
    # Source named: sName = source name (0x4AA8DE..0x4AA919), then the whole
    # display: sound message (pRes drawn 0x2, m_nLooping 0x300 -> no
    # SetFireForget), text, DisplayText.
    'A2-nodamage-named': {'seed': 0, 'set': {
        'this.m_effectAmount': 0,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7001,
        'GetShare#0.ret': 0,
        'GetShare#0.out2': '&src0:CGameSprite',
        'CGameSprite->GetObjectType#0.ret': 49,
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'GetName#2.ret': b'Goblin',
        'GetName#3.ret': b'Goblin',
        'Fetch#0.out1.szText': b'<DAMAGEE> fails to damage <TYPE>',
    }},
    # Same but the fetched text is empty: no text build, no DisplayText
    # (0x4AAF87/0x4AAF9B skip).
    'A3-nodamage-emptytext': {'seed': 0, 'set': {
        'this.m_effectAmount': 0,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7001,
        'GetShare#0.ret': 0,
        'GetShare#0.out2': '&src0:CGameSprite',
        'CGameSprite->GetObjectType#0.ret': 49,
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'GetName#2.ret': b'Goblin',
        'GetName#3.ret': b'Goblin',
        'Fetch#0.out1.szText': b'',
    }},
    # m_nLooping pinned 0: the SetFireForget arm of the sound path (A2/A3
    # draw 0x300 and skip it).
    'A4-nodamage-loop0': {'seed': 0, 'set': {
        'this.m_effectAmount': 0,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7001,
        'GetShare#0.ret': 0,
        'GetShare#0.out2': '&src0:CGameSprite',
        'CGameSprite->GetObjectType#0.ret': 49,
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'GetName#2.ret': b'Goblin',
        'GetName#3.ret': b'Goblin',
        'Fetch#0.out1.szText': b'<DAMAGEE> fails to damage <TYPE>',
        'Fetch#0.out1.cSound.m_nLooping': 0,
    }},
    # -- amount > 0, the EFFTEXT line ------------------------------------
    # EFFTEXT -1: plain exit before any line (0x4AA9DF).
    'B0-efftext-minus1': {'seed': 11, 'set': {
        'this.m_effectAmount': 5,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7002,
        'arg0.m_id': 7003,
        'this.m_effectID': 12,
        'GetAt#0.ret': b'-1',
    }},
    # Self-inflicted, resisted > 0: 25040, tokens, named text.
    'B1-self-resisted': {'seed': 3, 'set': {
        'this.m_effectAmount': 5,
        'arg1': 2,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7002,
        'arg0.m_id': 7002,
        'this.m_effectID': 12,
        'GetAt#0.ret': b'25040',
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'Fetch#0.out1.szText': b'<NAME> took <AMOUNT> damage',
    }},
    # Self, nResisted < 0: 26222.
    'B2-self-neg': {'seed': 4, 'set': {
        'this.m_effectAmount': 5,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7002,
        'arg0.m_id': 7002,
        'this.m_effectID': 12,
        'GetAt#0.ret': b'25040',
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'Fetch#0.out1.szText': b'<NAME> took <AMOUNT> damage',
    }},
    # Self, nResisted == 0: 25039, and empty fetched text: no DisplayText.
    'B3-self-zero-emptytext': {'seed': 6, 'set': {
        'this.m_effectAmount': 5,
        'arg1': 0,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7002,
        'arg0.m_id': 7002,
        'this.m_effectID': 12,
        'GetAt#0.ret': b'25039',
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'Fetch#0.out1.szText': b'',
    }},
    # Not self, named damager: 26223 (nResisted < 0), RESISTED drawn as 3,
    # DAMAGER token, bTokens text, sound message.
    'B4-other-named': {'seed': 5, 'set': {
        'this.m_effectAmount': 9,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7003,
        'arg0.m_id': 7004,
        'this.m_effectID': 12,
        'GetAt#0.ret': b'25017',
        'GetShare#0.ret': 0,
        'GetShare#0.out2': '&src0:CGameSprite',
        'CGameSprite->GetObjectType#0.ret': 49,
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'GetName#2.ret': b'Goblin',
        'GetName#3.ret': b'Goblin',
        'Fetch#0.out1.szText': b'<DAMAGER> hit <NAME>',
    }},
    # Not self, unnamed damager: bTokens = FALSE, strText = EFFTEXT strref,
    # plain "%s (%d)" text with GetName#4 for sName.
    'B5-other-unnamed': {'seed': 8, 'set': {
        'this.m_effectAmount': 9,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7003,
        'arg0.m_id': 7004,
        'this.m_effectID': 12,
        'GetAt#0.ret': b'25017',
        'GetShare#0.ret': 0,
        'GetShare#0.out2': '&src0:CGameSprite',
        'CGameSprite->GetObjectType#0.ret': 49,
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'GetName#2.ret': b'',
        'GetName#3.ret': b'',
        'Fetch#0.out1.szText': b'<DAMAGER> hit <NAME>',
    }},
    # Not self, source not a sprite: bTokens = FALSE without any name call.
    'B6-other-nonsprite': {'seed': 9, 'set': {
        'this.m_effectAmount': 9,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7003,
        'arg0.m_id': 7004,
        'this.m_effectID': 12,
        'GetAt#0.ret': b'25017',
        'GetShare#0.ret': 0,
        'GetShare#0.out2': '&src0:CGameSprite',
        'CGameSprite->GetObjectType#0.ret': 50,
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'Fetch#0.out1.szText': b'<DAMAGER> hit <NAME>',
    }},
    # Not self, share refused: bTokens = FALSE, strText = EFFTEXT strref.
    'B7-share-fail': {'seed': 10, 'set': {
        'this.m_effectAmount': 9,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7003,
        'arg0.m_id': 7004,
        'this.m_effectID': 12,
        'GetAt#0.ret': b'25017',
        'GetShare#0.ret': 1,
        'GetName#0.ret': b'Player1',
        'GetName#1.ret': b'Player1',
        'Fetch#0.out1.szText': b'<DAMAGER> hit <NAME>',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
