"""emu case 0x537010 std::set<LONG>::_Tree ctor (type-210 carrier).

EXPECTED-DIFF clone of the c55acc0 G9 PROBE (survey-emu-needstate gate,
G9-STL batch): this case is EXPECTED TO DIFF and its DIFF is the same
sanctioned evidence that the G9-STL group stays SKIP for this row.  The
exe ctor (0x537010, fresh listing) stores the two 1-byte ctor arguments
(comparator/allocator, [esp+4]/[esp+8] low bytes) to this+0/+1, then
eagerly runs the VC6 shared-_Nil machinery: operator new 0x7FC95B (0x14
bytes), _Lockit 0x7F9A11, the singleton check on image globals
ds:0x8D48B4 (nil pointer) / ds:0x8D48B0 (refcount inc; on the warm path
the just-newed node goes to conditional operator delete 0x7FC984),
_Lockit::~ 0x7F9AAD, then a SECOND new 0x7FC95B for the tree header
stored at this+4 with size 0 at this+0xC, self-wired ([eax]=eax,
[eax+8]=eax).  ours' compiled ctor (??0?$_Tree@V?$_Tset_traits@H...,
CDerivedStats.obj) has no singleton, no locks, no image globals: one
operator new node self-wired as {left=right=parent=self, WORD +0xC
0x101}, head at this+0 and size at this+4.

That layout divergence (exe own-region 16 bytes head@+4/size@+0xC vs
ours 8 bytes head@+0/size@+4, plus the exe-only _Nil image-global writes)
is unbridgeable and lives in the state compare -- same verdict on both
sets, which is the point (c55acc0 docstring for the full G9 rationale).

The stubs keep both sides runnable, nothing more: operator new on BOTH
sides through the shared bump allocator (action bump_new; exe news twice
per run, ours once -> counts differ, inline_ok per the c4297c0 rule);
the exe-only _Lockit guard pair and conditional delete one-sided
inline_ok.  The singleton fixture zeroes/plants {0x8D48B0, 0x8D48B4} per
set so both branches of the singleton check (`cmp ds:0x8d48b4,ebx`,
listing 0x53704d) are driven.

No evidence file is written for this case: like c55acc0 its value is the
DIFF record, and the sweep (evidence-backed trace rows only) never sees
it.
"""

import struct

EXE_NEW = 0x7FC95B     # static-CRT operator new (cdecl)
EXE_LOCK = 0x7F9A11    # _Lockit::_Lockit
EXE_LOCKD = 0x7F9AAD   # _Lockit::~_Lockit
EXE_DEL = 0x7FC984     # operator delete (conditional singleton free)
NIL_GLOBAL = 0x8D48B4  # VC6 _Tree _Nil pointer (exe .data, set<LONG>)
NIL_REFCNT = 0x8D48B0  # its refcount (exe .data)

CASE = {
    'name': 'std::set<LONG>::_Tree ctor',
    'short': 'G9 PROBE clone: VC6 eager 2-new _Nil + header seed vs ours '
             'eager 1-node set -- expected DIFF by gate design (c55acc0)',
    'exe': 0x537010,
    'ours': ('map',
             '??0?$_Tree@V?$_Tset_traits@HU?$less@H@std@@V?$allocator@H@2@'
             '$0A@@std@@@std@@QAE@ABU?$less@H@1@@Z'),
    'convention': 'thiscall',
    'this_class': 'std::set<LONG>',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'new': EXE_NEW,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'lock': EXE_LOCK,
        'lockd': EXE_LOCKD,
        'del': EXE_DEL,
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    # plant the exe's object size on BOTH sides so the 'this' buffers
    # are the same length and the compare is content-level.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # the ctor takes the comparator and allocator BY REFERENCE (exe reads
    # the low bytes at [esp+4]/[esp+8], listings 0x537021/0x53701d; ours
    # takes the const less& only).
    pr = blk_alloc(1)
    alloc = blk_alloc(1)
    # both sides declare BOTH 1-byte ref args so the 'arg:' state keys
    # match: the exe reads both ([esp+4]->this+1, [esp+8]->this+0,
    # listings 0x53701d/0x537021), ours reads only the first (its ctor
    # takes the const less& alone; the extra slot is never read).
    args = [('pr', pr, 1, 'ref'), ('alloc', alloc, 1, 'ref')]
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, args)
    m.uc.mem_write(pr, bytes([inp['pr'] & 0xFF]))

    # operator new on BOTH sides, same bump allocator, same record key;
    # exe 2 news vs ours 1 -> inline_ok (c4297c0 rule).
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
            node = blk_alloc(0x14)
            m.uc.mem_write(node, bytes(0x14))
            m.uc.mem_write(NIL_GLOBAL, struct.pack('<I', node))
            m.uc.mem_write(NIL_REFCNT, struct.pack('<I', 1))
        else:
            m.uc.mem_write(NIL_GLOBAL, struct.pack('<I', 0))
            m.uc.mem_write(NIL_REFCNT, struct.pack('<I', 0))
    return m


SETS = {
    # nil==0 / refcount==0: the ctor initializes the singleton.
    'fresh': dict(warm=0, pr=0),
    # nil planted / refcount 1: the ctor reuses the singleton.
    'warm': dict(warm=1, pr=0),
    # the comparator byte is a real ctor argument on both sides
    'fresh-pr': dict(warm=0, pr=0x7F),
}
