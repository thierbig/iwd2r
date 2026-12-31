"""0x448250 CDamageReductionList::Apply, see damage_rows.py.

The best entry above the enchantment that is generic or of the type is applied, and only that one.
"""
import damage_rows as d

CASE = d.case(0x448250, 'CDamageReductionList::Apply')
build = d.build

SETS = {
    'empty': {'entries': [], 'ask': [('ListApply', 11, 0, 0)]},
    'best': {'entries': [(3, 1, (0,)), (9, 1, (0x100000,)), (4, 1, ()), (2, 5, ())], 'ask': [('ListApply', 20, e, t) for e in (0, 1, 4, 5) for t in (0, 0x100000, 0x1000000)]},
    'below-zero': {'entries': [(30, 1, ())], 'ask': [('ListApply', 20, 0, 0), ('ListApply', 0, 0, 0)]},
    'pool': {'entries': [(10, 1, (), 12), (8, 1, ())], 'ask': [('ListApply', 11, 0, 0), ('ListApply', 7, 0, 0), ('ListApply', 1, 0, 0)]},
    'pool-runs-out': {'entries': [(10, 1, (), 9)], 'ask': [('ListApply', 25, 0, 0)], 'spent': 0},
    # two entries with EQUAL effective amounts (min(30,5) = min(12,5) = 5)
    # but different pools: the tie compare (cmp edx,eax 0x4482c6, jle
    # 0x4482c8 -> keep best) means first-wins, so pool 30 is spent to 25
    # and pool 12 is untouched; a >= here would flip the seen pools
    'tie': {'entries': [(5, 1, (), 30), (5, 1, (), 12)], 'ask': [('ListApply', 20, 0, 0)]},
}
