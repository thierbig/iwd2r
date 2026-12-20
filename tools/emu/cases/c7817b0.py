"""0x7817B0 CAlias::~CAlias vs ours ??1CAlias@@UAE@XZ.

~CAlias teardown: store vtable, run ~CStringList on +0xC, run ~CString on +8.
Returns void; the object itself is freed by the deleting dtor, not here.

Both sides (exe listing vs ours' ??1CAlias 0x4896a0):
  1. [this+0]   = vtable      (exe 0x85dbb4 @0x7817BB / ours 0xc4a264 @0x4896a2;
                              ours additionally stores base vtable 0xc49894 at +0
                              at the end - modern-MSVC two-phase teardown)
  2. ~CStringList on this+0xC (exe call 0x7fb4b1 real / ours ILT 0x416e41 ->
                              0x489640 real - both walk an empty list to zero
                              stores; node-value teardown only fires per node)
  3. ~CString  on this+8      (exe call 0x7FCC1A / ours ILT 0x420266 -> 0x9009c0)
  4. exe: bare ret, NO operator delete, NO base-vtable store
     ours: [this+0] = 0xc49894 base vt, pop esi, ret

Stub: ~CString recorded no-op both sides (a locked CStringData fixture is
pointless here - both dtors pass &this+8 unchanged and the string teardown's
real body is the 0x781800-trio's coverage domain). ~CStringList runs REAL on
both sides; the member list stays EMPTY in every set (a non-empty list would
link exe MFC free nodes onto m_pNodeFree with real cell writes while ours
frees nodes through an inline_ok delete - a known same-direction exclusion,
not stepped around: the dtor-under-test sees an empty list on both sides and
per-node value teardown is exercised by the ~CAliasList case c781a00.py).

vptr_norm: all vtable/singleton stores are image-range and zap to zero stores;
ours' extra base-vt store stays an extra zero store -> seq diff -> EQUAL(state)
(task-124 precedent). SEH frame pushes (exe fs:[0], ours cookie) are tib/stack
and drop out of final_state.

Fixture: this = 0x28 blk, zero-seeded (= fresh CAlias::CAlias state; the +4
flag is untouched by the dtor on both sides - 'flag-set' pins that).
"""

CASE = {
    'name': 'CAlias::~CAlias',
    'short': 'AliasDtor',
    'exe': 0x7817B0,
    'ours': ('map', '??1CAlias@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'vptr_norm': True,
    'extra': {
        'cdt_orig': 0x7FCC1A,
        'cdt_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x28)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28, [])

    m.add_stub({
        'name': 'CString::~CString',
        'kind': 'code',
        'addr': addrs['cdt_' + side],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'default': {'ret': 0},
    })

    flag = inp.get('flag', 0)
    if flag:
        import struct
        m.uc.mem_write(this + 4, struct.pack('<I', flag))
    return m


SETS = {
    'empty-list': {},
    'flag-set': {'flag': 1},
}
