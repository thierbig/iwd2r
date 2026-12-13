"""emu case 0x55ACC0 IcewindCProjectileTargetMap::IcewindCProjectileTargetMap.

THE G9 PROBE (survey-emu-needstate gate): this case is EXPECTED TO DIFF,
and its DIFF is the evidence that Batch 29/30 (G9-STL rows) revert to
SKIP -- "if node seeding does not reproduce byte-identically, the group
reverts to SKIP with that evidence".  Nothing here is a defect in ours'
port; the divergence is structural:

1. STALE STACK BYTES (unbridgeable, and forbidden to mimic): the exe
   ctor opens with `mov al,[esp-0x5]` (listing 0x55acc0, BEFORE the
   `sub esp,8`) and `mov cl,[esp+0xf]` (listing 0x55accc, esp by then
   E-0x14 -- the SAME address [E-5]), reading one uninitialized stack
   byte below the return-address slot twice and storing it to this+8
   and this+9 (`mov [esi+8],al` / `mov [esi+9],cl`, listings
   0x55acd5/0x55acd8).  Every caller (0x57d3d6/0x57f51d/0x57f69d/
   0x580711/0x580c48) passes NO stack args (`lea ecx,[esi+0x2ae]` +
   call), so the byte is garbage.  ours cannot and must not reproduce
   that (never mimic uninitialized exe memory).

2. EMBEDDED MAP INTERNALS (unbridgeable): the SURVEY PREMISE WAS
   WRONG -- ours' compat std::map is NOT lazy.  ours' compiled ctor
   (VA 0x8687c0) eagerly `push 0x1c; call ??2@YAPAXI@Z` (scalar new,
   via ILT 0x40873d) and seeds ONE header node {node.left=left=self
   x3 self-refs, WORD node+0xc=0x101}, storing head at this+8 and
   size 0 at this+0xC.  The exe eagerly allocates TWO nodes through
   operator new 0x7FC95B (cdecl, caller cleans): new#1 is the VC6 _Nil
   singleton -- stored to image global ds:0x8E28C0 with refcount
   `inc ds:0x8E28BC` (fresh listing 0x55ad05/0x55ad18; on the warm
   path new#1's node is instead handed to conditional operator delete
   0x7FC984, listing 0x55ad2b) -- and new#2 is the tree header
   (parent=nil, left=self, right=self, listings 0x55ad3a..0x55ad52),
   stored at this+0xC with size 0 at this+0x14.  So the map REGION
   drifts: exe this+8..+0x17 (garbage@+8/+9, head@+0xC, zero@+0x10,
   size@+0x14, 16 bytes) vs ours this+8..+0xF (head@+8, size@+0xC,
   8 bytes); field_map reconciles only the class's own primitive
   scalars (period/countdown/maxima/counters: exe +0x18..+0x31 vs
   ours +0x10..+0x28, a clean -8 drift whose VALUES all match), never
   the embedded class's internal layout.  Node shapes differ too
   (exe {left=self,right=self,parent=nil} vs ours
   {self,self,self,WORD 0x101}), and the exe-only _Nil machinery
   (singleton image-global writes, _Lockit pair 0x7F9A11/0x7F9AAD
   whose real bodies touch the CRT lock globals 0xA19110/0xA190F8 and
   an unbound critical-section IAT slot 0x8472B0, conditional delete)
   has no ours-side counterpart at all.

The stubs keep both sides RUNNABLE, nothing more: operator new routed
through the shared BLK bump allocator (action bump_new) on BOTH sides
-- exe news twice per run, ours once, so counts differ and the stub is
inline_ok per the c4297c0 rule; the structural divergence lives in the
state compare.  The exe-only _Lockit guard pair and conditional delete
are one-sided inline_ok.  The singleton fixture zeroes/restores
{0x8E28BC, 0x8E28C0} per set so both the fresh-init and warm-reuse
branches of the ctor's singleton check (`cmp ds:0x8e28c0,ebx`, listing
0x55acfd) are driven; the verdict is DIFF on both, which is the point:
the divergence is not an artifact of one branch.
"""

import struct

EXE_NEW = 0x7FC95B     # static-CRT operator new (cdecl)
EXE_LOCK = 0x7F9A11    # _Lockit::_Lockit
EXE_LOCKD = 0x7F9AAD   # _Lockit::~_Lockit
EXE_DEL = 0x7FC984     # operator delete (conditional singleton free)
NIL_GLOBAL = 0x8E28C0  # VC6 _Tree _Nil pointer (exe .data)
NIL_REFCNT = 0x8E28BC  # its refcount (exe .data)

CASE = {
    'name': 'IcewindCProjectileTargetMap::IcewindCProjectileTargetMap',
    'short': 'G9 PROBE: VC6 eager 2-node _Tree seed + stale-stack stores '
             'vs ours eager 1-node compat map -- expected DIFF by gate '
             'design; its DIFF reverts Batch 29/30 (G9-STL) to SKIP',
    'exe': 0x55ACC0,
    'ours': ('map', '??0IcewindCProjectileTargetMap@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileTargetMap',
    'this_size': 0x34,
    'members': (),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'new': EXE_NEW,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'lock': EXE_LOCK,
        'lockd': EXE_LOCKD,
        'del': EXE_DEL,
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    # plant the exe's object size on BOTH sides so the 'this' buffers
    # are the same length and the compare is content-level.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    # operator new on BOTH sides (exe 0x7FC95B, ours ??2@YAPAXI@Z via
    # ILT 0x40873d), same bump allocator, same record key; exe 2 news
    # vs ours 1 -> inline_ok (c4297c0 rule).
    m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': a('new'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'action': 'bump_new', 'inline_ok': True})

    if side == 'orig':
        # exe-only callees, one-sided inline_ok (docstring).
        m.add_stub({'name': '_Lockit::_Lockit', 'kind': 'code',
                    'addr': a('lock'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
        m.add_stub({'name': '_Lockit::~_Lockit', 'kind': 'code',
                    'addr': a('lockd'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': a('del'), 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'action': 'free', 'inline_ok': True})
        # singleton fixture (setup, not recorded): fresh = nil/refcount
        # zero, warm = planted node + refcount 1.
        if inp['warm']:
            node = blk_alloc(0x1c)
            m.uc.mem_write(node, bytes(0x1c))
            m.uc.mem_write(NIL_GLOBAL, struct.pack('<I', node))
            m.uc.mem_write(NIL_REFCNT, struct.pack('<I', 1))
        else:
            m.uc.mem_write(NIL_GLOBAL, struct.pack('<I', 0))
            m.uc.mem_write(NIL_REFCNT, struct.pack('<I', 0))
    return m


SETS = {
    # nil==0 / refcount==0: the ctor initializes the singleton.
    'fresh': dict(warm=0),
    # nil planted / refcount 1: the ctor reuses the singleton.
    'warm': dict(warm=1),
}
