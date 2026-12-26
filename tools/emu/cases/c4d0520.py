"""0x4D0520 GameSpyRc4KeySchedule(pKey, nKeyLength, pState) [static, pure].

The RC4 key schedule over a 0x102-byte state block: pState[0..0xFF] =
identity, cursors pState[0x100]/[0x101] = 0, then the KSA loop
nJ += pKey[i % nKeyLength] + pState[i]; swap(pState[i], pState[nJ])
(src/CGameSpy.cpp:47).  Straight loops, no branches on data, no
callees -- no stubs; the free tripwire is the byte compare of the
whole state block.

Convention pinned by the committed fix (5f609847f, evidence 4D0680):
the exe GameSpy statics are __stdcall (0x4D0599 `ret 0xC` for this
function, call sites clean nothing, e.g. 0x4D133D) -- ours was plain
__cdecl and now matches (?GameSpyRc4KeySchedule@@YGXPBEHPAE@Z).  The
case pins it through the function's OWN `ret 0xC` running unmolested
on both machines; the harness does not compare post-return ESP.

Fixture: pKey = 0x100-byte arg block (bytes beyond nKeyLength are
never read: i % nKeyLength < nKeyLength; planted deterministically so
both sides see identical bytes), nKeyLength = val cell, pState =
0x106-byte arg block prefilled 0xAA: the schedule must overwrite
exactly 0x102 bytes and leave the 4 guard bytes -- an OOB byte on
either side DIFFs.  Plus the 4-byte never-touched this-anchor the
harness model requires.  Sets drive nKeyLength: 1 (i % 1 == 0, the
minimum), 2, 0x80, 0x100 (the full block, maximum in-bounds), and an
all-zero key (nJ advances only by state values).  Behavior is pinned
by tests/test_gamespy.cpp [gamespy].
"""

CASE = {
    'name': 'GameSpyRc4KeySchedule',
    'short': 'GameSpyRc4KeySchedule: RC4 KSA over 0x102-byte state',
    'exe': 0x4D0520,
    'ours': ('map', '?GameSpyRc4KeySchedule@@YGXPBEHPAE@Z'),
    'convention': 'stdcall',
    'this_class': None,
    'this_size': 4,             # anchor only; the function never touches it
    'members': (),
    'extra': {},
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
}

STATE_SIZE = 0x102        # 256 S-box bytes + 2 cursor bytes
GUARD = 4                 # untouched tail proving no OOB write


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack
    BLK_PTR[0] = BLK_LO
    anchor = blk_alloc(4)
    keyblk = blk_alloc(0x100)
    stateblk = blk_alloc(STATE_SIZE + GUARD)
    n = inp['n']
    seed = inp['seed']
    key = bytes(((seed * (i + 1)) & 0xFF) if i < n else 0x5A
                for i in range(0x100))
    m = Machine(side, pe, addrs[side], 'stdcall', anchor, 4,
                [('pkey', keyblk, 0x100, 'ref'),
                 ('nlen', blk_alloc(4), 4, 'val'),
                 ('pstate', stateblk, STATE_SIZE + GUARD, 'ref')])
    m.set_arg('nlen', 0, pack('<I', n))
    m.uc.mem_write(keyblk, key)
    m.uc.mem_write(stateblk, b'\xaa' * (STATE_SIZE + GUARD))
    return m


def _s(**kw):
    base = dict(n=7, seed=0x37)   # a gamespy-sized key
    base.update(kw)
    return base


SETS = {
    # minimum: every i % 1 == 0, only pKey[0] is read
    'len1': _s(n=1, seed=0xFF),
    # minimum even modulus
    'len2': _s(n=2, seed=0x11),
    # mid modulus
    'len0x80': _s(n=0x80, seed=0x2B),
    # maximum in-bounds modulus: the whole planted block is the key
    'len0x100': _s(n=0x100, seed=0x5B),
    # all-zero key: nJ advances only by pState values
    'zeros': _s(n=0x40, seed=0),
}
