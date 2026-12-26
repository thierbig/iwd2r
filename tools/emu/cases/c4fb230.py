"""0x4FB230 CMessageContainerAddItem::Run() (evidence
docs/evidence/4FB230.md; scratch listings /tmp/{exe,ours}-4fb230.txt,
all addresses listing-verified).

Shape (both sides, arm-for-arm identical): deny-lock m_targetId via
CGameObjectArray::GetDeny(id, ta, &ppContainer, -1) -- retry while
SHARED (4) or DENIED (5); any other non-SUCCESS status bails WITHOUT
a release.  On deny SUCCESS: query the container's type through
vtable slot 1 (+0x4, GetObjectType -- planted STUB_PAGE pocket);
only TYPE_CONTAINER (0x11, baked constant in both images: exe compares
'11' inline, ours CGameObject.cpp byte) takes the delivery path:
pItem = (m_item.cResRef != "") ? new CItem(m_item) : NULL;
pContainer->SetItem(m_slotNum, pItem); then CompressContainer() when
m_bCompressContainer, else new CMessageContainerItems(pContainer,
GetId(), GetId()) and hand it to the message handler
(AddMessage(pMessage, FALSE)); every SUCCESS path closes with
ReleaseDeny(m_targetId).

Structure waivers (deliberate, all listing-verified): the exe inlines
CGameObject::GetId as a flat read of container+0x5C and
CBaldurChitin::GetMessageHandler as a pure LEA of chitin+0x4980
(ours embeds m_cMessageHandler at the same 0x4980), while ours calls
the real un-inlined helpers -- the fixture plants the id and the
chitin->game chain so both sides land on identical values (the
GetObjectGame/GetObjectArray walk is real code on ours, data reads on
the exe; neither side records a stub for it -- c4facf0 doctrine).
The ResRef emptiness gate is REAL CODE on both sides: exe calls
CResRef::operator== (0x78abb0), ours CResRef::operator!= (ILT
0x40a4cf -> 0x6f25e0) -- inverse polarity feeding an inverse branch.
Being real calls, neither side records a stub, so the polarity
difference never enters the recorded lanes; the resref bytes are
planted at each side's own offset (exe this+0x18 = m_item 0xC +
CItem cResRef 0xC; ours via layout) and the branch is exercised for
real -- a mis-reconstructed ours compare reads unplanted zeros and
routes the wrong way.

AddMessage splits by arity: exe calls the 3-arg overload
(pMsg, 0, subtype) with the subtype fetched through an EXE-ONLY
virtual CMessageContainerItems::GetMsgSubType (call [edx+4] on the
freshly constructed message -- planted pocket vtable, single-side
inline_ok stub); ours calls the 2-arg overload (pMsg, FALSE).  Same
stub NAME both sides (per-side arity, inline_ok -- task-162
precedent); the exe-only subtype arg is masked 0 so the lanes
compare on (receiver, pMessage) alone.

The two copy-constructors (CItem(CItem&) and
CMessageContainerItems(pContainer, id, id)) are stubbed both sides:
their real bodies paint the side's own vtable pointer into the
destination block, which would DIFF a byte-exact final_state for a
non-fixture reason.  The new returns feed the ctor receivers and the
SetItem pItem arg, so the allocation shape (which news happen, in
what order) is still checked.  The VC6 new-returns-NULL arm (pItem
NULL after a failed CItem new) is a structural difference and is not
exercised.

SETS cover: full delivery with compress (one new, SetItem +
Compress); no-compress (two news, ctor, AddMessage, no Compress);
empty resref (no CItem new, SetItem(NULL) + AddMessage); empty
resref with compress (SetItem(NULL) + Compress, no news); deny
SHARED-retries twice into the full path; deny NO_MEMORY bail (no
release at all); non-container type (ReleaseDeny only).
"""

import struct
from pathlib import Path

# exe-side frozen literals (listing-verified; evidence 4FB230.md)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin::m_pObjectGame exe offset
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray exe offset
EXE_TID = 0x4              # CMessage::m_targetId (exe)
EXE_ITEM = 0xC             # CMessageContainerAddItem::m_item (exe)
EXE_RESREF = 0x18          # m_item.cResRef (exe: m_item + CItem 0xC)
EXE_SLOT = 0xFA            # m_slotNum (exe)
EXE_COMP = 0xFC            # m_bCompressContainer (exe)
EXE_MID = 0x5C             # CGameObject::m_id (exe; ours matches, 0x5C)

