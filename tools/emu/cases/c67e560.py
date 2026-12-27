"""0x67E560 CScreenStore::CheckSpellUsable, in a made-up world (tools/emu/world.py).

19 sets. The nine draw-* sets draw each temple-service line; getshare-*
sets drive the GetShare retry loop (SHARED retry, failure, no game);
raise-dead-elf, resurrection and default-arm cover SPPR504/SPPR712 and
the SPPR101/103 arm.

The three dispel-* sets plant CGameEffect nodes on the timed and equip
effect lists and walk both lists (0x67E63A..0x67E687). They exposed a
src bug, fixed in e84f7c365: the exe tests bit0 of the dword at
effect+0x58 (0x67E65B/0x67E677: test byte [reg+0x58],1) — m_flags,
because CGameEffect carries a vptr at +0x00 (exe ctor 0x452C80 starts
the inlined CGameEffectBase zero-init at [ebp+0x4]) — while our walks
read m_effectAmount2 (object+0x5C).

No set reaches the dead assertion tail at 0x67E573 (UtilAssert 0x780C00
is noreturn; the add esp,0x10 block behind it is unreachable). No set
reaches the SPPR307 GetFlagsFile arm head 0x67E6E0 or 0x67E7FA.
"""
import world

CASE = world.case(0x67E560, 721, 'CScreenStore', 'CScreenStore::CheckSpellUsable')

SETS = {
    'draw-0': {'seed': 11, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 0,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 128,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 16,
        'arg1': b'XX',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-1': {'seed': 4, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 8,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 2,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR307',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-2': {'seed': 7, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 16384,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR314',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-3': {'seed': 132, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.ret': 0,
        'arg0': 1,
        'GetShare#0.out2.m_derivedStats.m_generalState': 16384,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR212',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-4': {'seed': 8, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 32,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR404',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-5': {'seed': 12, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 192,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 16,
        'arg1': b'SPPR308',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-6': {'seed': 0, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 32,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR504',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-7': {'seed': 1, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 32,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 16,
        'arg1': b'SPPR214',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-8': {'seed': 6, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 8,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 2,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR307',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'draw-9': {'seed': 16, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 0,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 16,
        'arg1': b'SPPR307',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'object-game-null': {'seed': 0, 'set': {
        'chitin.m_pObjectGame': 0,
    }},
    'getshare-fail': {'seed': 2, 'set': {
        'GetShare#0.ret': 1,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR307',
    }},
    'getshare-shared-retry': {'seed': 2, 'set': {
        'GetShare#0.rets': [4, 0],
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 32,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR307',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'dispel-break-first': {'seed': 3, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 32,
        'GetShare#0.out2.0x552a': '&tn0:node:CGameEffect*:0:0',
        'tn0.data.m_flags': 1,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR303',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'dispel-break-second': {'seed': 5, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 32,
        'GetShare#0.out2.0x552a': '&tn0:node:CGameEffect*:1:0',
        'tn0.data.m_flags': 0,
        'tn1.data.m_flags': 1,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR303',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'dispel-equip-loop': {'seed': 5, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 32,
        'GetShare#0.out2.0x552a': '&tn0:node:CGameEffect*:0:0',
        'tn0.data.m_flags': 0,
        'GetShare#0.out2.0x54fe': '&en0:node:CGameEffect*:0:0',
        'en0.data.m_flags': 1,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR303',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'raise-dead-elf': {'seed': 13, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 128,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 2,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR504',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'resurrection': {'seed': 17, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 128,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'SPPR712',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
    'default-arm': {'seed': 18, 'set': {
        'GetShare#0.ret': 0,
        'arg0': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'GetShare#0.out2.m_derivedStats.m_generalState': 32,
        'GetShare#0.out2.0x552a': 0,
        'GetShare#0.out2.0x54fe': 0,
        'GetShare#0.out2.m_liveTypeAI.m_nRace': 1,
        'GetFlagsFile#0.ret': 0,
        'arg1': b'ZZZZZZ',
    }, 'fix': {'GetShare#0.out2.0x552a': 'void*', 'GetShare#0.out2.0x54fe': 'void*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
