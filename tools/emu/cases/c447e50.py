"""0x447E50 CDamageReduction::AddDamageType, see damage_rows.py.

A set: sorted, each type once, signed order.
"""
import damage_rows as d

CASE = d.case(0x447E50, 'CDamageReduction::AddDamageType')
build = d.build

SETS = {
    'one': {'entries': [(1, 1, (0x100000,))], 'ask': []},
    'twice': {'entries': [(1, 1, (4, 4, 0, 0, 4))], 'ask': []},
    'up': {'entries': [(1, 1, tuple(range(12)))], 'ask': []},
    'down-and-negative': {'entries': [(1, 1, tuple(range(9, -5, -1)))], 'ask': []},
    'mixed': {'entries': [(1, 1, (50, 20, 70, 10, 30, 60, 80, 20, 5, 15, 25, 65, -2147483648, 2147483647, 50))], 'ask': []},
}
