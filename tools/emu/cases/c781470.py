"""0x781470 CUtil::TrimLeft(CString&) -> void.

Differential case: runs the exe's TrimLeft (iwd2.exe 0x781470) and
ours' (?TrimLeft@CUtil@@SAXAAVCString@@@Z) over the same seeded
CString object and compares the call records, every kept write and the
final state.  Sibling of c781520 (TrimRight): same frame shapes and
stub world, different walk and different CString method (Mid instead
of Left).

Body shape (exe cites ours'):
  prologue: steady esp = E-0x1C (exe 0x781470-84, 7 pushes, esp-relative
  locals) vs ours' ebp = E-4 (0x815850-82, ebp-relative locals); gate:
  length via [edi]->[eax-8] / [ebx]->[ecx-8] jle exit (exe 0x78148f-92,
  ours 0x815856-5b); leading-ws walk (esi starts 0): g_pChitin +0x1A0
  flag (exe 0x781484, ours 0x815861-6a) selects the DBCS probe; when
  set, IsDBCSLeadByte(data[i]) is probed (exe loads the IAT slot into
  ebp 0x781494-b and calls it, ours map-resolved call 0x815884); a HIT
  exits with the lead index pinned (exe 0x7814bd jne 0x7814d5, ours
  0x8158a2 jne -- a lead byte pair is never trimmable), a miss falls to
  the whitespace test ' '/'\\t'/'\\n' (exe 0x7814c2-ce, ours
  0x8158a8-b3 jne exit): every ws char advances esi, the first
  non-ws or probed lead exits; all-ws runs esi to the length.  Exit:
  nStart = esi, temp = s.Mid(nStart) (exe real Mid 0x7FA93D, sret
  pushed LAST: push esi 0x7814d8 then &temp 0x7814d9 -- the temp
  object IS the arg cell E+4, dead after edi was read; ours 0x8158ba-c,
  temp at ebp-0x10 = E-0x14), s = temp (operator= exe 0x7FCD07
  0x7814e2, ours 0x40ac63 0x8158c9), ~temp (exe 0x7FCC1A 0x7814ef,
  ours 0x420266 0x8158d1).

Stub-world conventions (c781800 precedent): a CString reference is a
4-byte heap object whose single dword is the m_pchData pointer (blob =
CStringData header at ptr-12, chars at ptr), so both sides' real
instructions ([edi]->[eax-8] GetLength idiom, the [edx+esi] char
probe) run unchanged.  Mid / operator= / ~CString are recorded stubs;
Mid is fully simulated: the pre-built suffix blob pointer is written
through the sret cell (rets_writes) and returned in eax -- both
implementations return the sret pointer in eax (exe 0x7814dc `push
eax`, ours 0x901740's wrapper `mov eax,[ebp+8]` before `ret 8`),
which is what the caller feeds operator=.  ours' IsDBCSLeadByte is
cdecl caller-cleaned (`add esp,4` 0x815893), the exe's goes through
the IAT slot.

Kept lanes: the blob/heap writes (identical fixture bytes both sides);
the exe's per-probe `mov byte [esp+0x20],al` 0x7814ad / ours'
`mov byte [ebp+8],al` 0x815892 -- the probed char into the low byte of
the ARG cell (E+4 on both: exe [esp+0x20] at steady esp E-0x1C, ours
[ebp+8]), same byte same address, and esi keeps the clean object
pointer so it is dead in both; the IsDBCS push arg (object address
with the clobbered low byte, identical); the Mid stub's sret-cell
write (the suffix blob pointer -- exe writes the arg cell E+4, ours
the temp slot E-0x14; both caller-frame, normalized to STACK*); the
operator= store into the ARGUMENT object (the suffix blob's m_pchData
pointer -- identical).  Everything else (live frame: EH statevars,
cookie, fs chain) is DROPPED.

Sets: 'abc' (Mid(0), full keep); '  ab' (the core leading-trim,
Mid(2)); '   ' (all-ws runs the index to the length, Mid(3) -> the
empty suffix blob through the same sret lane); 'ab  ' (trailing ws
KEPT, Mid(0) -- pins TrimLeft vs TrimRight polarity); dbcs
' \\x81\\x82b' (probes [0,1]: the space advances, the \\x81 lead HIT
exits at the lead so the pair survives, Mid(1)).
"""
import struct

E = 0x100FEFF8                      # entry esp: [E] ret, [E+4] the CString&

# per-side temp slot receiving Mid's sret write (exe 0x7814d6 reuses the
# arg cell E+4; ours 0x8158bb ebp-0x10 = E-0x14)
TEMP = {'orig': E + 4, 'ours': E - 0x14}

CASE = {
    'name': 'CUtil::TrimLeft',
    'short': 'Util::TrimLeft',
    'exe': 0x781470,
    'ours': ('map', '?TrimLeft@CUtil@@SAXAAVCString@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'extra': {
        'mid_orig': 0x7FA93D,        # exe real CString::Mid(1-arg)
        'mid_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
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
    """Side-independent model of TrimLeft's leading-ws walk over s.

    Returns the schedules the stubs need, identical for both sides: the
    Mid(nStart) skip count and the IsDBCSLeadByte return schedule
    (empty when the g_pChitin flag is clear -- the probe never runs).
    """
    isd = []
    i = 0
    while i < len(s):
        lead = dbcs and s[i] >= '\x80'
        if dbcs:
            isd.append(1 if lead else 0)
        if lead or s[i] not in ' \t\n':
            break                    # exe 0x7814bd/0x7814ce jne exit,
                                     # ours 0x8158a2/0x8158b3 jne exit
        i += 1
    skip = i                         # esi: Mid(nStart)
    assert 0 <= skip <= len(s), 'fixture: skip length out of range'
    return dict(skip=skip, isd=isd)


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
    # bodies (exe 0x781484, ours 0x815861-6a); planted through each
    # side's own g_pChitin cell (per-image addresses, build-time only)
    chitin = blk_alloc(0x200)
    m.uc.mem_write(chitin + 0x1A0, struct.pack('<i', 1 if inp['dbcs'] else 0))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    b0 = blob(inp['s'])                 # the source object's buffer
    m.uc.mem_write(obj, struct.pack('<I', b0))
    piece = blob(inp['s'][sim['skip']:])    # Mid's result buffer

    spec = {'name': 'CString::Mid', 'kind': 'code',
            'addr': addrs['mid_' + side], 'conv': 'thiscall',
            'nargs': 2, 'pop': 8,       # sret + nStart, callee cleans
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
    # no leading ws: esi stays 0, Mid(0) keeps all
    'abc': dict(s='abc', dbcs=False),
    # the core leading trim: esi walks to 2, Mid(2) -> 'ab'
    'trim-leading': dict(s='  ab', dbcs=False),
    # all-ws: esi runs to the length, Mid(3) -> the empty suffix through
    # the same sret lane (no per-image literal involved: the piece
    # pointer is a case fixture blob on both sides)
    'all-ws': dict(s='   ', dbcs=False),
    # trailing ws KEPT: esi stays 0, Mid(0) -> 'ab  ' (TrimLeft polarity)
    'keep-trailing-ws': dict(s='ab  ', dbcs=False),
    # flag set: probes [0,1] -- the space advances, the \x81 lead HIT
    # exits at the lead so the pair survives; Mid(1) -> '\x81\x82b'
    'dbcs-boundary': dict(s=' \x81\x82b', dbcs=True),
}
