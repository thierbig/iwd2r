"""0x73C7E0 CGameSprite::sub_73C7E0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 21
basic blocks of the original.
"""
import world

CASE = world.case(0x73C7E0, 221, 'CGameSprite', 'CGameSprite::sub_73C7E0', clean=True)

SETS = {
    'draw-0': {'seed': 94, 'set': {'this.m_typeAI.m_nSubRace': 2}},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
}

# The gray-dwarf/elf-drow sunlight arms: the exe inlines IsDay/IsDawn as
# range checks on m_gameTime % 108000 (dawn [27000,31500), day [31500,94500)),
# so the time-of-day value opens those blocks; the stub rets are pinned to
# agree with the planted time. areaType bits 0|1 (underground+wilderness)
# gate both arms (exe 0x73c805/0x73c80b).
SETS['gray-dwarf-day'] = {'seed': 94, 'set': {
    'this.m_typeAI.m_nRace': 4, 'this.m_typeAI.m_nSubRace': 2,
    'this.m_pArea.m_header.m_areaType': 3,
    'chitin.m_pObjectGame.m_worldTime.m_gameTime': 40000,
    'IsDay#0.ret': 1,
}}
SETS['gray-dwarf-dawn'] = {'seed': 94, 'set': {
    'this.m_typeAI.m_nRace': 4, 'this.m_typeAI.m_nSubRace': 2,
    'this.m_pArea.m_header.m_areaType': 3,
    'chitin.m_pObjectGame.m_worldTime.m_gameTime': 28000,
    'IsDay#0.ret': 0, 'IsDawn#0.ret': 1,
}}
SETS['drow-elf-day'] = {'seed': 94, 'set': {
    'this.m_typeAI.m_nRace': 2, 'this.m_typeAI.m_nSubRace': 1,
    'this.m_pArea.m_header.m_areaType': 3,
    'chitin.m_pObjectGame.m_worldTime.m_gameTime': 40000,
    'IsDay#0.ret': 1,
}}
SETS['drow-elf-dawn'] = {'seed': 94, 'set': {
    'this.m_typeAI.m_nRace': 2, 'this.m_typeAI.m_nSubRace': 1,
    'this.m_pArea.m_header.m_areaType': 3,
    'chitin.m_pObjectGame.m_worldTime.m_gameTime': 28000,
    'IsDay#0.ret': 0, 'IsDawn#0.ret': 1,
}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
