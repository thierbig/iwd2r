"""0x4C1F10 CPersistantEffect84C4B4::Copy, see persist_rows.py.

The repeating effect is built, filled, copied and destroyed; this is where it is copied.
"""
import persist_rows as p

CASE = p.case(0x4C1F10, 'CPersistantEffect84C4B4::Copy')
build = p.build
SETS = p.sets('4B4')