# STUB_PAGE pockets, identical addresses both sides (planted vtables).
# A vtable slot CELL holds a POINTER to the stub entry (the entry itself
# is zeros; the code hook fires there) -- c4fd1d0 doctrine.
OFF_GV = 0x110             # container vftable (slot-1 cell at +0x4)
OFF_GS = 0x150             # GetObjectType stub entry
OFF_CV = 0x190             # new-message vftable (slot-1 cell at +0x4)
OFF_MS = 0x1D0             # GetMsgSubType stub entry (exe-only dispatch)

CASE = {
    'name': 'CMessageContainerAddItem::Run',
    'short': 'ContainerAddItem::Run',
    'exe': 0x4FB230,
    'ours': ('map', '?Run@CMessageContainerAddItem@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageContainerAddItem',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ic_orig': 0x4E7900,
        'ic_ours': ('map', '??0CItem@@QAE@ABV0@@Z'),
        'si_orig': 0x480300,
        'si_ours': ('map', '?SetItem@CGameContainer@@QAEXFPAVCItem@@@Z'),
        'cc_orig': 0x4801A0,
        'cc_ours': ('map',
                    '?CompressContainer@CGameContainer@@QAEXXZ'),
        'mc_orig': 0x4FB3C0,
        'mc_ours': ('map',
                    '??0CMessageContainerItems@@QAE@PAVCGameContainer@@'
                    'HH@Z'),
        'am_orig': 0x4F7530,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage'
                           '@@H@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    # 0x1D00: chitin spans past the 0x1C54 m_pObjectGame cell; the
    # whole set of allocations must stay under the 0x8000 block-area
    # sentinel
    this = blk_alloc(size)
    cont = blk_alloc(0x100)
    citem = blk_alloc(0x100)
    cmsg = blk_alloc(0x20)
    game = blk_alloc(0x10)
    chb = blk_alloc(0x1D00)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        tid_rel = layout.our_offsets(
            pdb, 'CMessageContainerAddItem')['m_targetId'][0]
        item_rel = layout.our_offsets(
            pdb, 'CMessageContainerAddItem')['m_item'][0]
        resref_rel = layout.nested_offset(
            pdb, 'CMessageContainerAddItem', ('m_item', 'cResRef'))
        slot_rel = layout.our_offsets(
            pdb, 'CMessageContainerAddItem')['m_slotNum'][0]
        comp_rel = layout.our_offsets(
            pdb, 'CMessageContainerAddItem')['m_bCompressContainer'][0]
        mid_rel = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        tid_rel = EXE_TID
        item_rel = EXE_ITEM
        resref_rel = EXE_RESREF
        slot_rel = EXE_SLOT
        comp_rel = EXE_COMP
        mid_rel = EXE_MID
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # message fields: m_targetId, m_item.cResRef (8 bytes -- the
    # emptiness gate reads these for real on both sides), m_slotNum,
    # m_bCompressContainer (0/1 only: exe tests ==1, ours tests !=0)
    m.uc.mem_write(this + tid_rel, pack('<I', inp['tid']))
    m.uc.mem_write(this + resref_rel, bytes(inp['resref']))
    m.uc.mem_write(this + slot_rel, pack('<H', inp['slot']))
    m.uc.mem_write(this + comp_rel, pack('<B', inp['comp']))

    # container vtable: GetObjectType at slot 1 (+0x4), stub pocket
    m.uc.mem_write(cont, pack('<I', STUB_PAGE + OFF_GV))
    m.uc.mem_write(STUB_PAGE + OFF_GV + 0x4, pack('<I', STUB_PAGE + OFF_GS))

    # the new message's vtable: exe fetches GetMsgSubType through
    # [edx+4] (planted pocket); ours never dispatches on cmsg but the
    # bytes are planted on both sides so final_state compares equal
    m.uc.mem_write(cmsg, pack('<I', STUB_PAGE + OFF_CV))
    m.uc.mem_write(STUB_PAGE + OFF_CV + 0x4, pack('<I', STUB_PAGE + OFF_MS))

    # chitin -> game chain; both sides end at the same computed-never-
    # dereferenced receiver game+0x372C (c4facf0 doctrine)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # GetDeny: scripted status codes (0 SUCCESS, 4 SHARED, 5 DENIED,
    # 6 NO_MEMORY -- baked constants in both images); the container
    # pointer is delivered to the &ppObj slot (stack index 2) on the
    # SUCCESS code only
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': list(inp['dq']),
                'rets_writes': [[(2, [cont])] if c == 0 else []
                                for c in inp['dq']]})

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny',
                'kind': 'code', 'addr': addrs['rd_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # planted container vtable: GetObjectType (slot 1) -- ret is the
    # per-set type (0x11 = TYPE_CONTAINER, baked in both images)
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GS, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': inp['objType']}})

    # operator new: cdecl, caller pops. Scripted per set -- the CItem
    # new (0xEE) fires only when the resref is nonempty, the
    # CMessageContainerItems new (0x12) only when not compressing
    news = []
    if any(inp['resref']):
        news.append(citem)
    if not inp['comp']:
        news.append(cmsg)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'arg_masks': [None, None],
                'rets': news,
                'default': {'ret': 0}})

    # CItem copy ctor: receiver is the new'd block (eax from operator
    # new), source arg is &m_item (this+0xC). Stubbed both sides --
    # the real body paints the side's own vtable pointer into citem
    m.add_stub({'name': 'CItem::CItem', 'kind': 'code',
                'addr': addrs['ic_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': citem}})

    # SetItem(slot, pItem): slot compared at SHORT width (movzx on
    # both sides); pItem rides new's return (citem block or NULL)
    m.add_stub({'name': 'CGameContainer::SetItem', 'kind': 'code',
                'addr': addrs['si_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFFFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameContainer::CompressContainer',
                'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': 0}})

    # CMessageContainerItems ctor: receiver is the new'd block, args
    # are (pContainer, GetId(), GetId()) -- the exe reads the id
    # inline at container+0x5C while ours calls real GetId (planted
    # m_id makes both land on the same value). The ctor RETURN is
    # pMessage on both sides.
    m.add_stub({'name': 'CMessageContainerItems::CMessageContainerItems',
                'kind': 'code', 'addr': addrs['mc_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': cmsg}})

    # AddMessage: exe 3-arg (pMsg, 0, subtype), ours 2-arg
    # (pMsg, FALSE) -- same name, per-side arity, inline_ok
    # (task-162 precedent); the exe-only subtype arg is masked 0
    if side == 'orig':
        m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                    'addr': addrs['am_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12,
                    'arg_masks': [None, None, None, 0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        # exe-only virtual GetMsgSubType (call [edx+4] on the fresh
        # message) -- pocket entry hooked by the planted vtable
        m.add_stub({'name': 'CMessageContainerItems::GetMsgSubType',
                    'kind': 'code', 'addr': STUB_PAGE + OFF_MS,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': inp['subtype']}})
    else:
        m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                    'addr': addrs['am_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8,
                    'arg_masks': [None, None, None],
                    'inline_ok': True,
                    'default': {'ret': 0}})
    return m


W = dict(tid=0x4001, objType=0x11, subtype=0x2A, slot=3, comp=1,
         resref=(0x49, 0x54, 0x45, 0x4D, 0x30, 0x30, 0x30, 0x31),
         dq=(0,))

SETS = {
    # full path: deny ok, container, nonempty resref -> new CItem,
    # SetItem, Compress, ReleaseDeny
    'ok': dict(W),
    # no-compress: second new (CMessageContainerItems), ctor with the
    # container's id twice, AddMessage; no Compress
    'no-compress': dict(W, comp=0),
    # empty resref: no CItem new; SetItem(NULL) then AddMessage
    'empty': dict(W, comp=0, resref=(0,) * 8),
    # empty resref with compress: SetItem(NULL) + Compress, no news
    'empty-compress': dict(W, resref=(0,) * 8),
    # deny SHARED-retries twice then succeeds; full delivery path
    'deny-retry2': dict(W, dq=(4, 4, 0)),
    # deny NO_MEMORY: bail with NO release of anything (nothing new'd)
    'deny-fail': dict(W, resref=(0,) * 8, dq=(6,)),
    # non-container type: ReleaseDeny only, no delivery (nothing new'd)
    'not-container': dict(W, objType=0x21, resref=(0,) * 8),
}
