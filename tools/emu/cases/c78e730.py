"""0x78E730 CBaldurEngine::OnRestButtonClick(this) -- the rest-button
notification slot the engine never wired up.

Evidence docs/evidence/78E730.md: the VC6 body is empty -- `ret 4` with
no memory traffic and no calls (the rest button exists on the main
interface panel but rest is initiated from the travel/area screen, so
the engine-side hook stayed a stub).  Ours (src/CBaldurEngine.cpp:893)
is the matching empty body.  Both sides: no writes, no calls, no EAX
contract -- returns 'void', one set, nothing seeded.
"""

CASE = {
    'name': 'CBaldurEngine::OnRestButtonClick',
    'short': 'OnRestButtonClick',
    'exe': 0x78E730,
    'ours': '?OnRestButtonClick@CBaldurEngine@@UAEXXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-empty': dict(),
}
