"""0x4ED730 CtrlAltDelete_CheckVar vs ours.

exe (0x4ED730, cdecl free fn taking two by-value CStrings -- sName @
[ebp+8], sScope @ [ebp+0xC], `ret 8`, SEH frame; ours
?CtrlAltDelete_CheckVar@@YAXVCString@@0@Z, src/CtrlAltDelete.cpp 599):
uppercases both args (MakeUpper 0x7FD0F0 @0x4ED75A/0x4ED763), then
dispatches on scope with a native CRT strcmp against the "GLOBAL"
literal @0x4ED780.  GLOBAL arm: pVars :=
GetObjectGame()->GetVariables() (0x40CB10 / 0x4286A0 @0x4ED7A7/AE),
pVariable := FindKey via the CVariableHash VCALL [vptr+4] @0x4ED7B7;
hit: sValue.Format("%d", pVariable->m_intValue) (Format 0x7FAEE8
@0x4ED7E1, "%d" literal 0x8A64C4; m_intValue at +0x28) then, on the ONE
shared sText local that every arm assigns (default-inited inline at
entry, print tail 0x4ED9CB destroys it): operator=(LPCSTR) 0x7FCD57
"GLOBAL::" (@0x4ED7F2) += GetName() temp (0x4EDA30 sret @0x4ED7FE) +=
" = " (0x8ABDDC) += sValue, then the single shared DisplayText call
(0x4EC1C0 @0x4ED9DE); miss @0x4ED84E-0x4ED878: operator=(LPCSTR)
0x8ABDC8 "No variable called " + +=(0x8ABDE0 "GLOBAL::") + +=(sName)
-- prefix and scope literal are TWO separate calls.  Area arm: pArea :=
GetArea(sScope) (0x5B7510 @0x4ED898, by-value CString through a
copy-ctor temp @0x4ED886); NULL -> operator=(LPCSTR) "Need to be in
area specified when checking local!" (0x8ABD90) @0x4ED9BD then the
shared tail (no early return); else pArea->GetVariables() (0x453090 @0x4ED8BA),
same FindKey vcall @0x4ED8C3, hit: sText = m_resRef.GetResRefStr()
(0x78AA30 sret @0x4ED900, operator= 0x7FCD07 @0x4ED90F) + "::" + name
+ " = " + sValue; miss same "No variable called " + scope + "::" +
name shape (@0x4ED98C-0x4ED9B6).
ours (image RVA 0x3CEA60 / VA 0x7CEA60, 0x2A6 bytes) mirrors the arm
structure through the same compat CString plumbing; the FindKey
dispatch is the same virtual call shape done with a register vcall
(slot loaded into ESI, `call esi` @0x7CEAFA and @0x7CEC23), and the
% run goes through compat FormatPrintf + FormatArg<int&> instead of
exe's single varargs Format.

Fixture: both args are pre-uppercased so MakeUpper's in-place mutate
is a no-op and the stub can be record-only; sName/sScope are pushed by
'val' mode (the pushed slot *is* the by-value CString object, content
= m_pchData) pointing at case-owned blobs.  Every text-building CString
primitive is routed onto ONE shared case-owned sText blob (header
nRefs -1 locked, spare nAllocLength) via the stock append primitives:
CString(LPCTSTR) ctor, operator=, and both operator+= overloads all
append their real bytes, so the blob's final content is the COMPLETE
DisplayText argument assembled byte-for-byte in call order ("GLOBAL::"
+ name + " = " + digits, "No variable called " + scope + "::" + name,
the resref hit prefix, the NULL-area message).  operator+=(const
CString&) uses the new machine.py 'append_ref' action (chars one deref
deep at the source object's m_pchData).  sValue is a second blob: the
exe's inlined empty ctor is fed by overwriting image dword 0x8C1758
(exe literal; c7b6650 idiom) and ours' called default ctor is an
init_cstr stub at the same blob; the Format stubs append the RENDERED
digits into it -- the "%d" literal bytes are patched per set on the
exe side at 0x8A64C4 and on ours by scanning ours' CheckVar at
runtime for a `push imm32` whose target bytes are literally "%d\\0"
(ours pushes the literal two slots ahead of the FormatPrintf call, so
call-adjacency scans don't match), so no ours-side
address literal appears.  Digit strings are kept to <= 2 chars so the
patch never writes past "%d\\0".  The consequence, stated plainly:
the int-to-digits conversion itself is NOT exercised (exe Format and
ours FormatPrintf are stubbed with fixture-fed bytes); what the case
verifies is which arm runs, the FindKey/GetVariables/GetArea object
graph, the exact callee sequence, and the full assembled message
bytes.  ours' FindKey dispatch reads the slot from [vptr+8] (@0x7CEAEB
`mov esi,[ecx+8]`, `call esi` @0x7CEAFB) where the exe vcalls [vptr+4]
@0x4ED7B7 -- the hook is planted in BOTH slots (vtable and object
hedge) so either side lands on it.  ours' Format call site runs
FormatArg<int&> (a real ours-only vararg holder, unstubbed, frame-only
writes) before FormatPrintf.  ours' DisplayText call site is
caller-cleaned (`add esp,4` @0x7CEB8D) while the exe callee pops via
`ret 4` @0x4EC241 -- hence the per-side pop on the shared stub.

Object graph: GetObjectGame / CInfGame::GetVariables /
CGameArea::GetVariables return shared fixture addresses (identical on
both sides, so recorded rets compare equal); FindKey is routed through
a planted STUB_PAGE hook on both sides -- exe vcalls [vptr+4]
@0x4ED7B7, ours calls the slot loaded into ESI -- the hook address is
planted both as the vtable slot and directly at vh+4 so either
codegen lands on it.  FindKey returns the planted CVariable (m_intValue
written at exe +0x28 AND ours' live layout offset) or NULL per set;
the value dword is read by neither side (Format is stubbed), but the
hit/miss arm split is driven by the real return.  The scope dispatch
is out-of-record on both sides and REAL on both sides: the exe calls
its static CRT strcmp (0x7E7A54 @0x4ED780, unrecorded) while ours --
after the src fix dropped the CString("GLOBAL") compare temp -- has
the strcmp compiler-INLINED as a byte-compare loop (0x7CEAA2-0x7CEAC9
vs the "GLOBAL" literal, unrecorded).  No fixture support touches the
dispatch.
Per-side differing argument VALUES (image literal pointers, stack temp
addresses, the &m_intValue lea) are masked with arg_masks (Format's
[0, 0, 0] -- the per-image "%d" literal pointer is a third differing
slot); the
blob addresses they point at are shared and compared through the write
sequence instead.  Known codegen-era artifact, masked on purpose: the exe
stages each by-value CString argument (GetArea's @0x4ED886, FindKey's
@0x4ED79C/@0x4ED8B0, the DisplayText tail's @0x4ED9CB) BEFORE evaluating
its receiver chain (pre-C++17 MSVC evaluated args first), while ours --
C++17 sequences the postfix expression before the arguments, and
FindKey/GetArea take CString by value, so a named-temp spelling would
add a second recorded ctor+dtor pair the exe never makes -- constructs
the same single prvalue copy AFTER the chain.  The copy ctor is
therefore inline_ok on both sides: both sides make exactly one identical
staging copy per call site (the observable content -- which bytes reach
the message blobs -- is still compared through the write stream), and
only its unobservable call position differs.  Set matrix: GLOBAL
hit/miss, area hit/miss, NULL area, value 0 / -1 digits, empty name.

Second read (Task 259), whole listing 0x4ED730-0x4EDA25 against the
source, call for call: same (MakeUpper scope @0x4ED75A then name
@0x4ED763; strcmp "GLOBAL"; FindKey on a copy of the upper-cased sName;
Format("%d", [pVariable+0x28]) 0x4ED7CD-0x4ED7E1; hit text "GLOBAL::" +
name + " = " + value 0x4ED7E9-0x4ED849; miss 0x4ED84E-0x4ED878; area
arm GetArea on a copy of sScope 0x4ED87D-0x4ED898, NULL -> message +
tail with no early return 0x4ED9BD, hit = m_resRef(+0x1F0)
GetResRefStr + "::" + name + " = " + value 0x4ED8F5-0x4ED981, miss =
"No variable called " + sScope + "::" + sName 0x4ED983-0x4ED9BB; tail
0x4ED9CB).  No src change.
CASE DEFECTS found: (1) Format's VALUE slot was never compared (nargs 2
stops at the format pointer; the vararg is the 4th raw slot) and every
other dword of the CVariable fixture was 0, so a read at another offset
could not show: now nargs 3 with the value at full dword, decoys around
it, and the format text dereferenced ('cstr:<digits>'); mutation (value+1
in ours' fixture only) -> 11 sets DIFF.  (2) MakeUpper was a no-op stub
over pre-uppercased input, so lower-case input never ran: sets with
'realmkup' leave the stub out and both sides run their REAL MakeUpper.
exe: GetLength 0x7FCBC3 + CRT strupr 0x7EB13E.  The CRT start-up never
ran in emu, so the case plants what setSBUpLow builds for an ANSI code
page: class byte at 0xA1AD61+c (bit 0x20 = lower case, 0x4 = lead byte,
never set for a single-byte code page) and the upper-case map at
0xA1AC60+c, both derived from the cp1252 codec, NOT from ours' table;
the lock/unlock pair 0x7EDDDD/0x7EDE3E is an inline_ok no-op (its
critical-section table 0x8C23F8 is empty in emu).  ours: compat::
CodePageUpper over its own static 1252 table.  ASCII and CP1252 bytes
agree (0xE1 -> 0xC1; 0xB5 and 0xDF stay).  NOT TESTED: the int -> text
conversion itself (still stubbed with fixture digits), the real run-time
CRT tables (planted), the real FindKey / GetArea / GetVariables bodies,
SEH unwind.
"""

