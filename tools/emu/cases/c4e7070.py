"""0x4E7070 CopyValue8Array, see list_rows.py.

Nine of the ten pairs are copied: the original counts to nine.
"""
import list_rows as r

CASE = r.case(0x4E7070, 'CopyValue8Array')
build = r.build_copy

SETS = {'nine': {'fn': 'CopyArray'}}
