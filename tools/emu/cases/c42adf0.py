"""0x42ADF0 CBaldurMessage::OnResourceRequest -- emulator case.

Shape (exe 0x42ADF0..0x42B1E2; ours
?OnResourceRequest@CBaldurMessage@@QAEHHPAEI@Z): the host's receive of a
resource request (MSG_TYPE_RESOURCE subtype 0x43, dispatcher arm 0x4F3C38).
Both sides: session guards (exe tests the inlined bytes
[chitin+0x1032]/[+0x1033]; ours calls real GetSessionOpen/GetSessionHosting
on the CNetwork embedded at chitin+0x952 -- same embedding both sides),
then an identical variable-cursor parse of
{BYTE nLength; char sResRef[nLength]; UINT nType; DWORD nSize; BYTE data[]},
a CreateBuffer(nSize) (0 <= nSize <= 0x4000 -> static buffer on both sides:
exe 0x8D8FE4 vs ours' image STATICBUFFER), and the type arms:
nType == 1015 (CResWorldMap) / 1014 (CResStore) run
CResHelper<>::SetResRef(cResRef, TRUE, TRUE) then
pRes->Write(game->m_sTempDir, lpBuf, nSize); every other type is dropped.
Arm 1's helper teardown is the out-of-line 0x7B5370 dtor (left REAL on the
exe; its internals are the stubbed 0x78AB40/0x77E370/0x787CE0 shapes over
the planted [0x8CF6D8]); arm 2's teardown is the same shapes inlined at
0x42B16C..0x42B1AD.  Exit: static-buffer check skips operator_delete,
temp CString dtor, TRUE.

Fixture: deterministic blk_alloc order both sides (this, chitin, bald,
game, res, strhdr, payload) so raw receiver compares land on equal
addresses (chitin+0x542 CDimm asserted via live PDB, res blob, payload).
Ours' CString(const char*, int) ctor (??0CString@@QAE@PBDH@Z) is stubbed
assign_ecx so sResName.m_pchData = payload+4, and a fake CStringData
header is planted immediately before the payload (compat CStringData is
{nRefs, nDataLength, nAllocLength} = 12 bytes, header base m_pchData-12:
nDataLength at payload-4 = the wire nLength, nRefs at payload-8 = 0;
nAllocLength would land on the payload's own spec-header dword and is
never read).  Ours' real CResRef operator=(const CString&) (0x78ACC0 port:
GetLength -> memset/memcpy(min(8,len)) -> uppercase loop) then computes
exact real content with zero stub events; ours' ~CString is stubbed
inline_ok so Release never std::frees the fake header.  malloc/free are
never reached on either side.

Exe-only inline_ok stubs (the exe's out-of-line CString/CResRef shapes;
ours runs the same logic inline as pure real code): CString_Construct-
WithLength 0x7FA7F5 (temp from the frame namebuf), CString_Destruct
0x7FCC1A, CResRef::CResRef(const CString&) 0x78A970 (cNewResRef stays
garbage -- every consumer of it is stubbed, so the garbage is never read
by real code), CResRef::operator== 0x40F940 (cNewResRef == helper
cResRef, i.e. "name empty"), CResRef::operator!= 0x78AB40 (vs the ""
literal 0x8C5CF8), CResRef::operator==(LPCTSTR) 0x78ABB0 (same question),
CResRef::operator=(LPCTSTR) 0x78AD40 and operator=(const CResRef&)
0x78AC30 -- the exe returns CResRef BY VALUE with a hidden sret pointer
as the FIRST stack arg (push order: source pushed first, sret last),
unlike ours' reference-return ABI; eax is unconsumed, ret 0.  The exe's
real 0x78A960 CResRef default ctor (pure 8-byte zero) stays REAL.

Masks (width/per-side only): Write arg0 &sFilePath (exe computes
game+0x4208 inline; ours reads its live m_sTempDir offset through the
GetObjectGame stub -- same game blob, different member offset) and Write
arg1 lpBuf (exe static 0x8D8FE4 vs ours' image STATICBUFFER -- both
static buffers, different image addresses); GetResObject arg0 &cNewResRef
and the frame CResRef slots of the exe-only shapes.  dwSize/unwritten
args masked where they are per-side frames; nType/bWarning/the resref
receiver compared for real.

Kept divergence (docstring, unobserved): ours clamps the resref copy at
RESREF_SIZE=8 (P4-10) while the exe copies nLength unchecked into its
frame buffer; every set keeps nLength <= 8 so the clamp never fires.

Expected streams (the five compared stubs: CDimm::GetResObject,
CRes::Request, CRes::CancelRequest, CRes::Write,
CDimm::ReleaseResObject):
  closed/not-host  [] + FALSE (guard)
  drop (nType 1010) [] + TRUE (both arms skipped)
  worldmap/store   [GetResObject, Request, Write, CancelRequest,
                    ReleaseResObject] + TRUE (arm 2's inlined teardown
                    hits the same stub addresses as arm 1's out-of-line
                    dtor)
  getres-null      [GetResObject, Write] + TRUE (fetch fails -> pRes 0,
                    cResRef reset; teardown sees pRes NULL)
  empty-name       [Write] + TRUE (cNewResRef == helper cResRef ("")
                    short-circuits both sides to the Write with pRes 0)
"""