import struct as _s

_CASE = {
    'name': 'CtrlAltDelete_CheckVar',
    'short': 'CtrlAltDelete_CheckVar',
    'exe': 0x4ED730,
    'ours': ('map', '?CtrlAltDelete_CheckVar@@YAXVCString@@0@Z'),
    'convention': 'cdecl',
    'this_class': None,   # free function, no this
    'this_size': 0,       # cdecl: no this is pushed (c428ad0 shape)
    'members': (), 'field_mapped': False,  # free function, no members
    'returns': 'void',
    'extra': {
        # exe listing literals / ours via the build map
        'mkup_orig': 0x7FD0F0,   # CString::MakeUpper 0x4ED75A/0x4ED763
        'mkup_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'cc_orig': 0x7FC98F,     # CString::CString(const CString&) temps
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'opstr_orig': 0x7FCD57,  # CString::operator=(LPCSTR) @0x4ED7F2 etc.
        'opstr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'dctor_ours': ('map', '??0CString@@QAE@XZ'),  # exe inlines (0x8C1758)
        'opass_orig': 0x7FCD07,  # CString::operator=(const CString&)
        'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'appx_orig': 0x7FCFAA,   # CString::operator+=(LPCTSTR)
        'appx_ours': ('map', '??YCString@@QAEAAV0@PBD@Z'),
        'appr_orig': 0x7FCFE6,   # CString::operator+=(const CString&)
        'appr_ours': ('map', '??YCString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,   # CString::~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'fmt_orig': 0x7FAEE8,    # CString::Format (varargs)
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'gog_orig': 0x40CB10,    # CBaldurChitin::GetObjectGame
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gvg_orig': 0x4286A0,    # CInfGame::GetVariables
        'gvg_ours': ('map', '?GetVariables@CInfGame@@QAEPAVCVariableHash@@XZ'),
        'ga_orig': 0x5B7510,     # CInfGame::GetArea(CString)
        'ga_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
        'gva_orig': 0x453090,    # CGameArea::GetVariables
        'gva_ours': ('map', '?GetVariables@CGameArea@@QAEPAVCVariableHash@@XZ'),
        'gn_orig': 0x4EDA30,     # CVariable::GetName (sret)
        'gn_ours': ('map', '?GetName@CVariable@@QAE?AVCString@@XZ'),
        'grs_orig': 0x78AA30,    # CResRef::GetResRefStr (sret)
        'grs_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
        'dt_orig': 0x4EC1C0,     # CtrlAltDelete_DisplayText(CString)
        'dt_ours': ('map', '?CtrlAltDelete_DisplayText@@YAXVCString@@@Z'),
    },
}

CASE = _CASE

# exe image literals (exe-side pins are allowed)
EXE_EMPTY_STR = 0x8C1758  # exe's inlined CString() loads this static
EXE_PCT_D = 0x8A64C4      # "%d" passed to Format (0x4ED7DC push)
EXE_M_INT = 0x28          # exe CVariable::m_intValue (Format lea site)
HK_FINDKEY = 0x210        # shared STUB_PAGE hook for the FindKey vcall


def build(side, inp, pe, addrs, ctx):
    from machine import UcError
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    import layout
    # ours' live CVariable::m_intValue offset (never pinned as a literal)
    m_int_ours = layout.nested_offset(ctx['pdb'], 'CVariable', ('m_intValue',))
    # deterministic per-side allocation order -> identical blob addresses
    BLK_PTR[0] = BLK_LO
    ncell = blk_alloc(4)      # holds nameblob+12: the pushed sName object
    scell = blk_alloc(4)      # holds sblob+12: the pushed sScope object
    stext = blk_alloc(0x800)  # sText blob: full DisplayText message
    sval = blk_alloc(0x100)   # sValue blob: the rendered digits
    nblob = blk_alloc(0x80)   # GetName sret target (the name chars)
    sblob = blk_alloc(0x80)   # the sScope chars
    rblob = blk_alloc(0x40)   # GetResRefStr sret target
    vh = blk_alloc(0x40)      # CVariableHash fixture
    var = blk_alloc(0x40)     # CVariable fixture
    parea = blk_alloc(0x40)   # CGameArea fixture
    fvt = blk_alloc(0x10)     # planted CVariableHash vtable
    ig = blk_alloc(0x40)      # CInfGame fixture
    hk = STUB_PAGE + HK_FINDKEY

    name = inp['name'].encode('latin-1')
    scope = inp['scope'].encode('latin-1')
    digits = str(inp['value']).encode('latin-1') if inp.get('found') else b'0'
    assert len(digits) <= 2, 'keep the %d patch inside "%d\\0"'

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                (('sName', ncell, 4, 'val'), ('sScope', scell, 4, 'val')))
    # CStringData headers (nRefs -1 locked, spare nAllocLength) + chars
    m.uc.mem_write(ncell, _s.pack('<I', nblob + 12))
    m.uc.mem_write(scell, _s.pack('<I', sblob + 12))
    m.uc.mem_write(stext, _s.pack('<iii', -1, 0, 0x800))
    m.uc.mem_write(stext + 12, b'\0')
    m.uc.mem_write(sval, _s.pack('<iii', -1, 0, 0x100))
    m.uc.mem_write(sval + 12, b'\0')
    m.uc.mem_write(nblob, _s.pack('<iii', -1, len(name), 0x40))
    m.uc.mem_write(nblob + 12, name + b'\0')
    m.uc.mem_write(sblob, _s.pack('<iii', -1, len(scope), 0x40))
    m.uc.mem_write(sblob + 12, scope + b'\0')
    m.uc.mem_write(rblob, _s.pack('<iii', -1, 6, 0x20))
    m.uc.mem_write(rblob + 12, b'AR1234\0')
    # CVariable fixture: value visible at BOTH offsets (exe +0x28 literal,
    # ours' live layout offset) so either side's real reads see the same.
    # Second read: every other dword of the fixture is a distinct decoy and
    # the value Format receives is recorded, so a read of any other member
    # shows up as a DIFF (mutation: value moved to +0x2C on ours only)
    for _i in range(0x10):
        m.uc.mem_write(var + 4 * _i, _s.pack('<I', 0x7F000000 + 4 * _i))
    m.uc.mem_write(var + EXE_M_INT, _s.pack('<i', inp.get('value', 0)))
    m.uc.mem_write(var + m_int_ours, _s.pack('<i', inp.get('value', 0)))
    # CVariableHash virtual dispatch: plant the hook in vtable slots 4
    # AND 8 plus the same offsets directly at vh (exe vcalls [vptr+4]
    # @0x4ED7B7; ours loads [vptr+8] into ESI and calls it @0x7CEAEB-FB
    # and @0x7CEC01-11 -- one shared hook covers either codegen)
    m.uc.mem_write(vh, _s.pack('<I', fvt))
    m.uc.mem_write(fvt + 4, _s.pack('<I', hk))
    m.uc.mem_write(fvt + 8, _s.pack('<I', hk))
    m.uc.mem_write(vh + 4, _s.pack('<I', hk))
    m.uc.mem_write(vh + 8, _s.pack('<I', hk))
    if side == 'orig':
        # feed the exe's INLINED CString default ctor (c7b6650 idiom) and
        # patch the "%d" literal bytes for the Format stub (exe literal)
        m.uc.mem_write(EXE_EMPTY_STR, _s.pack('<I', sval + 12))
        if inp.get('found'):
            m.uc.mem_write(EXE_PCT_D, digits + b'\0')
    else:
        if inp.get('found'):
            # ours' "%d" .rdata literal, found at runtime by scanning
            # ours' CheckVar for a `push imm32` whose target bytes are
            # literally "%d\\0" -- no ours address literal anywhere
            base = addrs['ours']
            code = bytes(m.uc.mem_read(base, 0x400))
            lit = None
            for i in range(len(code) - 5):
                if code[i] == 0x68:
                    imm = int.from_bytes(code[i + 1:i + 5], 'little')
                    try:
                        hit = bytes(m.uc.mem_read(imm, 3)) == b'%d\x00'
                    except UcError:
                        continue        # push of a small constant, unmapped
                    if hit:
                        lit = imm
                        break
            assert lit, '"%d" literal not found in ours CheckVar pushes'
            m.uc.mem_write(lit, digits + b'\0')
        # ours' CString() (compat Empty() singleton would COW-copy on the
        # first write) -> init_cstr straight onto the shared sValue blob
        m.add_stub({'name': 'CString::CString', 'kind': 'func',
                    'addr': addrs['dctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'init_cstr',
                    'val': sval + 12, 'inline_ok': True})

    # record-only no-op: inputs are pre-uppercased so the in-place mutate
    # is a no-op on both sides.  Second read: the receiver's m_pchData is
    # recorded (scope first, then name); a set with 'realmkup' leaves the
    # stub out and both sides run their REAL MakeUpper on lower-case input
    if not inp.get('realmkup'):
        m.add_stub({'name': 'CString::MakeUpper', 'kind': 'func',
                    'addr': addrs['mkup_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'arg_dwords': {0: [0]}})
    elif side == 'orig':
        # REAL MakeUpper = GetLength + CRT strupr 0x7EB13E.  The CRT's
        # start-up never ran in emu: plant what it builds (setSBUpLow over
        # the ANSI code page, CP1252): the class byte at 0xA1AD61+c carries
        # the lower-case bit 0x20 (0x4 = lead byte, never set for 1252) and
        # 0xA1AC60+c is the upper-case map.  Derived from the codec, not
        # from ours' table.  The lock/unlock pair (0x7EDDDD/0x7EDE3E) is a
        # no-op: the critical-section table 0x8C23F8 is empty in emu.
        ctype = bytearray(0x100)
        upper = bytearray(range(0x100))
        for c in range(0x100):
            try:
                ch = bytes([c]).decode('cp1252')
                u = ch.upper().encode('cp1252')
            except UnicodeError:
                continue
            if len(u) == 1 and ch.islower():
                ctype[c] = 0x20
                upper[c] = u[0]
        m.uc.mem_write(0xA1AD61, bytes(ctype))
        m.uc.mem_write(0xA1AC60, bytes(upper))
        for a in (0x7EDDDD, 0x7EDE3E):
            m.add_stub({'name': 'CRT lock', 'kind': 'func', 'addr': a,
                        'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                        'default': {'ret': 0}, 'inline_ok': True})
    # sText construction: every text-building primitive appends its REAL
    # bytes onto the shared sText blob, so the blob ends up holding the
    # complete DisplayText argument in call order
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'func',
                'addr': addrs['opstr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'append_str',
                'at': stext + 12, 'arg_masks': [0, 0]})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'func',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx', 'deref': True,
                'arg_masks': [0, 0], 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=', 'kind': 'func',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'append_ref',
                'at': stext + 12, 'arg_masks': [0, 0]})
    m.add_stub({'name': 'CString::operator+=(LPCTSTR)', 'kind': 'func',
                'addr': addrs['appx_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'append_str',
                'at': stext + 12, 'arg_masks': [0, 0]})
    m.add_stub({'name': 'CString::operator+=(const CString&)', 'kind': 'func',
                'addr': addrs['appr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'append_ref',
                'at': stext + 12, 'arg_masks': [0, 0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'func',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'arg_dwords': {0: [0]}})
    # sValue.Format("%d", ...): appends the per-set patched digits; the
    # conversion itself is stubbed away on both sides (see docstring)
    m.add_stub({'name': 'CString::Format', 'kind': 'func',
                'addr': addrs['fmt_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0, 'action': 'append_str',
                'at': sval + 12, 'arg_masks': [0, 0, 0, None],
                'arg_cstr': [False, False, True, False]})
    # object graph: shared fixture rets compare equal on both sides
    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'func',
                'addr': addrs['gog_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': ig}})
    m.add_stub({'name': 'CInfGame::GetVariables', 'kind': 'func',
                'addr': addrs['gvg_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': vh}})
    m.add_stub({'name': 'CInfGame::GetArea', 'kind': 'func',
                'addr': addrs['ga_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': parea if inp.get('area') else 0},
                'arg_dwords': {1: [0]}})
    m.add_stub({'name': 'CGameArea::GetVariables', 'kind': 'func',
                'addr': addrs['gva_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': vh}})
    # sret CString getters: store the fixture blob pointer into the
    # caller's hidden sret slot (stack, dropped from write seq); the
    # pointer survives in EAX for the caller's operator+= source push
    m.add_stub({'name': 'CVariable::GetName', 'kind': 'func',
                'addr': addrs['gn_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'store_arg',
                'k': 0, 'sref': 0, 'val': nblob + 12, 'arg_masks': [None, 0]})
    m.add_stub({'name': 'CResRef::GetResRefStr', 'kind': 'func',
                'addr': addrs['grs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'store_arg',
                'k': 0, 'sref': 0, 'val': rblob + 12, 'arg_masks': [None, 0]})
    # exe DisplayText ends `ret 4` @0x4EC241 (callee pops the by-value
    # CString temp); ours is cdecl (caller cleans) -> per-side pops
    m.add_stub({'name': 'CtrlAltDelete::DisplayText', 'kind': 'func',
                'addr': addrs['dt_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 0}, 'arg_masks': [0, 0],
                'arg_dwords': {1: [0]}})
    m.add_stub({'name': 'CVariableHash::FindKey', 'kind': 'func',
                'addr': hk, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': var if inp.get('found') else 0},
                'arg_dwords': {1: [0]}})
    return m


SETS = {
    'global-hit': dict(scope='GLOBAL', name='MYVAR', found=True, value=42),
    'global-miss': dict(scope='GLOBAL', name='NOPE', found=False, value=0),
    'area-hit': dict(scope='AR1234', name='FOO', found=True, value=7,
                     area=True),
    'area-miss': dict(scope='AR1234', name='GONE', found=False, value=0,
                      area=True),
    'area-null': dict(scope='LOCALS', name='X', found=False, value=0,
                      area=False),
    'global-hit-zero': dict(scope='GLOBAL', name='ZERO', found=True, value=0),
    'global-hit-neg': dict(scope='GLOBAL', name='NEG', found=True, value=-1),
    'global-miss-empty': dict(scope='GLOBAL', name='', found=False, value=0),
    # ---- second read (Task 259) ----
    # the strcmp dispatch edge: a prefix or a longer string is NOT "GLOBAL"
    'scope-prefix-globalx': dict(scope='GLOBALX', name='MYVAR', found=True,
                                 value=42, area=True),
    'scope-globa': dict(scope='GLOBA', name='MYVAR', found=False, value=0,
                        area=True),
    'scope-empty': dict(scope='', name='X', found=True, value=5, area=True),
    'scope-global-space': dict(scope='GLOBAL ', name='Y', found=True,
                               value=9, area=False),
    # a NULL area returns before FindKey: 'found' would be True
    'area-null-found': dict(scope='AR1234', name='Z', found=True, value=3,
                            area=False),
    # lower-case tokens: both sides run their REAL MakeUpper (no stub)
    'lower-scope-global': dict(scope='global', name='myvar', found=True,
                               value=42, realmkup=True),
    'mixed-case-global-miss': dict(scope='gLoBaL', name='MyVar', found=False,
                                   value=0, realmkup=True),
    'lower-area-hit': dict(scope='ar1234', name='foo', found=True, value=3,
                           area=True, realmkup=True),
    'lower-global-hit-neg': dict(scope='Global', name='neg', found=True,
                                 value=-7, realmkup=True),
    # CP1252 lower-case byte in the name (0xE1 -> 0xC1 through the planted
    # exe table and ours' own g_case table)
    'lower-cp1252-global-miss': dict(scope='gLoBal', name='v\xe1r', found=False,
                                      value=0, realmkup=True),
    'lower-cp1252-area-hit': dict(scope='ar12\xf6', name='n\xe0me', found=True,
                                  value=99, area=True, realmkup=True),
    # 0xB5 (micro sign) and 0xDF (sharp s) have no single-byte upper case:
    # every table leaves them alone
    'lower-nocase-bytes': dict(scope='global', name='a\xb5b\xdfc', found=True,
                               value=5, realmkup=True),
}
