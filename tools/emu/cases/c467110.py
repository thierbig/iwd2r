"""0x467110 CGameAIBase::Lock(CGameAIBase* pObject) -- SHORT.

Lock emits the force-action message for any target and, when the
target's GetObjectType is door (0x21) or container (0x11) and the
matching busy bit is clear, a SetTrigger + Unlock pair; the door arm
also RMWs CGameDoor::m_dwFlags |= 2 (0x5c4), while the container arm
passes m_dwFlags | 1 BY VALUE to Unlock and writes nothing back
(0x88e).  pObject == NULL returns ACTION_ERROR (0xfffe) at once
(0x46713a), neither-matched and busy-bit-set paths return it after
one SetForceActionPick; the unlock arms return ACTION_DONE (0xffff)
after three messages.

Fixture shape follows c408720 (ClearActions): the pObject block is a
compared 'ref' arg; the exe reads the type through call [vtable+4]
(slot planted to the GetObjectType stub on both sides) and id/flags
by direct deref.

Compared since task 260: the three operator new SIZES (0xE / 0x62 /
0x10, the same on both sides), every caller/target id and flag payload
the messages carry, and the trigger CONTENT -- the WORD id (UNLOCKED
0x57, ds:0x847e46), the int (0) and the 60-byte CAIObjectType
(m_typeAI = this+0x20 on both sides, planted with a pattern) travel
from the ctor temp into the local trigger and on into
CMessageSetTrigger +0xC (compared heap).  The old note said the
trigger content was not compared -- true: no set could see it.

Deliberate shapes:
- The exe INLINES all three message ctors (direct caller/target/
  member stores, 0x4671d7..0x4674e6 paths).  Ours calls them
  out-of-line (CMessage.cpp:17616/19331/22212); ours' real ctors run
  and write the same caller/target/member bytes into the preseeded
  message blocks (compared heap) -- only the message vtable stores
  differ by image and are zapped by 'vptr_norm'.
- CBaldurChitin::GetMessageHandler is inlined in the exe as
  mov edx,[0x8cf6dc]; lea ecx,[edx+0x4980] but is out-of-line in ours
  (CBaldurChitin.h:90) -> ours-only inline_ok stub returning the same
  handler value; the AddMessage receiver arg is masked to 0.
- CGameObject::GetId is an inline deref in the exe ([esi+0x5c]) but
  out-of-line in ours (CGameObject.h:83) -> ours-only inline_ok stub
  returning the planted obj id.
- CAITrigger ctor / operator= and the CAIObjectType copy ctor are
  MODELLED, not run (their real bodies pull the MFC fixed-alloc
  heap): no-op stubs for the program on BOTH sides, out of the
  compared call stream, their writes recorded through one model
  (exe fires 0x420D10/0x420DC0/0x466480/0x40B6E0 from its inline
  sequences, ours the ??0/??4/??0CAIObjectType set).  The exe moves
  the ctor temp into the local with plain moves + CString::operator=
  (0x467207-0x467255, 0x7FCD07), ours calls operator=; the dtors
  (0x7FCC1A) and the CString copies are inline_ok no-ops on both
  sides.  NOT tested here: the real bodies of those helpers (they
  have their own cases) and the trigger's two CString members (the
  model writes zeros for them on both sides).
- A failed `new`: both sides hand the NULL on to AddMessage (exe
  xor eax,eax arms 0x467194/0x4672F2/0x46734A/0x467485/0x4674D1,
  ours je arms) -- never copied into src/, only measured here.
- returns 'u16': the exe epilogue does mov ax,si (0x467527) leaving
  the upper EAX bits carrying the chitin global; ours returns a
  clean SHORT.
"""
import struct

