"""0x432C50 CBaldurMessage::SendChatMessage(CString& sChatMessage) -> BOOLEAN.

The /say and /whisper chat path (survey 122; sibling of 0x43B4E0/0x437FD0/
0x4297C0, port src/CMessage.cpp:5142).  Listing 0x432c50..0x43307d (all
boundaries verified):

    default-construct sMessage [F+0x10] / sTarget [F+0x14] /
        sLocalName [F+0x18]: exe inlines tombstone stores, ours calls
        CString() (ours-only, inline_ok)
    if (!chitin [0x8cf6dc]->m_bConnectionEstablished [+0x1032]):
        closed arm 0x432bfa-ish: sTarget = "" / sMessage =
        "You talking to me?" (op=(LPCTSTR) 0x7fcd57 x2 BOTH sides) then
        jmp common tail -- AddMessage only, no send block
    open: sLocalName = m_sLocalPlayerName [+0x1050]
        (exe op=(const CString&) 0x7fcd07 into [F+0x18]; ours COPY CTOR
        0x8fba50 -- registered under the SAME stub name, c4297c0 rule)
    nColon = sChatMessage.Find(":") (0x7fab62 / ours 0x8fc3e0; 1v1,
        this = the caller's CString& on BOTH sides, comparable)
    if (nColon != -1 && cNetwork [+0x952]->FindPlayerIDByName(sName, 0)
        (0x7a72b0 / ours 0x6ae2c0; this = chitin+0x952 both sides)):
        whisper arm 0x432d20..0x432f01: sTarget = sName; sMessage =
        "[" + sLocalName + "->" + sName + "]:  " + sChatMessage.Mid(nColon+1)
        -- the exe fires its Left 0x7faa72 THREE times here (sName temp
        for FPIDN, sTarget, the concat anchor) and does the Mid as RAW
        POINTER ARITHMETIC over GetBuffer's return (lea eax+nColon+1);
        ours fires Left ONCE (then op= into sName/sTarget) and calls the
        real Mid -- 3-vs-1 count asymmetry, both stubs inline_ok
    else plain arm 0x432e5c: sTarget = ""; sMessage =
        "[" + sLocalName + "]:  " + sChatMessage
        (whisper-unknown = Find hit + FPIDN 0 lands HERE, on both sides)
    common tail 0x432f01: exe appends afxChNil [0x8cfb0c] (identity
        concat tTail = operator+(CString&,CString&) 0x7fcdfd, then
        rewrites the slot; ours OMITS the identity append -- content
        neutral, inline_ok) then m_cChatBuffer [this+8].AddMessage(&sMessage)
        (0x442c30 / ours 0x49ab90)
    if (chitin->m_bConnectionEstablished): (tail guard 0x432f6a; exe
        re-reads through g_pChitin [0x8cf6d8], ours re-calls the real
        GetSessionOpen 0x6ae8c0 -- both pure over the same planted byte)
        dwSize = sMessage.GetLength() + 1 (inline both sides, read off
        the FINAL blob header after the op= propagation)
        buf: ja heap when dwSize > [STATICBUFFERSIZE 0x8abe0c] (unsigned);
        the live constant is 0x4000 (asserted), so only dwSize 0x4001
        takes it -- static ebx = 0x8d8fe4 / ours folds jbe to 0xedd428.
        heap arm: exe push eax; call operator new 0x7fc95b (caller-cleans);
        OURS calls ??_U@YAPAXI@Z (array new 0xb97c57 through ILT 0x40c699)
        -- same name/role, recorded 1v1, arg dwSize comparable.
        allocation-failure bail (test ebx,ebx -> FALSE) UNDRIVABLE:
        bump_new never returns NULL (docstring note)
        buf[0] = BYTE(len); exe GetBuffer 0x7fcffe runs REAL and pure
        over the planted CStringData header (nRefs 1, len == alloc) and
        rep movsd/movsb copies the chars; ours CRT memcpy import
        (c43b4e0 rule) -- content proven through the static-buffer image
        watch on the static sets; the huge set's copy lands in the new'd
        blk (not watched) and is proven by dwSize instead
        if (CStringCompare(sTarget, "") [0x7e7a54 / ours 0x8fc110 -- the
        SAME function both sides, map-verified] == 0)
            flags = SEND_GUARANTEED [0x85e664] | SEND_ALL_PLAYERS
            [0x85e66c] | SEND_JOINING_PLAYERS [0x85e660]
        (all six consts are REAL out-of-line loads on both sides --
        asserted live, never planted; whisper keeps flags = 0x200)
        SendMessage_(sTarget, flags, buf, dwSize) (0x7a8250 / ours
        0x6b0a90; this = chitin+0x952 both sides; dwSize comparable =
        the per-set formatted-length proof)
        DestroyBuffer inline: cmp buf, static; je skip -- static sets
        never delete; huge: exe operator delete 0x7fc984 (1-arg) vs
        ours sized ??3@YAXPAXI@Z (push 1; push buf) -- arg-count
        asymmetry, inline_ok (c4297c0 rule)
    return TRUE (all paths set al explicitly; ret 4)

Comparison surface = stub stream + u8 ret + the watched static-buffer
image region (0x110 bytes >= 4 + max static payload).  `this` is never
derefs'd before the first net lea; chitin lives in a blk planted through
BOTH exe globals (0x8cf6d8 AND 0x8cf6dc -- the exe uses the baldur
global for the top guard/FPIDN/name/SendMessage_ and the chitin global
for the tail guard, all offsets chitin-relative) and ours' single
g_pChitin.  this_size 0x9C follows c43b4e0/c4297c0 (exe's CBaldurMessage
extent, pack(2)); ours' m_cChatBuffer at +8 asserted against the PDB.

Masks (width/frame only):
* Find: this = the caller's CString& (the same argblk both sides),
  comparable; the ":" literal is per-image, masked.
* FindPlayerIDByName: this = chitin+0x952 comparable; &sName is a
  per-side frame slot (SSM precedent), masked; bPartial 0 comparable.
* AddMessage: this = this+8 (embedded CChatBuffer, blk) comparable;
  &sMessage per-side frame slot, masked.
* CStringCompare: plain-family sets compare two per-image literals ->
  [0,0]; whisper sets keep the planted nameblob ptr in arg0 (comparable,
  proves sTarget = sName through the op= propagation) and mask only the
  tombstone -> [None,0] (c4297c0's per-set mask switch).
* SendMessage_: this comparable; &sTarget frame slot and the per-side
  static/heap buf RVA masked; flags and dwSize compare UNMASKED (the
  0xB00-vs-0x200 flag split and the formatted length are the per-set
  content proof together with the image watch).
* operator new arg (dwSize) comparable.
* op=(const CString&): ONE name both sides; ours registers TWO
  addresses (op= 0x8fbb70 for sName/sTarget/sMessage, copy ctor 0x8fba50
  for sLocalName) so the exe's single 0x7fcd07 (2 plain / 5 whisper
  calls) matches ours (2 / 3) under one stream name; inline_ok (the
  exe's accumulator op= and identity tTail make counts asymmetric).
* op=(LPCTSTR): recorded 2v2 closed / 1v1 every open set; source
  literals per-image masked, receivers comparable frame slots.
* Left (exe 0x7faa72 x3 whisper vs ours x1) and Mid (ours-only): the
  count asymmetry above; inline_ok; rets_writes still plant the nameblob
  pointer into every retbuf so the op= propagations feed real values.
* concats: ONE name both sides (exe char*-,CString& / CString&,char* /
  CString&,CString& trio vs ours (CString,CString) 0x8fbc10 +
  (CString,LPCTSTR) 0x8fbd30); inline_ok; every call rets_writes the
  FINAL blob into its retbuf (uniform value -> order-free list), which
  is what makes the op= chain land the real formatted message in
  sMessage on both sides.
* ctd inline_ok (per-path dtor counts differ); ours-only CString()
  (exe inlines tombstones) and CString(LPCTSTR) (exe has no counterpart
  -- ours' "[" temp; exe goes straight through operator+(char*,...)).
  ours-only memcpy iat stub (exe inlines rep movs).

Layout: chitin embed +0x952, guard +0x1032 (= cNetwork + 0x6e0) and the
name +0x1050 (= cNetwork + 0x6fe) asserted against ours' PDB per side.

Image constants asserted live, never planted: exe [0x8abe0c] = 0x4000
(drives the static/heap split), and all three SEND consts on BOTH sides
(exe 0x85e664/0x85e66c/0x85e660 = 0x200/0x800/0x100, ours' named
out-of-line consts really loaded).

Expected verdicts: all seven sets EQUAL -- same recorded stream, same
u8 ret, same flags/dwSize, same static-buffer bytes on the six static
sets.  Mid-wait/session-drop arms do not exist here (no wait loop).
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
NAME_REL = 0x1050        # + CNetwork::m_sLocalPlayerName
CHATBUF_REL = 0x8        # CBaldurMessage::m_cChatBuffer (pack(2) both)

CASE = {
    'name': 'CBaldurMessage::SendChatMessage',
    'short': 'SendChatMessage',
    'exe': 0x432C50,
    'ours': ('map', '?SendChatMessage@CBaldurMessage@@QAEEAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x110}],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'opstr': 0x7FCD07,
        'opstr_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        # ours-only: the sLocalName copy ctor plays the exe's op= role
        # (see Masks) -- registered under the SAME stub name
        'opstr2_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'oplit': 0x7FCD57,
        'oplit_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'find': 0x7FAB62,
        'find_ours': ('map', '?Find@CString@@QBEHPBD@Z'),
        'fp': 0x7A72B0,
        'fp_ours': ('map', '?FindPlayerIDByName@CNetwork@@QAEIABVCString@@E@Z'),
        'addmsg': 0x442C30,
        'addmsg_ours': ('map', '?AddMessage@CChatBuffer@@QAEXABVCString@@@Z'),
        'cmp': 0x7E7A54,
        'cmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'sendmsg': 0x7A8250,
        'sendmsg_ours': ('map',
                         '?SendMessage_@CNetwork@@QAEEABVCString@@IPAEI@Z'),
        'left': 0x7FAA72,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        # ours-only (exe does the Mid as raw pointer arithmetic)
        'mid_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
        # the concat trio vs ours' pair -- ONE stream name (see Masks)
        'cat_ccs': 0x7FCED7,      # operator+(char*, CString&)
        'cat_ccs_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'cat_scs': 0x7FCE63,      # operator+(CString&, char*)
        'cat_scs_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
        'cat_scc': 0x7FCDFD,      # operator+(CString&, CString&)
        'ctorlit_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'new': 0x7FC95B,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only: see Masks
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'memcpy_ours': ('import', 'memcpy'),
        # image constants (asserted, never planted)
        'staticsize': 0x8ABE0C,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'allp': 0x85E66C,
        'allp_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'join': 0x85E660,
        'join_ours': ('map', '?SEND_JOINING_PLAYERS@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # net embed / guard / name agree per side (asserted; drift loud)
    if side == 'ours':
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == NET_REL
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_sLocalPlayerName'][0] == NAME_REL
        cbm = layout.our_offsets(pdb, 'CBaldurMessage')
        assert cbm['m_cChatBuffer'][0] == CHATBUF_REL

    chat = inp['chat']
    msg = inp['msg']
    la = len(chat)
    fl = len(msg)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    # the per-side planted blobs: local player name, the caller's chat
    # string, the FINAL formatted message -- all with real CStringData
    # headers (nRefs 1, len == alloc: GetBuffer pure, c43b4e0 rule)
    nameb = blk_alloc(12 + 9)
    if la + fl + 28 > 0x7F00:
        # huge set: chat == msg content (both b'H'*0x4000) -> share ONE
        # CStringData so both blobs fit the 0x8000 block area; every
        # consumer here (GetBuffer copy, AddMessage, cmp) reads or masks
        # it identically on both sides, and dwSize/new-arg stay the proof
        assert la == fl and chat == msg
        chatb = finb = blk_alloc(12 + la)
    else:
        chatb = blk_alloc(12 + la)
        finb = blk_alloc(12 + fl)
    argblk = blk_alloc(4)        # the caller's CString& sChatMessage
    aarg = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('sChatMessage', aarg, 4, 'val')])

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
    # SEND consts: real out-of-line loads on BOTH sides (flag block)
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200
    assert struct.unpack('<I', m.uc.mem_read(a('allp'), 4))[0] \
        == (0x800 if side == 'orig' else 0x100)
    assert struct.unpack('<I', m.uc.mem_read(a('join'), 4))[0] \
        == (0x100 if side == 'orig' else 0x800)

    # -- plants ------------------------------------------------------------
    m.set_arg('sChatMessage', 0, struct.pack('<I', argblk))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbaldur'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    # m_sLocalPlayerName CString SLOT (the exe's op= source /
    # ours' copy-ctor source deref it through this slot)
    m.uc.mem_write(chitin + NAME_REL, struct.pack('<I', nameb + 12))
    m.uc.mem_write(nameb + 0, struct.pack('<iii', 1, 9, 9))
    m.uc.mem_write(nameb + 12, b'LOCALNAME')
    m.uc.mem_write(chatb + 0, struct.pack('<iii', 1, la, la))
    m.uc.mem_write(chatb + 12, chat)
    m.uc.mem_write(finb + 0, struct.pack('<iii', 1, fl, fl))
    m.uc.mem_write(finb + 12, msg)
    m.uc.mem_write(argblk, struct.pack('<I', chatb + 12))
    nb = nameb + 12               # what every Left/op= lands in sTarget

    # -- stubs -------------------------------------------------------------
    # op=(const CString&): ONE name; ours registers the op= AND the
    # copy ctor (sLocalName) so the exe's single 0x7fcd07 matches (Masks)
    opstr = {'name': 'CString::operator=(const CString&)', 'kind': 'code',
             'addr': a('opstr'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
             'action': 'assign_ecx', 'deref': True, 'inline_ok': True}
    m.add_stub(opstr)
    if side == 'ours':
        m.add_stub(dict(opstr, addr=addrs['opstr2_ours']))
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('oplit'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False})
    # Find: this = the caller's CString& (argblk, comparable both sides)
    m.add_stub({'name': 'CString::Find', 'kind': 'code', 'addr': a('find'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'rets': [inp['findret']]})
    # FPIDN: this = chitin+0x952 comparable; &sName frame slot masked
    m.add_stub({'name': 'CNetwork::FindPlayerIDByName', 'kind': 'code',
                'addr': a('fp'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, 0], 'rets': [inp['fpret']]})
    m.add_stub({'name': 'CChatBuffer::AddMessage', 'kind': 'code',
                'addr': a('addmsg'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'default': {'ret': 0}})
    # scripted match/mismatch: whisper sets keep the planted nameblob
    # arg0 comparable (proves sTarget = sName), plain-family masks it
    whisper = inp['findret'] != -1 and inp['fpret'] == 1
    colon = inp['findret'] != -1
    m.add_stub({'name': 'CStringCompare', 'kind': 'code', 'addr': a('cmp'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, 0] if whisper else [0, 0],
                'rets': [inp['cmpret']]})
    # SendMessage_: flags + dwSize compare UNMASKED (per-set proof)
    m.add_stub({'name': 'CNetwork::SendMessage_', 'kind': 'code',
                'addr': a('sendmsg'), 'conv': 'thiscall', 'nargs': 4,
                'pop': 16,
                'arg_masks': [None, 0, None, 0, None],
                'default': {'ret': 0}})
    # operator new: only the huge set reaches it, 1v1 recorded
    m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': a('new'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    # exe 1-arg delete vs ours sized delete -- inline_ok (c4297c0 rule)
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a('del'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})
    # Left: exe fires it 3x per full whisper vs ours 1x (Mid is raw
    # pointer arithmetic on the exe) -- inline_ok, but every call still
    # plants the nameblob pointer so the op= chain feeds real values
    lefts = (3 if whisper else 1) if colon else 0
    m.add_stub({'name': 'CString::Left', 'kind': 'code', 'addr': a('left'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'arg0',
                'rets_writes': [[(0, [nb])]] * lefts, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::Mid', 'kind': 'code',
                    'addr': a('mid'), 'conv': 'thiscall', 'nargs': 2,
                    'pop': 8, 'ret': 'arg0',
                    'rets_writes': [[(0, [nb])]] * (1 if whisper else 0),
                    'inline_ok': True})
    # concats: ONE stream name; every call rets_writes the FINAL blob
    # (uniform value -> the per-registration split stays order-free)
    cats = (6 if whisper else 4) if inp['open'] else 0
    cats_ours = (5 if whisper else 3) if inp['open'] else 0
    fw = [[(0, [finb + 12])]] * (cats if side == 'orig' else cats_ours)
    # Calling convention splits per side: the exe's concat trio is
    # CALLEE-clean (`ret 0xc` in each body: cat_scc 0x7fce60, cat_scs
    # 0x7fced4, cat_ccs 0x7fcf48 -- while new 0x7fc95b / del 0x7fc984 /
    # cmp 0x7e7a54 get per-call `add esp,4/8` in the same function), so
    # pop 12 restores esp correctly.  Ours' CString operator+ trio is
    # cdecl CALLER-clean -- ours' SendChatMessage batch-cleans the args
    # (`add $0x3c,%esp` @0x69bfe1, `add $0x24,%esp` @0x69c074), so a pop-12
    # stub would double-pop and drift esp UP per call (drifted esp makes the
    # next real `call` push the retaddr into the &sMessage local slot; the
    # CString gate then reads a garbage length and new[] blows the scratch
    # heap -- the nsb10u failure mode).
    cat = {'name': 'CString::operator+', 'kind': 'code',
           'conv': 'cdecl', 'nargs': 3,
           'pop': 12 if side == 'orig' else 0, 'ret': 'arg0',
           'rets_writes': fw, 'inline_ok': True}
    m.add_stub(dict(cat, addr=a('cat_ccs')))
    m.add_stub(dict(cat, addr=a('cat_scs')))
    if side == 'orig':
        m.add_stub(dict(cat, addr=a('cat_scc')))
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        # exe inlines CString() (tombstone stores) for the frame locals
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # exe has no counterpart (operator+(char*,...) direct); ours
        # constructs the "[" temp through CString(LPCTSTR)
        m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['ctorlit_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'action': 'assign_ecx', 'deref': False,
                    'inline_ok': True})
        # exe inlines rep movsd/movsb; ours calls the CRT memcpy import
        # (c43b4e0 rule)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, chat=b'Hello there', findret=-1, fpret=0, cmpret=0,
         msg=b'[LOCALNAME]:  Hello there')

SETS = {
    # session closed -> joke message queued locally, no send block
    'closed': dict(W, open=0, chat=b'', msg=b''),
    # plain say: sTarget "", flags get ALL|JOINING on top of GUARANTEED
    'plain': dict(W),
    # empty chat: formatted prefix only, dwSize 15
    'empty-chat': dict(W, chat=b'', msg=b'[LOCALNAME]:  '),
    # known player: whisper format, sTarget = sName, flags stay 0x200
    'whisper': dict(W, chat=b'Alyx: greetings', findret=4, fpret=1,
                    cmpret=1, msg=b'[LOCALNAME->Alyx]:  greetings'),
    # colon but unknown player -> falls back to the plain format with
    # the full chat text (flags 0xB00 again)
    'whisper-unknown': dict(W, chat=b'Alyx: greetings', findret=4,
                            fpret=0, cmpret=0,
                            msg=b'[LOCALNAME]:  Alyx: greetings'),
    # whisper with a space in the name (Left boundary differs)
    'whisper-long': dict(W, chat=b'Alyx Vance: hello there', findret=10,
                         fpret=1, cmpret=1,
                         msg=b'[LOCALNAME->Alyx Vance]:  hello there'),
    # dwSize 0x4001 > STATICBUFFERSIZE: heap arm both sides (operator
    # new + delete); the allocation-failure bail is UNDRIVABLE
    # (bump_new never NULL) -- see docstring
    'huge': dict(W, chat=b'H' * 0x4000, msg=b'H' * 0x4000),
}
