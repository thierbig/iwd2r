"""Differential emu case: CLUAConsole::ParseArgs(CString) @ 0x5840E0.

Body (docs/evidence/5840E0.md): 475 bytes 0x5840E0-0x5842BA, thiscall,
ecx = console, one by-value CString param (param-slot-value fixture:
slot holds the char pointer, blob is CStringData-shaped). Entry
TrimRight+TrimLeft in place; prescan walks sArgs[i+1] != ')' (padded
with NULs) and rejects at i == 0x80 or i == nLength-1 with field_0=-2 +
CommandNotFound; main loop gates on FindOneOf(",)") (literal 0x8AF714):
per hit -> sToken = sArgs.Left(n), sArgs = sArgs.Right(len-n-1),
TrimRight(sToken) + TrimLeft(sArgs), then quoted arm (GetLength>=2,
starts AND ends '"') -> AddTextArg(Mid(1, len-2)), digit arm
(isdigit(sToken[0]) || '-' -> SetAtGrow + field_8++), else silent
return. Exe call stream (disasm): FO -> Left -> opass -> dtor -> Right
-> opass -> dtor -> TR -> TL -> GetLength(0x41E160) -> Mid(0x7FA960,
two-arg) -> AddTextArg -> isdigit(0x7E93D9) -> atoi(0x7E7B8E) ->
SetAtGrow(0x7FB967) -> CNF.

Fixture: the exe's CString helpers traverse VC6 MBCS CRT machinery
(TrimRight -> _mbsrchr; isdigit -> _pctype) whose startup tables are
NULL in the emu world (UNMAPPED read at 0x4a34ce, same class as
c768840), so every called CString helper AND the CRT isdigit/atoi are
mechanism-stubbed on BOTH sides under the same names, scripted from one
Python sim (_sim) handed to both sides. Every set input is
whitespace-free, so the no-op trims are unobservable (c768840
precedent). FindOneOf/isdigit/atoi stay RECORDED so their streams
compare; their per-side-varying args are masked (FO's ",)" literal
lives at a different address in each image; trims/dtor take the
caller's per-side stack temp as ecx). atoi receives sToken's buffer =
the BLK CStringData pointer planted identically on both sides, so its
arg compares natively. Left/Right/Mid deliver the substring through
rets_writes into the caller's sret slot ('ret': 'arg0'), with bytes +
CStringData headers planted per side by build() at identical BLK
addresses; those temps are inline_ok because the sret slot is a
per-side stack frame.  opass/cc/dtor are inline_ok compiler traffic
(c583e60 precedent): ours inlines temp CString copies/dtors that the
exe performs through the real helpers, so counting them shifts the
positional stream.

Observables that still compare natively: field_0/field_8 kept writes
(ours' inlined SetAtGrow increments field_8 via incl 0x8(%edi) at
0x668f2b, the exe via its own incl at 0x584274; ours' array data is
redirected into LIST_SCRATCH and the exe's SetAtGrow is a no-op stub,
so neither side writes array data into a compared region), the input
blob window (reads only), and the recorded helper streams.
"""

import struct

CASE = {
    'name': 'CLUAConsole::ParseArgs',
    'short': 'ParseArgs',
    'exe': 0x5840E0,
    'ours': 'CLUAConsole::ParseArgs',
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x40,
    'members': ('field_0', 'field_8'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'opass_orig': 0x7FCD07, 'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cc_orig': 0x7FC98F, 'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A, 'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'tr_orig': 0x7FAEFB, 'tr_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'tl_orig': 0x7FAF47, 'tl_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'fo_orig': 0x7FD0D0, 'fo_ours': ('map', '?FindOneOf@CString@@QBEHPBD@Z'),
        'left_orig': 0x7FAA72, 'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'right_orig': 0x7FA9F6, 'right_ours': ('map', '?Right@CString@@QBE?AV1@H@Z'),
        'mid_orig': 0x7FA960, 'mid_ours': ('map', '?Mid@CString@@QBE?AV1@HH@Z'),
        'cnf_orig': 0x584320, 'cnf_ours': ('map', '?CommandNotFound@CLUAConsole@@QAEXXZ'),
        'ata_orig': 0x5842C0, 'ata_ours': ('map', '?AddTextArg@CLUAConsole@@QAEXVCString@@@Z'),
        'sag_orig': 0x7FB967,
        'rez_ours': ('map',
                     '??$_Resize@U_Value_init_tag@std@@@?$vector@IV?$allocator@I@std@@'
                     '@std@@AAEXIABU_Value_init_tag@1@@Z'),
        'isdigit_orig': 0x7E93D9, 'isdigit_ours': ('import', 'isdigit'),
        'atoi_orig': 0x7E7B8E, 'atoi_ours': ('import', 'atoi'),
        'malloc_ours': ('import', 'malloc'),
        'memcpy_ours': ('import', 'memcpy'),
    },
}


