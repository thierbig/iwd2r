"""0x7D9530 sectionsizeGetSectionOffset.

What is played at a place in the ring: the first list entry that holds it.

Each set creates a list and makes a chain of calls on it, with every method of
yfSectionSizeManager running for real.  Compared: the list by content, every
answer, and what is allocated and freed.  operator new and delete are models.
"""

import music_model as mm

CASE = mm.section_case('sectionsizeGetSectionOffset', 0x7D9530)
build = mm.build_section(CASE)

ADD = [('Add', [1, 2, 0, 64, 0]), ('Add', [1, 3, 64, 40, 7]), ('Add', [2, 0, 104, 24, 0])]
PLACES = (-1, 0, 1, 63, 64, 100, 103, 104, 127, 128, 500)

SETS = {
    'answers': dict(calls=ADD + [('GetSectionOffset', [p]) for p in PLACES]),
    'empty': dict(calls=[('GetSectionOffset', [0])]),
    'null': dict(null=True, calls=[('GetSectionOffset', [0])]),
}
