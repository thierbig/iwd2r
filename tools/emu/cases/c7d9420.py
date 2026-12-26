"""0x7D9420 sectionsizeCreate.

Each set creates a list and makes a chain of calls on it, with every method of
yfSectionSizeManager running for real.  Compared: the list by content, every
answer, and what is allocated and freed.  operator new and delete are models.
"""

import music_model as mm

CASE = mm.section_case('sectionsizeCreate', 0x7D9420)
build = mm.build_section(CASE)

SETS = {'new': dict(calls=[])}
