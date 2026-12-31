"""Differential emu case: CLUAConsole::Execute(CString) @ 0x5838A0.

Body (docs/evidence/5838A0.md): 0x5838A0-0x583DF1 (ret 4), thiscall,
ecx = console, one by-value CString param. Entry: SEH frame (fs:[0]
push/pop -- emu GDT/TIB at 0x62000000 handles it), sLine(sInput) copy
ctor, inline GetLength ([data-8]) early-out to the epilogue on empty,
MakeUpper, Find(':'), sLine = Left(nColon), EncodeCommandWord prefix
gate -- the exe calls ecw ONCE and strcmp()s the encoded temp against
the BAKED "CTRLALTDELETE" literal at 0x8AF630 (cdecl strcmp 0x7E7A54,
add esp,8 caller-clean, je = match), while ours calls ecw TWICE
(src line 405) and compares via CStringCompare -- ecw is inline_ok on
both sides and the cmp's literal slot is masked (per-image address;
ours' second ecw result is the same planted encp blob, so slot 0
compares natively). Refusal path (bad prefix, no colon, empty):
builds the "Nice try cheater!" temp via cc 0x7FCC88 with the literal
pointer (ours: ??0PBD literal ctor), DisplayText (exe: thiscall on the
esi+0x38 lane; ours: cdecl free fn -- declared cdecl on BOTH sides so
the exe's ecx lane drops out; per-side pop 4/0 because the exe callee
pops its stack arg and ours' caller cleans), field_0 untouched, jmp
epilogue. Equal path: sLine = sInput (opass), Right(len-nColon-1),
opass, dtor, MakeUpper, Find('('), nParen<1 -> field_0=-1 (native
[esi] write) + CNF + Left(-1) + ResolveCommand + native GetLength
(0x41E160 thunk, reads the planted blob -- NO stub, ours inlines) +
Right(len-nParen-1) + ParseArgs. ResolveCommand/ParseArgs are stubbed
(both thiscall on the console; the exe leaves the Left/Right result
temp on the stack top as the by-value arg, ours pushes its own temp --
both normalize to STACK*). Their per-arm EncodeCommandWord compares
and field_0/field_10 effects are HIDDEN by the stubs: field_0 and the
field_10 array data are pre-planted identically on both sides from the
sim (exe reads m_pData at [esi+0x14] via a NATIVE deref -- VC6 inlined
CArray::GetAt -- and ours' vector begin sits at this+0x14 too, both
pointing at the planted LIST_SCRATCH values).

Dispatch: nId = field_0-12, byte table 0x583E34, jump table 0x583DF4.
Driven arms: HANS 0x4ED2C0 (lea ecx,[esi+0x40], no stack args),
ENABLECHEATKEYS 0x4EC350 (lane esi+0x38; count 0 -> literal 1, count 1
-> GetAt(0); count>1 silently skips -- dec/jne tail), ADDGOLD 0x4ECAB0
and SETCURRENTXP 0x4EC370 (lane esi+0x38, arg = native [m_pData[0]];
count != 1 -> field_0=-2 native write + CNF at 0x584320 thiscall on
the console). All handlers are exe-side thiscall-on-lane vs ours-side
cdecl free fns: declared cdecl on BOTH sides (ecx drops out, arg
values compare natively), per-side pop (exe callee pops 4, ours 0).
CountArgs 0x584420 and CNF are thiscall ON THE CONSOLE on both sides
(planted this compares natively). Arms write only field_0 (compared);
the tail dtor + SEH restore + epilogue (fs:[0] restore) are inline_ok
compiler traffic, as are cc/opass/dtor/??0PBD/??0XZ.

Fixture: same CStringData blob idiom as c5840e0 (25+len allocs, header
1/len/0x40 at ptr-12, 0x100 NUL pad). Find/Left/Right/MakeUpper are
mechanism-stubbed on both sides under the same names (VC6 MBCS CRT
machinery unmapped in the emu world, c5840e0 precedent); sLine's ecx
is a per-side STACK address so it is masked everywhere it is recorded.
Sets 1-9, each a distinct claimed path: empty (silent), bad prefix
(cmp=1 + DisplayText), no colon (DisplayText), no paren (field_0=-1 +
CNF), HANS, ENABLECHEATKEYS (count 0 -> 1), ADDGOLD (count 1 -> 500),
SETCURRENTXP (count 1 -> 123456), ADDGOLD bad count (count 2 ->
field_0=-2 + CNF).

Task 260, sets 10-39: every dispatcher arm and every CountArgs shape.
The command word picks ResolveCommand's id (planted field_0), the shape
arm and the handler (CMDS). CountArgs is scripted with _count(), which
restates the 0x5844C4 table: 1 = value count must be 1; 2 = exactly one
text, then value count + 1; 3 = two texts; 5 = two texts and one value;
6 = the value count. Quoted arguments fill the token store (field_24 is
planted as a CArray, m_pData this+0x28 and m_nSize this+0x2C), numbers
the value table. EVERY handler is stubbed on both sides (code, cdecl; a
handler the model does not call still gets a stub, default ret 0), so a
call made on one side only is a call-list DIFF and never the real body.
By-value CStrings compare by the token's planted data pointer and its
first four bytes (arg_dwords); CreateItem's three use counts at WORD
width.
- FIRSTAID, MIDAS, EXPLOREAREA, JEFFKATTACKS, JEFFKDEFENDS: no count.
- ADDSPELL: 1 text -> (token, 10); text + value -> (token, value);
  none / 3 -> field_0=-2 + CNF.
- CHECKVAR: two texts -> (token, token); one -> -2 + CNF.
- CREATEITEM: counts 1..4 -> (token, [1,0,0] or the use counts,
  zero-padded); count 0 (no text, or two texts) -> -2 + CNF: the count
  minus one is compared unsigned at 0x583B8C (`ja`). Ours compared
  signed and ran the three-count arm on token 0 of the store: DIFF
  (s23 ERROR, s24 DIFF) before fix d0048eba6.
- ENABLECHEATKEYS: () -> 1; one value -> value; two values -> nothing.
- MOVETOAREA: one text -> (token); none / a value -> -2 + CNF.
- SETCURRENTXP: one value -> value; none -> -2 + CNF.
- SETGLOBAL: two texts + one value -> (token, token, value); two
  values -> -2 + CNF.
- SETCHAPTER: () -> -1; one value -> value; two -> -2 + CNF.
- an id outside 12..39 (planted 40) -> the -3 arm + CNF.
Hidden by the stubs: ResolveCommand's word chain, ParseArgs' split, the
handlers' bodies and GetAt's bounds. The exe's element accessor
0x65F8F0 runs natively; ours inlines the read of [this+0x28].
"""

