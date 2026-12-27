"""0x4C99E0 CGameSpawning::DoAIUpdate, in a made-up world (tools/emu/world.py).

7 sets: the 4 found by the search in that module, plus 3 steered by
hand into the night gate (jump at 4c9b4e, fail at 4c9b72) and the
near-character path (distance check 4c9bf8..4c9c52, rate bump 4c9c9e,
Spawn 4c9cc3); together they reach 36 of the 38 basic blocks of the
original. The two left are structural: 4c9bb3 (inlined GetCharacterId
out-of-range fallback, dead behind the two loop guards) and 4c9bc5
(entered only by mid-TB fall-through, so no UC_HOOK_BLOCK fires).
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
    'night-fail': {'seed': 983, 'set': {
        'arg0': 1,
        'this.m_AISpeed': 0,
        'this.field_136': 0,
        'this.m_spawningObject.m_timeOfDayVisible': 16777215,
        'this.m_spawningObject.m_activated': 1,
        'this.m_id': 0,
        'this.m_spawningObject.m_probDay': 100,
        'this.m_spawningObject.m_probNight': 0,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'this.m_spawningObject.m_spawningRate': 5000,
        'chitin.m_pObjectGame.m_worldTime.m_gameTime': 2175000,  # %75000==0 (period), %108000==15000 < DAWN -> night via jae 4c9b4e; rand()%100 >= 0 -> 4c9b72
    }},
    'near-lowrate': {'seed': 983, 'set': {
        'arg0': 1,
        'this.m_AISpeed': 0,
        'this.field_136': 0,
        'this.m_spawningObject.m_timeOfDayVisible': 16777215,
        'this.m_spawningObject.m_activated': 1,
        'this.m_id': 0,
        'this.m_spawningObject.m_probDay': 100,
        'this.m_spawningObject.m_probNight': 100,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'this.m_spawningObject.m_spawningRate': 4000,  # < 0x1111 -> rate bump 4c9c9e
        'chitin.m_pObjectGame.m_worldTime.m_gameTime': 1500000,  # %60000==0, day
        'this.m_pos.0': 100,
        'this.m_pos.4': 100,
        'CGameObjectArray::GetShare#0.ret': 0,
        'CGameSprite->GetPos#0.ret.0': 100,
        'CGameSprite->GetPos#0.ret.4': 100,
    }},
    'near-highrate': {'seed': 983, 'set': {
        'arg0': 1,
        'this.m_AISpeed': 0,
        'this.field_136': 0,
        'this.m_spawningObject.m_timeOfDayVisible': 16777215,
        'this.m_spawningObject.m_activated': 1,
        'this.m_id': 0,
        'this.m_spawningObject.m_probDay': 100,
        'this.m_spawningObject.m_probNight': 100,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'this.m_spawningObject.m_spawningRate': 5000,
        'chitin.m_pObjectGame.m_worldTime.m_gameTime': 3000000,  # %75000==0, %108000==84000, day
        'this.m_pos.0': 100,
        'this.m_pos.4': 100,
        'CGameObjectArray::GetShare#0.ret': 0,
        'CGameSprite->GetPos#0.ret.0': 100,
        'CGameSprite->GetPos#0.ret.4': 100,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
