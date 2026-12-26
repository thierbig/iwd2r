"""0x51C330 CGameObject84D624::~CGameObject84D624()

Evidence docs/evidence/51C330.md.  Exe body 0x51C330..0x51C3CF (plain
ret).  Stores the subject vptr (0x84D624), walks m_particleList from the
head pointer [this+0x76] deleting each non-NULL particle (CParticle's
empty dtor 0x799CA0 -- linker-shared with an empty CBaldurEngine
function -- then cdecl operator delete 0x7FC984), runs the real MFC
CObList::RemoveAll 0x7FB278 (zeroes head/tail/count/pNodeFree and frees
the node block arena through 0x7FB7C8), then the real CObList dtor
0x7FB298 (EH frame, list vptr 0x85F9A0, RemoveAll again), and the
inlined CGameObject base dtor: vptr 0x8486B0, direct
CGameObject::RemoveFromArea 0x4C7F60, CString dtor 0x7FCC1A on m_name
(+0x20).

Ours (compiled dtor ??1CGameObject84D624@@UAE@XZ, disassembled): same
inline particle walk (data at node+8, next at node+0), but the empty
CParticle dtor is optimized away and deletes go through the sized
operator delete ??3@YAXPAXI@Z (0x2E per particle, 0xC per node); the
compat CList has no MFC block arena, so RemoveAll is inlined as an
individual node-free walk + zeroing, and the list dtor is two inlined
levels (vptr stores 0xC498A8/0xC49894, walks already empty); the base
dtor is tail-jumped and likewise stores its vptr, calls RemoveFromArea
devirtualized-direct and destructs m_name at +0x20 -- same shape as the
exe's inlined tail.

Fixture/stubs: nodes planted off the m_particleList member with the
node layout both compiled bodies read (pNext+0, pPrev+4, data+8; head
list+4, tail +8, count +0xC -- verified identical in both bodies), one
0x30 particle block per non-NULL entry.  Deletion stubs are no-ops with
inline_ok on both sides (per-side arity differs: exe plain cdecl
operator delete, ours sized cdecl; compat MFC frees nodes individually
where the exe's arena covers them), so no heap block is freed on either
side and the comparison is the list/header state.  The arena-free
helper 0x7FB7C8 is stubbed exe-only (compat has no arena -- the
m_pBlocks pointer is zero and unvisited).  RemoveFromArea and the
CString dtor are compared no-op stubs on both sides (both devirtualized
direct calls in the compiled base-dtor tails).  Per-image vtable fills
are normalized (vptr_norm).  Expected EQUAL(state).

MEASURED (oracle emu, 2026-12-20): see docs/evidence/51C330.md.
"""

import struct

CASE = {
    'name': 'CGameObject84D624::~CGameObject84D624',
    'short': 'CGameObject84D624::~CGameObject84D624',
    'exe': 0x51C330,
    'ours': ('map', '??1CGameObject84D624@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject84D624',
    'this_size': 0xD0,
    'members': ('m_objectType', 'm_pos', 'm_posZ', 'm_pArea',
                'm_posVertList', 'm_listType', 'm_id', 'm_pVidMode',
                'm_particleList', 'm_rgbColors', 'm_nFadeHeights',
                'm_rBounding', 'm_wType', 'm_nPuff', 'm_nPuffs',
                'm_ptSource', 'm_nGravity'),
    'field_mapped': True,
    # both dtors store their own image's vtable (subject vptr at +0, the
    # base-class vptr at +0 mid-body, and the two list-level vptrs at the
    # +0x72 subobject) -- normalize the per-image vtable fill
    'vptr_norm': True,
    'extra': {
        'pdtor_orig': 0x799CA0,
        'pdtor_ours': ('map?', '??1CParticle@@QAE@XZ'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'arena_orig': 0x7FB7C8,
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'cstr_orig': 0x7FCC1A,
        'cstr_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # plant the particle list: one 0xC node per entry (pNext+0, pPrev+4,
    # data+8 as both compiled bodies read it), one 0x30 particle block
    # per non-NULL data slot; head/tail/count into the member (list+4,
    # +8, +0xC -- the MFC and compat list headers agree, and both
    # compiled bodies hardcode these same slots)
    data = inp['data']
    parts = {i: blk_alloc(0x30) for i, d in enumerate(data) if d == 'P'}
    nodes = [blk_alloc(0xC) for _ in data]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node, pack('<III', nxt, prv, parts.get(i, 0)))
    lst = off['m_particleList']
    if nodes:
        m.set_this(lst + 4, pack('<I', nodes[0]))
        m.set_this(lst + 8, pack('<I', nodes[-1]))
    m.set_this(lst + 0xC, pack('<I', len(data)))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # CParticle's empty dtor: real exe call, optimized away on ours --
    # one-sided normalization hook
    stub('CParticle::~CParticle', addrs['pdtor_' + side], 'thiscall',
         0, 0, inline_ok=True, default={'ret': 0})
    # delete: exe plain cdecl operator delete (1 arg), ours sized cdecl
    # (2 args, size first at [esp+4] after the pointer) -- per-side
    # arity, no-op on both so no planted block is freed on either side
    stub('operator delete', addrs['del_' + side], 'cdecl', 1 if side == 'orig' else 2,
         0, inline_ok=True, arg_masks=[0] if side == 'orig' else [0, None],
         default={'ret': 0})
    if side == 'orig':
        # MFC block-arena free: compat CList has no arena (m_pBlocks is
        # 0 and never visited) -- exe-only normalization hook
        stub('CObList arena free', addrs['arena_orig'], 'thiscall',
             0, 0, inline_ok=True, default={'ret': 0})
    stub('CGameObject::RemoveFromArea', addrs['rfa_' + side], 'thiscall',
         0, 0, default={'ret': 0})
    stub('CString::~CString', addrs['cstr_' + side], 'thiscall',
         0, 0, default={'ret': 0})
    return m


def _s(name, data):
    return dict(name=name, data=data)


SETS = {
    # empty list: both walks skipped, RemoveAll zeroes an empty header
    's01-empty': _s('empty', []),
    # single particle
    's02-one': _s('one', ['P']),
    # three particles: multi-node walk, delete order along the chain
    's03-three': _s('three', ['P', 'P', 'P']),
    # NULL particle mid-chain: both bodies test the data pointer and
    # skip the delete but keep walking
    's04-null-mid': _s('nullmid', ['P', None, 'P']),
}
