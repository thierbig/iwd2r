"""0x467110 CGameAIBase::Lock(CGameAIBase* pObject) -- SHORT.

Lock emits the force-action message for any target and, when the
target's GetObjectType is door (0x21) or container (0x11) and the
matching busy bit is clear, a SetTrigger + Unlock pair; the door arm
also RMWs CGameDoor::m_dwFlags |= 2 (0x5c4), while the container arm
passes m_dwFlags | 1 BY VALUE to Unlock and writes nothing back
(0x88e).  Neither-matched and busy-bit-set paths return ACTION_ERROR
(0xfffe) after one SetForceActionPick; the unlock arms return
ACTION_DONE (0xffff) after three messages.

Fixture shape follows c408720 (ClearActions): the pObject block is a
compared 'ref' arg; the exe reads the type through call [vtable+4]
(slot planted to the GetObjectType stub on both sides) and id/flags
by direct deref.

Deliberate shapes, NOT compared:
- The exe INLINES all three message ctors (direct caller/target/
  member stores, 0x4671d7..0x4674e6 paths).  Ours calls them
  out-of-line (CMessage.cpp:17616/19331/22212); ours' real ctors run
  and write the same caller/target/member bytes into the preseeded
  message blocks (compared heap) -- only the message vtable stores
  differ by image and are zapped by 'vptr_norm'.
- operator new sizes differ (exe pushes 0xE/0x62/0x10, ours pushes
  padded class sizes) -> the ??2 stub masks arg0; the returned block
  addresses (rets) are compared.
- CBaldurChitin::GetMessageHandler is inlined in the exe as
  mov edx,[0x8cf6dc]; lea ecx,[edx+0x4980] but is out-of-line in ours
  (CBaldurChitin.h:90) -> ours-only inline_ok stub returning the same
  handler value; the AddMessage receiver arg is masked to 0.
- CGameObject::GetId is an inline deref in the exe ([esi+0x5c]) but
  out-of-line in ours (CGameObject.h:83) -> ours-only inline_ok stub
  returning the planted obj id.
- All CAITrigger/CAIObjectType/CString helper traffic is inline_ok
  no-op stubs on both sides (exe fires 0x420D10/0x420DC0/0x466480/
  0x7FCC1A/0x7FCD07/0x40B6E0 from its inline sequences; ours fires
  the out-of-line CAITrigger ctor/operator=/dtor set).  Trigger
  content is therefore not compared: both sides leave the message
  trigger subobject at the planted zeros.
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
    'members': [],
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
    'other-type': _s(0x31, 0x5C4, 0x0, 0, 0),
    'door-locked': _s(0x21, 0x5C4, 0x2, 1, 0x0),
    'door-unlock': _s(0x21, 0x5C4, 0x0, 3, 0x2),
    'door-unlock-f1': _s(0x21, 0x5C4, 0x1, 3, 0x3),
    'cont-unlock': _s(0x11, 0x88E, 0x0, 3, 0x1),
    'cont-locked': _s(0x11, 0x88E, 0x1, 1, 0x0),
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

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('obj', obj, 0x900, 'ref')])

    import layout
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        id_off = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        assert id_off == 0x5C, hex(id_off)
        gd = layout.our_offsets(pdb, 'CGameDoor')['m_dwFlags'][0]
        assert gd == 0x5C4, hex(gd)
        gc = layout.our_offsets(pdb, 'CGameContainer')['m_dwFlags'][0]
        assert gc == 0x88E, hex(gc)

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
        stub('??2', addrs['newobj_' + side], 'cdecl', 1, 0,
             arg_masks=[0], rets=msgs)
    stub('AddMessage', addrs['addmsg_' + side], 'thiscall', 2, 8,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    stub('GetObjectType', addrs['got_' + side], 'thiscall', 0, 0,
         arg_masks=[None], default={'ret': inp['got']})

    # -- helper traffic, dropped from the compared calls (inline_ok) ----
    if side == 'ours':
        stub('GetMessageHandler', addrs['mh_ours'], 'thiscall', 0, 0,
             inline_ok=True, default={'ret': MH})
        stub('CGameObject::GetId', addrs['getid_ours'], 'thiscall', 0, 0,
             inline_ok=True, default={'ret': OBJID})
        stub('@__security_check_cookie@4', addrs['secchk_ours'],
             'cdecl', 0, 0, inline_ok=True, keep_eax=True)
        stub('??0CAITrigger(F,ABVCAIObjectType,H)', addrs['trig3_ours'],
             'thiscall', 3, 12, inline_ok=True, ret='ecx')
        stub('??0CAITrigger(F,H)', addrs['trig2_ours'],
             'thiscall', 2, 8, inline_ok=True, ret='ecx')
        stub('??0CAITrigger(ABV0)', addrs['trigcp_ours'],
             'thiscall', 1, 4, inline_ok=True, ret='ecx')
        stub('??4CAITrigger', addrs['trigass_ours'],
             'thiscall', 1, 4, inline_ok=True, ret='ecx')
        stub('??1CAITrigger', addrs['trigdtor_ours'],
             'thiscall', 0, 0, inline_ok=True, ret='ecx')
        stub('??0CAIObjectType(ABV0)', addrs['aiocopy_ours'],
             'thiscall', 1, 4, inline_ok=True, ret='ecx')
    else:
        stub('CAITrigger3', 0x420D10, 'thiscall', 3, 12,
             inline_ok=True, ret='ecx')
        stub('CAITrigger2', 0x420DC0, 'thiscall', 2, 8,
             inline_ok=True, ret='ecx')
        stub('CAITriggerAssign', 0x466480, 'thiscall', 1, 4,
             inline_ok=True, ret='ecx')
        stub('TriggerDtor', 0x7FCC1A, 'thiscall', 0, 0,
             inline_ok=True, ret='ecx')
        stub('CStringCopy', 0x7FCD07, 'thiscall', 1, 4,
             inline_ok=True, ret='ecx')
        stub('CAIObjectCopy', 0x40B6E0, 'thiscall', 1, 4,
             inline_ok=True, ret='ecx')

    return m
