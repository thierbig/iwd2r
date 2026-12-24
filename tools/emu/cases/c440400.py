"""0x440400 CCacheStatus::Init.

Differential checks for the hi-res-mode static doubler:
  * the single branch: reads g_pBaldurChitin (exe 0x8CF6DC, ours via build
    map ?g_pBaldurChitin@@3PAVCBaldurChitin@@A) and tests its +0x4a28
    dword (exe 0x440400..0x44040D: mov eax,[0x8cf6dc]; mov ecx,[eax+0x4a28];
    test; je 0x440696).  Zero => no writes at all; nonzero => every one of
    the 45 resolution statics doubles in place.
  * the 45 statics are the whole state of the function, and they are IMAGE
    globals, not this/heap: compared through the image lane (exe VAs are
    the ones our own CCacheStatus.cpp initializer comments carry, i.e.
    '// 0x8A7BA8 int CCacheStatus::PARCHMENT_TEXT_START_X = 400;' etc.;
    ours via class-static map form '?<NAME>@CCacheStatus@@2HA').  This
    also cross-checks the 45 .data initial values themselves -- the
    flag-zero set expects both images to hold the same pre-run constants
    (400/36/320/335/18/50/400/481/51/525/595/45/26/7/4/230/5/40/155/180/
    80/20/98/35/8/14/48/87/20/24/116/39/415/100/130/142/159/466 for the
    0x8a7ba8..0x8a7c3c run, plus the five named 0x8d* statics).
  * the exe doubles its 38 consecutive 0x8a7ba8..0x8a7c3c dwords first
    (lea x2 pairs, 0x440413..0x440642), then the seven 0x8d0770/0x8d0b7c/
    0x8d0b80/0x8d0b8c/0x8d0b90/0x8d0ba0/0x8d0ba4 stragglers; ours doubles
    the same 45 in its source order (dword_8D0B7C/8D0770 early).  Each
    static is written exactly once per side and they are independent, so
    the honest verdict is EQUAL(state): same final values, write ORDER
    not compared.

Deliberate deviation, kept and disclosed (source NOTE, not copied around):
  * MINIBAR_BACKGROUND_START_X is declared in ours with NO initializer
    (src/CCacheStatus.cpp:145 'int CCacheStatus::MINIBAR_BACKGROUND_START_X;'
    -- BSS zero) and src/CCacheStatus.cpp:202 carries
    '// NOTE: This value is not initialized.'; the exe's 0x8D0BA4 holds
    whatever pre-init garbage its .data image has, and Init doubles that
    garbage (0x4406xx lea on [0x8d0ba4]).  We do not copy UB: the image
    watch for that one name carries mask [0,1,2,3] so its value divergence
    is disclosed per set instead of failing the case; all 44 initialized
    statics compare byte-exact.

No stubs at all: the exe has no calls in the compared body (pure
load/lea/store over image globals) and ours neither -- the g_pBaldurChitin
load is the only memory seam and both sides resolve it to the same planted
block.  'this' is never touched; the case still sizes it from the live
layout (our_end) per house style.
"""

import struct

