# Emulator case: CProjectile8515DC::CProjectile8515DC (exe 0x581060) --
# the short AScorcT beam ctor (sizeof 0x2B6, vtable 0x8515DC), the
# Scorcher's ten-tick sibling.
#
# Shape (docs/evidence/581060.md): zero-arg thiscall ctor, straight-line,
# no branch in 0x581060-0x58116A.  CResRef("AScorcT") temp (0x78A9D0) by
# value into the CProjectileSingleTarget base 0x578110; then in the exe's
# own store order: m_deltaZ(+0x2B0)=0 and m_bGlow(+0x2B4)=FALSE BEFORE
# m_animation->FrameSet(0) (0x7ADFF0 on [this+0x192]); field_1C2=0,
# field_1D4=0, WORD field_1D8=0x10; m_fireSoundRef="TRA_M04" (0x78AD40);
# m_animation->GetFrameSize(0,0,size,FALSE) (0x7ADD80); m_speed =
# SHORT(LONG(DWORD(size.cy)*3)/4) (the scorcher's derivation, WORD store
# on +0x70); m_callBackProjectile(+0x7A)=-1; m_sVisualEffect(+0x17E)=""
# (CString operator= 0x7FCD57); field_182=-1; m_bHasHeight=TRUE;
# field_1C2=1 (second store); m_nSegments(+0x2AF)=0; m_lifeSpan(+0x2AE)=10.
# No struck-target set, no strike scalars, no map ctor -- the binary class
# stops at +0x2B4.
#
# Stub policy (c57aeb0 scorcher ctor minus the std::set plumbing, plus
# c57d390's live ours string offset):
#   - base ctor stubbed BOTH sides (ret ecx) -- the by-value CResRef temp's
#     inner stores are the callee's, not ours.
#   - CVidCell::FrameSet stubbed BOTH sides (strict) -- the call is part of
#     the observable (c57aeb0 precedent).
#   - CVidCell::GetFrameSize stubbed BOTH sides (strict) writing the CSize
#     fixture (cx/cy per set) through the reference arg -- the speed
#     derivation reads it on both sides, so the fixture is the input both
#     implementations must agree from.
#   - CString::operator=(const char*) stubbed both sides (assign_ecx,
#     inline_ok) with the orig-only lstrlenA IAT stub (c57aeb0 precedent);
#     the narrow string lane compares the member CONTENT (live ours offset,
#     see _live_ours_strings -- never pinned).
#   - CResRef temp ctor 0x78A9D0 and operator= 0x78AD40 run REAL on the exe
#     side (pure 8-byte copies, c57aeb0 policy: do not stub); ours folds
#     both inline.  m_fireSoundRef is preseeded with distinctive bytes so
#     the write compares either way.
#
# The this block is sized max(exe 0x2B6, ctx['our_end']) (c509730 pattern).

import struct

CASE = {
    'name': 'CProjectile8515DC::CProjectile8515DC',
    'short': '8515DC::ctor',
    'exe': 0x581060,
    'ours': ('map', '??0CProjectile8515DC@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile8515DC',
    'this_size': 0x2B6,
    'members': ('m_speed', 'm_fireSoundRef', 'm_sVisualEffect',
                'm_callBackProjectile', 'field_182', 'm_bHasHeight',
                'm_animation', 'field_1C2', 'field_1D4', 'field_1D8',
                'm_lifeSpan', 'm_nSegments', 'm_deltaZ', 'm_bGlow'),
    'field_mapped': True,
    'vptr_norm': True,
    # ours' m_sVisualEffect offset is patched live from the build PDB in
    # _live_ours_strings before the first build() call (machine.py's
    # sanctioned build()-patches-live pattern; run prompt: no ours-side
    # offset literals).
    'strings': [{'orig': 0x17E, 'ours': 0,
                 'orig_span': (0x17E, 0x182), 'ours_span': (0, 4)}],
    'extra': {
        'base_orig': 0x578110,
        'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'getsize_orig': 0x7ADD80,
        'getsize_ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
        'opass_orig': 0x7FCD57,
        'opass_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ls_orig': 0x84713C,
    },
    'returns': 'ptr',
}

_LIVE_STRINGS = False


def _live_ours_strings(ctx):
    """Fill ours' m_sVisualEffect offset/span from the build PDB (live)."""
    global _LIVE_STRINGS
    if not _LIVE_STRINGS:
        import layout
        o = layout.our_offsets(ctx['pdb'], 'CProjectile')['m_sVisualEffect'][0]
        CASE['strings'][0]['ours'] = o
        CASE['strings'][0]['ours_span'] = (o, o + 4)
        _LIVE_STRINGS = True


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    _live_ours_strings(ctx)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vidcell = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]

    def O(n):
        return off[n]

    m.set_this(O('m_animation'), p('<I', vidcell))
    # the exe base ctor stamps m_speed before the body overwrites it from
    # the frame size -- the base is stubbed, so preseed the stamp
    m.set_this(O('m_speed'), p('<H', inp['speed0']))
    m.set_this(O('m_fireSoundRef'), p('<8B', *([inp['res0']] * 8)))
    m.set_this(O('m_lifeSpan'), b'\x11')
    m.set_this(O('m_nSegments'), b'\x22')
    m.set_this(O('m_bHasHeight'), b'\x00')

    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::GetFrameSize', 'kind': 'code',
                'addr': addrs['getsize_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, None, 0, None],
                'default': {'ret': 0,
                            'writes': [(2, [inp['cx'], inp['cy']])]}})
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    if side == 'orig':
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': addrs['ls_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    'set1-cy-100': dict(cx=10, cy=100, speed0=0x2A, res0=0xEE),
    'set2-cy-neg': dict(cx=-5, cy=-7, speed0=0x7FFF, res0=0x11),
    'set3-cy-zero': dict(cx=0, cy=0, speed0=0, res0=0xA5),
    'set4-cy-minus1': dict(cx=0x33, cy=-1, speed0=0xFFFF, res0=0x5A),
}
