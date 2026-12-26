"""0x6C2FD0 CGameAnimationTypeMonsterAnkheg::CalculateFxRect.

Ours src/CGameAnimationTypeMonsterAnkheg.cpp:211 (assert line 15563):
assert m_currentVidCell != NULL && m_currentVidCellHole != NULL; body
centre -> ptReference/charCenter; body frame; hole centre; per-axis max of
hole and reference; frame widened by ptReference - ptChar (exe 0x6C3062: sub char, add to frame,
so a higher hole grows the body frame); SetRect; hole frame; right/bottom max
with hole frame + ptReference - ptHole.  m_bAboveGround (+0xE56) is NOT read
by either side's body (the survey note's above-ground gate is not in the
binary).  Finding: the port had `ptChar - ptReference` (opposite sign),
caught by s01-typical and fixed in src/CGameAnimationTypeMonsterAnkheg.cpp.  Fields: m_currentVidCell +0x402,
m_currentVidCellHole +0x92A.

Fixture (c6c5fb0 shape with body+holes): fake cell blocks, getters stubbed
both sides keyed by ECX via ret_by_ecx; SetRect exe IAT 0x8474CC (ours
inlines four stores); both assert arms (body-null and hole-null) drive
UTIL_ASSERT noreturn stubs on both sides with masked args.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterAnkheg::CalculateFxRect',
    'short': 'Ankheg::CalculateFxRect',
    'exe': 0x6C2FD0,
    'ours': '?CalculateFxRect@CGameAnimationTypeMonsterAnkheg@@UAEXAAVCRect@@AAVCPoint@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterAnkheg',
    'this_size': 0xE60,
    'members': ('m_currentVidCell', 'm_currentVidCellHole'),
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

THIS_SIZE = 0xE60


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    body = blk_alloc(0x40)
    hole = blk_alloc(0x40)
    pz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rFx', rfx, 16, 'ref'), ('ptReference', ptref, 8, 'ref'),
                 ('posZ', pz, 4, 'val')])
    m.set_arg('rFx', 0, b'\xCC' * 16)
    m.set_arg('ptReference', 0, b'\xCC' * 8)
    m.set_arg('posZ', 0, struct.pack('<i', inp.get('posz', 0)))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp.get('gate_null') else body))
    m.set_this(off['m_currentVidCellHole'],
               struct.pack('<I', 0 if inp.get('hole_null') else hole))
    bc, hc = inp['center'], inp['hcenter']
    bf, hf = inp['frame'], inp['hframe']

    def pt(x, y):
        return {'ret': 1, 'writes': [(0, [x, y])]}

    def sz(w, h):
        return {'ret': 1, 'writes': [(0, [w, h])]}

    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: pt(*bc), hole: pt(*hc)},
                'default': pt(0, 0)})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: sz(*bf), hole: sz(*hf)},
                'default': sz(0, 0)})
    if side == 'orig':
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': addrs['setrect_orig'],
                    'conv': 'cdecl', 'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    return m


SETS = {
    's01-typical': dict(center=(64, 48), frame=(128, 96),
                        hcenter=(90, 70), hframe=(100, 80)),
    's02-hole-below': dict(center=(64, 48), frame=(128, 96),
                           hcenter=(30, 20), hframe=(40, 30)),
    's03-hole-equal': dict(center=(64, 48), frame=(128, 96),
                           hcenter=(64, 48), hframe=(128, 96)),
    's04-negatives': dict(center=(-10, -20), frame=(-128, -96),
                          hcenter=(-40, -25), hframe=(-100, -80)),
    's05-edge': dict(center=(0x7FFFFFFF, 0x7FFFFFFF), frame=(0x7FFFFFFF, 0x7FFFFFFF),
                     hcenter=(0x7FFFFFFF, -0x7FFFFFFF),
                     hframe=(0x7FFFFFFF, 0x7FFFFFFF)),
    's06-body-null': dict(center=(1, 2), frame=(3, 4), hcenter=(5, 6),
                          hframe=(7, 8), gate_null=1),
    's07-hole-null': dict(center=(1, 2), frame=(3, 4), hcenter=(5, 6),
                          hframe=(7, 8), hole_null=1),
}
