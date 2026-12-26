"""0x4C3570 CPersistantEffect84C484::Copy, see persist_rows.py.

The repeating effect is built, filled, copied and destroyed; this is where it is copied.
"""
import persist_rows as p

CASE = p.case(0x4C3570, 'CPersistantEffect84C484::Copy')
build = p.build
SETS = p.sets('484')
