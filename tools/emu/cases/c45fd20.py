"""0x45FD20 CGameAIBase::ChangeAIScript() -- build CAIScript from
m_curAction.GetString1(), SetScript(m_specificID, script), container
relay to SetScriptRes, return ACTION_DONE.

Evidence docs/evidence/45FD20.md.  Exe body (SEH frame): `push 0x28;
call 0x7FC95B` (operator new, cdecl caller-clean) -> GetString1
0x41E1B0 (sret into a caller stack temp, receiver this+0x476) ->
CResRef ctor 0x78A970 on the temp -> CAIScript ctor 0x45FE00 (CResRef
by value, 4-byte push) -> ~CString 0x7FCC1A on the temp -> virtual
SetScript `mov edx,[esi]; push [esi+0x52C]; push edi; call [edx+0x94]`
-> virtual GetObjectType `call [edx+4]` compared against the global
byte 0x84C502 (TYPE_CONTAINER) -> container-only SetScriptRes
0x45FE90 (CString by value) -> `mov ax, word ptr [0x8485C4]`
(ACTION_DONE).  ours (src/CGameAIBase.cpp:3456) is the same shape.

Both sides run their REAL CGameAIBase vftable (exe 0x8485EC, ours
??_7CGameAIBase@@6B@) planted at this+0; the virtual slots are read
out of that table per side and stubbed AT THE SLOT CONTENTS -- no
hand-pinned ours address, and a vtable-slot drift (slot 0x94 no longer
SetScript) fails the case via the call stream.  Out-of-scope contracts
are stubbed action-less on both sides (c404090 seams): new, GetString1
(sret is a per-side stack temp -> mask 0), CResRef ctor, CAIScript
ctor, ~CString, GetObjectType, SetScript (SHORT level compared at
declared width 0xFFFF: exe pushes the full dword at this+0x52C, ours
pushes the casted SHORT with a dead high word), SetScriptRes (CString
temp ptr is per-side stack -> mask 0).  The container flip is the
control-flow-driving stub ret: container sets return TYPE_CONTAINER
and gain the SetScriptRes record, actor sets return 17+1 and don't.
new-fail path (exe je 0x45FD92) not driven (c404090 doctrine).
"""

import struct

