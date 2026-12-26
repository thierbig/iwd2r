"""0x5D11F0 CInfinity::SetViewPosition(x, y, bSetExactScale) (differential emu).

Clamps the requested viewport position to the area bounds under the
m_currentPosCritSect lock, stores nNewX/nNewY (exe 0x40/0x44), and on
out-of-bounds writes the *10000 exact-scale position (exe 0x164/0x168);
bSetExactScale == 1 writes the exact-scale pair from the clamped values
unconditionally.  Always sets m_updateListenPosition (0x1BE), returns
TRUE.

Arms (exe 0x5D1231-0x5D12FE): x < 0 -> x = 0 + exact.x = 0; x >
nAreaX - rViewPort.Width() -> x = bound, exact.x = 10000*x, and while
the bound is negative the exe folds `x /= 2` to a bare `sar ecx,1`
(0x5D1262 jns / 0x5D1264 sar -- floor) while ours compiles C++ trunc
division; the y mirror instead clears to zero on a negative bound
(0x5D12A7 jns / 0x5D12A9 xor) exactly like ours' `y = 0`.

Locking shape: the exe calls the MFC CSingleLock ctor / Lock / Unlock
through ILT thunks (0x7E6CBB / 0x7E6CE2 / 0x7E6CF7) and inlines the
destructing second Unlock; ours' CSingleLock (compat/mfc_sync.h) is
header-inline, so the ctor/dtor/lock bookkeeping is inline ours code
and the sync object is reached through the planted CCriticalSection's
REAL vftable ('??_7CCriticalSection@@6B@') whose virtual Lock/Unlock
slots are stubbed inline_ok with ret 1.  Every lock-related call is
stubbed inline_ok on both sides, so the compared call lists stay empty
and the compare is the member write sequence.  The exe's CSingleLock
object and ours' m_object/m_locked bookkeeping are stack writes --
dropped from the compare on both sides.

Plants (per side, own offsets): nAreaX/nAreaY and the rViewPort CRect
drive the clamp math; the CCriticalSection object gets the real ours
vftable + zero body on ours, zeros on the exe (its ctor is stubbed and
never reads it).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (SetViewPosition 0x5D11F0 listing)
EXE_CSLOCK_CTOR = 0x7E6CBB   # ILT thunk -> CSingleLock::CSingleLock
EXE_CSLOCK_LOCK = 0x7E6CE2   # ILT thunk -> CSingleLock::Lock
EXE_CSLOCK_UNLOCK = 0x7E6CF7  # ILT thunk -> CSingleLock::Unlock


CASE = {
    'name': 'CInfinity::SetViewPosition',
    'short': 'view position clamp + exact scale',
    'exe': 0x5D11F0,
    'ours': 'CInfinity::SetViewPosition',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': (),
    'field_mapped': True,   # exe 0x40/0x44/0x164/0x168/0x1BE -> ours live
    'returns': 'u32',
    'extra': {
        'cslock_ctor_orig': EXE_CSLOCK_CTOR,
        'cslock_lock_orig': EXE_CSLOCK_LOCK,
        'cslock_unlock_orig': EXE_CSLOCK_UNLOCK,
        'ccs_lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
        'ccs_unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
        'ccs_vtbl_ours': ('map', '??_7CCriticalSection@@6B@'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('x', blk_alloc(4), 4, 'val'),
                 ('y', blk_alloc(4), 4, 'val'),
                 ('snap', blk_alloc(4), 4, 'val')])
    m.set_arg('x', 0, pack('<i', inp['x']))
    m.set_arg('y', 0, pack('<i', inp['y']))
    m.set_arg('snap', 0, pack('<i', inp.get('snap', 0)))

    # clamp inputs: area size + viewport rect, per side's own offsets
    m.uc.mem_write(this + off['nAreaX'], pack('<i', inp.get('areaX', 640)))
    m.uc.mem_write(this + off['nAreaY'], pack('<i', inp.get('areaY', 480)))
    rvp = off['rViewPort']
    l, t, r, b = inp.get('rvp', (0, 0, 100, 80))
    m.uc.mem_write(this + rvp, pack('<4i', l, t, r, b))

    # CCriticalSection plant at m_currentPosCritSect: ours' inlined
    # CSingleLock::Lock dispatches m_object->Lock() through the object's
    # vftable, so ours gets the real vftable pointer + zero body (the
    # virtual slots are stubbed below); the exe's CSingleLock ctor is
    # stubbed and never reads its sync object, so zeros suffice.
    ccs = this + off['m_currentPosCritSect']
    if side == 'ours':
        m.uc.mem_write(ccs, pack('<I', addrs['ccs_vtbl_ours']))
    else:
        m.uc.mem_write(ccs, pack('<I', 0))

    def stub(name, addr, conv, nargs, pop):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                    'conv': conv, 'nargs': nargs, 'pop': pop,
                    'default': {'ret': 1}, 'inline_ok': True})

    if side == 'orig':
        stub('CSingleLock::CSingleLock', addrs['cslock_ctor_orig'],
             'thiscall', 2, 8)
        stub('CSingleLock::Lock', addrs['cslock_lock_orig'],
             'thiscall', 1, 4)
        stub('CSingleLock::Unlock', addrs['cslock_unlock_orig'],
             'thiscall', 0, 0)
    else:
        stub('CCriticalSection::Lock', addrs['ccs_lock_ours'],
             'thiscall', 1, 4)
        stub('CCriticalSection::Unlock', addrs['ccs_unlock_ours'],
             'thiscall', 0, 0)
        stub('@__security_check_cookie@4', addrs['secchk_ours'],
             'cdecl', 0, 0)
    return m


SETS = {
    # in-bounds both axes: no exact-scale write, nNewX/nNewY = args
    's1-in-bounds': {'x': 100, 'y': 200},
    # negative axis: zero + exact zero on that axis
    's2-x-neg': {'x': -5, 'y': 200},
    's3-y-neg': {'x': 100, 'y': -1},
    's4-both-neg': {'x': -3, 'y': -7},
    # out of bounds, positive bound: clamp + 10000*clamped
    's5-x-clamp': {'x': 1000, 'y': 200},
    's7-y-clamp': {'x': 100, 'y': 999},
    # negative ODD bound: exe `sar` floor (-51>>1 = -26) vs ours C++
    # truncation (-51/2 = -25); drives the 0x5D1264 sar arm.
    's6-x-clamp-neg-odd': {'x': 0, 'y': 200, 'areaX': 49},
    # negative y bound: exe clears to 0 (0x5D12A9 xor), same as ours.
    's8-y-clamp-neg': {'x': 100, 'y': 0, 'areaY': 49},
    # bSetExactScale == TRUE: exact pair written from clamped values
    's9-snap': {'x': 100, 'y': 200, 'snap': 1},
    's10-snap-clamped': {'x': 1000, 'y': 999, 'snap': 1},
}
