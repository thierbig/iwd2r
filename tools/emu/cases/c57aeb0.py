"""0x57AEB0 IcewindCProjectileScorcher::IcewindCProjectileScorcher(this)
-- the Scorcher wave ctor (vtable 0x850E84; evidence docs/evidence/57AEB0.md).

Exe 0x57AEB0 (thiscall, plain ret; eax = this): CResRef("AScorcT")
(0x78A9D0 literal 0x8AF4F8) by value into CProjectileSingleTarget ctor
0x578110 (ret 8); default-constructs the std::set<DWORD> m_struckTargets
at +0x2B6 (VC6: operator_new(0x14) 0x7FC95B, node init, UnknownLock
0x7F9A11/0x7F9AAD + global sentinel 0x8E28C8/0x8E28C4, 0x4C5770 head
wiring, spare operator_delete 0x7FC984); stamps vtable 0x850E84; sets
m_tickCount=0, m_strikePeriod=3, m_clearPeriod=60, m_deltaZ=0,
m_bGlow=FALSE, m_strikeTarget=0; InitializeOffsets() (0x57BBC0);
m_animation->FrameSet(0) on [this+0x192]; field_1C2=0, field_1D4=0,
field_1D8=16; m_fireSoundRef = "TRA_M04" (0x78AD40); CSize size;
m_animation->GetFrameSize(0,0,size,FALSE) (0x7ADD80); m_speed =
static_cast<SHORT>((DWORD)size.cy * 3 / 4); m_callBackProjectile=-1;
m_sVisualEffect = "" (CString operator= 0x7FCD57); field_182=-1;
m_nSegments=0; m_lifeSpan=110; m_bHasHeight=TRUE; then field_1C2=1.

Ours (src/CProjectile.cpp:4781) is the same source body; the set member
is the MSVC 8-byte std::set, now AT the exe offset (+0x2B6 both, PDB
live) but with the VC6 head wiring left: exe _Head sits at set+4 and the
default ctor points it at the shared sentinel globals (one image store
0x4E28C8 <- node), ours _Myhead at set+0 points at the stubbed node.
Constructor call traffic is paired: base ctor stub both sides (the
by-value CResRef dwords compare), InitializeOffsets compared call stub,
FrameSet/GetFrameSize/SetTint? (GetFrameSize writes the CSize fixture:
0x600/cy set per set), CString operator= stubbed assign to the member
pointer (string-lane span; per-image empty literal; ours offset patched
LIVE from the build PDB, c52ca10 precedent) with an orig-only lstrlenA
IAT stub, and the exe-only / ours-only std::set allocator+locks stubbed
inline_ok.
MEASURED (oracle emu, 2026-12-20): all 3 sets DIFF on exactly that
residue and nothing else -- write-seq [5] orig-only ('image', 0x4E28C8,
4, node) plus the set-internal bytes (exe 000000300312 vs ours
300312000000 at this+0x2B6..0x2BD); ret and every other lane EQUAL.
The VC6-vs-MSVC std::set default-construct shape is not reconcilable
without stepping around it (c57C510 precedent) -> evidence stays
kind: read-only with the set-construction exemption.
"""

import struct

CASE = {
    'name': 'IcewindCProjectileScorcher::IcewindCProjectileScorcher',
    'short': 'Scorcher::ctor',
    'exe': 0x57AEB0,
    'ours': ('map', '??0IcewindCProjectileScorcher@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileScorcher',
    'this_size': 0x2F0,
    'members': ('m_speed', 'm_fireSoundRef', 'm_sVisualEffect',
                'm_callBackProjectile', 'field_182', 'm_bHasHeight',
                'm_animation', 'field_1C2', 'field_1D4', 'field_1D8',
                'm_lifeSpan', 'm_nSegments', 'm_deltaZ', 'm_bGlow',
                'm_tickCount', 'm_strikePeriod', 'm_clearPeriod',
                'm_strikeTarget'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [{'orig': 0x17E, 'ours': 0x198,
                 'orig_span': (0x17E, 0x182), 'ours_span': (0x198, 0x19C)}],
    'extra': {
        'base_orig': 0x578110,
        'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
        'init_orig': 0x57BBC0,
        'init_ours': ('map', '?InitializeOffsets@IcewindCProjectileScorcher@@SAXXZ'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'getsize_orig': 0x7ADD80,
        'getsize_ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
        'opass_orig': 0x7FCD57,
        'opass_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ls_orig': 0x84713C,
        'new_orig': 0x7FC95B,
        'del_orig': 0x7FC984,
        'lock1_orig': 0x7F9A11,
        'lock2_orig': 0x7F9AAD,
        'buynode_orig': 0x4C5770,
        'new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vidcell = blk_alloc(0x40)
    node = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    def O(n):
        return off[n]
    if side == 'ours':
        # string-lane ours offset resolves LIVE from the build PDB;
        # machine.py validates the lane ints before build() and consumes it
        # after both builds, so patching CASE here is seen by the
        # comparison (c52ca10/c5319a0 precedent)
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        sve = (layout.our_offsets(pdb, CASE['this_class'])
               ['m_sVisualEffect'][0])
        CASE['strings'][0]['ours'] = sve
        CASE['strings'][0]['ours_span'] = (sve, sve + 4)
    m.set_this(O('m_animation'), p('<I', vidcell))
    m.set_this(O('m_speed'), p('<H', inp.get('speed0', 0x2A)))
    m.set_this(O('m_fireSoundRef'), p('<8B', *([0xEE] * 8)))
    m.set_this(O('m_lifeSpan'), b'\x11')
    m.set_this(O('m_nSegments'), b'\x22')
    m.set_this(O('m_bHasHeight'), b'\x00')

    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'IcewindCProjectileScorcher::InitializeOffsets',
                'kind': 'code', 'addr': addrs['init_' + side],
                'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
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
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': node}})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'UnknownLock::Enter', 'kind': 'code',
                    'addr': addrs['lock1_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'UnknownLock::Leave', 'kind': 'code',
                    'addr': addrs['lock2_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'std::set init', 'kind': 'code',
                    'addr': addrs['buynode_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True, 'default': {'ret': node}})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': node}})
    return m


SETS = {
    'set1-cy-100': dict(cx=10, cy=100, speed0=0x2A),
    'set2-cy-neg': dict(cx=-5, cy=-7, speed0=0x7FFF),
    'set3-cy-zero': dict(cx=0, cy=0, speed0=0),
}
