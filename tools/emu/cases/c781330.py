"""0x781330 CUtil::MakeReverse(CString&) -> void.

Differential case: runs the exe's MakeReverse (iwd2.exe 0x781330) and
ours' (?MakeReverse@CUtil@@SAXAAVCString@@@Z) over the same seeded
CString object and compares the call records, every kept write and the
final state.

Body shape (exe cites ours'):
  sReversed temp initialized from the image afxEmptyString holder (exe
  0x781348-51 plain store) vs ours' inline default ctor (0x81525a,
  excluded stub); loop over the source chars:
    gate: length via [edi]->[ecx-8] jle exit (exe 0x781361-8, ours
    0x81526b-70); g_pChitin +0x1A0 flag (exe 0x78136e-7c, ours
    0x815280-8a) selects the DBCS path; when set,
    IsDBCSLeadByte(data[i]) is probed (exe IAT [0x8472ac] 0x78138a,
    ours map-resolved call 0x815294); a hit takes the 2-char arm
    (Mid(i,2), index steps 2), a miss or a clear flag the 1-char arm
    (Mid(i,1));
  each iteration: piece = s.Mid(i,n); sReversed = piece + sReversed
  (free CString operator+ with the VC6 hidden sret as the first stack
  arg: exe 0x7FCDFD sret-stdcall, callee rets 0xC; ours
  ??H@YA?AVCString@@ABV0@0@Z cdecl, caller `add esp,0xc` 0x8152c3 --
  the same recorded shape, 3 x STACK*); loop end re-reads the length
  from the never-mutated source object (exe 0x781433-6, ours
  0x81532e-34); exit: s = sReversed (final operator= exe 0x78143c /
  ours 0x81533a) + ~sReversed.

Stub-world conventions (c781800 precedent): a CString reference is a
4-byte heap object whose single dword is the m_pchData pointer (blob =
CStringData header at ptr-12, chars at ptr), so both sides' real
instructions ([edi]->[ecx-8] GetLength idiom, the [ecx+esi] char probe)
run unchanged; sReversed/T1/T2 are 4-byte stack-slot objects.  Mid /
operator= / ~CString are recorded stubs; the free operator+ is the
shared 'concat_obj' action (appends the accumulated text into the
piece blob in place -- every blob is a case fixture with nRefs -1 and
spare nAllocLength, which is what both implementations' ConcatInPlace
would do here -- and stores the piece pointer through the sret cell;
an EMPTY accumulated text writes nothing, matching the real
ConcatInPlace nSrcLen == 0 early-out and keeping the exe's image
empty-string lane write-free); ours' inline default ctor of sReversed
is inline_ok (the exe plain-stores the image empty string, no call).

Kept lanes: the blob/heap writes (identical fixture bytes both sides);
the exe's per-probe `mov byte [esp+0x34],cl` 0x781381 / ours'
`mov byte [ebp+8],al` 0x815291 -- the probed char into the low byte of
the ARG cell (E+4 on both: exe steady esp = E-0x30, ours ebp = E-4),
same byte same address, and edi keeps the clean object pointer so it
is dead in both; the IsDBCS push arg (object address with the
clobbered low byte, identical); the per-concat len dword write at
ptr-8 (identical); the final operator= store into the ARGUMENT object
(the reversed text's m_pchData pointer -- identical).  Everything else
(live frame: EH statevars, cookie, fs chain, the sReversed/T1/T2 slot
stores) is callee-frame and DROPPED.

Sets: one-iteration single arm; three-iteration 'abc' (reversed 'cba');
flag-set sets exercising both arms (one probe hit then a miss,
'\\x81\\x82c' -> probes [1,0]; all-DBCS pairs '\\x81\\x82\\x83\\x84' ->
probes [1,1], whose GROUPED reversal '\\x83\\x84\\x81\\x82' differs
from the byte-wise one, pinning the +2 step).  The EMPTY set is
dropped: its final operator= stores the exe's image afxEmptyString
pointer vs ours' fixture blob pointer into the KEPT argument object --
an unavoidable per-image literal.  The empty run only exercises the
jle exit gate, verified identical in both listings (exe 0x781361-8 /
ours 0x81526b-70); noted in evidence.
"""
import struct

E = 0x100FEFF8                      # entry esp: [E] ret, [E+4] the CString&

# per-side frame slots (from the listings: exe steady esp = E-0x30 with
# esp-relative locals; ours ebp = E-4 with ebp-relative locals)
SREV = {'orig': E - 0x20, 'ours': E - 0x14}    # sReversed (exe 0x781351 / ours 0x81525a)
T1DBCS = {'orig': E - 0x18, 'ours': E - 0x1C}  # Mid sret, DBCS arm (0x781396 / 0x8152a6)
T2DBCS = {'orig': E - 0x1C, 'ours': E - 0x18}  # operator+ sret, DBCS arm (0x7813a7 / 0x8152ba)
T1SGL = {'orig': E - 0x10, 'ours': E - 0x24}   # Mid sret, single arm (0x7813e7 / 0x8152ed)
T2SGL = {'orig': E - 0x14, 'ours': E - 0x20}   # operator+ sret, single arm (0x7813f8 / 0x815301)

