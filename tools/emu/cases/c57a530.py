"""0x57A530 CProjectile850DDC::OnArrival(this) -- the cone's landing
handler (evidence docs/evidence/57A530.md is read-only; this case
upgrades).

Exe 0x57A530 (thiscall, plain ret): if m_callBackProjectile (+0x7A) !=
INVALID (dword ds:0x851878 == -1): GetDeny loop on the GameObjectArray
(g_pBaldurChitin 0x8CF6DC -> +0x1C54 -> +0x372C; 0x599C70, 4 stack args
id / thread byte ds:0x851873 == 0 / CGameObject** out local / INFINITE),
retry while rc == SHARED (byte ds:0x851870 == 4) or DENIED
(ds:0x851871 == 5); rc != SUCCESS (ds:0x85186C == 0) -> early return at
0x57A661 (skips PlaySound AND DeliverEffects); SUCCESS -> VIRTUAL
CallBack *0x7C(%eax) on the out-param object, then ReleaseDeny
(0x59A010).  Then PlaySoundA 0x52A4E0 (CResRef m_arrivalSoundRef +0x15E
BY VALUE = 8 stack bytes, m_loopArrivalSound +0x166, TRUE).  Then the
same deny loop for field_182 (+0x182); rc != SUCCESS only skips to the
DeliverEffects dispatch *0x78(%edx) at 0x57A65A (RemoveSelf 0x5551B0 on
the object is what gets skipped).  Ours (src/CProjectileSingleTarget.cpp
:1022) is the same body.

Fixture seams: GetDeny stubs use rets/rets_writes -- per-call deny
codes through 'rets', the fake object planted through the out-param
arg (rets_writes (slot,[dw]), the c5xxxx GetShare shape) -- so the
SHARED/DENIED retry loop is driven by the sequence itself.  obj1's
CallBack and obj2's RemoveSelf are virtual in ours, so both fake
objects get vptr blocks with the stub slot located by value-matching
the built ??_7CProjectile@@6B@ image (exe side: CallBack comes through
*0x7C of the planted table; RemoveSelf 0x5551B0 is a DIRECT exe call).
DeliverEffects dispatches through this->vfptr: exe slot 0x78 from the
disasm, ours slot found in ??_7CProjectile850DDC@@6B@ the same way.
Set D's GetDeny ret 7 != SUCCESS flips the early return (no
PlaySound/DeliverEffects); set E flips only the section-2 skip; set F
exercises the retry loop (SHARED then DENIED then SUCCESS).  All
proven with --verbose hit counts.
"""

import struct

EXE_OFF = {'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54,
           'goa_in_game': 0x372C, 'vt_cb_exe': 0x7C, 'vt_de_exe': 0x78}

