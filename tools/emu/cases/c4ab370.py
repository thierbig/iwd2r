"""emu case 0x4AB370 CGameEffectDamage::sub_4AB370.

Damage-type name fetch: maps the high word of m_dwFlags
(`and 0xffff0000`) through the 11-constant switch to a TLK strref and
fetches it from the shared CTlkTable, returning the CString by value
through the VC6 hidden sret pointer. BOOL-less: the caller only sees
the returned CString.

Waivers:

1. SCOPE -- the default arm is excluded.  There the exe fetches the
   HIDDEN SRET POINTER as the strref (listing 0x4ab44f
   `mov 0x80(%esp),%eax` falls straight into the Fetch merge -- a
   garbage strref that can only yield an empty string), while ours
   fetches -1 (`or $0xffffffff,%esi` at 0x59187d); that divergence is
   the documented port NOTE on sub_4AB370 (src/CGameEffect.cpp, the
   default arm).  Including it would compare only the two sides'
   different strref constants -- a kept divergence, not a bug -- and
   every MAPPED high word is covered below: all 15 switch inputs
   (0x0 through 0x40000000) including both OR-group aliases
   (0x100000/0x2000000, 0x400000/0x10000000, 0x0/0x4000000/0x8000000),
   mirroring the unit-test table in tests/test_effects_save.cpp
   ("damage from ... sub_4AB370" SECTION).  Every included set plants a
   garbage LOW word, so no set exercises the default arm.
2. sret ABI: IDENTICAL on both sides.  VC6 returns CString by value
   through a hidden stack arg0 the callee pops (`ret 0x4`) and returns
   in EAX: exe keeps it in esi (`mov 0x80(%esp),%esi` listing
   0x4ab46d, `mov %esi,%eax` 0x4ab4ab), ours in edi (`mov 0x8(%ebp),%edi`
   0x5917bd, `mov %edi,%eax` at the epilogue).  The slot is never
   WRITTEN by either side (both copy constructors are stubbed
   inline_ok, waiver 4 -- c467550 waiver 2 precedent: the out-temp is
   never written by either side), so CASE 'returns': 'ptr' compares
   EAX as region-normalized pointers: equal slots, equal verdicts.
3. CTlkTable::Fetch is stubbed on both sides; the COMPARED contract is
   the strref argument (arg_masks [0, None, 0]).  The receiver is
   masked: the exe inlines g_pBaldurChitin+0x1CAC as the CTlkTable
   receiver (listing 0x4ab462 `lea 0x1cac(%edx),%ecx`; c47b150's
   override path used +0x1D06+0x84 -- this row fetches the base table),
   ours calls GetTlkTable() out-of-line (map 0x48dd20) -- stubbed
   inline_ok scripted to return chitin+0x1CAC for symmetry; the
   receiver never derefs under a stub.  The &result arg is masked: the
   exe's Fetch fills a CString& local (destructed by 0x7FCC1A) while
   ours' fills a STR_RES& (szText +0, cSound +4 at ebp-0x78/-0x74) --
   a signature divergence owned by the port; with the copy constructor
   stubbed the content flow is unobservable by design (fixture mode).
   Fetch's BOOL return is unused by both callers; default ret 1.
4. CString machinery stubbed inline_ok=True on both sides (c47b150
   waiver 4 precedent): the copy constructor that fills the sret slot
   (exe 0x7FC98F with ecx=sret + &local, listing 0x4ab479-0x4ab47b /
   map ??0CString@@QAE@ABV0@@Z -- masking it is what keeps the sret
   slot unwritten on both sides, waiver 2), the local CString dtor
   (exe 0x7FCC1A / map ??1CString@@QAE@XZ), and ours-only default
   CString ctor (the exe inlines the empty-init from global 0x8C1758,
   listing 0x4ab388-0x4ab398).  CSound ctor/dtor are NOT inline_ok:
   both sides really construct one CSound for the STR_RES local
   BEFORE the switch (exe 0x7a8bb0 listing 0x4ab3a8, ours map
   ??0CSound@@QAE@XZ) and destruct it on every exit (0x7a8e20 /
   map ??1CSound@@UAE@XZ), so the pair is COMPARED -- together with
   Fetch it is the whole compared call stream.
5. m_dwFlags at this+0x1C on both sides -- no field_map (exe
   [esi+0x1C] listing 0x4ab3ad, ours [ecx+0x1C] 0x5917ba; ours' live
   layout asserted == 0x1C via layout.our_offsets, CGameEffect.h
   `/* 0018 */ DWORD m_dwFlags` under the vptr).  Only [this+0x1C] is
   read on both sides, so this_size is a 0x40 scratch bound (ours'
   block widened by ctx['our_end'], c42fa60 pattern).
6. ours' /GS epilogue calls __security_check_cookie; the exe function
   carries no cookie (listing entry 0x4ab370).  It is left UNSTUBBED
   (c47b150 waiver 8 precedent): leaf, writes nothing, not in the
   compared stream.
7. SEH frames on both sides (exe scope table 0x81252f listing
   0x4ab372, ours 0xbf6585) with per-side frame layouts -- frame-local
   writes normalize per side and tolerate presence differences
   (c47b150 waiver 4 precedent for the exe's inlined empty-init vs
   ours' stubbed default ctor).
"""

