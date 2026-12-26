# Emulator case: SpawnCorcatCreature (exe 0x5819B0) -- the static helper
# that spawns the fixed "corcat" CRE creature (called 5x from 0x5818F0,
# see c5818f0.py).
#
# Shape (docs/evidence/5819B0.md): stdcall free function `ret 0xC`
# (pArea, const CPoint& pt, SHORT nDirection).  Body:
#   one-time static CString s_corcat("corcat")  (exe guard byte 0x8E4EB0
#     test al,1 / jne; ours is the VC2015 TLS guard: __tls_index ->
#     fs:[0x2c] -> $TSS0 vs _Init_thread_epoch at TLS +0x124, `jg` skip)
#   CCreatureFile f; f.SetResRef(CResRef(s_corcat), TRUE, TRUE) inlined:
#     CResRef temp(s_corcat); if (f.m_resRef != temp) { if (!f.m_pData) skip
#     CancelRequest; if (temp != "") { res = g_pChitin->dimm(+0x542).
#     GetResObject(&temp, 0x3F1, TRUE); if (res) { res->Request();
#     f.m_resRef = temp(request-copy op=) } else f.m_resRef = ""
#     (PBD op=) } else f.m_resRef = "" } -- note the exe reads the ==
#     direction (0x40F940/0x78ABB0 with je) and ours the != direction
#     (??9CResRef with je): same branches, complementary operator.
#   sprite = new CGameSprite(f.GetData(), f.GetDataSize(), 0,0,-1,0,0,
#     0x7fffffff, CPoint(-1,-1) inlined, 0)   (0x9D16 bytes, both sides)
#   sprite->SetResRef(CResRef(f.GetResRef().GetResRefStr()))  -- exe goes
#     through the shared-instance GetResRef (0x4699E0) + 0-arg GetResRefStr
#     and builds the CResRef in a reserved stack slot; ours returns the
#     CString through an sret temp + dtor and builds CResRef via the same
#     ctor stub address (3 call sites) -- plumbing inline_ok'd on both
#     sides, the two compared SetResRef calls carry the shape.
#   f.ReleaseData();                            (exe has a dead BOOL arg)
#   sprite->SetResRef(CResRef(s_corcat));
#   id = sprite->m_id (+0x5C);
#   if (g_pBaldurChitin->(+0x1C54)->m_cObjectArray(+0x372C, embedded).
#       GetDeny(id, THREAD_ASYNCH, &object, -1) == SUCCESS(0)) {
#     assert(object->m_animation.m_animation (+0x50F0) != NULL);
#     listType = object->m_animation.m_animation->GetListType() (vtable +0x3C);
#     ptScaled = CPoint(pt.x * GRID_SQUARE_SIZEX(16), pt.y * (12));
#     object->AddToArea(pArea, &ptScaled, 0, listType)          (vtable +8);
#     object->SetFacing(nDirection);
#     ReleaseDeny(id, THREAD_ASYNCH, -1); }
#   ~CCreatureFile();
#
# Fixture policy:
#   - static init skipped on BOTH sides: exe guard byte 0x8E4EB0 = 1;
#     ours fall-through (leave $TSS0 .bss 0 == zeroed thread epoch; the
#     `jg` must NOT be taken or ours runs the CRT header/lock path);
#     TSS0 = 1 plus a planted TLS chain (fs:[0x2c] -> tlsarr[16] all ->
#     tlsblk, epoch at tlsblk+0x124 = 0) so `jg` takes the skip -- without
#     the chain ours faults reading fs:[0x2c] = 0 in the emulator.  The
#     literal content is pinned on the image lane instead (exe 0x8AF620 vs
#     ours ??_C@_06IJKIDNNB@corcat@, 8 bytes).
#   - every callee is stubbed; the compared set proves the call grammar:
#     CCreatureFile ctor/dtor/GetData/GetDataSize, GetResObject (args
#     &temp/0x3F1/TRUE on this g_pChitin+0x542; per-set null flip drives
#     the plain-assign branch), CRes::Request, operator new (raw 0x9D16
#     size), CGameSprite ctor (the eleven raw ctor args compared verbatim),
#     both SetResRef calls, GetDeny (writes &object = the sprite sentinel;
#     ret 0 == SUCCESS byte 0 on both images), ReleaseDeny, SetFacing,
#     and the two vtable calls GetListType (ret 3) / AddToArea (whose
#     arg1 is arg_cstr-deref'd: the 8 bytes of the stack CPoint temp prove
#     x*16 / y*12 including 32-bit wrap).  The resref operator= family is
#     the sret thiscall (2 stack args, hidden return pointer pushed last)
#     on both sides; its src pointer is a per-image literal address, so
#     those records are inline_ok'd.  CCreatureFile::ReleaseData: exe has
#     one dead BOOL arg, ours is void() -- ABI port deviation, inline_ok.
#   - ours' GetDeny/ReleaseDeny build the THREAD_ASYNCH arg with `mov cl,
#     [byte]` leaving the upper ECX dirty (exe does xor edx,edx/mov dl):
#     masked 0xFF -- register hygiene, the callee reads only the byte.
#   - ours' GetListType junk: ours stores listType with a byte store into a
#     dword that held the opnew pointer (exe into fresh stack), so
#     AddToArea's listType arg is masked 0xFF as well.
#   - fixture offsets +0x5C (m_id), +0x50F0 (m_animation.m_animation),
#     +0x542 (dimm), +0x1C54 (baldur->CInfGame) and the
#     vtable slots +8 / +0x3C are exe-derived claims: if ours read a
#     different offset the fixture preseeds would miss and the run would
#     assert/diff loudly, which is the parity proof.  +0x372C
#     (CInfGame::m_cObjectArray, embedded) is exe-pinned too: GetDeny site
#     0x581BA6 / ReleaseDeny 0x581C53 do lea ecx,[eax+0x372c], ours'
#     accessor returns &m_cObjectArray (CInfGame.h:491, static_assert
#     0x372C) -- the stubs ret holder+0x372C on both views.
#   - SUCCESS (exe 0x85186C / ours 0xC58AF4) and THREAD_ASYNCH
#     (0x851873 / 0xC58AFB) checked statically to be 0 on both images.
#   - the opnew-null path differs by documented port deviation (exe calls
#     through NULL, ours releases and exits); opnew never returns null
#     here so the path is unreached on both sides.
#   - ours' __security_check_cookie runs real (self-consistent, image
#     cookie).

