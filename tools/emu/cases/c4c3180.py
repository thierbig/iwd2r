"""0x4C3180 CPersistantEffect84C484::~CPersistantEffect84C484, see persist_rows.py.

The repeating effect is built, filled, copied and destroyed; this is where it is destroyed.
"""
import persist_rows as p

CASE = p.case(0x4C3180, 'CPersistantEffect84C484::~CPersistantEffect84C484')
build = p.build
SETS = p.sets('484')
