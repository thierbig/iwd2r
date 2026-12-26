"""0x4C2A20 CPersistantEffect84C4D4::CPersistantEffect84C4D4, see persist_rows.py.

The repeating effect is built, filled, copied and destroyed; this is where it is built.
"""
import persist_rows as p

CASE = p.case(0x4C2A20, 'CPersistantEffect84C4D4::CPersistantEffect84C4D4')
build = p.build
SETS = p.sets('4D4')
