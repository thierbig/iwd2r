"""0x55D230 CGameAnimationType::GetCurrentResRef(this, resBody, resWeapon,
resShield, resHelmet).

Evidence docs/evidence/55D230.md: exe `xorb %al,%al; ret 0x10` (5 B) -- the
base virtual's FALSE stub: returns FALSE and writes none of the four CString&
out-parameters.  (The survey note describing a four-string writer belongs to
the derived classes' GetCurrentResRef, e.g. 0x6B5980; the base body at this
address is the 5-byte FALSE return, and our port at src/CGameAnimationType.cpp
`// 0x55D230` is `return FALSE;`.)  Four 4-byte ref blocks are prefilled with
a sentinel; any stray write or call would DIFF, so this pins both the no-write
contract and the FALSE return.  returns 'u8' masks the stale upper EAX of
`xor al,al`.
"""

CASE = {
    'name': 'CGameAnimationType::GetCurrentResRef',
    'short': 'CGameAnimationType::GetCurrentResRef',
    'exe': 0x55D230,
    'ours': ('map', '?GetCurrentResRef@CGameAnimationType@@UAEEAAVCString@@000@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    body = blk_alloc(4)
    weapon = blk_alloc(4)
    shield = blk_alloc(4)
    helmet = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('resBody', body, 4, 'ref'), ('resWeapon', weapon, 4, 'ref'),
                 ('resShield', shield, 4, 'ref'), ('resHelmet', helmet, 4, 'ref')])
    for name in ('resBody', 'resWeapon', 'resShield', 'resHelmet'):
        m.set_arg(name, 0, b'\xAA\x55\xAA\x55')
    return m


SETS = {
    'set1-false-sentinel': dict(),
}
