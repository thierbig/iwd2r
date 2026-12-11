"""0x431CA0 CBaldurMessage::SwapItemReply(BOOLEAN bResult, CItem* pItem,
STRREF errorCode) -> BOOLEAN.

The MP swap-item REPLY builder (survey 121; the caller is 0x4319C0
OnSwapItemRequest, call at 0x431C77).  Both sides build

    {BYTE bResult; [BYTE hasItem; [BYTE len; char resRef[len];
     WORD use1; WORD use2; WORD use3; WORD wear; DWORD flags]];
     DWORD errorCode}

in the shared static network buffer and hand it to
CNetwork::SendSpecificMessage(sPlayerName, SEND_GUARANTEED, 73, 114, buf,
dwSize):

    GetPlayerName(nMsgFrom, sPlayerName);   (stubbed callee both sides)
    hasItem = bResult == 1 && pItem != NULL;
    dwSize = 5 / 6 / (len & 0xff) + 19;     (miss / no-item / item)
    buffer = 0x8D8FE4;                      (alloc gate dwSize > 0x4000 dead
                                              at dwSize <= 27; ours folds the
                                              gate away entirely -- the len
                                              source is a movzx byte <= 255,
                                              MSVC-provable, so ours stores
                                              absolute immediates with no
                                              new/delete and no NULL check)
    buf[0] = bResult;                       (exe: every path; ours: item
                                              path only -- the zero-planted
                                              static buffer carries the same
                                              wire bytes on miss/no-item)
    miss:     errorCode at buf[1];          (dwSize 5)
    no-item:  buf[1] = 0, errorCode at buf[2];   (dwSize 6)
    item:     buf[1] = hasItem, buf[2] = len, copy len bytes at buf[3]
              (exe GetBuffer + rep movsd/movsb; ours memcpy IAT thunk),
              GetUsageCount(0/1/2) WORDs, wear WORD, flags DWORD,
              errorCode at buf[len+15];    (dwSize len+19)
    assert cnt == dwSize;                   (dead cmp both sides: exe line
                                              0x1b17, ours line 0x1242)
    SendSpecificMessage(...); 2x ~CString;  return TRUE.

Dead-argument-slot reuse differs (compiler choice, no wire effect): the exe
materializes hasItem in the CONSUMED nMsgFrom stack slot (0x431D59 /
0x431D52), ours materializes sResRef in the CONSUMED bResult arg slot
([ebp+0xC]).

Compiler-shape divergence around the resref copy (all masked or inline_ok):
the exe builds a CResRef temp (default ctor 0x78A960 UNCONDITIONALLY on
every set, operator= 0x78AC30 item-path-only) and CopyToString reads the
temp, thenCString::GetBuffer 0x7FCFFE + inline rep movsd/movsb; ours has no
CResRef local -- CopyToString's receiver is pItem+8 directly, and the copy
is the vcruntime140 IAT memcpy thunk 0xBC34C5.  Ours' 2 CString default
ctors are inline_ok'd; the exe's CResRef ctor/operator=/GetBuffer are
inline_ok'd.

CItem offset divergence (the KNOWN exe struct-size divergence family --
do NOT change layouts): the exe reads m_wear at item+0x1E and m_flags at
item+0x20, ours at +0x1A/+0x1C (ours' CopyToString receiver is pItem+8 vs
the exe's +0xC).  The fixture packs ONE item blob so both sides read the
SAME wire values: WORD@0x1A = wear W, DWORD@0x1C = flags F, DWORD@0x20 = F,
with the invariant W == F >> 16 (the exe's wear read lands on the HIGH half
of ours' flags dword).  F = 0x00030007, W = 0x0003 -- wire wear/flags
identical byte-for-byte while the item block's live reads all come from
per-side offsets.

The resref CHARS planted at item+0xC are never read: CopyToString is
stubbed on both sides and writes a fake CString data pointer (length dword
at ptr-8, chars at ptr) through its out-param -- the c511640/c4369e0 idiom
-- driving the length read and the copy from the case.

Image watch 'wxbuf' (27 bytes = max payload 19 + 8 resref chars): exe
0x8D8FE4 vs ours ?STATICBUFFER@@3PAEA (map-level public; asserted to sit at
ours' compiled immediate 0xEDC3D8).  Both windows zero-planted in build()
(ours' STATICBUFFER carries unrelated linker bytes at rest; sets shorter
than 27 compare unwritten tail bytes).

Masks: GetPlayerName's out CString& (per-side frame), CopyToString's
receiver (exe CResRef temp vs ours pItem+8) and out-param (per-side frame),
GetBuffer's this, SSM's name pointer (per-side frame) and buffer pointer
(per-side image RVA).  Pinned: both GetPlayerName args (receiver chitin
+0x952 both sides -- asserted from the live PDB -- and nMsgFrom), SSM
receiver (chitin+0x952), SEND_GUARANTEED 0x200, type 73, subtype 114,
dwSize per set, GetUsageCount receivers (the same planted blob address on
both sides) and indices 0/1/2, the fake CString length, and every wire byte
in the watched window.

Never reached (no stubs): both sides' UtilAssert (dead cnt==dwSize cmp),
exe operator new 0x7FC95B / delete 0x7FC984 and ours' ILT'd new/delete
(alloc gate needs dwSize > 0x4000, dead at dwSize <= 27), both NULL-buffer
bail arms (ours folds the NULL check away entirely), ours' /GS security
check (real cmp-only code over the intact cookie -- no stub, c42adf0
lesson).

Expected verdicts: all five sets reach SSM and write the watched window at
per-side RVAs (and the item sets' copies differ in event granularity: exe
rep-movsd/movsb per-dword + tail-byte vs ours' single memcpy block), so all
land EQUAL(state): calls, u8 return and image bytes match, raw write
sequences diverge on the image lane only.
"""

