"""0x76C220 CSpawnPointVar::~CSpawnPointVar() (thiscall, 76B) vs ours.

exe: SEH-scoped dtor calling the CString dtor (0x7fcc1a) on this+4
(mLabel) then this+0 (mScope); no this-window stores.  The fs:[0] /
stack-slot frame stores sit in write lanes the comparator drops in
non-strict mode (machine.py keep() drops 'stack'/'tib'), so the
comparable stream is exactly the two dtor calls plus final state.

Both member CString dtors are stubbed as recorded no-ops on BOTH
sides (default 'plain' action): running the real CString dtor would
free the fixture buffer on ours (compat Release() free()s any
non-singleton m_pchData) while the exe skips when m_pchData is its
image singleton -- a mechanism difference of shared CString plumbing,
not of CSpawnVar.  Waived per c768840 precedent.  The case pins:
dtor order (mLabel first, then mScope), the called target on each
side, and that the body performs no other calls/writes.
"""

import struct

CASE = {
    'name': 'CSpawnPointVar::~CSpawnPointVar',
    'short': '~CSpawnPointVar',
    'exe': 0x76C220,
    'ours': ('map', '??1CSpawnPointVar@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CSpawnVar',
    'this_size': 8,
    'members': ('mScope', 'mLabel'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'cdto_orig': 0x7fcc1a,  # CString::~CString (exe)
        'cdto_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

SETS = {
    'plain': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Two throwaway buffers so each member points at a distinct
    # plausible CStringData; the stubbed dtors never dereference them.
    off = ctx['off'][side]
    b1 = blk_alloc(16)
    b2 = blk_alloc(16)
    m.uc.mem_write(this + off['mScope'], struct.pack('<I', b1))
    m.uc.mem_write(this + off['mLabel'], struct.pack('<I', b2))

    # Member CString dtor: recorded no-op both sides.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdto_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    return m
