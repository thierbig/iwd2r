"""CASE 0x45F580 CMessageStartScroll::~CMessageStartScroll() -> void

(ours ??1CMessageStartScroll@@UAE@XZ, thiscall, no args, plain ret; body is
compiler-generated member teardown.)

EXE TRACE (parity annotate.py 0x45f580..0x45f5c8):
  mov dword ptr [esi],0x847b40   vptr reset to the CMessage base vtable
  lea ecx,[esi+0xc]        @0x45f59d   receiver = m_sAreaString (CString@0xC)
  call 0x7fcc1a                  CString_Destruct (exe leaf)
  ret                      @0x45f5c2

OURS: implicit dtor runs ~CString on m_sAreaString (CString at 0xC; the
CPoint/POD tail at 0x10.. has no dtor). Same single teardown, same receiver.

FIXTURE: the leaf ~CString is stubbed on BOTH sides under the same name
(exe 0x7fcc1a / ours ('map','??1CString@@QAE@XZ')), plain ret, nargs 0,
pop 0, inline_ok -- the teardown compares as one 1-vs-1 call stream with
matching receivers; everything else runs real. The vptr reset is normalized
(vptr_norm). The this block is zeroed by blk_alloc, so a spurious store on
either side still DIFFs.

CHECK REACH: exactly one stub call per side, receiver this+0xC on both.
"""
CASE = {
    'name': 'CMessageStartScroll::~CMessageStartScroll',
    'short': 'dtor: ~CString on m_sAreaString at this+0xC, vptr reset',
    'exe': 0x45F580,
    'ours': ('map', '??1CMessageStartScroll@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageStartScroll',
    'this_size': 0x24,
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