import struct

CASE = {
    'name': 'CLUAConsole::Execute',
    'short': 'Execute',
    'exe': 0x5838A0,
    'ours': 'CLUAConsole::Execute',
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x40,
    'members': ('field_0',),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'opass_orig': 0x7FCD07, 'opass2_orig': 0x7FCD57,
        'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cc_orig': 0x7FCC88, 'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        # exe-side ABV copy ctor (by-value temps: EncodeCommandWord arg,
        # lane-string copies); ours folds these into its ??0ABV 'cc' stub.
        'ccb_orig': 0x7FC98F,
        'dtor_orig': 0x7FCC1A, 'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'mu_orig': 0x7FD0F0, 'mu_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'find_orig': 0x7FD095, 'find_ours': ('map', '?Find@CString@@QBEHD@Z'),
        'left_orig': 0x7FAA72, 'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'right_orig': 0x7FA9F6, 'right_ours': ('map', '?Right@CString@@QBE?AV1@H@Z'),
        'ecw_orig': 0x5844E0,
        'ecw_ours': ('map', '?EncodeCommandWord@@YA?AVCString@@V1@@Z'),
        'cmp_orig': 0x7E7A54,
        'cmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'res_orig': 0x583E60,
        'res_ours': ('map', '?ResolveCommand@CLUAConsole@@QAEXVCString@@@Z'),
        'par_orig': 0x5840E0,
        'par_ours': ('map', '?ParseArgs@CLUAConsole@@QAEXVCString@@@Z'),
        'cnt_orig': 0x584420,
        'cnt_ours': ('map', '?CountArgs@CLUAConsole@@QAEHXZ'),
        'cnf_orig': 0x584320,
        'cnf_ours': ('map', '?CommandNotFound@CLUAConsole@@QAEXXZ'),
        'dt_orig': 0x4EC1C0,
        'dt_ours': ('map', '?CtrlAltDelete_DisplayText@@YAXVCString@@@Z'),
        'hans_orig': 0x4ED2C0,
        'hans_ours': ('map', '?CtrlAltDelete_Hans@@YAXXZ'),
        'gold_orig': 0x4ECAB0,
        'gold_ours': ('map', '?CtrlAltDelete_AddGold@@YAXI@Z'),
        'eck_orig': 0x4EC350,
        'eck_ours': ('map', '?CtrlAltDelete_EnableCheatKeys@@YAXH@Z'),
        'xp_orig': 0x4EC370,
        'xp_ours': ('map', '?CtrlAltDelete_SetCurrentXP@@YAXI@Z'),
        'pack_orig': 0x4ED250,
        'pack_ours': ('map', '?CtrlAltDelete_AddItemPack@@YAXXZ'),
        'gold500_orig': 0x4ED230,
        'gold500_ours': ('map', '?CtrlAltDelete_AddGold500@@YAXXZ'),
        'spell_orig': 0x4ECC70,
        'spell_ours': ('map', '?CtrlAltDelete_AddSpell@@YAXVCString@@I@Z'),
        'cvar_orig': 0x4ED730,
        'cvar_ours': ('map', '?CtrlAltDelete_CheckVar@@YAXVCString@@0@Z'),
        'citem_orig': 0x4EC870,
        'citem_ours': ('map', '?CtrlAltDelete_CreateItem@@YAXVCString@@GGG@Z'),
        'expl_orig': 0x4ECA80,
        'expl_ours': ('map', '?CtrlAltDelete_SetAreaExplored@@YAXXZ'),
        'mta_orig': 0x4EC250,
        'mta_ours': ('map', '?CtrlAltDelete_MoveToArea@@YAXVCString@@@Z'),
        'sglob_orig': 0x4ECAD0,
        'sglob_ours': ('map', '?CtrlAltDelete_SetGlobal@@YAXVCString@@0I@Z'),
        'schap_orig': 0x4EDAB0,
        'schap_ours': ('map', '?CtrlAltDelete_SetChapter@@YAXH@Z'),
        'jka_orig': 0x4EDF60,
        'jka_ours': ('map', '?CtrlAltDelete_JeffKAttacks@@YAXXZ'),
        'jkd_orig': 0x4EDF80,
        'jkd_ours': ('map', '?CtrlAltDelete_JeffKDefends@@YAXXZ'),
        'lc_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dc_ours': ('map', '??0CString@@QAE@XZ'),
    },
}