CASE = {
    'name': 'CGameAIBase::Lock',
    'short': 'Lock: force-action msg + door/container unlock arms',
    'exe': 0x467110,
    'ours': ('map', '?Lock@CGameAIBase@@QAEFPAV1@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x600,
    'members': (),
    'extra': {
        'got_orig': 0x46B155,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'newobj_orig': 0x7FC95B,
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'mh_ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
        'getid_ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'trig3_orig': 0x420D10,
        'trig3_ours': ('map', '??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z'),
        'trig2_orig': 0x420DC0,
        'trig2_ours': ('map', '??0CAITrigger@@QAE@FH@Z'),
        'trigcp_ours': ('map', '??0CAITrigger@@QAE@ABV0@@Z'),
        'trigass_orig': 0x466480,
        'trigass_ours': ('map', '??4CAITrigger@@QAEAAV0@ABV0@@Z'),
        'trigdtor_orig': 0x7FCC1A,
        'trigdtor_ours': ('map', '??1CAITrigger@@QAE@XZ'),
        'aiocopy_orig': 0x40B6E0,
        'aiocopy_ours': ('map', '??0CAIObjectType@@QAE@ABV0@@Z'),
        'strcopy_orig': 0x7FCD07,
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'u16',
    'vptr_norm': True,
    'sets': [],
}


def _s(got, flg_off, flags, nmsg, newflags):
    # newflags is the expected CMessageUnlock +0xC payload (doc only;
    # the verdict compares orig vs ours mutually).
    return {'got': got, 'flg_off': flg_off, 'flags': flags,
            'nmsg': nmsg, 'newflags': newflags}


SETS = {
    # task 260: pObject == NULL (0x46713a)
    'null-object': dict(_s(0x21, 0x5C4, 0x0, 0, 0), null=1),
    'other-type': _s(0x31, 0x5C4, 0x0, 0, 0),
    'door-locked': _s(0x21, 0x5C4, 0x2, 1, 0x0),
    'door-unlock': _s(0x21, 0x5C4, 0x0, 3, 0x2),
    'door-unlock-f1': _s(0x21, 0x5C4, 0x1, 3, 0x3),
    'cont-unlock': _s(0x11, 0x88E, 0x0, 3, 0x1),
    'cont-locked': _s(0x11, 0x88E, 0x1, 1, 0x0),
    # task 260: other flag bits travel into the Unlock payload untouched
    'door-unlock-hi': _s(0x21, 0x5C4, 0x80000004, 3, 0x80000006),
    'cont-unlock-hi': _s(0x11, 0x88E, 0x100, 3, 0x101),
    # task 260: a failed `new` -- rets[k] is the k-th allocation: None =
    # operator new returns NULL (exe xor eax,eax arms 0x467194/0x4672F2/
    # 0x46734A/0x467485/0x4674D1, ours je arms), else the next block
    'new-null-first': dict(_s(0x21, 0x5C4, 0x0, 3, 0x2), rets=[None, 0, 1]),
    'new-null-settrigger': dict(_s(0x21, 0x5C4, 0x0, 3, 0x2), rets=[0, None, 1]),
    'new-null-unlock': dict(_s(0x21, 0x5C4, 0x0, 3, 0x2), rets=[0, 1, None]),
    'new-null-cont': dict(_s(0x11, 0x88E, 0x0, 3, 0x1), rets=[None, None, None]),
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    CH = 0x00200000            # planted g_pBaldurChitin value (never derefed)
    MH = CH + 0x4980           # exe computes the handler as chitin+0x4980 inline
    OBJID = 0x0000BEEF         # planted pObject m_id
    THISID = 0x0000C0DE        # planted this m_id

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    obj = blk_alloc(0x900)
    vt = blk_alloc(0x40)

    args = [('obj', obj, 0x900, 'ref')]
    if inp.get('null'):
        args = [('obj', blk_alloc(4), 4, 'val')]    # a zeroed block: NULL

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                args)

    import layout
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        id_off = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        assert id_off == 0x5C, hex(id_off)
        gd = layout.our_offsets(pdb, 'CGameDoor')['m_dwFlags'][0]
        assert gd == 0x5C4, hex(gd)
        gc = layout.our_offsets(pdb, 'CGameContainer')['m_dwFlags'][0]
        assert gc == 0x88E, hex(gc)
        type_off, type_sz = layout.our_offsets(pdb, 'CGameAIBase')['m_typeAI']
        assert (type_off, type_sz) == (0x20, 0x3C), (type_off, type_sz)
    else:
        type_off, type_sz = 0x20, 0x3C     # lea eax,[ebp+0x20] 0x4671f7/0x46738a
    m.uc.mem_write(this + type_off,
                   bytes((i * 7 + 3) & 0xFF for i in range(type_sz)))

    m.uc.mem_write(this + 0x5C, struct.pack('<I', THISID))
    m.uc.mem_write(obj, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x04, struct.pack('<I', addrs['got_' + side]))
    m.uc.mem_write(obj + 0x5C, struct.pack('<I', OBJID))
    m.uc.mem_write(obj + inp['flg_off'], struct.pack('<I', inp['flags']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', CH))

    nmsg = inp['nmsg']
    msgs = [m.preseed_heap(0x70, b'\x00' * 0x6F, 0) for _ in range(nmsg)]

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # -- compared stubs -------------------------------------------------
    if nmsg:
        # task 260: the allocation SIZE compares (0xE / 0x62 / 0x10 on
        # both sides -- the old note said ours pushes padded sizes; it
        # does not any more)
        order = inp.get('rets', list(range(nmsg)))
        assert len(order) == nmsg, order
        stub('??2', addrs['newobj_' + side], 'cdecl', 1, 0,
             rets=[msgs[k] if k is not None else 0 for k in order])
    stub('AddMessage', addrs['addmsg_' + side], 'thiscall', 2, 8,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    stub('GetObjectType', addrs['got_' + side], 'thiscall', 0, 0,
         arg_masks=[None], default={'ret': inp['got']})

    # -- CAITrigger content model (task 260) ---------------------------
    # The real ctor / assignment bodies pull the MFC fixed-alloc heap, so
    # they are no-ops for the program on BOTH sides and stay out of the
    # compared call stream (rec None), but their writes are RECORDED, so
    # the trigger ID (WORD +0), the int (+2) and the CAIObjectType copy
    # (+6, m_typeAI = this+0x20 on both sides, planted with a pattern)
    # travel from the ctor temp into the local `trigger` and on into
    # CMessageSetTrigger +0xC, which is compared heap.  The exe moves its
    # ctor temp into the local with plain moves (0x467207-0x467255), ours
    # calls operator= (stubbed here with the same copy).
    TRIG = 86                    # sizeof(CAITrigger): exe 0x52, ours PDB 86

    def _put(mach, addr, data):
        mach.uc.mem_write(addr, data)
        mach._rec_write_bytes(addr, data)

    def _ctor2(mach, raw):       # CAITrigger(SHORT id, int n)
        dst, tid, n = raw[0], raw[1], raw[2]
        _put(mach, dst, struct.pack('<HI', tid & 0xFFFF, n & 0xFFFFFFFF)
             + b'\0' * (TRIG - 6))
        return dst, None

    def _ctor3(mach, raw):       # CAITrigger(SHORT id, const CAIObjectType&, int n)
        dst, tid, src, n = raw[0], raw[1], raw[2], raw[3]
        _put(mach, dst, struct.pack('<HI', tid & 0xFFFF, n & 0xFFFFFFFF)
             + bytes(mach.uc.mem_read(src, type_sz))
             + b'\0' * (TRIG - 6 - type_sz))
        return dst, None

    def _aio_copy(mach, raw):    # CAIObjectType copy ctor: the 60 bytes
        dst, src = raw[0], raw[1]
        _put(mach, dst, bytes(mach.uc.mem_read(src, type_sz)))
        return dst, None

    def _copy(mach, raw):        # operator= / copy ctor: all 86 bytes
        dst, src = raw[0], raw[1]
        _put(mach, dst, bytes(mach.uc.mem_read(src, TRIG)))
        return dst, None

    # -- helper traffic, dropped from the compared calls (inline_ok) ----
    if side == 'ours':
        stub('GetMessageHandler', addrs['mh_ours'], 'thiscall', 0, 0,
             inline_ok=True, default={'ret': MH})
        stub('CGameObject::GetId', addrs['getid_ours'], 'thiscall', 0, 0,
             inline_ok=True, default={'ret': OBJID})
        stub('@__security_check_cookie@4', addrs['secchk_ours'],
             'cdecl', 0, 0, inline_ok=True, keep_eax=True)
        stub('??0CAITrigger(F,ABVCAIObjectType,H)', addrs['trig3_ours'],
             'thiscall', 3, 12, action=_ctor3)
        stub('??0CAITrigger(F,H)', addrs['trig2_ours'],
             'thiscall', 2, 8, action=_ctor2)
        stub('??0CAITrigger(ABV0)', addrs['trigcp_ours'],
             'thiscall', 1, 4, action=_copy)
        stub('??4CAITrigger', addrs['trigass_ours'],
             'thiscall', 1, 4, action=_copy)
        stub('??1CAITrigger', addrs['trigdtor_ours'],
             'thiscall', 0, 0, inline_ok=True, ret='ecx')
        stub('??0CAIObjectType(ABV0)', addrs['aiocopy_ours'],
             'thiscall', 1, 4, action=_aio_copy)
    else:
        stub('CAITrigger3', 0x420D10, 'thiscall', 3, 12, action=_ctor3)
        stub('CAITrigger2', 0x420DC0, 'thiscall', 2, 8, action=_ctor2)
        stub('CAITriggerAssign', 0x466480, 'thiscall', 1, 4, action=_copy)
        stub('TriggerDtor', 0x7FCC1A, 'thiscall', 0, 0,
             inline_ok=True, ret='ecx')
        stub('CStringCopy', 0x7FCD07, 'thiscall', 1, 4,
             inline_ok=True, ret='ecx')
        stub('CAIObjectCopy', 0x40B6E0, 'thiscall', 1, 4, action=_aio_copy)

    return m
