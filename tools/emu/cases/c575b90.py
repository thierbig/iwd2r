"""0x575B90 CProjectileTremor::CProjectileTremor(this) -- the tremor area
projectile (effect 249's description).

Vanilla: SEH frame; base ctor 0x56EDD0 with the WORD at [0x84f1bc]
(256, verified in the image); `mov dword [ebx],0x850558`; inline
strlen of "ARE_P27"@0x8af458 (= 7) feeding a VC6 CoW assign into
m_explosion1.m_sound at this+0x4F2: the zeroed string's ptr slot
[ebp+4] is 0 so the short path jumps to Grow 0x44BE10 + Tidy 0x448D50
(real, un-stubbed -- invisible), the "ARE_P27\\0" bytes land in the
fresh heap block via rep movsd/movsb, len [this+0x4FA] = 7, flag byte
[this+0x4F2] and cap [this+0x4FE] set by Tidy/Grow; then
`mov word [ebx+0x2ae],0x15e` (m_nRadius 350); plain ret, eax = this.
Ours (src/CProjectileArea.cpp:1603): CProjectileArea(0x100),
m_explosion1.m_sound = "ARE_P27", m_nRadius = 0x15E.

The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
256 argument is compared on the call.  field_mapped through
CProjectileArea (m_nRadius); vptr_norm; returns 'ptr'.

Tidy 0x448D50 / Grow 0x44BE10 run real on both sides -- and each side's
allocation chain must be stubbed or the CRT walks unmapped bookkeeping
(measured: orig UC_ERR_READ_UNMAPPED at 0x4A3A91 under the VC6 operator
new[] 0x7FC95B path; ours UC_ERR_EXCEPTION at 0xC36057 under
std::string::operator= 0x4DFE60 -> scalar operator new ??2@YAPAXI@Z
0xB98B05 -> ucrt _malloc thunk 0xBC5FE1, and after stubbing that, a
second fault through the VCRUNTIME140 _memcpy IAT thunk 0xBC5F75 --
the unbound import slot executes garbage).  So the allocators are
stubbed with the deterministic bump allocator on each side (exe
operator new[] 0x7FC95B / delete[] 0x7FC984; ours the scalar ??2 / ??3
-- this path never touches ??_U) and ours' memcpy through the IAT with
action 'copy', all inline_ok: allocator identity and block sizing are
stdlib representation, not port semantics; the string member itself
goes through the string lane (MEASURED below).

MEASURED (oracle emu, 2026-12-03): EQUAL(layout), both sides complete (calls
1/1 -- the base ctor's 0x100 argument agrees; return: both eax = this; writes
orig=61 ours=39 kept 2/2, icount 149/130). The one assigned member goes through
the string lane (CASE['strings'], exe m_pData -> our TString (ours_shape 'tstring' since a18e52419)): "ARE_P27" --
built through the REAL Grow 0x44BE10 / Tidy 0x448D50 on both sides -- reads
back identical from both sides.  What is left is the vtable store (exe dword
0x850558, vptr_norm) and m_nRadius 350 (exe WORD +0x2AE / ours WORD +0x2BC via
field_map), in the same order on both sides.  Before the lane (2026-12-02) the
row was DIFF on pure VC6-TString vs MSVC2022-std::string representation
(c575b90 family): the exe's TString kept {m_pData = heap+1 (refcount-prefixed
block), m_nLen 7, m_nRes 31} where ours' std::string kept {pointer heap+0,
_Mysize 7, _Myres 15} -- member 0x10 vs 0x18 bytes, capacity 31 vs 15.
"""

CASE = {
    'name': 'CProjectileTremor::CProjectileTremor',
    'short': 'CProjectileTremor::ctor',
    'exe': 0x575B90,
    'ours': 'CProjectileTremor::CProjectileTremor',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': ('m_nRadius',),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: the assigned members, exe TString m_pData -> our
    # TString ours_shape 'tstring' ("ARE_P27" m_explosion1.m_sound)
    'strings': [{'orig': 0x4F6, 'ours': 0x50C}],
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
              'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
              'newvector_ours': ('map', '??_U@YAPAXI@Z'),
              'delvector_ours': ('map', '??_V@YAXPAX@Z'),
              'memcpy_ours': ('import', 'memcpy')},
    'returns': 'ptr',
}


# exe m_pData literal -> the member it names (src/CProjectileArea.h:
# m_explosion1 /* 04E2 */, m_explosion2 /* 050E */, m_explosion3 /* 0540 */;
# VC6 TString m_pData at +4).  Ours' TString offsets resolve LIVE in
# build() (layout.nested_offset) -- the landing literals 0x4F4/0x50C/0x530/
# 0x574/0x58C drifted with the layout move (c509730 rot pattern).
_EXE_STRING_PATHS = {
    0x4E6: ('m_explosion1', 'm_animation'),
    0x4F6: ('m_explosion1', 'm_sound'),
    0x512: ('m_explosion2', 'm_animation'),
    0x544: ('m_explosion3', 'm_animation'),
    0x554: ('m_explosion3', 'm_sound'),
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