import struct

# exe listing literals (0x4AB370 listing, /tmp/t87nsb9w/x4AB370.txt).
EXE_FLAGS = 0x1C      # m_dwFlags offset: the switch source
EXE_FETCH = 0x7941D0  # CTlkTable::Fetch(strref, CString&) -> BOOL
EXE_SND = 0x7A8BB0    # CSound::CSound
EXE_SNDD = 0x7A8E20   # CSound::~CSound
EXE_CTCC = 0x7FC98F   # CString::CString(const CString&) [sret fill]
EXE_CTD = 0x7FCC1A    # CString_Destruct
EXE_BALDUR = 0x8CF6DC  # g_pBaldurChitin
# EXE_NIL = 0x8C1758 -- the exe's inline CString empty-init global;
# cited in waiver 4, never dereferenced (the value is only stored to
# the exe's local slot), so no plant.

CASE = {
    'name': 'CGameEffectDamage::sub_4AB370',
    'short': 'damage-type name fetch: high word of m_dwFlags -> TLK '
             'strref, CString by value via the hidden sret; default '
             'arm (exe fetches the sret pointer as strref) excluded '
             '(waiver 1, port NOTE)',
    'exe': 0x4AB370,
    'ours': ('map', '?sub_4AB370@CGameEffectDamage@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameEffectDamage',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'fetch': EXE_FETCH,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'snd': EXE_SND,
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd': EXE_SNDD,
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'ctcc': EXE_CTCC,
        'ctcc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctd': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'gtt_ours': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'chitin': EXE_BALDUR,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    # EAX = the sret slot pointer on both sides (waiver 2).
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sret = blk_alloc(16)   # the hidden out-slot; never written (waiver 2)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sret', sret, 4, 'val')])

    # the switch source (waiver 5): high word = the type under test,
    # low word = per-set garbage so the 0xffff0000 mask is exercised.
    m.uc.mem_write(this + EXE_FLAGS, struct.pack('<I', inp['flags']))

    # chitin chain (waiver 3): each side reads its own global; the
    # Fetch receiver is masked and never derefs under the stub.
    m.uc.mem_write(a('chitin'), struct.pack('<I', chitin))

    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code',
                'addr': a('fetch'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [0, None, 0],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('ctcc'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0], 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('ctd'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    if side == 'ours':
        # ours' live layout: the switch source must sit where the exe
        # reads it (drift must fail loudly, never silently miss the
        # plant -- c42fa60 pattern).
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.our_offsets(pdb, 'CGameEffect')['m_dwFlags'][0] == 0x1C

        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
        # ours computes the CTlkTable receiver through GetTlkTable
        # (map 0x48dd20); the exe inlines g_pBaldurChitin+0x1CAC
        # (listing 0x4ab462).  inline_ok drops it from the compared
        # stream; the scripted return mirrors the exe's receiver.
        m.add_stub({'name': 'CBaldurChitin::GetTlkTable', 'kind': 'code',
                    'addr': a('gtt'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': chitin + 0x1CAC}})
    return m


# The full mapped switch, mirroring the unit-test table in
# tests/test_effects_save.cpp (high word -> expected TLK strref);
# 0x0 and the three OR-group aliases included.
TYPES = [
    (0x00000000, 25023),
    (0x00010000, 25027),
    (0x00020000, 25026),
    (0x00040000, 25025),
    (0x00080000, 25024),
    (0x00100000, 25022),
    (0x00200000, 25018),
    (0x00400000, 25019),
    (0x01000000, 25021),
    (0x02000000, 25022),
    (0x04000000, 25023),
    (0x08000000, 25023),
    (0x10000000, 25019),
    (0x20000000, 10912),
    (0x40000000, 10911),
]
LOW_WORDS = [0x1234, 0xABCD, 0xFFFF, 0x0001, 0x8000]

SETS = {
    'flags-%x' % t: dict(flags=t | LOW_WORDS[i % len(LOW_WORDS)],
                         strref=s)  # expected Fetch strref (documentation)
    for i, (t, s) in enumerate(TYPES)
}