CASE = {
    'name': 'CProjectile850DDC::OnArrival',
    'short': 'Projectile850DDC::onarrival',
    'exe': 0x57A530,
    'ours': ('map', '?OnArrival@CProjectile850DDC@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile850DDC',
    'this_size': 0x360,
    'members': ('m_callBackProjectile', 'm_arrivalSoundRef',
                'm_loopArrivalSound', 'field_182'),
    'field_mapped': True,
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ps_orig': 0x52A4E0,
        'ps_ours': ('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
        'rs_orig': 0x5551B0,
        'rs_ours': ('map', '?RemoveSelf@CProjectile@@UAEXXZ'),
        'cb_ours': ('map', '?CallBack@CProjectile@@UAEXXZ'),
        'de_ours': ('map', '?DeliverEffects@CProjectile850DDC@@UAEXXZ'),
        'vt_ours': ('map', '??_7CProjectile850DDC@@6B@'),
        'vtp_ours': ('map', '??_7CProjectile@@6B@'),
    },
    'returns': 'void',
}


def _match_slots(pe, vt_addr, targets):
    """slot offset for each target function in the vtable image at
    vt_addr, resolving the incremental-link E9 thunks first."""
    fo = pe.foff(vt_addr - pe.image_base)
    slots = {}
    for i in range(0x100 // 4):
        v = struct.unpack_from('<I', pe.data, fo + 4 * i)[0]
        if v in targets:
            t = v
        else:
            try:
                fo2 = pe.foff(v - pe.image_base)
            except ValueError:
                continue
            if pe.data[fo2] == 0xE9:
                rel = struct.unpack_from('<i', pe.data, fo2 + 1)[0]
                t = v + 5 + rel
            else:
                continue
        if t in targets and targets[t] not in slots:
            slots[targets[t]] = 4 * i
    return slots


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vtbl = blk_alloc(0x100)
    chb = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    obj1 = blk_alloc(0x40)
    obj2 = blk_alloc(0x40)
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # this->vfptr: the only this-virtual the body dispatches is
    # DeliverEffects.  exe: call *0x78(%edx) at 0x57A65A; ours: the slot
    # holding ?DeliverEffects@CProjectile850DDC in the built vtable image.
    de_stub = STUB_PAGE + 0x300
    if side == 'ours':
        slots = _match_slots(pe, addrs['vt_ours'],
                             {addrs['de_ours']: de_stub})
        if de_stub not in slots:
            raise ValueError('DeliverEffects slot not found in '
                             '??_7CProjectile850DDC@@6B@')
    else:
        slots = {de_stub: EXE_OFF['vt_de_exe']}
    for off in range(0, 0x100, 4):
        if off not in set(slots.values()):
            m.uc.mem_write(vtbl + off, p('<I', 0xDEADBEEF))
    for st, off in slots.items():
        m.uc.mem_write(vtbl + off, p('<I', st))
    m.uc.mem_write(this, p('<I', vtbl))

    # obj1 (CallBack, virtual both sides) and obj2 (RemoveSelf: direct
    # exe call 0x5551B0, but ours dispatches it through the vtable --
    # give obj2 the same treatment so the stub catches it either way).
    cb_stub = STUB_PAGE + 0x100
    rs_stub = STUB_PAGE + 0x200
    obj_stub = {obj1: {cb_stub: EXE_OFF['vt_cb_exe']},
                obj2: {rs_stub: None}}
    if side == 'ours':
        obj_stub[obj1] = _match_slots(
            pe, addrs['vtp_ours'],
            {addrs['cb_ours']: cb_stub, addrs['rs_ours']: rs_stub})
        obj_stub[obj2] = obj_stub[obj1]
        for st in (cb_stub, rs_stub):
            if st not in obj_stub[obj1]:
                raise ValueError('CallBack/RemoveSelf slot not found in '
                                 '??_7CProjectile@@6B@')
    for ob, sl in obj_stub.items():
        # block must cover the highest planted slot (0x7C): a 0x40 block let
        # the plant land out-of-bounds in the next bump block, whose filler
        # then clobbered it -> call [eax+0x7C] fetched 0xDEADBEEF
        ovt = blk_alloc(0x100)
        for off in range(0, 0x100, 4):
            m.uc.mem_write(ovt + off, p('<I', 0xDEADBEEF))
        for st, off in sl.items():
            if off is not None:
                m.uc.mem_write(ovt + off, p('<I', st))
        m.uc.mem_write(ob, p('<I', ovt))

    # seed the fields the body reads (ids, sound ref, loop flag)
    o = ctx['off'][side]
    m.set_this(o['m_callBackProjectile'], p('<I', inp['cb_id']))
    m.set_this(o['m_arrivalSoundRef'],
               p('<2I', *struct.unpack('<2I', inp['snd'].ljust(8, b'\0'))))
    m.set_this(o['m_loopArrivalSound'], p('<i', inp['loop']))
    m.set_this(o['field_182'], p('<I', inp['rm_id']))

    # the exe walks the globals inline; ours goes through the getters.
    if side == 'orig':
        m.uc.mem_write(EXE_OFF['gchitin'], p('<I', chb))
        m.uc.mem_write(chb + EXE_OFF['game_in_chitin'], p('<I', game))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chb))
    goa = game + EXE_OFF['goa_in_game']

    # GetDeny(id, THREAD_ASYNCH, &out, INFINITE) -> deny code in EAX;
    # rets drives the code per call (exhausts to SUCCESS == 0),
    # rets_writes plants the fake object through the out-param (arg 2).
    # The write plan is PER CALL (not per section): the retry loop
    # consumes a call per retry, so each set lists one obj-index entry
    # (1 -> obj1, 2 -> obj2) per expected call, e.g. set F's
    # SHARED,DENIED,SUCCESS loop plants obj1 three times, then obj2.
    gd_writes = [[(2, [obj1 if ix == 1 else obj2])]
                 for ix in inp['gd_writes']]
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0, 0, None],
                'rets': inp['gd_rets'],
                'rets_writes': gd_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::PlaySoundA', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::CallBack', 'kind': 'code',
                'addr': cb_stub, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::RemoveSelf', 'kind': 'code',
                'addr': addrs['rs_orig'] if side == 'orig' else rs_stub,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile850DDC::DeliverEffects', 'kind': 'code',
                'addr': de_stub, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': goa}})
    return m


def _s(**kw):
    base = dict(cb_id=0x1234, rm_id=0x5678, loop=1, snd=b'ASOUNDA',
                gd_rets=[0, 0], gd_writes=[1, 2])
    base.update(kw)
    return base


SETS = {
    'A-both-success': _s(),
    'B-no-callback': _s(cb_id=0xFFFFFFFF, gd_rets=[0], gd_writes=[2]),
    'C-no-remove': _s(rm_id=0xFFFFFFFF, gd_rets=[0], gd_writes=[1]),
    'D-deny-fail-early': _s(gd_rets=[7], gd_writes=[1]),
    'E-second-deny-fail': _s(gd_rets=[0, 7], gd_writes=[1, 2]),
    'F-retry-shared-denied': _s(gd_rets=[4, 5, 0],
                                gd_writes=[1, 1, 1, 2], loop=7),
}
