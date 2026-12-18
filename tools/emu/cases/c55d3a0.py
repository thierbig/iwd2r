# emu: CGameAnimationType84EEB8(const CProjectileAreaExplosion3&, WORD) ctor
#
# Explosion3 twin of case c55cd70 (the Explosion2 ctor at 0x55cd70): 0x55d3a0
# constructs the same shared CGameAnimationType tail from an explosion
# descriptor (anim resref blob, visual-effect bytes, random-sequence flag)
# plus a WORD direction.  Every helper address is shared with the twin (VC6
# leaves) and ours' call sites hit ILT thunks landing on the same map
# symbols, so the stub sets are identical.  Ours is
# CGameAnimationType84EEB8::CGameAnimationType84EEB8 (bound live from the
# build map by symbol; body at 0x4debd0 in the task-103g build).
#
# LIVE-computed this-shift, placed by hand: offsets are read per side from
# ctx['off'] (exe from the src headers, ours from the build PDB -- nothing
# pinned); the tracked members must differ by ONE uniform shift (asserted)
# or the fixture would misalign silently.  blk_alloc 16-aligns, so the
# shift cannot be a dummy alloc; ours' fixture `this` is align16-up then
# +shift with the block cursor set past it -- every sub-object absolute
# address coincides (CVidCell#2 +0x4E0, CVidPalette +0x5BA,
# IcewindCVisualEffect +0x5EA, m_sAnimation +0x5F6), which makes all
# member-call `this` arguments and the self-pointer store
# m_currentVidCell = &m_g1VidCell byte-equal; field_map handles the pairs.
# Task 107 packed the base class; ours' DERIVED class still compiles at
# default alignment, so the shift is currently -2 (ours = exe +2, first
# derived member rounds 0x3FE to 0x400); when a later branch packs the
# derived header the shift degenerates to 0 by itself.  See
# task-103g-report.
#
# Descriptor offsets differ from the twin's only in the tail flags: the exe
# reads random at +0x35 and play-once at +0x36 (+0x2C is an unread
# CProjectileAreaPoints*).  After the task-107 rebase ours' PDB layout
# re-coincided with the exe's (field_35@0x35, field_36@0x36, m_pPoints@0x2C
# unread); the pre-rebase ours-side plants at +0x45/+0x46 were the stale
# Task-107 layout and are gone.  build() reads ours' offsets live from the
# PDB and asserts the coincidence, so a future struct move fails LOUDLY
# there instead of planting a stale descriptor (the task-103g landing-gate
# failure mode: ours' ctor dereferenced 'EFFE' as a char* --
# UC_ERR_READ_UNMAPPED at 0x4def03).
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
# operator= (ILT 0x4138f9 -> 0x4deef0), whose memmove/memcpy go through
# ours' IAT -- the shipped image has bound imports (stale build-machine
# VAs in the slots), so both slots are stubbed kind='iat' (slot rewritten
# to the hook) with action='copy', the exact memmove ABI; inline_ok because
# the exe side copies inline (rep movsd).
#
# String lane: the exe's TString m_sAnimation (m_pData at this+0x5FA, the
# member at +0x5F6 + 4 for VC6's allocator-before-_Ptr; grown natively by
# 0x44bc20/0x44bc00 with only operator new[] 0x7FC95B stubbed bump_new,
# then filled by an inline rep movsd) vs ours' std::string at its member
# start (live from ctx['off']; the SSO buffer sits at member+0; native
# operator= thunk, SSO for these short names).
# Representation writes are dropped by the lane's default spans; only the
# resref content is compared.
#
# MEASURED (task-103g re-land, descriptor plants re-coincided, 4/4
# EQUAL(state,layout)):
#   set grease-a:     calls 5/5; writes 56/54 (kept 21/17); string lane
#                     b''==b''; exe took the GreaseA arm (CResRef(char*) on
#                     0x8aeb38, SetResRef#1/#2 args 1/1 and 1/0), ours its
#                     CResRef(char*) + one SetResRef; all temp-chain calls
#                     inline_ok one-sided.
#   set non-random:   calls 7/7; writes 119/81 (kept 22/18) (rbyte=0 -> no
#                     gns/rand); string lane b'MAINEFFECT' both sides via
#                     ours' real std::string operator= -- its memmove fired
#                     through the stubbed IAT slot (one-sided, inline_ok).
#   set random-zero:  calls 8/8; writes 121/84; string lane b'MAINEFFECT';
#                     gns stub ret 0 -> sequence 0 without rand, both sides
#                     (SequenceSet skipped at sequence 0).
#   set random-rand:  calls 9/9 (base, 2x CVidCell ctor, IcewindCVisualEffect,
#                     CVidPalette, GetNumberSequences ret 5, rand ret 17,
#                     SequenceSet(17%5=2), FrameSet both sides); writes
#                     orig=122 ours=85 with write-seq order noise, final
#                     state equal through field_map.  NOTE: the first
#                     landing run pinned gns/rand rets at the stub's top
#                     level, which machine.py's plain action ignores (it
#                     reads default['ret']) -- that run's random-rand was
#                     behaviorally identical to random-zero.  The pins now
#                     live in default={'ret': ...} and this set genuinely
#                     drives nseq=5, rnd=17.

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
    # exe TString m_pData at member 0x5F6 + 4 (VC6 allocator before _Ptr);
    # ours' std::string offset re-pinned live in build() every run (the
    # seed must be an int to pass run_case's strings validation)
    'strings': [{'orig': 0x5FA, 'ours': 0x5F8}],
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
        # ours' std::string operator= (0x4deef0, via ILT 0x4138f9) calls
        # memmove/memcpy through
        # the IAT; the shipped image has bound imports, so stub the SLOTS.
        'memmove_ours': ('import', 'vcruntime140.dll!memmove'),
        'memcpy_ours': ('import', 'vcruntime140.dll!memcpy'),
    },
    'returns': 'ptr',
}

