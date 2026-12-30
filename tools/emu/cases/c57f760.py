"""0x57F760 CProjectileWhirlwind::~CProjectileWhirlwind -- the scalar
deleting destructor (vtable slot 0 of 0x851444).

Evidence (docs/evidence/57F760.md) + exe disasm: the body at 0x57F760 is
the deleting thunk MSVC emits beside the destructor definition --
`push esi; mov esi, ecx; call 0x57F780 (the complete dtor, plain
thiscall ret; the pushed esi is the register save it sits over);
test BYTE PTR [esp+8], 1; je` over the free, `push esi; call 0x7FC984
(operator delete); add esp, 4; mov eax, esi; pop esi; ret 4` -- the
free gated on the caller's flags bit 0, eax = this.  The test reads the
LOW BYTE of the flags dword (0x57F768 `test BYTE PTR [esp+8],1`): 0x100
does not free, 0x101 does.  Ours (0x6F7090) has the same shape,
`test byte [ebp+8],1`, and frees through the sized delete (push 0x350 =
our sizeof, ??3@YAXPAXI@Z) where the exe calls the unsized one.

The scalar body 0x57F780 is stubbed on both sides, so it is NOT TESTED
by this case (the sets below never run it).  Read for task 259
(listing 0x57F760-0x57F8D3): it is the compiler's member teardown in the
same order as our implicit one (src/CProjectileSingleTarget.h:
m_targetMap at +0x2BA, m_loopSound declared last) --
  * 0x57F7A2 `lea ecx,[ebx+0x2f0]`, call 0x7A8E20: the CSound dtor;
  * the strike tracker's std::map at +0x2C2, 0x57F7B5-0x57F88C: _Size
    (+0xC) 0 goes to 0x57F835, where leftmost == _Head ends the walk;
    otherwise erase(_F++) (iterator ++ 0x55B590, erase 0x582270) until
    _F == _Head; root != nil walks 0x57F7EE: _Erase 0x582670 of _Right,
    delete of the node (0x7FC984), on to _Left; head->_Parent = nil,
    _Size = 0, _Head->_Left = _Head->_Right = _Head, begin() 0x5F9AA0
    (sret), delete _Head, _Head = 0 and _Size = 0 once more, Lockit ctor
    0x7F9A11, the shared nil node's count ds:0x8E28BC decremented (the
    node deleted when it reaches 0), Lockit dtor 0x7F9AAD;
  * 0x57F8A2 `mov ecx,ebx`, call 0x5783E0: the CProjectileSingleTarget
    base dtor.
No set can run it on both sides: BLOCKED-LAYOUT.  The exe's map is VC6's
(_Head +4, _Size +0xC, nodes on a shared nil static) and its teardown is
inlined into 0x57F780; ours is MSVC's own STL code in
IcewindCProjectileTargetMap::~IcewindCProjectileTargetMap (0x6F61D0,
called from our body 0x6F6160: _Myhead +0, root = _Myhead->_Parent,
_Isnil byte at node+0xD, sized delete, no zero stores, no Lockit), and
our CSound sits at +0x2E6 (0x6F6163) where the exe has +0x2F0 (our
tracker is 8 bytes narrower; src/IcewindCProjectileTargetMap.h: members
drift by name).

Ours is the compiler's deleting destructor
??_ECProjectileWhirlwind@@UAEPAXI@Z (the class lives in
src/CProjectileSingleTarget.h, empty braces in src/CProjectile.cpp).

Stubs: the inner complete dtor (exe 0x57F780; ours the map-named
CProjectileWhirlwind::~CProjectileWhirlwind, i.e. the UAE virtual
??1CProjectileWhirlwind@@UAE@XZ) and operator delete ('free' action,
NOT inline_ok -- exe 0x7FC984, ours ??3@YAXPAX@Z, the unsized form
both sides use here).  vptr_norm (neither thunk stores a vtable, but
the chain under them does and is stubbed); thiscall with the flags
dword on the stack (callee pops, ret 4); returns 'ptr'.

Sets cover both flags arms, the test's byte width among them: 0, 2 and
0x100 (bit 0 of the low byte clear: no free) and 1 and 0x101 (free of this).
"""

import struct

CASE = {
    'name': 'CProjectileWhirlwind::~CProjectileWhirlwind',
    'short': 'CProjectileWhirlwind::dtor',
    'exe': 0x57F760,
    'ours': '??_ECProjectileWhirlwind@@UAEPAXI@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileWhirlwind',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'comp_orig': 0x57F780,
              'comp_ours': ('map', 'CProjectileWhirlwind::~CProjectileWhirlwind'),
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
    m.add_stub({'name': 'CProjectileWhirlwind::~CProjectileWhirlwind (complete)',
                'kind': 'code', 'addr': addrs['comp_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 0})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    'set1-flags0-no-free': dict(flags=0),
    'set2-flags1-free': dict(flags=1),
    'set3-flags2-no-free': dict(flags=2),
    'set4-flags0x100-no-free': dict(flags=0x100),
    'set5-flags0x101-free': dict(flags=0x101),
}
