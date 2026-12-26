"""0x4C2440 CPersistantEffect84C4C4::Copy, see persist_rows.py.

The repeating effect is built, filled, copied and destroyed; this is where it is copied.
"""
import persist_rows as p

CASE = p.case(0x4C2440, 'CPersistantEffect84C4C4::Copy')
build = p.build
SETS = p.sets('4C4')