ENC = b'\x01\x02'  # encoded-literal stand-in; never deref'd (cmp slot masked)

# Command -> (ResolveCommand's id, CountArgs' shape arm in the 0x5844C4
# table, the dispatcher's handler key).
CMDS = {
    'FIRSTAID': (12, 0, 'pack'), 'HANS': (13, 0, 'hans'),
    'MIDAS': (14, 0, 'gold500'), 'ADDGOLD': (16, 1, 'gold'),
    'ADDSPELL': (17, 2, 'spell'), 'CHECKVAR': (18, 3, 'cvar'),
    'CREATEITEM': (21, 2, 'citem'), 'ENABLECHEATKEYS': (24, 1, 'eck'),
    'EXPLOREAREA': (25, 0, 'expl'), 'MOVETOAREA': (26, 2, 'mta'),
    'SETCURRENTXP': (28, 1, 'xp'), 'SETGLOBAL': (29, 5, 'sglob'),
    'SETCHAPTER': (37, 6, 'schap'), 'JEFFKATTACKS': (38, 0, 'jka'),
    'JEFFKDEFENDS': (39, 0, 'jkd'),
}


def _count(shape, nt, nv):
    """CountArgs (0x584420) for `nt` text and `nv` value arguments."""
    if shape == 1:
        return 1 if nv == 1 else 0
    if shape == 2:
        return nv + 1 if nt == 1 else 0
    if shape == 3:
        return 2 if nt == 2 else 0
    if shape == 5:
        return 3 if (nt == 2 and nv == 1) else 0
    if shape == 6:
        return nv
    return 0


