"""0x781520 CUtil::TrimRight(CString&) -> void.

Differential case: runs the exe's TrimRight (iwd2.exe 0x781520) and
ours' (?TrimRight@CUtil@@SAXAAVCString@@@Z) over the same seeded
CString object and compares the call records, every kept write and the
final state.

Body shape (exe cites ours'):
  prologue: steady esp = E-0x1C (exe 0x781520-39, 7 pushes, esp-relative
  locals) vs ours' ebp = E-4 (0x815920-9d6, ebp-relative locals); gate:
  length via [edi]->[eax-8] / [ebx]->[ecx-8] jle exit (exe 0x781542-9,
  ours 0x81594e-53); last-non-ws walk (ebx/edi starts -1 via
  `or reg,0xffffffff`): g_pChitin +0x1A0 flag (exe 0x78154b-9, ours
  0x815960-6c) selects the DBCS probe; when set,
  IsDBCSLeadByte(data[i]) is probed (exe IAT [0x8472ac] 0x781569, ours
  map-resolved call 0x815977); a HIT takes the 2-char arm (the index
  steps onto the trail byte, which is pinned as the boundary: exe
  0x781573-4 `inc esi` then ebx=esi, ours 0x815983-4); a miss or a
  clear flag falls to the whitespace test ' '/'\\t'/'\\n'
  (exe 0x78157b-5d, ours 0x81598d-7 cmovne) -- every NON-trimmable
  char pins ebx/edi = i, so the register ends at the LAST non-ws
  index; exit: nCount = last+1 (`inc ebx` 0x78158e / `lea eax,[edi+1]`
  0x8159a2), temp = s.Left(nCount) (exe 0x7FAA72, sret pushed LAST:
  push nCount 0x781593 then &temp 0x781594 -- the temp object IS the
  arg cell E+4, dead after edi was read; ours 0x8159a7-b, temp at
  ebp-0x10 = E-0x14), s = temp (operator= exe 0x7FCD07 0x7815a7, ours
  0x40ac63 0x8159bb), ~temp (exe 0x7FCC1A 0x7815b8, ours 0x420266
  0x8159c3).

Stub-world conventions (c781800 precedent): a CString reference is a
4-byte heap object whose single dword is the m_pchData pointer (blob =
CStringData header at ptr-12, chars at ptr), so both sides' real
instructions ([edi]->[eax-8] GetLength idiom, the [edx+esi] char
probe) run unchanged.  Left / operator= / ~CString are recorded stubs;
Left is fully simulated: the pre-built prefix blob pointer is written
through the sret cell (rets_writes) and returned in eax -- both
implementations return the sret pointer in eax (exe 0x78159c `push
eax`, ours 0x901602 `mov eax,[ebp+8]` before `ret 8`), which is what
the caller feeds operator=.  ours' IsDBCSLeadByte is cdecl caller-
cleaned (`add esp,4` 0x81597c), the exe's goes through the IAT slot.

Kept lanes: the blob/heap writes (identical fixture bytes both sides);
the exe's per-probe `mov byte [esp+0x20],al` 0x781560 / ours'
`mov byte [ebp+8],al` 0x815971 -- the probed char into the low byte of
the ARG cell (E+4 on both: exe [esp+0x20] at steady esp E-0x1C, ours
[ebp+8]), same byte same address, and edi/ebx keep the clean object
pointer so it is dead in both; the IsDBCS push arg (object address
with the clobbered low byte, identical); the Left stub's sret-cell
write (the prefix blob pointer -- exe writes the arg cell E+4, ours
the temp slot E-0x14; both caller-frame, normalized to STACK*); the
operator= store into the ARGUMENT object (the prefix blob's m_pchData
pointer -- identical).  Everything else (live frame: EH statevars,
cookie, fs chain) is DROPPED.

Sets: 'abc' (full keep, walk pins every char); 'ab  ' (the core
trailing-trim, Left(2)); '   ' (all-ws -> last stays -1 -> Left(0),
the empty prefix blob through the same sret lane); '  ab' (leading
ws KEPT, Left(4) -- pins TrimRight vs TrimLeft polarity); dbcs
'a\\x81\\x82 ' (probes [0,1,0]: the pair is pinned at the lead and its
trail never compared to ' ', Left(3)).
"""
import struct

E = 0x100FEFF8                      # entry esp: [E] ret, [E+4] the CString&

# per-side temp slot receiving Left's sret write (exe 0x78158f reuses the
# arg cell E+4; ours 0x8159a8 ebp-0x10 = E-0x14)
TEMP = {'orig': E + 4, 'ours': E - 0x14}

