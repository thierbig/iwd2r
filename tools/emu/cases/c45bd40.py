"""CASE 0x45BD40 CMessageInsertAction::~CMessageInsertAction() -> void

(ours ??1CMessageInsertAction@@UAE@XZ, thiscall, no args, plain ret; body is
compiler-generated member teardown.)

EXE TRACE (parity annotate.py 0x45bd40..0x45bdc4): vptr reset to the CMessage
base vtable, then five CString_Destruct (0x7fcc1a) calls whose receivers walk
m_action (CAIAction@0xC):
  this+0x0E @0x45bd7a, this+0x4A @0x45bd8a, this+0x86 @0x45bd97,
  this+0xCE @0x45bda4, this+0xD2 @0x45bdb1
then vtable store, ret.

OURS: implicit dtor tears down m_action via the real CAIAction teardown,
whose five ~CStrings hit the same offsets -- m_action's layout is
exe-derived: receivers at +2/+0x3E/+0x7A/+0xC2/+0xC6 within CAIAction.

FIXTURE: the leaf ~CString is stubbed on BOTH sides under the same name
(exe 0x7fcc1a / ours ('map','??1CString@@QAE@XZ')), plain ret, nargs 0,
pop 0, inline_ok -- the teardown compares as a 5-vs-5 call stream with
matching receivers; everything else runs real. The vptr reset is normalized
(vptr_norm). The this block is zeroed by blk_alloc, so a spurious store on
either side still DIFFs.

CHECK REACH: exactly five stub calls per side; receivers match pairwise in
order (this+0xE, +0x4A, +0x86, +0xCE, +0xD2).
"""
CASE = {
    'name': 'CMessageInsertAction::~CMessageInsertAction',
    'short': 'dtor: five ~CString teardowns across m_action (CAIAction@0xC)',
    'exe': 0x45BD40,
    'ours': ('map', '??1CMessageInsertAction@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageInsertAction',
    'this_size': 0xD8,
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