def _sim(cmd):
    """One Python model of Execute's observable traffic per set.

    toks = the token store (field_24) ParseArgs would have filled, vals =
    the value table (field_10); calls = the handler calls the dispatcher
    makes ([key, args], ('t', i) = a copy of token i)."""
    s = cmd.decode('latin1')
    out = dict(f0=0, vals=[], toks=[], find=[], rights=[], cmp=None, dt=0,
               cnf=0, cnt=[], calls=[], lefts=[])
    colon = s.find(':')
    out['find'].append(colon)
    if len(s) == 0:
        return out
    if colon < 1:
        out['dt'] = 1
        return out
    out['lefts'].append(s[:colon].encode('latin1'))
    if s[:colon] != 'CTRLALTDELETE':
        out['cmp'] = 1
        out['dt'] = 1
        return out
    out['cmp'] = 0
    body = s[colon + 1:]
    out['rights'].append(body.encode('latin1'))
    paren = body.find('(')
    out['find'].append(paren)
    if paren < 1:
        out['f0'] = -1
        out['cnf'] = 1
        out['lefts'].append(b'\x01\x02')  # Left(-1) temp, content unread
        out['rights'].append(body.encode('latin1'))  # Right(len-(-1)-1)
        return out
    out['rights'].append(body[paren + 1:].encode('latin1'))
    name = body[:paren]
    args = body[paren + 1:]
    out['f0'] = CMDS.get(name, (0, 0, None))[0]
    if name not in CMDS:
        return out
    for tok in args.rstrip(')').split(','):
        tok = tok.strip()
        if not tok:
            continue
        if tok[0] == '"':
            out['toks'].append(tok.strip('"').encode('latin1'))
        else:
            out['vals'].append(int(tok) & 0xFFFFFFFF)
    nt, nv = len(out['toks']), len(out['vals'])
    _, shape, key = CMDS[name]
    if shape:
        count = _count(shape, nt, nv)
        out['cnt'].append(count)
    c, v = out['calls'], out['vals']
    if key in ('gold', 'xp') and count == 1:
        c.append([key, v[0]])
    elif key == 'mta' and count == 1:
        c.append([key, ('t', 0)])
    elif key == 'eck' and count == 0:
        c.append(['eck', 1])
    elif key == 'eck' and count == 1:
        c.append(['eck', v[0]])
    elif key == 'spell' and count == 2:
        c.append(['spell', ('t', 0), v[0]])
    elif key == 'spell' and count == 1:
        c.append(['spell', ('t', 0), 10])
    elif key == 'cvar' and count == 2:
        c.append(['cvar', ('t', 0), ('t', 1)])
    elif key == 'citem' and 1 <= count <= 4:
        w = [1, 0, 0] if count == 1 else \
            [x & 0xFFFF for x in v[:count - 1]] + [0] * (4 - count)
        c.append(['citem', ('t', 0)] + w)
    elif key == 'sglob' and count == 3:
        c.append(['sglob', ('t', 0), ('t', 1), v[0]])
    elif key == 'schap' and count == 0:
        c.append(['schap', 0xFFFFFFFF])
    elif key == 'schap' and count == 1:
        c.append(['schap', v[0]])
    elif key in ('pack', 'hans', 'gold500', 'expl', 'jka', 'jkd'):
        c.append([key])
    elif key != 'eck':  # eck: any other count is the bare fall-through
        out['f0_end'] = -2  # the dispatcher's own store; the id stays planted
    return out


