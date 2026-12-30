"""0x5C2630 CInfGame::FeedBack, in a made-up world (tools/emu/world.py).

30 sets: 15 found by the search in that module, 15 added by the read of
the exe to reach the four unvisited case ids (4 ITEMLOST, 6
TIMEPASSEDJOURNEY both threshold arms, 8 INVENTORYFULL_ITEMDROPPED, 9
JOURNAL_UPDATE), the value<0/==0/>0 arms of GOLD, EXPERIENCE and
REPUTATION (the jump table maps id 5 to 0x5c2bae - the table is not in
enum order), the "." concat arms (need a3==0 AND m_bShowQuestXP==0) and
the SetFireForget arm (m_nLooping==0); structs=True plants the fetched
STR_RES (szText pinned non-empty where a concat arm needs it, since the
drawn text is empty 1 time in 6); together they reach all 140 basic
blocks of the original.
"""
import world

CASE = world.case(0x5C2630, 2486, 'CInfGame', 'CInfGame::FeedBack', self='chitin.m_pObjectGame', clean=True, structs=True)

SETS = {
    'draw-0': {'seed': 55, 'set': {'arg2': 0, 'arg0': 2}},
    'draw-1': {'seed': 54},
    'draw-2': {'seed': 3, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65534, 'arg0': 7}},
    'draw-3': {'seed': 21},
    'draw-4': {'seed': 55},
    'draw-5': {'seed': 6, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-6': {'seed': 21, 'set': {'arg0': 3}},
    'draw-7': {'seed': 26, 'set': {'arg2': 1, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65535}},
    'draw-8': {'seed': 1, 'set': {'arg2': 1, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65535}},
    'draw-9': {'seed': 3, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65534, 'arg0': 10}},
    'draw-10': {'seed': 5, 'set': {'arg0': 1, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65534}},
    'draw-11': {'seed': 8, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-12': {'seed': 0, 'set': {'arg0': 5, 'arg2': 0}},
    'draw-13': {'seed': 32},
    'draw-14': {'seed': 35},
    # Added by the read of the exe: the four case ids no draw set visits,
    # the threshold arms of TIMEPASSEDJOURNEY, the value<=0 and value==0
    # arms of GOLD/EXPERIENCE.
    'draw-15': {'seed': 12, 'set': {'arg0': 4, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-16': {'seed': 13, 'set': {'arg0': 8, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-17': {'seed': 14, 'set': {'arg0': 9, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-18': {'seed': 15, 'set': {'arg0': 6, 'arg1': 5000, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-19': {'seed': 16, 'set': {'arg0': 6, 'arg1': 100, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-20': {'seed': 17, 'set': {'arg0': 1, 'arg1': -5, 'arg2': 1, 'Fetch#0.out1.szText': b'lost ', 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-21': {'seed': 18, 'set': {'arg0': 2, 'arg1': -5, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-22': {'seed': 19, 'set': {'arg0': 1, 'arg1': 0, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    # Added by the read of the exe: the SetFireForget arm (m_nLooping==0)
    # and the value>0 Fetch arm with a non-empty szText (the ": " and "."
    # concat arms need it; drawn szText is TEXTS[0]=b'' 1 in 6).
    'draw-23': {'seed': 20, 'set': {'arg0': 1, 'arg1': -7, 'arg2': 1, 'Fetch#0.out1.szText': b'lost ', 'Fetch#0.out1.cSound.m_nLooping': 0, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-24': {'seed': 21, 'set': {'arg0': 1, 'arg1': 9, 'arg2': 0, 'Fetch#0.out1.szText': b'gained', 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    # Added by the jump-table read: the "." concat arms need a3==0 AND
    # m_bShowQuestXP==0 (0x4492, CGameOptions+0xA8), and the REPUTATION
    # (id 5) value dispatch - the table maps id 5 to 0x5c2bae, not id 6.
    'draw-25': {'seed': 22, 'set': {'arg0': 1, 'arg1': -9, 'arg2': 0, 'Fetch#0.out1.szText': b'lost ', 'chitin.m_pObjectGame.m_cOptions.m_bShowQuestXP': 0, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-26': {'seed': 23, 'set': {'arg0': 2, 'arg1': -9, 'arg2': 0, 'Fetch#0.out1.szText': b'lost ', 'chitin.m_pObjectGame.m_cOptions.m_bShowQuestXP': 0, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-27': {'seed': 24, 'set': {'arg0': 5, 'arg1': 300, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-28': {'seed': 25, 'set': {'arg0': 5, 'arg1': 0, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-29': {'seed': 26, 'set': {'arg0': 5, 'arg1': -50, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
