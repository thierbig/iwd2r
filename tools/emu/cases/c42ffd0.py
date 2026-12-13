"""CASE 0x42FFD0 CBaldurMessage::OnObjectAdd(BYTE nMsgFrom, BYTE* pData,
DWORD dwSize) -> BOOLEAN (multiplayer 'remote player sent a game object',
G5-NET; ours ?OnObjectAdd@CBaldurMessage@@QAEEHPAEI@Z,
src/CMessage.cpp:3791).

Fixture: this = CBaldurMessage blob (exe 0xF7 / ours 247, m_bInOnObjectAdd at
this+0 both sides, field_mapped False); chitin (0x1100) and baldur (0x1D40)
blobs planted as g_pChitin / g_pBaldurChitin (exe literals 0x8CF6D8 /
0x8CF6DC, ours ('map',...) globals).  [baldur+0x1C54] = GAME_PAGE on both
sides (== ours m_pObjectGame offset 0x1C54, asserted).  Session-open byte at
chitin+0x1032 (exe inlines the byte test; ours calls the real inline
CNetwork::GetSessionOpen == m_bConnectionEstablished, nested cNetwork offset
0x6E0 => 0x952 + 0x6E0 = 0x1032, asserted) and m_nLocalPlayer at chitin+0x10DC
(nested offset asserted) are planted at the SAME absolute offsets both sides.
Wire buffer = one 'ref' block [3-byte spec header][pid][objid][type BYTE]
[osize DWORD][object data]; both sides parse pid@+3 objid@+7 type@+11
size@+12 body@+16 (SPEC_MSG_HEADER_LENGTH=3: ours reads the compile-time
constant, the exe loads it from the .rdata global [0x85E670] whose image init
IS 3-verified - so the header offset compares without a plant); dwSize
(16+osize) is ignored by the exe and by ours ((void)dwSize) but feeds the
entry-arg normalization.

The sprite lives at SPRITE_PAGE = 0x10080000, deliberately INSIDE the emulator
STACK region (writes normalize to 'stack' and are dropped): ctor/vtable
traffic, SetResRef, AI-type copies, remote-ID stamps (exe +0x62/+0x66 vs ours
+0x6C/+0x70) and m_nEnemyAlly never reach the write-seq compare, so the known
exe/ours CGameSprite size divergence (exe asks operator-new for 0x9D16, ours
0x9442) stays invisible.  Only the PLANTS are read: m_id (exe +0x5C / ours
read live) = 0x77 (feeds the compared InitiateControl third arg and
AddCharacterToAllies arg), m_liveTypeAI 64 bytes (exe +0x3DFA / ours read live), m_animation.m_animation (exe +0x50F0 / ours read live) =
ANIMOBJ_PAGE so the UTIL_ASSERT_MSG guard passes on both sides.

Waivers (all confirmed against the listing before writing this case):
1. Vtable-pocket calls: exe dispatches GetPersonalSpace / GetTerrainTable /
   GetAIType / SetAIType / AddToArea through planted pocket slots
   ([0x4300DF] / [0x4300E8] / [0x4300FD] / [0x43011D] / [0x430138] are the
   call sites of the dead type-17 path, reused as pocket magic); ours is
   stubbed at the real functions resolved from the build map.  SPRVT_PAGE /
   ANIMVT_PAGE plant the slot tables; [SPRITE_PAGE] = SPRVT_PAGE and
   [ANIMOBJ_PAGE] = ANIMVT_PAGE are planted manually on both sides because
   the stubbed ctors never write vtables.
2. STACK-region scratch (sprite page, CString heap pages
   0x10050000-0x10070000, the 0x4001 copy at 0x10040000, all locals): writes
   drop; the offsets ours reads are pinned by the layout asserts above.
3. nw / ??2 / ??_U / dl / ??3 / malloc / free are inline_ok=True on both
   sides: the exe operator-news the sprite AND the copy from one 0x7FC95B
   (rets [COPY_PAGE, SPRITE_PAGE]) while ours splits ??_U(copy) / ??2(sprite);
   exe dl is 1-arg vs ours ??3 2-arg; ours' real CString ctor/dtor path needs
   ours-only ('import', 'malloc'/'free') iat stubs because ours' CResRef
   (CString) ctor reads live CString content (stubbing the ctors would hand
   it garbage).  Sizes are masked: exe 0x9D16 vs ours 0x9442 sprite
   allocation is the known struct-size divergence.
4. BOTH compilers inline CResHelper<CResCRE,1009>::SetResRef (src/CRes.h:85)
   into OnObjectAdd - the out-of-line COMDAT is dead on both sides - so the
   inlined sequence is stubbed at the real callees, each side resolved to its
   own image (ours via ('map',...), never literals).  Exe call order (listing
   0x430225-0x43068E): CCreatureFile ctor 0x712370, CDimm::GetResObject
   0x786DF0 (rets CRES_PAGE), CRes::Request 0x77E610, CResRef operator=
   0x78AC30, GetDataSize 0x7123C0 (rets 0x2000), GetData 0x7123B0 (rets
   CREDATA_PAGE), ReleaseData 0x5C7B00, CCreatureFile dtor 0x4821C0; ours
   mirrors cfgetresobject/cfrequest/cfgetdatasize/cfgetdata/cfrelease/cfdtor
   via ('map',...) onto its own CDimm::GetResObject / CRes::Request /
   CCreatureFile::GetDataSize / GetData / ReleaseData / dtor symbols.
   SIGNATURE DIVERGENCE (masked by inline_ok, args don't compare): exe
   ReleaseData ends ret 4 and its call site 0x43044A pushes one arg, ours'
   ?ReleaseData@CCreatureFile@@QAEXXZ takes none - pop differs per side
   (exe 4, ours 0).  GetResObject rets CRES_PAGE so neither side walks the
   real CDimmKeyTable (ours' real body would div by the zeroed planted
   table); GetData/GetDataSize rets feed the stubbed sprite ctor fixed
   values on both sides.  Exe-only stubs (inline_ok): GetObjectGame
   0x40CB10 (ours' is an inline header read of baldur+0x1C54, invisible) and
   the exe CResRef/CString/Unload pockets ctstr1 0x7FC98F
   (true ret 4: the receiver-slot push at the call site is the NEXT call's
   arg, so pop counts the callee's own ret N, not the adjacent pushes),
   ctstr2 0x7FA7F5 (2/8), ctstr3 0x7FCD07 (1/4), ctstr4
   0x7FCD57 (2/4, true ret 4 — the temp CString slot pushed before it
   belongs to the following GetArea call), ctd 0x7FCC1A x5, crref0 0x78A960 x2
   (bare ret), crrefcp 0x78A970, crref-t1 0x78AB40 (dead: [esp+0x34]=0),
   crref-t2 0x78ABB0 (ret 0 => je taken), crref-t3 0x78AD40 (dead both sites).
   The exe resref-eq block falls through on stubbed pockets ([esp+0x24] holds
   the saved esp, a stack address, so the je at 0x430336 is not taken;
   [esp+0x34]=0 skips the 0x430346 arm; crref-t2 returning 0 jumps 0x430392).
5. The exe SetResRef overload takes a CString while ours takes a CResRef; the
   single stub spec masks only this, and the arg normalizes as 'STACK*' on
   both sides.  Same for GetArea's by-value CString (exe passes the temp's
   m_pchData dword, ours passes a pointer to the temp - arg masked to 0).
6. Unknown-type arm: the exe leaks the copied object data (0x4306F9 has no
   free); ours calls DestroyBuffer first (NO-EXE-LEAKS rule).  The copy alloc
   itself is forced onto the heap both sides ([0x8ABE0C]=0x4000 plant +
   osize=0x4001 > ours' compiled STATICBUFFERSIZE 0x4000) and the copy
   destination is STACK region, so exe rep-movsd vs ours memcpy-stub chunking
   never compares.
7. CAIObjectType::Set 0x40B6E0 runs REAL on both sides (5 exe call sites ==
   ours' 5 Set calls); all targets are STACK region so the 64-byte copies
   drop.  m_startTypeAI's Set writes bl (nEnemyAlly) at [esp+0x94]/local on
   both sides - dropped equally.
8. InitiateControl args are compared RAW ([0,None,None,None]): exe pushes
   edi(pid)/ebx(objid)/eax(m_id) => (5,42,0x77), ours calls
   InitiateControl(nRemotePlayerID, nRemoteObjectID, pSprite->m_id) => the
   same tuple, which pins the wire header parse end to end.  The exe ALSO
   stamps m_remoteObjectID +0x66 / m_remotePlayerID +0x62 (dropped STACK).
9. GRID divisors ([0x84D6A0]=16 SIZEX, [0x84D6A1]=12 SIZEY), LIST_FRONT
   ([0x84C50C]=0) and the EA gate constants ([0x847C3C]=0x0F CONTROLCUTOFF,
   [0x847C36]=3 FAMILIAR) are REAL exe image bytes, verified equal to ours'
   compiled constants; nEnemyAlly=2 takes AddCharacterToAllies on both sides
   (the familiar arm 0x5BDAA0/0x700F20 stays dead).  GetNearestOpenSquare's
   nPersonalSpace arg is masked 0xFF because the exe pushes the byte-size
   slot with garbage in the upper 3 bytes; ptOpen (0x33,0x44) comes from the
   stub's rets_writes into the STACK sret, 'ret':'arg0' returns the CPoint.
10. Ours' GetRemoteObjectArray (inline lea, src/CInfGame.h:398) and
    GetSessionOpen run REAL over planted globals - pure-lea/planted-byte
    patterns produce no stub events.
11. Type 17 (container) path unexercised; type=0 set drives the unknown arm.
"""
import struct
from pathlib import Path

