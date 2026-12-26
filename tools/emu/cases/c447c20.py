"""0x447C20 CDamageReduction::Apply, see damage_rows.py.

Without a pool the amount comes off; with one, no more than the damage and the pool
hold; an emptied pool takes its effect out of both lists.  The damage never goes below 0.
"""
import damage_rows as d

CASE = d.case(0x447C20, 'CDamageReduction::Apply')
build = d.build

SETS = {
    'no-pool': {'entries': [(5, 1, ())], 'ask': [('Apply', 0, n) for n in (0, 4, 5, 6, 100, -3)]},
    'pool-large': {'entries': [(5, 1, (), 100)], 'ask': [('Apply', 0, n) for n in (3, 5, 12, 0)]},
    'pool-equal': {'entries': [(5, 1, (), 8)], 'ask': [('Apply', 0, 8), ('Apply', 0, 3), ('Apply', 0, 0)]},
    'pool-runs-out': {'entries': [(5, 1, (), 3)], 'ask': [('Apply', 0, 10)], 'spent': 0},
    'pool-over-the-amount-runs-out': {'entries': [(5, 1, (), 9)], 'ask': [('Apply', 0, 10)], 'spent': 0},
}
