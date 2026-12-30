"""0x6bd950 CGameAnimationTypeMonsterLayered::CalculateFxRect.

Ours src/CGameAnimationTypeMonsterLayered.cpp:190 (assert line 12951);
m_currentVidCell +0x402, m_currentVidCellWeapon +0x79A,
m_renderWeapons BOOL +0xB36.  Weapon arm additionally requires a non-empty
resref: exe CResRef::IsValid 0x78AA20 is literally `mov eax,ecx; ret`
(returns this), so the real gate is caller-side -- test eax 0x6bd9d7 (only
false when the stub returns 0) then cmp byte [eax],0x0 0x6bd9df (the
emptiness test); ours compiles GetResRef().IsValid() (m_resRef[0] != '\0',
src/CResRef.cpp:62) as one BOOL check.  Body matches Monster::CalculateFxRect
except for that resref gate.

Fixture (c6c5fb0 Character shape with one weapon layer): fake body and
weapon CVidCell blocks; getters stubbed by map name/address and keyed by
ECX via ret_by_ecx.  CResRef::IsValid stubbed on both sides (exe 0x78AA20 /
ours map IsValid) keyed by weapon+0xAC: valid returns a planted non-zero
buffer (satisfies both the exe's char* + byte[0] check and our BOOL), invalid
returns 0.  SetRect exe IAT 0x8474CC (ours inlines); gate-null drives
UTIL_ASSERT (noreturn, masked args).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLayered::CalculateFxRect',
    'short': 'Layered::CalculateFxRect',
    'exe': 0x6bd950,
    'ours': '?CalculateFxRect@CGameAnimationTypeMonsterLayered@@UAEXAAVCRect@@AAVCPoint@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayered',
    'this_size': 2896,
    'members': ('m_currentVidCell', 'm_renderWeapons', 'm_currentVidCellWeapon'),
    'field_mapped': True,
    'extra': {
              'cp_orig': 0x7AD520,
              'cp_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
              'fs_orig': 0x7AD800,
              'fs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
              'rr_orig': 0x78AA20,
              'rr_ours': ('map', '?IsValid@CResRef@@QBEHXZ'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'setrect_orig': 0x8474CC},
    'returns': 'void',
}

THIS_SIZE = 2896


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    body = blk_alloc(0x40)
    weapon = blk_alloc(0x40)
    vstr = blk_alloc(4)
    pz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rFx', rfx, 16, 'ref'), ('ptReference', ptref, 8, 'ref'),
                 ('posZ', pz, 4, 'val')])
    m.set_arg('rFx', 0, b'\xCC' * 16)
    m.set_arg('ptReference', 0, b'\xCC' * 8)
    m.set_arg('posZ', 0, struct.pack('<i', inp.get('posz', 0)))
    m.uc.mem_write(vstr, b'A\0\0\0')
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp.get('gate_null') else body))
    m.set_this(off['m_renderWeapons'], struct.pack('<I', inp.get('rw', 0)))
    m.set_this(off['m_currentVidCellWeapon'],
               struct.pack('<I', 0 if inp.get('wnull', 1) else weapon))
    bc, wc = inp['center'], inp['wcenter']
    bf, wf = inp['frame'], inp['wframe']
    def pt(x, y):
        return {'ret': 1, 'writes': [(0, [x, y])]}

    def sz(w, h):
        return {'ret': 1, 'writes': [(0, [w, h])]}

    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: pt(*bc), weapon: pt(*wc)},
                'default': pt(0, 0)})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: sz(*bf), weapon: sz(*wf)},
                'default': sz(0, 0)})
    m.add_stub({'name': 'CResRef::IsValid', 'kind': 'code',
                'addr': addrs['rr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {weapon + 0xac: {'ret': vstr if inp.get('wv') else 0}},
                'default': {'ret': 0}})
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
    's01-base-only': dict(rw=0, wnull=1, wv=0, center=(64, 48), frame=(128, 96),
                          wcenter=(0, 0), wframe=(0, 0)),
    's02-weapons-null': dict(rw=1, wnull=1, wv=0, center=(64, 48), frame=(128, 96),
                             wcenter=(0, 0), wframe=(0, 0)),
    's03-weapon-no-resref': dict(rw=1, wnull=0, wv=0, center=(64, 48),
                                 frame=(128, 96), wcenter=(90, 70), wframe=(100, 80)),
    's04-weapon-clamp': dict(rw=1, wnull=0, wv=1, center=(64, 48),
                             frame=(128, 96), wcenter=(90, 70), wframe=(100, 80)),
    's05-weapon-below': dict(rw=1, wnull=0, wv=1, center=(64, 48),
                             frame=(128, 96), wcenter=(30, 20), wframe=(40, 30)),
    's06-negatives': dict(rw=1, wnull=0, wv=1, center=(10, 10),
                          frame=(-128, -96), wcenter=(-40, -25), wframe=(-100, -80)),
    's07-edge': dict(rw=1, wnull=0, wv=1, center=(0x7FFFFFFF, 0x7FFFFFFF),
                     frame=(0x7FFFFFFF, 0x7FFFFFFF),
                     wcenter=(0x7FFFFFFF, -0x7FFFFFFF),
                     wframe=(0x7FFFFFFF, 0x7FFFFFFF)),
    's08-gate-null': dict(rw=0, wnull=1, wv=0, center=(1, 2), frame=(3, 4),
                          wcenter=(0, 0), wframe=(0, 0), gate_null=1),
}
