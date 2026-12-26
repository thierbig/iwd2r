"""CASE 0x5995A0 CDungeonMaster::CDungeonMaster() (ours
??0CDungeonMaster@@QAE@XZ, src/CDungeonMaster.cpp:8 -- the one-liner
ctor `SetVideoMode(0)` marked #binary-identical; CDungeonMaster adds no
data members over CBaldurEngine, sizeof 0x106 per the CBaldurEngine.h
static_assert).

exe body 0x5995a0-0x5995ea vs ours 0x4bd110-0x4bd159: SAME three-step
shape -- (1) call the base CBaldurEngine ctor (exe call 0x4277c0 / ours
call ILT 0x41dc23 -> ??0CBaldurEngine@@QAE@XZ 0x490e80, thiscall, no
stack args, this in ecx); (2) store the most-derived vftable (exe
mov [esi],0x851750 / ours mov [esi],0xc4e2dc = ??_7CDungeonMaster@@6B@,
AFTER the base ctor -- the classic MSVC most-derived ordering);
(3) SetVideoMode(0) (exe push 0 / mov ecx,esi / call 0x7b54d0 / ours
push 0 / mov ecx,esi / call ILT 0x41b43c -> ?SetVideoMode@CWarp@@QAEHH@Z
0x84d910) -- the SAME inherited CWarp::SetVideoMode both sides (exe
0x7b54d0 and ours 0x84d910 read arg [esp+4], read old m_pVideo [esi+4],
build a CVideo at g_pChitin+0x7ea, store [esi+4]); tail mov eax,esi
(ctor returns this) on both sides.  Frame traffic differs (exe plain
SEH fs:[0] swap vs ours ebp+SEH+security-cookie frame) -- stream
traffic, waived by the stub boundary.

Compared stub pairs (the two callees; the ctor's OWN instructions --
vftable store + SetVideoMode(0) call + return-this -- run for real):
- 'base' CBaldurEngine::CBaldurEngine  exe 0x4277C0  ours 0x490e80
  thiscall nargs 0 pop 0; the per-side ret is EXERCISED by set
  'ctor-rets' (rets [this]) to prove the caller ignores eax on both
  sides (next instruction overwrites it with the vftable store).
- 'svm' CWarp::SetVideoMode(int)  exe 0x7B54D0  ours 0x84d910
  thiscall nargs 1 pop 4; arg0 (the pushed 0) is compared, pinning the
  constant; stubbing it skips the CVideo construction and the
  g_pChitin deref inside the callee (this row verifies the CTOR's
  shape, not SetVideoMode itself -- 0x7B54D0 is a whole separate
  function on both sides).

CASE['vptr_norm'] = True: each side stores its OWN image's vftable
pointer into this+0; norm zeroes own-image pointer stores in this so
the comparison asks "was the most-derived vptr stored at +0, AFTER the
base ctor call", not "is it the same address".

Sets: ctor (both callees ret 0) / ctor-rets (base ctor rets this,
SetVideoMode rets 1 -- both returns must be ignored: EQUAL proves the
caller neither reads eax before the vftable store nor after).
"""
import struct

CASE = {
    'name': 'CDungeonMaster::CDungeonMaster',
    'short': 'DmCtor',
    'exe': 0x5995A0,
    'ours': ('map', '??0CDungeonMaster@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CDungeonMaster',
    'this_size': 0x106,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'vptr_norm': True,
    'image': [],
    'extra': {
        'base': 0x4277C0,
        'base_ours': ('map', '??0CBaldurEngine@@QAE@XZ'),
        'svm': 0x7B54D0,
        'svm_ours': ('map', '?SetVideoMode@CWarp@@QAEHH@Z'),
    },
}

SETS = {
    'ctor': {},
    'ctor-rets': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc, BLK_LO, BLK_PTR

    # per-SIDE cursor reset (the c786E50 precedent): pins the scripted
    # 'rets' this-pointer at the same token both sides -- run.py resets
    # per SET only, and this is the first (only) blk allocation.
    BLK_PTR[0] = BLK_LO

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    orig = side == 'orig'

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs['orig' if orig else 'ours'],
                'thiscall', this, CASE['this_size'], [])

    base_ret = this if inp.get('rets') else 0
    svm_ret = 1 if inp.get('rets') else 0
    m.add_stub({'name': 'base', 'kind': 'code', 'addr': a('base'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [base_ret]})
    m.add_stub({'name': 'svm', 'kind': 'code', 'addr': a('svm'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'rets': [svm_ret]})

    return m
