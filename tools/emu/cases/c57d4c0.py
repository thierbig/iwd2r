"""0x57D4C0 CProjectileReboundingBolt::~CProjectileReboundingBolt -- the
scalar deleting destructor.

Vanilla 0x57D4C0: `push esi; mov esi, ecx; call 0x57d5d0 (the complete
dtor); test BYTE PTR [esp+8],1 (0x57D4C8); je 0x57D4D8 (0x57D4CD); push
esi; call 0x7fc984 (operator delete, 0x57D4D0); add esp, 4; mov eax,
esi; pop esi; ret 4` -- deleting entry over the complete dtor, the free
gated on the caller's flags bit 0, eax = this.  Ours is the compiler's
deleting destructor ??_ECProjectileReboundingBolt@@UAEPAXI@Z (the class
lives in src/CProjectileSingleTarget.h:218: m_nDuration 02AE, m_nBounces
02B2, IcewindCProjectileTargetMap m_targetMap 02B6, declared last).

The test reads the LOW BYTE of the flags dword: 0x100 does not free,
0x101 does.  Sets: 0, 2 and 0x100 (no free) and 1 and 0x101 (free of
this).

The inner complete dtor is stubbed on BOTH sides (exe 0x57D5D0; ours the
map-named CProjectileReboundingBolt::~CProjectileReboundingBolt), so it
is NOT TESTED by this case: its body tears down m_targetMap's std::map,
and the VC6 tree and our STL's are different representations (BLOCKED-
LAYOUT, below).  This case pins the thunk shape itself.  operator delete
is a real compared call ('free' action, NOT inline_ok -- exe 0x7FC984,
ours ??3@YAXPAX@Z).  vptr_norm; thiscall with the flags dword on the
stack (callee pops, ret 4); returns 'ptr'.

Second read (listing 0x57D4C0-0x57D6F8 against src/CProjectile.cpp:5611
-5621 and the source comment at src/CProjectileSingleTarget.h:228): the
thunk is the whole of the tested code and every line of it runs.  The
scalar body 0x57D5D0-0x57D6F8 (and its out-of-line twin 0x57D4E0-
0x57D5C5, the tracker's own dtor with the map at ecx+8: the same stream,
minus the SEH frame and the base dtor) is the compiler's member teardown
in the order of our implicit one, and nothing of the class itself stands
between the tracker and the base:
  * std::map::~map = erase(begin(), end()): _Size (+0x2CA) 0 jumps to
    the generic loop 0x57D66A-0x57D68C (erase 0x582270 after iterator ++
    0x55B590), where leftmost == _Head ends it at once; otherwise the
    quick form: root != nil 0x57D621, the inlined _Erase 0x57D627-
    0x57D646 (0x582670 = _Tree::_Erase of _Right, a member thiscall ret
    4 that recurses and operator-deletes each node and touches nothing
    of the value; then the node itself 0x57D635; on to _Left), head->
    _Parent = nil, _Size = 0, _Head->_Left = _Head->_Right = _Head
    0x57D648-0x57D660, begin() 0x5F9AA0 (sret, _Head->_Left);
  * 0x57D68E: delete _Head 0x57D692, _Head = 0, _Size = 0, Lockit
    0x7F9A11, the shared nil node's count ds:0x8E28BC decremented (the
    node deleted when it reaches 0, 0x57D6B3-0x57D6D2), Lockit 0x7F9AAD;
  * 0x57D6E1 `mov ecx,[esp+0x14]; call 0x5783E0`: the
    CProjectileSingleTarget base dtor (own case).
No set can run it on both sides: BLOCKED-LAYOUT (exe VC6 _Tree: _Head
+4, _Size +0xC, nodes on a shared nil static; ours: our own STL's
teardown in IcewindCProjectileTargetMap::~IcewindCProjectileTargetMap,
as in c57f760.py).  So the empty braces are right by reading, and what
stays untested is the STL's own free order.
"""

import struct

CASE = {
    'name': 'CProjectileReboundingBolt::~CProjectileReboundingBolt',
    'short': 'CProjectileReboundingBolt::dtor',
    'exe': 0x57D4C0,
    'ours': '??_ECProjectileReboundingBolt@@UAEPAXI@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileReboundingBolt',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'comp_orig': 0x57D5D0,
              'comp_ours': ('map', 'CProjectileReboundingBolt::~CProjectileReboundingBolt'),
              'del_orig': 0x7FC984,
              'del_ours': ('map', '??3@YAXPAX@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    flags = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('flags', flags, 4, 'val')])
    m.set_arg('flags', 0, struct.pack('<I', inp['flags']))
    m.add_stub({'name': 'CProjectileReboundingBolt::~CProjectileReboundingBolt (complete)',
                'kind': 'code', 'addr': addrs['comp_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 0})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    'set1-flags0-no-free': dict(flags=0),
    'set2-flags1-free': dict(flags=1),
    # the test reads the LOW BYTE of the flags dword (0x57D4C8): every
    # other bit leaves the object alone, bit 0 of the low byte frees it
    'set3-flags2-no-free': dict(flags=2),
    'set4-flags100-no-free': dict(flags=0x100),
    'set5-flags101-free': dict(flags=0x101),
}
