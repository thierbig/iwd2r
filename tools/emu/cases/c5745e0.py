"""0x5745E0 CProjectileSnowballSwarm::CProjectileSnowballSwarm(this) -- the
snowball-swarm area projectile ctor (vtable 0x84FF40, memberless leaf on
CProjectileArea; evidence docs/evidence/5745E0.md).

Vanilla: pushes 0x64 and calls the CProjectileArea base ctor 0x56EDD0
(stubbed both sides, NOT inline_ok -- the 100 radius argument is the one
thing the stub pins); stamps the vtable; takes the strlen("SSSwarT"@
0x8AF408) nonzero branch (the literal lives in the image, so the zero
branch is data-unreachable): field_1DE=1, temp CResRef via the real
CResRef(const char*) 0x78A990, SetTravelAnimation(temp) -- STUBBED both
sides (exe 0x572080, ours ?SetTravelAnimation@CProjectileArea@@QAEXVCResRef@@@Z),
NOT inline_ok: the exe's real callee descends malloc 0x7fc95b -> 0x7e9772
-> 0x4a3a90 and faults reading the emulator's uninitialized CRT heap, so
neither side can run it real (c577590 BigBoulder precedent).  The stub is
the ABI witness: the exe pushes the temp's 8 content bytes, thiscall
nargs 2 pop 8 (caller 0x57464C).  Then m_bTravels=1; m_fireSoundRef
(+0x152) = "TRA_18" through the real CResRef temp ctor + real
CResRef::operator= (un-stubbed, un-watched: stack temps dropped, member
stores compare through state); m_visualEffect (+0x2A2) flip;
"SSSwarX"@0x8AF3F8 + "RNG_M02"@0x8AF3F0 into m_explosion1 (+0x4E2/+0x4F2)
and flip (+0x502); "SSSwarR"@0x8AF3E8 into m_explosion2 (+0x50E -- the
fully inlined UnknownContainer_Grow 0x44BC20 / SetStrLen 0x44BC00 assign,
whose `je 0x574723` is the assign's own grow-path fold, waiver-covered)
and flip (+0x52E); m_explosion2.field_2C=1 / field_2E=0x1A (26); m_speed
(+0x70) doubled with the native WORD shift (mov cx; shl cx,1; mov);
m_nTriggerCountdown 0, m_nTriggerInterval 10000 (one burst), m_nHitModulus
10, m_nDuration 45, WORD field_1D8 = 16 (the direction count, not the
family's usual 1), WORD m_nRadius = 250; eax = this.

Ours (src/CProjectile.cpp:4074) spells the same stores in the exe's order
(the WSO delta notes ours writes the speed shift after the field_2C/2E
stores, matching the exe's load order).

Ours' /GS __security_check_cookie runs for real and is invisible (reads
only, self-consistent cookie).  field_mapped through CProjectileArea;
vptr_norm; returns 'ptr'.  The string assigns allocate on both sides, so
each side's chain is stubbed with the deterministic bump allocator (exe
operator new[] 0x7FC95B / delete[] 0x7FC984; ours scalar ??2 / ??3 plus
the _memcpy IAT slot with action 'copy'), all inline_ok -- allocator
identity is stdlib representation, not port semantics (family precedent
c575b90).

Measured: EQUAL(state,layout); writes orig=226 ours=262 (kept 26/25),
icount 684/771, calls 2/2 -- the compared call tuples are identical both
sides: CProjectileArea::CProjectileArea with the pooled-DWORD flag arg
0x100, then CProjectileArea::SetTravelAnimation with the "TRA_SSS" temp
CResRef (0x57535353 / 0x00545241) from the strlen("SSSwarT") travel
branch, plus three inline_ok operator new[](0x21) TString allocations
(m_explosion1 animation/sound, m_explosion2 animation).  Ret = this.
"""

CASE = {
    'name': 'CProjectileSnowballSwarm::CProjectileSnowballSwarm',
    'short': 'CProjectileSnowballSwarm::ctor',
    'exe': 0x5745E0,
    'ours': 'CProjectileSnowballSwarm::CProjectileSnowballSwarm',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': (),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: the assigned members, exe TString m_pData -> our
    # TString ours_shape 'tstring' ("SSSwarX" m_explosion1.m_animation,
    # "RNG_M02" m_explosion1.m_sound, "SSSwarR" m_explosion2.m_animation)
    'strings': [{'orig': 0x4E6, 'ours': 0x4F4},
                {'orig': 0x4F6, 'ours': 0x50C},
                {'orig': 0x512, 'ours': 0x530}],
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
              'sta_orig': 0x572080,
              'sta_ours': ('map',
                           '?SetTravelAnimation@CProjectileArea@@QAEXVCResRef@@@Z'),
              'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
              'newvector_ours': ('map', '??_U@YAPAXI@Z'),
              'delvector_ours': ('map', '??_V@YAXPAX@Z'),
              'memcpy_ours': ('import', 'memcpy')},
    'returns': 'ptr',
}


# exe m_pData literal -> the member it names (src/CProjectileArea.h:
# m_explosion1 /* 04E2 */, m_explosion2 /* 050E */; VC6 TString m_pData at
# +4).  Ours' TString offsets resolve LIVE in build() (layout.nested_offset)
# -- the landing literals drift with the layout move (c509730 rot pattern).
_EXE_STRING_PATHS = {
    0x4E6: ('m_explosion1', 'm_animation'),
    0x4F6: ('m_explosion1', 'm_sound'),
    0x512: ('m_explosion2', 'm_animation'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if side == 'ours':
        # string-lane ours offsets resolve LIVE from the build PDB;
        # machine.py validates the lane ints before build() and consumes it
        # after both builds, so patching CASE here is seen by the
        # comparison (c5319a0 precedent)
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        for entry in CASE['strings']:
            entry['ours'] = layout.nested_offset(
                pdb, CASE['this_class'],
                _EXE_STRING_PATHS[entry['orig']]) + 4  # entry names m_pData
            entry['ours_shape'] = 'tstring'
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    # Post-fix shape: both sides take CResRef by VALUE (2 content dwords).
    m.add_stub({'name': 'CProjectileArea::SetTravelAnimation',
                'kind': 'code', 'addr': addrs['sta_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 0})
    if side == 'orig':
        # the VC6 CoW path allocates through operator new[] 0x7FC95B
        m.add_stub({'name': 'operator new[]', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['delete_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        # ours' TString grows through vector operator new -> malloc
        m.add_stub({'name': 'operator new[]', 'kind': 'code',
                    'addr': addrs['newvector_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['delvector_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        # operator= copies through the VCRUNTIME140 _memcpy IAT slot
        # (thunk 0xBC5F75); the exe inlines rep movsd
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}
