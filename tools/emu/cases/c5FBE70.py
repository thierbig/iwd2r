"""0x5FBE70 CDimm::SetCDSwitchDriveLetter(void) -- store the by-value
CString parameter into the CD-switch drive member.

exe 0x5FBE70 (thiscall, one 4-byte by-value CString arg, `ret 4`;
complete); ours src/CDimm.cpp:3086 (SetCDSwitchDriveLetter(CString)).
Walk (listing-verified): SEH frame in (0x5fbe70-0x5fbe7e, scope
0x828c58), `lea eax,[esp+0x10]` 0x5fbe85 = the param's address after
the three pushes, `add ecx,0x298` 0x5fbe8a = m_sCDSwitchDriveLetter
(live-checked ours-side == 0x298), `call 0x7fcd07`
CString::operator=(const CString&) 0x5fbe98 (this = member, src =
&param), `lea ecx,[esp+0x10]; call 0x7fcc1a` 0x5fbe9d/0x5fbea9 =
~CString on the by-value param copy, SEH restore 0x5fbeae-0x5fbeb9,
`ret 4` 0x5fbebc (callee pops the 4-byte CString).  No branches.

The function is pure parameter plumbing, so the compared stream is the
two calls plus the assignment effect: operator= is stubbed with the
shared-pointer primitive `assign_ecx` (deref) -- stores the 4-byte word
at &param through ecx (the member) and RECORDS the write, so the
member address itself (this+0x298) is in the compared write-seq per
side -- and ~CString is a watched thiscall stub (callee-pops nothing;
the real bodies' refcount releases stay out of the case by
construction, exactly as in c43d590/c4297c0 where the same pair is
stubbed).  Ours compiles the identical shape (operator= + dtor on the
param + member store); the map-resolved ??4CString@@QAEAAV0@ABV0@@Z /
??1CString@@QAE@XZ receive the SAME stub names.

Sets: 'assign' (member initially NULL, param points at a string cell),
'assign-over' (member initially holds an old string cell -- stub
releases nothing, both sides store over it), 'assign-empty' (param
cell holds 0 = empty CString).  No branches in the body, so the sets
vary the recorded values, not arms.

Precedents: c43d590/c4297c0 (CString operator= assign_ecx stubs),
c7840E0/c786DF0 (CDimm this fixture, layout live-checks, ours-only
security cookie).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'equ': 0x7FCD07,    # CString::operator=(const CString&)
    'dt': 0x7FCC1A,     # CString::~CString
}

OURS = {
    'equ': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    'dt': ('map', '??1CString@@QAE@XZ'),
    'sec': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CDimm::SetCDSwitchDriveLetter',
    'short': 'CDimm::SetCDSwitchDriveLetter',
    'exe': 0x5FBE70,
    'ours': 'CDimm::SetCDSwitchDriveLetter',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('m_sCDSwitchDriveLetter',),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    # Live-check ours' member offset against the exe literal
    # `add ecx,0x298` 0x5fbe8a.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        di = layout.our_offsets(pdb, 'CDimm')
        assert di['m_sCDSwitchDriveLetter'][0] == 0x298, \
            di['m_sCDSwitchDriveLetter']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    # By-value CString arg: the caller pushes the 4-byte CString object
    # (its data pointer); the callee takes the param's address.
    sd = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sDrive', sd, 4, 'val')])
    m.set_arg('sDrive', 0, struct.pack('<I', inp['drive']))
    m.uc.mem_write(this + 0x298, struct.pack('<I', inp['old']))

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched callees (the compared stream) --------------------------
    # operator=: shared-pointer assign primitive; the recorded store
    # pins the member address per side.
    stub('CString::operator=(const CString&)', 'equ', 1, 4,
         action='assign_ecx', deref=True)
    # ~CString on the param copy: watched, nothing recorded.
    stub('CString::~CString', 'dt', 0, 0)

    # --- invisible substrate -------------------------------------------
    if side == 'ours':
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    'inline_ok': True})

    return m


SETS = {
    # Member NULL, param = a string cell (the data pointer value).
    'assign': dict(old=0, drive=0x59010),
    # Member holds an old cell; the stub releases nothing, both sides
    # store over it and record the same single write.
    'assign-over': dict(old=0x59030, drive=0x59010),
    # Empty CString param: the stored word is 0.
    'assign-empty': dict(old=0x59010, drive=0),
}
