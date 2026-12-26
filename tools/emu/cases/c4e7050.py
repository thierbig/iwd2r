"""0x4E7050 ClearValue8Array, see list_rows.py.

Ten pairs become zero, nothing past them.
"""
import list_rows as r

CASE = r.case(0x4E7050, 'ClearValue8Array')
build = r.build_copy

SETS = {'ten': {'fn': 'Clear'}}