SETS = {
    'set1-empty': dict(cmd=b''),
    'set2-badprefix': dict(cmd=b'HELLO:ADDGOLD(500)'),
    'set3-nocolon': dict(cmd=b'CTRLALTDELETE'),
    'set4-noparen': dict(cmd=b'CTRLALTDELETE:FOO'),
    'set5-hans': dict(cmd=b'CTRLALTDELETE:HANS()'),
    'set6-eck0': dict(cmd=b'CTRLALTDELETE:ENABLECHEATKEYS()'),
    'set7-addgold': dict(cmd=b'CTRLALTDELETE:ADDGOLD(500)'),
    'set8-xp': dict(cmd=b'CTRLALTDELETE:SETCURRENTXP(123456)'),
    'set9-badcount': dict(cmd=b'CTRLALTDELETE:ADDGOLD(1,2)'),
    # Every dispatcher arm (task 260). Text arguments fill the token store,
    # numbers the value table; CountArgs is scripted from its shape arm.
    's10-firstaid': dict(cmd=b'CTRLALTDELETE:FIRSTAID()'),
    's11-midas': dict(cmd=b'CTRLALTDELETE:MIDAS()'),
    's12-addspell-1': dict(cmd=b'CTRLALTDELETE:ADDSPELL("SPWI304")'),
    's13-addspell-2': dict(cmd=b'CTRLALTDELETE:ADDSPELL("SPWI304",3)'),
    's14-addspell-0': dict(cmd=b'CTRLALTDELETE:ADDSPELL()'),
    's15-addspell-3': dict(cmd=b'CTRLALTDELETE:ADDSPELL("SPWI304",3,4)'),
    's16-checkvar': dict(cmd=b'CTRLALTDELETE:CHECKVAR("ORC","GLOBAL")'),
    's17-checkvar-1': dict(cmd=b'CTRLALTDELETE:CHECKVAR("ORC")'),
    's18-createitem-1': dict(cmd=b'CTRLALTDELETE:CREATEITEM("SW1H01")'),
    's19-createitem-2': dict(cmd=b'CTRLALTDELETE:CREATEITEM("SW1H01",7)'),
    's20-createitem-3': dict(cmd=b'CTRLALTDELETE:CREATEITEM("POTN52",65537,70000)'),
    's21-createitem-4': dict(cmd=b'CTRLALTDELETE:CREATEITEM("POTN52",1,65538,131073)'),
    's22-createitem-5': dict(cmd=b'CTRLALTDELETE:CREATEITEM("SW1H01",1,2,3,4)'),
    's23-createitem-0': dict(cmd=b'CTRLALTDELETE:CREATEITEM()'),
    's24-createitem-2text': dict(cmd=b'CTRLALTDELETE:CREATEITEM("SW1H01","x")'),
    's25-eck-1': dict(cmd=b'CTRLALTDELETE:ENABLECHEATKEYS(0)'),
    's26-eck-2vals': dict(cmd=b'CTRLALTDELETE:ENABLECHEATKEYS(1,2)'),
    's27-explorearea': dict(cmd=b'CTRLALTDELETE:EXPLOREAREA()'),
    's28-movetoarea': dict(cmd=b'CTRLALTDELETE:MOVETOAREA("AR1000")'),
    's29-movetoarea-0': dict(cmd=b'CTRLALTDELETE:MOVETOAREA()'),
    's30-movetoarea-val': dict(cmd=b'CTRLALTDELETE:MOVETOAREA(5)'),
    's31-setglobal': dict(cmd=b'CTRLALTDELETE:SETGLOBAL("X","GLOBAL",7)'),
    's32-setglobal-2vals': dict(cmd=b'CTRLALTDELETE:SETGLOBAL("X","GLOBAL",7,8)'),
    's33-setchapter-0': dict(cmd=b'CTRLALTDELETE:SETCHAPTER()'),
    's34-setchapter-1': dict(cmd=b'CTRLALTDELETE:SETCHAPTER(4)'),
    's35-setchapter-2': dict(cmd=b'CTRLALTDELETE:SETCHAPTER(4,5)'),
    's36-jeffk-attacks': dict(cmd=b'CTRLALTDELETE:JEFFKATTACKS()'),
    's37-jeffk-defends': dict(cmd=b'CTRLALTDELETE:JEFFKDEFENDS()'),
    's38-id-out-of-range': dict(cmd=b'CTRLALTDELETE:NOSUCHCMD()', f0=40),
    's39-xp-0': dict(cmd=b'CTRLALTDELETE:SETCURRENTXP()'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, LIST_SCRATCH, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    sim = _sim(inp['cmd'])
    sim['f0'] = inp.get('f0', sim['f0'])
    n = len(inp['cmd'])
    blob = blk_alloc(25 + n)
    leftp = [blk_alloc(25 + len(d)) for d in sim['lefts']]
    rightp = [blk_alloc(25 + len(d)) for d in sim['rights']]
    encp = blk_alloc(27)
    tokp = [blk_alloc(25 + len(t)) for t in sim['toks']]
    tokarr = blk_alloc(4 * max(1, len(tokp)))
    scratch = LIST_SCRATCH
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('sInput', blob + 12, 4, 'ref')])

    def plant(ptr, data):
        m.uc.mem_write(ptr - 12, struct.pack('<iii', 1, len(data), 0x40)
                       + data + b'\0')

    plant(blob + 12, inp['cmd'])
    m.uc.mem_write(blob + 12 + n + 1, bytes(0x100))
    for d, p in zip(sim['lefts'], leftp):
        plant(p, d)
    for d, p in zip(sim['rights'], rightp):
        plant(p, d)
    plant(encp + 12, ENC)
    # field_0 = the id ParseArgs would have written; body -1/-2 paths are
    # native [esi] writes on both sides and overwrite this identically.
    m.uc.mem_write(this, struct.pack('<i', sim['f0']))
    # field_10 array data: exe reads [esi+0x14]->[0] natively, ours' vector
    # begin sits at this+0x14 too (c5840e0 precedent) -> same values.
    m.uc.mem_write(this + 0x14, struct.pack('<III', scratch, scratch,
                                            scratch + 0x40))
    if sim['vals']:
        m.uc.mem_write(scratch, struct.pack('<%dI' % len(sim['vals']),
                                            *sim['vals']))
    # Token store (CStringArray at this+0x24): m_pData / m_nSize and the
    # CString data pointers. Always planted, as after any earlier text
    # command (a count of 0 then reads stale entries instead of faulting).
    for t, p in zip(sim['toks'], tokp):
        plant(p, t)
    m.uc.mem_write(this + 0x28, struct.pack('<II', tokarr, len(tokp)))
    if tokp:
        m.uc.mem_write(tokarr, struct.pack('<%dI' % len(tokp), *tokp))

    # --- inline_ok compiler traffic (temps; bodies never run) ---
    # opass deref per SITE: exe 0x7FCD07 receives &sret-slot (deref reads the
    # data ptr the stub wrote there); exe 0x7FCD57 at 0x5839A8 receives the
    # raw sInput data-pointer VALUE (by-value CString push) -> no deref.
    for key, der in (('opass', True), ('opass2', False)):
        a = addrs.get(key + '_' + side, 0)
        if a:
            m.add_stub({'name': 'opass', 'kind': 'code', 'addr': a,
                        'conv': 'thiscall', 'action': 'assign_ecx',
                        'deref': der, 'inline_ok': True, 'nargs': 1,
                        'pop': 4})
    # CString ctor: exe entry/refusal ctor at 0x7FCC88 is CString(const
    # char*) taking the data-pointer VALUE directly (assign_ecx without
    # deref leaves sLine.data = the input blob+12 so the inline GetLength
    # [data-8] header read hits the planted CStringData); ours' entry ctor
    # is ??0ABV with arg = &param slot -> deref reads [slot] = blob+12.
    m.add_stub({'name': 'cc', 'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'thiscall', 'action': 'assign_ecx',
                'deref': side == 'ours',
                'inline_ok': True, 'nargs': 1, 'pop': 4})
    # exe-side ??0ABV copy-ctor temps (EncodeCommandWord arg at 0x58393F,
    # handler lane copies): arg = &CString -> deref. ours' ABV is 'cc'.
    if 'ccb_' + side in addrs:
        m.add_stub({'name': 'ccb', 'kind': 'code', 'addr': addrs['ccb_' + side],
                    'conv': 'thiscall', 'action': 'assign_ecx', 'deref': True,
                    'inline_ok': True, 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'dtor', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    # EncodeCommandWord: exe calls it as a thiscall sret on the console
    # (0x583949 mov ecx,esi; stack [&sret, by-value temp]) once; ours calls
    # a cdecl free fn twice (src line 405, stack [&sret, by-value temp]).
    # Result blob ptr identical via rets_writes; inline_ok hides the count
    # and convention asymmetry.
    m.add_stub({'name': 'ecw', 'kind': 'code', 'addr': addrs['ecw_' + side],
                'conv': 'thiscall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'ret': 'arg0', 'arg_masks': [0, 0, 0], 'inline_ok': True,
                'rets_writes': [[(0, [encp + 12])]]})
    if side == 'ours':
        m.add_stub({'name': 'lc', 'kind': 'code', 'addr': addrs['lc_ours'],
                    'conv': 'thiscall', 'action': 'assign_ecx',
                    'deref': True, 'inline_ok': True, 'nargs': 1, 'pop': 4})
        m.add_stub({'name': 'dc', 'kind': 'code', 'addr': addrs['dc_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': 0}})

    # --- recorded mechanism stubs (same names both sides) ---
    m.add_stub({'name': 'mu', 'kind': 'code', 'addr': addrs['mu_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    find_spec = {'name': 'find', 'kind': 'code',
                 'addr': addrs['find_' + side], 'conv': 'thiscall',
                 'nargs': 1, 'pop': 4, 'arg_masks': [0, None]}
    if sim['find']:
        find_spec['rets'] = list(sim['find'])
    else:
        find_spec['default'] = {'ret': -1}
    m.add_stub(find_spec)

    def sret(name, key, ptrs):
        spec = {'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'arg0',
                'arg_masks': [0, 0, 0], 'inline_ok': False}
        if ptrs:
            spec['rets_writes'] = [[(0, [p + 12])] for p in ptrs]
        else:
            spec['default'] = {'ret': 0}
        m.add_stub(spec)

    sret('left', 'left', leftp)
    sret('right', 'right', rightp)

    # Prefix gate: exe strcmp(sLine.data, 0x8AF630); ours
    # CStringCompare(ecw#2 result, ecw#1 result). Both slots hold
    # per-side blob ptrs (exe slot0 = Left-derived, ours = encoded) -> mask
    # both; the compared ret value is the real gate.
    cmp_spec = {'name': 'cmp', 'kind': 'code', 'addr': addrs['cmp_' + side],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0, 0]}
    if sim['cmp'] is not None:
        cmp_spec['rets'] = [sim['cmp']]
    else:
        cmp_spec['default'] = {'ret': 1}
    m.add_stub(cmp_spec)

    # ResolveCommand/ParseArgs: stubbed; field_0/field_10 pre-planted.
    for nm, key in (('res', 'res'), ('par', 'par')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': 0}})
    cnt_spec = {'name': 'cnt', 'kind': 'code',
                'addr': addrs['cnt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0}
    if sim['cnt']:
        cnt_spec['rets'] = list(sim['cnt'])
    else:
        cnt_spec['default'] = {'ret': 0}
    m.add_stub(cnt_spec)
    m.add_stub({'name': 'cnf', 'kind': 'code', 'addr': addrs['cnf_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    # DisplayText: exe thiscall-on-lane vs ours cdecl -- cdecl on both
    # sides (ecx lane drops), per-side pop (exe callee pops its arg).
    m.add_stub({'name': 'dt', 'kind': 'code', 'addr': addrs['dt_' + side],
                'conv': 'cdecl', 'nargs': 1,
                'pop': 4 if side == 'orig' else 0,
                'arg_masks': [0], 'default': {'ret': 0}})

    # Handlers: exe thiscall-on-lane vs ours cdecl free fn -> cdecl on
    # both, per-side pop (the exe callee pops its arguments); arg values
    # compare natively. Every handler is stubbed on both sides, also where
    # the model makes no call, so a call ours makes on its own shows up as
    # a recorded call instead of running the real body.
    # A by-value CString argument is a stack temp: arg_dwords records the
    # token data pointer it holds (same planted address on both sides). The
    # exe reads the tokens through 0x65F8F0 natively and copies each with
    # 0x7FC98F ('ccb'); ours inlines the read and copies with 'cc'.
    modelled = {c[0]: c[1:] for c in sim['calls']}
    for key in sorted({k for _i, _s, k in CMDS.values()}):
        n = {'spell': 2, 'cvar': 2, 'citem': 4, 'sglob': 3}.get(
            key, 1 if key in ('gold', 'xp', 'eck', 'mta', 'schap') else 0)
        spec = {'name': key, 'kind': 'code', 'addr': addrs[key + '_' + side],
                'conv': 'cdecl', 'nargs': n,
                'pop': 4 * n if side == 'orig' else 0}
        if key == 'citem':  # three WORD use counts
            spec['arg_masks'] = [None, 0xFFFF, 0xFFFF, 0xFFFF]
            spec['arg_dwords'] = {0: [0]}
        elif key in ('spell', 'mta'):
            spec['arg_masks'] = [None]
            spec['arg_dwords'] = {0: [0]}
        elif key in ('cvar', 'sglob'):
            spec['arg_masks'] = [None] * n
            spec['arg_dwords'] = {0: [0], 1: [0]}
        elif key in ('gold', 'xp', 'eck', 'schap') and key in modelled:
            spec['rets'] = [modelled[key][-1]]  # the value comes back in eax
        elif 'arg_masks' not in spec:
            spec['default'] = {'ret': 0}
        m.add_stub(spec)
    return m
