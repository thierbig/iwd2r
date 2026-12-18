# emu: CProjectileSunray::CProjectileSunray(const CString&, const CString&, BYTE, BOOL, BOOL, WORD)
#
# IEex's CProjectileSunrayX_Construct (0x57e860, vtable 0x8512BC): the sunray
# spell-hit projectile ctor.  Constructs the CProjectile base, then (exe side,
# in the derived body) the base's sub-objects, then m_animation (0x7acd70 at
# exe +0x192), m_palette (0x7beea0 at exe +0x26C, WORD arg read from image
# data [0x85e84a] = 1 = TYPE_RANGE; ours reads its own image word, also 1 --
# verified equal in recon), zeroes m_nState, and optionally (nColor != 0xFF)
# ranges the palette from the master bitmap: exe inlines
# g_pBaldurChitin->GetObjectGame()->GetMasterBitmap() as a two-deref chain
# ([0x8cf6dc] -> +0x1c54 -> +0x3672), ours calls the two functions for real
# (both stubbed with the same engineered rets the exe-side chain preseed
# produces), then CVidPalette::SetRange(0, nColor, *bitmap) on m_palette and
# CVidCell::SetPalette(m_palette) on m_animation.  Tail: FrameSet(0), the
# sound-ref assignment (exe 0x78acc0 / ours CResRef::operator= 0x6ed5c0 --
# inline_ok both sides), and the bTransparent/bRandomFrame/nDuration stores.
#
# OFFSETS RE-COINCIDED (task-103g re-land): Task 107 packed ours'
# CProjectile/CGameAnimationType bases, and ours' rebuilt CProjectileSunray
# now compiles at the exe offsets for every compared member -- m_animation
# 0x192, m_palette 0x26C, m_bTransparent 0x290, m_bRandomFrame 0x294,
# m_nDuration 0x298w (asserted live against the build PDB in build(); a
# future struct move trips there instead of silently re-bridging -- verified
# against ours' real ctor code too: lea ecx,[edi+0x192] before every
# CVidCell ctor call, lea ecx,[edi+0x26c] for the palette).  Both sides
# therefore get the SAME this: base+0x20 (the identical blk_alloc sequence
# lands both sides at the same base), so every this-derived address --
# palette ctor this, SetRange this, the animation-band stubs' this --
# coincides byte-equal.  Remaining drift: m_nState only, exe 0x29a (packed
# tight after the WORD m_nDuration) vs ours 0x29c (dword-aligned);
# field_map bridges it live (0x29a..0x29d -> 0x29c..0x29f).  Per the run
# rule the struct is NOT touched here (other branches own it).  The
# compared set stays the semantic one (base ctor, CVidPalette ctor,
# SetRange); the animation-band calls (CVidCell ctor, FrameSet,
# CVidCell::SetPalette) stay inline_ok on both sides -- under same-this
# their this args now coincide, but their lanes carry VC6 temp churn
# (CResRef stack temps) with no comparison value; inline_ok excludes them
# without masking anything.  field_map is live (run.py derives it per
# run): its only non-identity entries are the m_nState bridge above plus
# an inert [0x196,0x1ba) nested-CVidCell join band (layout.py's recursive
# ours-side flatten places the CVidCell internals +4 from where ours' real
# code and PDB put them -- no compared write lands in that band, all band
# activity is stubbed, so the misjoin is dead weight, not a bridge).
#
# vptr_norm: the exe stores a transient CProjectile vptr (0x84d7b8) at entry
# and the final 0x8512bc mid-body; ours stores only its final vtable
# (0xc64b90) at entry.  The literal image-span stores drop out of the
# compare.
#
# BASE-CTOR ASYMMETRY (deliberate, semantic): the exe's derived body writes
# m_callBackProjectile (exe +0x7a) and field_182 (exe +0x182) to 0xFFFFFFFF
# itself (0x57e943 / 0x57e97e off [0x851878]); ours' port performs the same
# init inside the CProjectile BASE ctor (src/CProjectile.cpp:52,60,
# CGameObjectArray::INVALID_INDEX == -1 per src/CGameObjectArray.cpp:43).
# Stubbing both base ctors therefore deleted ours' writes and left a
# fixture-shaped state DIFF.  Fix: ours' real CProjectile::CProjectile runs
# unstubbed and unwatched so the -1 init is real code on both sides; the
# CProjectile band re-coincided in the Task 107 rebase, so the -1 stores
# now sit at the same offsets on both sides (exe 0x7a / 0x182, identity --
# no field_map entry involved).
# Its BODY keeps executing (member stores + the two -1s); every LEAF it
# calls is stubbed ours-side inline_ok, because in the emulator real leaf
# code wanders into CRT/unwind regions and dies (observed: run died at
# eip 0xc3604e in state_dump unwindfunclet land with calls=1 -- only the
# CString stub had fired, execution lost inside a real leaf, and the /GS
# epilogue check at 0x6b88b8 was never reached).  The leaves, all thunked
# from 0x6b8750 and all stubbed inline_ok: CGameObject ctor (map
# ??0CGameObject@@QAE@XZ), CGameEffectList ctor, CSound ctor, CResRef
# default ctor x3, CResRef::operator=(char const*) x2 (m_fireSoundRef=""
# / m_arrivalSoundRef=""), CResRef(char const*) ctor, CString() (compat
# mfc_string, reaches the allocator), __security_check_cookie.  Suppress-
# ing the leaf WRITES too (each stub writes nothing) kept the compared
# state symmetric PRE-107, when ours still built every subobject through
# out-of-line leaves.  Post-107 ours' compiler inlines the m_effectList
# band (CPtrList zero band + nBlockSize 10 at +0x82..+0x96) directly into
# ours' ctor, so one exe-side stub MUST now model its callee's real
# writes: the m_effectList ctor stub (exe 0x5371a0, action=store_this)
# plants the CPtrList ctor 0x7fb239's zero band + block size -- every
# other suppressed leaf writes zeros over alloc-zeroed memory and stays
# invisible.  The exe keeps its base stub, demoted to inline_ok so the
# compared call set stays symmetric (palette ctor [+ SetRange/SetPalette]).
#
# asm waiver (inline_ok), per the c55d3a0 precedent: the exe's VC6 body
# inlines CString/CResRef temp churn (0x78a970 CResRef(CString&) for the
# animation temp, 0x78a960 x3 default CResRef ctors at +0x152/+0x15e/+0x18a,
# 0x78ad40 empty-global assigns, the 0x4428a0/0x442990 SetResRef leaf pair on
# m_animation+0xa4/+0xb4, the conditional 0x78abb0 operator= on
# m_animation+0xbc, the 0x78acc0 sound assign, plus base-band member ctors
# 0x5371a0/0x7a8bb0 that ours performs inlined inside its own ctor
# post-107 -- 0x5371a0 additionally plants its real CPtrList writes, see
# BASE-CTOR ASYMMETRY).  Ours
# makes its own temp calls (0x6ed4d0 CResRef(CString&), 0x6ed5c0
# CResRef::operator=(CString) for the sound ref, GetObjectGame /
# GetMasterBitmap, __security_check_cookie).  All stubbed inline_ok on their
# own side.  ours' security cookie is stubbed (executing the real
# __security_check_cookie would trip the fail fast, the cookie is a
# fixture-synthesized frame).

