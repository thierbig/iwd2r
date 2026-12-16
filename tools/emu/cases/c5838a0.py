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
Nine sets, each a distinct claimed path: empty (silent), bad prefix
(cmp=1 + DisplayText), no colon (DisplayText), no paren (field_0=-1 +
CNF), HANS (count 0), ENABLECHEATKEYS (count 0 -> 1), ADDGOLD (count
1 -> 500), SETCURRENTXP (count 1 -> 123456), ADDGOLD bad count (count
2 -> field_0=-2 + CNF).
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
        'lc_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dc_ours': ('map', '??0CString@@QAE@XZ'),
    },
}

ENC = b'\x01\x02'  # encoded-literal stand-in; never deref'd (cmp slot masked)


def _sim(cmd):
    """One Python model of Execute's observable traffic per set."""
    s = cmd.decode('latin1')
    out = dict(f0=0, vals=[], find=[], rights=[], cmp=None, dt=0, cnf=0,
               cnt=[], hans=0, gold=0, eck=0, xp=0, lefts=[])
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
    ids = {'HANS': (0xD, 'hans'), 'ENABLECHEATKEYS': (0x18, 'eck'),
           'ADDGOLD': (0x10, 'gold'), 'SETCURRENTXP': (0x1C, 'xp')}
    out['f0'] = ids.get(name, (0, None))[0]
    if name not in ids:
        return out
    args = args.rstrip(')')
    argv = [int(x) for x in args.split(',')] if args else []
    out['vals'] = argv
    out['cnt'].append(len(argv))
    key = ids[name][1]
    if key == 'hans':
        out['hans'] = 1
    elif key == 'eck':
        if len(argv) == 0:
            out['eck'] = 1  # EnableCheatKeys(1); arg patched in build
        elif len(argv) == 1:
            out['eck'] = 1
            out['vals'] = argv
        else:
            out['f0'] = -2
            out['cnf'] = 1
    elif len(argv) != 1:
        out['f0'] = -2
        out['cnf'] = 1
    elif key == 'gold':
        out['gold'] = 1
    else:
        out['xp'] = 1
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
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, LIST_SCRATCH, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    sim = _sim(inp['cmd'])
    n = len(inp['cmd'])
    blob = blk_alloc(25 + n)
    leftp = [blk_alloc(25 + len(d)) for d in sim['lefts']]
    rightp = [blk_alloc(25 + len(d)) for d in sim['rights']]
    encp = blk_alloc(27)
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
    # eck count-0 arm pushes the literal 1 (exe 0x583CA6: push 1).
    eck_arg = 1 if (sim['eck'] and not sim['vals']) else (
        sim['vals'][0] if sim['eck'] else 0)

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
    # both, per-side pop; arg values compare natively.
    m.add_stub({'name': 'hans', 'kind': 'code',
                'addr': addrs['hans_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    for nm, key, arg in (('gold', 'gold', sim['vals'][0] if sim['gold'] else 0),
                         ('xp', 'xp', sim['vals'][0] if sim['xp'] else 0),
                         ('eck', 'eck', eck_arg)):
        spec = {'name': nm, 'kind': 'code', 'addr': addrs[key + '_' + side],
                'conv': 'cdecl', 'nargs': 1,
                'pop': 4 if side == 'orig' else 0}
        if arg or nm == 'eck':
            spec['rets'] = [arg]
        else:
            spec['default'] = {'ret': 0}
        m.add_stub(spec)
    return m
