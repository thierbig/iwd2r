"""0x77DF40 CUIControlButton77DCC0::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

10 sets: 7 found by the search in that module, plus three hand sets
pinning hit points against max hit points to drive the health-percentage
ladder arms the random draws never produce: 100 * hp / maxHP == 100
(0x77E075, SequenceSet(0)), in [50,75) (0x77E089, SequenceSet(2)) and
in [25,50) (0x77E093, SequenceSet(3)).
"""
import world

CASE = world.case(0x77DF40, 426, 'CUIControlButton77DCC0', 'CUIControlButton77DCC0::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 99}},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 0, 'set': {'GetShare#0.out2.m_baseStats.m_hitPoints': 4}},
    'draw-5': {'seed': 5},
    'draw-6': {'seed': 7},
    # health-percentage ladder arms (m_nHitPointBarSequence == 0, spellStates
    # bit 35 clear): 100 * hp / maxHP lands in each bucket.
    'hp-full': {'seed': 0, 'set': {'GetShare#0.out2.m_baseStats.m_hitPoints': 10, 'GetShare#0.out2.m_derivedStats.m_nMaxHitPoints': 10, 'GetShare#1.out2.m_baseStats.m_hitPoints': 10, 'GetShare#1.out2.m_derivedStats.m_nMaxHitPoints': 10, 'GetShare#2.out2.m_baseStats.m_hitPoints': 10, 'GetShare#2.out2.m_derivedStats.m_nMaxHitPoints': 10}},
    'hp-60-of-100': {'seed': 0, 'set': {'GetShare#0.out2.m_baseStats.m_hitPoints': 60, 'GetShare#0.out2.m_derivedStats.m_nMaxHitPoints': 100, 'GetShare#1.out2.m_baseStats.m_hitPoints': 60, 'GetShare#1.out2.m_derivedStats.m_nMaxHitPoints': 100, 'GetShare#2.out2.m_baseStats.m_hitPoints': 60, 'GetShare#2.out2.m_derivedStats.m_nMaxHitPoints': 100}},
    'hp-30-of-100': {'seed': 0, 'set': {'GetShare#0.out2.m_baseStats.m_hitPoints': 30, 'GetShare#0.out2.m_derivedStats.m_nMaxHitPoints': 100, 'GetShare#1.out2.m_baseStats.m_hitPoints': 30, 'GetShare#1.out2.m_derivedStats.m_nMaxHitPoints': 100, 'GetShare#2.out2.m_baseStats.m_hitPoints': 30, 'GetShare#2.out2.m_derivedStats.m_nMaxHitPoints': 100}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