import struct

CASE = {
    'name': 'CProjectileSunray::CProjectileSunray',
    'short': 'CProjectileSunray::ctor',
    'exe': 0x57e860,
    'ours': '??0CProjectileSunray@@QAE@ABVCString@@0EHHG@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileSunray',
    # sized for OURS' tail: the live layout puts m_nState at +0x29c (dword
    # ends +0x2a0); the machine's this-span is [this, this+this_size), so
    # 0x2c0 is the smallest power-friendly cover (the exe's own tail ends
    # at +0x29e, well inside).
    'this_size': 0x2C0,
    'members': ('m_animation', 'm_palette', 'm_bTransparent',
                'm_bRandomFrame', 'm_nDuration', 'm_nState'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        # compared pairs (semantic set)
        'base_orig': 0x4c7b30, 'base_ours': ('map', '??0CProjectile@@QAE@XZ'),
        'palette_orig': 0x7beea0, 'palette_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
        'setrange_orig': 0x7bf7d0,
        'setrange_ours': ('map', '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
        'setpalette_orig': 0x7ae300,
        'setpalette_ours': ('map', '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z'),
        # animation-band pair, inline_ok both sides (see this-shift note)
        'vidcell_orig': 0x7acd70, 'vidcell_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'frameset_orig': 0x7adff0, 'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        # exe-only VC6 inline churn
        'basesub1_orig': 0x5371a0,
        'basesub2_orig': 0x7a8bb0,
        'cresrefdef_orig': 0x78a960,
        'cresrefassign_orig': 0x78ad40,
        'cresrefstr_orig': 0x78a970,
        'setres_a_orig': 0x4428a0, 'setres_b_orig': 0x442990,
        'setres_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'opeq_orig': 0x78abb0,
        'sndassign_orig': 0x78acc0,
        # ours-only temp chain + inline GetObjectGame/GetMasterBitmap
        'cresrefstr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'sndassign_ours': ('map', '??4CResRef@@QAE?AV0@ABVCString@@@Z'),
        'getobjgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getmasterbm_ours': ('map', '?GetMasterBitmap@CInfGame@@QAEPAVCVidBitmap@@XZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'cstringdef_ours': ('map', '??0CString@@QAE@XZ'),
        # base-ctor leaves (see BASE-CTOR ASYMMETRY)
        'bgo_ours': ('map', '??0CGameObject@@QAE@XZ'),
        'gel_ours': ('map', '??0CGameEffectList@@QAE@XZ'),
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'crrdef_ours': ('map', '??0CResRef@@QAE@XZ'),
        'crropbd_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
        'crrctor_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
    },
    'returns': 'ptr',
}

# engineered chain the exe's inlined GetObjectGame/GetMasterBitmap walks and
# ours' stubs both resolve to: SetRange's bitmap& argument.
_CHAIN_P = 0x00802000   # [0x8cf6dc] (g_pBaldurChitin) preseed
_CHAIN_G = 0x00804000   # [P+0x1c54] (GetObjectGame result) preseed
_BITMAP_V = _CHAIN_G + 0x3672

# Post-Task-107 live layout (build PDB, cross-checked against ours' real
# ctor code): everything coincides with the exe except m_nState (+2),
# which field_map bridges -- do NOT "fix" the struct for that +2.
_LIVE_OFFSETS = (
    ('m_animation', 0x192), ('m_palette', 0x26C),
    ('m_bTransparent', 0x290), ('m_bRandomFrame', 0x294),
    ('m_nDuration', 0x298), ('m_nState', 0x29C),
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

    BLK_PTR[0] = BLK_LO
    s_anim = blk_alloc(0x40)
    s_snd = blk_alloc(0x40)
    t0 = blk_alloc(CASE['this_size'] + 0x20)
    # same this both sides (offsets re-coincided post-107 -- see header):
    # the identical blk_alloc sequence lands both sides at the same base,
    # exe's ctor takes base+0x20, ours does too.
    this = t0 + 0x20
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sAnim', s_anim, 0x40, 'ref'), ('sSnd', s_snd, 0x40, 'ref'),
                 ('nColor', blk_alloc(4), 4, 'val'),
                 ('bTransp', blk_alloc(4), 4, 'val'),
                 ('bRand', blk_alloc(4), 4, 'val'),
                 ('nDur', blk_alloc(4), 4, 'val')])

    # CString blobs (content unread in the emu: every consumer is stubbed;
    # planted for a plausible shape).
    m.set_arg('sAnim', 0, struct.pack('<I', s_anim + 8))
    m.set_arg('sAnim', 8, b'MASUNRAY\0')
    m.set_arg('sSnd', 0, struct.pack('<I', s_snd + 8))
    m.set_arg('sSnd', 8, b'GASUNRAY\0')
    m.set_arg('nColor', 0, bytes([inp['ncolor'], 0, 0, 0]))
    m.set_arg('bTransp', 0, struct.pack('<I', inp['btransp']))
    m.set_arg('bRand', 0, struct.pack('<I', inp['brand']))
    m.set_arg('nDur', 0, struct.pack('<HH', inp['ndur'], 0))

    watched = [
        dict(name='CVidPalette::CVidPalette', kind='code',
             addr=addrs['palette_' + side], conv='thiscall', nargs=1, pop=4, ret='ecx'),
        # animation-band pair: inline_ok on BOTH sides (header note --
        # VC6 temp churn in their lanes; this args now coincide anyway)
        dict(name='CVidCell::CVidCell', kind='code',
             addr=addrs['vidcell_' + side], conv='thiscall', nargs=0, pop=0,
             ret='ecx', inline_ok=True),
        dict(name='CVidCell::FrameSet', kind='code',
             addr=addrs['frameset_' + side], conv='thiscall', nargs=1, pop=4,
             ret=0, inline_ok=True),
    ]
    if side == 'orig':
        # exe-only base-ctor abstraction (inline_ok): ours runs its real
        # CProjectile::CProjectile instead -- see BASE-CTOR ASYMMETRY above.
        watched.append(dict(name='CProjectile::CProjectile', kind='code',
                            addr=addrs['base_orig'], conv='thiscall', nargs=0,
                            pop=0, ret='ecx', inline_ok=True))

    if inp['ncolor'] != 0xFF:
        # plain stubs read their return through spec['default']['ret']
        #
        # SetRange arg_masks: the exe's call site (0x57ea2d..0x57ea4d) loads
        # g_pBaldurChitin into edx, takes [edx+0x1c54] into ecx, then reuses
        # edx for the arg: `xor dx,dx` clears ONLY bits 0-15 and `mov dl,al`
        # overwrites bits 0-7 -- so bits 16-31 of the preseed chain pointer
        # (0x00802000) leak into the pushed nColor dword (0x0080002a).  Both
        # params are declared GG (bytes) and SetRange reads only the low
        # byte, so those high bits are dead register-reuse leakage; ours
        # pushes a clean movzx'd 0x2a.  arg_masks compares each param at its
        # declared width -- the same sub-dword reasoning _rec_args documents.
        watched += [
            dict(name='CVidPalette::SetRange', kind='code',
                 addr=addrs['setrange_' + side], conv='thiscall', nargs=3, pop=12,
                 arg_masks=(None, 0xFF, 0xFF, None), ret=0),
            # inline_ok: its recorded this is the m_animation-band CVidCell.
            # Under same-this that address now coincides byte-equal (the
            # old palette-anchored-shift exclusion is void), but the call
            # stays inline_ok: its lane adds only the temp churn the
            # vidcell/frameset pair already excludes, and the m_palette
            # identity it links is compared via the palette ctor and
            # SetRange lanes.  See header.
            dict(name='CVidCell::SetPalette', kind='code',
                 addr=addrs['setpalette_' + side], conv='thiscall', nargs=1, pop=4,
                 ret=0, inline_ok=True),
        ]
    if side == 'orig':
        watched += [
            dict(name='m_effectList ctor (CTypedPtrList/CPtrList band)',
                 kind='code', addr=addrs['basesub1_orig'], conv='thiscall',
                 nargs=1, pop=4, inline_ok=True, ret='ecx',
                 # The real callee (exe 0x5371a0) re-pushes its nBlockSize
                 # arg and calls the MFC CPtrList ctor 0x7fb239, whose
                 # body is [this+4/+8/+0xc/+0x10/+0x14]=0,
                 # [this+0x18]=nBlockSize, [this]=CPtrList vptr 0x85f9a0;
                 # the callee then stores its own transient vptr 0x84ea40
                 # and the call site (0x57e899) overwrites [this] with
                 # 0x848544.  The vptr stores drop out under vptr_norm,
                 # but the zero band + block size are real FINAL state:
                 # post-Task-107 ours' compiler inlines the identical
                 # stores into its CProjectile ctor (0x6b9710:
                 # [ebx+0x82..0x92]=0, [ebx+0x96]=0xa -- ours' CPtrList
                 # vftable 0xc4dcac), so this stub must plant them too or
                 # the state compare diffs at this+0x96 (orig 00 vs ours
                 # 0a, observed post-rebase).  store_this writes through
                 # ECX (== this+0x7e here), so the offsets are CPtrList-
                 # relative.
                 action='store_this',
                 stores=[(0x04, 4, 0), (0x08, 4, 0), (0x0C, 4, 0),
                         (0x10, 4, 0), (0x14, 4, 0), (0x18, 4, 0xA)]),
            dict(name='base subobject ctor #2', kind='code',
                 addr=addrs['basesub2_orig'], conv='thiscall', nargs=0, pop=0,
                 inline_ok=True),
            dict(name='CResRef::CResRef', kind='code',
                 addr=addrs['cresrefdef_orig'], conv='thiscall', nargs=0, pop=0,
                 inline_ok=True),
            dict(name='CResRef::operator=', kind='code',
                 addr=addrs['cresrefassign_orig'], conv='thiscall', nargs=2, pop=8,
                 inline_ok=True),
            dict(name='CResRef::CResRef', kind='code',
                 addr=addrs['cresrefstr_orig'], conv='thiscall', nargs=1, pop=4,
                 inline_ok=True),
            dict(name='CVidCell::SetResRef#1', kind='code',
                 addr=addrs['setres_a_orig'], conv='thiscall', nargs=3, pop=12,
                 inline_ok=True),
            dict(name='CVidCell::SetResRef#2', kind='code',
                 addr=addrs['setres_b_orig'], conv='thiscall', nargs=3, pop=12,
                 inline_ok=True),
            dict(name='CVidCell::operator=', kind='code',
                 addr=addrs['opeq_orig'], conv='thiscall', nargs=1, pop=4,
                 inline_ok=True),
            dict(name='CResRef sound assign', kind='code',
                 addr=addrs['sndassign_orig'], conv='thiscall', nargs=2, pop=8,
                 inline_ok=True),
        ]
        if inp['ncolor'] != 0xFF:
            # preseed the exe's inlined g_pBaldurChitin chain so the two
            # derefs land on mapped memory and produce _BITMAP_V; raw
            # mem_write (outside the compared spans, unrecorded)
            m.uc.mem_write(0x8cf6dc, struct.pack('<I', _CHAIN_P))
            m.uc.mem_write(_CHAIN_P + 0x1c54, struct.pack('<I', _CHAIN_G))
    else:
        watched += [
            dict(name='CResRef::CResRef', kind='code',
                 addr=addrs['cresrefstr_ours'], conv='thiscall', nargs=1, pop=4,
                 inline_ok=True),
            dict(name='CVidCell::SetResRef', kind='code',
                 addr=addrs['setres_ours'], conv='thiscall', nargs=4, pop=16,
                 ret=0, inline_ok=True),
            # CResRef::operator=(CString&): the mangled name
            # ??4CResRef@@QAE?AV0@ABVCString@@@Z suggests one arg (a
            # reference-return op=), but the compiled body reads the value
            # from [ebp+0xc] (arg1 = CString&, pushed from the caller's
            # [ebp-0x24]) and writes the 8 result bytes through [ebp+8]
            # (arg0 = the sret slot), exiting `ret 0x8` -- a thiscall with
            # TWO stack args, callee cleans.  nargs/pop must match that or
            # every call site leaves ESP drifting +4 and the epilogue pops
            # read pushed literals (same pop-drift mechanism as crropbd
            # above).
            dict(name='CResRef::operator=', kind='code',
                 addr=addrs['sndassign_ours'], conv='thiscall', nargs=2, pop=8,
                 inline_ok=True),
            dict(name='CBaldurChitin::GetObjectGame', kind='code',
                 addr=addrs['getobjgame_ours'], conv='thiscall', nargs=0, pop=0,
                 default={'ret': _CHAIN_P}, inline_ok=True),
            dict(name='CInfGame::GetMasterBitmap', kind='code',
                 addr=addrs['getmasterbm_ours'], conv='thiscall', nargs=0, pop=0,
                 default={'ret': _BITMAP_V}, inline_ok=True),
            # keep_eax: ours' epilogue computes the return `mov eax,edi`
            # (0x6e5ca4) BEFORE the /GS cookie call (0x6e5cd3), so the stub
            # must not clobber eax or the ctor returns 0.
            dict(name='__security_check_cookie', kind='code',
                 addr=addrs['secchk_ours'], conv='cdecl', nargs=0, pop=0,
                 keep_eax=True, inline_ok=True),
            # the real base ctor's inner default ctors that would reach
            # the allocator: CString() (compat mfc_string) and CSound()
            # -- stubbed to their `this` so ours' unwatched base run
            # stays in emulated memory.
            dict(name='CString::CString', kind='code',
                 addr=addrs['cstringdef_ours'], conv='thiscall', nargs=0,
                 pop=0, ret='ecx', inline_ok=True),
            # remaining real leaves of ours' base ctor (BASE-CTOR
            # ASYMMETRY note): real code dies in the emulator (no static
            # init / no CRT), so every leaf is a plain `this`-returning
            # inline_ok stub; the base BODY still runs and its own
            # member stores (the -1s) stay in the write lane.
            dict(name='CGameObject::CGameObject (base leaf)', kind='code',
                 addr=addrs['bgo_ours'], conv='thiscall', nargs=0,
                 pop=0, ret='ecx', inline_ok=True),
            dict(name='CGameEffectList::CGameEffectList (base leaf)', kind='code',
                 addr=addrs['gel_ours'], conv='thiscall', nargs=0,
                 pop=0, ret='ecx', inline_ok=True),
            dict(name='CSound::CSound (base leaf)', kind='code',
                 addr=addrs['snd_ours'], conv='thiscall', nargs=0,
                 pop=0, ret='ecx', inline_ok=True),
            dict(name='CResRef::CResRef (base leaf x3)', kind='code',
                 addr=addrs['crrdef_ours'], conv='thiscall', nargs=0,
                 pop=0, ret='ecx', inline_ok=True),
            # Call sites push 8 bytes ("" + &stack-temp) with no caller-side
            # `add esp` before the next call — the callee cleans both args
            # (ret 8).  A pop=4 stub here drifts ESP +4 per call, and the
            # epilogue pops read the leftover pushed literals: edi/esi come
            # back as 0xc444eb (the "" literal in recording.obj), so every
            # later member offset in the derived ctor lands on the string
            # table and the whole tail goes missing.  pop must be 8.
            dict(name='CResRef::operator=(char const*) (sound refs)', kind='code',
                 addr=addrs['crropbd_ours'], conv='thiscall', nargs=2,
                 pop=8, ret='ecx', inline_ok=True),
            dict(name='CResRef::CResRef(char const*)', kind='code',
                 addr=addrs['crrctor_ours'], conv='thiscall', nargs=1,
                 pop=4, ret='ecx', inline_ok=True),
        ]
    for spec in watched:
        m.add_stub(spec)
    return m


_W = dict(ncolor=0x2A, btransp=1, brand=0, ndur=0x1F4)
SETS = {
    'plain': dict(_W),
    'no-color': dict(_W, ncolor=0xFF),
    'transparent-off': dict(_W, ncolor=0xFF, btransp=0, brand=1, ndur=0x3E8),
}
