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
stdlib representation, not port semantics, and the state diff below
documents the string representation divergence they serve.

MEASURED (oracle emu, 2026-12-02): DIFF, both sides complete (calls
1/1 -- the base ctor's 256 argument agrees; return: both eax = this).
Semantic bytes agree: m_nRadius 350 stored at exe +0x2AE / ours +0x2BC
(field_map); both heap blocks carry "ARE_P27\\0", len 7 both sides.
The divergence is pure VC6-TString vs MSVC2022-std::string
representation, confined to this+0x508-0x510 + 0x51C and heap
0x1000-0x1007: the exe's TString keeps {m_pData = 0x11001000+1 (VC6
refcount-prefixed block), m_nLen 7, m_nRes 31} and its heap block is
{refcount 0, "ARE_P27\\0" at +1}; ours' std::string keeps {buffer-union
pointer = 0x11001000+0, _Mysize 7, _Myres 15} and its heap block is
{"ARE_P27\\0" at +0}.  Member is 0x10 bytes in the exe vs 0x18 here,
capacity 31 vs 15, pointer +1 vs +0, payload +1 vs +0.  Report:
NEEDS-STATE (VC6 TString vs std::string representation) -- stdlib
representation, not a port disagreement; state_diff has no byte mask
and field_map cannot reconcile sub-member lanes of differently shaped
string classes (same family as c56fdc0/c56fe30).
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
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
              'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
              'newscalar_ours': ('map', '??2@YAPAXI@Z'),
              'deletescalar_ours': ('map', '??3@YAXPAX@Z'),
              'memcpy_ours': ('import', 'memcpy')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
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
        # ours' std::string grows through scalar operator new -> malloc
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['newscalar_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['deletescalar_ours'], 'conv': 'cdecl',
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
