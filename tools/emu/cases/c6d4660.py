"""0x6D4660 CGameAnimationTypeCharacterOld::CalculateFxRect.

Ours src/CGameAnimationTypeCharacterOld.cpp:451 (assert line 21467): body
+ unconditional shadow centre pass, then weapon/shield (gated by
m_renderWeapons && non-NULL && GetResRef().IsValid()) and helmet
(m_renderHelmet && non-NULL) light layers; then body frame and SetRect,
shadow frame widening right/bottom, then weapon/shield/helmet frame widening
(watch the exe's second pass and the first pass's helmet gate).  Fields:
m_currentVidCell +0x410, m_currentVidCellBase +0x414, shadow +0x2A54,
m_currentVidCellWeapon +0xE7C, m_currentVidCellShield +0x1734,
m_currentVidCellHelmet +0x1FEC, m_renderWeapons BOOL +0x349C,
m_renderHelmet BOOL +0x34A0.  Exe disassembly (0x6D4660-0x6D49BC) shows:
first pass body+shadow centres, weapon/shield centre only when non-NULL and
IsValid, helmet centre when non-NULL (no IsValid in the first pass); second
pass body frame+SetRect, shadow frame+centre+max, weapon/shield frame+centre
under IsValid, helmet frame+centre when non-NULL.  IsValid stubbed on both
sides (exe 0x78AA20 / ours map symbol) keyed by layer+0xAC.  Findings caught
by s05/s06/s07/s08 and s10-base-null, fixed in src/CGameAnimationTypeCharacter
Old.cpp: the port also required IsValid in the first-pass helmet gate (extra
call; skipped the centre for invalid resrefs) and asserted
m_currentVidCellBase != NULL where exe 0x6D4668 checks only m_currentVidCell.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::CalculateFxRect',
    'short': 'CharacterOld::CalculateFxRect',
    'exe': 0x6D4660,
    'ours': '?CalculateFxRect@CGameAnimationTypeCharacterOld@@UAEXAAVCRect@@AAVCPoint@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34B8,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentVidCellShadow', 'm_renderWeapons',
                'm_currentVidCellWeapon', 'm_currentVidCellShield',
                'm_renderHelmet', 'm_currentVidCellHelmet'),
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

THIS_SIZE = 0x34B8


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rfx = blk_alloc(16)
    ptref = blk_alloc(8)
    body = blk_alloc(0x40)
    base = blk_alloc(0x40)
    shadow = blk_alloc(0x40)
    weapon = blk_alloc(0x40)
    shield = blk_alloc(0x40)
    helmet = blk_alloc(0x40)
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
    m.set_this(off['m_currentVidCellBase'],
               struct.pack('<I', 0 if inp.get('base_null') else base))
    m.set_this(off['m_currentVidCellShadow'], struct.pack('<I', shadow))
    m.set_this(off['m_renderWeapons'], struct.pack('<I', inp.get('rw', 0)))
    m.set_this(off['m_renderHelmet'], struct.pack('<I', inp.get('rh', 0)))
    m.set_this(off['m_currentVidCellWeapon'],
               struct.pack('<I', 0 if inp.get('wnull', 1) else weapon))
    m.set_this(off['m_currentVidCellShield'],
               struct.pack('<I', 0 if inp.get('snull', 1) else shield))
    m.set_this(off['m_currentVidCellHelmet'],
               struct.pack('<I', 0 if inp.get('hnull', 1) else helmet))
    c = inp['centers']
    f = inp['frames']

    def pt(x, y):
        return {'ret': 1, 'writes': [(0, [x, y])]}

    def sz(w, h):
        return {'ret': 1, 'writes': [(0, [w, h])]}

    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: pt(*c['body']), shadow: pt(*c['shadow']),
                               weapon: pt(*c['weapon']), shield: pt(*c['shield']),
                               helmet: pt(*c['helmet'])},
                'default': pt(0, 0)})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'ret_by_ecx': {body: sz(*f['body']), shadow: sz(*f['shadow']),
                               weapon: sz(*f['weapon']), shield: sz(*f['shield']),
                               helmet: sz(*f['helmet'])},
                'default': sz(0, 0)})
    m.add_stub({'name': 'CResRef::IsValid', 'kind': 'code',
                'addr': addrs['rr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {
                    weapon + 0xac: {'ret': vstr if inp.get('wv') else 0},
                    shield + 0xac: {'ret': vstr if inp.get('sv') else 0},
                    helmet + 0xac: {'ret': vstr if inp.get('hv') else 0}},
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


_C_BASE = {
    'body': (64, 48), 'shadow': (70, 52), 'weapon': (90, 70),
    'shield': (88, 66), 'helmet': (84, 62),
}
_F_BASE = {
    'body': (128, 96), 'shadow': (120, 90), 'weapon': (100, 80),
    'shield': (110, 84), 'helmet': (104, 82),
}

def _s(base, centers=None, frames=None, **kw):
    out = dict(rw=0, rh=0, wnull=1, snull=1, hnull=1,
               wv=0, sv=0, hv=0, posz=0)
    out['centers'] = dict(base.get('centers', _C_BASE), **(centers or {}))
    out['frames'] = dict(base.get('frames', _F_BASE), **(frames or {}))
    out.update(kw)
    return out

SETS = {
    's01-base-shadow-only': _s({}, centers={'shadow': (70, 52)}),
    's02-weapon-only': _s({}, rw=1, wnull=0, wv=1,
                          centers={'weapon': (90, 70)}),
    's03-weapon-no-resref': _s({}, rw=1, wnull=0, wv=0,
                               centers={'weapon': (90, 70)}),
    's04-shield-only': _s({}, rw=1, snull=0, sv=1,
                          centers={'shield': (88, 66)}),
    's05-helmet-only': _s({}, rh=1, hnull=0, hv=1,
                          centers={'helmet': (84, 62)}),
    's06-all-layers': _s({}, rw=1, rh=1, wnull=0, snull=0, hnull=0,
                         wv=1, sv=1, hv=1),
    's07-all-bad-resref': _s({}, rw=1, rh=1, wnull=0, snull=0, hnull=0,
                             wv=0, sv=0, hv=0),
    's08-negatives': _s({}, rw=1, rh=1, wnull=0, snull=0, hnull=0,
                        wv=1, sv=1, hv=1,
                        centers={'body': (10, 10), 'shadow': (-20, -10),
                                 'weapon': (-30, -20), 'shield': (-40, -25),
                                 'helmet': (-50, -30)},
                        frames={'body': (-128, -96), 'shadow': (-110, -84),
                                'weapon': (-100, -80), 'shield': (-104, -82),
                                'helmet': (-120, -98)}),
    's09-gate-null': _s({}, gate_null=1),
    's10-base-null': _s({}, base_null=1),
}
