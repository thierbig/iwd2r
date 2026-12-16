"""0x769BF0 CSpawn::Read(CMemINISection* pSection) [thiscall].

The spawn-section reader: after the NULL-section assert, it assigns
SectionAlias = pSection->GetSectionName() (inline getter, mSectionName at
+0x1C in BOTH images -- verified from both listings: exe `lea eax,[ebx+
0x1c]` 0x769c37, ours `lea eax,[esi+0x1c]` 0x7da65d), calls Zark(), then
walks the INI-key table.  Every lookup is GetINIKey(pSection, key,
sValue); on a miss the key's field gets its default (field_13E=FALSE for
SpecKey, field_13F/140/141=TRUE for the AreaDiff trio) and the walk ends
at the CreFileKey gate: `if (!GetINIKey(...)) return;` -- the all-miss
cascade this case drives.

Fixture: an EMPTY CMemINISection (zeroed CPtrList head/tail/count,
m_pNodeFree/m_pBlocks 0, vptr 0 -- no virtuals are touched) whose
mSectionName CString points at a planted 'spawn_main' blob at the same
address both sides.  With an empty list every lookup misses, so the case
compares the whole default-write cascade plus Zark() run REAL on both
sides over the zeroed CSpawn (all mp* release pointers born NULL ->
releases no-op; empty CStringArray/CPtrArray RemoveAlls no-op).

Abstraction waivers (mechanism only, per c42aba0):
- CString::operator= is stubbed BOTH sides with assign_ecx -- exe's COW
  refcount dance (0x7FCD07) and ours' NewBuffer/malloc copy (0x8FBC80)
  are not co-runnable; the observable is the 4-byte m_pchData store into
  this->SectionAlias (this+8), which the stub performs from the planted
  sentinel both sides.  inline_ok: kept out of the call streams.
- The lookup frames differ by inlining, not semantics: the exe inlined
  GetINIKey at all 13 sites (its stream would show CMemINISection::Get
  0x6A1400 directly) while ours calls the real out-of-line
  CSpawn::GetINIKey (0x7D9C60) which calls ours' CMemINISection::Get
  (0x66B1D0).  BOTH sides run their real lookup machinery over the same
  empty list (watched inline_ok so the unequal frame nesting leaves the
  streams), and both return FALSE without touching sValue.
- ours' CString locals (default ctor / dtor frames) run real over the
  locked empty singleton and are watched inline_ok (exe inlines its
  empty-local init from its global empty singleton; no frame to pair).

All field writes land in the field-mapped this window: the CSpawn.h
annotations are the exe offsets (SectionAlias 0x0008 .. field_141
0x0141), ours' live offsets come from the build PDB via class_layout.
"""

import struct

CASE = {
    'name': 'CSpawn::Read',
    'short': 'Read',
    'exe': 0x769BF0,
    'ours': ('map', '?Read@CSpawn@@QAEXPAVCMemINISection@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CSpawn',
    'this_size': 0x144,          # annotations end at field_141 0x0141
    'members': ('SectionAlias', 'DataIsValid', 'SpawnFlags',
                'field_132', 'field_136', 'field_13A',
                'field_13E', 'field_13F', 'field_140', 'field_141',
                'mSpawnPointArray'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'opasg_orig': 0x7FCD07,  # CString::operator=(const CString&)
        'opasg_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'zark_orig': 0x769840,   # CSpawn::Zark -- REAL both sides
        'zark_ours': ('map', '?Zark@CSpawn@@QAEXXZ'),
        'get_orig': 0x6A1400,    # CMemINISection::Get -- real, inline_ok
        'get_ours': ('map', '?Get@CMemINISection@@QAEPAVCMemINIValue@@ABVCString@@@Z'),
        # ours-only frame (exe inlined GetINIKey at every site) -- real
        'gik_ours': ('map', '?GetINIKey@CSpawn@@QAEHPAVCMemINISection@@ABVCString@@AAV3@@Z'),
        # ours-only CString local ctor/dtor frames -- real over the
        # locked empty singleton
        'ccto_ours': ('map', '??0CString@@QAE@XZ'),
        'cdto_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

SETS = {
    # empty section: every key misses, Read returns at the CreFile gate
    'set1-empty-section': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sec = blk_alloc(0x20)            # CMemINISection, zeroed: empty list
    name = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pSection', sec, 0x20, 'ref')])
    m.uc.mem_write(name, b'spawn_main\0')
    # mSectionName CString at +0x1C in BOTH images (verified from both
    # listings); only its m_pchData pointer is ever read (the getter is
    # inline) and the assign stub copies that dword into SectionAlias.
    m.set_arg('pSection', 0x1C, struct.pack('<I', name))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def watch(name, addr, conv, nargs, **kw):
        d = {'name': name, 'addr': addr, 'conv': conv, 'nargs': nargs}
        d.update(kw)
        m.add_watch(d)

    # CString operator= -- mechanism stub both sides; the sentinel dword
    # store into this+8 is a this-window write the final state compares.
    stub('CString::operator=', addrs['opasg_' + side], 'thiscall',
         1, 4, arg_masks=[0], action='assign_ecx', inline_ok=True)
    # Zark is REAL on both sides and the only visible stream callee.
    watch('CSpawn::Zark', addrs['zark_' + side], 'thiscall', 0)
    # Real lookup machinery, unequal nesting per side -> inline_ok.
    watch('CMemINISection::Get', addrs['get_' + side], 'thiscall', 1,
          inline_ok=True)
    if side == 'ours':
        watch('CSpawn::GetINIKey', addrs['gik_ours'], 'thiscall', 3,
              inline_ok=True)
        watch('CString::CString()', addrs['ccto_ours'], 'thiscall', 0,
              inline_ok=True)
        watch('CString::~CString', addrs['cdto_ours'], 'thiscall', 0,
              inline_ok=True)
    return m
