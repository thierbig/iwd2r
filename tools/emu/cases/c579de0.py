"""0x579DE0 CProjectile850DDC::~CProjectile850DDC -- the complete
destructor, fully inlined in the exe (VC6 inlined both member teardowns).

Vanilla 0x579DE0 (annotate, end 0x579E4F): unconditional
`mov eax,[esi+0x2f6]; push eax; call 0x7fc984 (operator delete)` on the
VC6 std::vector<CPoint> m_puffPoints buffer (+0x2F6 _Myfirst, +0x2FA
_Mylast, +0x2FE _Myend -- VC6 frees the buffer even when it is null,
then zeroes all three), then the VC6 CString m_sPuff release at +0x2E2
(non-null buffer: refcount byte at ptr-1 -- 0 or 0xFF frees it, else
decrement in place), then zeroes +0x2E2/2E6/2EA, and tails into
`mov ecx,esi; call 0x5783e0
(CProjectileSingleTarget::~CProjectileSingleTarget)`; bare ret.

Ours is ??1CProjectile850DDC@@UAE@XZ (src/CProjectileSingleTarget.h:72;
disassembled at RVA 0x2BD110): store own vtable at +0, call the
out-of-line std::vector<CPoint> dtor at this+0x308
(??1?$vector@VCPoint@@... at RVA 0x2BD040: if _Myfirst non-null,
SIZED operator delete ??3@YAXPAXI@Z(_Myfirst, bytes) then zero all
three at +0x308/+0x30C/+0x310 -- same trio-nulling as the exe), call
std::basic_string::_Tidy_deallocate at this+0x2EC for m_sPuff (SSO
mode: re-initializes {_Mysize=0, _Myres=15, buf[0]=0} -- a pure
stdlib-representation residue the exe's CString release never writes),
then tail-jmp to the base dtor.  m_sPuff (exe CString 12 bytes at
0x2E2 / ours 24-byte SSO std::string at 0x2EC) and m_puffPoints (exe
0x2F6 / ours 0x308) are the same two members in different stdlib
representations.

Driving the real teardown with a live vector buffer (set1): the exe
frees it via one unsized delete and nulls its trio; ours walks the real
vector dtor, frees it via one SIZED delete (stubbed under the SAME
name 'operator delete' as the exe's, arg = the same blk address, the
size arg not captured -- the pointer is the observable) and nulls its
trio.  _Tidy_deallocate is stubbed inline_ok on ours only (action
plain, scripted no writes): its call has no exe counterpart (VC6
releases the CString inline) and its SSO re-init writes {_Mysize=0,
_Myres=15, buf[0]=0} are irreconcilable with the exe's zeroed CString
trio -- the write-sequence length therefore still differs and the
verdict is EQUAL(state) on the final this-region (all zeros both
sides, vptr zapped), with the compared calls proving the aligned
free-then-null teardown.  The zeroed-members arm is not drivable as a
set: VC6 frees the NULL buffer unconditionally while MSVC's vector
skips deallocate entirely, so the call sequences can never match
(batch-5 stdlib-representation family).  Base dtor stubbed on both
sides (exe 0x5783E0; ours the map-named
CProjectileSingleTarget::~CProjectileSingleTarget).  vptr_norm;
complete dtor: no flags arg, returns 'void'.

The ours-side fixture offsets resolve LIVE from the build PDB: the
landing literal for m_puffPoints (0x308, docstring drift now +0xC after
the main layout move -- the c509730 rot pattern) left the vector dtor's
_Myfirst guard reading NULL, so the delete arm silently vanished; exe
0x2F6/0x2FA/0x2FE stay frozen listing literals.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile850DDC::~CProjectile850DDC',
    'short': 'CProjectile850DDC::dtor',
    'exe': 0x579DE0,
    'ours': '??1CProjectile850DDC@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectile850DDC',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'base_orig': 0x5783E0,
              'base_ours': ('map', 'CProjectileSingleTarget::~CProjectileSingleTarget'),
              'del_orig': 0x7FC984,
              'dels_ours': ('map', '??3@YAXPAXI@Z'),
              'sdtor_ours': ('map',
                             '?_Tidy_deallocate@?$basic_string@DU?$char_traits@D@std@@'
                             'V?$allocator@D@2@@std@@AAEXXZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    seed = blk_alloc(0x10)                     # one live CPoint buffer
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if side == 'orig':
        m.set_this(0x2F6, struct.pack('<I', seed))          # _Myfirst
        m.set_this(0x2FA, struct.pack('<I', seed))          # _Mylast (unread)
        m.set_this(0x2FE, struct.pack('<I', seed))          # _Myend (unread)
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    else:
        # m_puffPoints resolves LIVE from the build PDB -- the landing
        # literal 0x308 drifted +0xC with the layout move (c509730 rot
        # pattern), so the vector dtor's _Myfirst guard found NULL and
        # skipped the delete.
        import layout
        vec = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                 CASE['this_class'])['m_puffPoints'][0]
        m.set_this(vec, struct.pack('<I', seed))            # _Myfirst
        m.set_this(vec + 4, struct.pack('<I', seed + 8))    # _Mylast (unread)
        m.set_this(vec + 8, struct.pack('<I', seed + 8))    # _Myend: size 8
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
        # ours-only, inline_ok: the SSO re-init body is replaced (no
        # writes) and the call itself is excluded from comparison.
        m.add_stub({'name': 'std::basic_string::_Tidy_deallocate (ours-only SSO re-init)',
                    'kind': 'code', 'addr': addrs['sdtor_ours'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 0,
                    'action': 'plain', 'inline_ok': True})
    m.add_stub({'name': 'CProjectileSingleTarget::~CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 0})
    return m


SETS = {
    'set1-live-vector-buffer': dict(),
}