CASE = {
    'name': 'CBaldurMessage_OnResourceRequest',
    'short': 'resreq',
    'exe': 0x42ADF0,
    'ours': ('map', '?OnResourceRequest@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'go': 0x786DF0,
        'go_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'can': 0x77E370,
        'can_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'wr': 0x77E690,
        'wr_ours': ('map', '?Write@CRes@@QAEHABVCString@@PAXI@Z'),
        'rro': 0x787CE0,
        'rro_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'cwlen': 0x7FA7F5,
        'ctd': 0x7FCC1A,
        'ccstr': 0x78A970,
        'ceq': 0x40F940,
        'cne': 0x78AB40,
        'ceqs': 0x78ABB0,
        'cass': 0x78AD40,
        'cass2': 0x78AC30,
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur': 0x8CF6DC,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'sbt': 0x8ABE0C,
        'spechdr': 0x85E670,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'ogg_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'cctl_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours' port copies the payload with the CRT memcpy, which MSVC
        # emits as `call thunk; jmp *[.idata slot]` -- the harness never
        # populates IAT slots, so the slot is stubbed with the established
        # c556970 idiom (see build).
        'memcpy_ours': ('import', 'memcpy'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    name = inp['name']
    nlen = len(name)
    payload = (bytes([0, 0, 0, nlen]) + name.encode()
               + pack('<I', inp['ntype']) + pack('<I', 0))

    # Identical allocation order both sides so the raw receiver compares
    # (chitin+0x542 CDimm, the res blob) land on equal addresses.
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1100)  # covers +0x542 CDimm, +0x952 CNetwork,
    #                            +0x1032/+0x1033 session bytes
    bald = blk_alloc(0x1D00)    # covers exe's inline [baldur]+0x1C54
    game = blk_alloc(0x4800)    # covers exe m_sTempDir at +0x4208
    res = blk_alloc(0x40)
    strhdr = blk_alloc(0x10)    # fake CStringData header for the payload
    pay = blk_alloc(len(payload))
    assert pay == strhdr + 0x10
    msgfrom = blk_alloc(4)
    dwsz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'], [
                    ('nMsgFrom', msgfrom, 4, 'val'),
                    ('pData', pay, len(payload), 'ref'),
                    ('dwSize', dwsz, 4, 'val')])
    m.uc.mem_write(pay, payload)
    m.set_arg('nMsgFrom', 0, pack('<I', 0))
    m.set_arg('dwSize', 0, pack('<I', len(payload)))

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['sbt'], 4) == pack('<I', 0x4000)
        assert m.uc.mem_read(addrs['spechdr'], 4) == pack('<I', 3)
    else:
        assert m.uc.mem_read(addrs['spec_ours'], 4) == pack('<I', 3)

    # -- per-side layout (live PDB for ours; listing literals for the exe)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cc = layout.our_offsets(pdb, 'CChitin')
        # the compared GetResObject/ReleaseResObject receivers must be
        # chitin+0x542 on both sides
        assert cc['cDimm'][0] == 0x542

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(a('chitin'), pack('<I', chitin))
    m.uc.mem_write(a('baldur'), pack('<I', bald))
    # the exe loads the CInfGame pointer INLINE from [g_pBaldurChitin]+0x1C54
    # (0x42b00b; ours goes through the GetObjectGame stub instead)
    m.uc.mem_write(bald + 0x1C54, pack('<I', game))
    if side == 'orig':
        # the exe's inlined session-accessor bytes (ours reads the same
        # inp values back from the GetSessionOpen/Hosting stubs)
        m.uc.mem_write(chitin + 0x1032, pack('<B', inp['open']))
        m.uc.mem_write(chitin + 0x1033, pack('<B', inp['host']))
    # fake CStringData header for ours' sResName view of payload+4:
    # nDataLength at payload-4, nRefs at payload-8 (both sides -- the exe
    # never reads below the payload, so the zeros are inert there).
    m.uc.mem_write(pay - 8, pack('<I', 0))
    m.uc.mem_write(pay - 4, pack('<I', nlen))

    # -- stubs: the five compared calls (same names both sides) ------------
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': a('go'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                # receiver chitin+0x542 compared; &cNewResRef is a per-side
                # frame; nType and bWarning compared
                'arg_masks': [None, 0, None, None],
                'default': {'ret': res if inp['fetch'] else 0}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': a('req'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': a('can'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::Write', 'kind': 'code',
                'addr': a('wr'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                # receiver pRes compared (legitimately 0 in getres-null);
                # &sFilePath (per-side m_sTempDir offset) and lpBuf (static
                # buffers at different image addresses) masked; dwSize compared
                'arg_masks': [None, 0, 0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::ReleaseResObject', 'kind': 'code',
                'addr': a('rro'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})

    # -- exe-only inline_ok shapes (the exe's out-of-line CString/CResRef
    #    code; ours runs the same logic inline as pure real code) -----------
    if side == 'orig':
        m.add_stub({'name': 'CString_ConstructWithLength', 'kind': 'code',
                    'addr': addrs['cwlen'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8,
                    # temp receiver + frame namebuf masked; nLength compared
                    'arg_masks': [0, 0, None],
                    'action': 'assign_ecx', 'deref': False,
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                    'addr': addrs['ctd'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # cNewResRef from the temp -- stubbed (the exe's real body would
        # read a garbage-bounded GetLength off its frame temp); every
        # consumer of cNewResRef is stubbed so the garbage is never read.
        m.add_stub({'name': 'CResRef::CResRef(const CString&)', 'kind': 'code',
                    'addr': addrs['ccstr'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': 'assign_ecx', 'deref': False,
                    'default': {'ret': 0}, 'inline_ok': True})
        # cNewResRef == helper cResRef -- "is the name empty"
        m.add_stub({'name': 'CResRef::operator==(const CResRef&)',
                    'kind': 'code', 'addr': addrs['ceq'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'default': {'ret': 1 if name == '' else 0},
                    'inline_ok': True})
        # helper cResRef != "" (fresh helper is "" -> FALSE; fires only in
        # the fetched arms' teardown, where cResRef holds the name)
        m.add_stub({'name': 'CResRef::operator!=(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['cne'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': 1}, 'inline_ok': True})
        # cNewResRef == "" -- same question as ceq, asked one gate later
        m.add_stub({'name': 'CResRef::operator==(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['ceqs'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': 1 if name == '' else 0},
                    'inline_ok': True})
        # exe returns CResRef BY VALUE: hidden sret pointer is the FIRST
        # stack arg (source pushed first, sret last); eax unconsumed -> 0
        m.add_stub({'name': 'CResRef::operator=(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['cass'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CResRef::operator=(const CResRef&)',
                    'kind': 'code', 'addr': addrs['cass2'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        # Ours calls what the exe inlines -- pure reads scripted from the
        # same inp values the exe's planted bytes carry.
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['host']},
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['ogg_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game},
                    'inline_ok': True})
        # sResName(pData + cnt, nCopyLength): plant m_pchData = payload+4
        # (the fake header above gives GetLength the wire nLength) so the
        # real CResRef operator=(const CString&) computes real content.
        m.add_stub({'name': 'CString::CString(const char*, int)', 'kind': 'code',
                    'addr': addrs['cctl_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, None],
                    'action': 'assign_ecx', 'deref': False,
                    'default': {'ret': 0}, 'inline_ok': True})
        # keep Release off the fake header (no std::free)
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['ctd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # Ours' CRT calls: the payload memcpy (nSize 0 in every set, so the
        # 'copy' action moves nothing and the exe's inline rep movsd also
        # moves nothing -- identical empty write lanes) through an IAT jump
        # thunk (`jmp *[.idata slot]`) the harness would otherwise leave
        # pointing at int3 padding.  MSVC keeps the CResRef op='s copy in
        # rep-movs form, so no memset stub fires.  Ours' /GS epilogue
        # @__security_check_cookie@4 is NOT stubbed: its real
        # body is cmp-only over the intact cookie and preserves al, so it
        # runs real and stays invisible (c577590 precedent) -- every stub
        # writes eax, which would clobber the al=TRUE set before it.
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, host=1, ntype=1015, name='AR1000GO', fetch=1)

SETS = {
    # Session guards: closed / not hosting -> FALSE before any call.
    'closed': dict(W, open=0),
    'not-host': dict(W, host=0),
    # Neither arm -> accepted and dropped, no helper, no recorded call.
    'drop': dict(W, ntype=1010, name='X'),
    # The world-map arm: fetch succeeds, full stream, teardown releases.
    'worldmap': dict(W),
    # The store arm: same stream through arm 2's inlined teardown.
    'store': dict(W, ntype=1014, name='X'),
    # GetResObject fails -> pRes 0, cResRef reset; Write on the NULL res.
    'getres-null': dict(W, name='X', fetch=0),
    # Empty name == the fresh helper's cResRef -> both sides short-circuit
    # to the Write with pRes 0.
    'empty-name': dict(W, name=''),
}
