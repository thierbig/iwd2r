"""0x4369E0 CBaldurMessage::MovieAnnounceStatus(CResRef sResMovie).

Host-side movie announcement (survey 121, the MSG_TYPE_MOVIE sender):
a session-open AND session-hosting guard, then the resref name is built
into the shared static network buffer and handed to
CNetwork::SendSpecificMessage(flags, 78, 65, buffer, len+1):

    if (!g_pChitin->cNetwork.GetSessionOpen()) return FALSE;   (bail: 1 dtor)
    if (!g_pChitin->cNetwork.GetSessionHosting()) return FALSE;(bail: 1 dtor)
    sResMovie.CopyToString(&sName);          (stubbed callee both sides)
    len = sName.GetLength();                 (exe: [m_pchData-8] inline;
                                              ours: same shape via ILT'd read)
    if (((len & 0xff) + 1) > 0x4000) new;    (exe, dead at len<=8)
    else buffer = 0x8D8FE4;                  (ours: len+1 > 0x4000, then
                                              buffer = 0xEDC3D8 -- same
                                              unreachable divergence)
    if (!buffer) return FALSE;               (never: static address)
    buffer[0] = (BYTE)len;
    GetBuffer(len) -> m_pchData;             (stubbed callee both sides)
    copy len bytes buffer+1 <- chars         (exe inline rep movsd/movsb;
                                              ours imported memcpy IAT thunk)
    SendSpecificMessage(sNameTemp, 0x300, 78, 65, buffer, len+1); (stubbed)
    ~sNameTemp; ~sResMovie;                  (2 dtors on the reaching path)
    return TRUE;

Flags: [0x85E660]|[0x85E664] = SEND_ALL_PLAYERS|SEND_GUARANTEED = 0x300
(exe); ours reads ?SEND_ALL_PLAYERS/?SEND_GUARANTEED@CNetwork@@2HB map
globals (both asserted == 0x100/0x200, never planted).  Type/subtype: exe
loads bytes [0x84CF92]=0x4E / [0x84CF94]=0x41 into xor-cleaned dwords
(0x436abb/0x436ac3, so the pushed dwords carry no upper garbage); ours
compiles the literals 0x4E/0x41 -- unmasked pins.  STATIC_MESSAGE_BUFFER
size gate: exe [0x8ABE0C]==0x4000 (image value, what makes the static arm
win); ours folds the constant.

The guard bytes are the inlined CNetwork accessors: exe tests
[chitin+0x1032]/[+0x1033] directly; ours reloads g_pChitin per guard and
calls GetSessionOpen/GetSessionHosting on the CNetwork embedded at
chitin+0x952 (embedding + member offsets asserted from the live PDB;
inline_ok stubs scripted from the same inp bytes).

By-value CResRef arg: 8 bytes at entry_esp+4, passed as TWO 4-byte 'val'
blobs ('rlo' + 'rhi'); CopyToString's receiver is the first dword's
address = entry_esp+4 on BOTH sides (exe lea ecx,[esp+0x24] = E+4; ours
lea ecx,[ebp+8] = E+4), so the receiver pin is unmasked.  The resref
CHARS are never read: CopyToString is stubbed and writes a fake CString
data pointer (length dword at ptr-8, chars at ptr) THROUGH its out-param
into the local CString -- c511640/c511d00 idiom -- driving every
downstream read and the wire copy from the case.

Image watch 'wxbuf' (9 bytes: length byte + up to 8 name chars): exe
0x8D8FE4 vs ours ?STATICBUFFER@@3PAEA.  Both windows are zero-planted in
build(): the exe's address sits past the raw .data end (zero-filled at
emulated load) while ours' STATICBUFFER carries unrelated linker bytes at
rest (f7 3a 32 3b ...) -- the at-rest content is not this function's
behavior, so both sides start from zeros and the post-run compare sees
len byte + name chars + zero tail identically.

Masks (width/frame only): CopyToString out-param &sResMovie and
GetBuffer's this (per-side frame slots); SSM name pointer (exe pushes the
temp's real address, ours pushes eax after the ctor stub) and buffer
pointer (per-side image RVAs).  Everything else unmasked: CopyToString
receiver (E+4 both sides), GetBuffer's len arg, SSM receiver
(chitin+0x952), flags 0x300, type 0x4E, subtype 0x41, dwSize len+1.
The length BYTE in the image lane and the copied chars pin the wire
content byte-for-byte.

Never reached (no stubs): exe operator new 0x7FC95B / operator delete
0x7FC984 and ours' ILT'd new/delete (alloc gate needs len+1 > 0x4000);
both sides' NULL-buffer FALSE arms; ours' /GS security check (real code,
cmp-only over the intact cookie -- no stub, c42adf0 secchk lesson).

Expected verdicts: closed / not-host bail before CopyToString with an
empty write list and one dtor on each side -> EQUAL; the four reaching
sets land EQUAL(state) -- both sides write the watched image window at
their own RVAs (exe rep-movs per-dword events vs ours' single memcpy
block also differ in granularity), so the raw write-sequence compare
diverges while calls (stub-name streams: CopyToString, GetBuffer,
SendSpecificMessage, CString(LPCTSTR), 2x dtor), the u8 return and the
image bytes all match.
"""