def _sim(cmd):
    """One Python model of ParseArgs, scripted into both sides' stubs."""
    s = cmd.decode('latin1')
    n = len(s)
    out = dict(fo=[], lefts=[], rights=[], mids=[], digs=[], atois=[],
               f0=None, f8=0, cnf=0)
    padded = s + '\0' * 0x100
    i = 0
    while padded[i + 1] != ')':
        if i == 0x80 or i == n - 1:
            out.update(f0=-2, cnf=1)
            return out
        i += 1
    rest = s
    while True:
        hits = [k for k in (rest.find(','), rest.find(')')) if k >= 0]
        j = min(hits) if hits else -1
        out['fo'].append(j)
        if j < 0:
            break
        tok = rest[:j]
        out['lefts'].append((j, tok.encode('latin1')))
        rest = rest[j + 1:]
        out['rights'].append(rest.encode('latin1'))
        if len(tok) == 0:
            continue
        if tok[0] == '"':
            if len(tok) >= 2 and tok[-1] == '"':
                out['mids'].append(tok[1:-1].encode('latin1'))
                continue
            out.update(f0=-2, cnf=1)
            return out
        out['digs'].append(1 if tok[0] in '0123456789' else 0)
        if tok[0] in '0123456789' or tok[0] == '-':
            out['atois'].append(int(tok))
            out['f8'] += 1
        else:
            return out  # silent return: bad token, no CNF, field_0 untouched
    return out


