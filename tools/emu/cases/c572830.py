"""0x572830 CProjectileHoldAnimal::CProjectileHoldAnimal(this) -- the
animal-hold area projectile (charm-animal hold visual).

Vanilla (exe disasm, verified 2026-12-03 against listing
/tmp/task-88/572830.txt; docs/evidence/572830.md): SEH frame; base ctor
0x56EDD0 with the pooled DWORD 0x100 at [0x84F1BC]; vtable
`mov dword [ebp],0x84F88C`; inline CoW assigns through TString::
PrepareAssign 0x44BC20 + rep movsd: "EnchanX"@0x8AC9F4 ->
m_explosion1.m_animation +0x4E2, "ARE_M21"@0x8AC9EC ->
m_explosion1.m_sound +0x4F2; flip 0x586A90(TRUE) on
m_explosion1.m_visualEffect +0x502; DWORD +0x4D4 = 0x2710,
+0x4D8 = 0, +0x4DC = 0xa, +0x4C0 = 0x2d; WORD +0x2AE = 0xc8.
Plain ret, eax = this.  Ours (src/CProjectile.cpp:3818): the same
CProjectileArea(0x100) base call, the two string assigns, the flip,
m_nTriggerInterval 10000 / m_nTriggerCountdown 0 / m_nHitModulus 10 /
m_nDuration 45 / m_nRadius 200 -- body identical to HoldMonster
(0x572B30) except the vtable.

Identical harness to the measured c573460 (IceStorm) -- same stubs,
lane and sets; only the assigned strings differ (explosion1.animation
+ explosion1.sound here, so the lane is 0x4E6/0x4F4 + 0x4F6/0x50C).
The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
0x100 argument is compared on the call.  The visualEffect flip runs
REAL on both sides (0x586A90 is a 0xC-byte POD 3-store method; ours
IcewindCVisualEffect::sub_586A90 -- stubbing it would hide the
observable).  field_mapped through CProjectileArea (m_nRadius);
vptr_norm; returns 'ptr'.  Each side's allocation chain is stubbed
with the deterministic bump allocator (exe operator new[] 0x7FC95B /
delete[] 0x7FC984; ours scalar ??2 / ??3 plus the _memcpy IAT slot
with action 'copy'), all inline_ok -- allocator identity is stdlib
representation, not port semantics (c573460).

MEASURED (oracle emu, 2026-12-03): EQUAL(state,layout), both sides
complete (calls 1/1 -- the base ctor's 0x100 argument agrees; returns:
both eax = this; writes orig=121 ours=73, kept 8/8, icount 302/252).
"EnchanX" and "ARE_M21" read back identical from both sides through
the string lane.  What is left agrees in final state: the vtable store
(exe dword 0x84F88C, vptr_norm), m_nRadius exe WORD +0x2AE / ours WORD
+0x2BC via field_map, the interval/modulus/duration DWORDs, and the
flip lanes field_1 = 1 / m_dwFlags |= 0x200.  The store order differs
(the flip stores m_dwFlags before field_1 on our side, after it in the
exe) -- codegen, not a port disagreement (c573460 precedent).
"""

CASE = {
    'name': 'CProjectileHoldAnimal::CProjectileHoldAnimal',
    'short': 'CProjectileHoldAnimal::ctor',
    'exe': 0x572830,
    'ours': 'CProjectileHoldAnimal::CProjectileHoldAnimal',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': ('m_nRadius',),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: the two assigned members, exe TString m_pData -> our
    # TString ours_shape 'tstring' ("EnchanX" m_explosion1.m_animation, "ARE_M21"
    # m_explosion1.m_sound)
    'strings': [{'orig': 0x4E6, 'ours': 0x4F4},
                {'orig': 0x4F6, 'ours': 0x50C}],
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
        # operator= copies through the VCRUNTIME140 _memcpy IAT slot;
        # the exe inlines rep movsd
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}
