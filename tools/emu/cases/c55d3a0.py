# emu: CGameAnimationType84EEB8(const CProjectileAreaExplosion3&, WORD) ctor
#
# Explosion3 twin of case c55cd70 (the Explosion2 ctor at 0x55cd70): 0x55d3a0
# constructs the same shared CGameAnimationType tail from an explosion
# descriptor (anim resref blob, visual-effect bytes, random-sequence flag)
# plus a WORD direction.  Every helper address is shared with the twin (VC6
# leaves) and ours' call sites hit ILT thunks landing on the same map
# symbols, so the stub sets are identical.  Ours is
# CGameAnimationType84EEB8::CGameAnimationType84EEB8 at 0x4de920.
#
# +6 this-shift, placed by hand: blk_alloc 16-aligns, so the twin's 6-byte
# dummy alloc landed at +0x10, not +6.  Ours' m_g1VidCell lives at
# this+0x400, the exe's at this+0x406; ours' fixture `this` is align16-up
# then +6 with the block cursor set past it -- every sub-object absolute
# address coincides (CVidCell#2 +0x4E0, CVidPalette +0x5BA,
# IcewindCVisualEffect +0x5EA, m_sAnimation +0x5F6), which makes all
# member-call `this` arguments and the self-pointer store
# m_currentVidCell = &m_g1VidCell byte-equal; field_map handles the pairs.
#
# Descriptor offsets differ from the twin's: the exe reads random at +0x35
# and play-once at +0x36 (+0x2C is an unread CProjectileAreaPoints*), ours
# reads them at +0x45/+0x46 (+0x3C the unread pointer).
#
# vptr_norm keeps the literal image-span stores out of the compare: the
# vtable (0x84EEB8 vs ours'), m_pSndDeath (0x8c5cf8 vs ours'), and the
# IcewindCVisualEffect ctor's literals.
#
# asm waiver (inline_ok), per the 0x535100/0x535d20 precedent and case
# c55cd70: VC6 inlines CVidCell::SetResRef into the leaf pair
# 0x4428a0/0x442990 plus a conditional operator= (0x78abb0) around a
# CString/CResRef temp pair (0x7fcc88 ctor, 0x7fcc1a dtor, 0x78a970
# CResRef(CString&); GreaseA arm uses 0x78a990 CResRef(char const*)).  Ours
# calls ONE SetResRef (0x820cb0, 4 stack args) around its own CString temp
# (0x8fbbf0 ctor, 0x8fbc90 dtor) and CResRef temps (0x6ed4d0 / 0x6ed530).
# All stubbed inline_ok on their own side, so the compared call set is the
# semantic one (base/vidcell/palette/icewind ctors, GetNumberSequences,
# rand, SequenceSet, FrameSet).  Unlike the twin, ours' non-grease arm is
# the MAIN path here (3 of 4 sets) and ends in the real std::string
# operator= (ILT 0x413818 -> 0x4dec40), whose memmove/memcpy go through
# ours' IAT -- the shipped image has bound imports (stale build-machine
# VAs in the slots), so both slots are stubbed kind='iat' (slot rewritten
# to the hook) with action='copy', the exact memmove ABI; inline_ok because
# the exe side copies inline (rep movsd).
#
# String lane: the exe's TString m_sAnimation (m_pData at this+0x5FA; grown
# natively by 0x44bc20/0x44bc00 with only operator new[] 0x7FC95B stubbed
# bump_new, then filled by an inline rep movsd) vs ours' std::string at
# this+0x5F0 (native operator= thunk, SSO for these short names).
# Representation writes are dropped by the lane's default spans; only the
# resref content is compared.
#
# MEASURED (first run, 4/4 EQUAL(state,layout)):
#   set grease-a:     calls 5/5; string lane b''==b''; exe took the GreaseA
#                     arm (CResRef(char*) on 0x8aeb38, SetResRef#1/#2 args
#                     1/1 and 1/0), ours its CResRef(char*) + one SetResRef;
#                     all temp-chain calls inline_ok one-sided.
#   set non-random:   calls 7/7 (rbyte=0 -> no gns/rand); string lane
#                     b'MAINEFFECT' both sides via ours' real std::string
#                     operator= (0x4dec40) -- its memmove fired through the
#                     stubbed IAT slot (one-sided, inline_ok).
#   set random-zero:  calls 8/8; string lane b'MAINEFFECT'; gns stub ret 0 ->
#                     sequence 0 without rand, both sides (SequenceSet
#                     skipped at sequence 0).
#   set random-rand:  calls 9/9 (base, 2x CVidCell ctor, IcewindCVisualEffect,
#                     CVidPalette, GetNumberSequences ret 5, rand ret 17,
#                     SequenceSet(17%5=2), FrameSet both sides); writes
#                     orig=122 ours=84 with write-seq order noise, final
#                     state equal through field_map.  NOTE: the first run
#                     pinned gns/rand rets at the stub's top level, which
#                     machine.py's plain action ignores (it reads
#                     default['ret']) -- that run's random-rand was
#                     behaviorally identical to random-zero (8/8 calls,
#                     121/83 writes).  The pins now live in
#                     default={'ret': ...} and this set genuinely drives
#                     nseq=5, rnd=17.

