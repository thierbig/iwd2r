"""0x4C99E0 CGameSpawning::DoAIUpdate, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 29 of the 38
basic blocks of the original.
"""
import world

CASE = world.case(0x4C99E0, 768, 'CGameSpawning', 'CGameSpawning::DoAIUpdate', clean=True)

SETS = {
    'draw-0': {'seed': 983, 'set': {
        'this.m_AISpeed': 0,
        'this.m_spawningObject.m_spawningRate': 5000,
        'this.m_id': 0,
        'this.m_spawningObject.m_probDay': 100,
        'arg0': 1,
        'this.field_136': 0,
        'this.m_spawningObject.m_timeOfDayVisible': 16777215,
        'this.m_spawningObject.m_activated': 1,
        'chitin.m_pObjectGame.m_worldTime.m_gameTime': 1500000,
        'this.m_spawningObject.m_probNight': 100,
        'chitin.m_pObjectGame.m_nCharacters': 1,
    }},
    'draw-1': {'seed': 5, 'set': {
        'arg0': 1,
        'this.m_AISpeed': 0,
        'this.field_136': 1,
        'this.m_spawningObject.m_timeOfDayVisible': 16777215,
        'this.m_spawningObject.m_activated': 1,
        'this.m_spawningObject.m_spawningRate': 5000,
        'this.m_id': 0,
        'chitin.m_pObjectGame.m_worldTime.m_gameTime': 1500000,
        'this.m_spawningObject.m_probDay': 100,
        'this.m_spawningObject.m_probNight': 0,
        'chitin.m_pObjectGame.m_nCharacters': 1,
    }},
    'draw-2': {'seed': 1, 'set': {
        'arg0': 1,
        'this.m_AISpeed': 0,
        'this.field_136': 0,
        'this.m_spawningObject.m_timeOfDayVisible': 16777215,
        'this.m_spawningObject.m_activated': 1,
        'this.m_spawningObject.m_spawningRate': 5000,
        'this.m_id': 0,
        'chitin.m_pObjectGame.m_worldTime.m_gameTime': 5000,
        'this.m_spawningObject.m_probDay': 0,
        'this.m_spawningObject.m_probNight': 0,
        'chitin.m_pObjectGame.m_nCharacters': 1,
    }},
    'draw-3': {'seed': 6, 'set': {
        'arg0': 1,
        'this.m_AISpeed': 0,
        'this.field_136': 0,
        'this.m_spawningObject.m_timeOfDayVisible': 16777215,
        'this.m_spawningObject.m_activated': 1,
        'this.m_spawningObject.m_spawningRate': 5000,
        'this.m_id': 0,
        'chitin.m_pObjectGame.m_worldTime.m_gameTime': 900000,
        'this.m_spawningObject.m_probDay': 100,
        'this.m_spawningObject.m_probNight': 0,
        'chitin.m_pObjectGame.m_nCharacters': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