import struct

CASE = {
    'name': 'SpawnCorcatCreature',
    'short': 'SpawnCorcatCreature',
    'exe': 0x5819B0,
    'ours': ('map', '?SpawnCorcatCreature@@YGXPAVCGameArea@@ABVCPoint@@F@Z'),
    'convention': 'stdcall',
    'this_class': None,          # free function: no class layout
    'this_size': 4,              # dummy this (never touched)
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [
        {'name': 's_corcat_literal',
         'orig': 0x8AF620,
         'ours': ('map', '??_C@_06IJKIDNNB@corcat@'),
         'size': 8},
    ],
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'guard_orig': 0x8E4EB0,
        'guard_ours': ('map',
                       '?$TSS0@?1??SpawnCorcatCreature@@YGXPAVCGameArea@@'
                       'ABVCPoint@@F@Z@4HA'),
        'ccfile_ctor_orig': 0x712370,
        'ccfile_ctor_ours': ('map', '??0CCreatureFile@@QAE@XZ'),
        'ccfile_dtor_orig': 0x4821C0,
        'ccfile_dtor_ours': ('map', '??1CCreatureFile@@QAE@XZ'),
        'ccfile_getdata_orig': 0x7123B0,
        'ccfile_getdata_ours': ('map', '?GetData@CCreatureFile@@QAEPAEXZ'),
        'ccfile_getdatasize_orig': 0x7123C0,
        'ccfile_getdatasize_ours': ('map',
                                    '?GetDataSize@CCreatureFile@@QAEIXZ'),
        'ccfile_releasedata_orig': 0x5C7B00,
        'ccfile_releasedata_ours': ('map',
                                    '?ReleaseData@CCreatureFile@@QAEXXZ'),
        'crstr_a_orig': 0x78A970,          # CResRef::CResRef(const CString&)
        'crstr_b_orig': 0x7FC98F,          # exe's stack-temp variant
        'crstr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'resref_cmp_resref_orig': 0x40F940,     # exe operator== direction
        'resref_cmp_resref_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        'resref_cmpe_a_orig': 0x78ABB0,         # exe == empty (CResRef)
        'resref_cmpe_b_orig': 0x78AB40,         # exe != empty (char*)
        'resref_cmpe_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'resref_assign_abv_orig': 0x78AC30,     # op= (const CResRef&) sret
        'resref_assign_abv_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'resref_assign_pbd_orig': 0x78AD40,     # op= (const char*) sret
        'resref_assign_pbd_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
        'getresobject_orig': 0x786DF0,
        'getresobject_ours': ('map',
                              '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'res_request_orig': 0x77E610,
        'res_request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'res_cancel_orig': 0x77E370,
        'res_cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'sprite_ctor_orig': 0x6EF990,
        'sprite_ctor_ours': ('map',
                             '??0CGameSprite@@QAE@PAEHHGIGGIVCPoint@@G@Z'),
        'sprite_setresref_orig': 0x42FDC0,
        'sprite_setresref_ours': ('map',
                                  '?SetResRef@CGameSprite@@QAEXABVCResRef@@@Z'),
        'getresrefstr_orig': 0x78AA30,
        'getresrefstr_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
        'getresref_shared_orig': 0x4699E0,   # exe-only shared instance
        'cstring_dtor_ours': ('map', '??1CString@@QAE@XZ'),   # ours-only
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map',
                         '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_orig': 0x59A010,
        'releasedeny_ours': ('map',
                             '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'setfacing_orig': 0x706F80,
        'setfacing_ours': ('map', '?SetFacing@CGameSprite@@QAEXF@Z'),
        'baldur_getobjgame_ours': ('map',
                                   '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'infgame_getobjarray_ours': ('map',
                                     '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, TIB_LO, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    this = blk_alloc(4)
    area = blk_alloc(0x40)                 # pArea sentinel, never deref'd
    pt = blk_alloc(8)                      # const CPoint&
    sprite = blk_alloc(0x40)               # new CGameSprite result sentinel
    sprite_vt = blk_alloc(0x40)
    anim = blk_alloc(0x40)                 # m_animation.m_animation
    anim_vt = blk_alloc(0x40)
    chitin = blk_alloc(0x1040)             # spans +0x542 dimm
    dimm = blk_alloc(0x100)
    baldur = blk_alloc(0x2000)             # spans +0x1C54
    holder = blk_alloc(0x4000)             # spans +0x372C
    objarray = blk_alloc(0x100)
    resobj = blk_alloc(0x40)               # GetResObject result
    data = blk_alloc(0x40)                 # CCreatureFile::GetData result
    tlsarr = blk_alloc(0x40)               # ThreadLocalStoragePointer
    tlsblk = blk_alloc(0x200)              # one TLS module block

    m = Machine(side, pe, addrs[side], 'stdcall', this, 4,
                [('pArea', area, 4, 'val'),
                 ('pt', pt, 4, 'ref'),          # const CPoint* -- exe derefs
                 ('ndir', blk_alloc(4), 4, 'val')])
    m.set_arg('pArea', 0, p('<I', area))
    m.set_arg('ndir', 0, p('<I', inp['dir'] & 0xFFFF))
    m.uc.mem_write(pt, p('<II', inp['x'], inp['y']))

    # exe-derived fixture graph (see header): vtables, m_id, m_animation,
    # chitin->dimm, baldur->CInfGame (+0x372C embedded object array).
    m.uc.mem_write(sprite, p('<IIII', sprite_vt, 0, 0, 0))
    m.uc.mem_write(sprite + 0x5C, p('<I', 0x5A5A))       # m_id
    m.uc.mem_write(sprite + 0x50F0, p('<I', anim))       # m_animation.m_anim
    m.uc.mem_write(sprite_vt + 8, p('<I', sprite_vt + 0x20))
    m.uc.mem_write(anim, p('<I', anim_vt))
    m.uc.mem_write(anim_vt + 0x3C, p('<I', anim_vt + 0x20))
    m.uc.mem_write(chitin + 0x542, p('<I', dimm))
    m.uc.mem_write(baldur + 0x1C54, p('<I', holder))
    # +0x372C is the EMBEDDED CGameObjectArray member itself (exe GetDeny
    # site 0x581BA6: lea ecx,[eax+0x372c]; ours CInfGame.h:491
    # /* 372C */ m_cObjectArray) -- nothing derefs a pointer here, so no
    # preseed; objarray below is kept only for block-address stability.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], p('<I', baldur))

    # one-time static init: skip on both sides (see header)
    if side == 'orig':
        m.uc.mem_write(addrs['guard_orig'], b'\x01')
    else:
        # ours prologue: mov ecx,[__tls_index]; mov eax,fs:[0x2c];
        # mov ecx,[eax+ecx*4]; mov eax,[$TSS0]; cmp eax,[ecx+0x124];
        # jg -> __Init_thread_header path.  Skip = fall through, i.e.
        # $TSS0 <= thread epoch.  Both are 0 already ($TSS0 is .bss,
        # tlsblk is zeroed), so leave $TSS0 alone -- writing 1 here would
        # TAKE the jg and run the un-stubbable CRT header/lock path.
        m.uc.mem_write(TIB_LO + 0x2c, p('<I', tlsarr))
        m.uc.mem_write(tlsarr, p('<I', tlsblk) * 16)     # every index -> tlsblk

    def st(name, orig=None, ours=None, **spec):
        a = orig if side == 'orig' else ours
        if a is not None:
            m.add_stub(dict({'name': name, 'kind': 'code', 'addr': a},
                            **spec))

    # CCreatureFile object bracket
    st('ccfile_ctor', addrs['ccfile_ctor_orig'], addrs['ccfile_ctor_ours'],
       conv='thiscall', nargs=0, pop=0, ret='ecx', default={'ret': 0})
    st('ccfile_dtor', addrs['ccfile_dtor_orig'], addrs['ccfile_dtor_ours'],
       conv='thiscall', nargs=0, pop=0, default={'ret': 0})
    st('ccfile_getdata', addrs['ccfile_getdata_orig'],
       addrs['ccfile_getdata_ours'], conv='thiscall', nargs=0, pop=0,
       default={'ret': data})
    st('ccfile_getdatasize', addrs['ccfile_getdatasize_orig'],
       addrs['ccfile_getdatasize_ours'], conv='thiscall', nargs=0, pop=0,
       default={'ret': 0x9ABC})
    if side == 'orig':
        # exe carries one dead BOOL arg; ours is void() (header note)
        st('ccfile_releasedata', orig=addrs['ccfile_releasedata_orig'],
           conv='thiscall', nargs=1, pop=4, inline_ok=True,
           default={'ret': 0})
    else:
        st('ccfile_releasedata', ours=addrs['ccfile_releasedata_ours'],
           conv='thiscall', nargs=0, pop=0, inline_ok=True,
           default={'ret': 0})

    # CResRef-from-CString plumbing (exe two addresses, ours one; all
    # inline_ok -- the src operand is a per-image literal pointer)
    st('cresref_from_cstring', addrs['crstr_a_orig'], addrs['crstr_ours'],
       conv='thiscall', nargs=1, pop=4, inline_ok=True, ret='ecx',
       default={'ret': 0})
    st('cresref_from_cstring', orig=addrs['crstr_b_orig'],
       conv='thiscall', nargs=1, pop=4, inline_ok=True, ret='ecx',
       default={'ret': 0})

    # the != / == pair that gates the SetResRef block (records dropped;
    # the branch semantics are exercised by the compared downstream calls)
    st('resref_cmp_resref', addrs['resref_cmp_resref_orig'],
       addrs['resref_cmp_resref_ours'], conv='thiscall', nargs=1, pop=4,
       inline_ok=True,
       default={'ret': 0 if side == 'orig' else 1})
    st('resref_cmp_empty', addrs['resref_cmpe_a_orig'],
       addrs['resref_cmpe_ours'], conv='thiscall', nargs=1, pop=4,
       inline_ok=True, default={'ret': 0 if side == 'orig' else 1})
    st('resref_cmp_empty', orig=addrs['resref_cmpe_b_orig'],
       conv='thiscall', nargs=1, pop=4, inline_ok=True, default={'ret': 1})

    # CResRef::operator= (sret thiscall, hidden return ptr pushed last;
    # src operand is a per-image literal -> inline_ok)
    st('resref_assign', addrs['resref_assign_abv_orig'],
       addrs['resref_assign_abv_ours'], conv='thiscall', nargs=2, pop=8,
       inline_ok=True, ret='arg0', default={'ret': 0})
    st('resref_assign', addrs['resref_assign_pbd_orig'],
       addrs['resref_assign_pbd_ours'], conv='thiscall', nargs=2, pop=8,
       inline_ok=True, ret='arg0', default={'ret': 0})

    # the CRE request chain; the per-set null flip drives the branch
    st('getresobject', addrs['getresobject_orig'], addrs['getresobject_ours'],
       conv='thiscall', nargs=3, pop=12,
       default={'ret': resobj if inp['res'] else 0})
    st('res_request', addrs['res_request_orig'], addrs['res_request_ours'],
       conv='thiscall', nargs=0, pop=0, default={'ret': 0})
    st('res_cancel', addrs['res_cancel_orig'], addrs['res_cancel_ours'],
       conv='thiscall', nargs=0, pop=0, default={'ret': 0})   # tripwire

    # the sprite
    st('opnew', addrs['opnew_orig'], addrs['opnew_ours'],
       conv='cdecl', nargs=1, pop=0, default={'ret': sprite})
    st('CGameSprite::CGameSprite', addrs['sprite_ctor_orig'],
       addrs['sprite_ctor_ours'], conv='thiscall', nargs=11, pop=44,
       ret='ecx', default={'ret': 0})
    # SetResRef(const CResRef&) carries the CResRef BY ADDRESS on both
    # sides; the recorded arg1 VALUE is temp-placement debris, not a
    # semantic reference: exe 0x581B2E-0x581B52 constructs the temp IN the
    # arg slot (push ecx / mov ecx,esp / push ecx -- ctor this = &arg
    # slot), and 0x42FDC0 reads `lea eax,[esp+0x18]` = &arg1 and copies 8
    # bytes from it into sprite+0x598 (add ecx,0x598) -- so the slot's
    # content is whatever the ctor left in ecx (unmodeled).  Ours (VC2015)
    # builds the temp in a home slot and pushes &temp.  Same source
    # semantics both sides; mask the debris dword to 0, keep this + call
    # order compared.
    st('CGameSprite::SetResRef', addrs['sprite_setresref_orig'],
       addrs['sprite_setresref_ours'], conv='thiscall', nargs=1, pop=4,
       arg_masks=[None, 0], default={'ret': 0})
    # exe 0x78AA30 ret 4: consumes the buffer slot pushed at 0x581B35;
    # SetResRef's arg (0x581B52) is that leftover slot (push elision), so
    # its ret 4 removes it -- ESP discipline must match exactly.
    st('CResRef::GetResRefStr', addrs['getresrefstr_orig'],
       addrs['getresrefstr_ours'], conv='thiscall',
       nargs=1, pop=4,
       inline_ok=True, ret='ecx' if side == 'orig' else 'arg0',
       default={'ret': 0})
    # exe 0x4699E0 = lea eax,[ecx+8]; ret -- trivial accessor, no pop
    st('CResHelper::GetResRef', orig=addrs['getresref_shared_orig'],
       conv='thiscall', nargs=0, pop=0, inline_ok=True, ret='ecx',
       default={'ret': 0})
    st('CString::~CString', ours=addrs['cstring_dtor_ours'],
       conv='thiscall', nargs=0, pop=0, inline_ok=True, default={'ret': 0})

    # object array deny/release; ours leaves upper ECX dirty on the thread
    # arg (exe xor/mov dl) -> masked 0xFF (header note)
    st('CGameObjectArray::GetDeny', addrs['getdeny_orig'],
       addrs['getdeny_ours'], conv='thiscall', nargs=4, pop=16,
       arg_masks=[None, None, 0xFF, None, None],
       default={'ret': 0, 'writes': [(2, [(sprite, 4)])]})
    # exe 0x59A010 ret 0xC: (this, id, BYTE thread, -1) -- 3 stack args
    st('CGameObjectArray::ReleaseDeny', addrs['releasedeny_orig'],
       addrs['releasedeny_ours'], conv='thiscall', nargs=3, pop=12,
       arg_masks=[None, None, 0xFF, None], default={'ret': 0})

    st('CGameSprite::SetFacing', addrs['setfacing_orig'],
       addrs['setfacing_ours'], conv='thiscall', nargs=1, pop=4,
       default={'ret': 0})

    # virtual calls through the planted vtables
    st('CGameObject::AddToArea', sprite_vt + 0x20, sprite_vt + 0x20,
       conv='thiscall', nargs=4, pop=16,
       arg_cstr=[False, False, True, False, False],
       arg_masks=[None, None, None, None, 0xFF], default={'ret': 0})
    st('CGameAnimation::GetListType', anim_vt + 0x20, anim_vt + 0x20,
       conv='thiscall', nargs=0, pop=0, default={'ret': 3})

    # ours-only inlined accessors (exe inlines both)
    st('CBaldurChitin::GetObjectGame', ours=addrs['baldur_getobjgame_ours'],
       conv='thiscall', nargs=0, pop=0, inline_ok=True,
       default={'ret': holder})
    st('CInfGame::GetObjectArray', ours=addrs['infgame_getobjarray_ours'],
       conv='thiscall', nargs=0, pop=0, inline_ok=True,
       default={'ret': holder + 0x372C})   # &m_cObjectArray (embedded)
    return m


SETS = {
    # x*16 = 0x11111110 (wrap), y*12 = 0xd5556ac1*12 = 0x0001010c
    # (wraps 10 times) -- the arg_cstr on AddToArea's point pins both
    # scalings byte-exactly.  The scaled bytes end in 0x00 on purpose:
    # arg_cstr reads a NUL-terminated string, so without an in-temp NUL
    # the scan runs past the 8-byte CPoint into per-side stack debris
    # (seen as a 9th-byte \x01 vs \x00 DIFF with 0x22222222).
    'wrap-scale': dict(x=0x11111111, y=0xd5556ac1, dir=5, res=1),
    'zero-point': dict(x=0, y=0, dir=0xFFFD, res=1),
    # null GetResObject -> the plain operator= branch (no Request)
    'null-res-plain-assign': dict(x=0x2A, y=0x13, dir=0x7FFF, res=0),
    'negative-far': dict(x=0xFFFF, y=0xFFFF, dir=0x8000, res=1),
}
