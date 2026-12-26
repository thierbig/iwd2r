"""0x5AC0A0: does this area forbid saving just now (byte +0xb16).

From the listing 0x5ac0a0..0x5ac0c9.  0 while a game loads (+0x1b82), without
an area and for one that is not loaded yet (+0x1ef).
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::sub_5AC0A0', 0x5AC0A0, '?sub_5AC0A0@CInfGame@@QAEEPAVCGameArea@@@Z', ret='u8',
    objects={'this': 'CInfGame', 'area': 'CGameArea'}, args=[('which', 'val')],
    fields={'loading': ('this', 0x1B82, ('m_bInLoadGame',), 1), 'loaded': ('area', 0x1EF, ('m_bAreaLoaded',), 1),
            'answer': ('area', 0xB16, ('field_B16',), 4)})
build = accessor.builder(CASE)
SETS = {'%s-%s-%s-%#x' % (a and 'area' or 'none', l, d, v):
        {'which': a, 'loading': l, 'loaded': d, 'answer': v}
        for a in (0, '&area') for l in (0, 1) for d in (0, 1) for v in (0, 1, 0x100)}