SPRITE_PAGE = 0x10080000  # inside STACK region: writes drop
COPY_PAGE = 0x10040000  # inside STACK region
CSTR1 = 0x10050000  # ours-only CString heap pages, inside STACK region
CSTR2 = 0x10060000
CSTR3 = 0x10070000
CSTR4 = 0x10080000 - 0x1000  # spare malloc ret, still STACK region
SPRVT_PAGE = 0x1C000000
ANIMOBJ_PAGE = 0x2A000000
ANIMVT_PAGE = 0x2B000000
AREA_PAGE = 0x14000000
TTABLE_PAGE = 0x1D000000
CREDATA_PAGE = 0x18000000
CRES_PAGE = 0x1E000000
AIOT_PAGE = 0x1A000000
GAME_PAGE = 0x1F000000

CASE = {
    'name': 'CBaldurMessage::OnObjectAdd',
    'short': 'OnObjectAdd',
    'exe': 0x42FFD0,
    'ours': ('map', '?OnObjectAdd@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF7,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        # COMPARED stubs (exe literal / ours map-resolved)
        'roafind': 0x59B300,
        'roafind_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'roainit': 0x59BB40,
        'roainit_ours': ('map', '?InitiateControl@CGameRemoteObjectArray@@QAEHIHH@Z'),
        'getarea': 0x5B7510,
        'getarea_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
        'sprctor': 0x6EF990,
        'sprctor_ours': ('map', '??0CGameSprite@@QAE@PAEHHGIGGIVCPoint@@G@Z'),
        'ssetresref': 0x42FDC0,
        'ssetresref_ours': ('map', '?SetResRef@CGameSprite@@QAEXABVCResRef@@@Z'),
        'getnearestopen': 0x548B80,
        'getnearestopen_ours': ('map', '?GetNearestOpenSquare@CSearchBitmap@@QAE?AVCPoint@@V2@PBEEF@Z'),
        'addtoallies': 0x5BD9D0,
        'addtoallies_ours': ('map', '?AddCharacterToAllies@CInfGame@@QAEHH@Z'),
        'personalspace': 0x4300DF,  # exe call dword [eax+0x5c] at 0x4304A0
        'personalspace_ours': ('map', '?GetPersonalSpace@CGameAnimationType@@UAEEXZ'),
        'terraintable': 0x4300E8,  # exe call dword [eax+0xa0] at 0x4304D4
        'terraintable_ours': ('map', '?GetTerrainTable@CGameSprite@@UAEPBEXZ'),
        'getaitype': 0x4300FD,  # exe call dword [eax+0x10] at 0x430506
        'getaitype_ours': ('map', '?GetAIType@CGameObject@@UAEABVCAIObjectType@@XZ'),
        'setaitype': 0x43011D,  # exe call dword [eax+0xbc] at 0x4305AD
        'setaitype_ours': ('map', '?SetAIType@CGameSprite@@UAEXABVCAIObjectType@@HH@Z'),
        'addtoarea': 0x430138,  # exe call dword [eax+8] at 0x430643
        'addtoarea_ours': ('map', '?AddToArea@CGameSprite@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        # alloc/free, never compared (arity drift + known size divergence)
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'anw_ours': ('map', '??_U@YAPAXI@Z'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
        # exe-only pockets / exe-only stubs (inline_ok)
        'getobjectgame': 0x40CB10,
        'cfgetdata': 0x7123B0,
        'cfgetdatasize': 0x7123C0,
        'cfrelease': 0x5C7B00,
        'cfdtor': 0x4821C0,
        'cfgetresobject': 0x786DF0,
        'cfrequest': 0x77E610,
        'crassign': 0x78AC30,
        'crt2': 0x78ABB0,
        'crt1': 0x78AB40,
        'crt3': 0x78AD40,
        'ul': 0x77E370,
        'ctstr1': 0x7FC98F,
        'ctstr2': 0x7FA7F5,
        'ctstr3': 0x7FCD07,
        'ctstr4': 0x7FCD57,
        'ctd': 0x7FCC1A,
        'crref0': 0x78A960,
        'crrefcp': 0x78A970,
        # ours-only mirrors of the exe's inline_ok SetResRef-block stubs:
        # BOTH sides inline CResHelper<CResCRE,1009>::SetResRef
        # (src/CRes.h:85) at the sprite arm's `creatureFile.SetResRef(...,
        # TRUE, TRUE)`, so ours needs the same redirects the exe gets --
        # ours' CDimm::GetResObject is a REAL call inside OnObjectAdd and
        # walks the real CDimmKeyTable (FindKey->Hash->div by the zeroed
        # planted table), which is why the out-of-line CResHelper
        # SetResRef COMDAT (resolved by name via ('map',...)) never fires.
        'cfgetresobject_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'cfrequest_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cfgetdata_ours': ('map', '?GetData@CCreatureFile@@QAEPAEXZ'),
        'cfgetdatasize_ours': ('map', '?GetDataSize@CCreatureFile@@QAEIXZ'),
        'cfrelease_ours': ('map', '?ReleaseData@CCreatureFile@@QAEXXZ'),
        'cfdtor_ours': ('map', '??1CCreatureFile@@QAE@XZ'),
        # planted globals
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

W = dict(open=1, local=5, msgfrom=9, pid=5, objid=42, type=49, osize=0x4001,
         roafind_rets=[0])
SETS = {
    'miss': dict(W),
    'closed': dict(W, open=0),
    'ownmsg': dict(W, msgfrom=5),
    'knownpair': dict(W, roafind_rets=[1]),
    'empty': dict(W, osize=0),
    'unknown': dict(W, type=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        gs = layout.our_offsets(pdb, 'CGameSprite')
        # read live: #249's CAIObjectType packing moved the sprite members
        # (m_id 0x64 -> 0x60, m_liveTypeAI 0x39E8 -> 0x399C,
        # m_animation.m_animation 0x47DC -> 0x4784)
        ours_sprite = (gs['m_id'][0], gs['m_liveTypeAI'][0],
                       layout.nested_offset(pdb, 'CGameSprite',
                                            ('m_animation', 'm_animation')))
        # cNetwork sits at chitin+0x952; +0x6E0 composes to exe's literal 0x1032
        assert layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished')) == 0x1032
        assert layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_nLocalPlayer')) == 0x10DC
        assert layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0] == 0x1C54
        assert layout.our_offsets(pdb, 'CBaldurMessage')['m_bInOnObjectAdd'][0] == 0

    osize = inp['osize']
    inner = bytes([6]) + b'SPR001' + bytes([6]) + b'AR1000' + \
        pack('<ii', 100, 200) + bytes([2])
    body = inner[:osize] if osize <= len(inner) else inner + bytes(osize - len(inner))
    pdata = bytes(3) + pack('<II', inp['pid'], inp['objid']) + \
        bytes([inp['type']]) + pack('<I', osize) + body

    size = max(CASE['this_size'], 247)
    this = blk_alloc(size)
    pdata_blk = blk_alloc(len(pdata))
    nmsg_cell = blk_alloc(4)      # 'val' args live in allocated cells
    dwsize_cell = blk_alloc(4)
    chitin = blk_alloc(0x1100)
    baldur = blk_alloc(0x1D40)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [
                    ('nmsg', nmsg_cell, 4, 'val'),
                    ('pdata', pdata_blk, len(pdata), 'ref'),
                    ('dwsize', dwsize_cell, 4, 'val'),
                ])
    m.set_arg('nmsg', 0, pack('<I', inp['msgfrom']))
    m.set_arg('pdata', 0, pdata)   # 'ref' block must be PLANTED: blk_alloc zeroes it
    m.set_arg('dwsize', 0, pack('<I', 16 + osize))

    for base, n in ((SPRVT_PAGE, 0x1000), (ANIMOBJ_PAGE, 0x1000),
                    (ANIMVT_PAGE, 0x1000), (AIOT_PAGE, 0x1000),
                    (GAME_PAGE, 0x4000)):
        m.uc.mem_map(base, n)

    chglob = 0x8CF6D8 if side == 'orig' else a('chitin')
    bdglob = 0x8CF6DC if side == 'orig' else a('baldur')
    m.uc.mem_write(chglob, pack('<I', chitin))
    m.uc.mem_write(bdglob, pack('<I', baldur))
    m.uc.mem_write(chitin + 0x1032, bytes([inp['open']]))
    m.uc.mem_write(chitin + 0x10DC, pack('<I', inp['local']))
    m.uc.mem_write(baldur + 0x1C54, pack('<I', GAME_PAGE))
    m.uc.mem_write(SPRITE_PAGE, pack('<I', SPRVT_PAGE))
    mid, ltai, anim = (0x5C, 0x3DFA, 0x50F0) if side == 'orig' else ours_sprite
    m.uc.mem_write(SPRITE_PAGE + mid, pack('<I', 0x77))
    m.uc.mem_write(SPRITE_PAGE + ltai, bytes(range(64)))
    m.uc.mem_write(SPRITE_PAGE + anim, pack('<I', ANIMOBJ_PAGE))
    m.uc.mem_write(ANIMOBJ_PAGE, pack('<I', ANIMVT_PAGE))
    m.uc.mem_write(ANIMVT_PAGE + 0x5C, pack('<I', a('personalspace')))
    for slot, name in ((0x8, 'addtoarea'), (0x10, 'getaitype'),
                       (0xA0, 'terraintable'), (0xBC, 'setaitype')):
        m.uc.mem_write(SPRVT_PAGE + slot, pack('<I', a(name)))
    m.uc.mem_write(AIOT_PAGE, bytes(range(64)))
    if side == 'ours':
        # Ours materializes real CAIObjectType copies here: GetAIType's
        # result and &sprite->m_liveTypeAI are each copied through the
        # un-stubbed ?Set@CAIObjectType@@QAEXABV1@@Z body (the exe passes
        # the GetAIType pointer straight into its stubbed SetAIType at
        # 0x4305AD and never dereferences the page).  Every one of those
        # copies assigns the source's base CString, so each source needs
        # an empty-string m_pchData over a readable CStringData header --
        # buffers live inside the mapped AIOT page (header 12 bytes below
        # the char*).  The exe-side plant stays bytes(range(64)); the exe
        # does not read it.
        m.uc.mem_write(AIOT_PAGE, pack('<I', AIOT_PAGE + 0x110))
        m.uc.mem_write(AIOT_PAGE + 0x104, pack('<iii', 1, 0, 0))
        m.uc.mem_write(AIOT_PAGE + 0x110, bytes(1))
        m.uc.mem_write(SPRITE_PAGE + ltai, pack('<I', AIOT_PAGE + 0x120))
        m.uc.mem_write(AIOT_PAGE + 0x114, pack('<iii', 1, 0, 0))
        m.uc.mem_write(AIOT_PAGE + 0x120, bytes(1))
    if side == 'orig':
        m.uc.mem_write(0x8ABE0C, pack('<I', 0x4000))
        # [0x85E670] = CNetwork::SPEC_MSG_HEADER_LENGTH stays at its image
        # init 3 (verified against the file): planting 0 here desyncs the
        # exe's pid/objid/type/size parse from ours' compile-time constant.

    # COMPARED stubs - same spec shape on both sides (a() resolves per side).
    for spec in (
        {'name': 'roafind', 'addr': a('roafind'), 'conv': 'thiscall',
         'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, 0],
         'rets': list(inp['roafind_rets'])},
        {'name': 'roainit', 'addr': a('roainit'), 'conv': 'thiscall',
         'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
         'rets': [1]},
        {'name': 'getarea', 'addr': a('getarea'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, 0], 'rets': [AREA_PAGE]},
        {'name': 'sprctor', 'addr': a('sprctor'), 'conv': 'thiscall',
         'nargs': 11, 'pop': 44, 'arg_masks': [0] * 12,
         'rets': [SPRITE_PAGE]},
        {'name': 'ssetresref', 'addr': a('ssetresref'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None]},
        {'name': 'getnearestopen', 'addr': a('getnearestopen'),
         'conv': 'thiscall', 'nargs': 6, 'pop': 24,
         'arg_masks': [0, None, None, None, None, 0xFF, None],
         'ret': 'arg0', 'rets_writes': [[(0, [0x33, 0x44])]]},
        {'name': 'addtoallies', 'addr': a('addtoallies'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'rets': [1]},
        {'name': 'personalspace', 'addr': a('personalspace'),
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
         'rets': [5]},
        {'name': 'terraintable', 'addr': a('terraintable'),
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
         'rets': [TTABLE_PAGE]},
        {'name': 'getaitype', 'addr': a('getaitype'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0], 'rets': [AIOT_PAGE]},
        {'name': 'setaitype', 'addr': a('setaitype'), 'conv': 'thiscall',
         'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, 0]},
        {'name': 'addtoarea', 'addr': a('addtoarea'), 'conv': 'thiscall',
         'nargs': 4, 'pop': 16, 'arg_masks': [0, None, None, None, None]},
    ):
        m.add_stub(spec)

    if side == 'orig':
        for spec in (
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [0], 'rets': [COPY_PAGE, SPRITE_PAGE],
             'inline_ok': True},
            {'name': 'dl', 'addr': a('dl'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None], 'inline_ok': True},
            {'name': 'getobjectgame', 'addr': a('getobjectgame'),
             'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'rets': [GAME_PAGE], 'inline_ok': True},
            {'name': 'cfgetdata', 'addr': a('cfgetdata'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'rets': [CREDATA_PAGE], 'inline_ok': True},
            {'name': 'cfgetdatasize', 'addr': a('cfgetdatasize'),
             'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'rets': [0x2000], 'inline_ok': True},
            {'name': 'cfrelease', 'addr': a('cfrelease'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'inline_ok': True},
            {'name': 'cfdtor', 'addr': a('cfdtor'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'cfgetresobject', 'addr': a('cfgetresobject'),
             'conv': 'thiscall', 'nargs': 3, 'pop': 12,
             'arg_masks': [0, None, None, None], 'rets': [CRES_PAGE],
             'inline_ok': True},
            {'name': 'cfrequest', 'addr': a('cfrequest'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'crassign', 'addr': a('crassign'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
             'inline_ok': True},
            {'name': 'crt2', 'addr': a('crt2'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'inline_ok': True},
            {'name': 'crt1', 'addr': a('crt1'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'inline_ok': True},
            {'name': 'crt3', 'addr': a('crt3'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
             'inline_ok': True},
            {'name': 'ul', 'addr': a('ul'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'ctstr1', 'addr': a('ctstr1'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 4, 'arg_masks': [0, None, None],
             'inline_ok': True},
            {'name': 'ctstr2', 'addr': a('ctstr2'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
             'inline_ok': True},
            {'name': 'ctstr3', 'addr': a('ctstr3'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'inline_ok': True},
            {'name': 'ctstr4', 'addr': a('ctstr4'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 4, 'arg_masks': [0, None, None],
             'inline_ok': True},
            {'name': 'ctd', 'addr': a('ctd'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'crref0', 'addr': a('crref0'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'crrefcp', 'addr': a('crrefcp'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'inline_ok': True},
        ):
            m.add_stub(spec)
    else:
        for spec in (
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [0], 'rets': [SPRITE_PAGE],
             'inline_ok': True},
            {'name': 'anw', 'addr': a('anw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None], 'rets': [COPY_PAGE],
             'inline_ok': True},
            {'name': 'dl', 'addr': a('dl'), 'conv': 'cdecl', 'nargs': 2,
             'pop': 0, 'arg_masks': [None, 0], 'inline_ok': True},
            {'name': 'malloc', 'addr': a('malloc'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': [CSTR1, CSTR2, CSTR3, CSTR4], 'inline_ok': True},
            {'name': 'free', 'addr': a('free'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'inline_ok': True, 'default': {'ret': 0}},
            {'name': 'cfgetresobject', 'addr': a('cfgetresobject'),
             'conv': 'thiscall', 'nargs': 3, 'pop': 12,
             'arg_masks': [0, None, None, None], 'rets': [CRES_PAGE],
             'inline_ok': True},
            {'name': 'cfrequest', 'addr': a('cfrequest'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'cfgetdata', 'addr': a('cfgetdata'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'rets': [CREDATA_PAGE], 'inline_ok': True},
            {'name': 'cfgetdatasize', 'addr': a('cfgetdatasize'),
             'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'rets': [0x2000], 'inline_ok': True},
            # ours' ReleaseData is no-arg (QAEXXZ) unlike the exe's ret-4
            # 0x5C7B00 -- pop must match OUR call site (0 bytes), not the exe's
            {'name': 'cfrelease', 'addr': a('cfrelease'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'cfdtor', 'addr': a('cfdtor'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'mcpyiat', 'addr': a('mcpyiat'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
             'inline_ok': True, 'default': {'ret': 0}},
            {'name': 'msetiat', 'addr': a('msetiat'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
             'inline_ok': True, 'default': {'ret': 0}},
        ):
            m.add_stub(spec)

    return m