CASE = {
    'name': 'CBaldurMessage_SwapItemReply',
    'short': 'swaprep',
    'exe': 0x431CA0,
    'ours': ('map', '?SwapItemReply@CBaldurMessage@@QAEEHEPAVCItem@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 27}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpn_orig': 0x7A7240,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'cts_orig': 0x78A9F0,
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'guc_orig': 0x4E84B0,
        'guc_ours': ('map', '?GetUsageCount@CItem@@QAEGH@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        # exe-side inline_ok compiler shapes
        'crrctor_orig': 0x78A960,   # CResRef::CResRef (every set)
        'cropeq_orig': 0x78AC30,    # CResRef::operator= (item sets)
        'gbuf_orig': 0x7FCFFE,      # CString::GetBuffer (item sets)
        'memcpyiat_ours': ('import', 'memcpy'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        # image constants: asserted live, never planted
        'ty_orig': 0x84CF58,        # MSG_TYPE_SWAPITEM (73)
        'st_orig': 0x84CF5A,        # MSG_SUBTYPE_SWAPITEM_REPLY (114)
        'smbuf_orig': 0x8ABE0C,     # STATIC_MESSAGE_BUFFER_SIZE (0x4000)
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
    WEAR = 0x0003
    FLAGS = 0x00030007
    assert WEAR == FLAGS >> 16   # the wire-invariant: exe wear read = high half

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides -> identical blob addresses (the
    # GetUsageCount receiver pins rely on this).
    this = blk_alloc(CASE['this_size'])
    b_msg = blk_alloc(4)
    b_res = blk_alloc(4)
    b_itm = blk_alloc(4)
    b_err = blk_alloc(4)
    item = blk_alloc(0x30)   # covers ours' reads to +0x20 and exe's to +0x24
    strb = blk_alloc(0x20)   # fake CStringData + chars
    chit = blk_alloc(0x1100)  # covers the CNetwork embed at chitin+0x952
    data_ptr = strb + 12
    item_ptr = item if inp['item'] else 0
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('msg', b_msg, 4, 'val'), ('res', b_res, 4, 'val'),
                 ('itm', b_itm, 4, 'val'), ('err', b_err, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x49'   # type 73
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x72'   # subtype 114
        assert m.uc.mem_read(addrs['smbuf_orig'], 4) == \
            struct.pack('<I', 0x4000)   # STATIC_MESSAGE_BUFFER_SIZE
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)    # SEND_GUARANTEED
    else:
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)
        assert addrs['staticbuf_ours'] == 0xEDC3D8   # ours' compiled immediates

    # -- ours-side layout (live PDB): CNetwork embed + CItem reads ---------
    wear_off, flags_off = 0x1A, 0x1C       # exe-listing-verified ours values
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        ci = layout.our_offsets(pdb, 'CItem')
        wear_off = ci['m_wear'][0]         # 0x1A: exe reads +0x1E instead
        flags_off = ci['m_flags'][0]       # 0x1C: exe reads +0x20 instead

    # -- plants ------------------------------------------------------------
    m.set_arg('msg', 0, struct.pack('<i', inp['msg']))
    m.set_arg('res', 0, struct.pack('<B', inp['res']))
    m.set_arg('itm', 0, struct.pack('<I', item_ptr))
    m.set_arg('err', 0, struct.pack('<I', inp['err']))
    # the CItem packing that makes the divergent offsets wire-identical
    # (exe m_wear +0x1E / m_flags +0x20 [listing 0x431E54/0x431E5F],
    #  ours +0x1A / +0x1C; W == F >> 16 puts W in ours' wear slot AND in the
    #  high half of ours' flags dword, which is the exe's wear read)
    m.uc.mem_write(item + wear_off, struct.pack('<H', WEAR))    # ours wear
    m.uc.mem_write(item + flags_off, struct.pack('<I', FLAGS))  # ours flags
    m.uc.mem_write(item + 0x20, struct.pack('<I', FLAGS))       # exe flags
    m.uc.mem_write(item + 0x0C, name_bytes.ljust(8, b'\0'))     # never read
    # fake CStringData: [ptr-8] = length (GetLength reads), chars at ptr
    m.uc.mem_write(data_ptr - 8, struct.pack('<i', len(name_bytes)))
    m.uc.mem_write(data_ptr, name_bytes)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    # zero the watched static-buffer windows on both sides BEFORE the run
    # (ours' STATICBUFFER carries linker bytes at rest; sets shorter than
    # 27 bytes compare unwritten tail bytes)
    if side == 'orig':
        m.uc.mem_write(0x8D8FE4, b'\x00' * 27)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 27)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': addrs['gpn_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0],   # out CString& per-side frame
                'default': {'ret': 0}})   # nothing downstream reads sPlayerName
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['cts_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # receiver: exe CResRef temp vs ours pItem+8 (compiler shape,
                # c43b080 receiver-drift precedent); out-param per-side frame
                'arg_masks': [0, 0],
                'default': {'writes': [(0, [data_ptr])], 'ret': 0}})
    m.add_stub({'name': 'CItem::GetUsageCount', 'kind': 'code',
                'addr': addrs['guc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],   # receiver = same blob both sides
                'rets': [0x1111, 0x2222, 0x3333]})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952, SEND_GUARANTEED, type 73, subtype
                # 114, dwSize pinned; name temp ptr + buffer ptr masked
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        # ours builds its 2 local CStrings with default ctors; the exe has
        # none of these (inline_ok: invisible in ours' compared stream)
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # vanilla inlines the payload copy (rep movsd + movsb); ours imports
        # memcpy through the vcruntime140 IAT (call -> jmp [slot])
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    else:
        # the exe's CResRef temp machinery (ctor EVERY set, operator= item
        # sets) and GetBuffer are compiler shapes ours does not have
        m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                    'addr': addrs['crrctor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CResRef::operator=', 'kind': 'code',
                    'addr': addrs['cropeq_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                    'addr': addrs['gbuf_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4,
                    'arg_masks': [0, None],   # this per-side frame; len pin
                    'rets': [data_ptr], 'inline_ok': True})
    return m


W = dict(msg=5, res=1, item=1, name='longname', err=0x0BAD0D01)

SETS = {
    # reaching: hasItem, full item block, dwSize len+19
    'item': dict(W),
    'item-short': dict(W, name='a'),      # movsb-only tail, dwSize 20
    'item-empty': dict(W, name=''),       # dwSize 19, zero-length copy
    # successful reply with no item: 6-byte {1, 0, errorCode}
    'no-item': dict(W, item=0, name='', err=0x0BAD0D02),
    # failed swap: 5-byte {0, errorCode}
    'miss': dict(W, res=0, item=0, name='', err=0x0BAD0D03),
}