_EXE_VE = b'\x11\x11\x11\x11\x22\x22\x22\x22\x33\x33\x33\x33'

_TRACKED = (
    'm_currentVidCell', 'm_currentVidCellShadow', 'm_g1VidCell',
    'm_g1VidCellShadow', 'm_palette', 'field_5DE', 'm_bRender',
    'm_bRandomSequence', 'm_bPlayOnce', 'm_visualEffect',
    'm_extendDirectionTest', 'm_currentBamSequence', 'm_currentBamDirection',
    'm_sAnimation',
)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    # per-side live offsets; the tracked set must differ by ONE uniform
    # shift or the this-shift below would misalign silently.
    off_o, off_u = ctx['off']['orig'], ctx['off']['ours']
    shift = off_o['m_currentVidCell'] - off_u['m_currentVidCell']
    for name in _TRACKED:
        if name in off_o:    # exe_offsets_dir skips std::string members
            d = off_o[name] - off_u[name]
            assert d == shift, (name, hex(off_o[name]), hex(off_u[name]),
                                f'drift {d:+#x} != {shift:+#x}')
    for entry in CASE['strings']:
        entry['ours'] = off_u['m_sAnimation']

    BLK_PTR[0] = BLK_LO
    exp = blk_alloc(0x120)
    ndir = blk_alloc(4)
    # ours' object is `drift` bytes LONGER than the exe's (the same uniform
    # +2 at the tail), so size ours' block from the live PDB end
    # (ctx['our_end'], the c509730 pattern) or the object's top falls
    # outside the mapped region (UC_ERR_READ_UNMAPPED in ours' epilogue,
    # first seen at 0x4def03 in the std::string operator= tail).
    size = (max(CASE['this_size'], ctx.get('our_end') or 0)
            if side == 'ours' else CASE['this_size'])
    if side == 'ours' and shift:
        # this-shift by hand: ours' this = align16(cursor) + shift, cursor
        # resumes past it.  ours absolute[this+m] = this_ours + off_u[m]
        # = base + shift + off_u[m] = base + off_o[m] -- every sub-object
        # address coincides with the exe's.  blk_alloc 16-aligns, so a raw
        # `shift`-byte dummy alloc would not do (lands at +0x10).
        this = ((BLK_PTR[0] + 0xF) & ~0xF) + shift
        BLK_PTR[0] = this + size
    else:
        this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('explosion', exp, 0x120, 'ref'), ('nDir', ndir, 4, 'val')])

    anim = inp['anim']
    if side == 'ours':
        # descriptor tripwire (see docstring): ours' layout must still
        # coincide with the exe's m_animation@0 / m_visualEffect@0x20 /
        # field_35@0x35 / field_36@0x36 (m_pPoints@0x2C is never read by
        # either ctor) before we plant the exe-layout descriptor
        import layout
        d = layout.our_offsets(ctx['pdb'], 'CProjectileAreaExplosion3')
        assert (d['m_animation'][0], d['m_visualEffect'][0],
                d['field_35'][0], d['field_36'][0],
                d['m_pPoints'][0]) == (0, 0x20, 0x35, 0x36, 0x2C), \
            {k: (hex(o), s) for k, (o, s) in d.items()}
    m.set_arg('explosion', 4, struct.pack('<I', exp + 0x40))
    m.set_arg('explosion', 8, struct.pack('<I', len(anim)))
    m.set_arg('explosion', 0x40, anim + b'\0')
    m.set_arg('explosion', 0x20, _EXE_VE)
    m.set_arg('explosion', 0x35, bytes([inp['rbyte']]))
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
