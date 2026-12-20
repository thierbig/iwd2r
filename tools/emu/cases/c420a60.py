"""0x420A60 CAIScriptFile::GetParameterType(param) -> CString.

One-liner member: reads the stop char ':' from the merged literal
(xor eax,eax; mov al,[0x847D85] -- byte 0 of ":PIOAS"), forwards its
sret (entry+4 -> esi), the address of the by-value CString param copy
(entry+8 -> edx) and ':' to CAIScriptFile::ReadToChar 0x41DF20
(thiscall ret 0xC, this ECX forwarded through unused), then destructs
the by-value param copy in its own arg slot (0x420AAF lea
ecx,[esp+0x1C] -> entry+8; stack-dropped write), mov eax,esi (sret),
ret 8.  ABI: thiscall, 2 stack dwords (sret, CString param BY VALUE).

Ours is the same forwarding (NRVO: ReadToChar constructs straight into
the forwarded sret), so ReadToChar runs as REAL code on both sides and
all behaviour is pinned by its recorded op+=(char) stream -- which
chars survive before ':' answers the stop.  The ':' char value itself
is exercised inside the real ReadToChar scan on both sides.

Kept divergences (teardown shape only, all disclosed): the exe's
ReadToChar tail copy-ctors its local into the sret and dtors the local
(2 dtor calls total with GetParameterType's param dtor) while ours
NRVOs both away and dtors only the param copy (1 call) -- dtor stubbed
inline_ok on BOTH sides, copy-ctor exe-only inline_ok.

Fixtures: param's CStringData (nRefs=0, len, len, chars) at
SRC=0x10020000, sret parked at SRET=0x10030000 (stack region -- all
result-buffer traffic stack-dropped), param CString object as a 'val'
arg whose cell holds SRC+0xC.  this blk (0x10) never dereferenced.

Stubs (default ret 0): ctor(const char*) recorded BOTH sides, literal
compared by bytes (arg_cstr); op+=(char) recorded BOTH sides, char
byte-masked 0xFF; copy-ctor exe-only inline_ok; dtor BOTH sides
inline_ok (exe 2 vs ours 1 call, teardown only).  Real pool machinery
never runs.

Expected verdict: EQUAL(state) per set -- no kept writes (arg blocks
untouched; the exe's param-slot dtor write lands in the dropped stack
lane), return STACK* (parked sret) on both sides.  Driven: ':' mid,
':' first of many, no ':', ':' at index 0, empty param, ':' last.
Not driven: ReadToChar internals already covered by c41df20 (op+=
grow/ConcatCopy, locked nRefs), exe SEH unwind (no fault injected).
"""

import struct

EXE_READTOCHAR = 0x41DF20       # CAIScriptFile::ReadToChar (real both sides)
EXE_CTOR = 0x7FCC88             # CString::CString(const char*)
EXE_PLUS = 0x7FCFD1             # CString::operator+=(char)
EXE_COPY = 0x7FC98F             # CString::CString(const CString&)
EXE_DTOR = 0x7FCC1A             # CString::~CString

CASE = {
    'name': 'CAIScriptFile::GetParameterType',
    'short': 'GetParameterType: forward param copy + ":" to ReadToChar',
    'exe': 0x420A60,
    'ours': ('map', '?GetParameterType@CAIScriptFile@@QAE?AVCString@@V2@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIScriptFile',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # forwarded sret on both sides -> STACK*
    'extra': {
        'rtc_orig': EXE_READTOCHAR,
        'rtc_ours': ('map', '?ReadToChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
        'ctor_orig': EXE_CTOR,
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'plus_orig': EXE_PLUS,
        'plus_ours': ('map', '??YCString@@QAEAAV0@D@Z'),
        'copy_orig': EXE_COPY,   # exe-only NRVO tail (inline_ok)
        'dtor_orig': EXE_DTOR,   # teardown only (inline_ok, both sides)
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    line = inp['line'].encode('latin-1')
    sblk = blk_alloc(4)          # sret slot value = parked SRET address
    pblk = blk_alloc(4)          # param CString object: pch -> SRC + 0xC
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('sret', sblk, 4, 'val'), ('param', pblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.set_arg('param', 0, struct.pack('<I', SRC + 12))
    hdr = struct.pack('<iii', 0, len(line), len(line))
    m.uc.mem_write(SRC, hdr + line + b'\0' * 8)

    def stub(name, addr, nargs, pop, masks=None, cstr=None, inline=False):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        if masks is not None:
            d['arg_masks'] = masks
        if cstr is not None:
            d['arg_cstr'] = cstr
        m.add_stub(d)

    stub('CString::ctor', addrs['ctor_' + ('orig' if side == 'orig'
                                          else 'ours')],
         1, 4, cstr=[None, 1])
    stub('CString::op+=char', addrs['plus_' + ('orig' if side == 'orig'
                                               else 'ours')],
         1, 4, masks=[None, 0xFF])
    stub('CString::dtor', addrs['dtor_' + ('orig' if side == 'orig'
                                           else 'ours')],
         0, 0, inline=True)
    if side == 'orig':
        # exe-only NRVO tail: copy-ctor of ReadToChar's local into the sret
        stub('CString::copy-ctor', EXE_COPY, 1, 4, inline=True)
    return m


SRC = 0x10020000                # param CStringData fixture (stack region)
SRET = 0x10030000               # parked returned-CString slot (stack region)


SETS = {
    # ':' mid-string: append H P, break at ':'
    'colon-mid': dict(line='HP:20'),
    # ':' twice: break at the FIRST occurrence
    'colon-first-of-many': dict(line='NAME:FOO:BAR'),
    # ':' absent: append all, exit on length
    'no-colon': dict(line='REST'),
    # ':' at index 0: zero appends, empty result
    'colon-at-index0': dict(line=':REST'),
    # empty param: loop skipped entirely
    'empty-param': dict(line=''),
    # ':' is the LAST char: append REST then break
    'colon-last': dict(line='REST:'),
}
