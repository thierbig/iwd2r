"""0x4215F0 CAIUtil::ReadToChar(sret, line, c) -> CString [static].

Pure CString prefix scan, whole-string assignments (no per-char append
-- that shape is CAIScriptFile::ReadToChar 0x41DF20 / c41df20): exe
constructs `CString temp` via the shared-empty literal 0x8C5CF8 +
CString_Construct 0x7FCC88 (0x42160B), walks line's buffer inline
(length from [edx-8] 0x421627, byte vs the stop char [esp+0x2C]
0x421639).  No match 0x421647: operator= 0x7FCD07 temp = line, tail
copy-ctor 0x7FC98F into the sret, dtor 0x7FCC1A on temp, eax = sret,
bare ret (cdecl, caller pops 8).  Match idx>0 0x42168B: CString::Left
0x7FAA72 with the hidden sret in the REUSED stop-char arg slot
(entry+0xC), operator= temp = result, dtor on the Left temp 0x4216AF,
same tail.  Match idx==0 0x421689 `jle`: exe FOLDS Left(0) -- skips the
call and returns the copy of the empty temp.

ABI: cdecl, stack args [sret][&line][c]; ours
?ReadToChar@CAIUtil@@SA?AVCString@@AAV2@D@Z takes a NON-CONST CString&
(AAV2@ vs exe const ref) -- ABI identical (one pointer).

Kept divergences (all one-sided inline_ok, same returned content):
exe's temp/copy-ctor/dtor NRVO-shape tail vs ours' NRVO direct-into-
sret (ctor 0x7FCC88 exe-only; ours may call ??0/??1/??4/??0ABV@ -- all
stubbed inline_ok so pool machinery never runs).  Ours'
GetLength/operator[] are left REAL (pure reads of the fixture blob).

Pinning: the recorded CString::Left call -- arg0 sret (exe reused arg
slot / ours parked SRET, both normalize STACK*), arg1 = the scan index
n where the stop char was found.  No-match arm pins by Left's ABSENCE
plus the STACK* return.  Driven: mid, first-of-many, no-match,
empty line, stop-last.  idx==0 NOT a compared set: the exe FOLDS
Left(0) -- jle 0x421689 skips the call and returns the copy of its
empty temp -- while ours emits an out-of-line Left(0) (0x4892ba).
Identical returned content (""), pure call-shape codegen divergence,
unfixable without changing ours' codegen; the empty result is covered
by empty-line (no Left call either side).

Fixtures: line's CStringData (nRefs=0, len, len, chars) at SRC, chars
at SRC+0xC; the line CString object is a kept blk whose pch dword is
SRC+0xC; sret parked at SRET -- all stack region.
"""

import struct

EXE_CTOR = 0x7FCC88             # CString::CString(const char*)
EXE_EQ = 0x7FCD07               # CString::operator=(const CString&)
EXE_LEFT = 0x7FAA72             # CString::Left(int)
EXE_COPY = 0x7FC98F             # CString::CString(const CString&)
EXE_DTOR = 0x7FCC1A             # CString::~CString

CASE = {
    'name': 'CAIUtil::ReadToChar',
    'short': 'ReadToChar: prefix of line before the stop char',
    'exe': 0x4215F0,
    'ours': ('map', '?ReadToChar@CAIUtil@@SA?AVCString@@AAV2@D@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 4,             # anchor = the line ref block
    'members': (),
    'extra': {
        'left_orig': EXE_LEFT,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'ctor_orig': EXE_CTOR,
        'eq_orig': EXE_EQ,
        'copy_orig': EXE_COPY,
        'dtor_orig': EXE_DTOR,
        'eq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'defctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # sret on both sides -> STACK*
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    lblk = blk_alloc(4)          # line CString object: pch -> SRC + 0xC
    cblk = blk_alloc(4)          # stop char
    rblk = blk_alloc(4)          # sret slot value = parked SRET address
    m = Machine(side, pe, addrs[side], 'cdecl', lblk, 4,
                [('sret', rblk, 4, 'val'), ('line', lblk, 4, 'ref'),
                 ('stop', cblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.set_arg('line', 0, struct.pack('<I', SRC + 12))
    m.set_arg('stop', 0, struct.pack('<I', ord(inp['stop'])))
    line = inp['line'].encode('latin-1')
    hdr = struct.pack('<iii', 0, len(line), len(line))
    m.uc.mem_write(SRC, hdr + line + b'\0' * 8)

    def stub(name, addr, nargs, pop, masks=None, cstr=None, inline=False,
             ret=0):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': ret},
             'inline_ok': inline}
        if masks is not None:
            d['arg_masks'] = masks
        if cstr is not None:
            d['arg_cstr'] = cstr
        m.add_stub(d)

    # shared, recorded: pins the scan index.  ret 0 BOTH sides: ours
    # reloads the sret from esi (0x4892c1 mov eax,esi) and never uses
    # Left's eax; exe's op= consumer is inline_ok (discards eax).
    stub('CString::Left', addrs['left_' + side], 2, 8)
    if side == 'orig':
        # exe-only mechanics (temp + NRVO tail), one-sided inline_ok
        stub('CString::ctor', addrs['ctor_orig'], 1, 4,
             cstr=[None, 1], inline=True)
        stub('CString::op=', addrs['eq_orig'], 1, 4, inline=True)
        stub('CString::copy-ctor', addrs['copy_orig'], 1, 4, inline=True)
        stub('CString::dtor', addrs['dtor_orig'], 0, 0, inline=True)
    else:
        # ours NRVO: none of these should fire; stubbed inline_ok so a
        # stray call can never run real pool machinery
        stub('CString::op=', addrs['eq_ours'], 1, 4, inline=True)
        stub('CString::copy-ctor', addrs['copy_ours'], 1, 4, inline=True)
        stub('CString::dtor', addrs['dtor_ours'], 0, 0, inline=True)
        stub('CString::def-ctor', addrs['defctor_ours'], 0, 0, inline=True)
    return m


SRC = 0x10020000                # line CStringData fixture (stack region)
SRET = 0x10030000               # parked returned-CString slot (stack region)


SETS = {
    # stop char mid-string: Left(2)
    'stop-mid': dict(line='HP:20', stop=':'),
    # stop char twice: break at the FIRST occurrence -> Left(1)
    'stop-first-of-many': dict(line='A#B#C', stop='#'),
    # stop char absent: whole line (no Left call either side)
    'no-stop': dict(line='REST', stop='#'),
    # empty line: loop skipped, whole (empty) line returned
    'empty-line': dict(line='', stop=':'),
    # stop char is the LAST char: Left(len-1)
    'stop-last': dict(line='REST:', stop=':'),
}
