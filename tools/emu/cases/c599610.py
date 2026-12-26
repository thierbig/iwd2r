"""CASE 0x599610 CDungeonMaster::~CDungeonMaster() (ours
??1CDungeonMaster@@UAE@XZ, src/CDungeonMaster.cpp:10 -- the empty-body
dtor; CDungeonMaster adds no data members, so everything below is
compiler-supplied teardown).

exe body 0x599610-0x599661 vs ours 0x4bd180-0x4bd194: SAME three-step
shape -- (1) store the CDungeonMaster vftable (exe mov [esi],0x851750 /
ours mov [esi],0xc4e2dc = ??_7CDungeonMaster@@6B@); (2) destroy the
CBaldurEngine member at +0x30, m_cUIManager (exe lea ecx,[esi+0x30] /
call 0x4d3ab0, ours lea ecx,[esi+0x30] / call ILT 0x4053e9 ->
??1CUIManager@@QAE@XZ 0x812510); (3) the full base teardown entry (exe
mov ecx,esi / call 0x7b5480, ours mov ecx,esi / jmp 0x40c7f7 ->
??1CWarp@@UAE@XZ 0x84d560).  exe 0x7b5480 and ours 0x84d560 read as the
SAME function: store the CWarp vftable (exe 0x85e710 / ours 0xc7e270),
then walk+free the lTimers node list at CWarp+0xC (exe lea esi,[ecx+0xc]
/ ours loop over [edi+0x10] nodes, node size 0xc pushed to the delete).
Both compilers folded ~CBaldurEngine (no surviving cleanup of its own
beyond the m_cUIManager dtor the most-derived dtor emits) and hand the
chain straight to ~CWarp; ours reaches it by tail-jmp where the exe
calls -- the stub hooks the shared target, so the shape matches.

Compared stub pairs (both callees; the dtor's OWN instructions --
vftable store + the two teardown calls -- run for real):
- 'mdtor' CUIManager::~CUIManager  exe 0x4D3AB0  ours 0x812510
  thiscall nargs 0 pop 0; arg0 = this+0x30 compared (normalizes to
  'blk+0x30' on both sides, pinning the m_cUIManager offset 0x30 the
  CBaldurEngine.h static_assert cites).
- 'bdtor' CWarp::~CWarp  exe 0x7B5480  ours 0x84d560
  thiscall nargs 0 pop 0; arg0 = this compared.  Stubbed at the real
  ~CWarp bodies, so the lTimers teardown and the g_pChitin derefs
  inside are out of scope for this row (this row verifies the DTOR's
  shape; ~CWarp is a whole separate function on both sides).

CASE['vptr_norm'] = True: each side stores its OWN image's vftable
pointer at this+0; the comparison asks "was the most-derived vptr
restored at +0 first", not "is it the same address".  Frame traffic
(exe push -1/handler SEH frame vs ours none) is stack writes, dropped
by the verdict lanes.

Sets: dtor -- the empty body has no inputs, so one set covers the
whole behavior space: stream mdtor(this+0x30) then bdtor(this).
"""
import struct

CASE = {
    'name': 'CDungeonMaster::~CDungeonMaster',
    'short': 'DmDtor',
    'exe': 0x599610,
    'ours': ('map', '??1CDungeonMaster@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CDungeonMaster',
    'this_size': 0x106,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'image': [],
    'extra': {
        'mdtor': 0x4D3AB0,
        'mdtor_ours': ('map', '??1CUIManager@@QAE@XZ'),
        'bdtor': 0x7B5480,
        'bdtor_ours': ('map', '??1CWarp@@UAE@XZ'),
    },
}

SETS = {
    'dtor': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc, BLK_LO, BLK_PTR

    # per-SIDE cursor reset (the c786E50 precedent): pins the mdtor arg
    # (this+0x30) at the same blk+X both sides -- run.py resets per SET only.
    BLK_PTR[0] = BLK_LO

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    orig = side == 'orig'

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs['orig' if orig else 'ours'],
                'thiscall', this, CASE['this_size'], [])

    m.add_stub({'name': 'mdtor', 'kind': 'code', 'addr': a('mdtor'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'bdtor', 'kind': 'code', 'addr': a('bdtor'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})

    return m