CASE = {
    'name': 'CUtil::MakeReverse',
    'short': 'Util::MakeReverse',
    'exe': 0x781330,
    'ours': ('map', '?MakeReverse@CUtil@@SAXAAVCString@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'extra': {
        'mid_orig': 0x7FA960,
        'mid_ours': ('map', '?Mid@CString@@QBE?AV1@HH@Z'),
        'plus_orig': 0x7FCDFD,
        'plus_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'assign_orig': 0x7FCD07,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'dctor_ours': ('map', '??0CString@@QAE@XZ'),
        'idbcs_orig': 0x8472AC,          # exe IAT slot of __IsDBCSLeadByte@4
        'idbcs_ours': ('map', '?IsDBCSLeadByte@@YAHE@Z'),
        'gchitin_orig': 0x8CF6D8,        # exe g_pChitin cell
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}


def _sim(s, dbcs):
    """Side-independent model of MakeReverse's walk over input s.

    Returns the schedules every rets-based stub needs, identical for
    both sides: the Mid (nFirst, nCount) calls with their arm kind, and
    the IsDBCSLeadByte return schedule (empty when the g_pChitin flag
    is clear -- the probe never runs).
    """
    mids, isd = [], []
    i = 0
    while i < len(s):
        if dbcs and s[i] >= '\x80':     # fixture lead byte
            isd.append(1)
            mids.append((i, 2, 'dbcs'))
            i += 2
        else:
            if dbcs:
                isd.append(0)
            mids.append((i, 1, 'sgl'))
            i += 1
    # a lead HIT on the last byte would make Mid(i,2) read past the
    # text (a real DBCS overhang); trailing bytes of a pair are fine
    assert not (mids and mids[-1][0] + mids[-1][1] > len(s)), \
        'fixture: a DBCS lead on the last byte is unsupported'
    return dict(mids=mids, isd=isd)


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

    # g_pChitin fake: the +0x1A0 flag selects the DBCS path in both
    # bodies (exe 0x78136e-7c, ours 0x815280-8a); planted through each
    # side's own g_pChitin cell (per-image addresses, build-time only)
    chitin = blk_alloc(0x200)
    m.uc.mem_write(chitin + 0x1A0, struct.pack('<i', 1 if inp['dbcs'] else 0))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    b0 = blob(inp['s'])                 # the source object's buffer
    m.uc.mem_write(obj, struct.pack('<I', b0))
    if side == 'orig':
        # the exe's sReversed init (0x781348-51) loads the image
        # afxEmptyString holder; the concat stub derefs it on iteration 0,
        # so assert it really reads as empty
        holder = struct.unpack('<I', m.uc.mem_read(0x8C1758, 4))[0]
        assert m.uc.mem_read(holder, 1)[0] == 0, 'afxEmptyString not empty'
    empty = blob('')                    # keeps later blob addresses
                                        # side-equal; seeded only into OURS'
                                        # sReversed slot (the exe self-seeds
                                        # the image empty string above)
    if side == 'ours':
        m.uc.mem_write(SREV['ours'], struct.pack('<I', empty))
    pieces = [blob(inp['s'][i:i + n]) for i, n, _ in sim['mids']]

    if side == 'ours':
        # ours' inline default ctor of sReversed (0x81525a); the exe
        # plain-stores the image afxEmptyString, no call -> excluded
        m.add_stub({'name': 'CString::CString(default)', 'kind': 'code',
                    'addr': addrs['dctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    spec = {'name': 'CString::Mid', 'kind': 'code',
            'addr': addrs['mid_' + side], 'conv': 'thiscall',
            'nargs': 3, 'pop': 0xC}
    if sim['mids']:
        spec['rets'] = [(T1DBCS if kind == 'dbcs' else T1SGL)[side]
                        for _, _, kind in sim['mids']]
        spec['rets_writes'] = [[(0, [pieces[k]])]
                               for k in range(len(sim['mids']))]
    m.add_stub(spec)
    m.add_stub({'name': 'CString::operator+', 'kind': 'code',
                'addr': addrs['plus_' + side], 'conv': 'cdecl',
                'nargs': 3,
                # exe: sret-stdcall, callee rets 0xC; ours: cdecl, caller
                # `add esp,0xc` (0x8152c3) -- same recorded shape either way
                'pop': 0xC if side == 'orig' else 0,
                'action': 'concat_obj'})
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
    # one iteration, single arm (g_pChitin flag clear: no IsDBCS probe)
    'single': dict(s='a', dbcs=False),
    # three single-arm iterations, reversed 'cba'
    'abc': dict(s='abc', dbcs=False),
    # flag set: the probe HITS on '\x81' (DBCS arm, index steps 2), then
    # MISSES on 'c' (single arm) -- both arms in one run, probes [1, 0]
    'dbcs-mixed': dict(s='\x81\x82c', dbcs=True),
    # all-DBCS pairs: the grouped reversal '\x83\x84\x81\x82' differs
    # from the byte-wise one, pinning the +2 step; probes [1, 1]
    'dbcs-all': dict(s='\x81\x82\x83\x84', dbcs=True),
}
