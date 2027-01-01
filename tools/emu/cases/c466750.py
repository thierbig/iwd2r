"""0x466750 CGameAIBase::MultiPlayerSync.

SHORT __thiscall(void), ret 0 (no stack arguments, no `this` read). The exe
reads the network state out of the chitin object and returns ACTION_DONE
(0xFFFF, the word at 0x8485C4) on both single-player gates:

  mov eax,[0x8CF6DC]; mov ecx,[eax+0x96E]; cmp ecx,[0x85E65C]  ; SERV_PROV_NULL == 0
  jne check_connection; mov ax,[0x8485C4]; ret                ; provider NULL -> 0xFFFF
  mov ecx,[0x8CF6D8]; mov dl,[ecx+0x1032]                      ; m_bConnectionEstablished
  cmp dl,bl; jne session_sync; mov ax,[0x8485C4]; ret          ; not connected -> 0xFFFF

Only those two single-player early exits are measured. Once the provider is
non-NULL AND the connection is established the exe enters the session
synchronisation (0x46677B-0x4668A5, CBaldurMessage requests and the host
flags at chitin+0x4968..0x496B). Ours deliberately omits that body (ADR
0002, single-player only): it returns ACTION_DONE there instead. That
multiplayer arm is therefore an expected divergence and is documented as a
deviation, not driven here.

The first gate reads g_pBaldurChitin (0x8CF6DC) in the exe while ours reads
g_pChitin; both globals name the one chitin object in the running game, so
the fixture plants the same block in both (and in ours' g_pBaldurChitin for
symmetry). The exe's offsets are 0x96E / 0x1032; ours come live from the
build PDB (CChitin::cNetwork + CNetwork members), which today agree.
"""

CASE = {
    'name': 'CGameAIBase::MultiPlayerSync',
    'short': 'MultiPlayerSync',
    'exe': 0x466750,
    'ours': ('map', '?MultiPlayerSync@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin2_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    chitin = blk_alloc(0x1100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    if side == 'orig':
        provider_off, connected_off = 0x96E, 0x1032
        m.uc.mem_write(addrs['chitin_orig'], p('<I', chitin))
        m.uc.mem_write(addrs['chitin2_orig'], p('<I', chitin))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        network_off = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        provider_off = network_off + net['m_nServiceProvider'][0]
        connected_off = network_off + net['m_bConnectionEstablished'][0]
        m.uc.mem_write(addrs['chitin_ours'], p('<I', chitin))
        m.uc.mem_write(addrs['chitinb_ours'], p('<I', chitin))
    m.uc.mem_write(chitin + provider_off, p('<I', inp.get('provider', 0)))
    m.uc.mem_write(chitin + connected_off, bytes([inp.get('connected', 0)]))
    return m


SETS = {
    # single player: SERV_PROV_NULL -> ACTION_DONE without touching a network
    'sp-provider-null': {'provider': 0, 'connected': 0},
    # first gate wins even when the connection byte is set
    'sp-provider-null-connected': {'provider': 0, 'connected': 1},
    # non-null provider but no established connection -> ACTION_DONE
    'sp-no-connection': {'provider': 1, 'connected': 0},
}
