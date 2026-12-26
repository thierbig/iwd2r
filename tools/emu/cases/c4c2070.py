"""0x4C2070 CPersistantEffect84C4C4::CPersistantEffect84C4C4, see persist_rows.py.

The repeating effect is built, filled, copied and destroyed; this is where it is built.
"""
import persist_rows as p

CASE = p.case(0x4C2070, 'CPersistantEffect84C4C4::CPersistantEffect84C4C4')
build = p.build
SETS = p.sets('4C4')
