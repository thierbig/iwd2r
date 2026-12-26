"""0x447B60 CDamageReduction::CDamageReduction, see damage_rows.py.

A new entry: amount, enchantment, no types, no pool, no source.
"""
import damage_rows as d

CASE = d.case(0x447B60, 'CDamageReduction::CDamageReduction')
build = d.build

SETS = {
    'plain': {'entries': [(10, 1, ())], 'ask': []},
    'zero': {'entries': [(0, 0, ())], 'ask': []},
    'large-and-negative': {'entries': [(0x12345678, -2, ()), (-1, 5, ())], 'ask': []},
}
