"""0x410B40 CAIScriptFile::ParseTrigger(CString sData) -- parse one
'!TRIGGER(params)' script line into the current CAICondition.

exe end ~0x414EB0; ours src/CAIScriptFile.cpp `// 0x410B40` (ParseTrigger
returns SHORT, so 'returns' is 'u16').  The body is pure branch logic
over CString values, so every CString-producing callee is stubbed on
BOTH sides with the same names and the same scripted results; the real
code under test is ParseTrigger's own inline control flow: the '!' head
strip (flags |= 1 then sData = sData.Right(len-1)), the
ReadToChar/ReadAfterChar split on '(', the IsEmpty gate, the
DecodeTriggerID -> GetIdLine -> DecodeTriggerType(paramCount&) chain,
the comma-count warning block (comma loop walks triggerIdLine inline:
GetLength at [ptr-8], chars at [ptr+i]), the switch(triggerType) arms
(4 = ParseObjectType cause, 6 = GetParameter/GetConstFile/ParseInt
specifics), the tail CAIObjectType operator= + CAICondition::Add, and
the -1 early returns.

Honest data: the sData argument arrives as a by-value CString pushed in
an arg block (mode 'val' holding the m_pchData dword); every blob is a
case-owned VC6 CStringData fixture (nRefs -1 at ptr-12, nDataLength at
ptr-8, nAllocLength at ptr-4, chars at ptr) preseeded via preseed_heap
in the SAME order on both sides, so all blob addresses -- and hence
every recorded write value (the '!' arm's sData re-assignment lands in
the 'arg:sdata' block) -- compare EQUAL absolutely.  Per-set string
results (Right/Left/ReadToChar/ReadAfterChar/GetIdLine/GetParameter/
GetConstFile on a fixed input) are Python constants baked into the
scripted stubs.

Watched (inline_ok=False, form the compared stream): ReadToChar,
ReadAfterChar, GetIdLine, DecodeTriggerID, DecodeTriggerType (rets_writes
slot 1 = the LONG&: the writes mechanism writes THROUGH stack_args[slot]
-- machine.py:659 -- which is what paramCount's uninitialized local at
src/CAIScriptFile.cpp:221 needs), ParseError, ParseObjectType,
ParseInt, GetParameter, GetConstFile, CAIObjectType::operator=,
CAIObjectType ctor (the all-default-args 9-arg ctor our headers use for
`CAIObjectType cause;`), CAITrigger ctor, CAICondition::Add (this =
[this+m_curCondition]).

Invisible substrate (inline_ok=True): CString operator= (exe 0x7FCD07,
ours ??4 -- assign_ecx deref=True), the exe's share-flavoured op=
0x7FC98F (arg = const CString&, refcount bump import -- never run
real), ours' copy-ctor (MSVC marshals by-value CString args by copy;
the exe moves the buffer via the same op=), CString ctor(LPCTSTR) on
both sides (assign_ecx deref=False: store the RAW literal ptr so
ParseError's arg_cstr reads each image's own literal and the content
tokens compare), CString default ctor + dtor (no-ops), CString::Right/
Left (scripted sret), ours' ??1CAIObjectType (exe inlines it), ours'
@__security_check_cookie (cdecl), ours' operator+/+= trio (defensive;
the warning block is reached by no set).

exe-side by-value marshalling checked at 0x410D07/0x410E10/0x410C8D:
ParseError's literal temp = push literal; call ctor(LPCTSTR); the temp
slot IS the pushed arg slot (pop 4 restores it); DecodeTriggerID's
by-value CString arg = the pushed content dword (same planted ptr).

Known exe/ours watched-count asymmetries OUTSIDE the driven paths
(global counts, not per-set): exe ReadAfterChar x28 vs ours x27 and exe
CAIObjectType::operator= x8 vs ours x7 -- the extra exe op= is the
DEFAULT switch arm (exe assigns `cause` after ParseError there, ours
does not); no driven set enters the default arm.

Sets: 'arm4-takepartyitem' (full success: '!' strip, arm 4 cause,
op= x2, Add, ret 1), 'empty-element' (no '(' in the line -> "Invlaid
trigger: No Opening bracket '('" -> ret -1, ParseError arg_cstr pins
the literal), 'bad-id' (DecodeTriggerID -1 -> ret -1 after GetIdLine),
'arm6-parseint' (arm 6: GetParameter/GetConstFile/ParseInt, no
ParseObjectType, ret 1).

Precedents: c405f60 (thiscall stub layout, per-side layout seams),
c402940 (planted-CRes shape).
"""

