"""0x78E6E0 CBaldurEngine::StopMusic(this) -- the music stop hook.

Evidence docs/evidence/78E6E0.md: `xor eax,eax; ret` -- always reports
failure (no current music track to stop) with no memory traffic; the
real music teardown happens in the engine's sound layer, not here.
Ours (src/CBaldurEngine.cpp:918) `return FALSE;` -- the same constant.
returns 'u32' pins EAX==0; one set.
"""

CASE = {
    'name': 'CBaldurEngine::StopMusic',
    'short': 'StopMusic',
    'exe': 0x78E6E0,
    'ours': '?StopMusic@CBaldurEngine@@UAEHXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-stop': dict(),
}
