"""0x4E7680 CopyResRefList, see list_rows.py.

Every resource name is copied to the end of the other list.
"""
import list_rows as r

CASE = r.case(0x4E7680, 'CopyResRefList')
build = r.build_copy

SETS = r.copies('CopyRes')