CASE = {
    'name': 'CCacheStatus::Init',
    'short': 'doubles the 45 resolution statics when '
             'g_pBaldurChitin->field_4A28 is nonzero',
    'exe': 0x440400,
    'ours': 'CCacheStatus::Init',
    'convention': 'thiscall',
    'this_class': 'CCacheStatus',
    'this_size': 0x1C1E,
    'members': (),
    'field_mapped': False,
    'image': [
        {'name': 'PARCHMENT_TEXT_START_X', 'orig': 0x8A7BA8,
         'ours': ('map', '?PARCHMENT_TEXT_START_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PARCHMENT_TEXT_START_Y', 'orig': 0x8A7BAC,
         'ours': ('map', '?PARCHMENT_TEXT_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'dword_8A7BB0', 'orig': 0x8A7BB0,
         'ours': ('map', '?dword_8A7BB0@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'dword_8A7BB4', 'orig': 0x8A7BB4,
         'ours': ('map', '?dword_8A7BB4@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'TRAVEL_AREA_START_X', 'orig': 0x8A7BB8,
         'ours': ('map', '?TRAVEL_AREA_START_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'TRAVEL_AREA_START_Y', 'orig': 0x8A7BBC,
         'ours': ('map', '?TRAVEL_AREA_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'UPDATE_TEXT_X', 'orig': 0x8A7BC0,
         'ours': ('map', '?UPDATE_TEXT_X@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'UPDATE_TEXT_Y', 'orig': 0x8A7BC4,
         'ours': ('map', '?UPDATE_TEXT_Y@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'PROGRESSBAR_BACKGROUND_START_X', 'orig': 0x8A7BC8,
         'ours': ('map', '?PROGRESSBAR_BACKGROUND_START_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_BACKGROUND_START_Y', 'orig': 0x8A7BCC,
         'ours': ('map', '?PROGRESSBAR_BACKGROUND_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_BACKGROUND_SIZE_X', 'orig': 0x8A7BD0,
         'ours': ('map', '?PROGRESSBAR_BACKGROUND_SIZE_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_FOREGROUND_X_OFFSET', 'orig': 0x8A7BD4,
         'ours': ('map', '?PROGRESSBAR_FOREGROUND_X_OFFSET@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_FOREGROUND_SIZE_Y', 'orig': 0x8A7BD8,
         'ours': ('map', '?PROGRESSBAR_FOREGROUND_SIZE_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_FOREGROUND_CAP_OFFSET', 'orig': 0x8A7BDC,
         'ours': ('map', '?PROGRESSBAR_FOREGROUND_CAP_OFFSET@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'MINIBAR_FOREGROUND_CAP_OFFSET', 'orig': 0x8A7BE0,
         'ours': ('map', '?MINIBAR_FOREGROUND_CAP_OFFSET@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'dword_8A7BE4', 'orig': 0x8A7BE4,
         'ours': ('map', '?dword_8A7BE4@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'dword_8A7BE8', 'orig': 0x8A7BE8,
         'ours': ('map', '?dword_8A7BE8@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'MINIBAR_X_FIRST', 'orig': 0x8A7BEC,
         'ours': ('map', '?MINIBAR_X_FIRST@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'MINIBAR_X_INC', 'orig': 0x8A7BF0,
         'ours': ('map', '?MINIBAR_X_INC@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'MINIBAR_Y_FIRST', 'orig': 0x8A7BF4,
         'ours': ('map', '?MINIBAR_Y_FIRST@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'MINIBAR_Y_INC', 'orig': 0x8A7BF8,
         'ours': ('map', '?MINIBAR_Y_INC@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'MINIBAR_NAME_START_X', 'orig': 0x8A7BFC,
         'ours': ('map', '?MINIBAR_NAME_START_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'MINIBAR_NAME_SIZE_X', 'orig': 0x8A7C00,
         'ours': ('map', '?MINIBAR_NAME_SIZE_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'MINIBAR_NAME_START_Y', 'orig': 0x8A7C04,
         'ours': ('map', '?MINIBAR_NAME_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'MINIBAR_BACKGROUND_START_Y', 'orig': 0x8A7C08,
         'ours': ('map', '?MINIBAR_BACKGROUND_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'MINIBAR_FOREGROUND_START_X', 'orig': 0x8A7C0C,
         'ours': ('map', '?MINIBAR_FOREGROUND_START_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'MINIBAR_FOREGROUND_START_Y', 'orig': 0x8A7C10,
         'ours': ('map', '?MINIBAR_FOREGROUND_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'dword_8A7C14', 'orig': 0x8A7C14,
         'ours': ('map', '?dword_8A7C14@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'MINIBAR_FOREGROUND_FORCE_DISPLAY_SIZE_X', 'orig': 0x8A7C18,
         'ours': ('map',
                  '?MINIBAR_FOREGROUND_FORCE_DISPLAY_SIZE_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'dword_8A7C1C', 'orig': 0x8A7C1C,
         'ours': ('map', '?dword_8A7C1C@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'MINIBAR_SKULL_START_X', 'orig': 0x8A7C20,
         'ours': ('map', '?MINIBAR_SKULL_START_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'MINIBAR_SKULL_START_Y', 'orig': 0x8A7C24,
         'ours': ('map', '?MINIBAR_SKULL_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'dword_8A7C28', 'orig': 0x8A7C28,
         'ours': ('map', '?dword_8A7C28@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'PROGRESSBAR_TIMEOUT_CENTER_X', 'orig': 0x8A7C2C,
         'ours': ('map', '?PROGRESSBAR_TIMEOUT_CENTER_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_TIMEOUT_START1_Y', 'orig': 0x8A7C30,
         'ours': ('map', '?PROGRESSBAR_TIMEOUT_START1_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_TIMEOUT_START2_Y', 'orig': 0x8A7C34,
         'ours': ('map', '?PROGRESSBAR_TIMEOUT_START2_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_TIMEOUT_START3_Y', 'orig': 0x8A7C38,
         'ours': ('map', '?PROGRESSBAR_TIMEOUT_START3_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_MAXHINTWIDTH', 'orig': 0x8A7C3C,
         'ours': ('map', '?PROGRESSBAR_MAXHINTWIDTH@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'dword_8D0770', 'orig': 0x8D0770,
         'ours': ('map', '?dword_8D0770@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'dword_8D0B7C', 'orig': 0x8D0B7C,
         'ours': ('map', '?dword_8D0B7C@CCacheStatus@@2HA'), 'size': 4},
        {'name': 'PROGRESSBAR_FOREGROUND_START_X', 'orig': 0x8D0B80,
         'ours': ('map', '?PROGRESSBAR_FOREGROUND_START_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_FOREGROUND_START_Y', 'orig': 0x8D0B8C,
         'ours': ('map', '?PROGRESSBAR_FOREGROUND_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_SKULL_START_X', 'orig': 0x8D0B90,
         'ours': ('map', '?PROGRESSBAR_SKULL_START_X@CCacheStatus@@2HA'),
         'size': 4},
        {'name': 'PROGRESSBAR_SKULL_START_Y', 'orig': 0x8D0BA0,
         'ours': ('map', '?PROGRESSBAR_SKULL_START_Y@CCacheStatus@@2HA'),
         'size': 4},
        # 0x8D0BA4: ours has no initializer (BSS zero); the exe image holds
        # pre-init garbage.  Mask the whole dword -- value divergence is
        # disclosed, not compared (source NOTE, see module docstring).
        {'name': 'MINIBAR_BACKGROUND_START_X', 'orig': 0x8D0BA4,
         'ours': ('map', '?MINIBAR_BACKGROUND_START_X@CCacheStatus@@2HA'),
         'size': 4, 'mask': [0, 1, 2, 3]},
    ],
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

# fixture key: gbc_field -- the dword the gate reads at
# g_pBaldurChitin+0x4A28.  0 skips the doubling; any nonzero value runs it
# (the branch is a zero test, so a second nonzero shape proves the value
# itself is irrelevant).
SETS = {
    'flag-zero':       dict(gbc_field=0),
    'flag-set':        dict(gbc_field=1),
    'flag-other-value': dict(gbc_field=0x2F),
}

JUNK = {}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    # 'this' is never dereferenced by Init; size from the live layout so an
    # ours-side growth cannot clip the block (c509730 pattern).
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    # Gate field per side: exe frozen 0x4A28, ours resolved live from the
    # build PDB (never pin ours offsets as numbers).
    import layout
    gbc_field = 0x4A28 if side == 'orig' else layout.nested_offset(
        ctx['pdb'], 'CBaldurChitin', ('field_4A28',))
    chitin = blk_alloc(max(0x4A2C, gbc_field + 8))

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + gbc_field, struct.pack('<I', inp['gbc_field']))
    return m
