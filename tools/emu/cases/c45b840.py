"""CASE 0x45B840 CMessageSetLastObject::~CMessageSetLastObject() -> void

(ours ??1CMessageSetLastObject@@UAE@XZ, thiscall, no args, plain ret; body is
compiler-generated member teardown.)

EXE TRACE (parity annotate.py 0x45b840..0x45b890):
  mov esi,[esp+4]; mov dword ptr [esi],0x847b40   vptr reset to the CMessage
                                                  base vtable
  lea ecx,[esi+0xc]                        @0x45b868   receiver = m_lAttacker
                                                           (CAIObjectType@0xC,
                                                            CString at +0)
  call 0x7fcc1a                                 CString_Destruct (exe leaf)
  ret                                      @0x45b882

OURS: implicit dtor -> real ??1CAIObjectType@@QAE@XZ (unstubbed) whose body
runs ~CString on CAIObjectType+0 (its only nontrivial member). Same single
teardown, same receiver.

FIXTURE: the leaf ~CString is stubbed on BOTH sides under the same name
(exe 0x7fcc1a / ours ('map','??1CString@@QAE@XZ')), plain ret, nargs 0,
pop 0, inline_ok -- the teardown compares as one 1-vs-1 call stream with
matching receivers; everything else runs real. The vptr reset is normalized
(vptr_norm). The this block is zeroed by blk_alloc, so a spurious store on
either side still DIFFs; POD-tail fills are invisible (0 to 0) on both sides
alike.

CHECK REACH: exactly one stub call per side, receiver this+0xC on both.
"""
CASE = {
    'name': 'CMessageSetLastObject::~CMessageSetLastObject',
    'short': 'dtor: ~CString on m_lAttacker (CAIObjectType+0) at this+0xC, vptr reset',
    'exe': 0x45B840,
    'ours': ('map', '??1CMessageSetLastObject@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastObject',
    'this_size': 0x4C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'dtor_orig': 0x7FCC1A,                       # exe CString_Destruct
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    which = 'orig' if side == 'orig' else 'ours'
    m.add_stub({'name': 'CString::dtor', 'addr': addrs['dtor_' + which],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'inline_ok': True})
    return m


SETS = {'plain': dict()}