import struct
from pathlib import Path

# Frozen exe-side helper addresses (listing-verified; the exe image
# never changes).  Ours resolves live through the build map by symbol.
EXE = {
    'rtc': 0x41DF20,   # CAIScriptFile::ReadToChar(const CString&, char)
    'rac': 0x41DFE0,   # CAIScriptFile::ReadAfterChar(const CString&, char)
    'gil': 0x414F40,   # CAIScriptFile::GetIdLine(CAIIdList&, CString&)
    'dti': 0x41CDB0,   # CAIScriptFile::DecodeTriggerID(CString)
    'dtt': 0x414FA0,   # CAIScriptFile::DecodeTriggerType(CString, LONG&)
    'gcf': 0x415010,   # CAIScriptFile::GetConstFile(CString)
    'gp': 0x420AD0,    # CAIScriptFile::GetParameter(short, CString&)
    'pi': 0x41D250,    # CAIScriptFile::ParseInt(CString, CString)
    'pe': 0x41D310,    # CAIScriptFile::ParseError(CString)
    'pot': 0x41D3C0,   # CAIScriptFile::ParseObjectType(CString&)
    'otop': 0x40B6E0,  # CAIObjectType::operator=(const CAIObjectType&)
    'otct': 0x40AE80,  # CAIObjectType 9-arg all-default ctor
    'tgct': 0x420DC0,  # CAITrigger::CAITrigger(WORD, int)
    'add': 0x404090,   # CAICondition::Add(const CAITrigger&)
    'csop': 0x7FCD07,  # CString::operator=(const CString&)
    'csshare': 0x7FC98F,  # CString share-flavoured op= (import bump)
    'cspbd': 0x7FCC88,  # CString::CString(LPCTSTR)
    'csdt': 0x7FCC1A,  # CString::~CString
    'csright': 0x7FA9F6,
    'csleft': 0x7FAA72,
}

