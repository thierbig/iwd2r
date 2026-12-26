"""0x4C0FA0 CGameEffectList::HandleList, see list_rows.py.

An effect is (its answer, done, pass again, what it does to the walk).  After
one answers no, the rest are not asked but still leave when done.
"""
import list_rows as r

CASE = r.case(0x4C0FA0, 'CGameEffectList::HandleList')
build = r.build_handle

SETS = {
    'empty': {'effects': ()},
    'all-stay': {'effects': ((1, 0, 0, ''), (1, 0, 0, ''), (1, 0, 0, ''))},
    'all-done': {'effects': ((1, 1, 0, ''), (1, 1, 0, ''), (1, 1, 0, ''))},
    'first-done': {'effects': ((1, 1, 0, ''), (1, 0, 0, ''))},
    'last-done': {'effects': ((1, 0, 0, ''), (5, 1, 0, ''))},
    'refused': {'effects': ((1, 0, 0, ''), (0, 1, 0, ''), (1, 1, 1, ''))},
    'pass-again': {'effects': ((1, 0, 1, ''), (1, 0, 0, ''))},
    'took-itself-out': {'effects': ((1, 1, 0, 'gone'), (1, 1, 0, ''))},
    'cut-short': {'effects': ((1, 1, 1, 'stop'), (1, 1, 0, ''))},
}