import struct

CASE = {
    'name': 'CGameAnimationType84EEB8::CGameAnimationType84EEB8',
    'short': 'CGameAnimationType84EEB8::ctor',
    'exe': 0x55d3a0,
    'ours': '??0CGameAnimationType84EEB8@@QAE@ABVCProjectileAreaExplosion3@@G@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 0x680,
    'members': ('m_currentBamSequence', 'm_currentBamDirection', 'm_bRender'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [{'orig': 0x5FA, 'ours': 0x5F0}],  # ours patched live in build()
    'extra': {
        'base_orig': 0x6a15f0, 'base_ours': ('map', '??0CGameAnimationType@@QAE@XZ'),
        'vidcell_orig': 0x7acd70, 'vidcell_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'palette_orig': 0x7beea0, 'palette_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
        'icewind_orig': 0x586a40, 'icewind_ours': ('map', '??0IcewindCVisualEffect@@QAE@XZ'),
        'nseq_orig': 0x7adf40, 'nseq_ours': ('map', '?GetNumberSequences@CVidCell@@QAEFE@Z'),
        'rand_orig': 0x7e8160, 'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'seqset_orig': 0x7ae290, 'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_orig': 0x7adff0, 'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        # inline_ok temp/resref chains
        'cstringctor_orig': 0x7fcc88,
        'cstringctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cresrefstr_orig': 0x78a970,
        'cresrefstr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'cresrefchar_orig': 0x78a990,
        'cresrefchar_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'cstringdtor_orig': 0x7fcc1a,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'setres_a_orig': 0x4428a0, 'setres_b_orig': 0x442990,
        'opeq_orig': 0x78abb0,
        'setres_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
        'newscalar_ours': ('map', '??2@YAPAXI@Z'),
        'deletescalar_ours': ('map', '??3@YAXPAX@Z'),
        # ours' std::string operator= (0x4dec40) calls memmove/memcpy through
        # the IAT; the shipped image has bound imports, so stub the SLOTS.
        'memmove_ours': ('import', 'vcruntime140.dll!memmove'),
        'memcpy_ours': ('import', 'vcruntime140.dll!memcpy'),
    },
    'returns': 'ptr',
}

_EXE_VE = b'\x11\x11\x11\x11\x22\x22\x22\x22\x33\x33\x33\x33'

_LIVE_OFFSETS = (
    ('m_currentVidCell', 0x3F8), ('m_currentVidCellShadow', 0x3FC),
    ('m_g1VidCell', 0x400), ('m_g1VidCellShadow', 0x4DA),
    ('m_palette', 0x5B4), ('field_5DE', 0x5D8), ('m_bRender', 0x5DA),
    ('m_bRandomSequence', 0x5E1), ('m_bPlayOnce', 0x5E2),
    ('m_visualEffect', 0x5E4), ('m_extendDirectionTest', 0x5E0),
    ('m_currentBamSequence', 0x5DC), ('m_currentBamDirection', 0x5DE),
    ('m_sAnimation', 0x5F0),
)


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, CASE['this_class'])
        for member, want in _LIVE_OFFSETS:
            got = offs.get(member, (-1, 0))[0]   # our_offsets -> {name: (off, size)}
            assert got == want, (member, hex(got), hex(want))
        for entry in CASE['strings']:
            entry['ours'] = layout.nested_offset(pdb, CASE['this_class'], ('m_sAnimation',))

    BLK_PTR[0] = BLK_LO
    exp = blk_alloc(0x120)
    ndir = blk_alloc(4)
    if side == 'ours':
        # +6 this-shift by hand: blk_alloc 16-aligns, so a 6-byte dummy alloc
        # would land at +0x10.  ours' this = align16(cursor) + 6, and the
        # cursor resumes past it.
        this = ((BLK_PTR[0] + 0xF) & ~0xF) + 6
        BLK_PTR[0] = this + CASE['this_size']
    else:
        this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('explosion', exp, 0x120, 'ref'), ('nDir', ndir, 4, 'val')])

    anim = inp['anim']
    if side == 'orig':
        m.set_arg('explosion', 4, struct.pack('<I', exp + 0x40))
        m.set_arg('explosion', 8, struct.pack('<I', len(anim)))
        m.set_arg('explosion', 0x40, anim + b'\0')
        m.set_arg('explosion', 0x20, _EXE_VE)
        m.set_arg('explosion', 0x35, bytes([inp['rbyte']]))
    else:
        m.set_arg('explosion', 0, anim.ljust(16, b'\0'))
        m.set_arg('explosion', 0x10, struct.pack('<I', len(anim)))
        m.set_arg('explosion', 0x14, struct.pack('<I', 0xF))
        m.set_arg('explosion', 0x30, _EXE_VE)
        m.set_arg('explosion', 0x45, bytes([inp['rbyte']]))
    m.set_arg('nDir', 0, struct.pack('<I', inp['ndir']))

    watched = [
        dict(name='CGameAnimationType::CGameAnimationType', kind='code',
             addr=addrs['base_' + side], conv='thiscall', nargs=0, pop=0, ret='ecx'),
        dict(name='CVidCell::CVidCell', kind='code',
             addr=addrs['vidcell_' + side], conv='thiscall', nargs=0, pop=0, ret='ecx'),
        dict(name='CVidPalette::CVidPalette', kind='code',
             addr=addrs['palette_' + side], conv='thiscall', nargs=1, pop=4, ret='ecx'),
        dict(name='IcewindCVisualEffect::IcewindCVisualEffect', kind='code',
             addr=addrs['icewind_' + side], conv='thiscall', nargs=0, pop=0, ret='ecx'),
        # plain stubs read their return through spec['default']['ret']
        # (machine.py's stub chain overwrites the top-level 'ret' with
        # default.get('ret', 0) for the plain action -- the original
        # top-level pins here were inert, both sides got 0)
        dict(name='CVidCell::GetNumberSequences', kind='code',
             addr=addrs['nseq_' + side], conv='thiscall', nargs=1, pop=4,
             default={'ret': inp['nseq']}),
        dict(name='rand', kind='code',
             addr=addrs['rand_' + side], conv='cdecl', nargs=0, pop=0,
             default={'ret': inp['rnd']}),
        dict(name='CVidCell::SequenceSet', kind='code',
             addr=addrs['seqset_' + side], conv='thiscall', nargs=1, pop=4, ret=0),
        dict(name='CVidCell::FrameSet', kind='code',
             addr=addrs['frameset_' + side], conv='thiscall', nargs=1, pop=4, ret=0),
    ]
    if side == 'orig':
        watched += [
            dict(name='CString::CString', kind='code', addr=addrs['cstringctor_orig'],
                 conv='thiscall', nargs=1, pop=4, inline_ok=True),
            dict(name='CResRef::CResRef', kind='code', addr=addrs['cresrefstr_orig'],
                 conv='thiscall', nargs=1, pop=4, inline_ok=True),
            dict(name='CResRef::CResRef', kind='code', addr=addrs['cresrefchar_orig'],
                 conv='thiscall', nargs=1, pop=4, inline_ok=True),
            dict(name='CString::~CString', kind='code', addr=addrs['cstringdtor_orig'],
                 conv='thiscall', nargs=0, pop=0, inline_ok=True),
            dict(name='CVidCell::SetResRef#1', kind='code', addr=addrs['setres_a_orig'],
                 conv='thiscall', nargs=3, pop=12, inline_ok=True),
            dict(name='CVidCell::SetResRef#2', kind='code', addr=addrs['setres_b_orig'],
                 conv='thiscall', nargs=3, pop=12, inline_ok=True),
            dict(name='CVidCell::operator=', kind='code', addr=addrs['opeq_orig'],
                 conv='thiscall', nargs=1, pop=4, inline_ok=True),
            dict(name='operator new[]', kind='code', addr=addrs['new_orig'],
                 conv='cdecl', nargs=1, pop=0, action='bump_new', inline_ok=True),
            dict(name='operator delete[]', kind='code', addr=addrs['delete_orig'],
                 conv='cdecl', nargs=1, pop=0, action='free', inline_ok=True),
        ]
    else:
        watched += [
            dict(name='CString::CString', kind='code', addr=addrs['cstringctor_ours'],
                 conv='thiscall', nargs=1, pop=4, inline_ok=True),
            dict(name='CResRef::CResRef', kind='code', addr=addrs['cresrefstr_ours'],
                 conv='thiscall', nargs=1, pop=4, inline_ok=True),
            dict(name='CResRef::CResRef', kind='code', addr=addrs['cresrefchar_ours'],
                 conv='thiscall', nargs=1, pop=4, inline_ok=True),
            dict(name='CString::~CString', kind='code', addr=addrs['cstringdtor_ours'],
                 conv='thiscall', nargs=0, pop=0, inline_ok=True),
            dict(name='CVidCell::SetResRef', kind='code', addr=addrs['setres_ours'],
                 conv='thiscall', nargs=4, pop=16, inline_ok=True),
            dict(name='operator new', kind='code', addr=addrs['newscalar_ours'],
                 conv='cdecl', nargs=1, pop=0, action='bump_new', inline_ok=True),
            dict(name='operator delete', kind='code', addr=addrs['deletescalar_ours'],
                 conv='cdecl', nargs=1, pop=0, action='free', inline_ok=True),
            dict(name='memmove', kind='iat', addr=addrs['memmove_ours'],
                 conv='cdecl', nargs=3, pop=0, action='copy', inline_ok=True),
            dict(name='memcpy', kind='iat', addr=addrs['memcpy_ours'],
                 conv='cdecl', nargs=3, pop=0, action='copy', inline_ok=True),
        ]
    for spec in watched:
        m.add_stub(spec)
    return m


_W = dict(anim=b'MAINEFFECT', ndir=3, rbyte=1, nseq=5, rnd=17)
SETS = {
    'grease-a': dict(_W, anim=b''),
    'non-random': dict(_W, rbyte=0),
    'random-zero': dict(_W, nseq=0),
    'random-rand': dict(_W),
}