OURS = {
    'rtc': ('map', '?ReadToChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
    'rac': ('map', '?ReadAfterChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
    'gil': ('map', '?GetIdLine@CAIScriptFile@@QAE?AVCString@@AAVCAIIdList@@AAV2@@Z'),
    'dti': ('map', '?DecodeTriggerID@CAIScriptFile@@QAEFVCString@@@Z'),
    'dtt': ('map', '?DecodeTriggerType@CAIScriptFile@@QAEFVCString@@AAH@Z'),
    'gcf': ('map', '?GetConstFile@CAIScriptFile@@QAE?AVCString@@V2@@Z'),
    'gp': ('map', '?GetParameter@CAIScriptFile@@QAE?AVCString@@FV2@@Z'),
    'pi': ('map', '?ParseInt@CAIScriptFile@@QAEHVCString@@0@Z'),
    'pe': ('map', '?ParseError@CAIScriptFile@@QAEXVCString@@@Z'),
    'pot': ('map', '?ParseObjectType@CAIScriptFile@@QAE?AVCAIObjectType@@AAVCString@@@Z'),
    'otop': ('map', '??4CAIObjectType@@QAEAAV0@ABV0@@Z'),
    'otct': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
    'otdt': ('map', '??1CAIObjectType@@QAE@XZ'),
    'tgct': ('map', '??0CAITrigger@@QAE@FH@Z'),
    'add': ('map', '?Add@CAICondition@@QAEXABVCAITrigger@@@Z'),
    'csop': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    'cscopy': ('map', '??0CString@@QAE@ABV0@@Z'),
    'cspbd': ('map', '??0CString@@QAE@PBD@Z'),
    'csdef': ('map', '??0CString@@QAE@XZ'),
    'csdt': ('map', '??1CString@@QAE@XZ'),
    'csright': ('map', '?Right@CString@@QBE?AV1@H@Z'),
    'csleft': ('map', '?Left@CString@@QBE?AV1@H@Z'),
    'sec': ('map', '@__security_check_cookie@4'),
    'opplus': ('map', '??H@YA?AVCString@@PBDABV0@@Z'),
    'opplus2': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
    'opplusd': ('map', '??YCString@@QAEAAV0@D@Z'),
}

CASE = {
    'name': 'CAIScriptFile::ParseTrigger',
    'short': 'CAIScriptFile::ParseTrigger',
    'exe': 0x410B40,
    'ours': 'CAIScriptFile::ParseTrigger',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xEE,
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # EXE and OURS share key names; pick the side's table FIRST so the
    # stub for each name lands on that side's own address.
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    this = blk_alloc(0xEE)
    cond = blk_alloc(0x10)
    sd = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sdata', sd, 4, 'val')])

    # Per-image layout seams: exe frozen (listing), ours live from the
    # build PDB.  The exe layout is CAIScriptFile's port invariant
    # (commit 65ff652a5), so ours' offsets land on the same values.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        csf = layout.our_offsets(pdb, 'CAIScriptFile')
        cond_off = csf['m_curCondition'][0]
        trig_off = csf['m_triggers'][0]
    else:
        cond_off, trig_off = 0x0E, 0x6E

    def blob(text):
        b = text.encode('latin-1')
        hdr = struct.pack('<iii', -1, len(b), len(b))
        base = m.preseed_heap(len(hdr) + len(b) + 1, hdr + b + b'\0', 0xFF)
        return base + len(hdr)          # m_pchData

    # Same plant order on both sides => identical absolute addresses,
    # so recorded write VALUES (not just tokens) compare equal.
    b_sline = blob(inp['sline'])
    b1 = blob(inp['right'])
    b2 = blob(inp['element'])
    b3 = blob(inp['after'])
    b4 = blob(inp['idline'])
    b5 = blob(inp['left'])
    b6 = blob(bytes(12).decode('latin-1'))   # CAIObjectType temp
    b7 = blob(inp['constfile'])
    b8 = blob(inp['param1'])

    m.uc.mem_write(this + cond_off, struct.pack('<I', cond))
    m.set_arg('sdata', 0, struct.pack('<I', b_sline))

    def watch(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    hide = {'inline_ok': True}

    def sub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(hide)
        spec.update(kw)
        m.add_stub(spec)

    # --- watched, scripted callees -----------------------------------
    watch('CAIScriptFile::ReadToChar', 'rtc', 3, 12,
          arg_cstr=[None, None, True], ret='arg0',
          rets_writes=[[(0, [b2])]])
    watch('CAIScriptFile::ReadAfterChar', 'rac', 3, 12,
          arg_cstr=[None, None, True], ret='arg0',
          rets_writes=[[(0, [b3])] * inp['rac_calls']])
    watch('CAIScriptFile::GetIdLine', 'gil', 3, 12,
          ret='arg0',
          rets_writes=[[(0, [b4])]] if inp['gil'] else [])
    watch('CAIScriptFile::DecodeTriggerID', 'dti', 1, 4,
          arg_cstr=[None, True],
          rets=[inp['id_ret']] if inp['id_ret'] is not None else [])
    watch('CAIScriptFile::DecodeTriggerType', 'dtt', 2, 8,
          arg_cstr=[None, True, None],
          rets=[inp['dtype']] if inp['dtype'] is not None else [],
          rets_writes=[[(1, [inp['pc']])]] if inp['pc'] is not None else [])
    watch('CAIScriptFile::ParseError', 'pe', 1, 4,
          arg_cstr=[None, True], default={'ret': 0})
    watch('CAIScriptFile::ParseObjectType', 'pot', 2, 8,
          arg_cstr=[None, None, True], ret='arg0',
          rets_writes=[[(0, [b6])]] if inp['pot'] else [])
    watch('CAIScriptFile::ParseInt', 'pi', 2, 8,
          arg_cstr=[None, True, True],
          rets=[inp['int_ret']] if inp['int_ret'] is not None else [])
    watch('CAIScriptFile::GetParameter', 'gp', 3, 12,
          ret='arg0',
          rets_writes=[[(0, [b8])]] if inp['gp'] else [])
    watch('CAIScriptFile::GetConstFile', 'gcf', 2, 8,
          arg_cstr=[None, True], ret='arg0',
          rets_writes=[[(0, [b7])]] if inp['gcf'] else [])
    watch('CAIObjectType::operator=', 'otop', 1, 4,
          default={'ret': 0}, rets_writes=[])
    watch('CAIObjectType::CAIObjectType', 'otct', 11, 44,
          default={'ret': 0}, ret='ecx')
    watch('CAITrigger::CAITrigger', 'tgct', 2, 8,
          default={'ret': 0}, ret='ecx')
    watch('CAICondition::Add', 'add', 1, 4,
          default={'ret': 0})

    # --- invisible CString substrate ---------------------------------
    sub('CString::operator=', 'csop', 1, 4, action='assign_ecx')
    sub('CString::Left', 'csleft', 2, 8, ret='arg0',
        rets_writes=[[(0, [b5])]] if inp['left_call'] else [])
    sub('CString::Right', 'csright', 2, 8, ret='arg0',
        rets_writes=[[(0, [b1])]])
    sub('CString::~CString', 'csdt', 0, 0, default={'ret': 0})
    if side == 'orig':
        sub('CString::operator=share', 'csshare', 1, 4, action='assign_ecx')
        sub('CString::CString(LPCTSTR)', 'cspbd', 1, 4,
            action='assign_ecx', deref=False)
    else:
        sub('CString::CString(const CString&)', 'cscopy', 1, 4,
            action='assign_ecx')
        sub('CString::CString(LPCTSTR)', 'cspbd', 1, 4,
            action='assign_ecx', deref=False)
        sub('CString::CString()', 'csdef', 0, 0, default={'ret': 0})
        sub('CAIObjectType::~CAIObjectType', 'otdt', 0, 0,
            default={'ret': 0})
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    **hide})
        for nm, k in (('CString operator+(LPCTSTR, const CString&)',
                       'opplus'),
                      ('CString operator+(const CString&, const CString&)',
                       'opplus2'),
                      ('CString::operator+=', 'opplusd')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': a[k],
                        'conv': 'thiscall' if k == 'opplusd' else 'cdecl',
                        'nargs': 2 if k == 'opplus' else
                        (2 if k == 'opplus2' else 1),
                        'pop': 8 if k != 'opplusd' else 4,
                        'default': {'ret': 0}, **hide})

    return m


W = dict(sline='!TakePartyItem(O)', right='TakePartyItem(O)',
         element='TakePartyItem', after='O)', idline='TakePartyItem(O)',
         left='O', constfile='', param1='', rac_calls=2, gil=True,
         id_ret=5, dtype=4, pc=1, pot=True, int_ret=42, gp=True,
         gcf=True, left_call=True)

SETS = {
    # Full success: '!' strip, element 'TakePartyItem', id 5, type 4,
    # pc 1 (0 commas == pc-1 -> no warning), arm 4: Left('O)',0)='O',
    # ParseObjectType, operator= x2 (cause + tail), Add, ret 1.
    'arm4-takepartyitem': dict(W),
    # No '(' anywhere: ReadToChar gives '' -> IsEmpty -> ParseError
    # "Invlaid trigger: No Opening bracket '('" -> ret -1.  No
    # DecodeTriggerID/GetIdLine/DecodeTriggerType.
    'empty-element': dict(W, sline='!NoBracket', right='NoBracket',
                          element='', after='NoBracket', rac_calls=1,
                          gil=False, id_ret=None, dtype=None, pc=None,
                          pot=False, int_ret=None, gp=False, gcf=False,
                          left_call=False),
    # DecodeTriggerID -1: GetIdLine still runs first, then ret -1.
    'bad-id': dict(W, sline='!BadThing(O)', right='BadThing(O)',
                   element='BadThing', after='O)', idline='BadThing(O)',
                   id_ret=-1, dtype=None, pc=None, pot=False,
                   int_ret=None, gp=False, gcf=False),
    # Arm 6: GetParameter/GetConstFile/ParseInt, no ParseObjectType,
    # no operator= (cause untouched), Add, ret 1.
    'arm6-parseint': dict(W, sline='!OpenDoor(9)', right='OpenDoor(9)',
                          element='OpenDoor', after='9)',
                          idline='OpenDoor(9)', left='9',
                          id_ret=12, dtype=6, pc=0, pot=False,
                          int_ret=9, param1='0', constfile='0'),
}
