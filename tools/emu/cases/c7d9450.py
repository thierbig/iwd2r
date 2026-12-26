"""0x7D9450 sectionsizeClear.

Each set creates a list and makes a chain of calls on it, with every method of
yfSectionSizeManager running for real.  Compared: the list by content, every
answer, and what is allocated and freed.  operator new and delete are models.
"""

import music_model as mm

CASE = mm.section_case('sectionsizeClear', 0x7D9450)
build = mm.build_section(CASE)

ADD = [('Add', [1, 2, 0, 64, 0]), ('Add', [1, 3, 64, 40, 7]), ('Add', [2, 0, 104, 24, 0])]

SETS = {
    'filled': dict(calls=ADD + [('Clear', [])] + ADD[:1]),
    'empty': dict(calls=[('Clear', [])]),
    'null': dict(null=True, calls=[('Clear', [])]),
}
