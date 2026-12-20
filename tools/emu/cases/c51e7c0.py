"""0x51E7C0 CPathSearch::GetPath(SHORT* nSteps)

exe 0x51E7C0 (thiscall, ecx=this, arg [esp+0xC]=nSteps, ret 0x4):

- null-nSteps assert: `test edi,edi; jne 0x51e7e4` else UtilAssert
  (0x3C3, 0x8AC644, 0x8AC9BC, nSteps) at 0x51E7DC (line 963), add esp
  0x10 then falls through.
- `mov WORD PTR [edi],0x0` at 0x51E7E6 (*nSteps = 0 first).
- compaction loop 0x51E7EB-0x51E80E: while dx < m_nPathNodes
  (WORD [esi+0x14]): node = m_pathBegin [esi+0x10][ecx*4];
  `cmp ecx,0xffffffff` skip at 0x51E7FB; else m_pathBegin[(*nSteps)]
  = node (movsx WORD [edi] -> ebp, store [eax+ebp*4] 0x51E803,
  `inc WORD PTR [edi]` 0x51E806) -- -1 holes drop, order preserved.
- tail 0x51E811-0x51E822: eax = m_pathBegin (the RETURNED pointer,
  loaded before the reset), then m_pathBegin = NULL (0x51E815),
  m_nPathNodes = 0 (0x51E81C), m_pathCurrent = -1
  (`mov WORD PTR [esi+0x16],0xffff` 0x51E822). `ret 0x4`.

ours (src/CPathSearch.cpp:794) expresses the same body with the same
member set (m_pathBegin / m_nPathNodes / m_pathCurrent via ctx['off']).
Sets drive: the assert arm (noreturn both sides -- verdict is the
termination tuple, so returns 'ptr' is safe there), empty list (only
*nSteps=0 + reset stores), hole-free compaction, holes compacting
in place ([-1,20,-1,40] -> [20,40,-1,40], nSteps 2), all-holes
(nSteps stays 0, array bytes untouched), and a preset *nSteps value
to pin the zero-store ordering. Returns 'ptr': EAX is the released
m_pathBegin block, one shared blk_alloc address on both sides.
"""
import struct


CASE = {
    'name': 'CPathSearch::GetPath',
    'short': 'PathSearch::GetPath',
    'exe': 0x51E7C0,
    'ours': ('map', '?GetPath@CPathSearch@@QAEPAHPAF@Z'),
    'convention': 'thiscall',
    'this_class': 'CPathSearch',
    'this_size': 0x18,
    'members': ('m_pathBegin', 'm_nPathNodes', 'm_pathCurrent'),
    'field_mapped': False,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'ptr',
}

# per set: (path array seed (4 slots), m_nPathNodes, *nSteps init,
# m_pathCurrent init)
PATHS = {
    's2-empty-n0': ([7, 0, 0, 0], 0, 5, 3),
    's3-no-holes': ([10, 20, 30, 0], 3, 0, 3),
    's4-holes-compaction': ([-1, 20, -1, 40], 4, 0, 3),
    's5-all-holes': ([-1, -1, 0, 0], 2, 0, 3),
    's6-nsteps-preset': ([1, 2, 0, 0], 2, 99, 3),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]

    arr = blk_alloc(16)          # LONG[4] path node array
    out = blk_alloc(2)           # the SHORT *nSteps buffer
    ncell = blk_alloc(4)         # staging cell whose CONTENT is pushed

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSteps', ncell, 4, 'val')])
    m.set_arg('nSteps', 0,
              struct.pack('<I', 0 if inp.get('nullsteps') else out))

    vals, n, nsteps0, cur0 = PATHS[inp['set']]
    for i, v in enumerate(vals):
        m.uc.mem_write(arr + 4 * i, struct.pack('<i', v))
    m.uc.mem_write(out, struct.pack('<h', nsteps0))

    # this-side path state (offsets via ctx['off'])
    m.uc.mem_write(this + off['m_pathBegin'], struct.pack('<I', arr))
    m.uc.mem_write(this + off['m_nPathNodes'], struct.pack('<h', n))
    m.uc.mem_write(this + off['m_pathCurrent'], struct.pack('<h', cur0))

    if inp.get('asserting'):
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['assert_orig' if side == 'orig'
                                  else 'assert_ours'],
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                    'arg_masks': [0, 0, 0, None]})
    return m


SETS = {
    # NULL nSteps -> UTIL_ASSERT(963) noreturn on both sides
    's1-null-nsteps-assert': dict(nullsteps=1, asserting=1,
                                  set='s3-no-holes'),
    # m_nPathNodes == 0: only *nSteps=0 + the three reset stores
    's2-empty-n0': dict(set='s2-empty-n0'),
    # hole-free path: compaction copies onto itself, nSteps = n
    's3-no-holes': dict(set='s3-no-holes'),
    # [-1,20,-1,40] -> [20,40,-1,40], nSteps 2 (holes drop, order kept)
    's4-holes-compaction': dict(set='s4-holes-compaction'),
    # all holes: nSteps stays 0, array bytes never rewritten
    's5-all-holes': dict(set='s5-all-holes'),
    # *nSteps preset to 99 -> zeroed at 0x51E7E6 BEFORE the loop (final 2)
    's6-nsteps-preset': dict(set='s6-nsteps-preset'),
}