SETS = {
    'set1-nums': dict(cmd=b'5,6)'),
    'set2-quotes': dict(cmd=b'"orc","human")'),
    'set3-mixed': dict(cmd=b'3,"abc")'),
    'set4-emptytok': dict(cmd=b',5)'),
    'set5-multidigit': dict(cmd=b'0,9999)'),
    'set6-prescanrej': dict(cmd=b'(5'),
    'set7-quoterej': dict(cmd=b'"abc)'),
    'set8-negative': dict(cmd=b'-3,-4)'),
    'set9-empty': dict(cmd=b''),
    'set10-silent': dict(cmd=b'abc)'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, LIST_SCRATCH, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    sim = _sim(inp['cmd'])
    n = len(inp['cmd'])
    # Addresses first (identical per side); bytes planted after Machine exists.
    # Each CStringData blob allocates 12 spare TAIL bytes: plant() writes the
    # 12-byte header BEFORE the data pointer, so the next block's header
    # (next_base-12) must clear this blob's data end (base+12+len+1).  With
    # size 25+len, next_base = align16(base+25+len) >= base+25+len ->
    # next_header >= base+13+len = data end.  Without the pad, a blob whose
    # size hits the 16-byte boundary exactly (set4 ',5)') or leaves < 12
    # bytes of slack (set2) had its length dword / tail bytes overwritten by
    # the following left/right blob's header -- both sides identically, so
    # the run still EQUALled while driving a corrupt string (prescan read
    # nDataLength=1 and rejected at i=0).
    blob = blk_alloc(25 + n)
    leftp = [blk_alloc(25 + len(d)) for _, d in sim['lefts']]
    rightp = [blk_alloc(25 + len(d)) for d in sim['rights']]
    midp = [blk_alloc(25 + len(d)) for d in sim['mids']]
    # Array data lives IN the dropped stack lane (LIST_SCRATCH is the lane
    # anchor, machine.py) -- blk_alloc would hand out a BLK-lane block whose
    # writes are compared.  Both sides' data pointer sits at this+0x14:
    # ours' CDWordArray is vptr@0 + vector(begin@+4/end@+8/cap@+C), the
    # exe's VC6 CArray keeps m_pData at +4 too; the exe's SetAtGrow is a
    # no-op stub and ours' GetSize reads end-begin=0, so the parsed values
    # land at scratch[0..] on ours alone -- a dropped region.
    scratch = LIST_SCRATCH
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                # Slot width is the 4-byte param slot itself (c583e60
                # precedent), NOT the string length -- n+1 garbled the
                # stack whenever n+1 != 4.
                [('sArgs', blob + 12, 4, 'ref')])

    def plant(ptr, data):
        m.uc.mem_write(ptr - 12, struct.pack('<iii', 1, len(data), 0x40)
                       + data + b'\0')

    plant(blob + 12, inp['cmd'])
    # 0x100 NUL padding past the terminator so a scanning read (the
    # empty-set walk ran to +0x80 on ours) sees the same zeros both sides.
    m.uc.mem_write(blob + 12 + n + 1, bytes(0x100))
    for (_, d), p in zip(sim['lefts'], leftp):
        plant(p, d)
    for d, p in zip(sim['rights'], rightp):
        plant(p, d)
    for d, p in zip(sim['mids'], midp):
        plant(p, d)
    # Ours' CDWordArray: data/end/used-end all point at dropped LIST_SCRATCH.
    m.uc.mem_write(this + 0x14, struct.pack('<III', scratch, scratch,
                                            scratch + 0x40))

    # --- CString mechanism stubs (both sides, same names) ---
    m.add_stub({'name': 'opass', 'kind': 'code', 'addr': addrs['opass_' + side],
                'conv': 'thiscall', 'action': 'assign_ecx', 'deref': True,
                'inline_ok': True, 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'cc', 'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'thiscall', 'action': 'assign_ecx', 'deref': True,
                'inline_ok': True, 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'dtor', 'kind': 'code', 'addr': addrs['dtor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'tr', 'kind': 'code', 'addr': addrs['tr_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'tl', 'kind': 'code', 'addr': addrs['tl_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})

    # FindOneOf(",)"): recorded; literal arg differs per image -> mask.
    fo_spec = {'name': 'fo', 'kind': 'code', 'addr': addrs['fo_' + side],
               'conv': 'thiscall', 'nargs': 1, 'pop': 4,
               'arg_masks': [None, 0]}
    if sim['fo']:
        fo_spec['rets'] = list(sim['fo'])  # terminal -1 included: gate needs it
    else:
        fo_spec['default'] = {'ret': -1}
    m.add_stub(fo_spec)

    # Left/Right/Mid: sret stubs; substring planted at identical BLK addrs.
    def sret(name, key, ptrs, nargs):
        spec = {'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
                'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                'ret': 'arg0', 'arg_masks': [None] + [0] * nargs,
                'inline_ok': True}
        if ptrs:
            spec['rets_writes'] = [[(0, [p])] for p in ptrs]
        else:
            spec['default'] = {'ret': 0}
        m.add_stub(spec)

    sret('left', 'left', leftp, 2)
    sret('right', 'right', rightp, 2)
    sret('mid', 'mid', midp, 3)

    # AddTextArg(CString by value): temp ptr is per-side stack -> mask arg1.
    m.add_stub({'name': 'ata', 'kind': 'code', 'addr': addrs['ata_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'default': {'ret': 0}})
    # CommandNotFound: recorded no-op (reject sets only).
    m.add_stub({'name': 'cnf', 'kind': 'code', 'addr': addrs['cnf_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})

    # CRT isdigit/atoi: recorded, rets scripted; static CRT thunks on the exe
    # side, IAT slots on ours. Exhaust-to-0 is safe (0 = "not a digit").
    m.add_stub({'name': 'isdigit',
                'kind': 'iat' if side == 'ours' else 'code',
                'addr': addrs['isdigit_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'rets': list(sim['digs']) or [0]})
    m.add_stub({'name': 'atoi',
                'kind': 'iat' if side == 'ours' else 'code',
                'addr': addrs['atoi_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'rets': list(sim['atois']) or [0]})

    # One-sided inline_ok no-ops (ignored by the stream compare).
    if side == 'orig':
        m.add_stub({'name': 'sag', 'kind': 'code', 'addr': addrs['sag_orig'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'inline_ok': True, 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'rez', 'kind': 'code', 'addr': addrs['rez_ours'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'malloc', 'kind': 'iat', 'addr': addrs['malloc_ours'],
                    'conv': 'cdecl', 'action': 'bump_new', 'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpy_ours'],
                    'conv': 'cdecl', 'action': 'copy', 'inline_ok': True})
    return m

# Notes from when this case was parked:
# (1) opass/cc need 'conv': 'thiscall' (FIXED above).
# (2) param 'ref' tuple size must be 4 (slot width, c583e60 precedent).
# (3) RESOLVED -- set4 ",5)" rejected at i=0 with nLength=1, set2 walked the
#     prescan past its final ')': the blob allocations were 12+len+1 bytes
#     with the next block's CStringData header landing 12 bytes below ITS
#     data pointer, i.e. inside the previous blob whenever the 16-byte
#     alignment gave < 12 bytes of slack (runtime _on_code trace proved
#     [blob+4] == 1 for set4).  Fixed by the 12-byte tail pad on every
#     blob allocation (see build()).
# (4) empty-set ours walked to 0x80 reading past the planted NUL -- plant
#     0x100 NUL padding after the string so both sides pad identically.
# (5) Set paths driven (sim-predicted; verify with --verbose reach check):
#     set1 accept 5,6; set2 quoted-ACCEPT x2 ('orc','human' -- FindOneOf
#     hits ',' at 5 not 4); set3 accept 3 + quoted 'abc'; set4 accept
#     empty-token then 5; set5 accept 0,9999; set6 prescan reject i=1;
#     set7 quoted-REJECT ('"abc' last char != '"'); set8 accept -3,-4;
#     set9 prescan walks to 0x80 over NULs -> reject; set10 silent return
#     on 'abc' (no CNF, field_0 untouched).
