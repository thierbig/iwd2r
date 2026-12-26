"""0x4E7720 CopyValue8List, see list_rows.py.

Every pair is copied to the end of the other list.
"""
import list_rows as r

CASE = r.case(0x4E7720, 'CopyValue8List')
build = r.build_copy

SETS = r.copies('CopyValue')
