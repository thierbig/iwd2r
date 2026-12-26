"""0x5BDF80 CInfGame::ChangeReputation: the table's answer to an event.

From the listing 0x5bdf80..0x5bdfdf.  REPUTATI.2DA (+0x48 of the game's rules)
at column `eventCode`, row reputation / 10 - 1, as a number and then a word
to ReputationAdjustment(.., 0).  A place outside the table gives its default
text.
"""
import accessor
import engine_rows

COLUMNS, ROWS = 4, 3
CASE = engine_rows.case(
    'CInfGame::ChangeReputation', 0x5BDF80, '?ChangeReputation@CInfGame@@QAEXF@Z',
    objects={'this': 'CInfGame', 'cells': None}, size={'cells': 4 * COLUMNS * ROWS},
    fields={'reputation': ('this', 0x387A, ('m_nReputation',), 2),
            'table': ('this', 0x60, ('m_ruleTables', 'm_tReputationMod', 'm_pArray'), 4),
            'default-text': ('this', 0x64, ('m_ruleTables', 'm_tReputationMod', 'm_default'), 4),
            'columns': ('this', 0x68, ('m_ruleTables', 'm_tReputationMod', 'm_nSizeX'), 2),
            'rows': ('this', 0x6A, ('m_ruleTables', 'm_tReputationMod', 'm_nSizeY'), 2)},
    args=[('event', 'val')], callees=[('ReputationAdjustment', 'adjust', 'thiscall', ['u16', 'u32'])],
    extra={'adjust': 0x5BDC00, 'adjust_ours': ('map', '?ReputationAdjustment@CInfGame@@QAEXFH@Z')}, lib=('crt_atol',))
SETS = {}


def build(side, inp, pe, addrs, ctx):
    m = accessor.builder(CASE)(side, inp, pe, addrs, ctx)
    for i in range(COLUMNS * ROWS):
        m.lib.put(m.objects['cells'] + 4 * i, b'%d' % (100 * (i // COLUMNS) + 10 * (i % COLUMNS) - 95))
    m.calls.clear()
    return m


for event in (-1, 0, 1, 3, 4, 7):
    for reputation in (-5, 0, 9, 10, 19, 20, 35, 39, 40, 200):
        SETS['event%d-at-%d' % (event, reputation)] = {
            'event': event, 'reputation': reputation, 'table': '&cells', 'default-text': b'77',
            'columns': COLUMNS, 'rows': ROWS}
