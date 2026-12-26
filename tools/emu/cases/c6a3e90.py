"""0x6a3e90 CGameAnimationTypeFlying::CalculateFxRect.

Ours src/CGameAnimationTypeFlying.cpp:83 (assert line 1318); m_currentVidCell
at +0x3FE.  109-byte body: assert cell, body GetCurrentCenterPoint -> ptReference,
body GetCurrentFrameSize -> frameSize, CRect::SetRect(0,0,cx,cy). posZ is dead.

Fixture (c6c5fb0 shape): fake CVidCell block; GetCurrentCenterPoint and
GetCurrentFrameSize stubbed on both sides (exe 0x7AD520/0x7AD800, ours map
symbols) writing the set's centre/size into the caller's out-params; CRect
poisoned 0xCC.  SetRect is exe IAT 0x8474CC (ours inlines the same four
stores); gate-null drives the entry UTIL_ASSERT (noreturn stub both sides,
all args masked).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeFlying::CalculateFxRect',
    'short': 'Flying::CalculateFxRect',
    'exe': 0x6a3e90,
    'ours': '?CalculateFxRect@CGameAnimationTypeFlying@@UAEXAAVCRect@@AAVCPoint@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeFlying',
    'this_size': 1312,
    'members': ('m_currentVidCell',),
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

THIS_SIZE = 1312


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    body = blk_alloc(0x40)
    pz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rFx', rfx, 16, 'ref'), ('ptReference', ptref, 8, 'ref'),
                 ('posZ', pz, 4, 'val')])
    m.set_arg('rFx', 0, b'\xCC' * 16)
    m.set_arg('ptReference', 0, b'\xCC' * 8)
    m.set_arg('posZ', 0, struct.pack('<i', inp.get('posz', 0)))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp.get('gate_null') else body))
    cx, cy = inp['center']
    fw, fh = inp['frame']
    def pt(x, y):
        return {'ret': 1, 'writes': [(0, [x, y])]}

    def sz(w, h):
        return {'ret': 1, 'writes': [(0, [w, h])]}

    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: pt(cx, cy)}, 'default': pt(0, 0)})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: sz(fw, fh)}, 'default': sz(0, 0)})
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
    's01-typical': dict(center=(120, 80), frame=(64, 48), posz=0),
    's02-negative': dict(center=(-40, -25), frame=(-96, -72), posz=-7),
    's03-zero': dict(center=(0, 0), frame=(0, 0), posz=0),
    's04-posz-ignored': dict(center=(11, 13), frame=(101, 103), posz=0x7FFFFFFF),
    's05-edge': dict(center=(0x7FFFFFFF, -0x7FFFFFFF), frame=(1, -1), posz=-1),
    's06-gate-null': dict(center=(1, 2), frame=(3, 4), gate_null=1),
}
