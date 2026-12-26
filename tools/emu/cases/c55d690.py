"""0x55d690 CGameAnimationType84EEB8::CalculateFxRect.

Ours src/CGameAnimationType84EEB8.cpp:105 (assert line 157).  The body is
step-for-step CGameAnimationTypeEffect::CalculateFxRect 0x6A3280 with its
own assert file/line; vanilla kept both symbols identical.  Fields
m_currentVidCell +0x3FE and m_currentVidCellShadow +0x402.  First-run
evidence 55D690.md was read-only (tests/test_visual_projectiles.cpp), now
measured by this case.

Fixture (c6c5fb0 shape): fake body and shadow CVidCell blocks; the two
CVidCell getters are stubbed by map name/address and keyed by ECX via
ret_by_ecx so the two receivers return distinct centre/frame pairs.  The
shadow pointer is planted per side through ctx['off']; shadow-null drives
the simple arm, shadow-present drives the max/posZ paths.  SetRect is the
exe IAT 0x8474CC (ours inlines four stores); gate-null drives the entry
UTIL_ASSERT (noreturn, masked args).
"""

import struct

CASE = {
    'name': 'CGameAnimationType84EEB8::CalculateFxRect',
    'short': '84EEB8::CalculateFxRect',
    'exe': 0x55d690,
    'ours': '?CalculateFxRect@CGameAnimationType84EEB8@@UAEXAAVCRect@@AAVCPoint@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 1664,
    'members': ('m_currentVidCell', 'm_currentVidCellShadow'),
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

THIS_SIZE = 1664


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    body = blk_alloc(0x40)
    shadow = blk_alloc(0x40)
    pz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rFx', rfx, 16, 'ref'), ('ptReference', ptref, 8, 'ref'),
                 ('posZ', pz, 4, 'val')])
    m.set_arg('rFx', 0, b'\xCC' * 16)
    m.set_arg('ptReference', 0, b'\xCC' * 8)
    m.set_arg('posZ', 0, struct.pack('<i', inp.get('posz', 0)))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp.get('gate_null') else body))
    m.set_this(off['m_currentVidCellShadow'],
               struct.pack('<I', 0 if inp.get('shadow_null') else shadow))
    bc, wc = inp['center'], inp['shadow_center']
    bf, wf = inp['frame'], inp['shadow_frame']
    def pt(x, y):
        return {'ret': 1, 'writes': [(0, [x, y])]}

    def sz(w, h):
        return {'ret': 1, 'writes': [(0, [w, h])]}

    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: pt(*bc), shadow: pt(*wc)},
                'default': pt(0, 0)})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: sz(*bf), shadow: sz(*wf)},
                'default': sz(0, 0)})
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
    's01-no-shadow': dict(shadow_null=1, center=(64, 48), frame=(128, 96),
                          shadow_center=(0, 0), shadow_frame=(0, 0), posz=0),
    's02-shadow-typical': dict(center=(64, 48), frame=(128, 96),
                               shadow_center=(90, 70), shadow_frame=(100, 80), posz=3),
    's03-shadow-below': dict(center=(80, 60), frame=(120, 90),
                             shadow_center=(30, 20), shadow_frame=(40, 30), posz=-5),
    's04-shadow-posz': dict(center=(20, 30), frame=(50, 40),
                            shadow_center=(20, 60), shadow_frame=(70, 80), posz=12),
    's05-shadow-negattive': dict(center=(-10, -20), frame=(-60, -40),
                                 shadow_center=(-30, -50), shadow_frame=(-70, -60), posz=-9),
    's06-shadow-edge': dict(center=(0x7FFFFFFF, 0x7FFFFFFF), frame=(1, 1),
                            shadow_center=(0x7FFFFFFF, -0x7FFFFFFF),
                            shadow_frame=(0x7FFFFFFF, 0x7FFFFFFF), posz=1),
    's07-gate-null': dict(center=(1, 2), frame=(3, 4), shadow_center=(5, 6),
                          shadow_frame=(7, 8), gate_null=1),
}