CASE = {
    'name': 'CUtil::TrimRight',
    'short': 'Util::TrimRight',
    'exe': 0x781520,
    'ours': ('map', '?TrimRight@CUtil@@SAXAAVCString@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'extra': {
        'left_orig': 0x7FAA72,       # exe real CString::Left
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'assign_orig': 0x7FCD07,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'idbcs_orig': 0x8472AC,      # exe IAT slot of __IsDBCSLeadByte@4
        'idbcs_ours': ('map', '?IsDBCSLeadByte@@YAHE@Z'),
        'gchitin_orig': 0x8CF6D8,    # exe g_pChitin cell
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}


def _sim(s, dbcs):
    """Side-independent model of TrimRight's last-non-ws walk over s.

    Returns the schedules the stubs need, identical for both sides: the
    Left(nCount) keep count and the IsDBCSLeadByte return schedule
    (empty when the g_pChitin flag is clear -- the probe never runs).
    """
    isd = []
    i = 0
    last = -1
    while i < len(s):
        lead = dbcs and s[i] >= '\x80'
        if dbcs:
            isd.append(1 if lead else 0)
        if lead:
            i += 1                   # onto the trail byte ...
            last = i                 # ... which is pinned as the boundary
        elif s[i] not in ' \t\n':
            last = i
        i += 1
    keep = last + 1                  # `inc ebx` 0x78158e / [edi+1] 0x8159a2
    assert 0 <= keep <= len(s), 'fixture: prefix length out of range'
    return dict(keep=keep, isd=isd)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    sim = _sim(inp['s'], inp['dbcs'])
    obj = blk_alloc(4)                  # the sString& argument: a 4-byte
                                        # object whose dword is m_pchData

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                [('sString', obj, 4, 'ref')])

    def blob(text):
        base = blk_alloc(0x80)          # CStringData: nRefs -1 (locked, no
                                        # COW copy), nDataLength, alloc 0x40
        m.uc.mem_write(base, struct.pack('<iii', -1, len(text), 0x40)
                       + text.encode('latin-1') + b'\0')
        return base + 12

    # g_pChitin fake: the +0x1A0 flag selects the DBCS probe in both
    # bodies (exe 0x78154b-9, ours 0x815960-6c); planted through each
    # side's own g_pChitin cell (per-image addresses, build-time only)
    chitin = blk_alloc(0x200)
    m.uc.mem_write(chitin + 0x1A0, struct.pack('<i', 1 if inp['dbcs'] else 0))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    b0 = blob(inp['s'])                 # the source object's buffer
    m.uc.mem_write(obj, struct.pack('<I', b0))
    piece = blob(inp['s'][:sim['keep']])    # Left's result buffer

    spec = {'name': 'CString::Left', 'kind': 'code',
            'addr': addrs['left_' + side], 'conv': 'thiscall',
            'nargs': 2, 'pop': 8,       # sret + nCount, callee cleans
            'rets': [TEMP[side]],       # eax = the sret pointer (both
                                        # sides' callers feed it to operator=)
            'rets_writes': [[(0, [piece])]]}
    m.add_stub(spec)
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx'})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    idb = {'name': 'IsDBCSLeadByte', 'conv': 'cdecl', 'nargs': 1,
           'pop': 4 if side == 'orig' else 0}
    if sim['isd']:
        idb['rets'] = list(sim['isd'])
    else:
        idb['default'] = {'ret': 0}
    idb['kind'] = 'iat' if side == 'orig' else 'code'
    idb['addr'] = addrs['idbcs_' + side]
    m.add_stub(idb)
    return m


SETS = {
    # every char non-ws: last walks to len-1, Left(len) keeps all
    'abc': dict(s='abc', dbcs=False),
    # the core trailing trim: last=1, Left(2) -> 'ab'
    'trim-trailing': dict(s='ab  ', dbcs=False),
    # all-ws: last stays -1, Left(0) -> the empty prefix through the
    # same sret lane (no per-image literal involved: the piece pointer
    # is a case fixture blob on both sides)
    'all-ws': dict(s='   ', dbcs=False),
    # leading ws KEPT: last=3, Left(4) -> '  ab' (TrimRight polarity)
    'keep-leading-ws': dict(s='  ab', dbcs=False),
    # flag set: probes [0,1,0] -- the \\x81 lead HIT pins the boundary at
    # the trail, which is never whitespace-tested; Left(3) -> 'a\x81\x82'
    'dbcs-boundary': dict(s='a\x81\x82 ', dbcs=True),
}