CASE = {
    'name': 'CGameAIBase::ChangeAIScript',
    'short': 'ChangeAIScript: new CAIScript(GetString1()) + virtual SetScript + container SetScriptRes',
    'exe': 0x45FD20,
    'ours': ('map', '?ChangeAIScript@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u16',
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'gs1_orig': 0x41E1B0,
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'crr_orig': 0x78A970,
        'crr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'aic_ctor_orig': 0x45FE00,
        'aic_ctor_ours': ('map', '??0CAIScript@@QAE@VCResRef@@@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'vtab_orig': 0x8485EC,
        'vtab_ours': ('map', '??_7CGameAIBase@@6B@'),
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'ss_orig': 0x45D280,
        'ss_ours': ('map', '?SetScript@CGameAIBase@@UAEXFPAVCAIScript@@@Z'),
        'ssr_orig': 0x45FE90,
        'ssr_ours': ('map', '?SetScriptRes@CGameContainer@@QAEXVCString@@@Z'),
        'cont_orig': 0x84C502,
        'cont_ours': ('map', '?TYPE_CONTAINER@CGameObject@@2EB'),
    },
}

THIS_SIZE = 0x5A0
CURACTION = 0x476
SPECIFIC_ID = 0x52C          # m_curAction + 0xB6 (static_asserted in src)
SCRIPT_SIZE = 0x28           # sizeof(CAIScript): exe `push 0x28`


def _thunk_target(m, addr):
    """E9 rel32 jmp thunk -> absolute target (else 0)."""
    b = m.uc.mem_read(addr, 5)
    if b[0] != 0xE9:
        return 0
    rel = struct.unpack('<i', bytes(b[1:5]))[0]
    return (addr + 5 + rel) & 0xFFFFFFFF


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(max(THIS_SIZE, ctx.get('our_end') or 0))
    nb = blk_alloc(SCRIPT_SIZE)

    vtab = addrs['vtab_' + side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    slot4 = struct.unpack('<I', m.uc.mem_read(vtab + 4, 4))[0]
    slot94 = struct.unpack('<I', m.uc.mem_read(vtab + 0x94, 4))[0]
    tc = struct.unpack('<B', m.uc.mem_read(addrs['cont_' + side], 1))[0]

    if side == 'orig':
        # exe pins from src comments: SetScript src/CGameAIBase.cpp:2788,
        # GetObjectType src/CGameObject.cpp:144
        assert slot94 == 0x45D280, 'exe vftable slot 0x94 is 0x%X, not SetScript' % slot94
        assert slot4 == 0x45B680, 'exe vftable slot 4 is 0x%X, not GetObjectType' % slot4
    else:
        # ours' vtable slots may hold MSVC jmp thunks in front of the
        # out-of-line bodies -- accept either a direct body address or a
        # thunk whose E9 target is the body (CALLEE NAMES rule)
        assert slot94 == addrs['ss_ours'] or _thunk_target(
            m, slot94) == addrs['ss_ours'], 'ours vftable slot 0x94 drift'
        assert slot4 == addrs['got_ours'] or _thunk_target(
            m, slot4) == addrs['got_ours'], 'ours vftable slot 4 drift'

    blob = bytearray(b'\xAA' * THIS_SIZE)
    blob[0:4] = struct.pack('<I', vtab)
    # dead high word 0xAAAA above the SHORT field: exe pushes the full
    # dword, ours the casted SHORT -- mask 0xFFFF pins the compare
    blob[SPECIFIC_ID:SPECIFIC_ID + 4] = struct.pack(
        '<I', 0xAAAA0000 | (inp['slot'] & 0xFFFF))
    m.set_this(0, bytes(blob))

    m.add_stub({'name': 'operator::new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'rets': [nb]})
    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['gs1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0]})       # sret = per-side stack temp
    # exe: `mov ecx,esp` temp, callee pops the 4-byte CString&; ours: builds
    # the temp on its frame and READS EAX right after (0x4cd112 pushes
    # [eax]/[eax+4]) -- so the stub must return ECX (= temp both sides).
    # copy_ecx with n=0 copies nothing (content stays a masked stack temp)
    # and returns *this.
    m.add_stub({'name': 'CResRef::CResRef(CString const&)', 'kind': 'code',
                'addr': addrs['crr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'copy_ecx', 'n': 0, 'ret': 'ecx'})
    # exe builds the 8-byte CResRef temp IN PLACE (`sub esp,8`, temp at [esp])
    # and calls the ctor with NO push -- the callee pops all 8 bytes
    # (c70ec70.py:34 two-dword by-value CResRef precedent).
    m.add_stub({'name': 'CAIScript::CAIScript(CResRef)', 'kind': 'code',
                'addr': addrs['aic_ctor_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, 0]})
    m.add_stub({'name': '~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0]})             # receiver = stack temp
    # virtual slots, addresses read out of the per-side real vftable
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': slot4, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'rets': [inp['got']]})
    m.add_stub({'name': 'CGameAIBase::SetScript', 'kind': 'code',
                'addr': slot94, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFFFF, None]})  # level at SHORT width; script ptr compared
    m.add_stub({'name': 'CGameContainer::SetScriptRes', 'kind': 'code',
                'addr': addrs['ssr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0]})       # CString temp on stack
    return m


SET_TYPES = {
    # TYPE_CONTAINER is 17 both sides (in-image byte / named static);
    # got rets: container sets return 17, actor sets 18
    'actor': dict(got=18),
    'container': dict(got=17),
}

SETS = {
    'actor-plain': dict(SET_TYPES['actor'], slot=5),
    'container-plain': dict(SET_TYPES['container'], slot=3),
    'actor-slot-zero': dict(SET_TYPES['actor'], slot=0),
    'container-slot-extreme': dict(SET_TYPES['container'], slot=0x7FFF),
    'actor-slot-short-min': dict(SET_TYPES['actor'], slot=0x8000),
}
