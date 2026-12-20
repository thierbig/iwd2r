"""0x6b5b80 CGameAnimationTypeMonsterMulti::CalculateFxRect.

Ours src/CGameAnimationTypeMonsterMulti.cpp:350 (assert line 10336);
m_currentVidCell +0x402 (points at a CVidCell array), m_nQuadrants BYTE
+0x7F5.  Loop quad=1..n-1 takes per-axis max centres, widens the body frame
by the reference delta, SetRect, then re-reads each cell frame/centre and
widens right/bottom.  Exe stride 0xDA (lea 109*quad*2); our packed CVidCell
has the same 0xDA stride, pinned by the fixture layout.

Fixture: this block with m_currentVidCell planted at the side's live offset
and m_nQuadrants = n; a contiguous CVidCell array block of n*0xDA bytes where
each cell is a stub receiver key.  GetCurrentCenterPoint / GetCurrentFrameSize
are stubbed on both sides and keyed by ECX via ret_by_ecx with per-cell
centre/frame lists; both loops call the getters on cell[quad] (centre twice,
frame once) in the same order on both sides.  SetRect exe IAT 0x8474CC (ours
inlines); gate-null drives the entry UTIL_ASSERT (noreturn, masked args).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::CalculateFxRect',
    'short': 'Multi::CalculateFxRect',
    'exe': 0x6b5b80,
    'ours': '?CalculateFxRect@CGameAnimationTypeMonsterMulti@@UAEXAAVCRect@@AAVCPoint@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterMulti',
    'this_size': 2064,
    'members': ('m_currentVidCell', 'm_nQuadrants'),
    'field_mapped': True,
    'extra': {
              'cp_orig': 0x7AD520,
              'cp_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
              'fs_orig': 0x7AD800,
              'fs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'setrect_orig': 0x8474CC},
    'returns': 'void',
}

THIS_SIZE = 2064
STRIDE = 0xDA


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    pz = blk_alloc(4)
    n = inp['n']
    cells = blk_alloc(max(1, n) * STRIDE + 0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rFx', rfx, 16, 'ref'), ('ptReference', ptref, 8, 'ref'),
                 ('posZ', pz, 4, 'val')])
    m.set_arg('rFx', 0, b'\xCC' * 16)
    m.set_arg('ptReference', 0, b'\xCC' * 8)
    m.set_arg('posZ', 0, struct.pack('<i', inp.get('posz', 0)))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp.get('gate_null') else cells))
    m.set_this(off['m_nQuadrants'], struct.pack('<B', n & 0xFF))
    def pt(x, y):
        return {'ret': 1, 'writes': [(0, [x, y])]}

    def sz(w, h):
        return {'ret': 1, 'writes': [(0, [w, h])]}

    centers = {cells + i * STRIDE: pt(*inp['centers'][i]) for i in range(n)}
    frames = {cells + i * STRIDE: sz(*inp['frames'][i]) for i in range(n)}
    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': centers, 'default': pt(0, 0)})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': frames, 'default': sz(0, 0)})
    if side == 'orig':
        # ours inlines the four stores; inline_ok drops the call entry while
        # the recorded writes still compare (c6c5fb0 precedent).
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': addrs['setrect_orig'],
                    'conv': 'cdecl', 'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    return m


SETS = {
    's01-zero-quads': dict(n=0, centers=(), frames=(), posz=0),
    's02-one-quad': dict(n=1, centers=((64, 48),), frames=((128, 96),), posz=0),
    's03-two-quads': dict(n=2, centers=((64, 48), (90, 70)),
                          frames=((128, 96), (100, 80)), posz=0),
    's04-four-quads': dict(n=4, centers=((64, 48), (90, 70), (30, 20), (-10, -5)),
                           frames=((128, 96), (100, 80), (40, 30), (-20, -10)), posz=4),
    's05-negatives': dict(n=3, centers=((-10, -20), (-30, -40), (-50, -60)),
                          frames=((-64, -48), (-80, -60), (-90, -70)), posz=-3),
    's06-edge': dict(n=3, centers=((0x7FFFFFFF, 0x7FFFFFFF), (0, 0), (-1, -1)),
                     frames=((0x7FFFFFFF, 0x7FFFFFFF), (1, 1), (-1, -1)), posz=1),
    's07-gate-null': dict(n=2, centers=((1, 2), (3, 4)), frames=((5, 6), (7, 8)),
                          gate_null=1),
}