CASE = {
    'name': 'CBaldurMessage_MovieAnnounceStatus',
    'short': 'movann',
    'exe': 0x4369E0,
    'ours': ('map', '?MovieAnnounceStatus@CBaldurMessage@@QAEEVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 9}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'cts_orig': 0x78A9F0,
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'gbuf_orig': 0x7FCFFE,
        'gbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        # one stub name covers both sides: the exe's CString_Construct
        # 0x7FCC88 and ours' ??0CString@@QAE@PBD@Z are the same 1-arg ctor
        'ctorlp_orig': 0x7FCC88,
        'ctorlp_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        # image constants: asserted live, never planted
        'ty_orig': 0x84CF92,
        'st_orig': 0x84CF94,
        'smbuf_orig': 0x8ABE0C,
        'sal_orig': 0x85E660,
        'sal_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'sga_orig': 0x85E664,
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    name_bytes = inp['name'].encode('ascii')
    assert len(name_bytes) <= 8

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides; the by-value CResRef lives at
    # entry_esp+4 as two 4-byte 'val' blobs (start() pushes right-to-left).
    this = blk_alloc(CASE['this_size'])
    b_rlo = blk_alloc(4)
    b_rhi = blk_alloc(4)
    strb = blk_alloc(0x20)   # fake CStringData + chars
    chit = blk_alloc(0x1100)  # covers chitin+0x1032/0x1033 (exe guard bytes)
    data_ptr = strb + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('rlo', b_rlo, 4, 'val'), ('rhi', b_rhi, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x4e'   # MSG_TYPE_MOVIE
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x41'   # MOVIE_ANNOUNCE
        assert m.uc.mem_read(addrs['smbuf_orig'], 4) == \
            struct.pack('<I', 0x4000)   # STATIC_MESSAGE_BUFFER_SIZE
        assert m.uc.mem_read(addrs['sal_orig'], 4) == \
            struct.pack('<I', 0x100)    # SEND_ALL_PLAYERS
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)    # SEND_GUARANTEED
    else:
        assert m.uc.mem_read(addrs['sal_ours'], 4) == \
            struct.pack('<I', 0x100)
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)

    # -- ours-side layout (live PDB): CNetwork embed + guard members -------
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == 0x1032
        assert net_rel + net['m_bIsHost'][0] == 0x1033

    # -- plants ------------------------------------------------------------
    m.set_arg('rlo', 0, name_bytes[0:4].ljust(4, b'\0'))
    m.set_arg('rhi', 0, name_bytes[4:8].ljust(4, b'\0'))
    # fake CStringData: [ptr-8] = length (GetLength inline read), chars at ptr
    m.uc.mem_write(data_ptr - 8, struct.pack('<i', len(name_bytes)))
    m.uc.mem_write(data_ptr, name_bytes)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        # the exe's inlined session-accessor bytes (ours reads the same
        # inp values back from the GetSessionOpen/Hosting stubs)
        m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
        m.uc.mem_write(chit + 0x1033, struct.pack('<B', inp['host']))
    # zero the watched static-buffer windows on both sides BEFORE the run
    # (exe .data tail is zero at load; ours' STATICBUFFER carries linker
    # bytes at rest -- see the docstring; the watch covers unwritten tail
    # bytes whenever len < 8, so the at-rest content must not leak in)
    if side == 'orig':
        m.uc.mem_write(0x8D8FE4, b'\x00' * 9)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 9)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['cts_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],   # out-param &sResMovie: per-side frame
                'default': {'writes': [(0, [data_ptr])], 'ret': 0}})
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['gbuf_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],   # this = per-side frame slot; len pin
                'rets': [data_ptr]})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952, flags 0x300, type 0x4E, subtype
                # 0x41, dwSize len+1 unmasked; name temp ptr + buffer ptr
                # (per-side image RVA) masked
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': addrs['ctorlp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],   # receiver per-side frame; ptr literal
                'default': {'ret': 0}})
    # covers BOTH dtors (name temp + sResMovie) -- same address per side
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        # the exe inlines the empty-global init of sResMovie; ours calls the
        # default ctor (inline_ok: invisible in ours' compared stream)
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours calls what the exe inlines (pure reads scripted from inp)
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['host']},
                    'inline_ok': True})
        # vanilla inlines the copy (rep movsd + movsb); ours imports memcpy
        # through the vcruntime140 IAT (call -> jmp dword ptr [slot])
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, host=1, name='movie')

SETS = {
    # reaching: guard passes, buffer built, SSM fired, TRUE
    'happy': dict(W),
    'name-8': dict(W, name='longname'),   # max in-bounds: 8-char copy
    'name-1': dict(W, name='a'),          # movsb-only tail
    'name-empty': dict(W, name=''),       # dwSize 1, zero-length copy
    # bail arms: guard fails, one dtor, empty stream, FALSE
    'closed': dict(W, open=0),
    'not-host': dict(W, host=0),
}
