"""0x7D9480 sectionsizeAdd.

Each set creates a list and makes a chain of calls on it, with every method of
yfSectionSizeManager running for real.  Compared: the list by content, every
answer, and what is allocated and freed.  operator new and delete are models.
"""

import music_model as mm

CASE = mm.section_case('sectionsizeAdd', 0x7D9480)
build = mm.build_section(CASE)

ADD = [('Add', [1, 2, 0, 64, 0]), ('Add', [1, 3, 64, 40, 7]), ('Add', [2, 0, 104, 24, 0])]

SETS = {
    'in-a-row': dict(calls=ADD),
    'over-the-first': dict(calls=ADD + [('Add', [4, 1, 0, 32, 9])]),
    'over-two': dict(calls=ADD + [('Add', [4, 1, 32, 64, 9])]),
    'over-all': dict(calls=ADD + [('Add', [4, 1, 0, 128, 9])]),
    'null': dict(null=True, calls=ADD[:1]),
}
