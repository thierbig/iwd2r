#include "CMessage.h"

#include "CAIScript.h"
#include "CAIUtil.h"
#include "CBaldurChitin.h"
#include "CCreatureFile.h"
#include "CGameAIBase.h"
#include "CGameAnimationType.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameDoor.h"
#include "CGameEffect.h"
#include "CGameSound.h"
#include "CGameSpawning.h"
#include "CGameSprite.h"
#include "CGameStatic.h"
#include "CGameTrigger.h"
#include "CInfCursor.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CItem.h"
#include "CPathSearch.h"
#include "CProjectile.h"
#include "CProjectileSingleTarget.h"
#include "CRes.h"
#include "CResArea.h"
#include "CResGame.h"
#include "CResStore.h"
#include "CResWorldMap.h"
#include "CScreenChapter.h"
#include "CScreenCharacter.h"
#include "CScreenConnection.h"
#include "CScreenCreateChar.h"
#include "CScreenLoad.h"
#include "CScreenSinglePlayer.h"
#include "CScreenStore.h"
#include "CScreenWorld.h"
#include "CScreenWorldMap.h"
#include "CSpell.h"
#include "CStore.h"
#include "CUIControlTextDisplay.h"
#include "CUIPanel.h"
#include "CUtil.h"
#include "CWorldMap.h"
#include "Icewind586B70.h"
#include "compat/marshal_ptr.h"
#include "platform/frame_gate.h"

// 0x8ABE0C
static const DWORD STATICBUFFERSIZE = 0x4000;

// NOTE: Actual size might be bigger, but `STATICBUFFERSIZE` says it is at
// leats 0x4000 bytes.
//
// 0x8D8FE4
static BYTE STATICBUFFER[0x4000];

static inline BYTE* CreateBuffer(DWORD len)
{
    return len > STATICBUFFERSIZE ? new BYTE[len] : STATICBUFFER;
}

static inline void DestroyBuffer(BYTE* pBuffer)
{
    if (pBuffer != STATICBUFFER) {
        delete[] pBuffer;
    }
}

// 0x848208
const SHORT CMessage::SEND = 1;

// 0x84820A
const SHORT CMessage::BROADCAST = 2;

// 0x84820C
const SHORT CMessage::BROADCAST_OTHERS = 3;

// 0x84820E
const SHORT CMessage::BROADCAST_FORCED = 4;

// 0x848210
const SHORT CMessage::BROADCAST_FORCED_OTHERS = 5;

// 0x84CED4
const BYTE CBaldurMessage::MSG_TYPE_PROGRESSBAR = 66;

// 0x84CED5
const BYTE CBaldurMessage::MSG_SUBTYPE_PROGRESSBAR_STATUS = 83;

// 0x84CED6
const BYTE CBaldurMessage::MSG_TYPE_CMESSAGE = 67;

// 0x84CED7
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ADD_ACTION = 0;

// 0x84CED8
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ADD_EFFECT = 1;

// 0x84CED9
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ADD_ITEM = 2;

// 0x84CEDA
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ANIMATION_CHANGE = 3;

// 0x84CEDB
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CHANGE_DIRECTION = 4;

// 0x84CEDC
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CLEAR_ACTIONS = 5;

// 0x84CEDD
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CLEAR_DIALOG_ACTIONS = 6;

// 0x84CEDE
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CLEAR_GROUP_SLOT = 7;

// 0x84CEDF
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CLEAR_TRIGGERS = 8;

// 0x84CEE0
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_COLOR_CHANGE = 9;

// 0x84CEE1
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_COLOR_RESET = 10;

// 0x84CEE2
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_COLOR_UPDATE = 11;

// 0x84CEE3
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CONTAINER_ADD_ITEM = 12;

// 0x84CEE4
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CONTAINER_ITEMS = 13;

// 0x84CEE5
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CONTAINER_STATUS = 14;

// 0x84CEE6
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CUT_SCENE_MODE_STATUS = 15;

// 0x84CEE7
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXT = 16;

// 0x84CEE8
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXTREF = 17;

// 0x84CEE9
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DOOR_OPEN = 18;

// 0x84CEEA
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DOOR_STATUS = 19;

// 0x84CEEB
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DROP_PATH = 20;

// 0x84CEEC
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ENTER_DIALOG = 21;

// 0x84CEED
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ENTER_DIALOG_MODE = 22;

// 0x84CEEE
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ENTER_STORE_MODE = 23;

// 0x84CEEF
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_EXIT_DIALOG_MODE = 24;

// 0x84CEF0
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_EXIT_STORE_MODE = 25;

// 0x84CEF1
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FIRE_PROJECTILE = 26;

// 0x84CEF2
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_INSERT_ACTION = 27;

// 0x84CEF3
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_INSERT_RESPONSE = 28;

// 0x84CEF4
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_LEAVE_PARTY = 29;

// 0x84CEF5
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_LOAD_DIALOG = 30;

// 0x84CEF6
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PARTY_GOLD = 31;

// 0x84CEF7
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PLAY_SOUND = 32;

// 0x84CEF8
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PLAY_SOUND_REF = 33;

// 0x84CEF9
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_REMOVE_ITEM = 34;

// 0x84CEFA
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_REMOVE_REPLIES = 35;

// 0x84CEFB
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_REPUTATION_CHANGE = 36;

// 0x84CEFC
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_ACTIVE = 37;

// 0x84CEFD
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_AISPEED = 38;

// 0x84CEFE
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_COMMAND_PAUSE = 39;

// 0x84CEFF
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_DIALOG_WAIT = 40;

// 0x84CF00
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_DIRECTION = 41;

// 0x84CF01
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_DRAW_POLY = 42;

// 0x84CF02
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_FORCE_ACTION_PICK = 43;

// 0x84CF03
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_HAPPINESS = 44;

// 0x84CF04
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_IN_CUT_SCENE = 45;

// 0x84CF05
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_LAST_ATTACKER = 46;

// 0x84CF07
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_NUM_TIMES_TALKED_TO = 48;

// 0x84CF08
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_PATH = 49;

// 0x84CF09
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_SEQUENCE = 50;

// 0x84CF0A
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_51 = 51;

// 0x84CF0B
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_TRIGGER = 52;

// 0x84CF06
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_LAST_OBJECT = 47;

// 0x84CF0D
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_DEATH = 54;

// 0x84CF0E
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_EQUIPMENT = 55;

// 0x84CF0F
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_PETRIFY = 56;

// 0x84CF10
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_UPDATE = 57;

// 0x84CF11
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_FOLLOW = 58;

// 0x84CF12
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_SCROLL = 59;

// 0x84CF11
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STOP_ACTIONS = 60;

// 0x84CF12
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STOP_FOLLOW = 61;

// 0x84CF15
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_TRIGGER_STATUS = 62;

// 0x84CF16
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_UNLOCK = 63;

// 0x84CF17
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_UPDATE_REACTION = 64;

// 0x84CF18
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_VERBAL_CONSTANT = 65;

// 0x84CF19
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_VISIBILITY_MAP_MOVE = 66;

// 0x84CF1A
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_VISUAL_EFFECT = 67;

// 0x84CF1B
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_DIALOG_RESREF = 68;

// 0x84CF1C
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ESCAPE_AREA = 69;

// 0x84CF1D
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXTREF_SEND = 70;

// 0x84CF1E
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_CURRENT_ACTION_ID = 71;

// 0x84CF1F
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_MOVE_GLOBAL = 72;

// 0x84CF20
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FADE_COLOR = 73;

// 0x84CF21
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_TEXT_SCREEN = 74;

// 0x84CF22
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPAWNPT_ACTIVATE = 75;

// 0x84CF23
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPAWNPT_SPAWN = 76;

// 0x84CF24
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STATIC_START = 77;

// 0x84CF25
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_ADD_ITEM = 78;

// 0x84CF26
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_REMOVE_ITEM = 79;

// 0x84CF27
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FAMILIAR_ADD = 80;

// 0x84CF28
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FAMILIAR_REMOVE_RESREF = 81;

// 0x84CF29
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STOP_ESCAPE_AREA = 82;

// 0x84CF2A
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_83 = 83;

// 0x84CF2B
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_84 = 84;

// 0x84CF2C
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_TIME_STOP = 85;

// 0x84CF2D
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PROJECTILE_TRAILING_VFX = 86;

// 0x84CF2E
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_RELEASE = 87;

// 0x84CF2F
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_88 = 88;

// 0x84CF30
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_89 = 89;

// 0x84CF31
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_90 = 90;

// 0x84CF32
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FLOAT_TEXT = 91;

// 0x84CF33
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_92 = 92;

// 0x84CF34
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_PROTAGONIST = 93;

// 0x84CF35
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_COMBAT_MUSIC = 94;

// 0x84CF36
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_95 = 95;

// 0x84CF37
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_96 = 96;

// 0x84CF39
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CHAPTER_DONE = 98;

// 0x84CF3A
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SCREENSHAKE = 99;

// 0x84CF3B
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_DEMAND = 100;

// 0x84CF3C
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_101 = 101;

// 0x84CF3D
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_WEAPON_IMMUNITIES_UPDATE = 102;

// 0x84CF3E
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_103 = 103;

// 0x84CF3F
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPELL_LEVEL_IMMUNITIES_UPDATE = 104;

// 0x84CF40
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_GROUP = 105;

// 0x84CF41
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_TOGGLE_INTERFACE = 106;

// 0x84CF42
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_107 = 107;

// 0x84CF43
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_MARKUP = 108;

// 0x84CF44
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_AREA_TYPE = 109;

// 0x84CF45
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_AREA_REST_ENCOUNTER = 110;

// 0x84CF46
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SAVE_GAME = 111;

// 0x84CF47
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_112 = 112;

// 0x84CF48
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PICKED_DIALOG_RESPONSE = 113;

// 0x84CF49
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_AREA_EXPLORED = 114;

// 0x84CF4A
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPELL_HIT_EFFECT_SECONDARY_PROJECTILE = 115;

// 0x84CF4B
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CHANGE_STAT = 116;

// 0x84CF4C
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_117 = 117;

// 0x84CF4F
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_120 = 120;

// 0x84CF50
const BYTE CBaldurMessage::MSG_SUBTYPE_CMESSAGE_END_GAME = 121;

// 0x84CF51
const BYTE CBaldurMessage::MSG_TYPE_DIALOG = 68;

// 0x84CF52
const BYTE CBaldurMessage::MSG_SUBTYPE_DIALOG_PERMIT_REQUEST = 82;

// 0x84CF53
const BYTE CBaldurMessage::MSG_SUBTYPE_DIALOG_PERMIT_REPLY = 114;

// 0x84CF54
const BYTE CBaldurMessage::MSG_SUBTYPE_DIALOG_CANCEL_REQUEST = 67;

// 0x84CF55
const BYTE CBaldurMessage::MSG_SUBTYPE_DIALOG_KILL_OR_USE = 75;

// 0x84CF56
const BYTE CBaldurMessage::DIALOG_REQUESTPENDING = 2;

// 0x84CF57
const BYTE CBaldurMessage::DIALOG_NOT_PERMITTED = 3;

// 0x84CF58
const BYTE CBaldurMessage::MSG_TYPE_SWAPITEM = 73;

// 0x84CF59
const BYTE CBaldurMessage::MSG_SUBTYPE_SWAPITEM_REQUEST = 82;

// 0x84CF5A
const BYTE CBaldurMessage::MSG_SUBTYPE_SWAPITEM_REPLY = 114;

// 0x84CF5E
const BYTE CBaldurMessage::MSG_TYPE_CHAPTER = 74;

// 0x84CF60
const BYTE CBaldurMessage::MSG_SUBTYPE_CHAPTER_ANNOUNCE_STATUS = 97;

// 0x84CF64
const BYTE CBaldurMessage::MSG_TYPE_JOURNAL = 106;

// 0x84CF65
const BYTE CBaldurMessage::MSG_SUBTYPE_JOURNAL_ADD_ENTRY = 69;

// 0x84CF66
const BYTE CBaldurMessage::MSG_SUBTYPE_JOURNAL_ANNOUNCE = 65;

// 0x84CF67
const BYTE CBaldurMessage::MSG_SUBTYPE_JOURNAL_ADD_USER_ENTRY = 117;

// 0x84CF68
const BYTE CBaldurMessage::MSG_SUBTYPE_JOURNAL_ANNOUNCE_USER_ENTRY = 85;

// 0x84CF69
const BYTE CBaldurMessage::MSG_SUBTYPE_JOURNAL_CHANGE_ENTRY = 99;

// 0x84CF6A
const BYTE CBaldurMessage::MSG_SUBTYPE_JOURNAL_ANNOUNCE_CHANGE = 67;

// 0x84CF6B
const BYTE CBaldurMessage::MSG_TYPE_BIOGRAPHY = 98;

// 0x84CF6C
const BYTE CBaldurMessage::MSG_SUBTYPE_BIOGRAPHY_CHANGE = 99;

// 0x84CF6D
const BYTE CBaldurMessage::MSG_SUBTYPE_BIOGRAPHY_CHANGE_ANNOUNCE = 67;

// 0x84CF61
const BYTE CBaldurMessage::MSG_TYPE_AREAMAPNOTE = 65;

// 0x84CF62
const BYTE CBaldurMessage::MSG_SUBTYPE_AREAMAPNOTE_SEND = 110;

// 0x84CF63
const BYTE CBaldurMessage::MSG_SUBTYPE_AREAMAPNOTE_ANNOUNCE = 97;

// 0x84CF72
const BYTE CBaldurMessage::MSG_TYPE_DELETEAREA = 107;

// 0x84CF73
const BYTE CBaldurMessage::MSG_SUBTYPE_DELETEAREA_POLL = 115;

// 0x84CF74
const BYTE CBaldurMessage::MSG_SUBTYPE_DELETEAREA_VOTE = 114;

// 0x84CF75
const BYTE CBaldurMessage::MSG_SUBTYPE_DELETEAREA_RESULT = 100;

// 0x84CF6E
const BYTE CBaldurMessage::MSG_TYPE_KICK_PLAYER = 75;

// 0x84CF6F
const BYTE CBaldurMessage::MSG_SUBTYPE_KICK_PLAYER_REQUEST = 82;

// 0x84CF6F
const BYTE CBaldurMessage::MSG_SUBTYPE_KICK_PLAYER_SERVER_SUPPORT = 83;

// 0x84CF6F
const BYTE CBaldurMessage::MSG_SUBTYPE_KICK_PLAYER_HOOFED_OUT = 72;

// 0x84CF76
const BYTE CBaldurMessage::DELETEAREA_EMPTY_VOTE = 101;

// 0x84CF77
const BYTE CBaldurMessage::DELETEAREA_PENDING_VOTE = 112;

// 0x84CF78
const BYTE CBaldurMessage::DELETEAREA_YES_VOTE = 121;

// 0x84CF79
const BYTE CBaldurMessage::DELETEAREA_NO_VOTE = 110;

// 0x84CF7A
const BYTE CBaldurMessage::MSG_TYPE_MPSETTINGS = 77;

// 0x84CF7B
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_FULLDEMAND = 68;

// 0x84CF7C
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_FULLSET = 83;

// 0x84CF7D
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_PERMISSION = 112;

// 0x84CF7E
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_PLAYER_READY = 121;

// 0x84CF7F
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_CHAR_READY = 114;

// 0x84CF80
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_CHAR_CONTROL = 99;

// 0x84CF81
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_IMPORTING = 105;

// 0x84CF82
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_LISTEN_JOIN = 106;

// 0x84CF83
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_SLOT_STATUS = 115;

// 0x84CF84
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_LOCK_STATUS = 108;

// 0x84CF85
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_LOCK_ALLOW_INPUT = 97;

// 0x84CF86
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_LOCK_REQUEST = 76;

// 0x84CF87
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_GORE_LEVEL = 54;

// 0x84CF88
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_RESTRICT_STORE = 57;

// 0x84CF89
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_NIGHTMAREMODE = 78;

// 0x84CF8A
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSETTINGS_DEMAND_NIGHTMAREMODE = 110;

// 0x84CF8B
const BYTE CBaldurMessage::MSG_TYPE_MAPWORLD = 109;

// 0x84CF8C
const BYTE CBaldurMessage::MSG_SUBTYPE_MAPWORLD_START_REQUEST = 114;

// 0x84CF8D
const BYTE CBaldurMessage::MSG_SUBTYPE_MAPWORLD_CANCEL_REQUEST = 99;

// 0x84CF8E
const BYTE CBaldurMessage::MSG_SUBTYPE_MAPWORLD_ANNOUNCE_STATUS = 115;

// 0x84CF91
const BYTE CBaldurMessage::MSG_SUBTYPE_MAPWORLD_REVEAL_AREA = 82;

const BYTE CBaldurMessage::MSG_SUBTYPE_MAPWORLD_TRAVEL_ANNOUNCE = 81;

const BYTE CBaldurMessage::MSG_SUBTYPE_MAPWORLD_TRAVEL_REQUEST = 97;

// 0x84CF92
const BYTE CBaldurMessage::MSG_TYPE_MOVIE = 78;

// 0x84CF93
const BYTE CBaldurMessage::MSG_SUBTYPE_MOVIE_REQUEST = 82;

// 0x84CF94
const BYTE CBaldurMessage::MSG_SUBTYPE_MOVIE_ANNOUNCE = 65;

const BYTE CBaldurMessage::MSG_TYPE_REST = 114;
const BYTE CBaldurMessage::MSG_SUBTYPE_REST_REQUEST = 82;
const BYTE CBaldurMessage::MSG_SUBTYPE_REST_ANNOUNCE = 65;
const BYTE CBaldurMessage::MSG_SUBTYPE_CHAPTER_REQUEST = 114;
const BYTE CBaldurMessage::MSG_SUBTYPE_REFORMPARTY_REQUEST = 114;

// 0x84CF98
const BYTE CBaldurMessage::MSG_TYPE_OBJECT = 79;

// 0x84CF99
const BYTE CBaldurMessage::MSG_SUBTYPE_OBJECT_ADD = 65;

// 0x84CF9A
const BYTE CBaldurMessage::MSG_SUBTYPE_OBJECT_CONTROL = 67;

// 0x84CF9B
const BYTE CBaldurMessage::MSG_SUBTYPE_OBJECT_CONTROL_REQUEST = 99;

// 0x84CF9C
const BYTE CBaldurMessage::MSG_SUBTYPE_OBJECT_CONTROL_SUGGEST = 115;

// 0x84CF9D
const BYTE CBaldurMessage::MSG_SUBTYPE_OBJECT_DELETE = 68;

// 0x84CF9E
const BYTE CBaldurMessage::MSG_SUBTYPE_OBJECT_CONTROL_STATUS = 100;

// 0x84CF9F
const BYTE CBaldurMessage::MSG_TYPE_PLAYERCHAR = 80;

// 0x84CFA0
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_UPDATE_DEMAND = 85;

// 0x84CFA1
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_UPDATE_REPLY = 117;

// 0x84CFA2
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_DEMAND_SLOT = 68;

// 0x84CFA3
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_DEMAND_REPLY = 100;

// 0x84CFA4
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_70 = 70;

// 0x84CFA5
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_102 = 102;

// 0x84CFA6
const BYTE CBaldurMessage::MSG_TYPE_PLAYERCHAR_112 = 112;

// 0x84CFA7
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_PARTYORDER_REQUEST = 82;

// 0x84CFA8
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_PARTYORDER_STATUS = 65;

// 0x84CFA9
const BYTE CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_PARTYORDER_REPLY = 80;

// 0x84CFAA
const BYTE CBaldurMessage::MSG_TYPE_PAUSING = 81;

// 0x84CFAB
const BYTE CBaldurMessage::MSG_SUBTYPE_PAUSING_PERMIT_REQUEST = 82;

// 0x84CFAC
const BYTE CBaldurMessage::MSG_SUBTYPE_PAUSING_ANNOUNCE = 65;

// 0x84CFAD
const BYTE CBaldurMessage::MSG_TYPE_REFORMPARTY = 113;

// 0x84CFAF
const BYTE CBaldurMessage::MSG_SUBTYPE_REFORMPARTY_ANNOUNCE_STATUS = 115;

// 0x84CFB0
const BYTE CBaldurMessage::MSG_TYPE_RESOURCE = 82;

// 0x84CFB1
const BYTE CBaldurMessage::MSG_SUBTYPE_RESOURCE_DEMAND = 68;

// 0x84CFB2
const BYTE CBaldurMessage::MSG_SUBTYPE_RESOURCE_DEMAND_REPLY = 82;

// 0x84CFB3
const BYTE CBaldurMessage::MSG_SUBTYPE_RESOURCE_SUGGEST = 83;

// 0x84CFB8
const BYTE CBaldurMessage::MSG_TYPE_SIGNAL = 83;

// 0x84CFB9
const BYTE CBaldurMessage::MSG_SUBTYPE_SIGNAL = 83;

// 0x84CFBA
const BYTE CBaldurMessage::MSG_SUBTYPE_SIGNAL_REQUEST = 82;

// 0x84CFBB
const BYTE CBaldurMessage::SIGNAL_ALL_CLIENTS = 67;

// 0x84CFBC
const BYTE CBaldurMessage::SIGNAL_SERVER = 83;

// 0x84CFBD
const BYTE CBaldurMessage::SIGNAL_END_MAJOR_EVENT = 49;

// 0x84CFC2
const BYTE CBaldurMessage::SIGNAL_END_GAME = 54;

// 0x84CFC3
const BYTE CBaldurMessage::SIGNAL_MPSYNCH = 53;

// 0x84CFC4
const DWORD CBaldurMessage::SIGNAL_SECONDSTOMPTIMEOUT = 200;

// 0x84CFC8
const BYTE CBaldurMessage::MSG_TYPE_MPSYNCH = 115;

// 0x84CFC9
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSYNCH_REQUEST = 82;

// 0x84CFCA
const BYTE CBaldurMessage::MSG_SUBTYPE_MPSYNCH_REPLY = 80;

// 0x84CFCB
const BYTE CBaldurMessage::MSG_TYPE_TIME = 84;

// 0x84CFCC
const BYTE CBaldurMessage::MSG_SUBTYPE_TIME_SYNCH_BROADCAST = 116;

// 0x84CFCD
const BYTE CBaldurMessage::MSG_SUBTYPE_TIME_CHANGE_TO_SERVER = 99;

// 0x84CFCE
const BYTE CBaldurMessage::MSG_TYPE_VERSION = 86;

// 0x84CFCF
const BYTE CBaldurMessage::MSG_SUBTYPE_VERSION_SERVER = 115;

// 0x84CFD0
const BYTE CBaldurMessage::VERSION_NUM_FIELDS = 3;

// 0x84CFD1
const BYTE CBaldurMessage::MSG_TYPE_WEATHER = 87;

// 0x84CFD2
const BYTE CBaldurMessage::MSG_SUBTYPE_WEATHER_BROADCAST = 119;

// 0x84CFD3
const BYTE CBaldurMessage::MSG_TYPE_LEAVEAREALUA = 88;

// 0x84CFD4
const BYTE CBaldurMessage::MSG_SUBTYPE_LEAVEAREALUA_PERMIT_REQUEST = 82;

// 0x84CFD5
const BYTE CBaldurMessage::MSG_SUBTYPE_LEAVEAREALUA_PERMIT_REPLY = 114;

// 0x84CFDB
const BYTE CBaldurMessage::MSG_TYPE_LEAVEAREANAME = 120;

// 0x84CFDC
const BYTE CBaldurMessage::MSG_SUBTYPE_LEAVEAREANAME_PERMIT_REQUEST = 82;

// 0x84CFDD
const BYTE CBaldurMessage::MSG_SUBTYPE_LEAVEAREANAME_PERMIT_REPLY = 114;

// 0x4294F0
CBaldurMessage::CBaldurMessage()
{
    m_bInHandleBlockingMessages = FALSE;
    m_nVersionControlShutdownReason = 0;
    m_bInOnObjectAdd = FALSE;
    m_bInOnObjectDelete = FALSE;
    m_bInOnRestAnnounce = FALSE;
    m_bInOnJournalAnnounce = FALSE;
    m_bInOnAnnounceBiography = FALSE;
    m_bInOnAreaMapNoteAnnounce = FALSE;
    m_bDialogRequestPending = FALSE;
    m_bDialogReplyReturned = FALSE;
    m_bDialogReplyValue = FALSE;
    m_nDialogReplyUpdates = 0;
    m_bLeaveAreaLuaRequestPending = FALSE;
    m_bLeaveAreaLuaReplyReturned = FALSE;
    m_nLeaveAreaLuaReplyValue = 0;
    m_bLeaveAreaNameRequestPending = FALSE;
    m_bLeaveAreaNameReplyReturned = FALSE;
    m_nLeaveAreaNameReplyValue = 0;
    m_sDeleteAreaString = "";
    m_bDeleteAreaPolling = FALSE;
    m_dwDeleteAreaTimeout = 0;

    for (int k = 0; k < 6; k++) {
        m_pnDeleteAreaVoters[k] = 0;
        m_pnDeleteAreaVotes[k] = DELETEAREA_EMPTY_VOTE;
    }

    m_bMultiplayerSynchClientPending = FALSE;
    m_bMultiplayerSynchClientFinished = FALSE;
    m_bMultiplayerSynchServerPending = FALSE;
    m_bMultiplayerSynchServerFinished = FALSE;
    m_nMultiplayerSynchClientLocation = -1;
    m_nSignalQueueStart = 0;
    m_nSignalQueueEnd = 0;
    m_nSignalQueueSize = 24;

    for (BYTE l = 0; l < m_nSignalQueueSize; l++) {
        m_pnSignalFrom[l] = -1;
        m_pnSignalData[l] = 0;
        m_pnSignalType[l] = 0;
    }

    m_bRemovedPlayerID = 0;

    for (int m = 0; m < 6; m++) {
        m_pRemovedPlayerID[m] = 0;
    }

    m_bVersionControlShutdown = FALSE;
    m_dwSignalSecondsToTimeout = SIGNAL_SECONDSTOMPTIMEOUT;
    m_bPlayerShutdown = FALSE;
    m_bMultiplayerSessionShutdown = FALSE;
    m_bInReputationChange = FALSE;
    m_bInMessageSetDrawPoly = FALSE;
}

// 0x429720
CBaldurMessage::~CBaldurMessage()
{
}

// 0x4297C0
// The client's resource demand: asks the host for the named resource (its type
// and resref), then, when asked, waits for the reply and hands the payload to
// the reply processor (0x42A3F0).
BOOLEAN CBaldurMessage::DemandResourceFromServer(const CString& sResName, UINT nType, BOOLEAN bSendMessage, BOOLEAN bWaitForMessage, BOOLEAN bSaveToTemp)
{
    CString sHostName;
    BYTE* pByteMessage;
    DWORD dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    if (bSendMessage) {
        // {DWORD nType; char resref[]}: the resref's length is the packet's
        // remainder. The buffer is a fixed 0x1E bytes in the original; only the
        // type and the resref are sent.
        CString sResNameCopy(sResName);
        DWORD nLength = sResNameCopy.GetLength();

        dwSize = sizeof(UINT) + nLength;

        pByteMessage = CreateBuffer(0x1E);
        if (pByteMessage == NULL) {
            return FALSE;
        }

        *reinterpret_cast<UINT*>(pByteMessage) = nType;

        memcpy(pByteMessage + sizeof(UINT),
            sResNameCopy.GetBuffer(nLength),
            nLength);

        g_pChitin->cNetwork.SendSpecificMessage(sHostName,
            CNetwork::SEND_GUARANTEED,
            MSG_TYPE_RESOURCE,
            MSG_SUBTYPE_RESOURCE_DEMAND,
            pByteMessage,
            dwSize);

        DestroyBuffer(pByteMessage);
    }

    if (bWaitForMessage) {
        while (!g_pChitin->cNetwork.PeekSpecificMessage(sHostName,
                   MSG_TYPE_RESOURCE,
                   MSG_SUBTYPE_RESOURCE_DEMAND_REPLY)
            && g_pChitin->cNetwork.GetSessionOpen() == TRUE) {
            HandleBlockingMessages();

            g_pChitin->m_bDisplayStale = TRUE;
            SleepEx(60, FALSE);
        }

        if (!g_pChitin->cNetwork.GetSessionOpen()) {
            return FALSE;
        }

        pByteMessage = g_pChitin->cNetwork.FetchSpecificMessage(sHostName,
            MSG_TYPE_RESOURCE,
            MSG_SUBTYPE_RESOURCE_DEMAND_REPLY,
            dwSize);
        sub_42A3F0(pByteMessage, dwSize, bSaveToTemp);
        delete[] pByteMessage;
    }

    return TRUE;
}

// 0x42A3F0
// The demand's reply processor: the payload is {BYTE length; char
// resref[length]; DWORD nType; DWORD size; BYTE data[size]}; the data is
// written through the matching CRes type into the temp directory (bSaveToTemp)
// or the multiplayer save directory.
BOOLEAN CBaldurMessage::sub_42A3F0(BYTE* pData, DWORD dwSize, BOOLEAN bSaveToTemp)
{
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    BYTE nLength = pData[cnt];
    cnt += sizeof(BYTE);

    CString sResRef(reinterpret_cast<const char*>(pData + cnt), nLength);
    cnt += nLength;

    DWORD nType = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    DWORD nSize = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    BYTE* pBuffer = CreateBuffer(nSize);
    if (pBuffer == NULL) {
        return FALSE;
    }

    memcpy(pBuffer, pData + cnt, nSize);

    CString sFilePath;
    if (bSaveToTemp == TRUE) {
        sFilePath = g_pBaldurChitin->GetObjectGame()->m_sTempDir;
    } else {
        sFilePath = g_pBaldurChitin->GetObjectGame()->sub_5C0B30();
    }

    switch (nType) {
    case 1010: {
        CResHelper<CResArea, 1010> res;
        CResRef cResRef(sResRef);
        res.SetResRef(cResRef, TRUE, TRUE);
        res.GetRes()->Write(sFilePath, pBuffer, nSize);
        break;
    }
    case 1013: {
        CResHelper<CResGame, 1013> res;
        CResRef cResRef(sResRef);
        res.SetResRef(cResRef, TRUE, TRUE);
        res.GetRes()->Write(sFilePath, pBuffer, nSize);
        break;
    }
    case 1014: {
        CResHelper<CResStore, 1014> res;
        CResRef cResRef(sResRef);
        res.SetResRef(cResRef, TRUE, TRUE);
        res.GetRes()->Write(sFilePath, pBuffer, nSize);
        break;
    }
    case 1015: {
        CResHelper<CResWorldMap, 1015> res;
        CResRef cResRef(sResRef);
        res.SetResRef(cResRef, TRUE, TRUE);
        res.GetRes()->Write(sFilePath, pBuffer, nSize);
        break;
    }
    }

    DestroyBuffer(pBuffer);

    return TRUE;
}

// 0x429A90
BOOLEAN CBaldurMessage::OnResourceDemanded(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    CString sPlayerName;
    CResRef cResRef;
    CAreaFile areaFile;
    CGameFile gameFile;
    CWorldMapFile worldMapFile;
    CStoreFile storeFile;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    DWORD nType = *reinterpret_cast<DWORD*>(pByteMessage + CNetwork::SPEC_MSG_HEADER_LENGTH);
    // NOTE: The original copies the rest of the message into a fixed stack
    // buffer and builds the CString from it (0x429BDA); the length is
    // dwSize - header - sizeof(DWORD).
    CString sResName(reinterpret_cast<char*>(pByteMessage + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(DWORD)),
        dwSize - CNetwork::SPEC_MSG_HEADER_LENGTH - sizeof(DWORD));

    cResRef = CResRef(sResName);

    DWORD nSize;
    if (nType == 1010) { // CAreaFile
        areaFile.SetResRef(cResRef, TRUE, TRUE);
        nSize = areaFile.GetDataSize();
    } else if (nType == 1013) { // CGameFile
        gameFile.SetResRef(cResRef, TRUE, TRUE);
        nSize = gameFile.GetDataSize();
    } else if (nType == 1015) { // CWorldMapFile
        worldMapFile.SetResRef(cResRef, TRUE, TRUE);
        nSize = worldMapFile.GetDataSize();
    } else if (nType == 1014) { // CStoreFile
        g_pBaldurChitin->GetObjectGame()->DemandServerStore(cResRef, TRUE);
        storeFile.SetResRef(cResRef, TRUE, TRUE);
        nSize = storeFile.GetDataSize();
    } else {
        // NOTE: The original answers an unknown type with nType zero bytes
        // (the size field and the zeroed data); see the disassembly at
        // 0x42A064 and the buffer zeroing at 0x42A125.
        nSize = nType;
    }

    DWORD dwBufSize = sResName.GetLength() + nSize + 9;
    BYTE* pMessage = CreateBuffer(dwBufSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    // The original zeroes the whole buffer before filling it (0x42A125).
    memset(pMessage, 0, dwBufSize);

    DWORD nOffset = 0;
    pMessage[nOffset] = static_cast<BYTE>(sResName.GetLength());
    nOffset += 1;
    memcpy(pMessage + nOffset, static_cast<const char*>(sResName), sResName.GetLength());
    nOffset += sResName.GetLength();
    *reinterpret_cast<DWORD*>(pMessage + nOffset) = nType;
    nOffset += sizeof(DWORD);
    *reinterpret_cast<DWORD*>(pMessage + nOffset) = nSize;
    nOffset += sizeof(DWORD);

    if (nType == 1010) {
        memcpy(pMessage + nOffset, areaFile.GetData(), nSize);
    } else if (nType == 1013) {
        memcpy(pMessage + nOffset, gameFile.GetData(), nSize);
    } else if (nType == 1015) {
        memcpy(pMessage + nOffset, worldMapFile.GetData(), nSize);
    } else if (nType == 1014) {
        memcpy(pMessage + nOffset, storeFile.GetData(), nSize);
    }

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_RESOURCE,
        MSG_SUBTYPE_RESOURCE_DEMAND_REPLY,
        pMessage,
        dwBufSize);

    if (nType == 1010) {
        areaFile.ReleaseData();
    } else if (nType == 1013) {
        gameFile.ReleaseData();
    } else if (nType == 1015) {
        worldMapFile.ReleaseData();
    } else if (nType == 1014) {
        storeFile.ReleaseData();
    }

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42AA10
BOOLEAN CBaldurMessage::ResourceSuggestLoad(const CString& sResName, UINT nType, DWORD dwFlags)
{
    CString sCopyResName;
    BYTE* pByteMessage;
    DWORD dwSize;

    // A real provider is required, not just a session (0x42AA35): the null
    // provider answers FALSE before anything is built.
    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL) {
        return FALSE;
    }

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // NOTE: The original also requires the multiplayer screen's startup flag
    // to be clear (CBaldurChitin + 0x1C90, + 0x488). ADR 0002 removed that
    // screen and the flag is never set in single player, so the session tests
    // are kept alone (the same omission as CBaldurChitin 0x5AC430).

    sCopyResName = sResName;

    dwSize = sizeof(UINT)
        + sizeof(DWORD)
        + sCopyResName.GetLength();

    // The original reserves 0x1E bytes whatever the resref length
    // (0x42AA77); the resref is at most 8, so at most 16 are used.
    pByteMessage = CreateBuffer(0x1E);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    DWORD cnt = 0;

    *reinterpret_cast<UINT*>(pByteMessage + cnt) = nType;
    cnt += sizeof(UINT);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = dwFlags;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt,
        sCopyResName.GetBuffer(sCopyResName.GetLength()),
        sCopyResName.GetLength());

    g_pChitin->cNetwork.SendSpecificMessage(CString(""), // re-lint: disable RE002 (char-based CString in this tree; no _T in the tree)
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_RESOURCE,
        MSG_SUBTYPE_RESOURCE_SUGGEST,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x42ABA0
// The server's resource suggestion: a client is told to load an area. The
// payload after the 3-byte spec header is {UINT nType; DWORD dwFlags; char
// sResRef[]}; only type 1010 (CAreaFile) acts, and dwFlags carries the travel
// screen image in its low byte and the progress-bar request in bit 8, exactly
// as ResourceSuggestLoad (0x42AA10) packs it. field_4BD4 suppresses the queued
// messages while the area loads.
//
// NOTE: The original also declares two CResHelper locals that are born dead
// here (their refcounted ctor/dtor run, nothing else); the port omits them as
// they have no observable effect.
BOOLEAN CBaldurMessage::OnResourceSuggest(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;

    // The client's receive: a session, but no hosting requirement.
    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    UINT nType = *reinterpret_cast<UINT*>(pData + cnt);
    cnt += sizeof(UINT);

    DWORD dwFlags = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    // The original copies the payload remainder into a fixed stack buffer
    // unchecked; bound the resref copy to 8 bytes here (P4-10).
    DWORD nLength = dwSize > cnt ? dwSize - cnt : 0;
    if (nLength > RESREF_SIZE) {
        nLength = RESREF_SIZE;
    }
    CString sResName(reinterpret_cast<char*>(pData + cnt), nLength);

    if (nType == 1010) { // CAreaFile
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

        pGame->field_4BD4 = 1;
        pGame->LoadArea(sResName,
            static_cast<BYTE>(dwFlags),
            ((dwFlags >> 8) & 1) != 0,
            FALSE);
        pGame->field_4BD4 = 0;
    }

    return TRUE;
}

// 0x42ADF0
// The host's resource hand-off: a client sends one resource's records and the
// host writes them into the game's temp directory through the matching CRes
// type. The payload after the 3-byte spec header is {BYTE nLength; char
// sResRef[nLength]; UINT nType; DWORD nSize; BYTE data[nSize]}. Only the world
// map (1015) and store (1014) records are written; every other type is accepted
// and dropped. 0x43E190, the out-of-line CResHelper<CResStore,1014>::SetResRef
// (survey row 57), is the same template method the world-map arm uses
// (src/CRes.h), so the store arm calls SetResRef like the world-map arm.
BOOLEAN CBaldurMessage::OnResourceRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    // The host's receive: session open and hosting.
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    BYTE nLength = pData[cnt];
    cnt += sizeof(BYTE);

    // The original copies the wire length into a fixed stack buffer
    // unchecked; bound the resref copy to 8 bytes here (P4-10) while the
    // cursor still advances by the wire length.
    BYTE nCopyLength = nLength < RESREF_SIZE ? nLength : RESREF_SIZE;
    CString sResName(reinterpret_cast<char*>(pData + cnt), nCopyLength);
    cnt += nLength;

    UINT nType = *reinterpret_cast<UINT*>(pData + cnt);
    cnt += sizeof(UINT);

    DWORD nSize = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    BYTE* pBuffer = CreateBuffer(nSize);
    if (pBuffer == NULL) {
        return FALSE;
    }

    memcpy(pBuffer, pData + cnt, nSize);

    if (nType == 1015) { // CResWorldMap
        CResHelper<CResWorldMap, 1015> res;
        CResRef cResRef(sResName);
        res.SetResRef(cResRef, TRUE, TRUE);
        res.GetRes()->Write(g_pBaldurChitin->GetObjectGame()->m_sTempDir, pBuffer, nSize);
    } else if (nType == 1014) { // CResStore
        CResHelper<CResStore, 1014> res;
        CResRef cResRef(sResName);
        res.SetResRef(cResRef, TRUE, TRUE);
        res.GetRes()->Write(g_pBaldurChitin->GetObjectGame()->m_sTempDir, pBuffer, nSize);
    }

    DestroyBuffer(pBuffer);

    return TRUE;
}

// 0x42B1F0
BOOL CBaldurMessage::OnSettingsFullDemanded(INT nMsgFrom)
{
    CString sPlayerName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);
    SendFullSettingsToClients(sPlayerName);

    return TRUE;
}

// 0x42B2B0
BOOL CBaldurMessage::SendFullSettingsToClients(const CString& sPlayerName)
{
    BYTE* pMessage;
    DWORD dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    CMultiplayerSettings* pSettings = g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings();

    dwSize = pSettings->GetDataSize();
    pSettings->Marshal(&pMessage, &dwSize);

    if (sPlayerName != "") {
        g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
            CNetwork::SEND_GUARANTEED,
            MSG_TYPE_MPSETTINGS,
            MSG_SUBTYPE_MPSETTINGS_FULLSET,
            pMessage,
            dwSize);
    } else {
        g_pChitin->cNetwork.SendSpecificMessage(CString(""),
            CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED | CNetwork::SEND_JOINING_PLAYERS,
            MSG_TYPE_MPSETTINGS,
            MSG_SUBTYPE_MPSETTINGS_FULLSET,
            pMessage,
            dwSize);
    }

    delete[] pMessage;

    return TRUE;
}

// 0x42B420
BOOL CBaldurMessage::OnSettingsFullSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    if (nMsgFrom != g_pChitin->cNetwork.FindPlayerLocationByID(g_pChitin->cNetwork.GetHostPlayerID(), FALSE)) {
        return FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->Unmarshal(pMessage, dwSize);

    return TRUE;
}

// 0x42B490
BOOL CBaldurMessage::SendPermissionToServer(const CString& sPlayerName, INT nPermission, BOOLEAN bValue)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    PLAYER_ID playerID;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    playerID = g_pChitin->cNetwork.FindPlayerIDByName(sPlayerName, FALSE);

    dwSize = sizeof(PLAYER_ID)
        + sizeof(INT)
        + sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<PLAYER_ID*>(pMessage + nMsgPtr) = playerID;
    nMsgPtr += sizeof(PLAYER_ID);

    *reinterpret_cast<INT*>(pMessage + nMsgPtr) = nPermission;
    nMsgPtr += sizeof(INT);

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bValue;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_PERMISSION,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    // 0x42B490: every path exits at 0x42b5ab and the exe returns FALSE on
    // all of them (xor eax,eax at 0x42b5c1 before ret 0xc) -- the send
    // path included.  Our send path returned TRUE; the only caller ignores
    // the result, so match the exe.
    return FALSE;
}

// 0x42B5E0
BOOL CBaldurMessage::OnSettingsPermissionSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    PLAYER_ID playerID;
    INT nPlayerToFind;
    INT nPermission;
    BOOLEAN bValue;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        if (!g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::LEADER)) {
            return FALSE;
        }
    } else {
        if (nMsgFrom != g_pChitin->cNetwork.FindPlayerLocationByID(g_pChitin->cNetwork.GetHostPlayerID(), FALSE)) {
            return FALSE;
        }
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    if (dwSize != nMsgPtr + sizeof(PLAYER_ID) + sizeof(INT) + sizeof(BOOLEAN)) {
        return FALSE;
    }

    playerID = *reinterpret_cast<PLAYER_ID*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(PLAYER_ID);

    nPermission = *reinterpret_cast<INT*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(INT);

    bValue = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    if (playerID != 0) {
        nPlayerToFind = g_pChitin->cNetwork.FindPlayerLocationByID(playerID, FALSE);
    } else {
        nPlayerToFind = -1;
    }

    // 0x42b6ab: the exe compares the payload playerID against
    // m_idLocalPlayer, not the FindPlayerLocationByID result --
    // a self-target message fires the local SetSinglePermission even
    // when the player's id and location index differ.
    if (playerID == g_pChitin->cNetwork.m_idLocalPlayer) {
        g_pBaldurChitin->GetObjectGame()->m_singlePlayerPermissions.SetSinglePermission(nPermission, bValue);
    }

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetPermission(nPlayerToFind,
        nPermission,
        bValue,
        TRUE);

    return TRUE;
}

// 0x42B700
BOOLEAN CBaldurMessage::SendPlayerReadyToServer(PLAYER_ID idPlayer, BOOLEAN bValue)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(PLAYER_ID) + sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<PLAYER_ID*>(pMessage + nMsgPtr) = idPlayer;
    nMsgPtr += sizeof(PLAYER_ID);

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bValue;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_PLAYER_READY,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42B850
BOOLEAN CBaldurMessage::OnSettingsPlayerReadySet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    PLAYER_ID playerID;
    BOOLEAN bValue;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    if (dwSize != nMsgPtr + sizeof(PLAYER_ID) + sizeof(BOOLEAN)) {
        return FALSE;
    }

    playerID = *reinterpret_cast<PLAYER_ID*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(PLAYER_ID);

    bValue = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetPlayerReady(playerID,
        bValue,
        TRUE);

    return TRUE;
}

// 0x42B8B0
BOOL CBaldurMessage::SendCharacterControlToServer(CString& sPlayerName, INT nCharacterSlot, BOOLEAN bFlush, BOOLEAN bCharacterUpdate)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    PLAYER_ID playerID;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    if (sPlayerName != "") {
        playerID = g_pChitin->cNetwork.FindPlayerIDByName(sPlayerName, FALSE);
    } else {
        playerID = 0;
    }

    dwSize = sizeof(INT)
        + sizeof(PLAYER_ID)
        + sizeof(BOOLEAN)
        + sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<INT*>(pMessage + nMsgPtr) = nCharacterSlot;
    nMsgPtr += sizeof(INT);

    *reinterpret_cast<PLAYER_ID*>(pMessage + nMsgPtr) = playerID;
    nMsgPtr += sizeof(PLAYER_ID);

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bFlush;
    nMsgPtr += sizeof(BOOLEAN);

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bCharacterUpdate;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_CHAR_CONTROL,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42BA40
BOOL CBaldurMessage::OnSettingsCharacterControlSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    PLAYER_ID playerID;
    INT nPlayerToFind;
    INT nCharacterSlot;
    BOOLEAN bFlush;
    BOOLEAN bCharacterUpdate;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        if (!g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::LEADER)) {
            return FALSE;
        }
    } else {
        if (nMsgFrom != g_pChitin->cNetwork.FindPlayerLocationByID(g_pChitin->cNetwork.GetHostPlayerID(), FALSE)) {
            return FALSE;
        }
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    if (dwSize != nMsgPtr + sizeof(INT) + sizeof(PLAYER_ID) + sizeof(BOOLEAN) + sizeof(BOOLEAN)) {
        return FALSE;
    }

    nCharacterSlot = *reinterpret_cast<INT*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(INT);

    playerID = *reinterpret_cast<PLAYER_ID*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(PLAYER_ID);

    bFlush = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    bCharacterUpdate = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    nPlayerToFind = g_pChitin->cNetwork.FindPlayerLocationByID(playerID, FALSE);
    if (playerID != 0 && nPlayerToFind != -1) {
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetCharacterControlledByPlayer(nCharacterSlot,
            nPlayerToFind,
            bFlush,
            bCharacterUpdate);
    } else {
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetCharacterControlledByPlayer(nCharacterSlot,
            -1,
            bFlush,
            bCharacterUpdate);
    }

    SendFullSettingsToClients(CString(""));

    return TRUE;
}

// 0x42BC00
BOOL CBaldurMessage::SendCharacterReadyToServer(INT nCharacterSlot, BOOLEAN bCharacterReady)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(INT) + sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<INT*>(pMessage + nMsgPtr) = nCharacterSlot;
    nMsgPtr += sizeof(INT);

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bCharacterReady;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_CHAR_READY,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42BD50
BOOL CBaldurMessage::OnSettingsCharacterReadySet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    INT nCharacterSlot;
    BOOLEAN bValue;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (!g_pChitin->cNetwork.GetSessionHosting()) {
        if (nMsgFrom != g_pChitin->cNetwork.FindPlayerLocationByID(g_pChitin->cNetwork.GetHostPlayerID(), FALSE)) {
            return FALSE;
        }
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    if (dwSize != nMsgPtr + sizeof(INT) + sizeof(BOOLEAN)) {
        return FALSE;
    }

    nCharacterSlot = *reinterpret_cast<INT*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(INT);

    bValue = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    if (g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetCharacterControlledByPlayer(nCharacterSlot) != nMsgFrom) {
        return FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetCharacterReady(nCharacterSlot,
        bValue,
        TRUE);

    SendFullSettingsToClients(CString(""));

    return TRUE;
}

// 0x42BEB0
BOOL CBaldurMessage::SendGoreRequirementToServer(DWORD nGore, DWORD nGoreOption)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(DWORD) + sizeof(DWORD);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<DWORD*>(pMessage + nMsgPtr) = nGore;
    nMsgPtr += sizeof(DWORD);

    *reinterpret_cast<DWORD*>(pMessage + nMsgPtr) = nGoreOption;
    nMsgPtr += sizeof(DWORD);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_GORE_LEVEL,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42C000
BOOL CBaldurMessage::OnSettingsGoreRequirement(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    DWORD nMsgPtr;
    DWORD nClientGore;
    DWORD nClientGoreOption;
    BOOLEAN bModifiedGore = FALSE; // exe 0x42c025 xor bl,bl inits the flag

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    nClientGore = *reinterpret_cast<DWORD*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(DWORD);

    nClientGoreOption = *reinterpret_cast<DWORD*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    DWORD nServerGoreOption = g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nGoreOption;
    DWORD nServerGore = g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nGore;

    if (nClientGoreOption < nServerGoreOption) {
        g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nGoreOption = nClientGoreOption;
        bModifiedGore = TRUE;
    }

    if (nClientGore < nServerGore) {
        g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nGore = nClientGore;
        bModifiedGore = TRUE;
    }

    if (bModifiedGore) {
        SendFullSettingsToClients(CString(""));
    }

    return TRUE;
}

// 0x42C0E0
BOOL CBaldurMessage::SendImportingOptionToServer(BYTE nImportingBitField)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(BYTE);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<BYTE*>(pMessage + nMsgPtr) = nImportingBitField;
    nMsgPtr += sizeof(BYTE);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_IMPORTING,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42C230
BOOL CBaldurMessage::OnSettingsImportingOptionSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    BYTE nValue;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // exe 0x42C274: not-hosting branches to the FindPlayerLocationByID check
    // (0x42C2B2-0x42C2DA); hosting falls through to GetPermission only and a
    // granted permission jumps straight to the size guard (0x42C29C -> 0x42C2F0).
    // The two checks are exclusive alternatives, not nested.
    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        if (!g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::LEADER)) {
            return FALSE;
        }
    } else {
        if (nMsgFrom != g_pChitin->cNetwork.FindPlayerLocationByID(g_pChitin->cNetwork.GetHostPlayerID(), FALSE)) {
            return FALSE;
        }
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    if (dwSize != nMsgPtr + sizeof(BYTE)) {
        return FALSE;
    }

    nValue = *reinterpret_cast<BYTE*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BYTE);

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetImportingCharacterOption(nValue);

    SendFullSettingsToClients(CString(""));

    return TRUE;
}

// 0x42C390
BOOL CBaldurMessage::SendRestrictStoreOptionToServer(BOOLEAN bRestrictStore)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bRestrictStore;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_RESTRICT_STORE,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42C4E0
BOOL CBaldurMessage::OnSettingsRestrictStoreOptionSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    BOOLEAN bValue;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // exe 0x42C524: not-hosting branches to the FindPlayerLocationByID check
    // (0x42C562-0x42C58A); hosting falls through to GetPermission only and a
    // granted permission jumps straight to the size guard
    // (0x42C54C -> 0x42C5A0).  The two checks are exclusive alternatives,
    // not nested.
    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        if (!g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::LEADER)) {
            return FALSE;
        }
    } else {
        if (nMsgFrom != g_pChitin->cNetwork.FindPlayerLocationByID(g_pChitin->cNetwork.GetHostPlayerID(), FALSE)) {
            return FALSE;
        }
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    if (dwSize != nMsgPtr + sizeof(BOOLEAN)) {
        return FALSE;
    }

    bValue = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetRestrictStoreOption(bValue);

    SendFullSettingsToClients(CString(""));

    return TRUE;
}

// 0x42C640
BOOL CBaldurMessage::SendJoinRequestOptionToServer(BOOLEAN bListenToJoin)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bListenToJoin;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_LISTEN_JOIN,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42C790
BOOL CBaldurMessage::OnSettingsJoinRequestOptionSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    BOOLEAN bValue;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // exe 0x42C7D4: not-hosting branches to the FindPlayerLocationByID check
    // (0x42C812-0x42C83A); hosting falls through to GetPermission only and a
    // granted permission jumps straight to the size guard
    // (0x42C7FC -> 0x42C850).  The two checks are exclusive alternatives,
    // not nested.
    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        if (!g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::LEADER)) {
            return FALSE;
        }
    } else {
        if (nMsgFrom != g_pChitin->cNetwork.FindPlayerLocationByID(g_pChitin->cNetwork.GetHostPlayerID(), FALSE)) {
            return FALSE;
        }
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    if (dwSize != nMsgPtr + sizeof(BOOLEAN)) {
        return FALSE;
    }

    bValue = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetListenToJoinOption(bValue, TRUE);

    SendFullSettingsToClients(CString(""));

    return TRUE;
}

// 0x42C8F0
BOOLEAN CBaldurMessage::SendCharacterSlotStatusToServer(SHORT nCharacterSlot, BYTE nStatus)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(SHORT) + sizeof(BYTE);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<SHORT*>(pMessage + nMsgPtr) = nCharacterSlot;
    nMsgPtr += sizeof(SHORT);

    *reinterpret_cast<BYTE*>(pMessage + nMsgPtr) = nStatus;
    nMsgPtr += sizeof(BYTE);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_SLOT_STATUS,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42CA40
BOOLEAN CBaldurMessage::OnSettingsCharacterSlotStatus(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    SHORT nCharacterSlot;
    BYTE nStatus;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    if (dwSize != nMsgPtr + sizeof(SHORT) + sizeof(BYTE)) {
        return FALSE;
    }

    nCharacterSlot = *reinterpret_cast<SHORT*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(SHORT);

    nStatus = *reinterpret_cast<BYTE*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BYTE);

    if (g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetCharacterControlledByPlayer(nCharacterSlot) != nMsgFrom) {
        return FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SignalCharacterStatus(nCharacterSlot,
        nStatus,
        FALSE,
        TRUE);

    return TRUE;
}

// 0x42CAD0
BOOLEAN CBaldurMessage::SendArbitrationLockRequestToServer(BOOLEAN bLockValue)
{
    CString sHostName;
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bLockValue;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_LOCK_REQUEST,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42CC20
BOOLEAN CBaldurMessage::OnSettingsArbitrationLockRequest(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    BOOLEAN bLockValue;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    bLockValue = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    if (g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::LEADER)) {
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetArbitrationLockStatus(bLockValue, 0);
    }

    return TRUE;
}

// 0x42CCA0
BOOLEAN CBaldurMessage::SendArbitrationLockStatus(BOOLEAN bStatus, unsigned char a2)
{
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN) + sizeof(unsigned char);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bStatus;
    nMsgPtr += sizeof(BOOLEAN);

    *reinterpret_cast<unsigned char*>(pMessage + nMsgPtr) = a2;
    nMsgPtr += sizeof(unsigned char);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_LOCK_STATUS,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42CDA0
BOOLEAN CBaldurMessage::OnSettingsArbitrationLockStatus(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    BOOLEAN bStatus;
    unsigned char v1;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    if (dwSize != static_cast<DWORD>(CNetwork::SPEC_MSG_HEADER_LENGTH + 2)) {
        return FALSE;
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    bStatus = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    v1 = *reinterpret_cast<unsigned char*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(unsigned char);

    if (g_pChitin->cNetwork.GetHostPlayerID() != g_pChitin->cNetwork.GetPlayerID(nMsgFrom)) {
        return FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetArbitrationLockStatus(bStatus, v1);

    if (bStatus == TRUE) {
        if (g_pBaldurChitin->GetActiveEngine() != g_pBaldurChitin->m_pEngineLoad
            && g_pBaldurChitin->GetActiveEngine() != g_pBaldurChitin->m_pEngineCreateChar
            && g_pBaldurChitin->GetActiveEngine() != g_pBaldurChitin->m_pEngineConnection) {
            g_pBaldurChitin->GetObjectGame()->SetTempCursor(4);
        }
    }

    return TRUE;
}

// 0x42CEF0
BOOLEAN CBaldurMessage::SendArbitrationLockAllowInput(BOOLEAN bAllowInput)
{
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) = bAllowInput;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_LOCK_ALLOW_INPUT,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42CFF0
BOOLEAN CBaldurMessage::OnSettingsArbitrationLockAllowInput(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    BOOLEAN bStatus;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    bStatus = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    if (g_pChitin->cNetwork.GetHostPlayerID() != g_pChitin->cNetwork.GetPlayerID(nMsgFrom)) {
        return FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetArbitrationLockAllowInput(bStatus);

    return TRUE;
}

// 0x42D070
BOOLEAN CBaldurMessage::KickPlayerRequest(const CString& sPlayerName)
{
    DWORD dwSize;
    BYTE* pMessage;
    INT nMsgPtr;
    CString sHostName;
    CString sCopyPlayerName;

    // NOTE: Uninline.
    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "" || sHostName == sPlayerName) {
        return FALSE;
    }

    dwSize = sPlayerName.GetLength() + sizeof(BYTE);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    // FIXME: Always true.
    if (dwSize != 0) {
        memset(pMessage, 0, dwSize);
    }

    nMsgPtr = 0;

    *reinterpret_cast<BYTE*>(pMessage + nMsgPtr) = sPlayerName.GetLength();
    nMsgPtr += sizeof(BYTE);

    sCopyPlayerName = sPlayerName;
    memcpy(pMessage + nMsgPtr,
        sCopyPlayerName.GetBuffer(sCopyPlayerName.GetLength()),
        sCopyPlayerName.GetLength());

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        if (g_pChitin->cNetwork.FindPlayerLocationByName(sPlayerName, FALSE) == -1) {
            // FIXME: Leaking `pMessage`.
            return FALSE;
        }

        PLAYER_ID playerID = g_pChitin->cNetwork.FindPlayerIDByName(sPlayerName, FALSE);

        KickPlayerServerSupport(sPlayerName);
        g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
            CNetwork::SEND_GUARANTEED,
            CBaldurMessage::MSG_TYPE_KICK_PLAYER,
            CBaldurMessage::MSG_SUBTYPE_KICK_PLAYER_HOOFED_OUT,
            NULL,
            0);

        SleepEx(500, FALSE);

        if (playerID != 0) {
            g_pChitin->cNetwork.KickPlayer(playerID, TRUE);
        }
    } else {
        g_pChitin->cNetwork.SendSpecificMessage(sHostName,
            CNetwork::SEND_GUARANTEED,
            CBaldurMessage::MSG_TYPE_KICK_PLAYER,
            CBaldurMessage::MSG_SUBTYPE_KICK_PLAYER_REQUEST,
            pMessage,
            dwSize);
    }

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42D310
BOOL CBaldurMessage::OnKickPlayerRequest(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()
        || !g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::LEADER)) {
        return FALSE;
    }

    INT nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    BYTE nNameLength = *reinterpret_cast<BYTE*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BYTE);

    char szPlayerName[32] = { 0 };
    memcpy(szPlayerName, pMessage + nMsgPtr, nNameLength);

    CString sPlayerName(szPlayerName, nNameLength);

    if (g_pChitin->cNetwork.FindPlayerLocationByName(sPlayerName, FALSE) == -1
        || g_pChitin->cNetwork.FindPlayerIDByName(sPlayerName, FALSE) == g_pChitin->cNetwork.m_idLocalPlayer) {
        return FALSE;
    }

    PLAYER_ID playerID = g_pChitin->cNetwork.FindPlayerIDByName(sPlayerName, FALSE);

    KickPlayerServerSupport(sPlayerName);
    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        CBaldurMessage::MSG_TYPE_KICK_PLAYER,
        CBaldurMessage::MSG_SUBTYPE_KICK_PLAYER_HOOFED_OUT,
        NULL,
        0);

    SleepEx(500, FALSE);

    if (playerID != 0) {
        g_pChitin->cNetwork.KickPlayer(playerID, TRUE);
    }

    return TRUE;
}

// 0x42D4E0
void CBaldurMessage::KickPlayerServerSupport(const CString& sPlayerName)
{
    DWORD dwSize;
    BYTE* pMessage;
    CString sSendTo;

    PLAYER_ID idToKick = g_pChitin->cNetwork.FindPlayerIDByName(sPlayerName, FALSE);
    if (idToKick != 0) {
        dwSize = sizeof(PLAYER_ID);
        pMessage = CreateBuffer(dwSize);
        if (pMessage != NULL) {
            *reinterpret_cast<PLAYER_ID*>(pMessage) = idToKick;

            for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
                PLAYER_ID playerID = g_pChitin->cNetwork.GetPlayerID(nPlayer);
                if (playerID != 0
                    && playerID != g_pChitin->cNetwork.m_idLocalPlayer
                    && playerID != idToKick) {
                    g_pChitin->cNetwork.GetPlayerName(nPlayer, sSendTo);
                    g_pChitin->cNetwork.SendSpecificMessage(sSendTo,
                        CNetwork::SEND_GUARANTEED,
                        CBaldurMessage::MSG_TYPE_KICK_PLAYER,
                        CBaldurMessage::MSG_SUBTYPE_KICK_PLAYER_SERVER_SUPPORT,
                        pMessage,
                        dwSize);
                }
            }

            DestroyBuffer(pMessage);
        }
    }
}

// 0x42D600
BOOLEAN CBaldurMessage::OnKickPlayerServerSupport(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.GetPlayerID(nMsgFrom) != g_pChitin->cNetwork.GetHostPlayerID()) {
        return FALSE;
    }

    PLAYER_ID playerID = *reinterpret_cast<PLAYER_ID*>(pMessage + CNetwork::SPEC_MSG_HEADER_LENGTH);
    g_pChitin->cNetwork.KickPlayer(playerID, TRUE);

    return TRUE;
}

// 0x42D670
BOOL CBaldurMessage::OnKickPlayerHoofedOut(INT nMsgFrom)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.GetPlayerID(nMsgFrom) != g_pChitin->cNetwork.GetHostPlayerID()) {
        return FALSE;
    }

    g_pChitin->cNetwork.OnCloseSession();

    return TRUE;
}

// 0x42D6E0
BOOL CBaldurMessage::AddDroppedPlayer(PLAYER_ID playerID)
{
    CSingleLock lock(&field_9A, FALSE);
    lock.Lock(INFINITE);

    // NOTE: Original code is slightly different but does the same thing.
    for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
        if (m_pRemovedPlayerID[nPlayer] == 0) {
            m_pRemovedPlayerID[nPlayer] = playerID;
            m_bRemovedPlayerID = TRUE;
            break;
        }
    }

    lock.Unlock();

    return TRUE;
}

// 0x42D7A0
BOOL CBaldurMessage::PurgeDroppedPlayers()
{
    CSingleLock lock(&field_9A, FALSE);

    if (m_bRemovedPlayerID == TRUE) {
        lock.Lock(INFINITE);

        for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
            if (m_pRemovedPlayerID[nPlayer] != 0) {
                g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->RemovePlayer(m_pRemovedPlayerID[nPlayer]);
                m_pRemovedPlayerID[nPlayer] = 0;
            }
        }

        m_bRemovedPlayerID = FALSE;

        lock.Unlock();
    }

    return TRUE;
}

// 0x42D860
void CBaldurMessage::UpdateDemandCharacters(BOOLEAN bUpdateAllCharacters, INT nUpdatedCharacterSlot, BOOLEAN bProgressBarInPlace)
{
    CString sPlayerName;

    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return;
    }

    INT nFirst;
    INT nLast;
    if (bUpdateAllCharacters == TRUE) {
        nFirst = 0;
        nLast = 5;
    } else {
        nFirst = nUpdatedCharacterSlot;
        nLast = nUpdatedCharacterSlot;
    }

    // The original keeps this flag in the first argument's stack slot and
    // clears it before the loop; the first demanded (remote) slot sets it, so
    // an update-all also raises the waiting bar for its first remote
    // character. The end-of-function cleanup runs only when this flag and
    // `bProgressBarInPlace` are both set.
    BOOLEAN bManageProgressBar = FALSE;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    for (INT nSlot = nFirst; nSlot <= nLast; nSlot++) {
        LONG nCharacterId = static_cast<SHORT>(nSlot) < 6
            ? pGame->m_characters[static_cast<SHORT>(nSlot)]
            : CGameObjectArray::INVALID_INDEX;

        CGameSprite* pSprite;
        BYTE rc;
        do {
            rc = pGame->GetObjectArray()->GetDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pSprite),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);

            INT nControlledBy = pGame->GetMultiplayerSettings()->GetCharacterControlledByPlayer(nSlot);
            // NOTE: The exe compares the low bytes (0x42D9B4/0x42D9C8).
            if (static_cast<BYTE>(nControlledBy) != static_cast<BYTE>(g_pChitin->cNetwork.m_nLocalPlayer)) {
                if (bManageProgressBar == FALSE) {
                    if (bProgressBarInPlace == TRUE
                        && g_pChitin->cNetwork.m_nServiceProvider != CNetwork::SERV_PROV_NULL) {
                        g_pChitin->cProgressBar.m_nWaitingReason = 19714;
                        g_pChitin->cProgressBar.m_bWaiting = TRUE;
                    }
                    bManageProgressBar = TRUE;
                }

                // Ask the character's controller for an update and wait for
                // its reply, pumping the blocking messages while waiting.
                g_pChitin->cNetwork.GetPlayerName(nControlledBy, sPlayerName);
                DemandCharacterSlotUpdate(static_cast<SHORT>(nSlot), static_cast<SHORT>(nControlledBy));

                while (!g_pChitin->cNetwork.PeekSpecificMessage(sPlayerName,
                    MSG_TYPE_PLAYERCHAR,
                    MSG_SUBTYPE_PLAYERCHAR_UPDATE_REPLY)) {
                    // NOTE: The exe compares the connection-state byte with 1
                    // (0x42DAC4; bl is set to 1 at 0x42D8C2 and never
                    // reassigned), not with zero — any state other than
                    // "established" leaves the wait and skips the reply fetch.
                    // Every connection-state test below the top-of-function
                    // early return (compare-with-1 at 0x42DA56, 0x42DAC4,
                    // 0x42DB25, 0x42DBA7 and 0x42DC15; the top gate itself
                    // is a zero test at 0x42D88B) uses this same form.
                    if (g_pChitin->cNetwork.m_bConnectionEstablished != TRUE) {
                        break;
                    }

                    if (g_pChitin->cNetwork.GetPlayerID(nControlledBy) == 0) {
                        break;
                    }

                    g_pBaldurChitin->GetBaldurMessage()->HandleBlockingMessages();

                    g_pChitin->m_bDisplayStale = TRUE;
                    SleepEx(60, FALSE);
                }

                BOOLEAN bReplied = FALSE;
                if (g_pChitin->cNetwork.m_bConnectionEstablished == TRUE
                    && g_pChitin->cNetwork.GetPlayerID(nControlledBy) != 0) {
                    DWORD dwSize;
                    BYTE* pMessage = g_pChitin->cNetwork.FetchSpecificMessage(sPlayerName,
                        MSG_TYPE_PLAYERCHAR,
                        MSG_SUBTYPE_PLAYERCHAR_UPDATE_REPLY,
                        dwSize);
                    OnUpdateCharacterSlotReply(nControlledBy, pMessage, dwSize);
                    bReplied = TRUE;
                }

                // The controller answered or disconnected; if it did not
                // answer, ask the host for the same character. The original
                // skips this when the controller's reply was fetched.
                if (bReplied == FALSE
                    && g_pChitin->cNetwork.m_bIsHost != TRUE
                    && g_pChitin->cNetwork.m_bConnectionEstablished == TRUE
                    && static_cast<BYTE>(g_pChitin->cNetwork.m_nHostPlayer) != static_cast<BYTE>(nControlledBy)) {
                    INT nHostPlayer = g_pChitin->cNetwork.m_nHostPlayer;

                    g_pChitin->cNetwork.GetPlayerName(nHostPlayer, sPlayerName);
                    DemandCharacterSlotUpdate(static_cast<SHORT>(nSlot), static_cast<SHORT>(nHostPlayer));

                    while (!g_pChitin->cNetwork.PeekSpecificMessage(sPlayerName,
                        MSG_TYPE_PLAYERCHAR,
                        MSG_SUBTYPE_PLAYERCHAR_UPDATE_REPLY)) {
                        if (g_pChitin->cNetwork.m_bConnectionEstablished != TRUE) {
                            break;
                        }

                        if (g_pChitin->cNetwork.GetPlayerID(nHostPlayer) == 0) {
                            break;
                        }

                        g_pBaldurChitin->GetBaldurMessage()->HandleBlockingMessages();

                        g_pChitin->m_bDisplayStale = TRUE;
                        SleepEx(60, FALSE);
                    }

                    if (g_pChitin->cNetwork.m_bConnectionEstablished == TRUE
                        && g_pChitin->cNetwork.GetPlayerID(nHostPlayer) != 0) {
                        DWORD dwSize;
                        BYTE* pMessage = g_pChitin->cNetwork.FetchSpecificMessage(sPlayerName,
                            MSG_TYPE_PLAYERCHAR,
                            MSG_SUBTYPE_PLAYERCHAR_UPDATE_REPLY,
                            dwSize);
                        OnUpdateCharacterSlotReply(nHostPlayer, pMessage, dwSize);
                    }
                }
            }
        }

        if (bProgressBarInPlace == TRUE) {
            // NOTE: The DWORD at 0x8518A8 (500000).
            g_pChitin->cProgressBar.m_nActionProgress += 500000;
        }
    }

    if (bManageProgressBar == TRUE && bProgressBarInPlace == TRUE) {
        g_pChitin->cProgressBar.m_bWaiting = FALSE;
        g_pBaldurChitin->m_cCachingStatus.InvalidateScreen();
    }
}

// 0x42DCF0
void CBaldurMessage::BroadcastUpdateCharacterSlot(BOOLEAN bUpdateAllCharacters, INT nUpdatedCharacterSlot, BOOLEAN bProgressBarInPlace)
{
    // NOTE: Unused.
    CString sUnused;

    BOOLEAN bSent = FALSE;

    // In single player too: the game runs as the host of an open session.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return;
    }

    INT nFirst;
    INT nLast;
    if (bUpdateAllCharacters == TRUE) {
        nFirst = 0;
        nLast = 5;
    } else {
        nFirst = nUpdatedCharacterSlot;
        nLast = nUpdatedCharacterSlot;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    for (INT nSlot = nFirst; nSlot <= nLast; nSlot++) {
        LONG nCharacterId = static_cast<SHORT>(nSlot) < 6
            ? pGame->m_characters[static_cast<SHORT>(nSlot)]
            : CGameObjectArray::INVALID_INDEX;

        CGameSprite* pSprite;
        BYTE rc;
        do {
            rc = pGame->GetObjectArray()->GetDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pSprite),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            BOOLEAN bLocal = g_pChitin->cNetwork.m_nServiceProvider == 0
                ? TRUE
                : g_pChitin->cNetwork.m_idLocalPlayer == pSprite->m_remotePlayerID;

            // The character gets its visual effects and its effect list
            // redone at its next AI update.
            pSprite->m_bForceVisualEffects = TRUE;
            pSprite->field_562C = TRUE;

            pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);

            if (bLocal == TRUE || g_pChitin->cNetwork.m_bIsHost == TRUE) {
                if (!bSent) {
                    if (bProgressBarInPlace == TRUE
                        && g_pChitin->cNetwork.m_nServiceProvider != CNetwork::SERV_PROV_NULL) {
                        g_pChitin->cProgressBar.m_nWaitingReason = 19715;
                        g_pChitin->cProgressBar.m_bWaiting = TRUE;
                    }
                    bSent = TRUE;
                }

                // NOTE: The original then marshals the character and sends
                // it to the other players (0x42E1B0); single player only
                // (docs/adr/0002-single-player-only.md), so not ported.
            }
        }

        if (bProgressBarInPlace == TRUE) {
            // NOTE: The DWORD at 0x8518A8 (500000).
            g_pChitin->cProgressBar.m_nActionProgress += 500000;
        }
    }

    if (bSent == TRUE && bProgressBarInPlace == TRUE) {
        g_pChitin->cProgressBar.m_bWaiting = FALSE;
        g_pBaldurChitin->m_cCachingStatus.InvalidateScreen();
    }
}

// 0x42DF50
BOOLEAN CBaldurMessage::DemandCharacterSlotUpdate(SHORT nCharacterSlot, SHORT nPlayerSlot)
{
    CString sPlayerName;

    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nPlayerSlot, sPlayerName);
    if (strcmp(sPlayerName, "") == 0) {
        return FALSE;
    }

    DWORD dwSize = sizeof(SHORT);
    BYTE* pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    *reinterpret_cast<SHORT*>(pMessage) = nCharacterSlot;

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_PLAYERCHAR,
        MSG_SUBTYPE_PLAYERCHAR_UPDATE_DEMAND,
        pMessage,
        dwSize);

    // NOTE: The exe pre-sizes the caller's name buffer (0x42E07A).
    sPlayerName.GetBuffer(0x80);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42E0C0
BOOLEAN CBaldurMessage::OnUpdateDemandCharacterSlot(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    CString sPlayerName;
    SHORT nCharacterSlot;
    BOOLEAN bSendCharInfo;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    nCharacterSlot = *reinterpret_cast<SHORT*>(pMessage + CNetwork::SPEC_MSG_HEADER_LENGTH);
    bSendCharInfo = g_pBaldurChitin->GetObjectGame()->GetCharacterSlot(nCharacterSlot) != CGameObjectArray::INVALID_INDEX;
    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    // NOTE: 0x42E0C0-0x42E1AF constructs no CSound local (the only calls in
    // the exe listing are 0x5BD650 GetCharacterSlot at 0x42e142, 0x7A7240
    // GetPlayerName at 0x42e16a, 0x42E1B0 at 0x42e17c, and the 0x7FCC1A
    // CString dtor twice) -- nothing to omit here.
    sub_42E1B0(sPlayerName, nCharacterSlot, bSendCharInfo);

    return TRUE;
}

// 0x42E1B0
BOOLEAN CBaldurMessage::sub_42E1B0(CString& sSendTo, SHORT nCharacterSlot, BOOLEAN bSendCharInfo)
{
    DWORD dwSize;
    BYTE* pMessage;
    DWORD nCustomBio = 0;
    STR_RES strRes;
    CSavedGamePartyCreature partyCreature;
    BYTE* pStats = NULL;
    LONG nStats = 0;
    WORD nAnimationId = 0;
    WORD nPortraitIcons = 0;
    DWORD portraitIcons[128];
    DWORD dwCreatureDataLoc = 0;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    dwSize = sizeof(SHORT) + sizeof(BOOLEAN);

    if (bSendCharInfo == TRUE) {
        LONG nCharacterId = g_pBaldurChitin->GetObjectGame()->GetCharacterSlot(nCharacterSlot);

        CGameSprite* pSprite;

        BYTE rc;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pSprite),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            pSprite->m_derivedStats.Marshal(&pStats, &nStats);
            dwSize += nStats;

            nAnimationId = pSprite->m_animation.GetAnimationId();
            dwSize += sizeof(WORD);

            nPortraitIcons = static_cast<WORD>(pSprite->m_portraitIcons.GetCount());
            dwSize += sizeof(WORD);

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CBaldurMessage.cpp
            // __LINE__: 3968
            UTIL_ASSERT_MSG(nPortraitIcons < 128, "nPortraitIcons < 128");

            POSITION pos = pSprite->m_portraitIcons.GetHeadPosition();
            for (WORD nIcon = 0; nIcon < nPortraitIcons; nIcon++) {
                portraitIcons[nIcon] = static_cast<DWORD>(reinterpret_cast<INT_PTR>(pSprite->m_portraitIcons.GetNext(pos)));
                dwSize += sizeof(DWORD);
            }

            pSprite->Marshal(partyCreature, TRUE);
            dwSize += sizeof(CSavedGamePartyCreature);

            dwCreatureDataLoc = dwSize;
            dwSize += partyCreature.m_creatureSize + sizeof(DWORD);

            if (g_pBaldurChitin->GetTlkTable().m_override.Fetch(pSprite->GetBaseStats()->m_biography, strRes)) {
                nCustomBio = strRes.szText.GetLength();
                dwSize += nCustomBio;
            }

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        } else {
            bSendCharInfo = FALSE;
        }
    }

    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    DWORD cnt = 0;

    *reinterpret_cast<SHORT*>(pMessage + cnt) = nCharacterSlot;
    cnt += sizeof(SHORT);

    *reinterpret_cast<BOOLEAN*>(pMessage + cnt) = bSendCharInfo;
    cnt += sizeof(BOOLEAN);

    if (bSendCharInfo == TRUE) {
        memcpy(pMessage + cnt, pStats, nStats);
        cnt += nStats;
        delete[] pStats;

        *reinterpret_cast<WORD*>(pMessage + cnt) = nAnimationId;
        cnt += sizeof(WORD);

        *reinterpret_cast<WORD*>(pMessage + cnt) = nPortraitIcons;
        cnt += sizeof(WORD);

        memcpy(pMessage + cnt, portraitIcons, nPortraitIcons * sizeof(DWORD));
        cnt += nPortraitIcons * sizeof(DWORD);

        // NOTE: CGameSprite::Marshal stores a 32-bit handle
        // (compat/marshal_ptr.h) where the original stores the pointer; the
        // block's offset field becomes the payload offset.
        BYTE* pCreature = static_cast<BYTE*>(iwd2r::UnmarshalPtr(partyCreature.m_creatureOffset));
        partyCreature.m_creatureOffset = dwCreatureDataLoc;

        memcpy(pMessage + cnt, &partyCreature, sizeof(CSavedGamePartyCreature));
        cnt += sizeof(CSavedGamePartyCreature);

        if (pCreature != NULL) {
            memcpy(pMessage + cnt, pCreature, partyCreature.m_creatureSize);
        } else {
            memset(pMessage + cnt, 0, partyCreature.m_creatureSize);
        }
        cnt += partyCreature.m_creatureSize;

        delete[] pCreature;

        *reinterpret_cast<DWORD*>(pMessage + cnt) = nCustomBio;
        cnt += sizeof(DWORD);

        if (nCustomBio != 0) {
            memcpy(pMessage + cnt, (LPCSTR)strRes.szText, nCustomBio);
        }
    }

    DWORD dwFlags = CNetwork::SEND_GUARANTEED;
    if (sSendTo == "") {
        dwFlags |= CNetwork::SEND_ALL_PLAYERS;
    }

    g_pChitin->cNetwork.SendSpecificMessage(sSendTo,
        dwFlags,
        MSG_TYPE_PLAYERCHAR,
        MSG_SUBTYPE_PLAYERCHAR_UPDATE_REPLY,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    // NOTE: The original pre-sizes the caller's name buffer to 0x80 here.
    sSendTo.GetBuffer(0x80);

    return TRUE;
}

// 0x42E630
// The client's answer to the host's PLAYERCHAR/85 demand, carrying the slot's
// character: {SHORT slot; BYTE hasCharacter; 0x188-byte derived stats; WORD
// animation; WORD icon count; DWORD icons[]; CSavedGamePartyCreature; the
// creature block; DWORD biography length; char biography[]}. The sprite built
// from it replaces the slot's old sprite in place.
BOOLEAN CBaldurMessage::OnUpdateCharacterSlotReply(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    SHORT nSlot = *reinterpret_cast<SHORT*>(pData + cnt);
    BOOLEAN bHasCharacter = pData[cnt + sizeof(SHORT)];
    cnt += sizeof(SHORT) + sizeof(BYTE);

    if (bHasCharacter != TRUE) {
        return TRUE;
    }

    LONG nOldCharacter = nSlot < 6
        ? pGame->m_characters[nSlot]
        : CGameObjectArray::INVALID_INDEX;

    CGameSprite* pOldSprite = NULL;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetDeny(nOldCharacter,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pOldSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    BOOLEAN bSaved = FALSE;
    BOOLEAN bOldHidden = FALSE;
    BOOLEAN bOldSelected = FALSE;
    LONG nOldRemotePlayer = 0;
    LONG nOldRemoteObject = 0;
    CGameArea* pOldArea = NULL;
    CPoint ptOldPos(0, 0);
    LONG nOldPosZ = 0;
    BYTE nOldVertListType = 0;
    POSITION posOldVertList = NULL;
    SHORT nOldSequence = 0;
    SHORT nOldHitPoints = 0;
    SHORT nOldDirection = 0;
    BOOLEAN bOldInfravision = FALSE;
    SHORT nOldCanBeSeen = 0;

    if (rc == CGameObjectArray::SUCCESS) {
        bOldHidden = pOldSprite->field_70F2 != 0;
        pOldSprite->sub_723BF0(FALSE, FALSE);
        bOldSelected = pOldSprite->m_bSelected != FALSE;
        if (bOldSelected) {
            pOldSprite->Unselect();
        }
        nOldRemoteObject = pOldSprite->m_remoteObjectID;
        nOldRemotePlayer = pOldSprite->m_remotePlayerID;
        pOldArea = pOldSprite->m_pArea;
        ptOldPos = pOldSprite->GetPos();
        nOldPosZ = pOldSprite->m_posZ;
        nOldVertListType = pOldSprite->GetVertListType();
        posOldVertList = pOldSprite->GetVertListPos();
        nOldSequence = pOldSprite->m_nSequence;
        nOldHitPoints = pOldSprite->m_baseStats.m_hitPoints;
        nOldDirection = pOldSprite->m_nDirection;
        bOldInfravision = pOldSprite->m_bInfravisionOn != FALSE;
        nOldCanBeSeen = pOldSprite->m_canBeSeen;

        if (pOldArea != NULL) {
            pOldSprite->RemoveReplacementFromArea();
        }

        pGame->GetObjectArray()->ReleaseDeny(nOldCharacter,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        bSaved = TRUE;
    }

    // The object-array traffic below pumps messages; the original sets the
    // OnObjectAdd guard around it (0x42E87F/0x42EA6D).
    m_bInOnObjectAdd = TRUE;

    DWORD nStatsOffset = cnt;
    cnt += 0x188;

    WORD nAnimation = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    WORD nIcons = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    // __LINE__: 4263 (0x10A7) at 0x42E8AC.
    UTIL_ASSERT(nIcons < 128);

    DWORD nIconsOffset = cnt;
    cnt += sizeof(DWORD) * nIcons;

    CSavedGamePartyCreature* pCreature = reinterpret_cast<CSavedGamePartyCreature*>(pData + cnt);
    pCreature->m_creatureOffset += CNetwork::SPEC_MSG_HEADER_LENGTH;

    BOOLEAN bPortrait = pGame->GetCharacterPortraitNum(nOldCharacter) != -1;

    CGameSprite* pSprite = new CGameSprite(pData + pCreature->m_creatureOffset,
        pCreature->m_creatureSize,
        bPortrait,
        0,
        -1,
        0,
        0,
        0x7FFFFFFF,
        CPoint(-1, -1),
        0); // the facing push at 0x42E942 is 0, not -1

    if (pSprite == NULL) {
        m_bInOnObjectAdd = FALSE;
        return FALSE;
    }

    // NOTE: The exe (0x42E9C5-0x42EA1D) enables the portrait only when the
    // character-slot reply says so: if the active engine is not the world
    // engine it enables unconditionally, otherwise it asks the world engine's
    // control (CUIManager::GetPanel(1) -> CUIPanel::GetControl(...),
    // byte+0x1E) and enables only when that byte is non-zero. The reply is a
    // host/client message (MP, ADR 0002); single player never receives it, so
    // the unconditional EnablePortrait here is a deliberate SP-only
    // simplification.
    pGame->EnablePortrait(static_cast<BYTE>(nSlot), TRUE);

    pSprite->Unmarshal(pCreature, TRUE, FALSE);

    pSprite->sub_723BF0(bOldHidden, FALSE);

    CGameObject* pObject;
    pGame->GetObjectArray()->Delete(pSprite->m_id,
        CGameObjectArray::THREAD_ASYNCH,
        &pObject,
        INFINITE);

    m_bInOnObjectAdd = FALSE;

    // Move the new sprite onto the old character's index.
    pGame->GetObjectArray()->ChangeEntry(nOldCharacter,
        CGameObjectArray::THREAD_ASYNCH,
        pSprite,
        INFINITE);

    rc = CGameObjectArray::SHARED;
    while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED) {
        rc = pGame->GetObjectArray()->GetDeny(nOldCharacter,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    }

    if (rc != CGameObjectArray::SUCCESS) {
        return TRUE;
    }

    pSprite = static_cast<CGameSprite*>(pObject);

    // The derived stats arrive as the marshalled template (0x188 bytes).
    pSprite->m_derivedStats.Unmarshal(pData + nStatsOffset, 0x188);

    pSprite->UnequipAll(TRUE);

    // Take the new sprite out of the search bitmap while its animation is
    // replaced; its old list type and personal space decide the square.
    if (pSprite->m_pArea != NULL) {
        BYTE nListType = pSprite->m_animation.GetListType();
        // NOTE: The BYTE at 0x84C50E is 2 (the back list).
        if (nListType != 2) {
            CPoint ptGrid(pSprite->GetPos().x / CPathSearch::GRID_SQUARE_SIZEX,
                pSprite->GetPos().y / CPathSearch::GRID_SQUARE_SIZEY);
            BOOLEAN bOnSearchMap = pSprite->field_7430 != 0;
            pSprite->m_pArea->m_search.RemoveObject(
                ptGrid,
                pSprite->GetAIType().m_nEnemyAlly,
                pSprite->m_animation.GetPersonalSpace(),
                pSprite->field_54A8,
                bOnSearchMap);
        }
    }

    // The slot's animation type replaces the marshalled one.
    if (pSprite->m_animation.m_animation != NULL) {
        delete pSprite->m_animation.m_animation;
    }
    pSprite->m_animation.m_animation = CGameAnimationType::SetAnimationType(
        nAnimation,
        pSprite->m_baseStats.m_colors,
        pSprite->m_nDirection);

    if (pSprite->m_pArea != NULL) {
        BYTE nListType = pSprite->m_animation.GetListType();
        if (nListType != 2) {
            CPoint ptGrid(pSprite->GetPos().x / CPathSearch::GRID_SQUARE_SIZEX,
                pSprite->GetPos().y / CPathSearch::GRID_SQUARE_SIZEY);
            BOOLEAN bOnSearchMap = pSprite->field_7430 != 0;
            pSprite->m_pArea->m_search.AddObject(
                ptGrid,
                pSprite->GetAIType().m_nEnemyAlly,
                pSprite->m_animation.GetPersonalSpace(),
                pSprite->field_54A8,
                bOnSearchMap);
        }
    }

    pSprite->EquipAll(TRUE);

    if (pSprite->m_pArea != NULL) {
        pSprite->JumpToPoint(pSprite->GetPos(), TRUE);
    }

    // Both type AIs remember this sprite's new instance: the exe copies
    // m_liveTypeAI twice (0x42ED6E and 0x42ED9A) and Sets both copies
    // (0x42EDEE live, 0x42EE05 start).
    CAIObjectType liveType(pSprite->m_liveTypeAI);
    liveType.m_nInstance = nOldCharacter;
    pSprite->m_liveTypeAI.Set(liveType);
    pSprite->m_startTypeAI.Set(liveType);

    pSprite->m_canBeSeen = nOldCanBeSeen;
    pSprite->m_id = nOldCharacter;

    if (bSaved) {
        pSprite->m_remoteObjectID = nOldRemoteObject;
        pSprite->m_remotePlayerID = nOldRemotePlayer;

        // The g_pBaldurChitin->GetBaldurMessage() guard around the placement
        // (0x42EE72/0x42EE7E) keeps the helper's ObjectAdd out of the reply.
        if (pOldArea != NULL) {
            m_bInOnObjectAdd = TRUE;
            pSprite->sub_6F3B80(pOldArea,
                ptOldPos,
                nOldPosZ,
                nOldVertListType,
                posOldVertList,
                bOldInfravision);
            m_bInOnObjectAdd = FALSE;

            // NOTE: The BYTE at 0x85BBBD is 10.
            if (nOldSequence != 10) {
                BYTE nSequence = static_cast<BYTE>(nOldSequence);
                pSprite->CheckSequence(nSequence);
                pSprite->SetSequence(nSequence);
                pSprite->SetDirection(nOldDirection);
            }

            CPoint ptOldGrid(ptOldPos.x / CPathSearch::GRID_SQUARE_SIZEX,
                ptOldPos.y / CPathSearch::GRID_SQUARE_SIZEY);
            CPoint ptNewGrid(pSprite->GetPos().x / CPathSearch::GRID_SQUARE_SIZEX,
                pSprite->GetPos().y / CPathSearch::GRID_SQUARE_SIZEY);
            if ((ptOldGrid.x != ptNewGrid.x || ptOldGrid.y != ptNewGrid.y)
                && nOldHitPoints > 0) {
                pSprite->JumpToPoint(ptOldPos, FALSE);
            }
        }

        if (bOldSelected) {
            pSprite->Select();
        }

        pSprite->m_baseStats.m_hitPoints = nOldHitPoints;
    }

    // The portrait icons travel in the reply.
    pSprite->m_portraitIcons.RemoveAll();
    for (SHORT nIcon = 0; nIcon < static_cast<SHORT>(nIcons); nIcon++) {
        DWORD nIconId = *reinterpret_cast<DWORD*>(pData + nIconsOffset + sizeof(DWORD) * nIcon);
        pSprite->m_portraitIcons.AddTail(reinterpret_cast<int*>(nIconId));
    }

    // The biography override string follows the creature block.
    DWORD nTextOffset = cnt + 0x340 + pCreature->m_creatureSize;
    DWORD nTextLength = *reinterpret_cast<DWORD*>(pData + nTextOffset);
    if (nTextLength != 0) {
        STR_RES strText;
        strText.szText = CString(reinterpret_cast<const char*>(pData + nTextOffset + sizeof(DWORD)), nTextLength);

        STR_RES strOld;
        if (g_pBaldurChitin->m_cTlkTable.m_override.Fetch(pSprite->m_baseStats.m_biography, strOld)) {
            g_pBaldurChitin->m_cTlkTable.m_override.Remove(pSprite->m_baseStats.m_biography);
        }
        g_pBaldurChitin->m_cTlkTable.m_override.AddUserEntry(pSprite->m_baseStats.m_biography, strText);
    }

    pGame->GetObjectArray()->ReleaseDeny(nOldCharacter,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // NOTE: When the world screen's portrait control check passed (see the
    // EnablePortrait site above, 0x42E9C5-0x42EA1D), the exe also calls
    // pActiveEngine->vtbl[0x108](oldCharacterId) to refresh the previous
    // slot's portrait (0x42F060-0x42F07D). Host/client only (MP, ADR 0002);
    // single player never receives this reply.

    return TRUE;
}

// 0x42F100
BOOLEAN CBaldurMessage::DemandCharacterSlot(SHORT nCharacterSlot, BOOLEAN bDemandFromHost, SHORT nPlayerSlot)
{
    CString sSendTo;
    DWORD dwSize;
    BYTE* pMessage;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (bDemandFromHost == TRUE) {
        if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
            return FALSE;
        }

        g_pChitin->cNetwork.GetHostPlayerName(sSendTo);
    } else {
        g_pChitin->cNetwork.GetPlayerName(nPlayerSlot, sSendTo);
    }

    if (sSendTo == "") {
        return FALSE;
    }

    dwSize = sizeof(SHORT);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    *reinterpret_cast<SHORT*>(pMessage) = nCharacterSlot;

    g_pChitin->cNetwork.SendSpecificMessage(sSendTo,
        CNetwork::SEND_GUARANTEED,
        CBaldurMessage::MSG_TYPE_PLAYERCHAR,
        CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_DEMAND_SLOT,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    if (bDemandFromHost) {
        while (!g_pChitin->cNetwork.PeekSpecificMessage(sSendTo, CBaldurMessage::MSG_TYPE_PLAYERCHAR, CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_DEMAND_REPLY)
            && g_pChitin->cNetwork.GetSessionOpen() == TRUE) {
            g_pBaldurChitin->GetBaldurMessage()->HandleBlockingMessages();

            g_pChitin->m_bDisplayStale = TRUE;
            SleepEx(60, FALSE);
        }

        if (!g_pChitin->cNetwork.GetSessionOpen()) {
            return FALSE;
        }

        pMessage = g_pChitin->cNetwork.FetchSpecificMessage(sSendTo,
            CBaldurMessage::MSG_TYPE_PLAYERCHAR,
            CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_DEMAND_REPLY,
            dwSize);
        OnDemandCharacterSlotReply(nPlayerSlot, pMessage, dwSize);
        delete[] pMessage;
    }

    return TRUE;
}

// 0x42F390
BOOLEAN CBaldurMessage::OnDemandCharacterSlot(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    CString sSendTo;
    SHORT nCharacterSlot;
    BOOLEAN bSendCharInfo;

    if (g_pChitin->cNetwork.GetSessionOpen()) {
        nCharacterSlot = *reinterpret_cast<SHORT*>(pMessage + CNetwork::SPEC_MSG_HEADER_LENGTH);
        bSendCharInfo = g_pBaldurChitin->GetObjectGame()->GetCharacterSlot(nCharacterSlot) != CGameObjectArray::INVALID_INDEX;
        g_pChitin->cNetwork.GetRawPlayerName(nMsgFrom, sSendTo);
        DemandCharacterSlotReply(sSendTo, nCharacterSlot, bSendCharInfo);
        return TRUE;
    } else {
        return FALSE;
    }
}

// 0x42F480
BOOLEAN CBaldurMessage::BroadcastDemandCharacterSlotReply(BOOLEAN bUpdateAllCharacters, INT nUpdatedCharacterSlot, BOOLEAN bProgressBarInPlace)
{
    // NOTE: Unused.
    CString sUnused;

    BOOLEAN bSent = FALSE;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    INT nFirst;
    INT nLast;
    if (bUpdateAllCharacters == TRUE) {
        nFirst = 0;
        nLast = 5;
    } else {
        nFirst = nUpdatedCharacterSlot;
        nLast = nUpdatedCharacterSlot;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    for (INT nSlot = nFirst; nSlot <= nLast; nSlot++) {
        LONG nCharacterId = static_cast<SHORT>(nSlot) < 6
            ? pGame->m_characters[static_cast<SHORT>(nSlot)]
            : CGameObjectArray::INVALID_INDEX;

        CGameSprite* pSprite;
        BYTE rc;
        do {
            rc = pGame->GetObjectArray()->GetDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pSprite),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            BOOLEAN bLocal = g_pChitin->cNetwork.m_nServiceProvider == 0
                ? TRUE
                : g_pChitin->cNetwork.m_idLocalPlayer == pSprite->m_remotePlayerID;

            pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);

            if (bLocal == TRUE || g_pChitin->cNetwork.m_bIsHost == TRUE) {
                if (!bSent) {
                    if (bProgressBarInPlace == TRUE
                        && g_pChitin->cNetwork.m_nServiceProvider != CNetwork::SERV_PROV_NULL) {
                        g_pChitin->cProgressBar.m_nWaitingReason = 19715;
                        g_pChitin->cProgressBar.m_bWaiting = TRUE;
                    }
                    bSent = TRUE;
                }

                // The reply goes to every other player with a name.
                for (INT nPlayer = 0; nPlayer < CMultiplayerSettings::MAX_PLAYERS; nPlayer++) {
                    PLAYER_ID nPlayerId = g_pChitin->cNetwork.GetPlayerID(nPlayer);
                    if (nPlayerId == 0) {
                        continue;
                    }

                    if (nPlayerId == g_pChitin->cNetwork.m_idLocalPlayer) {
                        continue;
                    }

                    CString sSendTo;
                    g_pChitin->cNetwork.GetPlayerName(nPlayer, sSendTo);
                    if (sSendTo == "") {
                        continue;
                    }

                    DemandCharacterSlotReply(sSendTo, static_cast<SHORT>(nSlot), TRUE);
                }
            }
        }

        if (bProgressBarInPlace == TRUE) {
            // NOTE: The DWORD at 0x8518A8 (500000).
            g_pChitin->cProgressBar.m_nActionProgress += 500000;
        }
    }

    if (bSent == TRUE && bProgressBarInPlace == TRUE) {
        g_pChitin->cProgressBar.m_bWaiting = FALSE;
        g_pBaldurChitin->m_cCachingStatus.InvalidateScreen();
    }

    // NOTE: The exe leaves no explicit return value here (EAX is whatever the
    // last call left); the only caller ignores it.
    return TRUE;
}

// 0x42F750
BOOLEAN CBaldurMessage::DemandCharacterSlotReply(CString& sSendTo, SHORT nCharacterSlot, BOOLEAN bSendCharInfo)
{
    DWORD dwSize;
    BYTE* pMessage;
    DWORD nCustomBio = 0;
    STR_RES strRes;
    CSavedGamePartyCreature partyCreature;
    DWORD dwCreatureDataLoc;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    dwSize = sizeof(SHORT) + sizeof(BOOLEAN);

    if (bSendCharInfo == TRUE) {
        LONG nCharacterId = g_pBaldurChitin->GetObjectGame()->GetCharacterSlot(nCharacterSlot);

        CGameSprite* pSprite;

        BYTE rc;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pSprite),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            pSprite->Marshal(partyCreature, TRUE);

            // 0x42F889-0x42F89A: dwSize = m_creatureSize + 0x347
            // (0x340 struct + 4 bio-length DWORD), + bio length on Fetch
            // success (0x42F8CE). 0x42F8B6 stores dwCreatureDataLoc = 0x343
            // BEFORE the size grows, so the creature blob lands right after
            // the CSavedGamePartyCreature header.
            dwSize += sizeof(CSavedGamePartyCreature);
            dwCreatureDataLoc = dwSize;
            dwSize += partyCreature.m_creatureSize + sizeof(DWORD);

            if (g_pBaldurChitin->GetTlkTable().m_override.Fetch(pSprite->GetBaseStats()->m_biography, strRes)) {
                nCustomBio = strRes.szText.GetLength();
                dwSize += nCustomBio;
            }

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        } else {
            bSendCharInfo = FALSE;
        }
    }

    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    DWORD cnt = 0;

    *reinterpret_cast<SHORT*>(pMessage + cnt) = nCharacterSlot;
    cnt += sizeof(SHORT);

    *reinterpret_cast<BOOLEAN*>(pMessage + cnt) = bSendCharInfo;
    cnt += sizeof(BOOLEAN);

    if (bSendCharInfo == TRUE) {
        // NOTE: CGameSprite::Marshal stores a 32-bit handle
        // (compat/marshal_ptr.h) where the original stores the pointer. A
        // handle the table does not know gives NULL, and the block is then
        // sent as zeros, as the other consumers leave it.
        BYTE* pCreature = static_cast<BYTE*>(iwd2r::UnmarshalPtr(partyCreature.m_creatureOffset));
        partyCreature.m_creatureOffset = dwCreatureDataLoc;

        memcpy(pMessage + cnt, &partyCreature, sizeof(CSavedGamePartyCreature));
        cnt += sizeof(CSavedGamePartyCreature);

        if (pCreature != NULL) {
            memcpy(pMessage + cnt, pCreature, partyCreature.m_creatureSize);
        } else {
            memset(pMessage + cnt, 0, partyCreature.m_creatureSize);
        }
        cnt += partyCreature.m_creatureSize;

        delete[] pCreature;

        *reinterpret_cast<DWORD*>(pMessage + cnt) = nCustomBio;
        cnt += sizeof(DWORD);

        if (nCustomBio != 0) {
            memcpy(pMessage + cnt, (LPCSTR)strRes.szText, nCustomBio);
        }
    }

    g_pChitin->cNetwork.SendSpecificMessage(sSendTo,
        CNetwork::SEND_GUARANTEED,
        CBaldurMessage::MSG_TYPE_PLAYERCHAR,
        CBaldurMessage::MSG_SUBTYPE_PLAYERCHAR_DEMAND_REPLY,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x42FA60
BOOLEAN CBaldurMessage::OnDemandCharacterSlotReply(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    STR_RES strRes;
    SHORT nCharacterSlot;
    BOOLEAN bSendCharInfo;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    nCharacterSlot = *reinterpret_cast<SHORT*>(pMessage + CNetwork::SPEC_MSG_HEADER_LENGTH);
    bSendCharInfo = *reinterpret_cast<BOOLEAN*>(pMessage + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(SHORT));

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (bSendCharInfo == TRUE) {
        CSavedGamePartyCreature* pCreature = reinterpret_cast<CSavedGamePartyCreature*>(
            pMessage + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(SHORT) + sizeof(BOOLEAN));

        m_bInOnObjectAdd = TRUE;

        DWORD dwBioOffset = CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(SHORT) + sizeof(BOOLEAN)
            + sizeof(CSavedGamePartyCreature) + pCreature->m_creatureSize;

        // The marshalled offset is payload-relative; the block starts after
        // the 3-byte network header.
        pCreature->m_creatureOffset += CNetwork::SPEC_MSG_HEADER_LENGTH;

        CGameSprite* pSprite = new CGameSprite(pMessage + pCreature->m_creatureOffset,
            static_cast<LONG>(pCreature->m_creatureSize),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);

        // NOTE: The exe's SetResRef takes the CString; ours takes a CResRef,
        // whose CString constructor is the same copy.
        CString sResRef;
        sResRef = pCreature->m_creatureResRef;
        pSprite->SetResRef(CResRef(sResRef));

        if (pSprite == NULL) {
            return FALSE;
        }

        pGame->EnablePortrait(static_cast<BYTE>(nCharacterSlot), TRUE);

        pSprite->Unmarshal(pCreature, TRUE, FALSE);

        m_bInOnObjectAdd = FALSE;

        pGame->SetCharacterSlot(nCharacterSlot, pSprite->m_id);

        if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
            pGame->GetMultiplayerSettings()->SignalCharacterStatus(nCharacterSlot,
                CMultiplayerSettings::CHARSTATUS_SIGNAL_IMPORTED,
                TRUE,
                TRUE);
        }

        // The custom biography, when the reply carried one: the base stats'
        // STRREF gets a TLK user entry.
        DWORD nCustomBio = *reinterpret_cast<DWORD*>(pMessage + dwBioOffset);
        if (nCustomBio != 0) {
            CString sBio(reinterpret_cast<const char*>(pMessage + dwBioOffset + sizeof(DWORD)),
                static_cast<int>(nCustomBio));

            if (g_pBaldurChitin->GetTlkTable().m_override.Fetch(pSprite->GetBaseStats()->m_biography, strRes)) {
                g_pBaldurChitin->GetTlkTable().m_override.Remove(pSprite->GetBaseStats()->m_biography);
            }

            strRes.szText = sBio;
            g_pBaldurChitin->GetTlkTable().m_override.AddUserEntry(pSprite->GetBaseStats()->m_biography, strRes);
        }
    } else {
        // No character for the slot: it is cleared, and a client asks the
        // controlling player for the character it should hold.
        pGame->ClearCharacterSlot(nCharacterSlot);

        if (g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
            if (pGame->GetMultiplayerSettings()->GetCharacterStatus(nCharacterSlot) == CMultiplayerSettings::CHARSTATUS_CHARACTER) {
                BYTE nHostPlayer = static_cast<BYTE>(g_pChitin->cNetwork.m_nHostPlayer);
                DemandCharacterSlot(nCharacterSlot, FALSE, nHostPlayer);
            }
        }

        if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
            pGame->GetMultiplayerSettings()->SignalCharacterStatus(nCharacterSlot,
                CMultiplayerSettings::CHARSTATUS_SIGNAL_DELETED,
                TRUE,
                TRUE);
        }
    }

    return TRUE;
}

// 0x42FE20
BOOL CBaldurMessage::ObjectAdd(LONG localObjectID, BYTE nObjectType, BYTE* pObjectData, DWORD dwObjectDataSize)
{
    DWORD dwSize;
    BYTE* pByteMessage;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || m_bInOnObjectAdd == TRUE) {
        return FALSE;
    }

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(localObjectID,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(localObjectID,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(BYTE)
        + sizeof(DWORD)
        + dwObjectDataSize;
    pByteMessage = CreateBuffer(dwSize);
    // The exe bails on a NULL buffer (0x42FF04 `test ebx,ebx`,
    // 0x42FF06 `je` to the FALSE tail) and proceeds on success.
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(pByteMessage + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(pByteMessage + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = nObjectType;
    cnt += sizeof(BYTE);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = dwObjectDataSize;
    cnt += sizeof(DWORD);

    if (dwObjectDataSize != 0) {
        memcpy(pByteMessage + cnt, pObjectData, dwObjectDataSize);
        cnt += dwObjectDataSize;
    }

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_OBJECT,
        MSG_SUBTYPE_OBJECT_ADD,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x42FFD0
BOOLEAN CBaldurMessage::OnObjectAdd(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // Our own OBJECT/65 is never applied locally.
    if (nMsgFrom == static_cast<INT>(static_cast<BYTE>(g_pChitin->cNetwork.m_nLocalPlayer))) {
        return FALSE;
    }

    m_bInOnObjectAdd = TRUE;

    // {PLAYER_ID remotePlayerID; LONG remoteObjectID; BYTE objectType;
    //  DWORD objectDataSize; objectData[]} after the 3-byte spec header.
    PLAYER_ID nRemotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH);
    LONG nRemoteObjectID = *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID));
    LONG nObject;

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(nRemotePlayerID,
            nRemoteObjectID,
            nObject)
        == TRUE) {
        m_bInOnObjectAdd = FALSE;
        return FALSE;
    }

    BYTE nObjectType = pData[CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID) + sizeof(LONG)];
    DWORD dwObjectDataSize = *reinterpret_cast<DWORD*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(BYTE));

    if (dwObjectDataSize == 0) {
        m_bInOnObjectAdd = FALSE;
        return TRUE;
    }

    BYTE* pObjectData = CreateBuffer(dwObjectDataSize);
    memcpy(pObjectData,
        pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(BYTE) + sizeof(DWORD),
        dwObjectDataSize);

    CGameObject* pObject = NULL;

    if (nObjectType == CGameObject::TYPE_CONTAINER) {
        // The block is CGameContainer::MarshalMessage's output:
        // {BYTE areaNameLength; char areaName[]; WORD polygonCount;
        //  WORD itemCount; CAreaFileContainer; CAreaPoint points[];
        //  CCreatureFileItem items[]}
        BYTE nAreaNameLength = pObjectData[0];
        CString sAreaName(reinterpret_cast<const char*>(pObjectData + 1), nAreaNameLength);

        CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(sAreaName);
        if (pArea != NULL) {
            WORD nPolygonCount = *reinterpret_cast<WORD*>(pObjectData + 1 + nAreaNameLength);
            WORD nItems = *reinterpret_cast<WORD*>(pObjectData + 3 + nAreaNameLength);

            pObject = new CGameContainer(pArea,
                reinterpret_cast<CAreaFileContainer*>(pObjectData + 5 + nAreaNameLength),
                reinterpret_cast<CAreaPoint*>(pObjectData + 5 + nAreaNameLength + sizeof(CAreaFileContainer)),
                nPolygonCount,
                reinterpret_cast<CCreatureFileItem*>(pObjectData + 5 + nAreaNameLength + sizeof(CAreaFileContainer) + sizeof(CAreaPoint) * nPolygonCount),
                nItems);
        } else {
            // NOTE: The exe jumps straight to its return here (0x430150 ->
            // 0x430700), past the m_bInOnObjectAdd clear at 0x4306FD, so the
            // guard stays set after a container with an unknown area.
            DestroyBuffer(pObjectData);
            return FALSE;
        }
    } else if (nObjectType == CGameObject::TYPE_SPRITE) {
        // The block is CGameSprite::MarshalMessage's output:
        // {BYTE spriteResRefLength; char spriteResRef[]; BYTE areaResRefLength;
        //  char areaResRef[]; LONG posX; LONG posY; BYTE enemyAlly}
        BYTE nSpriteResRefLength = pObjectData[0];
        BYTE nAreaResRefLength = pObjectData[1 + nSpriteResRefLength];
        CString sSpriteResRef(reinterpret_cast<const char*>(pObjectData + 1), nSpriteResRefLength);
        CString sAreaResRef(reinterpret_cast<const char*>(pObjectData + 2 + nSpriteResRefLength), nAreaResRefLength);
        LONG nPosX = *reinterpret_cast<LONG*>(pObjectData + 2 + nSpriteResRefLength + nAreaResRefLength);
        LONG nPosY = *reinterpret_cast<LONG*>(pObjectData + 6 + nSpriteResRefLength + nAreaResRefLength);
        BYTE nEnemyAlly = pObjectData[10 + nSpriteResRefLength + nAreaResRefLength];

        CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(sAreaResRef);

        CResRef resRef(sSpriteResRef);
        CCreatureFile creatureFile;
        creatureFile.SetResRef(resRef, TRUE, TRUE);

        CGameSprite* pSprite = new CGameSprite(creatureFile.GetData(),
            static_cast<LONG>(creatureFile.GetDataSize()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            0x7FFFFFFF,
            CPoint(-1, -1),
            0);

        creatureFile.ReleaseData();

        pSprite->SetResRef(resRef);

        // __FILE__: .\Include\ObjAnimation.h
        // __LINE__: 2093 (0x82D)
        UTIL_ASSERT_MSG(pSprite->m_animation.m_animation != NULL, "m_animation != NULL");

        BYTE nPersonalSpace = pSprite->m_animation.m_animation->GetPersonalSpace();

        CPoint ptOpen = pArea->m_search.GetNearestOpenSquare(
            CPoint(nPosX / CPathSearch::GRID_SQUARE_SIZEX, nPosY / CPathSearch::GRID_SQUARE_SIZEY),
            pSprite->GetTerrainTable(),
            nPersonalSpace,
            -1);

        // The enemy/ally byte replaces the one the CRE carried in all three
        // AI types (0x430506-0x4305C4).
        CAIObjectType typeAI;
        typeAI.Set(pSprite->GetAIType());
        CAIObjectType liveTypeAI;
        liveTypeAI.Set(pSprite->m_liveTypeAI);
        CAIObjectType startTypeAI;
        startTypeAI.Set(pSprite->m_liveTypeAI);

        startTypeAI.m_nEnemyAlly = nEnemyAlly;
        pSprite->m_startTypeAI.Set(startTypeAI);

        typeAI.m_nEnemyAlly = nEnemyAlly;
        pSprite->SetAIType(typeAI, FALSE, FALSE);

        liveTypeAI.m_nEnemyAlly = nEnemyAlly;
        pSprite->m_liveTypeAI.Set(liveTypeAI);

        if (nEnemyAlly <= CAIObjectType::EA_CONTROLCUTOFF) {
            if (nEnemyAlly == CAIObjectType::EA_FAMILIAR) {
                g_pBaldurChitin->GetObjectGame()->AddCharacterToFamiliars(pSprite->m_id);
                pSprite->MakeGlobal();
            } else {
                g_pBaldurChitin->GetObjectGame()->AddCharacterToAllies(pSprite->m_id);
            }
        }

        pSprite->AddToArea(pArea,
            CPoint(ptOpen.x * CPathSearch::GRID_SQUARE_SIZEX, ptOpen.y * CPathSearch::GRID_SQUARE_SIZEY),
            0,
            CGameObject::LIST_FRONT);

        pObject = pSprite;
    } else {
        m_bInOnObjectAdd = FALSE;
        DestroyBuffer(pObjectData);
        return FALSE;
    }

    // The object becomes the remote player's copy: map the pair to it and
    // stamp its wire ids.
    g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->InitiateControl(nRemotePlayerID,
        nRemoteObjectID,
        pObject->m_id);

    pObject->m_remoteObjectID = nRemoteObjectID;
    pObject->m_remotePlayerID = nRemotePlayerID;

    DestroyBuffer(pObjectData);

    m_bInOnObjectAdd = FALSE;

    return TRUE;
}

// 0x430720
BOOL CBaldurMessage::ObjectControlSuggestion(PLAYER_ID playerToSuggestID, LONG localObjectID)
{
    CString sPlayerName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    CGameSprite* pSprite;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(localObjectID,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    DWORD nRemotePlayerID = pSprite->m_remotePlayerID;
    LONG nRemoteObjectID = pSprite->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(localObjectID,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // The object's owner asking for itself performs the request directly.
    if (playerToSuggestID == g_pChitin->cNetwork.m_idLocalPlayer) {
        return ObjectControlRequest(localObjectID);
    }

    // Suggesting the object to its remote owner is pointless.
    if (playerToSuggestID == nRemotePlayerID) {
        return FALSE;
    }

    INT nPlayerLocation = g_pChitin->cNetwork.FindPlayerLocationByID(playerToSuggestID, FALSE);
    if (nPlayerLocation == -1) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nPlayerLocation, sPlayerName);

    // {DWORD m_remotePlayerID; DWORD m_remoteObjectID}
    DWORD dwSize = sizeof(DWORD) + sizeof(DWORD);
    BYTE* pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    *reinterpret_cast<DWORD*>(pMessage) = nRemotePlayerID;
    *reinterpret_cast<DWORD*>(pMessage + sizeof(DWORD)) = nRemoteObjectID;

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_OBJECT,
        MSG_SUBTYPE_OBJECT_CONTROL_SUGGEST,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x430980
BOOL CBaldurMessage::ObjectControlRequest(LONG localObjectID)
{
    if (g_pChitin->cNetwork.m_bConnectionEstablished == FALSE) {
        return FALSE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    CGameObject* pObject;
    BYTE rc;
    do {
        do {
            rc = pGame->GetObjectArray()->GetShare(localObjectID,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED);
    } while (rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    DWORD nRemotePlayerID = pObject->m_remotePlayerID;
    LONG nRemoteObjectID = pObject->m_remoteObjectID;

    pGame->GetObjectArray()->ReleaseShare(localObjectID,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // Already controlled by the local player: nothing to request.
    if (nRemotePlayerID == g_pChitin->cNetwork.m_idLocalPlayer) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.m_bIsHost == TRUE) {
        // The host moves the control itself and queues the change for the
        // next ObjectControl broadcast.
        pGame->GetRemoteObjectArray()->ChangeControl(nRemotePlayerID,
            nRemoteObjectID,
            g_pChitin->cNetwork.m_idLocalPlayer,
            localObjectID,
            FALSE);
    } else {
        // A client asks the host by name.
        CString sHostName;
        if (g_pChitin->cNetwork.m_nHostPlayer == -1) {
            sHostName = "";
        } else {
            sHostName = g_pChitin->cNetwork.m_psPlayerName[g_pChitin->cNetwork.m_nHostPlayer];
        }

        if (strcmp(sHostName, "") == 0) {
            return FALSE;
        }

        // {DWORD oldRemotePlayerID; DWORD oldRemoteObjectID;
        //  DWORD localPlayerID; DWORD localObjectID}
        DWORD* pMessage = reinterpret_cast<DWORD*>(CreateBuffer(4 * sizeof(DWORD)));
        if (pMessage == NULL) {
            return FALSE;
        }

        pMessage[0] = nRemotePlayerID;
        pMessage[1] = nRemoteObjectID;
        pMessage[2] = g_pChitin->cNetwork.m_idLocalPlayer;
        pMessage[3] = localObjectID;

        g_pChitin->cNetwork.SendSpecificMessage(sHostName,
            CNetwork::SEND_GUARANTEED,
            MSG_TYPE_OBJECT,
            MSG_SUBTYPE_OBJECT_CONTROL_REQUEST,
            pMessage,
            4 * sizeof(DWORD));

        DestroyBuffer(reinterpret_cast<BYTE*>(pMessage));
    }

    return TRUE;
}

// 0x430C50
BOOL CBaldurMessage::ObjectControl()
{
    BYTE* pData;
    DWORD dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    CGameRemoteObjectArray* pRemoteObjectArray = g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray();

    // NOTE: The exe tests the count outside the lock; MarshalControlChanges
    // would answer FALSE too.
    if (pRemoteObjectArray->m_nControlsChanged == 0) {
        return FALSE;
    }

    if (!pRemoteObjectArray->MarshalControlChanges(&pData, &dwSize)) {
        return FALSE;
    }

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_OBJECT,
        MSG_SUBTYPE_OBJECT_CONTROL,
        pData,
        dwSize);

    delete[] pData;

    // NOTE: The original's only epilogue zeroes EAX, so it answers FALSE even
    // after the broadcast (the callers ignore the value).
    return FALSE;
}

// 0x430910
BOOLEAN CBaldurMessage::OnObjectControlSuggest(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    LONG nObject;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
            *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID)),
            nObject)
        != TRUE) {
        return FALSE;
    }

    ObjectControlRequest(nObject);

    return TRUE;
}

// 0x430BE0
BOOLEAN CBaldurMessage::OnObjectControlRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    // {PLAYER_ID oldRemotePlayerID; LONG oldRemoteObjectID;
    //  PLAYER_ID newRemotePlayerID; LONG newRemoteObjectID}
    g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->ChangeControl(
        *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
        *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID)),
        *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID) + sizeof(LONG)),
        *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(PLAYER_ID)),
        FALSE);

    return TRUE;
}

// 0x430D40
BOOLEAN CBaldurMessage::OnObjectControl(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    // Only the host's own broadcast is applied.
    PLAYER_ID nHostID = g_pChitin->cNetwork.m_nHostPlayer == -1
        ? 0
        : g_pChitin->cNetwork.m_pPlayerID[g_pChitin->cNetwork.m_nHostPlayer];

    if (g_pChitin->cNetwork.GetPlayerID(nMsgFrom) != nHostID) {
        return FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->UnmarshalControlChanges(pData, dwSize);

    return TRUE;
}

// 0x430DC0
BOOL CBaldurMessage::SendObjectDelete(LONG nObject)
{
    CString sHostName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || m_bInOnObjectDelete == TRUE) {
        return FALSE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (pGame->m_bInDestroyGame == TRUE) {
        return FALSE;
    }

    // The host's name is the destination of the client's notice; an empty
    // name means there is nobody to tell.
    if (g_pChitin->cNetwork.m_nHostPlayer == -1) {
        sHostName = "";
    } else {
        sHostName = g_pChitin->cNetwork.m_psPlayerName[g_pChitin->cNetwork.m_nHostPlayer];
    }

    if (strcmp(sHostName, "") == 0) {
        return FALSE;
    }

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(nObject,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    LONG nRemoteObjectID = pObject->m_remoteObjectID;
    PLAYER_ID nRemotePlayerID = pObject->m_remotePlayerID;

    pGame->GetObjectArray()->ReleaseShare(nObject,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // Only the object's owner announces its deletion here.
    if (nRemotePlayerID != g_pChitin->cNetwork.m_idLocalPlayer) {
        return FALSE;
    }

    BYTE* pMessage = CreateBuffer(sizeof(PLAYER_ID) + sizeof(LONG));
    if (pMessage == NULL) {
        return FALSE;
    }

    *reinterpret_cast<PLAYER_ID*>(pMessage) = nRemotePlayerID;
    *reinterpret_cast<LONG*>(pMessage + sizeof(PLAYER_ID)) = nRemoteObjectID;

    // A client's own object goes to the host as OBJECT/100 first; the host,
    // and a text object's owner, broadcasts the deletion directly.
    if (g_pChitin->cNetwork.GetSessionHosting() != TRUE
        && pObject->GetObjectType() != CGameObject::TYPE_TEXT) {
        g_pChitin->cNetwork.SendSpecificMessage(sHostName,
            CNetwork::SEND_GUARANTEED,
            MSG_TYPE_OBJECT,
            MSG_SUBTYPE_OBJECT_CONTROL_STATUS,
            pMessage,
            sizeof(PLAYER_ID) + sizeof(LONG));

        DestroyBuffer(pMessage);

        return TRUE;
    }

    DestroyBuffer(pMessage);

    return SendObjectControlStatus(nObject);
}

// 0x431020
BOOLEAN CBaldurMessage::OnObjectControlStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)dwSize;

    LONG nObject;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    // The payload is the object's own remote pair after the 3-byte header.
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
            *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID)),
            nObject)
        != TRUE) {
        return FALSE;
    }

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nObject,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    PLAYER_ID nRemotePlayerID = pObject->m_remotePlayerID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nObject,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // The status concerns the sender's own object; anything else is ignored.
    if (nRemotePlayerID == g_pChitin->cNetwork.GetPlayerID(nMsgFrom)) {
        SendObjectControlStatus(nObject);
    }

    return TRUE;
}

// 0x431140
BOOL CBaldurMessage::SendObjectControlStatus(LONG nObject)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (pGame->m_bInDestroyGame == TRUE) {
        return FALSE;
    }

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(nObject,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    PLAYER_ID nRemotePlayerID = pObject->m_remotePlayerID;
    LONG nRemoteObjectID = pObject->m_remoteObjectID;

    pGame->GetObjectArray()->ReleaseShare(nObject,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    BYTE* pMessage = CreateBuffer(sizeof(PLAYER_ID) + sizeof(LONG));
    if (pMessage == NULL) {
        return FALSE;
    }

    *reinterpret_cast<PLAYER_ID*>(pMessage) = nRemotePlayerID;
    *reinterpret_cast<LONG*>(pMessage + sizeof(PLAYER_ID)) = nRemoteObjectID;

    // Text objects are area-local; everything else is broadcast.
    if (pObject->GetObjectType() != CGameObject::TYPE_TEXT) {
        CString sPlayerName;
        g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
            CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
            MSG_TYPE_OBJECT,
            MSG_SUBTYPE_OBJECT_DELETE,
            pMessage,
            sizeof(PLAYER_ID) + sizeof(LONG));
    }

    DestroyBuffer(pMessage);

    // Drop our own copy when another player owns the object. The
    // OnObjectDelete guard keeps the inner Delete from announcing it again.
    if (nRemotePlayerID != g_pChitin->cNetwork.m_idLocalPlayer) {
        do {
            rc = pGame->GetObjectArray()->GetDeny(nObject,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc != CGameObjectArray::SUCCESS) {
            return FALSE;
        }

        m_bInOnObjectDelete = TRUE;

        if (pObject->m_pArea == NULL) {
            rc = pGame->GetObjectArray()->Delete(nObject,
                CGameObjectArray::THREAD_ASYNCH,
                NULL,
                INFINITE);
            if (rc == CGameObjectArray::SUCCESS && pObject != NULL) {
                delete pObject;
            }
        } else {
            pObject->RemoveFromArea();
        }

        m_bInOnObjectDelete = FALSE;

        pGame->GetObjectArray()->ReleaseDeny(nObject,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    return TRUE;
}

// 0x4313E0
BOOLEAN CBaldurMessage::OnObjectDelete(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)dwSize;

    LONG nObject;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    // Only the host's deletion reaches a client.
    PLAYER_ID nHostID = g_pChitin->cNetwork.m_nHostPlayer == -1
        ? 0
        : g_pChitin->cNetwork.m_pPlayerID[g_pChitin->cNetwork.m_nHostPlayer];

    if (g_pChitin->cNetwork.GetPlayerID(nMsgFrom) != nHostID) {
        return FALSE;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
            *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID)),
            nObject)
        != TRUE) {
        return FALSE;
    }

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(nObject,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    m_bInOnObjectDelete = TRUE;

    if (pObject->m_pArea == NULL) {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(nObject,
            CGameObjectArray::THREAD_ASYNCH,
            NULL,
            INFINITE);
        if (rc == CGameObjectArray::SUCCESS && pObject != NULL) {
            delete pObject;
        }
    } else {
        pObject->RemoveFromArea();
    }

    m_bInOnObjectDelete = FALSE;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(nObject,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    return TRUE;
}

// 0x4319C0
BOOLEAN CBaldurMessage::OnSwapItemRequest(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    // The request after the 3-byte header:
    //   {BYTE source; DWORD remotePlayerID; DWORD remoteObjectID;
    //    SHORT slotNum; SHORT count; BYTE hasItem;
    //    [BYTE resRefLen; char resRef[]; WORD use1; WORD use2; WORD use3;
    //     WORD wear; DWORD flags]}
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;
    BYTE nSource = pMessage[nOffset];
    nOffset += sizeof(BYTE);
    DWORD nRemotePlayerID = *reinterpret_cast<DWORD*>(pMessage + nOffset);
    nOffset += sizeof(DWORD);
    DWORD nRemoteObjectID = *reinterpret_cast<DWORD*>(pMessage + nOffset);
    nOffset += sizeof(DWORD);

    // NOTE: The exe resolves the remote object right after the ids and BEFORE
    // parsing slotNum/count/hasItem (Find call at 0x431A1D, slotNum read at
    // 0x431A2E).
    LONG nLocalObjectID = 0;
    BOOLEAN bResult = g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
        nRemotePlayerID, nRemoteObjectID, nLocalObjectID);

    SHORT nSlotNum = *reinterpret_cast<SHORT*>(pMessage + nOffset);
    nOffset += sizeof(SHORT);
    SHORT nCount = *reinterpret_cast<SHORT*>(pMessage + nOffset);
    nOffset += sizeof(SHORT);
    BYTE bHasItem = pMessage[nOffset];
    nOffset += sizeof(BYTE);

    CItem* pItem = NULL;
    if (bHasItem == 1) {
        // NOTE: The original copies the resref into a 12-byte zeroed stack
        // buffer without a length check (0x431A52-0x431A88).
        BYTE szResRef[12] = { 0 };
        BYTE nResRefLen = pMessage[nOffset];
        nOffset += sizeof(BYTE);
        memcpy(szResRef, pMessage + nOffset, nResRefLen);
        nOffset += nResRefLen;

        WORD useCount1 = *reinterpret_cast<WORD*>(pMessage + nOffset);
        nOffset += sizeof(WORD);
        WORD useCount2 = *reinterpret_cast<WORD*>(pMessage + nOffset);
        nOffset += sizeof(WORD);
        WORD useCount3 = *reinterpret_cast<WORD*>(pMessage + nOffset);
        nOffset += sizeof(WORD);
        WORD wear = *reinterpret_cast<WORD*>(pMessage + nOffset);
        nOffset += sizeof(WORD);
        DWORD flags = *reinterpret_cast<DWORD*>(pMessage + nOffset);
        nOffset += sizeof(DWORD);

        pItem = new CItem(CResRef(szResRef), useCount1, useCount2, useCount3, wear, flags);
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CBaldurMessage.cpp
    // __LINE__: 6751
    UTIL_ASSERT_MSG(nOffset == dwSize, "cnt == dwSize");

    // The handler refuses to swap while the blocking-message loop runs.
    if (m_bInHandleBlockingMessages == TRUE) {
        bResult = FALSE;
    }

    // NOTE: The exe compares the low bytes (0x431B63 reads byte [chitin+0x10E0]).
    BOOLEAN bFromServer = static_cast<BYTE>(nMsgFrom) == static_cast<BYTE>(g_pChitin->cNetwork.m_nHostPlayer);
    STRREF errorCode = -1;

    if (bResult == TRUE) {
        switch (nSource) {
        case 0x47: { // SwapItemGround
            bResult = g_pBaldurChitin->GetObjectGame()->SwapItemGround(nLocalObjectID,
                nSlotNum,
                pItem,
                errorCode,
                nCount,
                bFromServer);
            break;
        }
        case 0x67: { // SwapItemPersonalInventory
            INT nPortrait = g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(nLocalObjectID);
            if (nPortrait == -1) {
                bResult = FALSE;
            } else {
                bResult = g_pBaldurChitin->GetObjectGame()->SwapItemPersonalInventory(nPortrait,
                    pItem,
                    nSlotNum,
                    errorCode,
                    nCount,
                    bFromServer,
                    TRUE);
            }
            break;
        }
        case 0x50: { // SwapItemPersonal
            INT nPortrait = g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(nLocalObjectID);
            if (nPortrait == -1) {
                bResult = FALSE;
            } else {
                bResult = g_pBaldurChitin->GetObjectGame()->SwapItemPersonal(nPortrait,
                    nSlotNum,
                    pItem,
                    errorCode,
                    nCount,
                    bFromServer);
            }
            break;
        }
        default:
            bResult = FALSE;
            break;
        }
    }

    SwapItemReply(nMsgFrom, bResult, pItem, errorCode);

    return TRUE;
}

// 0x431CA0
BOOLEAN CBaldurMessage::SwapItemReply(INT nMsgFrom, BOOLEAN bResult, CItem* pItem, STRREF errorCode)
{
    CString sPlayerName;
    CString sResRef;

    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    // {BYTE result; [BYTE hasItem; [BYTE resRefLen; char resRef[];
    //  WORD use1; WORD use2; WORD use3; WORD wear; DWORD flags]];
    //  DWORD errorCode}
    // NOTE: The second byte is "has an item", a local BOOLEAN in the dead
    // nMsgFrom argument slot (0x431D52-0x431D59), not the result again.
    BOOLEAN bHasItem = bResult == TRUE && pItem != NULL;

    DWORD dwSize;
    if (bResult != TRUE) {
        dwSize = 5;
    } else if (!bHasItem) {
        // A successful swap that leaves no item to return: {result, 0;
        // errorCode} (6 bytes).
        dwSize = 6;
    } else {
        pItem->GetResRef().CopyToString(sResRef);
        // NOTE: The original masks the length to a byte before adding 19
        // (0x431D3F-0x431D4E).
        dwSize = (sResRef.GetLength() & 0xFF) + 19;
    }

    BYTE* pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    DWORD nOffset = 0;

    pMessage[nOffset] = bResult;
    nOffset += sizeof(BYTE);

    if (bResult == TRUE) {
        pMessage[nOffset] = bHasItem;
        nOffset += sizeof(BYTE);

        if (bHasItem) {
            pMessage[nOffset] = static_cast<BYTE>(sResRef.GetLength());
            nOffset += sizeof(BYTE);

            memcpy(pMessage + nOffset, static_cast<const char*>(sResRef), sResRef.GetLength());
            nOffset += sResRef.GetLength();

            *reinterpret_cast<WORD*>(pMessage + nOffset) = pItem->GetUsageCount(0);
            nOffset += sizeof(WORD);
            *reinterpret_cast<WORD*>(pMessage + nOffset) = pItem->GetUsageCount(1);
            nOffset += sizeof(WORD);
            *reinterpret_cast<WORD*>(pMessage + nOffset) = pItem->GetUsageCount(2);
            nOffset += sizeof(WORD);
            *reinterpret_cast<WORD*>(pMessage + nOffset) = pItem->m_wear;
            nOffset += sizeof(WORD);
            *reinterpret_cast<DWORD*>(pMessage + nOffset) = pItem->m_flags;
            nOffset += sizeof(DWORD);
        }
    }

    *reinterpret_cast<DWORD*>(pMessage + nOffset) = errorCode;
    nOffset += sizeof(DWORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CBaldurMessage.cpp
    // __LINE__: 6935
    UTIL_ASSERT_MSG(nOffset == dwSize, "cnt == dwSize");

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_SWAPITEM,
        MSG_SUBTYPE_SWAPITEM_REPLY,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x432050
BOOLEAN CBaldurMessage::CharacterPartyOrderRequest()
{
    CString sHostName;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    LONG desired[CINFGAME_MAXCHARACTERS];
    for (INT nSlot = 0; nSlot < CINFGAME_MAXCHARACTERS; nSlot++) {
        desired[nSlot] = pGame->GetCharacterSlot(nSlot);
    }

    SHORT nOverflowCount = static_cast<SHORT>(pGame->m_characterOverflow.GetSize());

    // The exe allocates all three bench arrays up front, BEFORE the host
    // gate: ids from m_characterOverflow (0x432102), then the bench result
    // arrays the walk below fills (0x43210E ids-order objects, 0x43211A
    // players), and only then takes the host branch (0x432170-0x432184),
    // which leaks them there; ours frees them on both early returns.
    LONG* pOverflowIds = NULL;
    LONG* pOverflowObjects = NULL;
    PLAYER_ID* pOverflowPlayers = NULL;
    if (nOverflowCount != 0) {
        pOverflowIds = new LONG[nOverflowCount];
        pOverflowObjects = new LONG[nOverflowCount];
        pOverflowPlayers = new PLAYER_ID[nOverflowCount];
        for (SHORT nIndex = 0; nIndex < nOverflowCount; nIndex++) {
            pOverflowIds[nIndex] = static_cast<LONG>(reinterpret_cast<INT_PTR>(pGame->m_characterOverflow.GetAt(nIndex)));
        }
    }

    // The exe leaks the three arrays on the two early returns below; we free
    // them (a leak is not behaviour worth matching).
    auto freeBench = [&]() {
        delete[] pOverflowIds;
        delete[] pOverflowPlayers;
        delete[] pOverflowObjects;
    };

    // The host answers a roster change with the status broadcast instead of
    // asking itself.
    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        freeBench();
        return SendCharacterPartyOrderStatus();
    }

    if (g_pChitin->cNetwork.m_nHostPlayer == -1) {
        sHostName = "";
    } else {
        sHostName = g_pChitin->cNetwork.m_psPlayerName[g_pChitin->cNetwork.m_nHostPlayer];
    }

    if (strcmp(sHostName, "") == 0) {
        freeBench();
        return FALSE;
    }

    // The six slots and the bench are sent as {PLAYER_ID; LONG} remote pairs;
    // a slot with no object (or a failed share) is the (0, INVALID) pair.
    PLAYER_ID desiredPlayers[CINFGAME_MAXCHARACTERS];
    LONG desiredObjects[CINFGAME_MAXCHARACTERS];
    for (INT nSlot = 0; nSlot < CINFGAME_MAXCHARACTERS; nSlot++) {
        CGameObject* pObject;

        BYTE rc;
        do {
            rc = pGame->GetObjectArray()->GetShare(desired[nSlot],
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            desiredPlayers[nSlot] = pObject->m_remotePlayerID;
            desiredObjects[nSlot] = pObject->m_remoteObjectID;

            pGame->GetObjectArray()->ReleaseShare(desired[nSlot],
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        } else {
            desiredPlayers[nSlot] = 0;
            desiredObjects[nSlot] = CGameObjectArray::INVALID_INDEX;
        }
    }

    if (nOverflowCount != 0) {
        for (SHORT nIndex = 0; nIndex < nOverflowCount; nIndex++) {
            CGameObject* pObject;

            BYTE rc;
            do {
                rc = pGame->GetObjectArray()->GetShare(pOverflowIds[nIndex],
                    CGameObjectArray::THREAD_ASYNCH,
                    &pObject,
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc == CGameObjectArray::SUCCESS) {
                pOverflowPlayers[nIndex] = pObject->m_remotePlayerID;
                pOverflowObjects[nIndex] = pObject->m_remoteObjectID;

                pGame->GetObjectArray()->ReleaseShare(pOverflowIds[nIndex],
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            } else {
                pOverflowPlayers[nIndex] = 0;
                pOverflowObjects[nIndex] = CGameObjectArray::INVALID_INDEX;
            }
        }
    }

    DWORD dwSize = 6 * (sizeof(PLAYER_ID) + sizeof(LONG)) + sizeof(BYTE)
        + nOverflowCount * (sizeof(PLAYER_ID) + sizeof(LONG));
    BYTE* pMessage = CreateBuffer(dwSize);
    DWORD cnt = 0;

    for (INT nSlot = 0; nSlot < CINFGAME_MAXCHARACTERS; nSlot++) {
        *reinterpret_cast<PLAYER_ID*>(pMessage + cnt) = desiredPlayers[nSlot];
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(pMessage + cnt) = desiredObjects[nSlot];
        cnt += sizeof(LONG);
    }

    pMessage[cnt++] = static_cast<BYTE>(nOverflowCount);

    for (SHORT nIndex = 0; nIndex < nOverflowCount; nIndex++) {
        *reinterpret_cast<PLAYER_ID*>(pMessage + cnt) = pOverflowPlayers[nIndex];
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(pMessage + cnt) = pOverflowObjects[nIndex];
        cnt += sizeof(LONG);
    }

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_PLAYERCHAR_112,
        MSG_SUBTYPE_PLAYERCHAR_PARTYORDER_REQUEST,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    if (nOverflowCount != 0) {
        delete[] pOverflowIds;
        delete[] pOverflowPlayers;
        delete[] pOverflowObjects;
    }

    return TRUE;
}

// 0x4324E0
BOOLEAN CBaldurMessage::OnCharacterPartyOrderRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (g_pChitin->cNetwork.GetSessionHosting() != TRUE
        || !g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    LONG desired[CINFGAME_MAXCHARACTERS];
    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    for (INT nSlot = 0; nSlot < CINFGAME_MAXCHARACTERS; nSlot++) {
        PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
        cnt += sizeof(PLAYER_ID);

        LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        LONG localObjectID;
        if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
                remoteObjectID,
                localObjectID)
            == TRUE) {
            desired[nSlot] = localObjectID;
        } else {
            desired[nSlot] = CGameObjectArray::INVALID_INDEX;
        }
    }

    SHORT nOverflowCount = pData[cnt++];
    LONG* pOverflowIds = NULL;
    if (nOverflowCount != 0) {
        pOverflowIds = new LONG[nOverflowCount];
        for (SHORT nIndex = 0; nIndex < nOverflowCount; nIndex++) {
            PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
            cnt += sizeof(PLAYER_ID);

            LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
            cnt += sizeof(LONG);

            LONG localObjectID;
            if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
                    remoteObjectID,
                    localObjectID)
                == TRUE) {
                pOverflowIds[nIndex] = localObjectID;
            } else {
                pOverflowIds[nIndex] = CGameObjectArray::INVALID_INDEX;
            }
        }
    }

    g_pBaldurChitin->GetObjectGame()->ApplyPartyRoster(desired, nOverflowCount, pOverflowIds);

    if (nOverflowCount != 0) {
        delete[] pOverflowIds;
    }

    return TRUE;
}

// 0x432610
BOOLEAN CBaldurMessage::SendCharacterPartyOrderStatus()
{
    if (g_pChitin->cNetwork.GetSessionHosting() != TRUE
        || !g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    SendFullSettingsToClients(CString("")); // re-lint: disable RE002 (char-based CString in this tree; no _T in the tree)

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    LONG desired[CINFGAME_MAXCHARACTERS];
    for (INT nSlot = 0; nSlot < CINFGAME_MAXCHARACTERS; nSlot++) {
        desired[nSlot] = pGame->GetCharacterSlot(nSlot);
    }

    SHORT nOverflowCount = static_cast<SHORT>(pGame->m_characterOverflow.GetSize());
    LONG* pOverflowIds = NULL;
    PLAYER_ID* pOverflowPlayers = NULL;
    LONG* pOverflowObjects = NULL;
    if (nOverflowCount != 0) {
        // 0x4326c8-0x4326f0: the exe operator-new's all three arrays up front,
        // ids (new#1), overflow objects (new#2), overflow players (new#3),
        // before the character-share walk; keep ours in the same order.
        pOverflowIds = new LONG[nOverflowCount];
        pOverflowObjects = new LONG[nOverflowCount];
        pOverflowPlayers = new PLAYER_ID[nOverflowCount];
        for (SHORT nIndex = 0; nIndex < nOverflowCount; nIndex++) {
            pOverflowIds[nIndex] = static_cast<LONG>(reinterpret_cast<INT_PTR>(pGame->m_characterOverflow.GetAt(nIndex)));
        }
    }

    PLAYER_ID desiredPlayers[CINFGAME_MAXCHARACTERS];
    LONG desiredObjects[CINFGAME_MAXCHARACTERS];
    for (INT nSlot = 0; nSlot < CINFGAME_MAXCHARACTERS; nSlot++) {
        CGameObject* pObject;

        BYTE rc;
        do {
            rc = pGame->GetObjectArray()->GetShare(desired[nSlot],
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            desiredPlayers[nSlot] = pObject->m_remotePlayerID;
            desiredObjects[nSlot] = pObject->m_remoteObjectID;

            pGame->GetObjectArray()->ReleaseShare(desired[nSlot],
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        } else {
            desiredPlayers[nSlot] = 0;
            desiredObjects[nSlot] = CGameObjectArray::INVALID_INDEX;
        }
    }

    if (nOverflowCount != 0) {
        for (SHORT nIndex = 0; nIndex < nOverflowCount; nIndex++) {
            CGameObject* pObject;

            BYTE rc;
            do {
                rc = pGame->GetObjectArray()->GetShare(pOverflowIds[nIndex],
                    CGameObjectArray::THREAD_ASYNCH,
                    &pObject,
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc == CGameObjectArray::SUCCESS) {
                pOverflowPlayers[nIndex] = pObject->m_remotePlayerID;
                pOverflowObjects[nIndex] = pObject->m_remoteObjectID;

                pGame->GetObjectArray()->ReleaseShare(pOverflowIds[nIndex],
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            } else {
                pOverflowPlayers[nIndex] = 0;
                pOverflowObjects[nIndex] = CGameObjectArray::INVALID_INDEX;
            }
        }
    }

    DWORD dwSize = 6 * (sizeof(PLAYER_ID) + sizeof(LONG)) + sizeof(BYTE)
        + nOverflowCount * (sizeof(PLAYER_ID) + sizeof(LONG));
    BYTE* pMessage = CreateBuffer(dwSize);
    DWORD cnt = 0;

    for (INT nSlot = 0; nSlot < CINFGAME_MAXCHARACTERS; nSlot++) {
        *reinterpret_cast<PLAYER_ID*>(pMessage + cnt) = desiredPlayers[nSlot];
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(pMessage + cnt) = desiredObjects[nSlot];
        cnt += sizeof(LONG);
    }

    pMessage[cnt++] = static_cast<BYTE>(nOverflowCount);

    for (SHORT nIndex = 0; nIndex < nOverflowCount; nIndex++) {
        *reinterpret_cast<PLAYER_ID*>(pMessage + cnt) = pOverflowPlayers[nIndex];
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(pMessage + cnt) = pOverflowObjects[nIndex];
        cnt += sizeof(LONG);
    }

    g_pChitin->cNetwork.SendSpecificMessage(CString(""), // re-lint: disable RE002 (char-based CString in this tree; no _T in the tree)
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_PLAYERCHAR_112,
        MSG_SUBTYPE_PLAYERCHAR_PARTYORDER_STATUS,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    if (nOverflowCount != 0) {
        delete[] pOverflowIds;
        delete[] pOverflowPlayers;
        delete[] pOverflowObjects;
    }

    return TRUE;
}

// 0x432A10
BOOLEAN CBaldurMessage::OnCharacterPartyOrderStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)dwSize;

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE
        || !g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (nMsgFrom != static_cast<INT>(static_cast<BYTE>(g_pChitin->cNetwork.m_nHostPlayer))) {
        return FALSE;
    }

    LONG desired[CINFGAME_MAXCHARACTERS];
    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    for (INT nSlot = 0; nSlot < CINFGAME_MAXCHARACTERS; nSlot++) {
        PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
        cnt += sizeof(PLAYER_ID);

        LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        LONG localObjectID;
        if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
                remoteObjectID,
                localObjectID)
            == TRUE) {
            desired[nSlot] = localObjectID;
        } else {
            desired[nSlot] = CGameObjectArray::INVALID_INDEX;
        }
    }

    SHORT nOverflowCount = pData[cnt++];
    LONG* pOverflowIds = NULL;
    if (nOverflowCount != 0) {
        pOverflowIds = new LONG[nOverflowCount];
        for (SHORT nIndex = 0; nIndex < nOverflowCount; nIndex++) {
            PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
            cnt += sizeof(PLAYER_ID);

            LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
            cnt += sizeof(LONG);

            LONG localObjectID;
            if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
                    remoteObjectID,
                    localObjectID)
                == TRUE) {
                pOverflowIds[nIndex] = localObjectID;
            } else {
                pOverflowIds[nIndex] = CGameObjectArray::INVALID_INDEX;
            }
        }
    }

    g_pBaldurChitin->GetObjectGame()->ApplyPartyRoster(desired, nOverflowCount, pOverflowIds);

    CScreenWorld* pEngineWorld = g_pBaldurChitin->m_pEngineWorld;
    if (g_pChitin->pActiveEngine == pEngineWorld) {
        // NOTE: The exe compares the active panel id with CVidInf::GetType
        // (0x7ABB90), a shared function returning 0 (see
        // src/CScreenConnection.cpp:793).
        if (pEngineWorld->GetActivePanelID() == 0) {
            g_pBaldurChitin->GetObjectGame()->m_nCharacterOverflowCount = nOverflowCount;
            pEngineWorld->m_nPickPartyNumCharacters = -1;
            pEngineWorld->CheckEnableLeftPanel();
        }
    }

    if (nOverflowCount != 0) {
        delete[] pOverflowIds;
    }

    return TRUE;
}

// 0x432BA0
BOOLEAN CBaldurMessage::OnCharacterPartyOrderReply(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)dwSize;

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE
        || !g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (nMsgFrom != static_cast<INT>(static_cast<BYTE>(g_pChitin->cNetwork.m_nHostPlayer))) {
        return FALSE;
    }

    BOOLEAN bTimeout = pData[CNetwork::SPEC_MSG_HEADER_LENGTH];

    CScreenWorld* pEngineWorld = g_pBaldurChitin->m_pEngineWorld;
    if (g_pChitin->pActiveEngine == pEngineWorld) {
        // NOTE: The exe compares the active panel id with CVidInf::GetType
        // (0x7ABB90), a shared function returning 0 (see
        // src/CScreenConnection.cpp:793).
        if (pEngineWorld->GetActivePanelID() == 0) {
            pEngineWorld->m_nPickPartyNumCharacters = -1;
            pEngineWorld->CancelPopup();

            if (bTimeout == FALSE) {
                g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->StartTime();
                pEngineWorld->m_bPaused = FALSE;
            }
        }
    }

    return TRUE;
}

// 0x432C50
BOOLEAN CBaldurMessage::SendChatMessage(CString& sChatMessage)
{
    CString sMessage;
    CString sTarget;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        // Not connected: the chat answers the joke instead of the text.
        sTarget = "";
        sMessage = "You talking to me?";
    } else {
        CString sLocalName = g_pChitin->cNetwork.m_sLocalPlayerName;
        CString sName;
        INT nColon = sChatMessage.Find(":");
        BOOLEAN bTarget = FALSE;

        if (nColon != -1) {
            // A "name: text" whose name is a player in the session is a
            // whisper to that player.
            sName = sChatMessage.Left(nColon);
            bTarget = g_pChitin->cNetwork.FindPlayerIDByName(sName, FALSE) != 0;
        }

        if (bTarget) {
            sTarget = sName;
            sMessage = CString("[") + sLocalName + "->" + sName + "]:  " + sChatMessage.Mid(nColon + 1);
        } else {
            sTarget = "";
            sMessage = CString("[") + sLocalName + "]:  " + sChatMessage;
        }
    }

    // NOTE: The original does not write the decorated text back to the
    // caller's CString: the tail is `sMessage = sMessage + ""` (an identity
    // append whose temporary reuses the argument's dead stack slot).
    m_cChatBuffer.AddMessage(sMessage);

    if (g_pChitin->cNetwork.GetSessionOpen() == TRUE) {
        DWORD dwSize = sMessage.GetLength() + 1;
        BYTE* pMessage = CreateBuffer(dwSize);
        if (pMessage == NULL) {
            return FALSE;
        }

        *pMessage = static_cast<BYTE>(sMessage.GetLength());
        memcpy(pMessage + 1, static_cast<const char*>(sMessage), sMessage.GetLength());

        DWORD dwFlags = CNetwork::SEND_GUARANTEED;
        if (sTarget == "") {
            dwFlags |= CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_JOINING_PLAYERS;
        }

        g_pChitin->cNetwork.SendMessage_(sTarget, dwFlags, pMessage, dwSize);

        DestroyBuffer(pMessage);
    }

    return TRUE;
}

// 0x433080
BOOLEAN CBaldurMessage::OnChatMessage(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    CString sChatString;

    if (g_pChitin->cNetwork.GetSessionOpen()) {
        // FIXME: Unncessesary temporary.
        sChatString = CString(reinterpret_cast<char*>(pByteMessage + 1), dwSize - 1);
        m_cChatBuffer.AddMessage(sChatString);
        return TRUE;
    } else {
        return FALSE;
    }
}

// 0x433150
void CBaldurMessage::SetSignalDefaultSecondsToTimeout()
{
    m_dwSignalSecondsToTimeout = GetPrivateProfileIntA("Multiplayer",
        "Client Timeout",
        SIGNAL_SECONDSTOMPTIMEOUT,
        g_pBaldurChitin->GetIniFileName());

    if (m_dwSignalSecondsToTimeout <= 30 || m_dwSignalSecondsToTimeout > 9999) {
        m_dwSignalSecondsToTimeout = SIGNAL_SECONDSTOMPTIMEOUT;
    }
}

// 0x4331A0
BOOLEAN CBaldurMessage::RequestClientSignal(BYTE signalToSend)
{
    DWORD dwSize;
    INT nMsgPtr;
    BYTE* pData;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    dwSize = sizeof(BYTE) + sizeof(BOOLEAN);
    pData = CreateBuffer(dwSize);
    if (pData == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<BYTE*>(pData + nMsgPtr) = signalToSend;
    nMsgPtr += sizeof(BYTE);

    *reinterpret_cast<BOOLEAN*>(pData + nMsgPtr) = CInfGame::byte_8E7528;
    nMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_SIGNAL,
        MSG_SUBTYPE_SIGNAL_REQUEST,
        pData,
        dwSize);

    DestroyBuffer(pData);

    return TRUE;
}

// 0x4332B0
BOOLEAN CBaldurMessage::OnRequestClientSignal(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    BYTE signalType;
    INT nMsgPtr;

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    signalType = *reinterpret_cast<BYTE*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BYTE);

    CInfGame::byte_8E7528 = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr) != 0;
    nMsgPtr += sizeof(BOOLEAN);

    if (signalType == SIGNAL_END_GAME) {
        g_pBaldurChitin->m_pEngineConnection->ReadyEndCredits();
    }

    return SendSignal(SIGNAL_SERVER, signalType);
}

// 0x433310
BOOLEAN CBaldurMessage::RemoveSignalsFromQueue(BYTE signalType, BYTE signalData)
{
    BYTE nStartNewQueue;
    BYTE nEndNewQueue;
    BYTE cnt;

    nStartNewQueue = 0;
    nEndNewQueue = 0;
    for (cnt = 0; cnt < m_nSignalQueueSize; cnt++) {
        if (m_pnSignalFrom[cnt] != static_cast<BYTE>(0xFF)) {
            if (m_pnSignalType[cnt] == signalType && m_pnSignalData[cnt] == signalData) {
                m_pnSignalFrom[cnt] = -1;
                m_pnSignalType[cnt] = 0;
                m_pnSignalData[cnt] = 0;
            } else {
                if (cnt != nEndNewQueue) {
                    m_pnSignalFrom[nEndNewQueue] = m_pnSignalFrom[cnt];
                    m_pnSignalType[nEndNewQueue] = m_pnSignalType[cnt];
                    m_pnSignalData[nEndNewQueue] = m_pnSignalData[cnt];

                    m_pnSignalFrom[cnt] = -1;
                    m_pnSignalType[cnt] = 0;
                    m_pnSignalData[cnt] = 0;
                }
                nEndNewQueue++;
            }
        }
    }

    m_nSignalQueueStart = nStartNewQueue;
    m_nSignalQueueEnd = nEndNewQueue;

    return TRUE;
}

// 0x4333C0
BOOLEAN CBaldurMessage::SendSignal(BYTE signalType, BYTE signalToSend)
{
    CString sSendTo;
    DWORD dwSize;
    INT nMsgPtr;
    BYTE* pData;
    DWORD dwFlags;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    dwSize = sizeof(BYTE) + sizeof(BYTE);
    pData = CreateBuffer(dwSize);
    if (pData == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<BYTE*>(pData + nMsgPtr) = signalType;
    nMsgPtr += sizeof(BYTE);

    *reinterpret_cast<BYTE*>(pData + nMsgPtr) = signalToSend;
    nMsgPtr += sizeof(BYTE);

    if (signalType == SIGNAL_SERVER) {
        g_pChitin->cNetwork.GetHostPlayerName(sSendTo);
        dwFlags = CNetwork::SEND_GUARANTEED;
    } else {
        sSendTo = "";
        dwFlags = CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED;
    }

    g_pChitin->cNetwork.SendSpecificMessage(sSendTo,
        dwFlags,
        MSG_TYPE_SIGNAL,
        MSG_SUBTYPE_SIGNAL,
        pData,
        dwSize);

    DestroyBuffer(pData);

    // exe 0x433519: `mov al, 1` -- SendSignal reports success unconditionally
    // after the send (only the guard/NULL bails report failure, 0x433409 and
    // 0x43344e `xor al, al`, which ours matches).
    return TRUE;
}

// 0x433530
BOOLEAN CBaldurMessage::OnSignal(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    BYTE signalType;
    BYTE signalData;

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    signalType = *reinterpret_cast<BYTE*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BYTE);

    signalData = *reinterpret_cast<BYTE*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BYTE);

    m_pnSignalFrom[m_nSignalQueueEnd] = nMsgFrom;
    m_pnSignalType[m_nSignalQueueEnd] = signalType;
    m_pnSignalData[m_nSignalQueueEnd] = signalData;
    m_nSignalQueueEnd = (m_nSignalQueueEnd + 1) % m_nSignalQueueSize;

    return TRUE;
}

// 0x433580
BOOLEAN CBaldurMessage::NonBlockingWaitForSignal(BYTE signalType, BYTE signalToWaitFor)
{
    BOOLEAN bSignalled[CNETWORK_MAX_PLAYERS + 2];
    CString sPlayerName;
    INT nPlayer;
    BYTE cnt;
    INT nCount;

    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return -1;
    }

    // NOTE: Deviation. The original reads only the low byte of the host
    // player number, which makes its `== -1` test dead, and a host of -1
    // (0xFF) would then index past its eight-byte array and corrupt the
    // stack. Ours reads the whole INT and maps -1 to 0.
    INT nHostPlayer = g_pChitin->cNetwork.m_nHostPlayer;
    if (nHostPlayer == -1) {
        nHostPlayer = 0;
    }

    if (signalType == SIGNAL_SERVER) {
        for (nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
            bSignalled[nPlayer] = FALSE;
        }
        bSignalled[nHostPlayer] = TRUE;
    } else {
        for (nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
            bSignalled[nPlayer] = TRUE;
        }
        bSignalled[nHostPlayer] = FALSE;
    }

    cnt = m_nSignalQueueStart;
    nCount = 0;
    while (cnt != m_nSignalQueueEnd && nCount < m_nSignalQueueSize) {
        if (m_pnSignalType[cnt] == signalType && m_pnSignalData[cnt] == signalToWaitFor) {
            bSignalled[m_pnSignalFrom[cnt]] = TRUE;
        }
        cnt = (cnt + 1) % m_nSignalQueueSize;
        nCount++;
    }

    BOOLEAN bAllSignalled = TRUE;
    for (nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
        if (g_pChitin->cNetwork.GetPlayerID(nPlayer) != 0
            && !bSignalled[nPlayer]
            && bAllSignalled) {
            bAllSignalled = FALSE;
            g_pChitin->cNetwork.GetPlayerName(nPlayer, sPlayerName);
        }
    }

    if (bAllSignalled) {
        RemoveSignalsFromQueue(signalType, signalToWaitFor);
    } else {
        // Under the null service provider (ADR 0002) no peer sends signals,
        // so this branch finds no message.
        if (g_pChitin->cNetwork.PeekSpecificMessage(sPlayerName, MSG_TYPE_SIGNAL, MSG_SUBTYPE_SIGNAL) == TRUE) {
            DWORD dwSize;
            BYTE* pData = g_pChitin->cNetwork.FetchSpecificMessage(sPlayerName, MSG_TYPE_SIGNAL, MSG_SUBTYPE_SIGNAL, dwSize);
            BYTE nFrom = static_cast<BYTE>(g_pChitin->cNetwork.FindPlayerLocationByName(sPlayerName, FALSE));
            BYTE nType = pData[CNetwork::SPEC_MSG_HEADER_LENGTH];
            BYTE nData = pData[CNetwork::SPEC_MSG_HEADER_LENGTH + 1];
            m_pnSignalFrom[m_nSignalQueueEnd] = nFrom;
            m_pnSignalType[m_nSignalQueueEnd] = nType;
            m_pnSignalData[m_nSignalQueueEnd] = nData;
            m_nSignalQueueEnd = (m_nSignalQueueEnd + 1) % m_nSignalQueueSize;
            delete[] pData;
        }
    }

    return bAllSignalled;
}

// 0x4337D0
BYTE CBaldurMessage::KickOutWaitingForSignal(BYTE signalType, BYTE signalToWaitFor)
{
    CString sPlayerName;
    BOOLEAN signalReceived[CNETWORK_MAX_PLAYERS + 2];
    INT nHostPlayer;
    BYTE nQueue;
    INT nQueueChecked;
    BOOLEAN bComplete;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return -1;
    }

    // NOTE: Deviation. The original reads only the low byte of the host
    // player number, which makes its `== -1` test dead, and a host of -1
    // (0xFF) would then index past its eight-byte array and corrupt the
    // stack. Ours reads the whole INT and maps -1 to 0.
    nHostPlayer = g_pChitin->cNetwork.m_nHostPlayer;
    if (nHostPlayer == -1) {
        nHostPlayer = 0;
    }

    if (signalType == SIGNAL_SERVER) {
        for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
            signalReceived[nPlayer] = FALSE;
        }
        signalReceived[nHostPlayer] = TRUE;
    } else {
        for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
            signalReceived[nPlayer] = TRUE;
        }
        signalReceived[nHostPlayer] = FALSE;
    }

    nQueue = m_nSignalQueueStart;
    nQueueChecked = 0;
    if (nQueue != m_nSignalQueueEnd) {
        do {
            if (nQueueChecked >= m_nSignalQueueSize) {
                break;
            }

            if (m_pnSignalType[nQueue] == signalType
                && m_pnSignalData[nQueue] == signalToWaitFor) {
                signalReceived[m_pnSignalFrom[nQueue]] = TRUE;
            }

            nQueue = (nQueue + 1) % m_nSignalQueueSize;
            nQueueChecked++;
        } while (nQueue != m_nSignalQueueEnd);
    }

    bComplete = TRUE;
    for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
        if (g_pChitin->cNetwork.GetPlayerID(nPlayer) != 0
            && signalReceived[nPlayer] == FALSE
            && bComplete == TRUE) {
            bComplete = FALSE;
            g_pChitin->cNetwork.GetPlayerName(nPlayer, sPlayerName);
            KickPlayerRequest(sPlayerName);
        }
    }

    return TRUE;
}

// 0x433950
BOOLEAN CBaldurMessage::WaitForSignal(BYTE signalType, BYTE signalToWaitFor)
{
    CString sPlayerName;
    BOOLEAN signalReceived[CNETWORK_MAX_PLAYERS + 2];
    DWORD dwSize;
    BYTE* pMessage;
    BYTE nQueue;
    INT nQueueChecked;
    BOOLEAN bComplete;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // NOTE: Deviation. The original reads only the low byte of the host
    // player number (byte [chitin+0x10e0], 0x4339a6..0x4339ac). Its
    // `== -1` remap is dead: the byte is masked with `and edx,0xff`
    // (0x4339b6) before the compare against -1 (0x4339bc), so the remap
    // at 0x4339c1 can never run. With a host byte outside 0..5 the
    // original writes its pre-mark out of bounds past the six-byte
    // marked array (0x4339e6 / 0x433a00), corrupting the caller's
    // stack. Ours reads the same byte but keeps the guard: a host byte
    // outside 0..5 (including -1 = 0xFF) is treated as player 0, the
    // remap the original meant to do.
    const BYTE nHostByte = static_cast<BYTE>(g_pChitin->cNetwork.m_nHostPlayer);
    const BYTE nHostPlayer = nHostByte < CNETWORK_MAX_PLAYERS ? nHostByte : 0;

    if (signalType == SIGNAL_SERVER) {
        for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
            signalReceived[nPlayer] = FALSE;
        }
        signalReceived[nHostPlayer] = TRUE;
    } else {
        for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
            signalReceived[nPlayer] = TRUE;
        }
        signalReceived[nHostPlayer] = FALSE;
    }

    do {
        nQueue = m_nSignalQueueStart;
        nQueueChecked = 0;
        if (nQueue != m_nSignalQueueEnd) {
            do {
                if (nQueueChecked >= m_nSignalQueueSize) {
                    break;
                }

                if (m_pnSignalType[nQueue] == signalType
                    && m_pnSignalData[nQueue] == signalToWaitFor) {
                    signalReceived[m_pnSignalFrom[nQueue]] = TRUE;
                }

                nQueue = (nQueue + 1) % m_nSignalQueueSize;
                nQueueChecked++;
            } while (nQueue != m_nSignalQueueEnd);
        }

        bComplete = TRUE;
        for (INT nPlayer = 0; nPlayer < CNETWORK_MAX_PLAYERS; nPlayer++) {
            if (g_pChitin->cNetwork.GetPlayerID(nPlayer) != 0
                && signalReceived[nPlayer] == FALSE
                && bComplete == TRUE) {
                bComplete = FALSE;
                g_pChitin->cNetwork.GetPlayerName(nPlayer, sPlayerName);
            }
        }

        if (bComplete != TRUE) {
            if (g_pChitin->cNetwork.PeekSpecificMessage(sPlayerName, MSG_TYPE_SIGNAL, MSG_SUBTYPE_SIGNAL) == TRUE) {
                pMessage = g_pChitin->cNetwork.FetchSpecificMessage(sPlayerName,
                    MSG_TYPE_SIGNAL,
                    MSG_SUBTYPE_SIGNAL,
                    dwSize);

                m_pnSignalFrom[m_nSignalQueueEnd] = static_cast<BYTE>(g_pChitin->cNetwork.FindPlayerLocationByName(sPlayerName, FALSE));
                m_pnSignalType[m_nSignalQueueEnd] = pMessage[CNetwork::SPEC_MSG_HEADER_LENGTH];
                m_pnSignalData[m_nSignalQueueEnd] = pMessage[CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(BYTE)];
                m_nSignalQueueEnd = (m_nSignalQueueEnd + 1) % m_nSignalQueueSize;

                delete[] pMessage;
            } else {
                g_pChitin->m_bDisplayStale = TRUE;
                SleepEx(60, FALSE);
            }
        }

        if (!g_pChitin->cNetwork.GetSessionOpen()) {
            return FALSE;
        }
    } while (bComplete != TRUE);

    RemoveSignalsFromQueue(signalType, signalToWaitFor);

    return TRUE;
}

// 0x433BE0
BOOLEAN CBaldurMessage::SendProgressBarStatus(LONG nActionProgress, LONG nActionTarget, BOOLEAN bWaiting, LONG nWaitingReason, BOOLEAN bTimeoutVisible, DWORD nSecondsToTimeout)
{
    DWORD dwSize;
    INT nMsgPtr;
    BYTE* pData;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    dwSize = sizeof(LONG)
        + sizeof(LONG)
        + sizeof(BOOLEAN)
        + sizeof(LONG)
        + sizeof(BOOLEAN)
        + sizeof(DWORD);
    pData = CreateBuffer(dwSize);
    if (pData == NULL) {
        return FALSE;
    }

    nMsgPtr = 0;

    *reinterpret_cast<LONG*>(pData + nMsgPtr) = nActionProgress;
    nMsgPtr += sizeof(LONG);

    *reinterpret_cast<LONG*>(pData + nMsgPtr) = nActionTarget;
    nMsgPtr += sizeof(LONG);

    *reinterpret_cast<BOOLEAN*>(pData + nMsgPtr) = bWaiting;
    nMsgPtr += sizeof(BOOLEAN);

    *reinterpret_cast<LONG*>(pData + nMsgPtr) = nWaitingReason;
    nMsgPtr += sizeof(LONG);

    *reinterpret_cast<BOOLEAN*>(pData + nMsgPtr) = bTimeoutVisible;
    nMsgPtr += sizeof(BOOLEAN);

    *reinterpret_cast<DWORD*>(pData + nMsgPtr) = nSecondsToTimeout;
    nMsgPtr += sizeof(DWORD);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_PROGRESSBAR,
        MSG_SUBTYPE_PROGRESSBAR_STATUS,
        pData,
        dwSize);

    DestroyBuffer(pData);

    return TRUE;
}

// 0x433D30
BOOLEAN CBaldurMessage::OnProgressBarStatus(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    SHORT nSender;
    LONG nActionProgress;
    LONG nActionTarget;
    BOOLEAN bWaiting;
    LONG nWaitingReason;
    BOOLEAN bTimeoutVisible;
    DWORD nSecondsToTimeout;

    nSender = static_cast<SHORT>(nMsgFrom);

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    nActionProgress = *reinterpret_cast<LONG*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(LONG);

    nActionTarget = *reinterpret_cast<LONG*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(LONG);

    bWaiting = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    nWaitingReason = *reinterpret_cast<LONG*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(LONG);

    bTimeoutVisible = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    // One byte (0x433D5A, widened at 0x433DDA) of the DWORD the sender writes.
    nSecondsToTimeout = *reinterpret_cast<BYTE*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(DWORD);

    g_pChitin->cProgressBar.SetRemoteActionProgress(nSender, nActionProgress);
    g_pChitin->cProgressBar.SetRemoteActionTarget(nSender, nActionTarget);
    g_pChitin->cProgressBar.SetRemoteWaiting(nSender, bWaiting);
    g_pChitin->cProgressBar.SetRemoteWaitingReason(nSender, nWaitingReason);

    if (nMsgFrom == g_pChitin->cNetwork.m_nHostPlayer) {
        g_pChitin->cProgressBar.m_bTimeoutVisible = bTimeoutVisible;
        g_pChitin->cProgressBar.m_nSecondsToTimeout = nSecondsToTimeout;
    }

    return TRUE;
}

// 0x433DF0
BOOLEAN CBaldurMessage::SendDialogRequestToServer(BOOLEAN bTestPermission)
{
    DWORD dwSize;
    INT nMsgPtr;
    BYTE* pData;
    BOOLEAN bValue;
    CString sHostName;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        m_bDialogRequestPending = FALSE;
        return FALSE;
    }

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        if (g_pBaldurChitin->m_pEngineWorld->m_bPaused == TRUE) {
            m_bDialogRequestPending = FALSE;
            return FALSE;
        }

        if (g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode == 386
            || g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode == 1282) {
            m_bDialogRequestPending = FALSE;
            return FALSE;
        }

        if (g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bHostPermittedDialog == TRUE) {
            m_bDialogRequestPending = FALSE;
            return DIALOG_NOT_PERMITTED;
        }

        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_nHostPermittedDialogDelay = 0;
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bHostPermittedDialog = TRUE;
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog = g_pChitin->cNetwork.m_idLocalPlayer;
        m_bDialogRequestPending = TRUE;
        m_bDialogReplyValue = TRUE;
        m_bDialogReplyReturned = TRUE;
        m_nDialogReplyUpdates = 5;

        return TRUE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        m_bDialogRequestPending = FALSE;
        return FALSE;
    }

    if (!m_bDialogRequestPending) {
        dwSize = sizeof(BOOLEAN);
        pData = CreateBuffer(dwSize);
        if (pData == NULL) {
            m_bDialogRequestPending = FALSE;
            return FALSE;
        }

        nMsgPtr = 0;

        *reinterpret_cast<BOOLEAN*>(pData + nMsgPtr) = bTestPermission;
        nMsgPtr += sizeof(BOOLEAN);

        g_pChitin->cNetwork.SendSpecificMessage(sHostName,
            CNetwork::SEND_GUARANTEED,
            MSG_TYPE_DIALOG,
            MSG_SUBTYPE_DIALOG_PERMIT_REQUEST,
            pData,
            dwSize);

        DestroyBuffer(pData);

        m_bDialogRequestPending = TRUE;
        m_bDialogReplyReturned = FALSE;
        m_nDialogReplyUpdates = 0;
        return DIALOG_REQUESTPENDING;
    }

    if (m_bDialogReplyReturned == TRUE) {
        m_bDialogReplyReturned = FALSE;
        m_nDialogReplyUpdates = 0;
        m_bDialogRequestPending = 0;
        return m_bDialogReplyValue;
    }

    if (!g_pChitin->cNetwork.PeekSpecificMessage(sHostName, MSG_TYPE_DIALOG, MSG_SUBTYPE_DIALOG_PERMIT_REPLY)) {
        return DIALOG_REQUESTPENDING;
    }

    pData = g_pChitin->cNetwork.FetchSpecificMessage(sHostName,
        MSG_TYPE_DIALOG,
        MSG_SUBTYPE_DIALOG_PERMIT_REPLY,
        dwSize);
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        bValue = FALSE;
    } else {
        // NOTE: Uninline.
        bValue = OnDialogReplyFromServer(pData, dwSize);
    }

    m_bDialogReplyReturned = FALSE;

    delete[] pData;

    m_bDialogRequestPending = FALSE;
    return bValue;
}

// 0x434110
BOOLEAN CBaldurMessage::OnDialogRequestToServer(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    INT nMsgPtr;
    CString sPlayerName;
    BOOLEAN bTestPermission;
    BOOLEAN bPermitDialog;
    BYTE* pReturnMessage;
    DWORD dwReturnSize;
    INT nRetMsgPtr;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    bPermitDialog = g_pBaldurChitin->GetBaldurMessage()->m_bInHandleBlockingMessages != TRUE;
    if (g_pBaldurChitin->m_pEngineWorld->m_bPaused == TRUE) {
        bPermitDialog = FALSE;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode == 386
        || g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode == 1282) {
        bPermitDialog = FALSE;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bHostPermittedDialog == TRUE) {
        bPermitDialog = FALSE;
    }

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    bTestPermission = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    if (bTestPermission == TRUE) {
        if (!g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::DIALOG)) {
            bPermitDialog = DIALOG_NOT_PERMITTED;
        }
    }

    if (bPermitDialog == TRUE) {
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_nHostPermittedDialogDelay = 0;
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bHostPermittedDialog = TRUE;
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog = g_pChitin->cNetwork.GetPlayerID(nMsgFrom);
    }

    dwReturnSize = sizeof(BOOLEAN);
    pReturnMessage = CreateBuffer(dwReturnSize);
    if (pReturnMessage == NULL) {
        return FALSE;
    }

    nRetMsgPtr = 0;

    // FIXME: Redunant.
    *reinterpret_cast<BOOLEAN*>(pReturnMessage + nRetMsgPtr) = 0;

    *reinterpret_cast<BOOLEAN*>(pReturnMessage + nRetMsgPtr) = bPermitDialog;
    nRetMsgPtr += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_DIALOG,
        MSG_SUBTYPE_DIALOG_PERMIT_REPLY,
        pReturnMessage,
        dwReturnSize);

    DestroyBuffer(pReturnMessage);

    return TRUE;
}

// 0x434300
BOOLEAN CBaldurMessage::OnDialogReplyFromServer(BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    BOOLEAN bValue;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    bValue = *reinterpret_cast<BOOLEAN*>(pByteMessage + cnt);
    cnt += sizeof(BOOLEAN);

    m_bDialogReplyValue = bValue;
    m_bDialogReplyReturned = TRUE;
    m_nDialogReplyUpdates = 5;

    return bValue;
}

// 0x434350
BOOLEAN CBaldurMessage::DialogRequestKillOrUse()
{
    INT location;
    CString sPlayerName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    location = g_pChitin->cNetwork.FindPlayerLocationByID(g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog, FALSE);
    if (location != -1) {
        g_pChitin->cNetwork.GetPlayerName(location, sPlayerName);
        g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
            CNetwork::SEND_GUARANTEED,
            MSG_TYPE_DIALOG,
            MSG_SUBTYPE_DIALOG_KILL_OR_USE,
            NULL,
            0);
    } else {
        CancelDialogRequestToServer();
    }

    return TRUE;
}

// 0x434480
BOOLEAN CBaldurMessage::OnDialogRequestKillOrUse(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode != 386
        && g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode != 1282) {
        CancelDialogRequestToServer();
    }

    return TRUE;
}

// 0x4344D0
BOOLEAN CBaldurMessage::CancelDialogRequestToServer()
{
    BYTE* pMessage;
    DWORD dwSize;
    INT nMsgPtr;
    CString sHostName;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.GetSessionHosting()) {
        if (g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog == g_pChitin->cNetwork.m_idLocalPlayer) {
            g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_nHostPermittedDialogDelay = 0;
            g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bHostPermittedDialog = FALSE;
            g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog = 0;
        }
    } else {
        g_pChitin->cNetwork.GetHostPlayerName(sHostName);

        dwSize = sizeof(BYTE);
        pMessage = CreateBuffer(dwSize);
        if (pMessage == NULL) {
            return FALSE;
        }

        nMsgPtr = 0;

        *reinterpret_cast<BYTE*>(pMessage + nMsgPtr) = 1;
        nMsgPtr += sizeof(BYTE);

        g_pChitin->cNetwork.SendSpecificMessage(sHostName,
            CNetwork::SEND_GUARANTEED,
            MSG_TYPE_DIALOG,
            MSG_SUBTYPE_DIALOG_CANCEL_REQUEST,
            pMessage,
            dwSize);

        DestroyBuffer(pMessage);
    }

    m_bDialogRequestPending = FALSE;
    m_bDialogReplyValue = FALSE;
    m_bDialogReplyReturned = FALSE;
    m_nDialogReplyUpdates = 0;

    return TRUE;
}

// 0x434680
BOOLEAN CBaldurMessage::OnCancelDialogRequestToServer(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    // FIXME: Unused.
    CString sPlayerName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog == g_pChitin->cNetwork.GetPlayerID(nMsgFrom)) {
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_nHostPermittedDialogDelay = 0;
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bHostPermittedDialog = FALSE;
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog = 0;
    }

    return TRUE;
}

// 0x434770
BOOLEAN CBaldurMessage::SendPauseRequestToServer(BOOLEAN bVisualPause, BOOLEAN bPauseToBeSetTo)
{
    BYTE* pMessage;
    DWORD cnt;
    DWORD dwSize;
    CString sHostName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        m_bDialogRequestPending = FALSE;
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN) + sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BOOLEAN*>(pMessage + cnt) = bVisualPause;
    cnt += sizeof(BOOLEAN);

    *reinterpret_cast<BOOLEAN*>(pMessage + cnt) = bPauseToBeSetTo;
    cnt += sizeof(BOOLEAN);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_PAUSING,
        MSG_SUBTYPE_PAUSING_PERMIT_REQUEST,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x4348C0
BOOLEAN CBaldurMessage::OnPauseRequestToServer(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    BOOLEAN bPauseToBeSetTo;
    DWORD nMsgPtr;
    CString sPlayerName;
    BOOLEAN bVisualPause;
    BOOLEAN bPermitPause;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    nMsgPtr = CNetwork::SPEC_MSG_HEADER_LENGTH;

    bVisualPause = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    bPauseToBeSetTo = *reinterpret_cast<BOOLEAN*>(pMessage + nMsgPtr);
    nMsgPtr += sizeof(BOOLEAN);

    bPermitPause = TRUE;
    if (g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode == 386
        || g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode == 1282) {
        bPermitPause = FALSE;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bHostPermittedDialog == TRUE) {
        bPermitPause = FALSE;
    }

    if (!g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::PAUSING)) {
        bPermitPause = FALSE;
    }

    if (g_pBaldurChitin->m_pEngineWorld->m_bPaused == TRUE
        && g_pBaldurChitin->m_pEngineWorld->m_bHardPaused == TRUE) {
        bPermitPause = FALSE;
    }

    if (g_pBaldurChitin->m_pEngineWorld->m_bPaused != bPauseToBeSetTo
        && bPermitPause == TRUE) {
        g_pBaldurChitin->m_pEngineWorld->TogglePauseGame(bVisualPause,
            1,
            g_pChitin->cNetwork.GetPlayerID(nMsgFrom));
    }

    return TRUE;
}

// 0x434A20
BOOLEAN CBaldurMessage::PauseAnnounceStatus(BOOLEAN bHardPauseStatus, BOOLEAN bPauseStatus, PLAYER_ID idPauser)
{
    DWORD dwSize;
    DWORD cnt;
    BYTE* pMessage;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN)
        + sizeof(BOOLEAN)
        + sizeof(PLAYER_ID);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BOOLEAN*>(pMessage + cnt) = bHardPauseStatus;
    cnt += sizeof(BOOLEAN);

    *reinterpret_cast<BOOLEAN*>(pMessage + cnt) = bPauseStatus;
    cnt += sizeof(BOOLEAN);

    *reinterpret_cast<PLAYER_ID*>(pMessage + cnt) = idPauser;
    cnt += sizeof(PLAYER_ID);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_PAUSING,
        MSG_SUBTYPE_PAUSING_ANNOUNCE,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x434B30
BOOLEAN CBaldurMessage::OnPauseAnnounceStatus(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
{
    DWORD cnt;
    BOOLEAN bHardPausingStatus;
    BOOLEAN bPausingStatus;
    PLAYER_ID idPausingPlayer;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    bHardPausingStatus = *reinterpret_cast<BOOLEAN*>(pMessage + cnt);
    cnt += sizeof(BOOLEAN);

    bPausingStatus = *reinterpret_cast<BOOLEAN*>(pMessage + cnt);
    cnt += sizeof(BOOLEAN);

    idPausingPlayer = *reinterpret_cast<PLAYER_ID*>(pMessage + cnt);
    cnt += sizeof(PLAYER_ID);

    if (g_pBaldurChitin->m_pEngineWorld->m_bPaused == bPausingStatus) {
        g_pBaldurChitin->m_pEngineWorld->m_bPaused = !bPausingStatus;
    }

    g_pBaldurChitin->m_pEngineWorld->TogglePauseGame(0, 0, idPausingPlayer);

    return TRUE;
}

// NOTE: Might be static in `CMessage`.
//
// 0x434D80
BOOLEAN CBaldurMessage::OnChapterRequestToServer(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    BYTE nChapter = pData[3];
    BYTE nResRefLength = pData[4];
    BYTE resRef[8] = {};
    // The original copies the wire length into a 9-byte stack buffer
    // without checking it; bounded to the resref's 8 bytes here (P4-10).
    memcpy(resRef, pData + 5, nResRefLength < sizeof(resRef) ? nResRefLength : sizeof(resRef));

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // The pending-chapter switch only fires when the chapter cannot start at
    // once (a loaded/cut-scene save, a permitted dialog or a hard pause).
    BOOL bCanStart = TRUE;
    if (pGame->m_gameSave.m_mode == 0x182 || pGame->m_gameSave.m_mode == 0x502) {
        bCanStart = FALSE;
    }
    if (pGame->m_multiplayerSettings.m_bHostPermittedDialog == TRUE) {
        bCanStart = FALSE;
    }
    if (g_pBaldurChitin->m_pEngineWorld->m_bHardPaused == TRUE) {
        bCanStart = FALSE;
    }

    if (pGame->GetCurrentChapter() < static_cast<INT>(nChapter)) {
        if (!bCanStart || g_pBaldurChitin->m_pEngineWorld->m_bHardPaused == TRUE) {
            g_pBaldurChitin->m_pEngineWorld->SetPendingChapterChange(nChapter, resRef);
        }
    }

    if (pGame->GetCurrentChapter() < static_cast<INT>(nChapter) && bCanStart
        && g_pBaldurChitin->m_pEngineWorld->m_bHardPaused != TRUE) {
        g_pBaldurChitin->m_pEngineChapter->StartChapterMultiplayerHost(nChapter, resRef);
    }

    return TRUE;
}

// 0x434EB0
BOOLEAN CBaldurMessage::ChapterAnnounceStatus(BYTE nChapter, CResRef cResRef)
{
    CString sResRef;
    BYTE* pByteMessage;
    DWORD nLength;
    DWORD dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    // The payload is {BYTE nChapter; BYTE length; chars of the resref}.
    cResRef.CopyToString(sResRef);

    nLength = sResRef.GetLength();
    dwSize = sizeof(BYTE) + sizeof(BYTE) + (nLength & 0xFF);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    *reinterpret_cast<BYTE*>(pByteMessage) = nChapter;
    *(pByteMessage + sizeof(BYTE)) = static_cast<BYTE>(nLength);

    // NOTE: The original copies and sends the full length, not the low byte
    // the buffer was sized with (a resref is at most 8, so they agree).
    memcpy(pByteMessage + sizeof(BYTE) + sizeof(BYTE),
        sResRef.GetBuffer(nLength),
        nLength);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""), // re-lint: disable RE002 (char-based CString in this tree; no _T in the tree)
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_CHAPTER,
        MSG_SUBTYPE_CHAPTER_ANNOUNCE_STATUS,
        pByteMessage,
        nLength + sizeof(BYTE) + sizeof(BYTE));

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x435040
BOOLEAN CBaldurMessage::OnChapterAnnounceStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    BYTE nChapter = pData[3];
    BYTE nResRefLength = pData[4];
    BYTE resRefBytes[8] = {};
    // The original copies the wire length into a 9-byte stack buffer
    // without checking it; bounded to the resref's 8 bytes here (P4-10).
    memcpy(resRefBytes, pData + 5, nResRefLength < sizeof(resRefBytes) ? nResRefLength : sizeof(resRefBytes));

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    pGame->SetCurrentChapter(nChapter);

    g_pChitin->pActiveEngine->SelectEngine(g_pBaldurChitin->m_pEngineChapter);

    CResRef resRef(resRefBytes);
    g_pBaldurChitin->m_pEngineChapter->StartChapter(resRef);

    return TRUE;
}

// 0x435150
BOOLEAN CBaldurMessage::SendMapWorldStartRequest(SHORT nDirection)
{
    // The client's half of the map-world start: only a connected machine that
    // does not host the session asks. The host branch of the caller skips this
    // and announces the start itself (SendMapWorldAnnounceStatus 0x4354E0);
    // the host side of the exchange is OnMapWorldStartRequest (0x4352A0).
    if (g_pChitin->cNetwork.m_bConnectionEstablished == FALSE
        || g_pChitin->cNetwork.m_bIsHost == TRUE) {
        return FALSE;
    }

    // NOTE: The original reads the host player's name straight out of the
    // session (name array chitin+0x1088 indexed by chitin+0x10E0), the same
    // GetHostPlayerName the neighbouring senders use.
    CString sHostName;
    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    BYTE* pByteMessage = CreateBuffer(sizeof(DWORD));
    if (pByteMessage == NULL) {
        return FALSE;
    }

    // The body is the leaving edge as a sign-extended DWORD; the host reads it
    // back as a SHORT in OnMapWorldStartRequest.
    *reinterpret_cast<DWORD*>(pByteMessage) = nDirection;

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MAPWORLD,
        MSG_SUBTYPE_MAPWORLD_START_REQUEST,
        pByteMessage,
        sizeof(DWORD));

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x4352A0
BOOLEAN CBaldurMessage::OnMapWorldStartRequest(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    // The original never touches its receiver (`this`) or dwSize; every state
    // below is reached through the chitin globals. The message body is the
    // requester's facing as a DWORD just past the specific-message header.
    if (g_pChitin->cNetwork.m_bConnectionEstablished == FALSE
        || g_pChitin->cNetwork.m_bIsHost == FALSE) {
        return FALSE;
    }

    DWORD nFacing = *(DWORD*)(pByteMessage + CNetwork::SPEC_MSG_HEADER_LENGTH);

    // Same permission test CScreenWorld applies before starting the map world
    // on its own: save mode 386/1282, or the host busy in a permitted dialog.
    BOOLEAN bPermitted = TRUE;
    if (g_pBaldurChitin->m_pObjectGame->GetGameSave()->m_mode == 386
        || g_pBaldurChitin->m_pObjectGame->GetGameSave()->m_mode == 1282) {
        bPermitted = FALSE;
    }
    if (g_pBaldurChitin->m_pObjectGame->GetMultiplayerSettings()->m_bHostPermittedDialog == TRUE) {
        bPermitted = FALSE;
    }

    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    PLAYER_ID idController = g_pChitin->cNetwork.GetPlayerID(nMsgFrom);

    // Hard-paused or not permitted: record the request as pending instead of
    // starting the map world now; the screen world picks it up later.
    if (pWorld->m_bHardPaused == TRUE || bPermitted == FALSE) {
        pWorld->SetPendingMapWorld(idController, static_cast<SHORT>(nFacing));
    } else {
        pWorld->StartMapWorldMultiplayerHost(idController, static_cast<SHORT>(nFacing));
    }

    return TRUE;
}

// 0x435360
BOOLEAN CBaldurMessage::SendMapWorldCancelRequestToServer()
{
    CString sHostName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MAPWORLD,
        MSG_SUBTYPE_MAPWORLD_CANCEL_REQUEST,
        NULL,
        0);

    return TRUE;
}

// 0x435470
BOOLEAN CBaldurMessage::OnMapWorldCancelRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)pData;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    if (g_pChitin->pActiveEngine == g_pBaldurChitin->m_pEngineWorldMap) {
        SendMapWorldAnnounceStatus(FALSE, 0, 0);
        g_pBaldurChitin->m_pEngineWorldMap->StopWorldMap(FALSE);
        g_pChitin->pActiveEngine->SelectEngine(g_pBaldurChitin->m_pEngineWorld);
    }

    return TRUE;
}

// 0x4354E0
BOOLEAN CBaldurMessage::SendMapWorldAnnounceStatus(BOOLEAN bActive, PLAYER_ID idController, LONG nLeavingEdge)
{
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN)
        + sizeof(PLAYER_ID)
        + sizeof(LONG);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BOOLEAN*>(pByteMessage + cnt) = bActive;
    cnt += sizeof(BOOLEAN);

    *reinterpret_cast<PLAYER_ID*>(pByteMessage + cnt) = idController;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(pByteMessage + cnt) = nLeavingEdge;
    cnt += sizeof(LONG);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""), // re-lint: disable RE002 (char-based CString in this tree; no _T in the tree)
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_MAPWORLD,
        MSG_SUBTYPE_MAPWORLD_ANNOUNCE_STATUS,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// FIXME: `sAreaResRef` should be reference.
//
// 0x4355F0
BOOLEAN CBaldurMessage::OnMapWorldAnnounceStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    BOOLEAN bStart = pData[3];
    LONG nFacing = *reinterpret_cast<LONG*>(pData + 4);
    DWORD nLeavingEdge = *reinterpret_cast<DWORD*>(pData + 8);

    CScreenWorldMap* pWorldMap = g_pBaldurChitin->m_pEngineWorldMap;

    if (g_pChitin->pActiveEngine != pWorldMap) {
        if (bStart == TRUE) {
            pWorldMap->StartWorldMap(1,
                nLeavingEdge,
                nFacing == g_pChitin->cNetwork.m_idLocalPlayer);
            g_pChitin->pActiveEngine->SelectEngine(pWorldMap);
        }
        return TRUE;
    }

    if (bStart == FALSE) {
        pWorldMap->StopWorldMap(FALSE);
        g_pChitin->pActiveEngine->SelectEngine(g_pBaldurChitin->m_pEngineWorld);
    } else {
        pWorldMap->StopWorldMap(FALSE);
        pWorldMap->StartWorldMap(1,
            nLeavingEdge,
            nFacing == g_pChitin->cNetwork.m_idLocalPlayer);
    }

    return TRUE;
}

// 0x4358B0
BOOLEAN CBaldurMessage::OnMapWorldTravelAnnounce(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (g_pChitin->cNetwork.GetSessionHosting() != TRUE
        || !g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CScreenWorldMap* pWorldMap = g_pBaldurChitin->m_pEngineWorldMap;

    // Payload: area resref (length-prefixed), the current world link, the
    // entry point (length-prefixed), the leaving edge (WORD), the
    // random-encounter flag (BYTE) and the travel time (DWORD).
    BYTE nAreaLength = pData[3];
    BYTE areaResRef[8] = {};
    // The original copies the wire length into the buffer unchecked; bounded
    // to the resref's 8 bytes here (P4-10).
    memcpy(areaResRef, pData + 4, nAreaLength < sizeof(areaResRef) ? nAreaLength : sizeof(areaResRef));

    DWORD nCurrentWorldLink = *reinterpret_cast<DWORD*>(pData + 4 + nAreaLength);

    BYTE nEntryLength = pData[8 + nAreaLength];
    // P4-10: the entry-point string is read with the wire length; bound the
    // read to the bytes actually received.
    DWORD nEntryOffset = 9 + nAreaLength;
    DWORD nEntryAvailable = dwSize > nEntryOffset ? dwSize - nEntryOffset : 0;
    DWORD nEntryCopyLength = nEntryLength < nEntryAvailable
        ? nEntryLength
        : nEntryAvailable;
    CString sEntryPoint(reinterpret_cast<const char*>(pData + nEntryOffset), nEntryCopyLength);

    DWORD nFixedOffset = nEntryOffset + nEntryLength;
    WORD nEdge = *reinterpret_cast<WORD*>(pData + nFixedOffset);
    BOOLEAN bRandomEncounter = pData[nFixedOffset + 2];
    DWORD nTravelTime = *reinterpret_cast<DWORD*>(pData + nFixedOffset + 3);

    // The travel announce auto-saves the game first (0x4359B1-0x435A7E). The
    // block is the same one CGameSprite::LeaveAreaName already ports: the
    // exe reads the 3D-accelerated flag of the video mode, syncs a frame in
    // the software path and saves with the progress bar and a screen grab.
    pGame->m_sSaveGame = CInfGame::AUTO_SAVE_NAME;
    CScreenCharacter::SAVE_NAME = CInfGame::AUTO_SAVE_NAME;

    if (g_pChitin->cNetwork.m_nServiceProvider == CNetwork::SERV_PROV_NULL) {
        pGame->field_366E = 1;
        pGame->field_50DC = 0;
        if (!g_pChitin->cVideo.m_bIs3dAccelerated) {
            if (!pGame->field_50D8) {
                pGame->SynchronousUpdate();
            }
            pGame->field_50D8 = TRUE;
        }
    }

    pGame->SaveGame(TRUE, FALSE, TRUE);

    if (g_pChitin->cNetwork.m_nServiceProvider == CNetwork::SERV_PROV_NULL
        && g_pChitin->cVideo.m_bIs3dAccelerated) {
        pGame->field_366E = 1;
        pGame->field_50DC = 1;
        // NOTE: The original tests the 3D flag again here, set; the sync
        // below never runs (kept as written).
        if (!g_pChitin->cVideo.m_bIs3dAccelerated) {
            if (!pGame->field_50D8) {
                pGame->SynchronousUpdate();
            }
            pGame->field_50D8 = TRUE;
        }
    }

    CResRef cResArea(areaResRef);
    pGame->m_gameSave.m_cResCurrentWorldArea = cResArea;
    pGame->m_gameSave.m_nCurrentWorldLink = nCurrentWorldLink;

    pWorldMap->MoveToArea(sEntryPoint, cResArea, nEdge, bRandomEncounter, nTravelTime);
    pWorldMap->StopWorldMap(FALSE);
    g_pChitin->pActiveEngine->SelectEngine(g_pBaldurChitin->m_pEngineWorld);

    // The random-encounter byte also gates the area-entry text and sound.
    if (bRandomEncounter != FALSE) {
        STR_RES strRes;
        g_pBaldurChitin->m_cTlkTable.Fetch(0x406D, strRes);

        CString sName;
        g_pBaldurChitin->m_pEngineWorld->DisplayText(sName, strRes.szText, -1, FALSE);

        strRes.cSound.SetFireForget(TRUE);
        strRes.cSound.SetChannel(5, 0);
        strRes.cSound.Play(FALSE);
    }

    return TRUE;
}

// 0x435E00
BOOLEAN CBaldurMessage::OnMapWorldTravelRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    // The original (0x435E00) performs no session or role check on this path;
    // unlike the announce handler it trusts the message pump that dispatched
    // it (emulation-measured against 0x435e00-0x43604d).

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CScreenWorldMap* pWorldMap = g_pBaldurChitin->m_pEngineWorldMap;

    BYTE nAreaLength = pData[3];
    BYTE areaResRef[8] = {};
    // The original copies the wire length into the buffer unchecked; bounded
    // to the resref's 8 bytes here (P4-10).
    memcpy(areaResRef, pData + 4, nAreaLength < sizeof(areaResRef) ? nAreaLength : sizeof(areaResRef));

    DWORD nCurrentWorldLink = *reinterpret_cast<DWORD*>(pData + 4 + nAreaLength);

    BYTE nEntryLength = pData[8 + nAreaLength];
    // P4-10: the entry-point string is read with the wire length; bound the
    // read to the bytes actually received.
    DWORD nEntryOffset = 9 + nAreaLength;
    DWORD nEntryAvailable = dwSize > nEntryOffset ? dwSize - nEntryOffset : 0;
    DWORD nEntryCopyLength = nEntryLength < nEntryAvailable
        ? nEntryLength
        : nEntryAvailable;
    CString sEntryPoint(reinterpret_cast<const char*>(pData + nEntryOffset), nEntryCopyLength);

    DWORD nFixedOffset = nEntryOffset + nEntryLength;
    WORD nEdge = *reinterpret_cast<WORD*>(pData + nFixedOffset);
    BOOLEAN bRandomEncounter = pData[nFixedOffset + 2];
    DWORD nTravelTime = *reinterpret_cast<DWORD*>(pData + nFixedOffset + 3);

    CResRef cResArea(areaResRef);
    pGame->m_gameSave.m_cResCurrentWorldArea = cResArea;
    pGame->m_gameSave.m_nCurrentWorldLink = nCurrentWorldLink;

    pWorldMap->MoveToArea(sEntryPoint, cResArea, nEdge, bRandomEncounter, nTravelTime);
    pWorldMap->StopWorldMap(FALSE);
    g_pChitin->pActiveEngine->SelectEngine(g_pBaldurChitin->m_pEngineWorld);

    if (bRandomEncounter != FALSE) {
        STR_RES strRes;
        g_pBaldurChitin->m_cTlkTable.Fetch(0x406D, strRes);

        CString sName;
        g_pBaldurChitin->m_pEngineWorld->DisplayText(sName, strRes.szText, -1, FALSE);

        strRes.cSound.SetFireForget(TRUE);
        strRes.cSound.SetChannel(5, 0);
        strRes.cSound.Play(FALSE);
    }

    return TRUE;
}

// 0x436050
BOOLEAN CBaldurMessage::SendMapWorldRevealArea(CString sAreaResRef)
{
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD nLength;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // The resref is length-prefixed by the low byte of its length.
    nLength = sAreaResRef.GetLength() & 0xFF;
    dwSize = sizeof(BYTE) + nLength;

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    *reinterpret_cast<BYTE*>(pByteMessage) = static_cast<BYTE>(sAreaResRef.GetLength());

    memcpy(pByteMessage + sizeof(BYTE),
        sAreaResRef.GetBuffer(nLength),
        nLength);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MAPWORLD,
        MSG_SUBTYPE_MAPWORLD_REVEAL_AREA,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// FIXME: `cResMovie` should be reference.
//
// 0x4361D0
BOOLEAN CBaldurMessage::OnMapWorldRevealArea(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    BYTE nResRefLength = pData[3];
    BYTE resRefBytes[8] = {};
    // The original copies the wire length into a 9-byte stack buffer
    // without checking it; bounded to the resref's 8 bytes here (P4-10).
    memcpy(resRefBytes, pData + 4, nResRefLength < sizeof(resRefBytes) ? nResRefLength : sizeof(resRefBytes));

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CResRef resRef(resRefBytes);
    CString sAreaName;
    resRef.CopyToString(sAreaName);

    CWorldMap* pWorldMap = pGame->GetWorldMap(sAreaName);
    pWorldMap->EnableArea(pWorldMap->sub_55A3A0(), resRef, TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)

    return TRUE;
}

// 0x436440
BOOLEAN CBaldurMessage::OnRestRequestToServer(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    INT nHP = *reinterpret_cast<INT*>(pData + 3);
    BOOLEAN bRenting = pData[7];
    BOOLEAN bMovie = pData[8];

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;

    BOOL bCanStart = TRUE;
    if (pGame->m_gameSave.m_mode == 0x182 || pGame->m_gameSave.m_mode == 0x502) {
        bCanStart = FALSE;
    }
    if (pGame->m_multiplayerSettings.m_bHostPermittedDialog == TRUE) {
        bCanStart = FALSE;
    }

    if (pWorld->m_bHardPaused != TRUE && bCanStart) {
        pWorld->StartRestMultiplayerHost(nHP, bRenting, bMovie);
    } else {
        pWorld->SetPendingRest(nHP, bRenting, bMovie);
    }

    return TRUE;
}

// 0x436610
BOOLEAN CBaldurMessage::OnRestAnnounce(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    INT nHP = *reinterpret_cast<INT*>(pData + 3);
    BOOLEAN bRenting = pData[7];

    m_bInOnRestAnnounce = TRUE;
    CInfGame::m_bHealPartyOnRest = pData[8];
    g_pBaldurChitin->GetObjectGame()->RestParty(nHP, bRenting);
    m_bInOnRestAnnounce = FALSE;
    CInfGame::m_bHealPartyOnRest = FALSE;

    return TRUE;
}

// 0x436690
BOOLEAN CBaldurMessage::SendMovieRequestToServer(CResRef cResMovie)
{
    CString sResMovie;
    CString sHostName;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    // NOTE: Uninline.
    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    cResMovie.CopyToString(sResMovie);

    dwSize = sResMovie.GetLength() + sizeof(BYTE);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = static_cast<BYTE>(sResMovie.GetLength());
    cnt += sizeof(BYTE);

    memcpy(pByteMessage + cnt,
        sResMovie.GetBuffer(sResMovie.GetLength()),
        sResMovie.GetLength());

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MOVIE,
        MSG_SUBTYPE_MOVIE_REQUEST,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// FIXME: `cResMovie` should be reference.
//
// 0x436860
BOOLEAN CBaldurMessage::OnMovieRequestToServer(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    BYTE nResRefLength = pData[3];
    BYTE resRefBytes[8] = {};
    // The original copies the wire length into a 9-byte stack buffer
    // without checking it; bounded to the resref's 8 bytes here (P4-10).
    memcpy(resRefBytes, pData + 4, nResRefLength < sizeof(resRefBytes) ? nResRefLength : sizeof(resRefBytes));

    CResRef resRef(resRefBytes);
    CString sMovie;
    resRef.CopyToString(sMovie);

    // The dawn/dusk movies are driven by the game clock, not by a request.
    if (sMovie == CInfinity::DAWN_MOVIE || sMovie == CInfinity::DUSK_MOVIE) {
        return TRUE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;

    BOOL bCanStart = TRUE;
    if (pGame->m_gameSave.m_mode == 0x182 || pGame->m_gameSave.m_mode == 0x502) {
        bCanStart = FALSE;
    }
    if (pGame->m_multiplayerSettings.m_bHostPermittedDialog == TRUE) {
        bCanStart = FALSE;
    }

    if (pWorld->m_bHardPaused != TRUE && bCanStart) {
        pWorld->StartMovieMultiplayerHost(resRefBytes);
    } else {
        pWorld->SetPendingMovie(resRefBytes);
    }

    return TRUE;
}

// 0x4369E0
BOOLEAN CBaldurMessage::MovieAnnounceStatus(CResRef cResMovie)
{
    CString sResMovie;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    cResMovie.CopyToString(sResMovie);

    dwSize = sResMovie.GetLength() + sizeof(BYTE);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = static_cast<BYTE>(sResMovie.GetLength());
    cnt += sizeof(BYTE);

    memcpy(pByteMessage + cnt,
        sResMovie.GetBuffer(sResMovie.GetLength()),
        sResMovie.GetLength());

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MOVIE,
        MSG_SUBTYPE_MOVIE_ANNOUNCE,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x436B60
BOOLEAN CBaldurMessage::OnMovieAnnounce(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    BYTE nResRefLength = pData[3];
    BYTE resRefBytes[8] = {};
    // The original copies the wire length into a 9-byte stack buffer
    // without checking it; bounded to the resref's 8 bytes here (P4-10).
    memcpy(resRefBytes, pData + 4, nResRefLength < sizeof(resRefBytes) ? nResRefLength : sizeof(resRefBytes));

    CResRef resRef(resRefBytes);
    g_pBaldurChitin->m_pEngineWorld->ReadyMovie(resRef, TRUE);

    return TRUE;
}

// 0x436D40
BOOLEAN CBaldurMessage::OnReformPartyRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)pData;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (!pGame->m_multiplayerSettings.GetPermission(nMsgFrom, CGamePermission::LEADER)) {
        return FALSE;
    }

    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;

    BOOL bCanStart = TRUE;
    if (pGame->m_gameSave.m_mode == 0x182 || pGame->m_gameSave.m_mode == 0x502) {
        bCanStart = FALSE;
    }
    if (pGame->m_multiplayerSettings.m_bHostPermittedDialog == TRUE) {
        bCanStart = FALSE;
    }

    if (pWorld->m_bHardPaused != TRUE && bCanStart) {
        pWorld->StartReformPartyMultiplayerHost();
    } else {
        pWorld->SetPendingReformParty();
    }

    return TRUE;
}

// 0x436DF0
BOOLEAN CBaldurMessage::SendReformPartyAnnounceStatus()
{
    DWORD dwSize;
    BYTE* pMessage;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    dwSize = sizeof(BOOLEAN);
    pMessage = CreateBuffer(dwSize);
    if (pMessage == NULL) {
        return FALSE;
    }

    *reinterpret_cast<BOOLEAN*>(pMessage) = TRUE;

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_REFORMPARTY,
        MSG_SUBTYPE_REFORMPARTY_ANNOUNCE_STATUS,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x436EF0
BOOLEAN CBaldurMessage::OnReformPartyAnnounce(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)pData;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    if (g_pChitin->pActiveEngine != pWorld) {
        g_pChitin->pActiveEngine->SelectEngine(pWorld);
    }

    pWorld->m_bPausedBeforePickParty = pWorld->m_bPaused;
    pWorld->CheckEnableLeftPanel();

    return TRUE;
}

// 0x436F50
BOOLEAN CBaldurMessage::WeatherBroadcast(WORD wWeatherFlags)
{
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    dwSize = sizeof(WORD);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<WORD*>(pByteMessage + cnt) = wWeatherFlags;
    cnt += sizeof(WORD);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_WEATHER,
        MSG_SUBTYPE_WEATHER_BROADCAST,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x437050
BOOLEAN CBaldurMessage::OnWeatherBroadcast(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    WORD wWeatherFlags = *reinterpret_cast<WORD*>(pData + 3);

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    g_pBaldurChitin->m_pEngineWorld->m_weather.SetCurrentWeather(
        pGame->m_pGameAreaMaster,
        wWeatherFlags);

    return TRUE;
}

// 0x4370B0
void CBaldurMessage::TimeSynchBroadcast(ULONG nGameTime, BOOLEAN bCompressTime)
{
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return;
    }

    dwSize = sizeof(ULONG) + sizeof(BOOLEAN);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return;
    }

    cnt = 0;

    *reinterpret_cast<ULONG*>(pByteMessage + cnt) = nGameTime;
    cnt += sizeof(ULONG);

    *reinterpret_cast<BOOLEAN*>(pByteMessage + cnt) = bCompressTime;

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED,
        MSG_TYPE_TIME,
        MSG_SUBTYPE_TIME_SYNCH_BROADCAST,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);
}

// 0x4371B0
BOOLEAN CBaldurMessage::OnTimeSynchBroadcast(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    ULONG nGameTime = *reinterpret_cast<ULONG*>(pData + 3);
    BOOLEAN bForceSynch = pData[7];

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CTimerWorld* pWorldTime = pGame->GetWorldTimer();
    ULONG nOldGameTime = pWorldTime->m_gameTime;

    if (bForceSynch == TRUE || nOldGameTime < nGameTime - 5 || nGameTime + 5 < nOldGameTime) {
        pWorldTime->m_gameTime = nGameTime;
        pWorldTime->CheckForTriggerEventPast();
    }

    if (bForceSynch == TRUE) {
        g_pBaldurChitin->m_pEngineWorld->m_deltaTime = nGameTime - nOldGameTime;
    }

    return TRUE;
}

// 0x437240
void CBaldurMessage::TimeChangeToServer(DWORD deltaTime)
{
    CString sHostName;
    BYTE* pByteMessage;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return;
    }

    pByteMessage = CreateBuffer(sizeof(DWORD));
    if (pByteMessage == NULL) {
        return;
    }

    *reinterpret_cast<DWORD*>(pByteMessage) = deltaTime;

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_TIME,
        MSG_SUBTYPE_TIME_CHANGE_TO_SERVER,
        pByteMessage,
        sizeof(DWORD));

    DestroyBuffer(pByteMessage);
}

// 0x437390
BOOLEAN CBaldurMessage::OnTimeChangeToServer(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->AdvanceCurrentTime(
        *reinterpret_cast<ULONG*>(pData + 3));

    return TRUE;
}

// 0x4373E0
// The leave-area-LUA permission exchange the action 110 handler calls when a
// connection is established and the destination area is not loaded. A
// single-player game is the host of an open null-provider session, so the
// host arm is the live one: paused answers 4, a save-load mode or a
// permitted dialog 0, an already loaded area 3, otherwise the host travel
// (CInfGame::LeaveAreaLUA 0x5C3B20) runs and answers 1.
BYTE CBaldurMessage::RequestLeaveAreaLua(LONG nCharacterId, LONG nX, LONG nY, SHORT nDirection, CString sAreaName, CString sParchment)
{
    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        m_bLeaveAreaLuaRequestPending = FALSE;
        return 0;
    }

    if (g_pChitin->cNetwork.m_bIsHost == TRUE) {
        if (g_pBaldurChitin->m_pEngineWorld->m_bPaused == TRUE) {
            m_bLeaveAreaLuaRequestPending = FALSE;
            return 4;
        }

        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

        if (pGame->GetGameSave()->m_mode == 0x182
            || pGame->GetGameSave()->m_mode == 0x502
            || pGame->GetMultiplayerSettings()->m_bHostPermittedDialog == TRUE) {
            m_bLeaveAreaLuaRequestPending = FALSE;
            return 0;
        }

        if (pGame->GetArea(sAreaName) != NULL) {
            return 3;
        }

        pGame->LeaveAreaLUA(nCharacterId, nX, nY, nDirection, sAreaName, sParchment);
        m_bLeaveAreaLuaRequestPending = FALSE;
        return 1;
    }

    // NOTE: A client (0x437551-0x437936) sends the host its permit request
    // (MSG_TYPE_LEAVEAREALUA, MSG_SUBTYPE_LEAVEAREALUA_PERMIT_REQUEST, with
    // the character and point, the direction and both length-prefixed
    // strings), marks it pending and answers 2 until the reply arrives. Not
    // ported: iwd2r has no client (docs/adr/0002-single-player-only.md); it
    // answers 0.
    m_bLeaveAreaLuaRequestPending = FALSE;
    return 0;
}

// 0x437950
BOOLEAN CBaldurMessage::OnLeaveAreaLuaRequestToServer(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    CString sPlayerName;
    CString sParchment;
    CString sAreaName;

    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.m_bIsHost != TRUE) {
        return FALSE;
    }

    // This is the host's permit handler; the requester's name is the reply
    // recipient.
    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    // The request after the 3-byte header (there is no dwSize check in the
    // original, the two lengths are trusted):
    //   {DWORD remotePlayerID; DWORD remoteObjectID;
    //    LONG x; LONG y; SHORT direction;
    //    BYTE parchmentLen; char parchment[]; BYTE areaNameLen; char areaName[]}
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;
    DWORD nRemotePlayerID = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);
    DWORD nRemoteObjectID = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);

    LONG nCharacterId = 0;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(nRemotePlayerID, nRemoteObjectID, nCharacterId) == FALSE) {
        nCharacterId = CGameObjectArray::INVALID_INDEX;
    }

    LONG nX = *reinterpret_cast<LONG*>(pByteMessage + nOffset);
    nOffset += sizeof(LONG);
    LONG nY = *reinterpret_cast<LONG*>(pByteMessage + nOffset);
    nOffset += sizeof(LONG);
    SHORT nDirection = *reinterpret_cast<SHORT*>(pByteMessage + nOffset);
    nOffset += sizeof(SHORT);

    BYTE nParchmentLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    sParchment = CString(reinterpret_cast<char*>(pByteMessage + nOffset), nParchmentLength);
    nOffset += nParchmentLength;

    BYTE nAreaNameLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    sAreaName = CString(reinterpret_cast<char*>(pByteMessage + nOffset), nAreaNameLength);
    nOffset += nAreaNameLength;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CMultiplayerSettings* pSettings = pGame->GetMultiplayerSettings();

    BYTE nReply = 1;

    // The leave is refused while another player is looking at a character
    // (the inventory screen) or at the level-up screen; the requesting
    // character gets the matching feedback.
    WORD nFeedback = 0;
    if (pSettings->sub_518560() > 0) {
        // "Cannot leave area while remote player is in inventory screen."
        nFeedback = 26826;
    } else if (pSettings->sub_5186A0() > 0) {
        // "Cannot leave area while remote player is in the level up screen."
        nFeedback = 41398;
    }

    if (nFeedback != 0) {
        if (nCharacterId != CGameObjectArray::INVALID_INDEX) {
            CGameSprite* pSprite;
            BYTE rc;
            do {
                rc = pGame->GetObjectArray()->GetShare(nCharacterId,
                    CGameObjectArray::THREAD_ASYNCH,
                    reinterpret_cast<CGameObject**>(&pSprite),
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc == CGameObjectArray::SUCCESS) {
                pSprite->FeedBack(nFeedback, 0, 0, 0, -1, 0, 0);
                pGame->GetObjectArray()->ReleaseShare(nCharacterId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            }
        }

        nReply = 0;
    }

    // A paused game answers 4, overriding the response computed below.
    BYTE nReplyOverride = 0xFF;
    if (g_pBaldurChitin->m_pEngineWorld->m_bPaused == TRUE) {
        nReplyOverride = 4;
        nReply = 0;
    }

    if (pGame->GetGameSave()->m_mode == 0x182 || pGame->GetGameSave()->m_mode == 0x502) {
        nReply = 0;
    }

    if (pSettings->m_bHostPermittedDialog == TRUE || nReply != 1) {
        nReply = m_bInHandleBlockingMessages == TRUE ? 3 : 0;
    } else if (pGame->GetArea(sAreaName) != NULL) {
        // The destination is already loaded.
        nReply = 3;
    }

    if (nReplyOverride != 0xFF) {
        nReply = nReplyOverride;
    }

    DWORD dwReplySize = sizeof(BYTE);
    BYTE* pReply = CreateBuffer(dwReplySize);
    if (pReply == NULL) {
        return FALSE;
    }

    *pReply = nReply;

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_LEAVEAREALUA,
        MSG_SUBTYPE_LEAVEAREALUA_PERMIT_REPLY,
        pReply,
        dwReplySize);

    DestroyBuffer(pReply);

    // Only the 1 answer performs the transition.
    if (nReply == 1) {
        pGame->LeaveAreaLUA(nCharacterId, nX, nY, nDirection, sAreaName, sParchment);
    }

    return TRUE;
}

// 0x437D20
BOOLEAN CBaldurMessage::OnLeaveAreaLuaCancel(BYTE* pByteMessage, DWORD dwSize)
{
    // NOTE: The original takes the 2-argument form `ret 8` (the buffer and a
    // dwSize it ignores), not the sibling handlers' (nMsgFrom, buffer,
    // dwSize).
    (void)dwSize;

    // The cancel is the other side of the permit handshake: only a client
    // waits for it, and only with a session established.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.m_bIsHost == TRUE) {
        return FALSE;
    }

    // The reply code is the first payload byte (after the 3-byte header).
    m_nLeaveAreaLuaReplyValue = pByteMessage[CNetwork::SPEC_MSG_HEADER_LENGTH];
    m_bLeaveAreaLuaReplyReturned = TRUE;
    return TRUE;
}

// 0x437FD0
BOOLEAN CBaldurMessage::OnLeaveAreaLuaAnnounce(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    (void)dwSize;

    // The announce is the host's message to the other machines: only a
    // connected client acts on it.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished
        || g_pChitin->cNetwork.m_bIsHost == TRUE) {
        return FALSE;
    }

    // The announcer's name is fetched and discarded (the announce needs no
    // reply).
    CString sPlayerName;
    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    // The announce after the 3-byte header (there is no dwSize check in the
    // original, the two lengths are trusted):
    //   {DWORD remotePlayerID; DWORD remoteObjectID;
    //    LONG x; LONG y; SHORT direction;
    //    BYTE parchmentLen; char parchment[]; BYTE areaNameLen; char areaName[]}
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;
    DWORD nRemotePlayerID = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);
    DWORD nRemoteObjectID = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);

    LONG nCharacterId = 0;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(nRemotePlayerID, nRemoteObjectID, nCharacterId) == FALSE) {
        nCharacterId = CGameObjectArray::INVALID_INDEX;
    }

    LONG nX = *reinterpret_cast<LONG*>(pByteMessage + nOffset);
    nOffset += sizeof(LONG);
    LONG nY = *reinterpret_cast<LONG*>(pByteMessage + nOffset);
    nOffset += sizeof(LONG);
    SHORT nDirection = *reinterpret_cast<SHORT*>(pByteMessage + nOffset);
    nOffset += sizeof(SHORT);

    BYTE nParchmentLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    CString sParchment(reinterpret_cast<char*>(pByteMessage + nOffset), nParchmentLength);
    nOffset += nParchmentLength;

    BYTE nAreaNameLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    CString sAreaName(reinterpret_cast<char*>(pByteMessage + nOffset), nAreaNameLength);
    nOffset += nAreaNameLength;

    // The transition itself: the same LeaveAreaLUA the permit-reply handler
    // calls with the same argument order.
    g_pBaldurChitin->GetObjectGame()->LeaveAreaLUA(nCharacterId, nX, nY, nDirection, sAreaName, sParchment);

    return TRUE;
}

// 0x438560
BOOLEAN CBaldurMessage::OnLeaveAreaLuaPanicToServer(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    (void)dwSize;

    // The original never touches its receiver (`this`); every state below is
    // reached through the chitin globals.
    if (g_pChitin->cNetwork.m_bConnectionEstablished == FALSE
        || g_pChitin->cNetwork.m_bIsHost == FALSE) {
        return FALSE;
    }

    // The requester's name is fetched and then discarded: the panic handler
    // records no reply, it only arms the pending flag.
    CString sPlayerName;
    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    // The panic after the 3-byte header (no dwSize check in the original,
    // the two lengths are trusted):
    //   {LONG x; LONG y; SHORT direction;
    //    BYTE parchmentLen; char parchment[]; BYTE areaNameLen; char areaName[]}
    BYTE* pData = pByteMessage + CNetwork::SPEC_MSG_HEADER_LENGTH;
    LONG nX = *reinterpret_cast<LONG*>(pData);
    LONG nY = *reinterpret_cast<LONG*>(pData + 4);
    SHORT nDirection = *reinterpret_cast<SHORT*>(pData + 8);
    pData += 10;

    CString sParchment(reinterpret_cast<const char*>(pData + 1), *pData);
    pData += 1 + *pData;

    CString sAreaName(reinterpret_cast<const char*>(pData + 1), *pData);

    // Arm the panic: once the world clock passes the deadline (90 ticks,
    // the dword at 0x85a240) the screen world performs the recorded
    // transition itself, permit or not.
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    pWorld->m_bLeaveAreaLuaPanicPending = TRUE;
    pWorld->m_ulLeaveAreaLuaPanicTimer = g_pBaldurChitin->m_pObjectGame->m_worldTime.m_gameTime + 90;

    g_pBaldurChitin->GetScreenWorld()->SetLeaveAreaLuaPanicData(CPoint(nX, nY), nDirection, sAreaName, sParchment);

    return TRUE;
}

// A party's travel through a party required region (LeaveAreaName,
// 0x74DA6B): in a session the host makes the transition itself (CInfGame
// 0x5C4AD0) and answers 1, done; a paused game, a dialog or cutscene mode
// or a host-permitted dialog answer 0, an error. A client asks the host
// instead (see below). Without a connection the answer is 0.
//
// 0x438710
BYTE CBaldurMessage::sub_438710(LONG nCharacterId, LONG nTriggerId, CString sAreaName)
{
    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        m_bLeaveAreaNameRequestPending = FALSE;
        return 0;
    }

    if (g_pChitin->cNetwork.m_bIsHost == TRUE) {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

        // NOTE: The BYTE compares of the original (`cmp byte ptr ..., 1`).
        if (g_pBaldurChitin->m_pEngineWorld->m_bPaused == TRUE) {
            m_bLeaveAreaNameRequestPending = FALSE;
            return 0;
        }

        if (pGame->GetGameSave()->m_mode == 0x182 || pGame->GetGameSave()->m_mode == 0x502) {
            m_bLeaveAreaNameRequestPending = FALSE;
            return 0;
        }

        if (pGame->GetMultiplayerSettings()->m_bHostPermittedDialog == TRUE) {
            m_bLeaveAreaNameRequestPending = FALSE;
            return 0;
        }

        g_pBaldurChitin->GetObjectGame()->sub_5C4AD0(nCharacterId, nTriggerId, CString(sAreaName));
        m_bLeaveAreaNameRequestPending = FALSE;
        return 1;
    }

    // NOTE: A client (0x43881C-0x438BC5) sends the host its request
    // (MSG_TYPE_LEAVEAREANAME, MSG_SUBTYPE_LEAVEAREANAME_PERMIT_REQUEST, with
    // the character's and the region's remote ids and the area name), marks
    // it pending and answers 2 until the reply comes. Not ported: iwd2r has
    // no client (docs/adr/0002-single-player-only.md, a client that is not
    // the host); it answers 0.
    m_bLeaveAreaNameRequestPending = FALSE;
    return 0;
}

// 0x438BF0
BOOLEAN CBaldurMessage::OnLeaveAreaNameRequestToServer(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    CString sPlayerName;
    CString sAreaName;
    LONG nCharacterId;
    LONG nTriggerId;
    BOOLEAN bPermit;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    BYTE* pMessage = pByteMessage + CNetwork::SPEC_MSG_HEADER_LENGTH;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // The two objects, then the length-prefixed area name.
    LONG nLocalObject;
    if (pGame->GetRemoteObjectArray()->Find(
            *reinterpret_cast<PLAYER_ID*>(pMessage),
            *reinterpret_cast<LONG*>(pMessage + sizeof(PLAYER_ID)),
            nLocalObject)
        == TRUE) {
        nCharacterId = nLocalObject;
    } else {
        nCharacterId = CGameObjectArray::INVALID_INDEX;
    }

    if (pGame->GetRemoteObjectArray()->Find(
            *reinterpret_cast<PLAYER_ID*>(pMessage + sizeof(PLAYER_ID) + sizeof(LONG)),
            *reinterpret_cast<LONG*>(pMessage + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(PLAYER_ID)),
            nLocalObject)
        == TRUE) {
        nTriggerId = nLocalObject;
    } else {
        nTriggerId = CGameObjectArray::INVALID_INDEX;
    }

    BYTE* pArea = pMessage
        + sizeof(PLAYER_ID) + sizeof(LONG)
        + sizeof(PLAYER_ID) + sizeof(LONG);
    sAreaName = CString(reinterpret_cast<const char*>(pArea + sizeof(BYTE)), pArea[0]);

    bPermit = TRUE;

    // A character still being created or imported blocks the transition; the
    // character is told why through the two feedback strings.
    STRREF nFeedback = 0;
    if (pGame->GetMultiplayerSettings()->sub_518560() > 0) { // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        nFeedback = 26826;
    } else if (pGame->GetMultiplayerSettings()->sub_5186A0() > 0) { // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        nFeedback = 41398;
    }

    if (nFeedback != 0) {
        if (nCharacterId != CGameObjectArray::INVALID_INDEX) {
            CGameSprite* pSprite;

            BYTE rc;
            do {
                rc = pGame->GetObjectArray()->GetShare(nCharacterId,
                    CGameObjectArray::THREAD_ASYNCH,
                    reinterpret_cast<CGameObject**>(&pSprite),
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc == CGameObjectArray::SUCCESS) {
                pSprite->FeedBack(nFeedback, 0, 0, 0, -1, 0, 0);

                pGame->GetObjectArray()->ReleaseShare(nCharacterId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            }
        }

        bPermit = FALSE;
    }

    // A blocking demand, a paused game, a dialog mode or a player without the
    // area-transition permission refuses too.
    if (m_bInHandleBlockingMessages == TRUE) {
        bPermit = FALSE;
    }

    if (g_pBaldurChitin->m_pEngineWorld->m_bPaused == TRUE) {
        bPermit = FALSE;
    }

    if (pGame->m_gameSave.m_mode == 0x182 || pGame->m_gameSave.m_mode == 0x502) {
        bPermit = FALSE;
    }

    if (!pGame->GetMultiplayerSettings()->GetPermission(nMsgFrom, CGamePermission::AREA_TRANSITION)) {
        bPermit = FALSE;
    }

    if (pGame->GetMultiplayerSettings()->m_bHostPermittedDialog == TRUE || bPermit != TRUE) {
        bPermit = FALSE;
    } else {
        pGame->sub_5C4AD0(nCharacterId, nTriggerId, CString(sAreaName)); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    }

    BYTE* pReply = CreateBuffer(sizeof(BOOLEAN));
    if (pReply == NULL) {
        return FALSE;
    }

    *pReply = bPermit;

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_LEAVEAREANAME,
        MSG_SUBTYPE_LEAVEAREANAME_PERMIT_REPLY,
        pReply,
        sizeof(BOOLEAN));

    DestroyBuffer(pReply);

    return TRUE;
}

// 0x438F40
BOOLEAN CBaldurMessage::OnLeaveAreaNameCancel(BYTE* pByteMessage, DWORD dwSize)
{
    // NOTE: The LEAVEAREANAME twin of 0x437D20, with the same two-argument
    // form (`ret 8`: the buffer and a dwSize it ignores).
    (void)dwSize;

    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.m_bIsHost == TRUE) {
        return FALSE;
    }

    m_nLeaveAreaNameReplyValue = pByteMessage[CNetwork::SPEC_MSG_HEADER_LENGTH];
    m_bLeaveAreaNameReplyReturned = TRUE;
    return TRUE;
}

// 0x439250
BOOLEAN CBaldurMessage::OnLeaveAreaNameAnnounce(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    (void)dwSize;

    // The host's announce to the other machines: only a connected client
    // acts on it.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished
        || g_pChitin->cNetwork.m_bIsHost == TRUE) {
        return FALSE;
    }

    // The announcer's name is fetched and discarded (the announce expects no
    // reply).
    CString sPlayerName;
    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);

    // The announce after the 3-byte header (there is no dwSize check in the
    // original, the length is trusted):
    //   {DWORD remotePlayerID; DWORD remoteObjectID;      ; the character
    //    DWORD remoteTriggerPlayerID; DWORD remoteTriggerObjectID;
    //    BYTE areaNameLen; char areaName[]}
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;

    DWORD nRemotePlayerID = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);
    DWORD nRemoteObjectID = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);

    LONG nCharacterId = 0;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(nRemotePlayerID, nRemoteObjectID, nCharacterId) == FALSE) {
        nCharacterId = CGameObjectArray::INVALID_INDEX;
    }

    DWORD nRemoteTriggerPlayerID = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);
    DWORD nRemoteTriggerObjectID = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);

    LONG nTriggerId = 0;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(nRemoteTriggerPlayerID, nRemoteTriggerObjectID, nTriggerId) == FALSE) {
        nTriggerId = CGameObjectArray::INVALID_INDEX;
    }

    BYTE nAreaNameLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    CString sAreaName(reinterpret_cast<char*>(pByteMessage + nOffset), nAreaNameLength);

    // The party transition: the same CInfGame::sub_5C4AD0 the party-required
    // region path calls, with the trigger id resolved from the second pair.
    g_pBaldurChitin->GetObjectGame()->sub_5C4AD0(nCharacterId, nTriggerId, sAreaName); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)

    return TRUE;
}

// 0x4381A0
void CBaldurMessage::CleanLeaveAreaLuaRequest()
{
    m_bLeaveAreaLuaRequestPending = FALSE;
    m_nLeaveAreaLuaReplyValue = 0;
    m_bLeaveAreaLuaReplyReturned = FALSE;
}

// 0x4381C0
BOOLEAN CBaldurMessage::SendLeaveAreaLuaPanic(CPoint ptLocation, SHORT nDirection, CString sAreaName, CString sParchment)
{
    // The row is dead without a session: every single-player game has
    // m_bConnectionEstablished FALSE, which is what the caller's gate tests
    // too. Across a session only the host half is ported (the client half is
    // the omitted send below), so a connected client answers FALSE.
    if (g_pChitin->cNetwork.m_bConnectionEstablished == FALSE) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.m_bIsHost == TRUE) {
        // The host records the transition on the world screen and arms the
        // deadline the world screen checks against the world clock: 90 ticks
        // (the dword at 0x85A240) after the current game time. The two CString
        // arguments are copied by value into SetLeaveAreaLuaPanicData, which
        // is why the original stages two CString_Construct copies here.
        g_pBaldurChitin->m_pEngineWorld->m_bLeaveAreaLuaPanicPending = TRUE;
        g_pBaldurChitin->m_pEngineWorld->m_ulLeaveAreaLuaPanicTimer = g_pBaldurChitin->GetObjectGame()->m_worldTime.m_gameTime + 90;

        g_pBaldurChitin->GetScreenWorld()->SetLeaveAreaLuaPanicData(ptLocation, nDirection, sAreaName, sParchment);

        return TRUE;
    }

    // NOTE: Omitted: the client half of the original (0x4382D0-0x438452)
    // fetches the local player's name from the network player-name table (an
    // empty name fails), marshals
    //   {LONG x; LONG y; SHORT direction;
    //    BYTE parchmentLen; char parchment[];
    //    BYTE areaNameLen; char areaName[]}
    // into the 0x4000-byte static buffer at 0x8D8FE4 (a heap copy beyond it,
    // and the CBaldurMessage flag at +0xDA is cleared if that allocation
    // fails), and sends it with CNetwork::SendSpecificMessage (0x7A84F0,
    // spec type 0x41/subtype 0x04, flags 0x200) to the host, who arms its own
    // panic in OnLeaveAreaLuaPanicToServer (0x438560). Omitted: single player
    // only (docs/adr/0002-single-player-only.md). No send happens here, so
    // the answer is FALSE.
    return FALSE;
}

// 0x4393E0
void CBaldurMessage::CleanLeaveAreaNameRequest()
{
    m_bLeaveAreaNameRequestPending = FALSE;
    m_nLeaveAreaNameReplyValue = 0;
    m_bLeaveAreaNameReplyReturned = FALSE;
}

// 0x439400
BOOLEAN CBaldurMessage::SendJournalEntryToServer(STRREF strText, INT nChapter, LONG nTime)
{
    CString sHostName;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    dwSize = sizeof(STRREF)
        + sizeof(INT)
        + sizeof(LONG);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<STRREF*>(pByteMessage + cnt) = strText;
    cnt += sizeof(STRREF);

    *reinterpret_cast<INT*>(pByteMessage + cnt) = nChapter;
    cnt += sizeof(INT);

    *reinterpret_cast<LONG*>(pByteMessage + cnt) = nTime;
    cnt += sizeof(LONG);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_JOURNAL,
        MSG_SUBTYPE_JOURNAL_ADD_ENTRY,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x4395C0
BOOLEAN CBaldurMessage::OnSendJournalEntry(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    STRREF strText;
    INT nChapter;
    LONG nTime;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    strText = *reinterpret_cast<STRREF*>(pByteMessage + cnt);
    cnt += sizeof(STRREF);

    nChapter = *reinterpret_cast<INT*>(pByteMessage + cnt);
    cnt += sizeof(INT);

    nTime = *reinterpret_cast<LONG*>(pByteMessage + cnt);
    cnt += sizeof(LONG);

    g_pBaldurChitin->GetObjectGame()->GetJournal()->AddEntry(strText, nChapter, nTime, 0);

    return TRUE;
}

// 0x439610
BOOLEAN CBaldurMessage::AnnounceJournalEntry(STRREF strText, INT nChapter, LONG nTime)
{
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    dwSize = sizeof(STRREF)
        + sizeof(INT)
        + sizeof(LONG);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<STRREF*>(pByteMessage + cnt) = strText;
    cnt += sizeof(STRREF);

    *reinterpret_cast<INT*>(pByteMessage + cnt) = nChapter;
    cnt += sizeof(INT);

    *reinterpret_cast<LONG*>(pByteMessage + cnt) = nTime;
    cnt += sizeof(LONG);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_JOURNAL,
        MSG_SUBTYPE_JOURNAL_ANNOUNCE,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x439740
BOOLEAN CBaldurMessage::OnAnnounceJournalEntry(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    STRREF strText;
    INT nChapter;
    LONG nTime;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    strText = *reinterpret_cast<STRREF*>(pByteMessage + cnt);
    cnt += sizeof(STRREF);

    nChapter = *reinterpret_cast<INT*>(pByteMessage + cnt);
    cnt += sizeof(INT);

    nTime = *reinterpret_cast<LONG*>(pByteMessage + cnt);
    cnt += sizeof(LONG);

    m_bInOnJournalAnnounce = TRUE;
    g_pBaldurChitin->GetObjectGame()->GetJournal()->AddEntry(strText, nChapter, nTime, 0);
    m_bInOnJournalAnnounce = FALSE;

    return TRUE;
}

// 0x4397A0
BOOLEAN CBaldurMessage::SendJournalUserEntry(CString szText, BYTE nCharacter, INT nChapter, LONG nTime, DWORD nIndex)
{
    CString sHostName;
    DWORD nTextLength;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    nTextLength = szText.GetLength();
    dwSize = sizeof(DWORD)
        + nTextLength
        + sizeof(BYTE)
        + sizeof(INT)
        + sizeof(LONG)
        + sizeof(DWORD);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nTextLength;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt, szText, nTextLength);
    cnt += nTextLength;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = nCharacter;
    cnt += sizeof(BYTE);

    *reinterpret_cast<INT*>(pByteMessage + cnt) = nChapter;
    cnt += sizeof(INT);

    *reinterpret_cast<LONG*>(pByteMessage + cnt) = nTime;
    cnt += sizeof(LONG);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nIndex;
    cnt += sizeof(DWORD);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_JOURNAL,
        MSG_SUBTYPE_JOURNAL_ADD_USER_ENTRY,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x439990
BOOLEAN CBaldurMessage::OnSendJournalUserEntry(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    DWORD nTextLength;
    BYTE nCharacter;
    INT nChapter;
    LONG nTime;
    DWORD nIndex;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    nTextLength = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    CString szText(reinterpret_cast<char*>(pByteMessage + cnt), nTextLength);
    cnt += nTextLength;

    nCharacter = *reinterpret_cast<BYTE*>(pByteMessage + cnt);
    cnt += sizeof(BYTE);

    nChapter = *reinterpret_cast<INT*>(pByteMessage + cnt);
    cnt += sizeof(INT);

    nTime = *reinterpret_cast<LONG*>(pByteMessage + cnt);
    cnt += sizeof(LONG);

    nIndex = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    g_pBaldurChitin->GetObjectGame()->GetJournal()->InsertEntryAfter(szText,
        nIndex,
        nChapter,
        nTime,
        nCharacter,
        0);

    return TRUE;
}

// 0x439A80
BOOLEAN CBaldurMessage::AnnounceJournalUserEntry(CString szText, BYTE nCharacter, INT nChapter, LONG nTime, DWORD nIndex)
{
    DWORD nTextLength;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    nTextLength = szText.GetLength();
    dwSize = sizeof(DWORD)
        + nTextLength
        + sizeof(BYTE)
        + sizeof(INT)
        + sizeof(LONG)
        + sizeof(DWORD);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nTextLength;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt, szText, nTextLength);
    cnt += nTextLength;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = nCharacter;
    cnt += sizeof(BYTE);

    *reinterpret_cast<INT*>(pByteMessage + cnt) = nChapter;
    cnt += sizeof(INT);

    *reinterpret_cast<LONG*>(pByteMessage + cnt) = nTime;
    cnt += sizeof(LONG);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nIndex;
    cnt += sizeof(DWORD);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_JOURNAL,
        MSG_SUBTYPE_JOURNAL_ANNOUNCE_USER_ENTRY,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x439C20
BOOLEAN CBaldurMessage::OnAnnounceJournalUserEntry(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    DWORD nTextLength;
    BYTE nCharacter;
    INT nChapter;
    LONG nTime;
    DWORD nIndex;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    nTextLength = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    CString szText(reinterpret_cast<char*>(pByteMessage + cnt), nTextLength);
    cnt += nTextLength;

    nCharacter = *reinterpret_cast<BYTE*>(pByteMessage + cnt);
    cnt += sizeof(BYTE);

    nChapter = *reinterpret_cast<INT*>(pByteMessage + cnt);
    cnt += sizeof(INT);

    nTime = *reinterpret_cast<LONG*>(pByteMessage + cnt);
    cnt += sizeof(LONG);

    nIndex = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    m_bInOnJournalAnnounce = TRUE;
    g_pBaldurChitin->GetObjectGame()->GetJournal()->InsertEntryAfter(szText,
        nIndex,
        nChapter,
        nTime,
        nCharacter,
        0);
    m_bInOnJournalAnnounce = FALSE;

    return TRUE;
}

// 0x439D00
BOOLEAN CBaldurMessage::SendJournalEntryChangeToServer(CString szText, BYTE nCharacter, INT nChapter, DWORD nIndex)
{
    CString sHostName;
    DWORD nTextLength;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    nTextLength = szText.GetLength();
    dwSize = sizeof(DWORD)
        + nTextLength
        + sizeof(BYTE)
        + sizeof(INT)
        + sizeof(DWORD);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nTextLength;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt, szText, nTextLength);
    cnt += nTextLength;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = nCharacter;
    cnt += sizeof(BYTE);

    *reinterpret_cast<INT*>(pByteMessage + cnt) = nChapter;
    cnt += sizeof(INT);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nIndex;
    cnt += sizeof(DWORD);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_JOURNAL,
        MSG_SUBTYPE_JOURNAL_CHANGE_ENTRY,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x439EE0
BOOLEAN CBaldurMessage::OnSendEntryJournalChange(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    DWORD nTextLength;
    BYTE nCharacter;
    INT nChapter;
    DWORD nIndex;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    nTextLength = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    CString szText(reinterpret_cast<char*>(pByteMessage + cnt), nTextLength);
    cnt += nTextLength;

    nCharacter = *reinterpret_cast<BYTE*>(pByteMessage + cnt);
    cnt += sizeof(BYTE);

    nChapter = *reinterpret_cast<INT*>(pByteMessage + cnt);
    cnt += sizeof(INT);

    nIndex = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    g_pBaldurChitin->GetObjectGame()->GetJournal()->ChangeEntry(nIndex,
        szText,
        nChapter,
        nCharacter);

    return TRUE;
}

// 0x439FB0
BOOLEAN CBaldurMessage::AnnounceJournalEntryChange(CString szText, BYTE nCharacter, INT nChapter, DWORD nIndex)
{
    DWORD nTextLength;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    nTextLength = szText.GetLength();
    dwSize = sizeof(DWORD)
        + nTextLength
        + sizeof(BYTE)
        + sizeof(INT)
        + sizeof(DWORD);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nTextLength;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt, szText, nTextLength);
    cnt += nTextLength;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = nCharacter;
    cnt += sizeof(BYTE);

    *reinterpret_cast<INT*>(pByteMessage + cnt) = nChapter;
    cnt += sizeof(INT);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nIndex;
    cnt += sizeof(DWORD);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_JOURNAL,
        MSG_SUBTYPE_JOURNAL_ANNOUNCE_CHANGE,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x43A140
BOOLEAN CBaldurMessage::OnAnnounceJournalEntryChange(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    DWORD nTextLength;
    BYTE nCharacter;
    INT nChapter;
    DWORD nIndex;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    nTextLength = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    CString szText(reinterpret_cast<char*>(pByteMessage + cnt), nTextLength);
    cnt += nTextLength;

    nCharacter = *reinterpret_cast<BYTE*>(pByteMessage + cnt);
    cnt += sizeof(BYTE);

    nChapter = *reinterpret_cast<INT*>(pByteMessage + cnt);
    cnt += sizeof(INT);

    nIndex = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    m_bInOnJournalAnnounce = TRUE;
    g_pBaldurChitin->GetObjectGame()->GetJournal()->ChangeEntry(nIndex,
        szText,
        nChapter,
        nCharacter);
    m_bInOnJournalAnnounce = FALSE;

    return TRUE;
}

// The area-map-note message pair: the client sends the note to the host, the
// host announces it to everyone, and the two receivers (0x43A470/0x43A7C0)
// run the same CGameAreaNotes::Add the local UI does (0x47B330, fully ported
// in src/CGameAreaNotes.cpp). Payload, after the fixed message header: a
// BYTE-length area
// resref, its bytes, the note's start X and Y as WORDs, a DWORD-length note
// text, its bytes, the note's DWORD flags and its STRREF. DeleteANote sends an
// empty text with flags 0 and STRREF -1, which `sub_47B150` reads as "remove".
//
// 0x43A7C0
BOOLEAN CBaldurMessage::OnAnnounceAreaMapNote(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    // The host's announce reaches the other machines; only an established
    // session routes one.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return FALSE;
    }

    // The same body the sender's handler decodes, after the 3-byte header:
    //   {BYTE areaLen; char area[]; WORD startX; WORD startY;
    //    DWORD noteLen; char note[]; DWORD dwFlags; STRREF strRef}
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;

    BYTE nAreaLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    CString sArea(reinterpret_cast<char*>(pByteMessage + nOffset), nAreaLength);
    nOffset += nAreaLength;

    WORD nStartX = *reinterpret_cast<WORD*>(pByteMessage + nOffset);
    nOffset += sizeof(WORD);
    WORD nStartY = *reinterpret_cast<WORD*>(pByteMessage + nOffset);
    nOffset += sizeof(WORD);

    DWORD nNoteLength = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);
    CString sNote(reinterpret_cast<char*>(pByteMessage + nOffset), nNoteLength);
    nOffset += nNoteLength;

    DWORD dwFlags = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);

    // The announce flag keeps Add from sending the note back to the host (the
    // client branch of CGameAreaNotes::Add checks it), so the receiving
    // machine applies the note locally. The trailing STRREF is unread, as in
    // 0x43A470 (-1 lets Add resolve the text itself).
    m_bInOnAreaMapNoteAnnounce = TRUE;
    g_pBaldurChitin->GetObjectGame()->GetArea(sArea)->GetAreaNotes()->Add(sArea,
        nStartX,
        nStartY,
        sNote,
        dwFlags,
        -1);
    m_bInOnAreaMapNoteAnnounce = FALSE;

    return TRUE;
}

// 0x43A210
BOOLEAN CBaldurMessage::SendAreaMapNoteToServer(CString sArea, WORD nStartX, WORD nStartY, CString sNote, DWORD dwFlags, STRREF strRef)
{
    CString sHostName;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;
    DWORD nNoteLength;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    // NOTE: The original reads the host player's name straight out of the
    // session (name array chitin+0x1088 indexed by chitin+0x10E0), the same
    // GetHostPlayerName the neighbouring senders use.
    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    // The exe masks the area length to a BYTE before every use (and ebp,
    // 0xff at 0x43a2f8; threshold 0x43a302..0x43a30c, GetBuffer arg 0x43a368,
    // copy 0x43a379..0x43a390, X/Y/note offsets 0x43a397/0x43a3a0/0x43a3a7,
    // wire size 0x43a3fc): a 300-char area goes out as 44 bytes, not 300.
    // buf[0] gets the full length's low byte (0x43a36d) -- the same value.
    // The NOTE length stays full-width on both sides (dword store 0x43a3a7,
    // full copy 0x43a3bd..0x43a3d4).
    const BYTE nAreaLength = static_cast<BYTE>(sArea.GetLength());
    nNoteLength = sNote.GetLength();

    dwSize = sizeof(BYTE)
        + nAreaLength
        + sizeof(WORD)
        + sizeof(WORD)
        + sizeof(DWORD)
        + nNoteLength
        + sizeof(DWORD)
        + sizeof(STRREF);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = static_cast<BYTE>(nAreaLength);
    cnt += sizeof(BYTE);

    memcpy(pByteMessage + cnt, sArea.GetBuffer(nAreaLength), nAreaLength);
    cnt += nAreaLength;

    *reinterpret_cast<WORD*>(pByteMessage + cnt) = nStartX;
    cnt += sizeof(WORD);

    *reinterpret_cast<WORD*>(pByteMessage + cnt) = nStartY;
    cnt += sizeof(WORD);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nNoteLength;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt, sNote.GetBuffer(nNoteLength), nNoteLength);
    cnt += nNoteLength;

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = dwFlags;
    cnt += sizeof(DWORD);

    *reinterpret_cast<STRREF*>(pByteMessage + cnt) = strRef;
    cnt += sizeof(STRREF);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_AREAMAPNOTE,
        MSG_SUBTYPE_AREAMAPNOTE_SEND,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x43A5C0
BOOLEAN CBaldurMessage::AnnounceAreaMapNote(CString sArea, WORD nStartX, WORD nStartY, CString sNote, DWORD dwFlags, STRREF strRef)
{
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;
    DWORD nAreaLength;
    DWORD nNoteLength;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    nAreaLength = sArea.GetLength();
    nNoteLength = sNote.GetLength();

    dwSize = sizeof(BYTE)
        + nAreaLength
        + sizeof(WORD)
        + sizeof(WORD)
        + sizeof(DWORD)
        + nNoteLength
        + sizeof(DWORD)
        + sizeof(STRREF);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = static_cast<BYTE>(nAreaLength);
    cnt += sizeof(BYTE);

    memcpy(pByteMessage + cnt, sArea.GetBuffer(nAreaLength), nAreaLength);
    cnt += nAreaLength;

    *reinterpret_cast<WORD*>(pByteMessage + cnt) = nStartX;
    cnt += sizeof(WORD);

    *reinterpret_cast<WORD*>(pByteMessage + cnt) = nStartY;
    cnt += sizeof(WORD);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nNoteLength;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt, sNote.GetBuffer(nNoteLength), nNoteLength);
    cnt += nNoteLength;

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = dwFlags;
    cnt += sizeof(DWORD);

    *reinterpret_cast<STRREF*>(pByteMessage + cnt) = strRef;
    cnt += sizeof(STRREF);

    g_pChitin->cNetwork.SendSpecificMessage(CString(),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_AREAMAPNOTE,
        MSG_SUBTYPE_AREAMAPNOTE_ANNOUNCE,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x43A470
BOOLEAN CBaldurMessage::OnSendAreaMapNote(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    // The host receives the client's note; only an established session
    // routes one.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
        return FALSE;
    }

    // The sender's body, after the 3-byte header (the original trusts the
    // two lengths):
    //   {BYTE areaLen; char area[]; WORD startX; WORD startY;
    //    DWORD noteLen; char note[]; DWORD dwFlags; STRREF strRef}
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;

    BYTE nAreaLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    CString sArea(reinterpret_cast<char*>(pByteMessage + nOffset), nAreaLength);
    nOffset += nAreaLength;

    WORD nStartX = *reinterpret_cast<WORD*>(pByteMessage + nOffset);
    nOffset += sizeof(WORD);
    WORD nStartY = *reinterpret_cast<WORD*>(pByteMessage + nOffset);
    nOffset += sizeof(WORD);

    DWORD nNoteLength = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);
    nOffset += sizeof(DWORD);
    CString sNote(reinterpret_cast<char*>(pByteMessage + nOffset), nNoteLength);
    nOffset += nNoteLength;

    DWORD dwFlags = *reinterpret_cast<DWORD*>(pByteMessage + nOffset);

    // NOTE: The original reads the flags and passes the text reference as -1:
    // the trailing STRREF both senders put on the wire is not read, and the
    // note is re-resolved locally from its text (CGameAreaNotes::Add adds the
    // TLK override itself). Kept, as the binary has it.
    g_pBaldurChitin->GetObjectGame()->GetArea(sArea)->GetAreaNotes()->Add(sArea,
        nStartX,
        nStartY,
        sNote,
        dwFlags,
        -1);

    return TRUE;
}

// 0x43A910
BOOLEAN CBaldurMessage::SendBiographyToServer(BYTE nFixedPartyId, CString szBio)
{
    CString sHostName;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;
    DWORD nTextLength;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    nTextLength = szBio.GetLength();
    dwSize = nTextLength
        + sizeof(DWORD)
        + sizeof(BYTE);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nTextLength;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt, szBio.GetBuffer(nTextLength), nTextLength);
    cnt += nTextLength;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = nFixedPartyId;
    cnt += sizeof(BYTE);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_BIOGRAPHY,
        MSG_SUBTYPE_BIOGRAPHY_CHANGE,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x43AAD0
BOOLEAN CBaldurMessage::OnSendBiography(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    DWORD nTextLength;
    BYTE nFixedPartyId;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    nTextLength = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    CString szText(reinterpret_cast<char*>(pByteMessage + cnt), nTextLength);
    cnt += nTextLength;

    nFixedPartyId = *reinterpret_cast<BYTE*>(pByteMessage + cnt);
    cnt += sizeof(BYTE);

    g_pBaldurChitin->GetObjectGame()->ChangeBiography(nFixedPartyId, szText);

    return TRUE;
}

// 0x43AB90
BOOLEAN CBaldurMessage::AnnounceBiography(BYTE nFixedPartyId, CString szBio)
{
    CString sHostName;
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;
    DWORD nTextLength;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    nTextLength = szBio.GetLength();
    dwSize = nTextLength
        + sizeof(DWORD)
        + sizeof(BYTE);

    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = nTextLength;
    cnt += sizeof(DWORD);

    memcpy(pByteMessage + cnt, szBio.GetBuffer(nTextLength), nTextLength);
    cnt += nTextLength;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = nFixedPartyId;
    cnt += sizeof(BYTE);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_BIOGRAPHY,
        MSG_SUBTYPE_BIOGRAPHY_CHANGE_ANNOUNCE,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x43AD80
BOOLEAN CBaldurMessage::OnAnnounceBiography(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    DWORD cnt;
    DWORD nTextLength;
    BYTE nFixedPartyId;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    nTextLength = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    CString szBio(reinterpret_cast<char*>(pByteMessage + cnt), nTextLength);
    cnt += nTextLength;

    nFixedPartyId = *reinterpret_cast<BYTE*>(pByteMessage + cnt);
    cnt += sizeof(BYTE);

    m_bInOnAnnounceBiography = TRUE;

    g_pBaldurChitin->GetObjectGame()->ChangeBiography(nFixedPartyId, szBio);

    m_bInOnAnnounceBiography = FALSE;

    return TRUE;
}

// FIXME: `sAreaString` should be reference.
// 0x43B080
BOOLEAN CBaldurMessage::OnDeleteAreaPoll(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    // The host's poll reaches the clients; only a connected client votes.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished
        || g_pChitin->cNetwork.m_bIsHost == TRUE) {
        return FALSE;
    }

    // The poll after the 3-byte header: {BYTE areaLen; char area[]}.
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;
    BYTE nAreaLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    CString sArea(reinterpret_cast<char*>(pByteMessage + nOffset), nAreaLength);
    nOffset += nAreaLength;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // The client votes yes when the area exists, holds no creatures and is
    // not the game's master area; an existing vote marker is cleared.
    BOOLEAN bVote = FALSE;
    CGameArea* pArea = pGame->GetArea(sArea);
    if (pArea != NULL
        && pArea->m_nCharacters == 0
        && pArea != pGame->m_pGameAreaMaster) {
        pArea->field_AE6 = 0;
        bVote = TRUE;
    }

    SendDeleteAreaVote(sArea, bVote);

    return TRUE;
}

// 0x43B680
BOOLEAN CBaldurMessage::DeleteArea(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    (void)nMsgFrom;
    (void)dwSize;

    // The host's result reaches the clients; only a connected client acts on
    // it.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished
        || g_pChitin->cNetwork.m_bIsHost == TRUE) {
        return FALSE;
    }

    // The result after the 3-byte header: {BYTE areaLen; char area[];
    // BYTE bDelete}.
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;
    BYTE nAreaLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    CString sArea(reinterpret_cast<char*>(pByteMessage + nOffset), nAreaLength);
    nOffset += nAreaLength;
    BYTE bDelete = pByteMessage[nOffset];

    CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(sArea);
    if (pArea != NULL) {
        if (bDelete == 1) {
            g_pBaldurChitin->m_pEngineWorld->DeleteArea(pArea);
        } else {
            // Not deleted: leave the area marked so the client will not try
            // to enter it again.
            pArea->field_AE6 = 1;
        }
    }

    return TRUE;
}

// 0x43B380
BOOLEAN CBaldurMessage::OnDeleteAreaResult(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    (void)dwSize;

    // The vote arrives at the host, which is running the poll. The exe tests
    // the host flag for zero (0x43b3b5 test al,al / 0x43b3b7 je 0x43b49e:
    // bail iff m_bIsHost == 0, any nonzero value proceeds), not for ==1.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished
        || g_pChitin->cNetwork.m_bIsHost == 0) {
        return FALSE;
    }

    // A client's vote after the 3-byte header: {BYTE areaLen; char area[];
    // BYTE vote}.
    DWORD nOffset = CNetwork::SPEC_MSG_HEADER_LENGTH;
    BYTE nAreaLength = pByteMessage[nOffset];
    nOffset += sizeof(BYTE);
    CString sArea(reinterpret_cast<char*>(pByteMessage + nOffset), nAreaLength);
    nOffset += nAreaLength;
    BYTE nVote = pByteMessage[nOffset];

    // Only a vote for the area being polled counts, and only in the poll's
    // matching voter slot. The tally itself is DeleteAreaBallotResult's.
    if (m_bDeleteAreaPolling == TRUE) {
        if (strcmp(GetDeleteAreaString(), sArea) == 0) {
            PLAYER_ID nPlayerID = g_pChitin->cNetwork.GetPlayerID(nMsgFrom);
            for (INT nPlayer = 0; nPlayer < 6; nPlayer++) {
                if (m_pnDeleteAreaVoters[nPlayer] == nPlayerID) {
                    m_pnDeleteAreaVotes[nPlayer] = nVote;
                }
            }
        }
    }

    return TRUE;
}

// 0x43B1A0
BOOLEAN CBaldurMessage::SendDeleteAreaVote(CString sArea, BOOLEAN bVote)
{
    char nVote = bVote == TRUE ? 'y' : 'n';

    // Only a client votes: the host receives the votes (0x43B380), it never
    // sends one.
    if (!g_pChitin->cNetwork.m_bConnectionEstablished
        || g_pChitin->cNetwork.m_bIsHost == TRUE) {
        return FALSE;
    }

    CString sHostName;
    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    // The exe masks the length to a BYTE before every use (and ebx, 0xff at
    // 0x43b261; threshold 0x43b267..0x43b272, copy 0x43b2b3..0x43b2c4, vote
    // index 0x43b2ca, wire size 0x43b2e4): a 300-char name goes out as 46
    // bytes, not 302.
    const BYTE nAreaLength = static_cast<BYTE>(sArea.GetLength());
    DWORD dwSize = sizeof(BYTE) + nAreaLength + sizeof(BYTE);

    BYTE* pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    DWORD cnt = 0;
    pByteMessage[cnt++] = static_cast<BYTE>(nAreaLength);
    memcpy(pByteMessage + cnt, sArea.GetBuffer(nAreaLength), nAreaLength);
    cnt += nAreaLength;
    pByteMessage[cnt++] = static_cast<BYTE>(nVote);

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_DELETEAREA,
        MSG_SUBTYPE_DELETEAREA_VOTE,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

//
// 0x43AE40
BOOLEAN CBaldurMessage::StartDeleteAreaPoll(CString sAreaString, BOOLEAN bResend)
{
    DWORD nLength;
    DWORD cnt;
    BYTE* pMessage;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    // A resend keeps the votes already cast; a new poll asks every player.
    if (bResend == FALSE) {
        for (BYTE nPlayer = 0; nPlayer < CMultiplayerSettings::MAX_PLAYERS; nPlayer++) {
            PLAYER_ID idPlayer = g_pChitin->cNetwork.GetPlayerID(nPlayer);
            m_pnDeleteAreaVoters[nPlayer] = idPlayer;

            if (idPlayer == 0 || idPlayer == g_pChitin->cNetwork.m_idLocalPlayer) {
                m_pnDeleteAreaVotes[nPlayer] = DELETEAREA_EMPTY_VOTE;
            } else {
                m_pnDeleteAreaVotes[nPlayer] = DELETEAREA_PENDING_VOTE;
            }
        }
    }

    SetDeleteAreaString(sAreaString);
    m_bDeleteAreaPolling = TRUE;
    m_dwDeleteAreaTimeout = GetTickCount() + 5000;

    // NOTE: The original prefixes the area name with its length as a single
    // byte (0x43AF63).
    nLength = sAreaString.GetLength() & 0xff;
    pMessage = CreateBuffer(nLength + 1);
    if (pMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BYTE*>(pMessage + cnt) = static_cast<BYTE>(nLength);
    cnt += sizeof(BYTE);

    memcpy(pMessage + cnt, sAreaString, nLength);
    cnt += nLength;

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_DELETEAREA,
        MSG_SUBTYPE_DELETEAREA_POLL,
        pMessage,
        cnt);

    DestroyBuffer(pMessage);

    return TRUE;
}

// FIXME: `sAreaString` should be reference.
//
// 0x43B030
void CBaldurMessage::SetDeleteAreaString(CString sAreaString)
{
    m_sDeleteAreaString = sAreaString;
}

// 0x43B4C0
CString CBaldurMessage::GetDeleteAreaString()
{
    return m_sDeleteAreaString;
}

// FIXME: `sAreaString` should be reference.
//
// 0x43B4E0
BOOLEAN CBaldurMessage::ResolveDeleteAreaPoll(CString sAreaString, BOOLEAN bResult)
{
    DWORD nLength;
    DWORD cnt;
    BYTE* pMessage;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    m_sDeleteAreaString = "";
    m_bDeleteAreaPolling = FALSE;
    m_dwDeleteAreaTimeout = 0;

    for (BYTE nPlayer = 0; nPlayer < CMultiplayerSettings::MAX_PLAYERS; nPlayer++) {
        m_pnDeleteAreaVoters[nPlayer] = 0;
        m_pnDeleteAreaVotes[nPlayer] = DELETEAREA_EMPTY_VOTE;
    }

    // NOTE: The original prefixes the area name with its length as a single
    // byte and appends the result after it (0x43B59D, 0x43B5C6).
    nLength = sAreaString.GetLength() & 0xff;
    pMessage = CreateBuffer(nLength + 2);
    if (pMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BYTE*>(pMessage + cnt) = static_cast<BYTE>(nLength);
    cnt += sizeof(BYTE);

    memcpy(pMessage + cnt, sAreaString, nLength);
    cnt += nLength;

    *reinterpret_cast<BYTE*>(pMessage + cnt) = bResult;
    cnt += sizeof(BYTE);

    g_pChitin->cNetwork.SendSpecificMessage(CString(""),
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_ALL_PLAYERS,
        MSG_TYPE_DELETEAREA,
        MSG_SUBTYPE_DELETEAREA_RESULT,
        pMessage,
        cnt);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x43B780
BOOLEAN CBaldurMessage::CancelDeleteAreaPoll()
{
    BYTE cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    m_sDeleteAreaString = "";
    m_bDeleteAreaPolling = FALSE;
    m_dwDeleteAreaTimeout = 0;

    for (cnt = 0; cnt < 6; cnt++) {
        m_pnDeleteAreaVoters[cnt] = 0;
        m_pnDeleteAreaVotes[cnt] = DELETEAREA_EMPTY_VOTE;
    }

    return TRUE;
}

// 0x43B7E0
BOOLEAN CBaldurMessage::CanResolveDeleteAreaPoll()
{
    BYTE cnt;
    BOOLEAN bPendingVote;
    BOOLEAN bAlive;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    // A voter that left or joined since the poll started resolves it.
    for (cnt = 0; cnt < CMultiplayerSettings::MAX_PLAYERS; cnt++) {
        if (cnt != g_pChitin->cNetwork.m_nLocalPlayer) {
            if (m_pnDeleteAreaVoters[cnt] != g_pChitin->cNetwork.GetPlayerID(cnt)) {
                return TRUE;
            }
        }
    }

    bPendingVote = FALSE;

    for (cnt = 0; cnt < CMultiplayerSettings::MAX_PLAYERS; cnt++) {
        if (cnt != g_pChitin->cNetwork.m_nLocalPlayer
            && m_pnDeleteAreaVoters[cnt] != 0
            && m_pnDeleteAreaVotes[cnt] == DELETEAREA_PENDING_VOTE) {
            bPendingVote = TRUE;
        }
    }

    bAlive = FALSE;

    for (SHORT nSlot = 0; nSlot < 6; nSlot++) {
        LONG nCharacterId = g_pBaldurChitin->GetObjectGame()->GetFixedOrderCharacterId(nSlot);
        CGameObject* pObject;

        BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
        if (rc == CGameObjectArray::SUCCESS) {
            // NOTE: The party can wait out the poll as long as one member
            // is not dead (`m_baseStats.m_generalState` & STATE_DEAD).
            if ((static_cast<CGameSprite*>(pObject)->m_baseStats.m_generalState & STATE_DEAD) == 0) {
                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
                bAlive = TRUE;
                break;
            }

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    }

    if (bPendingVote == FALSE && bAlive == TRUE) {
        return TRUE;
    }

    return FALSE;
}

// 0x43B980
BOOLEAN CBaldurMessage::DeleteAreaBallotResult()
{
    BYTE cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    for (cnt = 0; cnt < CMultiplayerSettings::MAX_PLAYERS; cnt++) {
        if (cnt != g_pChitin->cNetwork.m_nLocalPlayer) {
            if (m_pnDeleteAreaVoters[cnt] != g_pChitin->cNetwork.GetPlayerID(cnt)) {
                return FALSE;
            }
        }
    }

    BOOLEAN bAggregateVote = TRUE;

    for (cnt = 0; cnt < CMultiplayerSettings::MAX_PLAYERS; cnt++) {
        if (cnt != g_pChitin->cNetwork.m_nLocalPlayer) {
            if (m_pnDeleteAreaVoters[cnt] != 0
                && m_pnDeleteAreaVotes[cnt] != DELETEAREA_YES_VOTE) {
                bAggregateVote = FALSE;
            }
        }
    }

    return bAggregateVote;
}

// 0x43BA50
BOOLEAN CBaldurMessage::MultiplayerSynchRequest()
{
    CString sHostName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSYNCH,
        MSG_SUBTYPE_MPSYNCH_REQUEST,
        NULL,
        0);

    return TRUE;
}

// 0x43BB60
BOOLEAN CBaldurMessage::OnMultiplayerSynchRequest(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    m_nMultiplayerSynchClientLocation = static_cast<BYTE>(nMsgFrom);
    m_bMultiplayerSynchClientPending = FALSE;
    m_bMultiplayerSynchServerPending = TRUE;
    m_bMultiplayerSynchServerFinished = FALSE;

    // FIXME: Global.
    g_pBaldurChitin->GetBaldurMessage()->RequestClientSignal(SIGNAL_MPSYNCH);

    return TRUE;
}

// 0x43BBC0
BOOLEAN CBaldurMessage::MultiplayerSynchReply()
{
    CString sPlayerName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(m_nMultiplayerSynchClientLocation, sPlayerName);

    if (sPlayerName == "") {
        return FALSE;
    }

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSYNCH,
        MSG_SUBTYPE_MPSYNCH_REPLY,
        NULL,
        0);

    m_bMultiplayerSynchServerPending = FALSE;
    m_bMultiplayerSynchServerFinished = FALSE;
    m_nMultiplayerSynchClientLocation = -1;

    return TRUE;
}

// 0x43BCD0
BOOLEAN CBaldurMessage::OnMultiplayerSynchReply(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    m_bMultiplayerSynchClientFinished = TRUE;

    return TRUE;
}

// FIXME: `sPlayerName` should be reference.
//
// 0x43BD00
BOOLEAN CBaldurMessage::VersionServer(CString sPlayerName)
{
    BYTE* pByteMessage;
    DWORD dwSize;
    DWORD cnt;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    CString sLocalPlayerName;

    sLocalPlayerName = g_pChitin->cNetwork.m_sLocalPlayerName;
    if (sPlayerName == sLocalPlayerName) {
        return FALSE;
    }

    CString sFinalVersion;
    CString sVersion(CChitin::m_sVersionNumber);
    CString sBuild(CChitin::m_sBuildNumber);

    INT nMajor;
    INT nMinor;
    sscanf(sVersion, "%d, %d", &nMajor, &nMinor);

    sFinalVersion.Format("v%d.%d.%s", nMajor, nMinor, (LPCSTR)sBuild);

    BYTE nFinalVersionLength = static_cast<BYTE>(sFinalVersion.GetLength());

    dwSize = sizeof(BYTE)
        + sizeof(BYTE)
        + nFinalVersionLength
        + sizeof(BYTE)
        + sizeof(DWORD);
    pByteMessage = CreateBuffer(dwSize);
    if (pByteMessage == NULL) {
        return FALSE;
    }

    cnt = 0;

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = VERSION_NUM_FIELDS;
    cnt += sizeof(BYTE);

    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = nFinalVersionLength;
    cnt += sizeof(BYTE);

    memcpy(pByteMessage + cnt, sFinalVersion.GetBuffer(nFinalVersionLength), nFinalVersionLength);
    cnt += nFinalVersionLength;

    // Expansion pack.
    *reinterpret_cast<BYTE*>(pByteMessage + cnt) = 0;
    cnt += sizeof(BYTE);

    *reinterpret_cast<DWORD*>(pByteMessage + cnt) = CChitin::TIMER_UPDATES_PER_SECOND;
    cnt += sizeof(DWORD);

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED | CNetwork::SEND_JOINING_PLAYERS,
        MSG_TYPE_VERSION,
        MSG_SUBTYPE_VERSION_SERVER,
        pByteMessage,
        dwSize);

    DestroyBuffer(pByteMessage);

    return TRUE;
}

// 0x43BF80
BOOLEAN CBaldurMessage::OnVersionServer(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    CString sClientVersion;
    CString sVersion(CChitin::m_sVersionNumber);
    CString sBuild(CChitin::m_sBuildNumber);

    INT nMajor;
    INT nMinor;
    sscanf(sVersion, "%d, %d", &nMajor, &nMinor);

    sClientVersion.Format("v%d.%d.%s", nMajor, nMinor, (LPCSTR)sBuild);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    // Skip num fields.
    cnt++;

    BYTE nServerVersionLength = *reinterpret_cast<BYTE*>(pByteMessage + cnt);
    cnt += sizeof(BYTE);

    CString sServerVersion(reinterpret_cast<char*>(pByteMessage + cnt), nServerVersionLength);
    cnt += nServerVersionLength;

    if (sClientVersion != sServerVersion) {
        m_bVersionControlShutdown = TRUE;
        m_nVersionControlShutdownReason = 1;
        SetVersionControlShutdownServerString(sServerVersion);
        SetVersionControlShutdownClientString(sClientVersion);
        g_pChitin->cNetwork.CloseSession(TRUE);
        return FALSE;
    }

    BYTE nServerExpansion = *reinterpret_cast<BYTE*>(pByteMessage + cnt);
    cnt += sizeof(BYTE);

    if (nServerExpansion != 0) {
        CString sClientExpansion;
        CString sServerExpansion;

        m_bVersionControlShutdown = TRUE;
        m_nVersionControlShutdownReason = 2;

        sServerExpansion.Format("%d", nServerExpansion);
        sClientExpansion.Format("%d", 0);

        SetVersionControlShutdownServerString(sServerExpansion);
        SetVersionControlShutdownClientString(sClientExpansion);

        m_bVersionControlShutdown = TRUE;
        g_pChitin->cNetwork.CloseSession(TRUE);
        return FALSE;
    }

    DWORD nServerFrameRate = *reinterpret_cast<DWORD*>(pByteMessage + cnt);
    cnt += sizeof(DWORD);

    if (nServerFrameRate != CChitin::TIMER_UPDATES_PER_SECOND) {
        CString sClientFrameRate;
        CString sServerFrameRate;

        m_bVersionControlShutdown = TRUE;
        // The exe writes reason 3 here (0x43C1D7, `mov byte [esi+0xEE], 3`), distinct
        // from the expansion arm's 2 (0x43C11F) -- the shutdown screens map 3 to
        // strref 1614 (frame rate mismatch).
        m_nVersionControlShutdownReason = 3;

        sServerFrameRate.Format("%d", nServerFrameRate);
        sClientFrameRate.Format("%d", CChitin::TIMER_UPDATES_PER_SECOND);

        SetVersionControlShutdownServerString(sServerFrameRate);
        SetVersionControlShutdownClientString(sClientFrameRate);

        m_bVersionControlShutdown = TRUE;
        g_pChitin->cNetwork.CloseSession(TRUE);
        return FALSE;
    }

    return TRUE;
}

// FIXME: `sValue` should be reference.
//
// 0x43C2F0
void CBaldurMessage::SetVersionControlShutdownServerString(CString sValue)
{
    m_sVersionControlShutdownServerString = sValue;
}

// FIXME: `sValue` should be reference.
//
// 0x43C340
void CBaldurMessage::SetVersionControlShutdownClientString(CString sValue)
{
    m_sVersionControlShutdownClientString = sValue;
}

// 0x43C390
BYTE* CBaldurMessage::PollSpecificMessageType(BYTE nMsgType, BYTE nMsgSubType, INT& nMsgFrom, DWORD& dwSize)
{
    for (INT nPlayerNumber = 0; nPlayerNumber < 6; nPlayerNumber++) {
        if (g_pChitin->cNetwork.GetPlayerID(nPlayerNumber) != 0) {
            CString sPlayerName;
            g_pChitin->cNetwork.GetPlayerName(nPlayerNumber, sPlayerName);

            if (g_pChitin->cNetwork.PeekSpecificMessage(sPlayerName, nMsgType, nMsgSubType) == TRUE) {
                nMsgFrom = nPlayerNumber;
                return g_pChitin->cNetwork.FetchSpecificMessage(sPlayerName,
                    nMsgType,
                    nMsgSubType,
                    dwSize);
            }
        }
    }

    return NULL;
}

// 0x43C4A0
void CBaldurMessage::HandleBlockingMessages()
{
    INT nMsgFrom;
    BYTE* pData;
    DWORD dwSize;

    m_bInHandleBlockingMessages = TRUE;

    pData = PollSpecificMessageType(MSG_TYPE_RESOURCE,
        MSG_SUBTYPE_RESOURCE_DEMAND,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnResourceDemanded(nMsgFrom, pData, dwSize);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_FULLDEMAND,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnSettingsFullDemanded(nMsgFrom);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_PLAYERCHAR,
        MSG_SUBTYPE_PLAYERCHAR_UPDATE_DEMAND,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnUpdateDemandCharacterSlot(nMsgFrom, pData, dwSize);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_PLAYERCHAR,
        MSG_SUBTYPE_PLAYERCHAR_DEMAND_SLOT,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnDemandCharacterSlot(nMsgFrom, pData, dwSize);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_SWAPITEM,
        MSG_SUBTYPE_SWAPITEM_REQUEST,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnSwapItemRequest(nMsgFrom, pData, dwSize);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_DIALOG,
        MSG_SUBTYPE_DIALOG_PERMIT_REQUEST,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnDialogRequestToServer(nMsgFrom, pData, dwSize);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_LEAVEAREALUA,
        MSG_SUBTYPE_LEAVEAREALUA_PERMIT_REQUEST,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnLeaveAreaLuaRequestToServer(nMsgFrom, pData, dwSize);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_LEAVEAREANAME,
        MSG_SUBTYPE_LEAVEAREANAME_PERMIT_REQUEST,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnLeaveAreaNameRequestToServer(nMsgFrom, pData, dwSize);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_DEMAND_NIGHTMAREMODE,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnDemandSettingsNightmareMode(nMsgFrom);
        delete[] pData;
    }

    pData = PollSpecificMessageType(MSG_TYPE_PLAYERCHAR,
        MSG_SUBTYPE_PLAYERCHAR_70,
        nMsgFrom,
        dwSize);
    if (pData != NULL) {
        OnDemandCharacterUpdate(nMsgFrom, pData, dwSize);
        delete[] pData;
    }

    m_bInHandleBlockingMessages = FALSE;
}

// 0x43C750
BOOLEAN CBaldurMessage::GetGameSpyQueryBasic(CString& sResponse)
{
    CString sGameName;
    CString sGameVersion;

    g_pChitin->GetGameSpyGameName(sGameName);
    sGameVersion = CChitin::m_sBuildNumber;

    CString sLocation;
    GetPrivateProfileStringA("GameSpy",
        "Location",
        "US",
        sLocation.GetBuffer(128),
        128,
        g_pBaldurChitin->GetIniFileName());
    sLocation.ReleaseBuffer();

    sResponse.Format("\\gamename\\%s\\gamever\\%s\\location\\%s",
        sGameName,
        sGameVersion,
        sLocation);

    return TRUE;
}

// 0x43C860
BOOLEAN CBaldurMessage::GetGameSpyQueryInfo(CString& sResponse)
{
    CString sSessionName;
    CString sPortNumber;
    CString sIPAddress;
    CString sChapter;
    CString sResRef;
    CString sMapName;
    CString sGameType;
    CString sNumPlayers;
    CString sNumCharacters;
    CString sMaxCharacters;
    CString sMaxPlayers;
    CString sGameMode;

    sSessionName = g_pChitin->cNetwork.m_sSessionNameToMake;

    // NOTE: Uninline.
    GameSpyRemoveBadCharacters(sSessionName);

    sPortNumber = "5123";

    // NOTE: Uninline.
    INT nChapter = g_pBaldurChitin->GetObjectGame()->GetCurrentChapter();

    // 0x43C94D: a negative chapter counts as 0.
    if (nChapter < 0) {
        nChapter = 0;
    }

    sResRef = "chapters";
    CList<DWORD, DWORD>* pList = g_pBaldurChitin->GetObjectGame()->GetRuleTables().GetChapterText(CResRef(sResRef), nChapter);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CBaldurMessage.cpp
    // __LINE__: 16551
    UTIL_ASSERT(pList != NULL);

    if (pList->GetCount() > 0) {
        sChapter = CBaldurEngine::FetchString(pList->GetHead());
    }

    delete pList;

    sMapName = sChapter;

    // NOTE: Uninline.
    GameSpyRemoveBadCharacters(sMapName);

    sGameType = "cooperative";

    // NOTE: Uninline.
    GameSpyRemoveBadCharacters(sGameType);

    INT nNumCharacters = 0;
    for (INT nCharacter = 0; nCharacter < CMultiplayerSettings::MAX_CHARACTERS; nCharacter++) {
        if (g_pBaldurChitin->GetObjectGame()->GetCharacterId(nCharacter) != CGameObjectArray::INVALID_INDEX) {
            nNumCharacters++;
        }
    }

    sNumCharacters.Format("%d", nNumCharacters);
    sMaxCharacters.Format("%d", CMultiplayerSettings::MAX_CHARACTERS);

    INT nNumPlayers = 0;
    for (INT nPlayer = 0; nPlayer < CMultiplayerSettings::MAX_PLAYERS; ++nPlayer) {
        if (g_pChitin->cNetwork.GetPlayerID(nPlayer) != 0) {
            nNumPlayers++;
        }
    }

    sNumPlayers.Format("%d", nNumPlayers);
    sMaxPlayers.Format("%d", CMultiplayerSettings::MAX_PLAYERS);

    if (g_pChitin->cNetwork.m_bAllowNewConnections == TRUE) {
        sGameMode = "openplaying";
    } else {
        sGameMode = "closedplaying";
    }

    // NOTE: Uninline.
    GameSpyRemoveBadCharacters(sGameMode);

    sResponse.Format("\\hostname\\%s"
                     "\\hostport\\%s"
                     "\\mapname\\%s"
                     "\\gametype\\%s"
                     "\\numcharacters\\%s"
                     "\\maxcharacters\\%s"
                     "\\numplayers\\%s"
                     "\\maxplayers\\%s"
                     "\\gamemode\\%s",
        sSessionName,
        sPortNumber,
        sMapName,
        sGameType,
        sNumCharacters,
        sMaxCharacters,
        sNumPlayers,
        sMaxPlayers,
        sGameMode);

    return TRUE;
}

// 0x43CC90
BOOLEAN CBaldurMessage::GetGameSpyQueryRules(CString& sResponse)
{
    CString sPassword;
    CString sPasswordProtection;
    CString sFrameRate;
    CString sReputation;
    CString sDifficulty;
    CString sModifyCharacters;
    CString sBuyAndSell;
    CString sAreaTransition;
    CString sDialog;
    CString sViewCharacters;
    CString sPausing;
    CString sLeader;
    CString sImportXP;
    CString sImportItems;

    sPassword = g_pChitin->cNetwork.m_sSessionPassword;
    sPasswordProtection.Format("%d", sPassword != "");
    sFrameRate.Format("%d", CChitin::TIMER_UPDATES_PER_SECOND);

    // NOTE: Uninline.
    GameSpyRemoveBadCharacters(sFrameRate);

    SHORT nReputation = g_pBaldurChitin->GetObjectGame()->GetReputation();
    STRREF strReputation = g_pBaldurChitin->GetObjectGame()->GetRuleTables().GetReputationDescription(nReputation);
    sReputation = CBaldurEngine::FetchString(strReputation);

    // NOTE: Uninline.
    GameSpyRemoveBadCharacters(sReputation);

    STRREF strDifficulty;
    if (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nMPDifficultyMultiplier <= -50) {
        strDifficulty = 11308;
    } else if (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nMPDifficultyMultiplier <= -25) {
        strDifficulty = 11309;
    } else if (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nMPDifficultyMultiplier <= 0) {
        strDifficulty = 11311;
    } else if (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nMPDifficultyMultiplier <= 50) {
        strDifficulty = 11312;
    } else {
        strDifficulty = 11313;
    }
    sDifficulty = CBaldurEngine::FetchString(strDifficulty);

    // NOTE: Uninline.
    GameSpyRemoveBadCharacters(sDifficulty);

    BYTE nImportingBitField = g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_nImportingBitField;
    sImportXP.Format("%d", (nImportingBitField & CMultiplayerSettings::IMPORT_EXPERIENCE) != 0);
    sImportItems.Format("%d", (nImportingBitField & CMultiplayerSettings::IMPORT_ITEMS) != 0);

    for (BYTE nPermission = 0; nPermission < CGamePermission::TOTAL_PERMISSIONS; ++nPermission) {
        BOOLEAN bPermission = g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetPermission(-1, nPermission);
        switch (nPermission) {
        case 0:
            sBuyAndSell.Format("%d", bPermission != FALSE);
            break;
        case 1:
            sAreaTransition.Format("%d", bPermission != FALSE);
            break;
        case 2:
            sDialog.Format("%d", bPermission != FALSE);
            break;
        case 3:
            sViewCharacters.Format("%d", bPermission != FALSE);
            break;
        case 4:
            sPausing.Format("%d", bPermission != FALSE);
            break;
        case 6:
            sLeader.Format("%d", bPermission != FALSE);
            break;
        case 7:
            sModifyCharacters.Format("%d", bPermission != FALSE);
            break;
        }
    }

    sResponse.Format("\\PasswordProtection\\%s"
                     "\\FrameRate\\%s"
                     "\\PartyReputation\\%s"
                     "\\DifficultyLevel\\%s"
                     "\\Import:XP\\%s"
                     "\\Import:Items\\%s"
                     "\\Permit:ModifyCharacters\\%s"
                     "\\Permit:Buy&Sell\\%s"
                     "\\Permit:AreaTransition\\%s"
                     "\\Permit:Dialog\\%s"
                     "\\Permit:ViewCharacters\\%s"
                     "\\Permit:Pausing\\%s"
                     "\\Permit:Leader\\%s",
        sPasswordProtection,
        sFrameRate,
        sReputation,
        sDifficulty,
        sImportXP,
        sImportItems,
        sModifyCharacters,
        sBuyAndSell,
        sAreaTransition,
        sDialog,
        sViewCharacters,
        sPausing,
        sLeader);

    return TRUE;
}

// 0x43D120
BOOLEAN CBaldurMessage::GetGameSpyQueryPlayers(CString& sResponse)
{
    CString sName;
    CString sRace;
    CString sClass;
    CString sLevel;
    CString sPlayerName;
    CString string;
    INT nCharacter;
    INT nPlayer;
    INT nCharacters = 0;

    sResponse = "";

    for (nCharacter = 0; nCharacter < CMultiplayerSettings::MAX_CHARACTERS; nCharacter++) {
        sName = "";
        sRace = "";
        sClass = "";
        sLevel = "";
        sPlayerName = "";

        if (g_pBaldurChitin->GetObjectGame()->GetGameSpyCharacterInformation(nCharacter, sName, sRace, sClass, sLevel) == TRUE) {
            nPlayer = g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetCharacterControlledByPlayer(nCharacter);
            g_pChitin->cNetwork.GetPlayerName(nPlayer, sPlayerName);

            // NOTE: Uninline.
            GameSpyRemoveBadCharacters(sName);

            // NOTE: Uninline.
            GameSpyRemoveBadCharacters(sRace);

            // NOTE: Uninline.
            GameSpyRemoveBadCharacters(sClass);

            // NOTE: Uninline.
            GameSpyRemoveBadCharacters(sLevel);

            // NOTE: Uninline.
            GameSpyRemoveBadCharacters(sPlayerName);

            string.Format("\\player_%d\\%s\\team_%d\\%s\\race_%d\\%s\\class_%d\\%s\\level_%d\\%s",
                nCharacters,
                sName,
                nCharacters,
                sPlayerName,
                nCharacters,
                sRace,
                nCharacters,
                sClass,
                nCharacters,
                sLevel);

            sResponse += string;

            nCharacters++;
        }
    }

    if (nCharacters == 0) {
        sResponse.Format("\\player_0\\No Game Loaded");
    }

    return TRUE;
}

// NOTE: Inlined.
void CBaldurMessage::GameSpyRemoveBadCharacters(CString& sString)
{
    for (int index = 0; index < sString.GetLength(); index++) {
        if (sString[index] == '\\') {
            sString.SetAt(index, '/');
        }
    }
}

// 0x43D3D0
BOOL CBaldurMessage::SendSettingsNightmareMode(const CString& sPlayerName)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    BOOL bNightmareMode = g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nNightmareMode;

    if (sPlayerName != "") {
        g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
            CNetwork::SEND_GUARANTEED,
            MSG_TYPE_MPSETTINGS,
            MSG_SUBTYPE_MPSETTINGS_NIGHTMAREMODE,
            &bNightmareMode,
            sizeof(bNightmareMode));
    } else {
        g_pChitin->cNetwork.SendSpecificMessage(CString(""),
            CNetwork::SEND_ALL_PLAYERS | CNetwork::SEND_GUARANTEED | CNetwork::SEND_JOINING_PLAYERS,
            MSG_TYPE_MPSETTINGS,
            MSG_SUBTYPE_MPSETTINGS_NIGHTMAREMODE,
            &bNightmareMode,
            sizeof(bNightmareMode));
    }

    return TRUE;
}

// 0x43D520
BOOLEAN CBaldurMessage::OnSettingsNightmareMode(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    if (nMsgFrom != g_pChitin->cNetwork.FindPlayerLocationByID(g_pChitin->cNetwork.GetHostPlayerID(), FALSE)) {
        return FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nNightmareMode = pByteMessage[CNetwork::SPEC_MSG_HEADER_LENGTH];

    return TRUE;
}

// 0x43D590
// The client's request for the host's nightmare setting; when `wait` it also
// takes the reply and stores it in the options (the unlisted host reply).
BOOLEAN CBaldurMessage::DemandSettingsNightmareMode(BOOLEAN wait)
{
    CString sHostName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetHostPlayerName(sHostName);

    if (sHostName == "") {
        return FALSE;
    }

    g_pChitin->cNetwork.SendSpecificMessage(sHostName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_DEMAND_NIGHTMAREMODE,
        NULL,
        0);

    if (wait != TRUE) {
        return TRUE;
    }

    while (!g_pChitin->cNetwork.PeekSpecificMessage(sHostName,
               MSG_TYPE_MPSETTINGS,
               MSG_SUBTYPE_MPSETTINGS_NIGHTMAREMODE)
        && g_pChitin->cNetwork.GetSessionOpen() == TRUE) {
        HandleBlockingMessages();

        g_pChitin->m_bDisplayStale = TRUE;
        SleepEx(60, FALSE);
    }

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    DWORD dwSize;
    BYTE* pMessage = g_pChitin->cNetwork.FetchSpecificMessage(sHostName,
        MSG_TYPE_MPSETTINGS,
        MSG_SUBTYPE_MPSETTINGS_NIGHTMAREMODE,
        dwSize);

    // NOTE: The exe re-checks the session and compares the host's player
    // location with itself before storing the reply (0x43D754-0x43D791).
    if (g_pChitin->cNetwork.GetSessionOpen()
        && g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nNightmareMode = pMessage[CNetwork::SPEC_MSG_HEADER_LENGTH];
    }

    delete[] pMessage;

    return TRUE;
}

// 0x43D810
BOOL CBaldurMessage::OnDemandSettingsNightmareMode(INT nMsgFrom)
{
    CString sPlayerName;

    if (!g_pChitin->cNetwork.GetSessionOpen()
        || !g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);
    SendSettingsNightmareMode(sPlayerName);

    return TRUE;
}

// 0x43DC40
BOOLEAN CBaldurMessage::OnDemandCharacterUpdate(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)dwSize;

    CString sPlayerName;
    LONG nObject;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // The payload is the object's wire ids {PLAYER_ID; LONG} after the
    // 3-byte message header (0x85E670); the object is found through the
    // remote-object array.
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            *reinterpret_cast<DWORD*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
            *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(DWORD)),
            nObject)
        != TRUE) {
        return FALSE;
    }

    g_pChitin->cNetwork.GetPlayerName(nMsgFrom, sPlayerName);
    SendCharacterUpdate(sPlayerName, nObject);

    return TRUE;
}

// 0x43DD20
BOOLEAN CBaldurMessage::SendCharacterUpdate(const CString& sPlayerName, LONG nObject)
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(nObject,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    // The wire payload is {the sprite's PLAYER_ID; its remote LONG} followed
    // by the timed effect list marshalled at version 1 (the base-part form
    // the save game writes, 0x4C0A30).
    BYTE* pEffects = NULL;
    DWORD dwEffectsSize = pSprite->m_timedEffectList.Marshal(&pEffects, 1, FALSE);
    DWORD dwSize = sizeof(DWORD) + sizeof(LONG) + dwEffectsSize;
    BYTE* pMessage = CreateBuffer(dwSize);
    *reinterpret_cast<DWORD*>(pMessage) = pSprite->m_remotePlayerID;
    *reinterpret_cast<LONG*>(pMessage + sizeof(DWORD)) = pSprite->m_remoteObjectID;
    if (dwEffectsSize != 0) {
        memcpy(pMessage + sizeof(DWORD) + sizeof(LONG), pEffects, dwEffectsSize);
    }
    delete[] reinterpret_cast<CGameEffectBase*>(pEffects);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(nObject,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    g_pChitin->cNetwork.SendSpecificMessage(sPlayerName,
        CNetwork::SEND_GUARANTEED,
        MSG_TYPE_PLAYERCHAR,
        MSG_SUBTYPE_PLAYERCHAR_102,
        pMessage,
        dwSize);

    DestroyBuffer(pMessage);

    return TRUE;
}

// 0x43DE50
BOOLEAN CBaldurMessage::OnCharacterUpdate(INT nMsgFrom, BYTE* pData, DWORD dwSize)
{
    (void)nMsgFrom;

    CGameSprite* pSprite;
    LONG nObject;

    if (!g_pChitin->cNetwork.GetSessionOpen()) {
        return FALSE;
    }

    // The same {PLAYER_ID; LONG} pair as the send side; the effect list
    // follows it (0xB = the 3-byte header + the pair).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            *reinterpret_cast<DWORD*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
            *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(DWORD)),
            nObject)
        != TRUE) {
        return FALSE;
    }

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(nObject,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return FALSE;
    }

    pSprite->m_timedEffectList.Unmarshal(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(DWORD) + sizeof(LONG),
        dwSize - CNetwork::SPEC_MSG_HEADER_LENGTH - sizeof(DWORD) - sizeof(LONG),
        pSprite,
        1);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(nObject,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    return TRUE;
}

// 0x43DF40
BOOLEAN CBaldurMessage::OnMovieEndCredits(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize)
{
    CInfGame::byte_8E7528 = TRUE;
    g_pBaldurChitin->m_pEngineWorld->ReadyEndCredits(FALSE);
    return TRUE;
}

// 0x43DF60
BOOL CBaldurMessage::DisplayText(const CString& sName, const CString& sText, COLORREF rgbNameColor, COLORREF rgbTextColor, LONG lMarker, LONG caller, LONG target)
{
    if (g_pBaldurChitin->GetObjectGame()->m_bInLoadGame == TRUE) {
        return FALSE;
    }

    CMessageDisplayText* pMessage = new CMessageDisplayText(sName,
        sText,
        rgbNameColor,
        rgbTextColor,
        lMarker,
        caller,
        target);

    g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);

    return TRUE;
}

// 0x43E0E0
BOOL CBaldurMessage::DisplayTextRef(STRREF name, STRREF text, COLORREF rgbNameColor, COLORREF rgbTextColor, LONG lMarker, LONG caller, LONG target)
{
    if (g_pBaldurChitin->GetObjectGame()->m_bInLoadGame == TRUE) {
        return FALSE;
    }

    CMessageDisplayTextRef* pMessage = new CMessageDisplayTextRef(name,
        text,
        rgbNameColor,
        rgbTextColor,
        lMarker,
        caller,
        target);

    g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);

    return TRUE;
}

// 0x605AA0
CString CBaldurMessage::GetVersionControlShutdownServerString()
{
    return m_sVersionControlShutdownServerString;
}

// 0x605AD0
CString CBaldurMessage::GetVersionControlShutdownClientString()
{
    return m_sVersionControlShutdownClientString;
}

// 0x4F4F50
BOOLEAN CBaldurMessage::GetDialogRequestPending()
{
    return m_bDialogRequestPending;
}

// 0x4F4F60
BOOLEAN CBaldurMessage::GetDialogReplyReturned()
{
    return m_bDialogReplyReturned;
}

// 0x4F4F70
INT CBaldurMessage::GetDialogReplyUpdates()
{
    return m_nDialogReplyUpdates;
}

// 0x4F4F80
void CBaldurMessage::SetDialogReplyUpdates(INT nValue)
{
    m_nDialogReplyUpdates = nValue;
}

// -----------------------------------------------------------------------------

// 0x45DEA0
CMessage::CMessage(LONG caller, LONG target)
{
    m_sourceId = caller;
    m_targetId = target;
}

// NOTE: The marker's exe function (0x4051F0) is the compiler's scalar
// deleting destructor: it tests the delete flag, runs the (empty) destructor
// inline as a vtable store, conditionally calls operator_delete, and returns
// with `ret 4`. No body to port.
// 0x4051F0
CMessage::~CMessage()
{
}

// 0x405140
SHORT CMessage::GetCommType()
{
    // __FILE__: .\Include\CMessage.h
    // __LINE__: 965
    UTIL_ASSERT(FALSE);
    // The exe keeps the assert-fallback sentinel after the UtilAssert call
    // (0x405156 mov ax, word ptr [0x848212], data 0xFFFF) for the callers
    // that read the return when the assert path is stubbed out.
    return static_cast<SHORT>(-1);
}

// 0x405160
BYTE CMessage::GetMsgType()
{
    // __FILE__: .\Include\CMessage.h
    // __LINE__: 966
    UTIL_ASSERT(FALSE);
    // exe 0x405176 mov al, byte ptr [0x848214], data 0xFF.
    return static_cast<BYTE>(-1);
}

// 0x405180
BYTE CMessage::GetMsgSubType()
{
    // __FILE__: .\Include\CMessage.h
    // __LINE__: 967
    UTIL_ASSERT(FALSE);
    // exe 0x405196 mov al, byte ptr [0x848214], data 0xFF.
    return static_cast<BYTE>(-1);
}

// 0x4051A0
void CMessage::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    *pData = NULL;
    *dwSize = 0;
}

// 0x4051C0
BOOL CMessage::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    return FALSE;
}

// 0x4051D0
void CMessage::Run()
{
    // __FILE__: .\Include\CMessage.h
    // __LINE__: 972
    UTIL_ASSERT(FALSE);
}

// -----------------------------------------------------------------------------

// 0x4F7470
CMessageHandler::CMessageHandler()
{
    m_bLastArbitrationLockStatus = FALSE;
}

// 0x4F7490
CMessageHandler::~CMessageHandler()
{
    POSITION pos = m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* message = m_messageList.GetNext(pos);
        if (message != NULL) {
            delete message;
        }
    }
    m_messageList.RemoveAll();
}

// 0x4EE020
void CMessageHandler::AsynchronousUpdate()
{
    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || !g_pBaldurChitin->GetObjectGame()->field_4BD4) {
        while (m_messageList.GetCount() != 0) {
            CMessage* message = m_messageList.RemoveHead();
            message->Run();
            delete message;
        }
    }

    // NOTE: The original then fetches every message other players sent while
    // `cNetwork.m_bConnectionEstablished` and dispatches it by type and
    // subtype. Omitted: single player only (docs/adr/0002-single-player-only.md).

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        g_pBaldurChitin->GetBaldurMessage()->PurgeDroppedPlayers();
        g_pBaldurChitin->GetBaldurMessage()->ObjectControl();
    }

    if (g_pBaldurChitin->GetBaldurMessage()->GetDialogRequestPending() == TRUE) {
        if (g_pBaldurChitin->GetBaldurMessage()->GetDialogReplyReturned() == TRUE) {
            g_pBaldurChitin->GetBaldurMessage()->SetDialogReplyUpdates(g_pBaldurChitin->GetBaldurMessage()->GetDialogReplyUpdates() - 1);
            if (g_pBaldurChitin->GetBaldurMessage()->GetDialogReplyUpdates() < 0) {
                g_pBaldurChitin->GetBaldurMessage()->CancelDialogRequestToServer();
            }
        }
    }
}

// 0x4F7110
void CMessageHandler::PostAsynchronousUpdate()
{
    if (g_pChitin->field_1932 == TRUE) {
        return;
    }

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        g_pChitin->cGameSpy.sub_4D2210();
    }

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        STRREF strError;
        if (g_pBaldurChitin->GetObjectGame()->m_bAnotherPlayerJoinedGame == TRUE
            && (g_pBaldurChitin->GetObjectGame()->CanSaveGame(strError, FALSE, FALSE) == TRUE
                || g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bArbitrationLockStatus == TRUE)) {
            if (g_pBaldurChitin->GetActiveEngine() != g_pBaldurChitin->m_pEngineLoad
                && g_pBaldurChitin->GetActiveEngine() != g_pBaldurChitin->m_pEngineCreateChar
                && g_pBaldurChitin->GetActiveEngine() != g_pBaldurChitin->m_pEngineSinglePlayer
                && g_pBaldurChitin->GetActiveEngine() != g_pBaldurChitin->m_pEngineConnection) {
                g_pBaldurChitin->GetObjectGame()->MultiplayerSetCharacterCreationLocation();

                g_pBaldurChitin->GetObjectGame()->m_tempCursor = 4;

                g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetArbitrationLockStatus(1, 0);
            }

            if (g_pBaldurChitin->GetObjectGame()->m_bAnotherPlayerJoinedGame == TRUE) {
                g_pBaldurChitin->GetBaldurMessage()->SendFullSettingsToClients(CString(""));
                g_pBaldurChitin->GetBaldurMessage()->UpdateDemandCharacters(1, 0, 0);
            } else {
                if (!m_bLastArbitrationLockStatus
                    && g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bArbitrationLockStatus != TRUE) {
                    g_pBaldurChitin->GetBaldurMessage()->UpdateDemandCharacters(1, 0, 0);
                }
            }

            g_pBaldurChitin->GetObjectGame()->m_bAnotherPlayerJoinedGame = FALSE;
        }
    }

    m_bLastArbitrationLockStatus = g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bArbitrationLockStatus;

    if (g_pBaldurChitin->GetBaldurMessage()->m_bMultiplayerSessionShutdown == TRUE) {
        g_pBaldurChitin->GetBaldurMessage()->m_bMultiplayerSessionShutdown = FALSE;
        g_pChitin->cNetwork.CloseSession(TRUE);
    }

    if (g_pBaldurChitin->GetBaldurMessage()->m_bPlayerShutdown == TRUE) {
        if (g_pBaldurChitin->GetObjectGame()->m_bGameLoaded) {
            g_pBaldurChitin->GetActiveEngine()->SelectEngine(g_pBaldurChitin->m_pEngineConnection);

            if (g_pChitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL) {
                g_pBaldurChitin->m_pEngineConnection->ShowSessionTerminatedMessage();
            }

            if (g_pChitin->cNetwork.GetSessionOpen() == TRUE
                && g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
                g_pBaldurChitin->GetObjectGame()->SaveGame(0, 0, 1);
            }

            g_pBaldurChitin->GetObjectGame()->DestroyGame(TRUE, FALSE);
        }

        if (g_pChitin->cNetwork.GetSessionOpen() == TRUE) {
            g_pChitin->cNetwork.CloseSession(TRUE);
        }

        g_pBaldurChitin->GetBaldurMessage()->m_bPlayerShutdown = FALSE;
    }
}

// 0x4F73F0
BOOL CMessageHandler::ImportantMessage(BYTE* pData, DWORD dwSize)
{
    if (pData[CNetwork::SPEC_MSG_FLAG] == CNetwork::SPEC_MSG_FLAG_ENABLED
        && pData[CNetwork::SPEC_MSG_TYPE] == 67) {
        switch (pData[CNetwork::SPEC_MSG_SUBTYPE]) {
        case 0: // exe 0x4F73F0: test al,al at 0x4F741A / je accept at 0x4F741C
        case 1:
        case 5:
        case 8:
        case 12:
        case 18:
        case 27:
        case 28:
        case 39:
        case 40:
        case 44:
        case 45:
        case 52:
        case 57:
        case 58:
            return TRUE;
        }
    }

    return FALSE;
}

// 0x4F7500
SHORT CMessageHandler::AddMessage(CMessage* message, BOOL bForcePassThrough)
{
    return AddMessage(message, bForcePassThrough, message->GetCommType());
}

// 0x4F7530
SHORT CMessageHandler::AddMessage(CMessage* message, BOOL bForcePassThrough, SHORT nCommType)
{
    switch (nCommType) {
    case CMessage::SEND:
        return Send(message);
    case CMessage::BROADCAST:
        if (bForcePassThrough) {
            m_messageList.AddTail(message);
            return 1;
        }

        return Broadcast(message, TRUE, FALSE);
    case CMessage::BROADCAST_OTHERS:
        if (bForcePassThrough) {
            m_messageList.AddTail(message);
            return 1;
        }

        return Broadcast(message, FALSE, FALSE);
    case CMessage::BROADCAST_FORCED:
        if (bForcePassThrough) {
            m_messageList.AddTail(message);
            return 1;
        }

        return Broadcast(message, TRUE, TRUE);
    case CMessage::BROADCAST_FORCED_OTHERS:
        if (bForcePassThrough) {
            m_messageList.AddTail(message);
            return 1;
        }

        return Broadcast(message, FALSE, TRUE);
    default:
        return -1;
    }
}

// 0x4F7620
SHORT CMessageHandler::Broadcast(CMessage* message, BOOLEAN bSendMessageToSelf, BOOLEAN bIgnoreObjectControl)
{
    CGameObject* pObject;
    LONG nTargetId = message->m_targetId;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nTargetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        pObject = NULL;
    }

    if (bIgnoreObjectControl == TRUE
        || (pObject != NULL
            && (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
                || g_pChitin->cNetwork.m_idLocalPlayer == pObject->m_remotePlayerID))) {
        // NOTE: Under a network service provider with a connection
        // established, the original marshals the message here and sends it to
        // every other player. Omitted: single player only
        // (docs/adr/0002-single-player-only.md).

        if (bSendMessageToSelf == TRUE) {
            m_messageList.AddTail(message);
        } else {
            delete message;
        }
    } else {
        if (bSendMessageToSelf == TRUE) {
            m_messageList.AddTail(message);
        } else {
            delete message;
        }
    }

    if (rc == CGameObjectArray::SUCCESS) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nTargetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    return 0;
}

// 0x4F7830
SHORT CMessageHandler::Send(CMessage* message)
{
    CGameObject* pObject;
    LONG nTargetId = message->m_targetId;

    if (nTargetId != CGameObjectArray::INVALID_INDEX) {
        BYTE rc;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nTargetId,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            BOOL bDelete = FALSE;

            if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
                || g_pChitin->cNetwork.m_idLocalPlayer == pObject->m_remotePlayerID) {
                m_messageList.AddTail(message);
            } else {
                // NOTE: The original marshals the message and sends it to the
                // player who controls the object, falling back to the host.
                // Omitted: single player only
                // (docs/adr/0002-single-player-only.md); the message is
                // dropped as the original drops it once sent.
                bDelete = TRUE;
            }

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nTargetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);

            if (bDelete) {
                delete message;
            }

            return 0;
        }
    }

    delete message;

    return -1;
}

// -----------------------------------------------------------------------------

// 0x4F4F90
CMessageAddAction::CMessageAddAction(const CAIAction& action, LONG caller, LONG target)
    : CMessage(caller, target)
{
    // NOTE: Uninline.
    m_action = action;
}

// 0x405240
CMessageAddAction::~CMessageAddAction()
{
}

// 0x40A0D0
SHORT CMessageAddAction::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageAddAction::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x405210
BYTE CMessageAddAction::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ADD_ACTION;
}

// 0x4F7AE0
void CMessageAddAction::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // The original normalizes the three object types through a copy, so the
    // wire carries the values CAIObjectType::Set produces (subrace 0xFF
    // becomes 0, an unset class mask is filled from the class).
    CAIObjectType objectType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 4384
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(SHORT);

    *dwSize += static_cast<DWORD>(m_action.m_actorID.GetName().GetLength()) + sizeof(SHORT);
    *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
    *dwSize += static_cast<DWORD>(m_action.m_acteeID.GetName().GetLength()) + sizeof(SHORT);
    *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
    *dwSize += static_cast<DWORD>(m_action.m_acteeID2.GetName().GetLength()) + sizeof(SHORT);
    *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
    *dwSize += 3 * sizeof(LONG);
    *dwSize += static_cast<DWORD>(m_action.GetString1().GetLength()) + sizeof(SHORT);
    *dwSize += static_cast<DWORD>(m_action.GetString2().GetLength()) + sizeof(SHORT);
    *dwSize += sizeof(CPoint);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 4444
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_action.m_actionID;
    cnt += sizeof(SHORT);

    for (int index = 0; index < 3; index++) {
        const CAIObjectType* pType;
        switch (index) {
        case 0:
            pType = &m_action.m_actorID;
            break;
        case 1:
            pType = &m_action.m_acteeID;
            break;
        default:
            pType = &m_action.m_acteeID2;
            break;
        }

        objectType.Set(*pType);

        CString sName;
        sName = objectType.GetName();

        SHORT nameLength = static_cast<SHORT>(sName.GetLength());
        *reinterpret_cast<SHORT*>(*pData + cnt) = nameLength;
        cnt += sizeof(SHORT);

        memcpy(*pData + cnt, sName.GetBuffer(nameLength), nameLength);
        cnt += nameLength;

        (*pData)[cnt++] = objectType.m_nEnemyAlly;
        (*pData)[cnt++] = objectType.m_nGeneral;
        (*pData)[cnt++] = objectType.m_nRace;
        (*pData)[cnt++] = objectType.m_nSubRace;
        (*pData)[cnt++] = objectType.m_nClass;
        (*pData)[cnt++] = objectType.m_nSpecific;
        (*pData)[cnt++] = objectType.m_nGender;
        (*pData)[cnt++] = objectType.m_nAlignment;
        (*pData)[cnt++] = objectType.m_nAvClass;

        *reinterpret_cast<DWORD*>(*pData + cnt) = objectType.m_nClassMask;
        cnt += sizeof(DWORD);

        CGameObject* pInstance;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(objectType.m_nInstance,
                CGameObjectArray::THREAD_ASYNCH,
                &pInstance,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pInstance->m_remotePlayerID;
            cnt += sizeof(PLAYER_ID);

            *reinterpret_cast<LONG*>(*pData + cnt) = pInstance->m_remoteObjectID;
            cnt += sizeof(LONG);

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(objectType.m_nInstance,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        } else {
            *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
            cnt += sizeof(PLAYER_ID);

            *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
            cnt += sizeof(LONG);
        }

        for (int nSpecialCase = 0; nSpecialCase < 5; nSpecialCase++) {
            (*pData)[cnt++] = objectType.m_SpecialCase[nSpecialCase];
        }
    }

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_specificID;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_specificID2;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_specificID3;
    cnt += sizeof(LONG);

    CString sString1;
    sString1 = m_action.GetString1();

    SHORT stringLength = static_cast<SHORT>(sString1.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = stringLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, sString1.GetBuffer(stringLength), stringLength);
    cnt += stringLength;

    CString sString2;
    sString2 = m_action.GetString2();

    stringLength = static_cast<SHORT>(sString2.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = stringLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, sString2.GetBuffer(stringLength), stringLength);
    cnt += stringLength;

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_dest.x;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_dest.y;
    cnt += sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 4595
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4F80B0
BOOL CMessageAddAction::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    CAIObjectType objectType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 4635
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_action.m_actionID = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    for (int index = 0; index < 3; index++) {
        SHORT nameLength = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);

        CString sName(reinterpret_cast<const char*>(pData + cnt), nameLength);
        cnt += nameLength;

        objectType.m_sName = sName;

        objectType.m_nEnemyAlly = pData[cnt++];
        objectType.m_nGeneral = pData[cnt++];
        objectType.m_nRace = pData[cnt++];
        objectType.m_nSubRace = pData[cnt++];
        objectType.m_nClass = pData[cnt++];
        objectType.m_nSpecific = pData[cnt++];
        objectType.m_nGender = pData[cnt++];
        objectType.m_nAlignment = pData[cnt++];
        objectType.m_nAvClass = pData[cnt++];

        objectType.m_nClassMask = *reinterpret_cast<DWORD*>(pData + cnt);
        cnt += sizeof(DWORD);

        PLAYER_ID instancePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
        cnt += sizeof(PLAYER_ID);

        LONG instanceObjectID = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        LONG instance;
        if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(instancePlayerID, instanceObjectID, instance) == TRUE) {
            objectType.m_nInstance = instance;
        } else if (instancePlayerID == 0 && instanceObjectID == CGameObjectArray::INVALID_INDEX) {
            objectType.m_nInstance = CGameObjectArray::INVALID_INDEX;
        } else {
            return FALSE;
        }

        objectType.SetSpecialCase(pData + cnt);
        cnt += 5 * sizeof(BYTE);

        switch (index) {
        case 0:
            m_action.m_actorID.Set(objectType);
            break;
        case 1:
            m_action.m_acteeID.Set(objectType);
            break;
        default:
            m_action.m_acteeID2.Set(objectType);
            break;
        }
    }

    m_action.m_specificID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_action.m_specificID2 = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_action.m_specificID3 = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    SHORT stringLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);
    m_action.SetString1(CString(reinterpret_cast<const char*>(pData + cnt), stringLength));
    cnt += stringLength;

    stringLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);
    m_action.SetString2(CString(reinterpret_cast<const char*>(pData + cnt), stringLength));
    cnt += stringLength;

    m_action.m_dest.x = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_action.m_dest.y = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 4799
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4F83C0
void CMessageAddAction::Run()
{
    CGameAIBase* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pSprite->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pSprite->AddAction(m_action);
            pSprite->m_interrupt = TRUE;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F51D0
CMessageAnimationChange::CMessageAnimationChange(WORD animationId, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_animationId = animationId;
}

// 0x4641A0
CMessageAnimationChange::~CMessageAnimationChange()
{
}

// 0x40A0D0
SHORT CMessageAnimationChange::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageAnimationChange::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4B4FF0
BYTE CMessageAnimationChange::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ANIMATION_CHANGE;
}

// 0x4F93B0
void CMessageAnimationChange::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 5756
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pSprite->m_remotePlayerID;
        LONG remoteObjectID = pSprite->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 5777
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_animationId;
        cnt += sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 5799
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4F94E0
BOOL CMessageAnimationChange::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 5827
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_animationId = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 5853
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4F9590
void CMessageAnimationChange::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->UnequipAll(TRUE);
            if (pSprite->GetArea() != NULL) {
                if (pSprite->m_animation.GetListType() != CGameObject::LIST_FLIGHT) {
                    pSprite->GetArea()->m_search.RemoveObject(CPoint(pSprite->GetPos().x / CPathSearch::GRID_SQUARE_SIZEX,
                                                                  pSprite->GetPos().y / CPathSearch::GRID_SQUARE_SIZEY),
                        pSprite->GetAIType().m_nEnemyAlly,
                        pSprite->GetAnimation()->GetPersonalSpace(),
                        pSprite->field_54A8,
                        pSprite->field_7430);
                }
            }
            // The sprite's animation type object is replaced wholesale: the
            // old one is deleted and the factory's fresh allocation is kept
            // (exe 0x4F9729 je guard, 0x4F972D/0x4F972F push 1 + vtable slot 0
            // deleting dtor, 0x4F9734 call SetAnimationType 0x6A1800,
            // 0x4F9739 mov [esi],eax store through &m_animation).
            if (pSprite->m_animation.m_animation != NULL) {
                delete pSprite->m_animation.m_animation;
            }
            pSprite->m_animation.m_animation = CGameAnimationType::SetAnimationType(
                m_animationId,
                pSprite->GetBaseStats()->m_colors,
                pSprite->GetDirection());
            if (pSprite->GetArea() != NULL) {
                if (pSprite->m_animation.GetListType() != CGameObject::LIST_FLIGHT) {
                    pSprite->GetArea()->m_search.AddObject(CPoint(pSprite->GetPos().x / CPathSearch::GRID_SQUARE_SIZEX,
                                                               pSprite->GetPos().y / CPathSearch::GRID_SQUARE_SIZEY),
                        pSprite->GetAIType().m_nEnemyAlly,
                        pSprite->GetAnimation()->GetPersonalSpace(),
                        pSprite->field_54A8,
                        pSprite->field_7430);
                }
            }
            pSprite->EquipAll(TRUE);
            pSprite->JumpToPoint(pSprite->GetPos(), TRUE);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4533D0
CMessageAddEffect::CMessageAddEffect(CGameEffect* effect, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_effect = effect;
}

// 0x453410
CMessageAddEffect::~CMessageAddEffect()
{
    if (m_effect != NULL) {
        delete m_effect;
        m_effect = NULL;
    }
}

// 0x40A0D0
SHORT CMessageAddEffect::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageAddEffect::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4533C0
BYTE CMessageAddEffect::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ADD_EFFECT;
}

// 0x4F8CA0
void CMessageAddEffect::Run()
{
    CGameAIBase* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pSprite->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pSprite->AddEffect(m_effect, CGameAIBase::EFFECT_LIST_TIMED, FALSE, TRUE);
            m_effect = NULL;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x4F8470
void CMessageAddEffect::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 4910
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CResRef res;
    CString effectRes, sourceRes;

    CGameObject* object;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &object,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID targetPlayer = object->m_remotePlayerID;
    LONG targetObject = object->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    res = m_effect->m_res;
    res.CopyToString(effectRes);
    res = m_effect->m_sourceRes;
    res.CopyToString(sourceRes);

    *dwSize = 89;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 4961
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    auto write = [&](const void* value, DWORD size) {
        memcpy(*pData + cnt, value, size);
        cnt += size;
    };

    write(&targetPlayer, sizeof(targetPlayer));
    write(&targetObject, sizeof(targetObject));

    WORD opcode = static_cast<WORD>(m_effect->m_effectID);
    BYTE targetType = static_cast<BYTE>(m_effect->m_targetType);
    BYTE level = static_cast<BYTE>(m_effect->m_spellLevel);
    WORD durationType = static_cast<WORD>(m_effect->m_durationType);
    BYTE upper = static_cast<BYTE>(m_effect->m_probabilityUpper);
    BYTE lower = static_cast<BYTE>(m_effect->m_probabilityLower);

    write(&opcode, sizeof(opcode));
    write(&targetType, sizeof(targetType));
    write(&level, sizeof(level));
    write(&m_effect->m_effectAmount, sizeof(LONG));
    write(&m_effect->m_dwFlags, sizeof(DWORD));
    write(&durationType, sizeof(durationType));
    write(&m_effect->m_duration, sizeof(DWORD));
    write(&upper, sizeof(upper));
    write(&lower, sizeof(lower));

    memset(*pData + cnt, 0, RESREF_SIZE);
    memcpy(*pData + cnt, effectRes.GetBuffer(effectRes.GetLength()), effectRes.GetLength());
    cnt += RESREF_SIZE;

    memset(*pData + cnt, 0, RESREF_SIZE);
    memcpy(*pData + cnt, sourceRes.GetBuffer(sourceRes.GetLength()), sourceRes.GetLength());
    cnt += RESREF_SIZE;

    if (m_effect->UsesDice()) {
        write(&m_effect->m_numDice, sizeof(DWORD));
        write(&m_effect->m_diceSize, sizeof(DWORD));
    } else {
        write(&m_effect->m_maxLevel, sizeof(DWORD));
        write(&m_effect->m_minLevel, sizeof(DWORD));
    }

    write(&m_effect->m_savingThrow, sizeof(DWORD));
    write(&m_effect->m_saveMod, sizeof(LONG));
    write(&m_effect->m_special, sizeof(DWORD));
    write(&m_effect->m_source, sizeof(CPoint));

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_effect->m_sourceID,
            CGameObjectArray::THREAD_ASYNCH,
            &object,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    PLAYER_ID sourcePlayer = 0;
    LONG sourceObject = CGameObjectArray::INVALID_INDEX;
    if (rc == CGameObjectArray::SUCCESS) {
        sourcePlayer = object->m_remotePlayerID;
        sourceObject = object->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_effect->m_sourceID,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    write(&sourcePlayer, sizeof(sourcePlayer));
    write(&sourceObject, sizeof(sourceObject));

    write(&m_effect->m_target, sizeof(CPoint));

    BYTE field188 = static_cast<BYTE>(m_effect->field_188);
    write(&field188, sizeof(field188));

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 5139
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4F8880
BOOL CMessageAddEffect::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 5180
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    auto read = [&](void* value, DWORD size) {
        memcpy(value, pData + cnt, size);
        cnt += size;
    };

    PLAYER_ID player;
    LONG remote, local;
    read(&player, sizeof(player));
    read(&remote, sizeof(remote));

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remote, local) != TRUE) {
        return FALSE;
    }

    m_targetId = local;

    ITEM_EFFECT effect;
    read(&effect.effectID, sizeof(WORD));
    read(&effect.targetType, sizeof(BYTE));
    read(&effect.spellLevel, sizeof(BYTE));
    read(&effect.effectAmount, sizeof(LONG));
    read(&effect.dwFlags, sizeof(DWORD));
    read(&effect.durationType, sizeof(WORD));
    read(&effect.duration, sizeof(DWORD));
    read(&effect.probabilityUpper, sizeof(BYTE));
    read(&effect.probabilityLower, sizeof(BYTE));
    read(effect.res, RESREF_SIZE);

    RESREF sourceRes;
    read(sourceRes, RESREF_SIZE);

    read(&effect.numDice, sizeof(DWORD));
    read(&effect.diceSize, sizeof(DWORD));
    read(&effect.savingThrow, sizeof(DWORD));
    read(&effect.saveMod, sizeof(LONG));
    read(&effect.special, sizeof(DWORD));

    CPoint source, target;
    read(&source, sizeof(CPoint));
    read(&player, sizeof(player));
    read(&remote, sizeof(remote));

    if (player == 0 && remote == CGameObjectArray::INVALID_INDEX) {
        local = CGameObjectArray::INVALID_INDEX;
    } else if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remote, local) != TRUE) {
        return FALSE;
    }

    read(&target, sizeof(CPoint));

    BYTE field188;
    read(&field188, sizeof(field188));

    m_effect = CGameEffect::DecodeEffect(&effect, source, local, target);
    if (effect.effectID == CGAMEEFFECT_DAMAGE) {
        m_effect->m_special = effect.special;
    }

    CResRef res(sourceRes);
    CSpell spell;
    spell.SetResRef(res, TRUE, TRUE);

    CGameObject* object;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_effect->m_sourceID,
            CGameObjectArray::THREAD_ASYNCH,
            &object,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((object->GetObjectType() & CGameObject::TYPE_AIBASE) != 0
            && object->GetObjectType() == CGameObject::TYPE_SPRITE) {
            auto* sprite = static_cast<CGameSprite*>(object);
            m_effect->m_casterLevel = static_cast<LONG>(sprite->GetCasterLevel(&spell, 0, 0));
            m_effect->m_spellPenetrationBonus = static_cast<DWORD>(sprite->GetFeatValue(0x40)) << 1;
        } else {
            m_effect->m_casterLevel = 1;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_effect->m_sourceID,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        m_effect->m_casterLevel = 1;
    }

    m_effect->m_sourceRes = sourceRes;
    m_effect->field_188 = field188;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 5378
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// -----------------------------------------------------------------------------

// 0x4F5200
CMessageChangeDirection::CMessageChangeDirection(SHORT face, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_face = face;
}

// 0x453510
SHORT CMessageChangeDirection::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageChangeDirection::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5230
BYTE CMessageChangeDirection::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CHANGE_DIRECTION;
}

// 0x4F9890
void CMessageChangeDirection::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 5951
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pSprite->m_remotePlayerID;
        LONG remoteObjectID = pSprite->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 5972
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_face;
        cnt += sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 5994
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4F99C0
BOOL CMessageChangeDirection::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6022
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_face = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6048
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4F9A70
void CMessageChangeDirection::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->SetDirection(m_face);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5240
CMessageClearActions::CMessageClearActions(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x40A0D0
SHORT CMessageClearActions::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageClearActions::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4637A0
BYTE CMessageClearActions::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CLEAR_ACTIONS;
}

// 0x4F9B10
void CMessageClearActions::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6119
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pSprite->m_remotePlayerID;
        LONG remoteObjectID = pSprite->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6139
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6159
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4F9C30
BOOL CMessageClearActions::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6187
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6209
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4F9CD0
void CMessageClearActions::Run()
{
    CGameAIBase* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pSprite->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pSprite->ClearActions(FALSE);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5260
CMessageClearDialogActions::CMessageClearDialogActions(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x40A0D0
SHORT CMessageClearDialogActions::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageClearDialogActions::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5280
BYTE CMessageClearDialogActions::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CLEAR_DIALOG_ACTIONS;
}

// 0x4F9D70
void CMessageClearDialogActions::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6281
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pSprite->m_remotePlayerID;
        LONG remoteObjectID = pSprite->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6301
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6321
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4F9E90
BOOL CMessageClearDialogActions::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6349
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6371
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4F9F30
void CMessageClearDialogActions::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->ClearDialogActions();
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5290
CMessageClearGroupSlot::CMessageClearGroupSlot(SHORT slotNum, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_slotNum = slotNum;
}

// 0x453510
SHORT CMessageClearGroupSlot::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageClearGroupSlot::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F52C0
BYTE CMessageClearGroupSlot::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CLEAR_GROUP_SLOT;
}

// 0x4F9FD0
void CMessageClearGroupSlot::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6444
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6449
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_slotNum;
    cnt += sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6466
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FA060
BOOL CMessageClearGroupSlot::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6490
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_slotNum = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6498
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FA0C0
void CMessageClearGroupSlot::Run()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->GetGameSave()->m_groupInventory[m_slotNum] != NULL) {
        delete pGame->GetGameSave()->m_groupInventory[m_slotNum];
        pGame->GetGameSave()->m_groupInventory[m_slotNum] = NULL;
    }
}

// -----------------------------------------------------------------------------

// 0x4F52D0
CMessageClearTriggers::CMessageClearTriggers(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x40A0D0
SHORT CMessageClearTriggers::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageClearTriggers::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F52F0
BYTE CMessageClearTriggers::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CLEAR_TRIGGERS;
}

// 0x4FA110
void CMessageClearTriggers::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6559
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pSprite->m_remotePlayerID;
        LONG remoteObjectID = pSprite->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6579
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6599
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4FA230
BOOL CMessageClearTriggers::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6627
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6649
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FA2D0
void CMessageClearTriggers::Run()
{
    CGameAIBase* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pSprite->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pSprite->ClearTriggers();
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5300
CMessageColorChange::CMessageColorChange(BYTE* colors, LONG caller, LONG target)
    : CMessage(caller, target)
{
    // Vanilla skips the copy for a NULL colors pointer (`test esi,esi`
    // 0x4F530F, `je` 0x4F531D); found by emu case c4f5300 set2 (ours
    // faulted on the unmapped read).
    if (colors != NULL) {
        for (int index = 0; index < 7; index++) {
            m_colors[index] = colors[index];
        }
    }
}

// 0x4088A0
SHORT CMessageColorChange::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageColorChange::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5340
BYTE CMessageColorChange::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_COLOR_CHANGE;
}

// 0x4FA370
void CMessageColorChange::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6721
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pSprite->m_remotePlayerID;
        LONG remoteObjectID = pSprite->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + 7;

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6743
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        memcpy(*pData + cnt, m_colors, 7);
        cnt += 7;

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6766
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4FA4B0
BOOL CMessageColorChange::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6794
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    memcpy(m_colors, pData + cnt, 7);
    cnt += 7;

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6819
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FA570
void CMessageColorChange::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            for (int index = 0; index < 7; index++) {
                pSprite->GetBaseStats()->m_colors[index] = m_colors[index];

                // NOTE: Uninline.
                pSprite->GetAnimation()->SetColorRange(index, m_colors[index]);
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5350
CMessageColorReset::CMessageColorReset(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x4088A0
SHORT CMessageColorReset::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageColorReset::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5370
BYTE CMessageColorReset::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_COLOR_RESET;
}

// 0x4FA680
void CMessageColorReset::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6896
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pSprite->m_remotePlayerID;
        LONG remoteObjectID = pSprite->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6916
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 6936
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4FA7A0
BOOL CMessageColorReset::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6964
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 6986
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FA840
void CMessageColorReset::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            BYTE* colors = pSprite->GetBaseStats()->m_colors;
            for (int index = 0; index < 7; index++) {
                // NOTE: Uninline.
                pSprite->GetAnimation()->SetColorRange(index, colors[index]);
            }

            // DEVIATION: the exe runs an eighth slot (0x4FA8F8 `cmp esi,8`) with
            // the byte after m_colors. CVidPalette::SetRange would store it
            // past the end of m_rangeColors[7]; the palette entries it fills
            // are recomputed afterwards.
            // NOTE: Uninline.
            pSprite->GetAnimation()->ClearColorEffectsAll();
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5130
// NOTE: Inlined in CGameSprite::GiveItem (0x757680-0x7576DF): the item's
// resource, its three use counts, its wear and its flags.
CMessageAddItem::CMessageAddItem(const CItem& item, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_item.SetResRef(item.cResRef, TRUE);
    m_item.m_useCount1 = item.m_useCount1;
    m_item.m_useCount2 = item.m_useCount2;
    m_item.m_useCount3 = item.m_useCount3;
    m_item.m_wear = item.m_wear;
    m_item.m_flags = item.m_flags;
}

// 0x464180
CMessageAddItem::~CMessageAddItem()
{
}

// 0x40A0D0
SHORT CMessageAddItem::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageAddItem::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x464170
BYTE CMessageAddItem::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ADD_ITEM;
}

// 0x4F8D60
void CMessageAddItem::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    CResRef res;
    CString name;
    UTIL_ASSERT(pData != NULL && dwSize != NULL);
    CGameObjectArray* array = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    CGameObject* object;
    BYTE rc;
    do {
        rc = array->GetShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, &object, INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }
    PLAYER_ID player = object->m_remotePlayerID;
    LONG id = object->m_remoteObjectID;
    array->ReleaseShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    res = m_item.cResRef;
    res.CopyToString(name);
    BYTE length = static_cast<BYTE>(name.GetLength());
    *dwSize = 21 + length;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);
    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &id, sizeof(id));
    cnt += sizeof(id);
    (*pData)[cnt++] = length;
    memcpy(*pData + cnt, name.GetBuffer(name.GetLength()), name.GetLength());
    cnt += name.GetLength();
    for (INT ability = 0; ability < 3; ability++) {
        WORD uses = m_item.GetUsageCount(ability);
        memcpy(*pData + cnt, &uses, sizeof(uses));
        cnt += sizeof(uses);
    }
    memcpy(*pData + cnt, &m_item.m_wear, sizeof(m_item.m_wear));
    cnt += sizeof(m_item.m_wear);
    memcpy(*pData + cnt, &m_item.m_flags, sizeof(m_item.m_flags));
    cnt += sizeof(m_item.m_flags);
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4F8FA0
BOOL CMessageAddItem::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);
    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG id, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&id, pData + cnt, sizeof(id));
    cnt += sizeof(id);
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, id, local) != TRUE)
        return FALSE;
    m_targetId = local;
    BYTE length = pData[cnt++];
    char name[9] = { 0 };
    memcpy(name, pData + cnt, length);
    cnt += length;
    WORD uses[3], wear;
    DWORD flags;
    memcpy(uses, pData + cnt, sizeof(uses));
    cnt += sizeof(uses);
    memcpy(&wear, pData + cnt, sizeof(wear));
    cnt += sizeof(wear);
    memcpy(&flags, pData + cnt, sizeof(flags));
    cnt += sizeof(flags);
    {
        CItem item(CResRef(reinterpret_cast<BYTE*>(name)), uses[0], uses[1], uses[2], wear, flags);
        m_item.SetResRef(item.cResRef, TRUE);
        m_item.m_useCount1 = item.m_useCount1;
        m_item.m_useCount2 = item.m_useCount2;
        m_item.m_useCount3 = item.m_useCount3;
        m_item.m_wear = item.m_wear;
        m_item.m_flags = item.m_flags;
    }
    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x4F9150
void CMessageAddItem::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
        // The first empty one of the 24 inventory slots (the WORD at
        // 0x855128), from slot 18.
        BOOL bPlaced = FALSE;
        for (SHORT nSlot = 0; nSlot < 24; nSlot++) {
            if (bPlaced) {
                break;
            }

            if (pSprite->m_equipment.m_items[18 + nSlot] == NULL) {
                pSprite->m_equipment.m_items[18 + nSlot] = new CItem(m_item);
                pSprite->Equip(18 + nSlot);
                bPlaced = TRUE;
            }
        }

        if (bPlaced) {
            CMessageSpriteEquipment* pMessage = new CMessageSpriteEquipment(pSprite,
                pSprite->GetId(),
                pSprite->GetId());
            g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE, pMessage->GetCommType());
        } else {
            CItem* pItem = new CItem(m_item);

            // NOTE: The WORD at 0x85C106 (48).
            pSprite->FeedBack(48, 0, 0, 0, -1, 0, 0);
            pSprite->PutItemGround(pItem);

            if (g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(pSprite->GetId()) != -1) {
                // NOTE: The WORD at 0x8518CC (8).
                g_pBaldurChitin->GetObjectGame()->FeedBack(8, 0, TRUE);
            }
        }

        g_pBaldurChitin->GetActiveEngine()->UpdatePersonalItemStatus(m_targetId);
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// -----------------------------------------------------------------------------

// NOTE: Inlined
CMessageContainerAddItem::CMessageContainerAddItem(const CItem& item, SHORT slotNum, BOOLEAN bCompressContainer, LONG caller, LONG target)
    : CMessage(caller, target)
{
    //
    m_item = item;
    m_slotNum = slotNum;
    // The parameter, as the inlined copy at 0x48082F-0x480844 stores it
    // (CGameContainer::PlaceItemInBlankSlot).
    m_bCompressContainer = bCompressContainer;
}

// 0x47DFC0
CMessageContainerAddItem::~CMessageContainerAddItem()
{
}

// 0x40A0D0
SHORT CMessageContainerAddItem::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageContainerAddItem::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x47DF90
BYTE CMessageContainerAddItem::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CONTAINER_ADD_ITEM;
}

// 0x4FAE00
void CMessageContainerAddItem::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    CResRef res;
    CString name;
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID player = pObject->m_remotePlayerID;
    LONG remoteId = pObject->m_remoteObjectID;
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    res = m_item.cResRef;
    res.CopyToString(name);
    BYTE length = static_cast<BYTE>(name.GetLength());
    *dwSize = 0x18 + length;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    memcpy(*pData + cnt, &m_slotNum, sizeof(m_slotNum));
    cnt += sizeof(m_slotNum);
    (*pData)[cnt++] = m_bCompressContainer;
    (*pData)[cnt++] = length;
    memcpy(*pData + cnt, name.GetBuffer(name.GetLength()), length);
    cnt += length;

    for (INT ability = 0; ability < 3; ability++) {
        WORD uses = m_item.GetUsageCount(ability);
        memcpy(*pData + cnt, &uses, sizeof(uses));
        cnt += sizeof(uses);
    }

    memcpy(*pData + cnt, &m_item.m_wear, sizeof(m_item.m_wear));
    cnt += sizeof(m_item.m_wear);
    memcpy(*pData + cnt, &m_item.m_flags, sizeof(m_item.m_flags));
    cnt += sizeof(m_item.m_flags);
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FB060
BOOL CMessageContainerAddItem::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) != TRUE) {
        return FALSE;
    }
    m_targetId = local;

    memcpy(&m_slotNum, pData + cnt, sizeof(m_slotNum));
    cnt += sizeof(m_slotNum);
    m_bCompressContainer = pData[cnt++];

    BYTE length = pData[cnt++];
    CHAR szName[9] = { 0 };
    // NOTE: The original copies the wire byte (up to 255) into a 9-byte stack
    // buffer and overflows for a name longer than 8; bounded here (P4-10).
    memcpy(szName, pData + cnt, length > 8 ? 8 : length);
    cnt += length;

    WORD uses[3];
    memcpy(uses, pData + cnt, sizeof(uses));
    cnt += sizeof(uses);
    WORD wear;
    memcpy(&wear, pData + cnt, sizeof(wear));
    cnt += sizeof(wear);
    DWORD flags;
    memcpy(&flags, pData + cnt, sizeof(flags));
    cnt += sizeof(flags);

    {
        CItem item(CResRef(reinterpret_cast<BYTE*>(szName)), uses[0], uses[1], uses[2], wear, flags);
        m_item.SetResRef(item.cResRef, TRUE);
        m_item.m_useCount1 = item.m_useCount1;
        m_item.m_useCount2 = item.m_useCount2;
        m_item.m_useCount3 = item.m_useCount3;
        m_item.m_wear = item.m_wear;
        m_item.m_flags = item.m_flags;
    }

    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x4FB230
void CMessageContainerAddItem::Run()
{
    CGameContainer* pContainer;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pContainer),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pContainer->GetObjectType() == CGameObject::TYPE_CONTAINER) {
            CItem* pItem;

            if (m_item.cResRef != "") {
                pItem = new CItem(m_item);
            } else {
                pItem = NULL;
            }

            pContainer->SetItem(m_slotNum, pItem);

            if (m_bCompressContainer) {
                pContainer->CompressContainer();
            } else {
                CMessageContainerItems* pMessage = new CMessageContainerItems(pContainer,
                    pContainer->GetId(),
                    pContainer->GetId());
                g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4FB3C0
CMessageContainerItems::CMessageContainerItems(CGameContainer* pContainer, LONG caller, LONG target)
    : CMessage(caller, target)
{
    if (pContainer != NULL && pContainer->m_lstItems.GetCount() != 0) {
        m_nItems = pContainer->m_lstItems.GetCount();
        m_pItems = new CItem*[m_nItems];

        for (SHORT cnt = 0; cnt < m_nItems; cnt++) {
            m_pItems[cnt] = pContainer->GetItem(cnt);
        }
    } else {
        m_nItems = NULL;
        m_pItems = NULL;
    }
}

// 0x4FB4B0
CMessageContainerItems::~CMessageContainerItems()
{
    for (SHORT cnt = 0; cnt < m_nItems; cnt++) {
        m_pItems[cnt] = NULL;
    }

    if (m_pItems != NULL) {
        delete[] m_pItems;
    }
}

// 0x4088A0
SHORT CMessageContainerItems::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageContainerItems::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4FB480
BYTE CMessageContainerItems::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CONTAINER_ITEMS;
}

// 0x4FB500
void CMessageContainerItems::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    CResRef res;
    CString name;
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID player = pObject->m_remotePlayerID;
    LONG remoteId = pObject->m_remoteObjectID;
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = 0xC;
    SHORT nPresent = 0;
    for (SHORT index = 0; index < m_nItems; index++) {
        CItem* pItem = m_pItems[index];
        if (pItem != NULL) {
            *dwSize += 2;
            nPresent++;
            res = pItem->cResRef;
            res.CopyToString(name);
            *dwSize += (name.GetLength() & 0xff) + 0xD;
        }
    }
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    memcpy(*pData + cnt, &m_nItems, sizeof(m_nItems));
    cnt += sizeof(m_nItems);
    memcpy(*pData + cnt, &nPresent, sizeof(nPresent));
    cnt += sizeof(nPresent);

    for (SHORT index = 0; index < m_nItems; index++) {
        CItem* pItem = m_pItems[index];
        if (pItem == NULL) {
            continue;
        }

        memcpy(*pData + cnt, &index, sizeof(index));
        cnt += sizeof(index);
        res = pItem->cResRef;
        res.CopyToString(name);
        BYTE length = static_cast<BYTE>(name.GetLength());
        (*pData)[cnt++] = length;
        memcpy(*pData + cnt, name.GetBuffer(name.GetLength()), length);
        cnt += length;

        for (INT ability = 0; ability < 3; ability++) {
            WORD uses = pItem->GetUsageCount(ability);
            memcpy(*pData + cnt, &uses, sizeof(uses));
            cnt += sizeof(uses);
        }

        memcpy(*pData + cnt, &pItem->m_wear, sizeof(pItem->m_wear));
        cnt += sizeof(pItem->m_wear);
        memcpy(*pData + cnt, &pItem->m_flags, sizeof(pItem->m_flags));
        cnt += sizeof(pItem->m_flags);
    }

    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FB800
BOOL CMessageContainerItems::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // NOTE: Unlike the sibling pair, a miss here is not fatal: the target
    // becomes INVALID_INDEX and the rest of the message is decoded (the
    // original returns TRUE either way).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) == TRUE) {
        m_targetId = local;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    memcpy(&m_nItems, pData + cnt, sizeof(m_nItems));
    cnt += sizeof(m_nItems);
    SHORT nPresent;
    memcpy(&nPresent, pData + cnt, sizeof(nPresent));
    cnt += sizeof(nPresent);

    m_pItems = new CItem*[m_nItems];
    UTIL_ASSERT(m_pItems != NULL);
    for (SHORT index = 0; index < m_nItems; index++) {
        m_pItems[index] = NULL;
    }

    for (SHORT n = 0; n < nPresent; n++) {
        SHORT index;
        memcpy(&index, pData + cnt, sizeof(index));
        cnt += sizeof(index);
        BYTE length = pData[cnt++];
        CHAR szName[9] = { 0 };
        // NOTE: The original copies the wire byte (up to 255) into a 9-byte
        // stack buffer and overflows for a name longer than 8; bounded here
        // (P4-10).
        memcpy(szName, pData + cnt, length > 8 ? 8 : length);
        cnt += length;

        WORD uses[3];
        memcpy(uses, pData + cnt, sizeof(uses));
        cnt += sizeof(uses);
        WORD wear;
        memcpy(&wear, pData + cnt, sizeof(wear));
        cnt += sizeof(wear);
        DWORD flags;
        memcpy(&flags, pData + cnt, sizeof(flags));
        cnt += sizeof(flags);

        m_pItems[index] = new CItem(CResRef(reinterpret_cast<BYTE*>(szName)), uses[0], uses[1], uses[2], wear, flags);
    }

    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x4FBA30
void CMessageContainerItems::Run()
{
    CGameContainer* pContainer;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pContainer),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        SHORT maxcnt = max(m_nItems, pContainer->m_lstItems.GetCount());
        // The original loops to maxcnt (exe guard `cmp si,[esp+0x14]` /
        // jl at 0x4FBB0F): container slots [m_nItems, maxcnt) are
        // cleared and their old items disposed too.
        for (SHORT cnt = 0; cnt < maxcnt; cnt++) {
            CItem* oldItem = pContainer->GetItem(cnt);
            if (cnt < m_nItems) {
                pContainer->SetItem(cnt, m_pItems[cnt]);
            } else {
                pContainer->SetItem(cnt, NULL);
            }

            // The original compares against m_pItems[cnt] even for
            // cnt >= m_nItems, past the array allocation (exe cmp at
            // 0x4FBAF6); compare against NULL there instead.
            CItem* curItem = (cnt < m_nItems) ? m_pItems[cnt] : NULL;
            if (oldItem != NULL && oldItem != curItem) {
                g_pBaldurChitin->GetObjectGame()->AddDisposableItem(oldItem);
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4FA960
CMessageColorUpdate::CMessageColorUpdate(CGameSprite* pSprite, LONG caller, LONG target)
    : CMessage(caller, target)
{
    // 0x4FA9C5/0x4FA9C9/0x4FA9D6: exe loads pSprite and tests it
    // before either copy; NULL skips both operator= calls.
    if (pSprite != NULL) {
        m_appliedColorRanges = pSprite->GetDerivedStats()->m_appliedColorRanges;
        m_appliedColorEffects = pSprite->GetDerivedStats()->m_appliedColorEffects;
    }
}

// 0x4F69B0
CMessageProjectileTrailingVFX::CMessageProjectileTrailingVFX(const CResRef& resRef, const CString& area,
    const CPoint& launch, CPoint targetPoint, SHORT launchHeight, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_resRef = resRef;
    m_resRef2 = area;
    m_launchX = launch.x;
    m_launchY = launch.y;
    m_targetX = targetPoint.x;
    m_targetY = targetPoint.y;
    m_launchHeight = launchHeight;
}

// 0x4F6FC0
CMessageColorUpdate::~CMessageColorUpdate()
{
}

// 0x453510
SHORT CMessageColorUpdate::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageColorUpdate::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4FAA10
BYTE CMessageColorUpdate::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_COLOR_UPDATE;
}

// 0x4FAA40
void CMessageColorUpdate::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 7084
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        BYTE* ranges;
        ULONG rangeSize = m_appliedColorRanges.Marshal(&ranges);

        BYTE* effects;
        DWORD effectSize = m_appliedColorEffects.Marshal(&effects);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(ULONG)
            + rangeSize
            + sizeof(ULONG)
            + effectSize;

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 7116
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<ULONG*>(*pData + cnt) = rangeSize;
        cnt += sizeof(ULONG);

        memcpy(*pData + cnt, ranges, rangeSize);
        cnt += rangeSize;

        *reinterpret_cast<ULONG*>(*pData + cnt) = effectSize;
        cnt += sizeof(ULONG);

        memcpy(*pData + cnt, effects, effectSize);
        cnt += effectSize;

        if (ranges != NULL) {
            delete[] ranges;
        }

        if (effects != NULL) {
            delete[] effects;
        }

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 7158
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4FAC10
BOOL CMessageColorUpdate::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 7186
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    ULONG rangeSize = *reinterpret_cast<ULONG*>(pData + cnt);
    cnt += sizeof(ULONG);

    m_appliedColorRanges.Unmarshal(pData + cnt, rangeSize);
    cnt += rangeSize;

    ULONG effectSize = *reinterpret_cast<ULONG*>(pData + cnt);
    cnt += sizeof(ULONG);

    m_appliedColorEffects.Unmarshal(pData + cnt, effectSize);
    cnt += effectSize;

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 7223
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FACF0
void CMessageColorUpdate::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            BYTE* colors = pSprite->GetBaseStats()->m_colors;
            for (int index = 0; index < 7; index++) {
                // NOTE: Uninline.
                pSprite->GetAnimation()->SetColorRange(index, colors[index]);
            }

            m_appliedColorRanges.Apply(pSprite);
            m_appliedColorEffects.Apply(pSprite);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5380
CMessageContainerStatus::CMessageContainerStatus(DWORD flags, WORD trapActivated, WORD trapDetected, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_dwFlags = flags;
    m_trapActivated = trapActivated;
    m_trapDetected = trapDetected;
}

// 0x43E170
SHORT CMessageContainerStatus::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageContainerStatus::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x47D7A0
BYTE CMessageContainerStatus::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CONTAINER_STATUS;
}

// 0x4FBB50
void CMessageContainerStatus::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8053
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(remoteObjectID)
            + sizeof(LONG)
            + sizeof(DWORD)
            + sizeof(WORD)
            + sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 8076
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<DWORD*>(*pData + cnt) = m_dwFlags;
        cnt += sizeof(DWORD);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_trapActivated;
        cnt += sizeof(WORD);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_trapDetected;
        cnt += sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 8106
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4FBC90
BOOL CMessageContainerStatus::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8134
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    m_dwFlags = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    m_trapActivated = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    m_trapDetected = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8167
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FBD50
void CMessageContainerStatus::Run()
{
    CGameContainer* pContainer;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pContainer),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        pContainer->SetFlags(m_dwFlags);
        pContainer->SetTrapActivated(m_trapActivated);
        pContainer->SetTrapDetected(m_trapDetected);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F53C0
CMessageCutSceneModeStatus::CMessageCutSceneModeStatus(BOOLEAN mode, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_cutSceneMode = mode;
}

// 0x43E170
SHORT CMessageCutSceneModeStatus::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageCutSceneModeStatus::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453470
BYTE CMessageCutSceneModeStatus::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CUT_SCENE_MODE_STATUS;
}

// 0x4FBE00
void CMessageCutSceneModeStatus::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8247
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(remoteObjectID)
            + sizeof(LONG)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 8268
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_cutSceneMode;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 8106
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4FBF30
BOOL CMessageCutSceneModeStatus::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8319
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    m_cutSceneMode = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8351
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FBFD0
void CMessageCutSceneModeStatus::Run()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (pGame->GetGameSave()->m_mode == 1282) {
        pGame->GetGameSave()->m_cutScene = FALSE;

        // NOTE: Unused.
        CString sError("Trying to start a cut scene while in a dialog.");
    } else {
        if (m_cutSceneMode) {
            CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
            if (pWorld->m_bPaused == TRUE
                && g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
                if (!pWorld->TogglePauseGame(0, 1, 0)) {
                    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
                    // __LINE__: 8396
                    UTIL_ASSERT(FALSE);
                }
            }

            pGame->GetGameSave()->m_mode = 322;
            pGame->GetGameSave()->m_cutScene = TRUE;

            g_pBaldurChitin->GetObjectCursor()->SetCursor(0, FALSE);

            pGame->SetTempCursor(4);
            pGame->GetVisibleArea()->m_nScrollState = 0;

            g_pBaldurChitin->GetActiveEngine()->SelectEngine(pWorld);
        } else {
            if (pGame->GetGameSave()->m_mode == 322) {
                pGame->GetGameSave()->m_mode = -1;

                g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(1)->SetActive(TRUE);
                g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(1)->InvalidateRect(NULL);
            }
            pGame->GetGameSave()->m_cutScene = FALSE;
        }
    }
}

// -----------------------------------------------------------------------------

// NOTE: Inlined.
CMessageDisplayText::CMessageDisplayText(const CString& name, const CString& text, COLORREF nameColor, COLORREF textColor, LONG marker, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_name = name;
    m_text = text;
    m_nameColor = nameColor;
    m_textColor = textColor;
    m_marker = marker;
    m_moveToTop = FALSE;
}

// 0x43E090
CMessageDisplayText::~CMessageDisplayText()
{
}

// 0x43E170
SHORT CMessageDisplayText::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageDisplayText::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x43E060
BYTE CMessageDisplayText::GetMsgSubType()
{
    // The original reads the subtype table byte at 0x84CEE7 (0x84CED7 + 16),
    // which holds 16.
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXT;
}

// 0x4FC170
void CMessageDisplayText::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8454
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    // A target that is gone is no reason not to show the text (0x4FC230).
    PLAYER_ID remotePlayerID = 0;
    LONG remoteObjectID = CGameObjectArray::INVALID_INDEX;
    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(SHORT);
    *dwSize += m_name.GetLength() + sizeof(SHORT);
    *dwSize += m_text.GetLength()
        + sizeof(COLORREF)
        + sizeof(COLORREF)
        + sizeof(LONG)
        + sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8484
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<SHORT*>(*pData + cnt) = static_cast<SHORT>(m_name.GetLength());
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, static_cast<LPCTSTR>(m_name), m_name.GetLength());
    cnt += m_name.GetLength();

    *reinterpret_cast<SHORT*>(*pData + cnt) = static_cast<SHORT>(m_text.GetLength());
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, static_cast<LPCTSTR>(m_text), m_text.GetLength());
    cnt += m_text.GetLength();

    *reinterpret_cast<COLORREF*>(*pData + cnt) = m_nameColor;
    cnt += sizeof(COLORREF);

    *reinterpret_cast<COLORREF*>(*pData + cnt) = m_textColor;
    cnt += sizeof(COLORREF);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_marker;
    cnt += sizeof(LONG);

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_moveToTop;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8535
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FC390
BOOL CMessageDisplayText::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // NOTE: A miss is not fatal: the target becomes INVALID_INDEX and the
    // message is still decoded (the original returns TRUE either way).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) == TRUE) {
        m_targetId = local;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    SHORT nameLength;
    memcpy(&nameLength, pData + cnt, sizeof(nameLength));
    cnt += sizeof(nameLength);
    // NOTE: The original builds each CString from the wire length without
    // checking it against dwSize; the copies are bounded to the packet here
    // (P4-10), while the cursor keeps the wire lengths as the exe does.
    DWORD nName = static_cast<DWORD>(nameLength);
    if (nName > dwSize - cnt) {
        nName = dwSize > cnt ? dwSize - cnt : 0;
    }
    m_name = CString(reinterpret_cast<const char*>(pData + cnt), static_cast<int>(nName));
    cnt += nameLength;

    SHORT textLength;
    memcpy(&textLength, pData + cnt, sizeof(textLength));
    cnt += sizeof(textLength);
    DWORD nText = static_cast<DWORD>(textLength);
    if (nText > dwSize - cnt) {
        nText = dwSize > cnt ? dwSize - cnt : 0;
    }
    m_text = CString(reinterpret_cast<const char*>(pData + cnt), static_cast<int>(nText));
    cnt += textLength;

    memcpy(&m_nameColor, pData + cnt, sizeof(m_nameColor));
    cnt += sizeof(m_nameColor);
    memcpy(&m_textColor, pData + cnt, sizeof(m_textColor));
    cnt += sizeof(m_textColor);
    memcpy(&m_marker, pData + cnt, sizeof(m_marker));
    cnt += sizeof(m_marker);
    m_moveToTop = pData[cnt++];

    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x4FC4F0
void CMessageDisplayText::Run()
{
    g_pBaldurChitin->m_pEngineWorld->DisplayText(m_name,
        m_text,
        m_nameColor,
        m_textColor,
        m_marker,
        m_moveToTop);
}

// -----------------------------------------------------------------------------

// NOTE: Inlined.
CMessageDisplayTextRef::CMessageDisplayTextRef(STRREF name, STRREF text, COLORREF nameColor, COLORREF textColor, LONG marker, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_name = name;
    m_text = text;
    m_nameColor = nameColor;
    m_textColor = textColor;
    m_marker = marker;
    m_moveToTop = FALSE;
}

// 0x43E170
SHORT CMessageDisplayTextRef::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageDisplayTextRef::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x43E180
BYTE CMessageDisplayTextRef::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXTREF;
}

// 0x4FC520
void CMessageDisplayTextRef::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8677
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(STRREF)
        + sizeof(STRREF)
        + sizeof(COLORREF)
        + sizeof(COLORREF)
        + sizeof(LONG)
        + sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8705
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<STRREF*>(*pData + cnt) = m_name;
    cnt += sizeof(STRREF);

    *reinterpret_cast<STRREF*>(*pData + cnt) = m_text;
    cnt += sizeof(STRREF);

    *reinterpret_cast<COLORREF*>(*pData + cnt) = m_nameColor;
    cnt += sizeof(COLORREF);

    *reinterpret_cast<COLORREF*>(*pData + cnt) = m_textColor;
    cnt += sizeof(COLORREF);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_marker;
    cnt += sizeof(LONG);

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_moveToTop;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8746
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FC670
BOOL CMessageDisplayTextRef::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8774
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    m_name = *reinterpret_cast<STRREF*>(pData + cnt);
    cnt += sizeof(STRREF);

    m_text = *reinterpret_cast<STRREF*>(pData + cnt);
    cnt += sizeof(STRREF);

    m_nameColor = *reinterpret_cast<COLORREF*>(pData + cnt);
    cnt += sizeof(COLORREF);

    m_textColor = *reinterpret_cast<COLORREF*>(pData + cnt);
    cnt += sizeof(COLORREF);

    m_marker = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_moveToTop = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8819
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FC740
void CMessageDisplayTextRef::Run()
{
    STR_RES strResName;
    STR_RES strResText;
    CString sName("");

    BYTE rc;
    CGameSprite* pSprite;

    if (m_name >= -7 && m_name != -1) {
        LONG nCharacterId = g_pBaldurChitin->GetObjectGame()->GetCharacterSlot(-2 - m_name);

        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pSprite),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            sName = pSprite->GetName();

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    } else {
        g_pBaldurChitin->GetTlkTable().Fetch(m_name, strResName);
        sName = strResName.szText;
    }

    g_pBaldurChitin->GetTlkTable().Fetch(m_text, strResText);

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (strResText.cSound.GetRes() != NULL) {
            if (strResText.cSound.m_nLooping == 0) {
                strResText.cSound.SetFireForget(TRUE);
            }

            strResText.cSound.SetChannel(14, reinterpret_cast<DWORD_PTR>(pSprite->GetArea()));

            // FIXME: Calls `GetPos` twice.
            strResText.cSound.Play(pSprite->GetPos().x,
                pSprite->GetPos().y,
                0,
                FALSE);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    g_pBaldurChitin->m_pEngineWorld->DisplayText(sName,
        strResText.szText,
        m_nameColor,
        m_textColor,
        m_marker,
        m_moveToTop);
}

// -----------------------------------------------------------------------------

// The constructor is inlined in the exe (the KNOCK arm of
// CGameDoor::AddEffect, 0x486860, constructs the message inline); no
// standalone constructor address exists.
CMessageDoorOpen::CMessageDoorOpen(BOOLEAN bOpen, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bOpen = bOpen;
}

// 0x40A0D0
SHORT CMessageDoorOpen::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageDoorOpen::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x466470
BYTE CMessageDoorOpen::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DOOR_OPEN;
}

// 0x4FCF00
void CMessageDoorOpen::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // NOTE: 0x4FCF00 marshals the door-open message for the wire
    // (SPEC_MSG_HEADER + the player id + the door's id/flags). Sending is
    // host/client only (MP, ADR 0002): single player never opens a session,
    // so the empty body is deliberate; the UnmarshalMessage half below stays
    // for the host path.
}

// 0x4FD0E0
BOOL CMessageDoorOpen::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9293
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        m_targetId = CGameObjectArray::INVALID_INDEX;
        return FALSE;
    }
    m_targetId = localObjectID;

    remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_sourceId = localObjectID;
    } else {
        m_sourceId = CGameObjectArray::INVALID_INDEX;
    }

    // The original stores the open flag as one byte and advances the
    // cursor by one (0x4FD185-0x4FD18F), leaving the high byte of the
    // two-byte BOOLEAN member untouched.
    m_bOpen = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9339
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FD1D0
void CMessageDoorOpen::Run()
{
    CAIObjectType type;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    CGameDoor* pDoor;
    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pDoor),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pDoor->m_dwFlags & 0x1) != m_bOpen) {
            CGameObject* pSource;
            do {
                rc = pGame->GetObjectArray()->GetShare(m_sourceId,
                    CGameObjectArray::THREAD_ASYNCH,
                    &pSource,
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc == CGameObjectArray::SUCCESS) {
                type.Set(pSource->GetAIType());
                pDoor->ToggleDoor(type, FALSE);
                pGame->GetObjectArray()->ReleaseShare(m_sourceId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            }
        }
        pGame->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4FD370
CMessageDoorStatus::CMessageDoorStatus(CGameDoor* pDoor, LONG caller, LONG target)
    : CMessage(caller, target)
{
    if (pDoor != NULL) {
        m_bOpen = (pDoor->m_dwFlags & 0x1) != 0;
        m_dwFlags = pDoor->m_dwFlags;
        m_trapDetected = pDoor->m_trapDetected;
        m_trapActivated = pDoor->m_trapActivated;
    } else {
        m_bOpen = FALSE;
        m_dwFlags = 0;
        m_trapDetected = 0;
        m_trapActivated = 0;
    }
}

// 0x43E170
SHORT CMessageDoorStatus::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageDoorStatus::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4FD3D0
BYTE CMessageDoorStatus::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DOOR_STATUS;
}

// 0x4FD3E0
void CMessageDoorStatus::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9469
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(remoteObjectID)
            + sizeof(LONG)
            + sizeof(BOOLEAN)
            + sizeof(DWORD)
            + sizeof(WORD)
            + sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 9493
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bOpen;
        cnt += sizeof(BOOLEAN);

        *reinterpret_cast<DWORD*>(*pData + cnt) = m_dwFlags;
        cnt += sizeof(DWORD);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_trapActivated;
        cnt += sizeof(WORD);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_trapDetected;
        cnt += sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 9525
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4FD530
BOOL CMessageDoorStatus::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9553
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_bOpen = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    m_dwFlags = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    m_trapActivated = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    m_trapDetected = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9588
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FD5F0
void CMessageDoorStatus::Run()
{
    CGameDoor* pDoor;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pDoor),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        pDoor->OnDoorStatusUpdate(m_bOpen,
            m_dwFlags,
            m_trapActivated,
            m_trapDetected);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5400
//
// NOTE: ret 0x2c -- eleven stack args; the exe also inlines this ctor in
// CGameDialogSprite::AsynchronousUpdate (0x4841A2-0x484248). The single id
// argument lands in both base slots ([esi+4] and [esi+8]).
CMessageContinueDialog::CMessageContinueDialog(LONG entryIndex, LONG marker, COLORREF nameColor,
    const CString& name, LONG sourceSpriteId, const CString& nextDialog, LONG talkerIndex,
    LONG characterIndex, LONG nextEntryIndex, BYTE flag, LONG id)
    : CMessage(id, id)
    , m_name(name)
    , m_entryIndex(entryIndex)
    , m_marker(marker)
    , m_nameColor(nameColor)
    , m_sourceSpriteId(sourceSpriteId)
    , m_nextDialog(nextDialog)
    , m_talkerIndex(talkerIndex)
    , m_characterIndex(characterIndex)
    , m_nextEntryIndex(nextEntryIndex)
    , m_flag(flag)
{
}

// NOTE: The original's GetCommType slot (vtable 0x84905C+0x04) holds
// 0x40A0D0, the SEND body the dialog-following messages fold into there
// (CMessageAddAction carries the address marker).
SHORT CMessageContinueDialog::GetCommType()
{
    return SEND;
}

// NOTE: The original's GetMsgType slot (vtable 0x84905C+0x08) holds 0x40A0E0,
// the one shared body every plain CMessage subclass folds into there
// (CMessageAddAction carries the address marker).
BYTE CMessageContinueDialog::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4FD930
void CMessageContinueDialog::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9814
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // The exe stores 0xA into *dwSize here (0x4FD9FD) but the store is dead —
    // it is never read before the size computation below overwrites it
    // (0x4FDA0F).
    *dwSize = 0xA;

    *dwSize = m_name.GetLength() + 0x20;
    *dwSize += m_nextDialog.GetLength() + 0x15;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9849
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    SHORT nameLength = static_cast<SHORT>(m_name.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = nameLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, m_name.GetBuffer(nameLength), nameLength);
    cnt += nameLength;

    *reinterpret_cast<LONG*>(*pData + cnt) = m_entryIndex;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_marker;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_nameColor;
    cnt += sizeof(LONG);

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_sourceSpriteId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pObject->m_remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = pObject->m_remoteObjectID;
        cnt += sizeof(LONG);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_sourceSpriteId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
        cnt += sizeof(LONG);
    }

    SHORT nextDialogLength = static_cast<SHORT>(m_nextDialog.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = nextDialogLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, m_nextDialog.GetBuffer(nextDialogLength), nextDialogLength);
    cnt += nextDialogLength;

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_talkerIndex,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pObject->m_remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = pObject->m_remoteObjectID;
        cnt += sizeof(LONG);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_talkerIndex,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
        cnt += sizeof(LONG);
    }

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_characterIndex,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pObject->m_remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = pObject->m_remoteObjectID;
        cnt += sizeof(LONG);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_characterIndex,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
        cnt += sizeof(LONG);
    }

    *reinterpret_cast<LONG*>(*pData + cnt) = m_nextEntryIndex;
    cnt += sizeof(LONG);

    *reinterpret_cast<BYTE*>(*pData + cnt) = m_flag;
    cnt += sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9960
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FDD30
BOOL CMessageContinueDialog::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9976
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    SHORT nameLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    m_name = CString(reinterpret_cast<const char*>(pData + cnt), nameLength);
    cnt += nameLength;

    m_entryIndex = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_marker = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_nameColor = *reinterpret_cast<COLORREF*>(pData + cnt);
    cnt += sizeof(LONG);

    remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_sourceSpriteId = localObjectID;
    } else if (remoteObjectID == CGameObjectArray::INVALID_INDEX && remotePlayerID == 0) {
        m_sourceSpriteId = CGameObjectArray::INVALID_INDEX;
    }

    SHORT nextDialogLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    m_nextDialog = CString(reinterpret_cast<const char*>(pData + cnt), nextDialogLength);
    cnt += nextDialogLength;

    remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_talkerIndex = localObjectID;
    } else if (remoteObjectID != CGameObjectArray::INVALID_INDEX || remotePlayerID != 0) {
        return FALSE;
    } else {
        m_talkerIndex = CGameObjectArray::INVALID_INDEX;
    }

    remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_characterIndex = localObjectID;
    } else {
        m_characterIndex = CGameObjectArray::INVALID_INDEX;
    }

    m_nextEntryIndex = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_flag = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 10068
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// -----------------------------------------------------------------------------

// 0x4F54C0
CMessageEnterDialog::CMessageEnterDialog(DWORD entryNum, BOOLEAN a2, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_entryNum = entryNum;
    field_10 = a2;
}

// 0x453510
SHORT CMessageEnterDialog::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageEnterDialog::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x43E170
BYTE CMessageEnterDialog::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ENTER_DIALOG;
}

// 0x4FE100
void CMessageEnterDialog::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 10139
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(DWORD)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 10161
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<DWORD*>(*pData + cnt) = m_entryNum;
        cnt += sizeof(DWORD);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = field_10;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 10189
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x4FE230
BOOL CMessageEnterDialog::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 10217
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        localObjectID = CGameObjectArray::INVALID_INDEX;
    }

    m_targetId = localObjectID;

    m_entryNum = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    field_10 = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 10248
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FE2E0
void CMessageEnterDialog::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            g_pBaldurChitin->m_pEngineWorld->m_internalLoadedDialog.EnterDialog(m_entryNum,
                static_cast<CGameSprite*>(pObject),
                field_10);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4BD900
CMessageDropPath::CMessageDropPath(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x453510
SHORT CMessageDropPath::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageDropPath::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4B34E0
BYTE CMessageDropPath::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DROP_PATH;
}

// 0x4FD6A0
void CMessageDropPath::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9662
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 9682
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // NOTE: Missing trailing control seen in other functions.
    } else {
        *dwSize = 0;
    }
}

// 0x4FD7A0
BOOL CMessageDropPath::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9733
    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    DWORD dwTargetSize = cnt + sizeof(PLAYER_ID) + sizeof(LONG);
    UTIL_ASSERT(pData != NULL && dwSize == dwTargetSize);

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing control seen in other functions.

    return TRUE;
}

// 0x4FD830
void CMessageDropPath::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->DropPath();
            pSprite->DropSearchRequest();

            if (pSprite->m_nSequence == CGameSprite::SEQ_WALK) {
                pSprite->SetSequence(CGameSprite::SEQ_READY);
            }

            // NOTE: Uninline.
            if (pSprite->InControl()) {
                pSprite->m_bSendSpriteUpdate = TRUE;
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// FIXME: `cResStore` should be reference.
//
// 0x4F5520
CMessageEnterStoreMode::CMessageEnterStoreMode(const CAIObjectType& cAIProprietor, const CAIObjectType& cAICustomer, const CResRef cResStore, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_cAIProprietor.Set(cAIProprietor);
    m_cAICustomer.Set(cAICustomer);
    m_cResStore = cResStore;
}

// 0x4F5630
CMessageEnterStoreMode::~CMessageEnterStoreMode()
{
}

// 0x4536E0
SHORT CMessageEnterStoreMode::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageEnterStoreMode::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5600
BYTE CMessageEnterStoreMode::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ENTER_STORE_MODE;
}

// 0x4FECF0
void CMessageEnterStoreMode::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    CAIObjectType type;
    CResRef res;
    CString name;
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    PLAYER_ID player = 0;
    LONG remoteId = 0xFFFFFFFF;
    CGameObject* pObject;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc == CGameObjectArray::SUCCESS) {
        player = pObject->m_remotePlayerID;
        remoteId = pObject->m_remoteObjectID;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    res = m_cResStore;
    res.CopyToString(name);
    BYTE length = static_cast<BYTE>(name.GetLength());

    // 0x4FCxxx: (resref length) + 9 then, per CAIObjectType block, the name
    // length + 2 and the fixed 0x1A bytes.
    *dwSize = (length & 0xff) + 9;
    type.Set(m_cAIProprietor);
    *dwSize += type.GetName().GetLength() + 2 + 0x1A;
    type.Set(m_cAICustomer);
    *dwSize += type.GetName().GetLength() + 2 + 0x1A;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    (*pData)[cnt++] = length;
    memcpy(*pData + cnt, name.GetBuffer(name.GetLength()), length);
    cnt += length;

    for (INT block = 0; block < 2; block++) {
        if (block == 0) {
            type.Set(m_cAIProprietor);
        } else {
            type.Set(m_cAICustomer);
        }

        CString sName = type.GetName();
        SHORT nameLength = static_cast<SHORT>(sName.GetLength());
        memcpy(*pData + cnt, &nameLength, sizeof(nameLength));
        cnt += sizeof(nameLength);
        memcpy(*pData + cnt, sName.GetBuffer(sName.GetLength()), nameLength);
        cnt += nameLength;

        (*pData)[cnt++] = type.m_nEnemyAlly;
        (*pData)[cnt++] = type.m_nGeneral;
        (*pData)[cnt++] = type.m_nRace;
        (*pData)[cnt++] = type.m_nSubRace;
        (*pData)[cnt++] = type.m_nClass;
        (*pData)[cnt++] = type.m_nSpecific;
        (*pData)[cnt++] = type.m_nGender;
        (*pData)[cnt++] = type.m_nAlignment;
        (*pData)[cnt++] = type.m_nAvClass;
        memcpy(*pData + cnt, &type.m_nClassMask, sizeof(type.m_nClassMask));
        cnt += sizeof(type.m_nClassMask);

        // The block's instance id as a remote pair, or (0, 0xFFFFFFFF).
        PLAYER_ID instancePlayer = 0;
        LONG instanceRemoteId = 0xFFFFFFFF;
        CGameObject* pInstance;
        BYTE instanceRc;
        do {
            instanceRc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(type.m_nInstance,
                CGameObjectArray::THREAD_ASYNCH,
                &pInstance,
                INFINITE);
        } while (instanceRc == CGameObjectArray::SHARED || instanceRc == CGameObjectArray::DENIED);
        if (instanceRc == CGameObjectArray::SUCCESS) {
            instancePlayer = pInstance->m_remotePlayerID;
            instanceRemoteId = pInstance->m_remoteObjectID;
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(type.m_nInstance,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
        memcpy(*pData + cnt, &instancePlayer, sizeof(instancePlayer));
        cnt += sizeof(instancePlayer);
        memcpy(*pData + cnt, &instanceRemoteId, sizeof(instanceRemoteId));
        cnt += sizeof(instanceRemoteId);

        memcpy(*pData + cnt, type.m_SpecialCase, sizeof(type.m_SpecialCase));
        cnt += sizeof(type.m_SpecialCase);
    }

    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FF170
BOOL CMessageEnterStoreMode::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    CAIObjectType type;
    UTIL_ASSERT(pData != NULL);

    DWORD cursor = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cursor, sizeof(player));
    cursor += sizeof(player);
    memcpy(&remoteId, pData + cursor, sizeof(remoteId));
    cursor += sizeof(remoteId);
    // NOTE: A miss is not fatal: the target becomes INVALID_INDEX and the
    // message is still decoded (the original returns TRUE either way).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) == TRUE) {
        m_targetId = local;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    BYTE length = pData[cursor++];
    CHAR szStore[9] = { 0 };
    // NOTE: The original copies the wire byte (up to 255) into a 9-byte stack
    // buffer and overflows for a name longer than 8; bounded here (P4-10).
    memcpy(szStore, pData + cursor, length > 8 ? 8 : length);
    m_cResStore = CString(szStore, length > 8 ? 8 : length);
    cursor += length;

    for (INT block = 0; block < 2; block++) {
        SHORT nameLength;
        memcpy(&nameLength, pData + cursor, sizeof(nameLength));
        cursor += sizeof(nameLength);
        // NOTE: The original builds the CString from the wire length; bounded
        // to the engine's SCRIPTNAME_SIZE here (P4-10).
        SHORT nName = nameLength > 32 ? 32 : nameLength;
        type.m_sName = CString(reinterpret_cast<const char*>(pData + cursor), nName);
        cursor += nameLength;

        type.m_nEnemyAlly = pData[cursor++];
        type.m_nGeneral = pData[cursor++];
        type.m_nRace = pData[cursor++];
        type.m_nSubRace = pData[cursor++];
        type.m_nClass = pData[cursor++];
        type.m_nSpecific = pData[cursor++];
        type.m_nGender = pData[cursor++];
        type.m_nAlignment = pData[cursor++];
        type.m_nAvClass = pData[cursor++];
        memcpy(&type.m_nClassMask, pData + cursor, sizeof(type.m_nClassMask));
        cursor += sizeof(type.m_nClassMask);

        PLAYER_ID instancePlayer;
        LONG instanceRemoteId;
        memcpy(&instancePlayer, pData + cursor, sizeof(instancePlayer));
        memcpy(&instanceRemoteId, pData + cursor + 4, sizeof(instanceRemoteId));
        cursor += 8;
        if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(instancePlayer, instanceRemoteId, local) == TRUE) {
            type.m_nInstance = local;
        } else if (instancePlayer == 0 && instanceRemoteId == static_cast<LONG>(0xFFFFFFFF)) {
            type.m_nInstance = CGameObjectArray::INVALID_INDEX;
        } else {
            // NOTE: A block whose instance pair does not resolve rejects the
            // whole message (0x4FF373-0x4FF381), unlike the target pair.
            return FALSE;
        }

        type.SetSpecialCase(pData + cursor);
        cursor += sizeof(type.m_SpecialCase);

        if (block == 0) {
            m_cAIProprietor.Set(type);
        } else {
            m_cAICustomer.Set(type);
        }
    }

    UTIL_ASSERT(cursor == dwSize);
    return TRUE;
}

// 0x4FF480
void CMessageEnterStoreMode::Run()
{
    g_pBaldurChitin->m_pEngineWorld->StartStore(m_cAIProprietor,
        m_cAICustomer,
        m_cResStore,
        FALSE);
}

// -----------------------------------------------------------------------------

// 0x4F56E0
CMessageExitDialogMode::CMessageExitDialogMode(BOOLEAN bButtonPushed, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bButtonPushed = bButtonPushed;
}

// 0x4536E0
SHORT CMessageExitDialogMode::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageExitDialogMode::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5700
BYTE CMessageExitDialogMode::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_EXIT_DIALOG_MODE;
}

// 0x4FF970
void CMessageExitDialogMode::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11426
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(BOOLEAN)
        + sizeof(unsigned char);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11454
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bButtonPushed;
    cnt += sizeof(BOOLEAN);

    *reinterpret_cast<unsigned char*>(*pData + cnt) = g_pBaldurChitin->m_pEngineWorld->field_1204;
    cnt += sizeof(unsigned char);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11485
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FFAB0
BOOL CMessageExitDialogMode::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11513
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    m_bButtonPushed = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    g_pBaldurChitin->m_pEngineWorld->field_1204 = *reinterpret_cast<unsigned char*>(pData + cnt);
    cnt += sizeof(unsigned char);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11548
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FFB70
void CMessageExitDialogMode::Run()
{
    g_pBaldurChitin->m_pEngineWorld->field_1150 = 0;
    g_pBaldurChitin->m_pEngineWorld->EndDialog(1, 1);
    g_pBaldurChitin->m_pEngineWorld->m_internalLoadedDialog.field_54 = 0;
}

// -----------------------------------------------------------------------------

// 0x4F5710
CMessageExitStoreMode::CMessageExitStoreMode(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x4536E0
SHORT CMessageExitStoreMode::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageExitStoreMode::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5730
BYTE CMessageExitStoreMode::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_EXIT_STORE_MODE;
}

// 0x4FFBB0
void CMessageExitStoreMode::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11617
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11640
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11660
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FFCD0
BOOL CMessageExitStoreMode::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11688
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11711
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FFD70
void CMessageExitStoreMode::Run()
{
    g_pBaldurChitin->GetActiveEngine()->SelectEngine(g_pBaldurChitin->m_pEngineWorld);
    g_pBaldurChitin->m_pEngineWorld->StopStore();
}

// -----------------------------------------------------------------------------

// 0x4F5830
CMessageInsertAction::CMessageInsertAction(const CAIAction& action, LONG caller, LONG target)
    : CMessage(caller, target)
{
    // NOTE: Uninline.
    m_action = action;
}

// 0x45BD40
CMessageInsertAction::~CMessageInsertAction()
{
}

// 0x40A0D0
SHORT CMessageInsertAction::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageInsertAction::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x45BD10
BYTE CMessageInsertAction::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_INSERT_ACTION;
}

// 0x500E10
void CMessageInsertAction::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // The wire body is the same as CMessageAddAction's (the same CAIAction
    // codec, verified byte for byte in tests/test_message_action_codec.cpp):
    // three CAIObjectTypes (length-prefixed name, nine one-byte selectors,
    // class mask, the instance's remote ids, five special-case bytes), the
    // three specific ids, the two strings and the destination point.
    CAIObjectType objectType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);

    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(SHORT);

    *dwSize += static_cast<DWORD>(m_action.m_actorID.GetName().GetLength()) + sizeof(SHORT);
    *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
    *dwSize += static_cast<DWORD>(m_action.m_acteeID.GetName().GetLength()) + sizeof(SHORT);
    *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
    *dwSize += static_cast<DWORD>(m_action.m_acteeID2.GetName().GetLength()) + sizeof(SHORT);
    *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
    *dwSize += 3 * sizeof(LONG);
    *dwSize += static_cast<DWORD>(m_action.GetString1().GetLength()) + sizeof(SHORT);
    *dwSize += static_cast<DWORD>(m_action.GetString2().GetLength()) + sizeof(SHORT);
    *dwSize += sizeof(CPoint);

    // NOTE: The exe's dwSize walk matches ours add for add: after the same
    // 0xA prefix and per-object (GetName length + 2 SHORT) it adds a constant
    // 0x1A per object (nine selector bytes + class-mask DWORD + PLAYER_ID +
    // LONG + five special-case bytes) three times, folds the third object's
    // 0x1A together with the 0xC of three specific-id LONGs into one
    // `add [ebx], 0x26` (0x500FBC), then adds (string length + 2) twice and
    // 8 for m_dest. Ours reaches the same total by spelling each piece out.
    // The closing assert holds in the exe too: it compares the running cnt
    // against *dwSize (cmp ebp, [ebx] at 0x5013CC) and only calls UtilAssert
    // (line 0x3350, 0x5013E2) on mismatch. An earlier note here claimed the
    // exe over-counted by one 0x1A block and tripped the assert on every
    // marshal -- disassembly disproves that; the bodies agree byte for byte
    // (and with CMessageAddAction's).
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_action.m_actionID;
    cnt += sizeof(SHORT);

    for (int index = 0; index < 3; index++) {
        const CAIObjectType* pType;
        switch (index) {
        case 0:
            pType = &m_action.m_actorID;
            break;
        case 1:
            pType = &m_action.m_acteeID;
            break;
        default:
            pType = &m_action.m_acteeID2;
            break;
        }

        objectType.Set(*pType);

        CString sName;
        sName = objectType.GetName();

        SHORT nameLength = static_cast<SHORT>(sName.GetLength());
        *reinterpret_cast<SHORT*>(*pData + cnt) = nameLength;
        cnt += sizeof(SHORT);

        memcpy(*pData + cnt, sName.GetBuffer(nameLength), nameLength);
        cnt += nameLength;

        (*pData)[cnt++] = objectType.m_nEnemyAlly;
        (*pData)[cnt++] = objectType.m_nGeneral;
        (*pData)[cnt++] = objectType.m_nRace;
        (*pData)[cnt++] = objectType.m_nSubRace;
        (*pData)[cnt++] = objectType.m_nClass;
        (*pData)[cnt++] = objectType.m_nSpecific;
        (*pData)[cnt++] = objectType.m_nGender;
        (*pData)[cnt++] = objectType.m_nAlignment;
        (*pData)[cnt++] = objectType.m_nAvClass;

        *reinterpret_cast<DWORD*>(*pData + cnt) = objectType.m_nClassMask;
        cnt += sizeof(DWORD);

        CGameObject* pInstance;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(objectType.m_nInstance,
                CGameObjectArray::THREAD_ASYNCH,
                &pInstance,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pInstance->m_remotePlayerID;
            cnt += sizeof(PLAYER_ID);

            *reinterpret_cast<LONG*>(*pData + cnt) = pInstance->m_remoteObjectID;
            cnt += sizeof(LONG);

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(objectType.m_nInstance,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        } else {
            *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
            cnt += sizeof(PLAYER_ID);

            *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
            cnt += sizeof(LONG);
        }

        for (int nSpecialCase = 0; nSpecialCase < 5; nSpecialCase++) {
            (*pData)[cnt++] = objectType.m_SpecialCase[nSpecialCase];
        }
    }

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_specificID;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_specificID2;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_specificID3;
    cnt += sizeof(LONG);

    CString sString1;
    sString1 = m_action.GetString1();

    SHORT stringLength = static_cast<SHORT>(sString1.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = stringLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, sString1.GetBuffer(stringLength), stringLength);
    cnt += stringLength;

    CString sString2;
    sString2 = m_action.GetString2();

    stringLength = static_cast<SHORT>(sString2.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = stringLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, sString2.GetBuffer(stringLength), stringLength);
    cnt += stringLength;

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_dest.x;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_action.m_dest.y;
    cnt += sizeof(LONG);

    UTIL_ASSERT(cnt == *dwSize);
}

// 0x501420
BOOL CMessageInsertAction::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    CAIObjectType objectType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);

    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_action.m_actionID = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    for (int index = 0; index < 3; index++) {
        SHORT nameLength = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);

        CString sName(reinterpret_cast<const char*>(pData + cnt), nameLength);
        cnt += nameLength;

        objectType.m_sName = sName;

        objectType.m_nEnemyAlly = pData[cnt++];
        objectType.m_nGeneral = pData[cnt++];
        objectType.m_nRace = pData[cnt++];
        objectType.m_nSubRace = pData[cnt++];
        objectType.m_nClass = pData[cnt++];
        objectType.m_nSpecific = pData[cnt++];
        objectType.m_nGender = pData[cnt++];
        objectType.m_nAlignment = pData[cnt++];
        objectType.m_nAvClass = pData[cnt++];

        objectType.m_nClassMask = *reinterpret_cast<DWORD*>(pData + cnt);
        cnt += sizeof(DWORD);

        PLAYER_ID instancePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
        cnt += sizeof(PLAYER_ID);

        LONG instanceObjectID = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        LONG instance;
        if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(instancePlayerID, instanceObjectID, instance) == TRUE) {
            objectType.m_nInstance = instance;
        } else if (instancePlayerID == 0 && instanceObjectID == CGameObjectArray::INVALID_INDEX) {
            objectType.m_nInstance = CGameObjectArray::INVALID_INDEX;
        } else {
            return FALSE;
        }

        objectType.SetSpecialCase(pData + cnt);
        cnt += 5 * sizeof(BYTE);

        switch (index) {
        case 0:
            m_action.m_actorID.Set(objectType);
            break;
        case 1:
            m_action.m_acteeID.Set(objectType);
            break;
        default:
            m_action.m_acteeID2.Set(objectType);
            break;
        }
    }

    m_action.m_specificID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_action.m_specificID2 = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_action.m_specificID3 = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    SHORT stringLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);
    m_action.SetString1(CString(reinterpret_cast<const char*>(pData + cnt), stringLength));
    cnt += stringLength;

    stringLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);
    m_action.SetString2(CString(reinterpret_cast<const char*>(pData + cnt), stringLength));
    cnt += stringLength;

    m_action.m_dest.x = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_action.m_dest.y = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x501730
void CMessageInsertAction::Run()
{
    CGameAIBase* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pSprite->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pSprite->InsertAction(m_action);
            pSprite->m_interrupt = TRUE;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5A60
CMessageLeaveParty::CMessageLeaveParty(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x40A0D0
SHORT CMessageLeaveParty::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageLeaveParty::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5A80
BYTE CMessageLeaveParty::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_LEAVE_PARTY;
}

// 0x5028E0
void CMessageLeaveParty::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14116
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14139
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14159
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x502A00
BOOL CMessageLeaveParty::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14187
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14210
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x502AA0
void CMessageLeaveParty::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->LeaveParty();
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5B90
CMessagePartyGold::CMessagePartyGold(BOOLEAN bFeedback, BOOLEAN bAdj, LONG gold, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bFeedback = bFeedback;
    m_bAdjustment = bAdj;
    m_gold = gold;
}

// 0x43E170
SHORT CMessagePartyGold::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessagePartyGold::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x465190
BYTE CMessagePartyGold::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PARTY_GOLD;
}

// 0x503040
void CMessagePartyGold::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14529
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = sizeof(LONG)
        + sizeof(BYTE)
        + sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14534
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<LONG*>(*pData + cnt) = m_gold;
    cnt += sizeof(LONG);

    *reinterpret_cast<BYTE*>(*pData + cnt) = m_bAdjustment;
    cnt += sizeof(BYTE);

    *reinterpret_cast<BYTE*>(*pData + cnt) = m_bFeedback;
    cnt += sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14557
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5030E0
BOOL CMessagePartyGold::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14582
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_gold = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_bAdjustment = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    m_bFeedback = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14596
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x503150
void CMessagePartyGold::Run()
{
    if (m_bAdjustment == TRUE) {
        if (m_bFeedback) {
            if (!g_pChitin->cNetwork.GetSessionOpen()
                || g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
                g_pBaldurChitin->GetObjectGame()->FeedBack(CInfGame::FEEDBACK_GOLD,
                    m_gold,
                    TRUE);
            }
        }

        if (m_gold < 0) {
            // NOTE: Unsigned compare.
            if (static_cast<DWORD>(-m_gold) > g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_nPartyGold) {
                g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_nPartyGold = 0;
            } else {
                g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_nPartyGold += m_gold;
            }
        } else {
            g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_nPartyGold += m_gold;
        }
    } else {
        g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_nPartyGold = m_gold;
    }

    CBaldurEngine* pActiveEngine = g_pBaldurChitin->GetActiveEngine();
    if (pActiveEngine != NULL) {
        pActiveEngine->UpdatePartyGoldStatus();
    }
}

// -----------------------------------------------------------------------------

// 0x4F5BC0
CMessagePlaySound::CMessagePlaySound(BYTE soundId, BOOL text, BOOL circle, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_soundId = soundId;
    m_showText = text;
    m_showCircle = circle;
}

// 0x43E170
SHORT CMessagePlaySound::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessagePlaySound::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4A8DE0
BYTE CMessagePlaySound::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PLAY_SOUND;
}

// 0x503210
void CMessagePlaySound::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14673
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BYTE)
            + sizeof(BOOLEAN)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 14694
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BYTE*>(*pData + cnt) = m_soundId;
        cnt += sizeof(BYTE);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_showText == TRUE;
        cnt += sizeof(BOOLEAN);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_showCircle == TRUE;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 14743
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x503360
BOOL CMessagePlaySound::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14773
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_soundId = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    m_showText = *reinterpret_cast<BOOLEAN*>(pData + cnt) == TRUE;
    cnt += sizeof(BOOLEAN);

    m_showCircle = *reinterpret_cast<BOOLEAN*>(pData + cnt) == TRUE;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14822
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x503430
void CMessagePlaySound::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->PlaySound(m_soundId, m_showText, m_showCircle, FALSE);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4A9AD0
CMessagePlaySoundRef::CMessagePlaySoundRef(CResRef cResSound, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_cResSound = cResSound;
    m_nChannel = 14;
    m_bPositioned = TRUE;
}

// 0x4536E0
SHORT CMessagePlaySoundRef::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessagePlaySoundRef::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x48AC70
BYTE CMessagePlaySoundRef::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PLAY_SOUND_REF;
}

// 0x5034E0
void CMessagePlaySoundRef::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    CString sResRef;

    // FIXME: Unused.
    CAIObjectType v1;

    PLAYER_ID remotePlayerID = 0;
    LONG remoteObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14894
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    m_cResSound.CopyToString(sResRef);
    BYTE stringLen = static_cast<BYTE>(sResRef.GetLength());

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(BYTE)
        + stringLen
        + sizeof(BYTE)
        + sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14923
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<BYTE*>(*pData + cnt) = stringLen;
    cnt += sizeof(BYTE);

    memcpy(*pData + cnt, sResRef.GetBuffer(sResRef.GetLength()), sResRef.GetLength());
    cnt += sResRef.GetLength();

    *reinterpret_cast<BYTE*>(*pData + cnt) = m_nChannel;
    cnt += sizeof(BYTE);

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bPositioned;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14956
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5036E0
BOOL CMessagePlaySoundRef::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // FIXME: Unused.
    CString v1;
    CAIObjectType v2;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14993
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    BYTE stringLen = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    m_cResSound = CString(reinterpret_cast<char*>(pData + cnt), stringLen);
    cnt += stringLen;

    // exe 0x503804-0x503808 / 0x50380B-0x503817 store the wire bytes RAW
    // (`mov al,[ebx+ebp]` -> `mov byte ptr [esi+0x14],al`; same for +0x15) --
    // no `== TRUE` fold (emu c5036e0 set2/set3/set5: 0x51/0x55 etc. kept verbatim).
    m_nChannel = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    m_bPositioned = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15034
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x503880
void CMessagePlaySoundRef::Run()
{
    CSound cSound;
    cSound.SetResRef(m_cResSound, TRUE, TRUE);

    if (cSound.m_nLooping == 0) {
        cSound.SetFireForget(TRUE);
    }

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        cSound.SetChannel(m_nChannel,
            reinterpret_cast<DWORD_PTR>(pObject->GetArea()));
        cSound.Play(pObject->GetPos().x,
            pObject->GetPos().y,
            0,
            FALSE);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        cSound.SetChannel(14,
            reinterpret_cast<DWORD_PTR>(g_pBaldurChitin->GetObjectGame()->GetVisibleArea()));
        cSound.Play(FALSE);
    }
}

// -----------------------------------------------------------------------------

// -----------------------------------------------------------------------------

// 0x4F5BF0
CMessage112::CMessage112(CResRef cResSound, LONG x, LONG y, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_cResSound = cResSound;
    m_x = x;
    m_y = y;
    // NOTE: The original leaves m_nChannel uninitialized -- neither this
    // constructor nor the send-site construction in CGameAIBase::PlaySound
    // (0x45ED24-0x45ED39) writes it -- so MarshalMessage sends whatever the
    // allocation happened to hold. Kept, as the binary has it.
}

// 0x4536E0
SHORT CMessage112::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessage112::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// NOTE: 0x45EDD0 is the vtable's GetMsgSubType slot, a 13-byte folded getter
// (`mov al, byte [0x84CF47]; ret`) that is not a function start in the
// exports, so it carries no address marker, as the tree's other folded
// getters whose addresses the export omits.
BYTE CMessage112::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_112;
}

// 0x503AA0
void CMessage112::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // NOTE: The original constructs an unused CAIObjectType local here
    // (0x503AA0-0x503AC0), as several sibling marshals do.
    CResRef res;
    CString name;
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    PLAYER_ID player = 0;
    LONG remoteId = 0xFFFFFFFF;
    CGameObject* pObject;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc == CGameObjectArray::SUCCESS) {
        player = pObject->m_remotePlayerID;
        remoteId = pObject->m_remoteObjectID;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    res = m_cResSound;
    res.CopyToString(name);
    BYTE length = static_cast<BYTE>(name.GetLength());
    *dwSize = name.GetLength() + 0x12;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    (*pData)[cnt++] = length;
    memcpy(*pData + cnt, name.GetBuffer(name.GetLength()), length);
    cnt += length;
    (*pData)[cnt++] = m_nChannel;
    memcpy(*pData + cnt, &m_x, sizeof(m_x));
    cnt += sizeof(m_x);
    memcpy(*pData + cnt, &m_y, sizeof(m_y));
    cnt += sizeof(m_y);
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x503CB0
BOOL CMessage112::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // NOTE: The original constructs an unused CAIObjectType local here, as
    // the sibling decoders do.
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // NOTE: A miss is not fatal: the target becomes INVALID_INDEX and the
    // message is still decoded (the original returns TRUE either way).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) == TRUE) {
        m_targetId = local;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    BYTE length = pData[cnt++];
    CHAR szSound[9] = { 0 };
    // NOTE: The original copies the wire byte (up to 255) into a 9-byte stack
    // buffer and overflows for a name longer than 8; bounded here (P4-10).
    memcpy(szSound, pData + cnt, length > 8 ? 8 : length);
    cnt += length;
    m_cResSound = CString(szSound, length > 8 ? 8 : length);

    m_nChannel = pData[cnt++];
    memcpy(&m_x, pData + cnt, sizeof(m_x));
    cnt += sizeof(m_x);
    memcpy(&m_y, pData + cnt, sizeof(m_y));
    cnt += sizeof(m_y);

    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x503E60
void CMessage112::Run()
{
    CSound cSound;
    cSound.SetResRef(m_cResSound, TRUE, TRUE);

    if (cSound.m_nLooping == 0) {
        cSound.SetFireForget(TRUE);
    }

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        cSound.SetChannel(m_nChannel,
            reinterpret_cast<DWORD_PTR>(pObject->GetArea()));
        cSound.Play(m_x, m_y, 0, FALSE);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        // The target is gone: play unpositioned on the visible area's channel
        // 2, as the original does.
        cSound.SetChannel(2,
            reinterpret_cast<DWORD_PTR>(g_pBaldurChitin->GetObjectGame()->GetVisibleArea()));
        cSound.Play(FALSE);
    }
}

// 0x4F6EF0
CMessage117::CMessage117(const CResRef& sourceRes, const CResRef& spellRes, DWORD level, const CPoint& targetPoint, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_sourceRes = sourceRes;
    m_spellRes = spellRes;
    m_level = level;
    m_target = targetPoint;
}

// 0x4536E0
SHORT CMessage117::GetCommType()
{
    return CMessage::BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessage117::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6FA0
BYTE CMessage117::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_117;
}

// 0x516910
void CMessage117::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32161
    UTIL_ASSERT(pData != NULL && dwSize != NULL);
    CGameObject* object;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &object,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }
    PLAYER_ID player = object->m_remotePlayerID;
    LONG remote = object->m_remoteObjectID;
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
    *dwSize = 36;
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32184
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);
    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remote, sizeof(remote));
    cnt += sizeof(remote);
    memcpy(*pData + cnt, m_sourceRes.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;
    memcpy(*pData + cnt, m_spellRes.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;
    memcpy(*pData + cnt, &m_level, sizeof(m_level));
    cnt += sizeof(m_level);
    memcpy(*pData + cnt, &m_target.x, sizeof(m_target.x));
    cnt += sizeof(m_target.x);
    memcpy(*pData + cnt, &m_target.y, sizeof(m_target.y));
    cnt += sizeof(m_target.y);
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32203
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x516A80
BOOL CMessage117::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32229
    UTIL_ASSERT(pData != NULL);
    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remote, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remote, pData + cnt, sizeof(remote));
    cnt += sizeof(remote);
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player,
            remote, local)
        != TRUE) {
        return FALSE;
    }
    m_targetId = local;
    m_sourceRes = pData + cnt;
    cnt += RESREF_SIZE;
    m_spellRes = pData + cnt;
    cnt += RESREF_SIZE;
    memcpy(&m_level, pData + cnt, sizeof(m_level));
    cnt += sizeof(m_level);
    memcpy(&m_target.x, pData + cnt, sizeof(m_target.x));
    cnt += sizeof(m_target.x);
    memcpy(&m_target.y, pData + cnt, sizeof(m_target.y));
    cnt += sizeof(m_target.y);
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32260
    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x4F5CA0
CMessageRemoveReplies::CMessageRemoveReplies(LONG entryIndex, LONG marker, COLORREF nameColor, const CString& name, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_entryIndex = entryIndex;
    m_marker = marker;
    m_nameColor = nameColor;
    m_name = name;
}

// 0x484570
CMessageRemoveReplies::~CMessageRemoveReplies()
{
}

// 0x43E170
SHORT CMessageRemoveReplies::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageRemoveReplies::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x484540
BYTE CMessageRemoveReplies::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_REMOVE_REPLIES;
}

// 0x504740
void CMessageRemoveReplies::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15506
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        SHORT stringLen = static_cast<SHORT>(m_name.GetLength());

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(SHORT)
            + stringLen
            + sizeof(LONG)
            + sizeof(LONG)
            + sizeof(COLORREF);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 15531
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<SHORT*>(*pData + cnt) = stringLen;
        cnt += sizeof(SHORT);

        memcpy(*pData + cnt, m_name.GetBuffer(stringLen), stringLen);
        cnt += stringLen;

        *reinterpret_cast<LONG*>(*pData + cnt) = m_entryIndex;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_marker;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_nameColor;
        cnt += sizeof(COLORREF);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 15571
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5048E0
BOOL CMessageRemoveReplies::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15599
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        localObjectID = CGameObjectArray::INVALID_INDEX;
    }

    m_targetId = localObjectID;

    SHORT stringLen = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    m_name = CString(reinterpret_cast<char*>(pData + cnt), stringLen);
    cnt += stringLen;

    m_entryIndex = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_marker = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_nameColor = *reinterpret_cast<COLORREF*>(pData + cnt);
    cnt += sizeof(COLORREF);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15641
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x504A00
void CMessageRemoveReplies::Run()
{
    g_pBaldurChitin->m_pEngineWorld->m_internalLoadedDialog.m_dialogEntries[m_entryIndex]->RemoveReplies(m_marker,
        m_nameColor,
        m_name);
}

// -----------------------------------------------------------------------------

// 0x4F5D30
CMessageReputationChange::CMessageReputationChange(SHORT deltaRep, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_deltaRep = deltaRep;
}

// 0x4536E0
SHORT CMessageReputationChange::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageReputationChange::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5D60
BYTE CMessageReputationChange::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_REPUTATION_CHANGE;
}

// 0x504A30
void CMessageReputationChange::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15714
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 15735
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<SHORT*>(*pData + cnt) = m_deltaRep;
        cnt += sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 15758
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x504B60
BOOL CMessageReputationChange::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15786
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // 0x504B60: Find failure skips ONLY the m_targetId store
    // (jne 0x504BC4); m_deltaRep is written unconditionally
    // (mov word ptr [ebx+0xc], cx at 0x504BD3) and the function
    // returns TRUE unconditionally (mov eax, 1 / ret 8 at 0x504BF3 --
    // there is no FALSE path).  Run() never reads m_targetId, so the
    // rep change applies even when the sender sprite is gone.
    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    }

    m_deltaRep = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15806
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x504C00
void CMessageReputationChange::Run()
{
    g_pBaldurChitin->GetBaldurMessage()->m_bInReputationChange = TRUE;
    g_pBaldurChitin->GetObjectGame()->ReputationAdjustment(m_deltaRep, FALSE);
    g_pBaldurChitin->GetBaldurMessage()->m_bInReputationChange = FALSE;
}

// -----------------------------------------------------------------------------

// 0x4534C0
CMessageScreenShake::CMessageScreenShake(WORD duration, CHAR magnitudeX, CHAR magnitudeY, BOOLEAN bOverride, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_duration = duration;
    m_magnitudeX = magnitudeX;
    m_magnitudeY = magnitudeY;
    m_bOverride = bOverride;
}

// 0x43E170
SHORT CMessageScreenShake::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageScreenShake::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453500
BYTE CMessageScreenShake::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SCREENSHAKE;
}

// 0x505020
void CMessageScreenShake::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16043
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = sizeof(WORD)
        + sizeof(CHAR)
        + sizeof(CHAR)
        + sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16051
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<WORD*>(*pData + cnt) = m_duration;
    cnt += sizeof(WORD);

    *reinterpret_cast<CHAR*>(*pData + cnt) = m_magnitudeX;
    cnt += sizeof(CHAR);

    *reinterpret_cast<CHAR*>(*pData + cnt) = m_magnitudeY;
    cnt += sizeof(CHAR);

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bOverride;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16077
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5050C0
BOOL CMessageScreenShake::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16100
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    // 0x5050C0: all four reads are plain pData-relative
    // (mov cx, word ptr [eax + edi] at 0x5050E9 with edi = pData;
    // stores at 0x5050F0 / 0x5050F8 / 0x5050FF / 0x50510D).  The
    // rebuild previously deref'd pData first (*pData + cnt), reading
    // a WORD at address (first payload byte + 3) -- a wild near-null
    // read on any screen-shake message.
    m_duration = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    m_magnitudeX = *reinterpret_cast<CHAR*>(pData + cnt);
    cnt += sizeof(CHAR);

    m_magnitudeY = *reinterpret_cast<CHAR*>(pData + cnt);
    cnt += sizeof(CHAR);

    m_bOverride = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16117
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x505140
void CMessageScreenShake::Run()
{
    if (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_bAllScreenShake) {
        if (m_bOverride
            || !g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->GetInfinity()->m_bScreenShake) {
            g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->GetInfinity()->SetScreenShake(TRUE,
                m_duration,
                CPoint(m_magnitudeX, m_magnitudeY));
        }
    }
}

// -----------------------------------------------------------------------------

// 0x4F5D70
CMessageSetActive::CMessageSetActive(BOOL active, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_active = active;
}

// 0x453510
SHORT CMessageSetActive::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetActive::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453520
BYTE CMessageSetActive::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_ACTIVE;
}

// 0x5051C0
void CMessageSetActive::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16189
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BOOL);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 16210
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOL*>(*pData + cnt) = m_active;
        cnt += sizeof(BOOL);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 16233
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5052F0
BOOL CMessageSetActive::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16261
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_active = *reinterpret_cast<BOOL*>(pData + cnt);
    cnt += sizeof(BOOL);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16287
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x5053A0
void CMessageSetActive::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
            pSprite->m_activeAI = m_active;
        } else if (pObject->GetObjectType() == CGameObject::TYPE_STATIC) {
            CGameStatic* pStatic = static_cast<CGameStatic*>(pObject);
            if (m_active) {
                pStatic->m_header.m_dwFlags |= 0x1;
            } else {
                pStatic->m_header.m_dwFlags &= ~0x1;
            }
        } else if (pObject->GetObjectType() == CGameObject::TYPE_SOUND) {
            CGameSound* pSound = static_cast<CGameSound*>(pObject);
            pSound->SetActive(m_active);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5D90
CMessageSetAISpeed::CMessageSetAISpeed(BYTE speed, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_nAISpeed = speed;
}

// 0x453510
SHORT CMessageSetAISpeed::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetAISpeed::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5DB0
BYTE CMessageSetAISpeed::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_AISPEED;
}

// 0x505490
void CMessageSetAISpeed::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16389
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BYTE);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 16410
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BYTE*>(*pData + cnt) = m_nAISpeed;
        cnt += sizeof(BYTE);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 16433
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5055C0
BOOL CMessageSetAISpeed::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16461
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_nAISpeed = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16487
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x505660
void CMessageSetAISpeed::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_AISpeed = m_nAISpeed;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5DC0
CMessageSetCommandPause::CMessageSetCommandPause(SHORT pause, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_commandPause = pause;
}

// 0x40A0D0
SHORT CMessageSetCommandPause::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageSetCommandPause::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x485A00
BYTE CMessageSetCommandPause::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_COMMAND_PAUSE;
}

// 0x505700
void CMessageSetCommandPause::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16559
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 16580
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<SHORT*>(*pData + cnt) = m_commandPause;
        cnt += sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 16603
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x505830
BOOL CMessageSetCommandPause::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16631
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_commandPause = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16657
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x5058E0
void CMessageSetCommandPause::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_nCommandPause = m_commandPause;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5EB0
CMessageSetDialogWait::CMessageSetDialogWait(LONG wait, LONG waitTarget, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_wait = wait;
    m_waitTarget = waitTarget;
}

// 0x40A0D0
SHORT CMessageSetDialogWait::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageSetDialogWait::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x485A10
BYTE CMessageSetDialogWait::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_DIALOG_WAIT;
}

// 0x506000
void CMessageSetDialogWait::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    PLAYER_ID player;
    LONG remoteId;
    CGameObject* pObject;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }
    player = pObject->m_remotePlayerID;
    remoteId = pObject->m_remoteObjectID;
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = 0x14;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    memcpy(*pData + cnt, &m_wait, sizeof(m_wait));
    cnt += sizeof(m_wait);

    // The sprite the wait applies to, as a remote pair, or (0, 0xFFFFFFFF).
    PLAYER_ID waitPlayer = 0;
    LONG waitRemoteId = 0xFFFFFFFF;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_waitTarget,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc == CGameObjectArray::SUCCESS) {
        waitPlayer = pObject->m_remotePlayerID;
        waitRemoteId = pObject->m_remoteObjectID;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_waitTarget,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
    memcpy(*pData + cnt, &waitPlayer, sizeof(waitPlayer));
    cnt += sizeof(waitPlayer);
    memcpy(*pData + cnt, &waitRemoteId, sizeof(waitRemoteId));
    cnt += sizeof(waitRemoteId);

    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5061D0
BOOL CMessageSetDialogWait::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // Unlike its sibling resref message, an unresolved target rejects the
    // whole message (0x5061F0-0x506205).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) != TRUE) {
        return FALSE;
    }
    m_targetId = local;

    memcpy(&m_wait, pData + cnt, sizeof(m_wait));
    cnt += sizeof(m_wait);

    PLAYER_ID waitPlayer;
    LONG waitRemoteId;
    memcpy(&waitPlayer, pData + cnt, sizeof(waitPlayer));
    memcpy(&waitRemoteId, pData + cnt + 4, sizeof(waitRemoteId));
    cnt += 8;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(waitPlayer, waitRemoteId, local) == TRUE) {
        m_waitTarget = local;
    } else if (waitRemoteId == static_cast<LONG>(0xFFFFFFFF) && waitPlayer == 0) {
        m_waitTarget = CGameObjectArray::INVALID_INDEX;
    } else {
        // NOTE: An unresolved wait-target pair rejects the whole message
        // (0x50620D-0x506226).
        return FALSE;
    }

    UTIL_ASSERT(dwSize == cnt);
    return TRUE;
}

// 0x5062C0
void CMessageSetDialogWait::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_dialogWait = m_wait;
            pSprite->m_dialogWaitTarget = m_waitTarget;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// FIXME: `face` should be reference.
//
// 0x4F5EE0
CMessageSetDirection::CMessageSetDirection(CPoint face, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_face = face;
}

// 0x453510
SHORT CMessageSetDirection::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetDirection::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5F10
BYTE CMessageSetDirection::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_DIRECTION;
}

// 0x506370
void CMessageSetDirection::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17333
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(LONG)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 17353
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_face.x;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_face.y;
        cnt += sizeof(LONG);

        // NOTE: Missing trailing guard.
    } else {
        *dwSize = 0;
    }
}

// 0x506490
BOOL CMessageSetDirection::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C17408Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16631
    UTIL_ASSERT(pData != NULL &&
                dwSize == CNetwork::SPEC_MSG_HEADER_LENGTH +
                              sizeof(PLAYER_ID) + 3 * sizeof(LONG));

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // NOTE: Other functions set additional properties after validating
    // target.

    m_face.x = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_face.y = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x506530
void CMessageSetDirection::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->SetDirection(m_face);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x47D7B0
CMessageSetDrawPoly::CMessageSetDrawPoly(SHORT time, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_time = time;
}

// 0x4536E0
SHORT CMessageSetDrawPoly::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageSetDrawPoly::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x47D7E0
BYTE CMessageSetDrawPoly::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_DRAW_POLY;
}

// 0x5065D0
void CMessageSetDrawPoly::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17503
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 17524
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<SHORT*>(*pData + cnt) = m_time;
        cnt += sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 17547
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x506700
BOOL CMessageSetDrawPoly::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17575
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_time = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17601
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x5067B0
void CMessageSetDrawPoly::Run()
{
    CGameAIBase* pAIBase;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pAIBase),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        g_pBaldurChitin->GetBaldurMessage()->m_bInMessageSetDrawPoly = TRUE;

        if (pAIBase->GetObjectType() == CGameObject::TYPE_DOOR) {
            static_cast<CGameDoor*>(pAIBase)->SetDrawPoly(m_time);
        } else if (pAIBase->GetObjectType() == CGameObject::TYPE_TRIGGER) {
            static_cast<CGameTrigger*>(pAIBase)->SetDrawPoly(m_time);
        } else if (pAIBase->GetObjectType() == CGameObject::TYPE_CONTAINER) {
            static_cast<CGameContainer*>(pAIBase)->SetDrawPoly(m_time);
        }

        g_pBaldurChitin->GetBaldurMessage()->m_bInMessageSetDrawPoly = FALSE;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5F20
CMessageSetForceActionPick::CMessageSetForceActionPick(BOOLEAN forceActionPick, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_forceActionPick = forceActionPick;
}

// 0x40A0D0
SHORT CMessageSetForceActionPick::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageSetForceActionPick::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x466F70
BYTE CMessageSetForceActionPick::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_FORCE_ACTION_PICK;
}

// 0x5068C0
void CMessageSetForceActionPick::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17683
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 17704
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_forceActionPick;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 17727
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5069F0
BOOL CMessageSetForceActionPick::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17755
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_forceActionPick = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17781
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x506A90
void CMessageSetForceActionPick::Run()
{
    CGameAIBase* pAIBase;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pAIBase),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pAIBase->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pAIBase->m_forceActionPick = m_forceActionPick;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5F40
CMessageSetHappiness::CMessageSetHappiness(SHORT happiness, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_happiness = happiness;
}

// 0x40A0D0
SHORT CMessageSetHappiness::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageSetHappiness::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5F70
BYTE CMessageSetHappiness::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_HAPPINESS;
}

// 0x506B40
void CMessageSetHappiness::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18858
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 17879
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<SHORT*>(*pData + cnt) = m_happiness;
        cnt += sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 17902
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x506C70
BOOL CMessageSetHappiness::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17930
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_happiness = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 17956
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x506D20
void CMessageSetHappiness::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_nHappiness = m_happiness;
            pSprite->m_bHappinessChanged = TRUE;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5F80
CMessageSetInCutScene::CMessageSetInCutScene(BOOL status, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_status = status;
}

// 0x40A0D0
SHORT CMessageSetInCutScene::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageSetInCutScene::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x463300
BYTE CMessageSetInCutScene::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_IN_CUT_SCENE;
}

// 0x506DD0
void CMessageSetInCutScene::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18026
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BOOL);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 18047
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOL*>(*pData + cnt) = m_status;
        cnt += sizeof(BOOL);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 18070
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x506F00
BOOL CMessageSetInCutScene::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18098
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_status = *reinterpret_cast<BOOL*>(pData + cnt);
    cnt += sizeof(BOOL);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18124
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x506FB0
void CMessageSetInCutScene::Run()
{
    CGameAIBase* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pSprite->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pSprite->m_inCutScene = m_status;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5FA0
CMessageSetLastAttacker::CMessageSetLastAttacker(const CAIObjectType& lAttacker, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_lAttacker.Set(lAttacker);
}

// 0x4F6060
CMessageSetLastAttacker::~CMessageSetLastAttacker()
{
}

// 0x453510
SHORT CMessageSetLastAttacker::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetLastAttacker::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6030
BYTE CMessageSetLastAttacker::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_LAST_ATTACKER;
}

// 0x507050
void CMessageSetLastAttacker::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18202
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pTarget;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pTarget->m_remotePlayerID;
    LONG remoteObjectID = pTarget->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);
    *dwSize += static_cast<DWORD>(m_lAttacker.GetName().GetLength()) + sizeof(SHORT);
    *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18231
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    CString sName;
    sName = m_lAttacker.GetName();

    SHORT nameLength = static_cast<SHORT>(sName.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = nameLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, sName.GetBuffer(nameLength), nameLength);
    cnt += nameLength;

    (*pData)[cnt++] = m_lAttacker.m_nEnemyAlly;
    (*pData)[cnt++] = m_lAttacker.m_nGeneral;
    (*pData)[cnt++] = m_lAttacker.m_nRace;
    (*pData)[cnt++] = m_lAttacker.m_nSubRace;
    (*pData)[cnt++] = m_lAttacker.m_nClass;
    (*pData)[cnt++] = m_lAttacker.m_nSpecific;
    (*pData)[cnt++] = m_lAttacker.m_nGender;
    (*pData)[cnt++] = m_lAttacker.m_nAlignment;
    (*pData)[cnt++] = m_lAttacker.m_nAvClass;

    *reinterpret_cast<DWORD*>(*pData + cnt) = m_lAttacker.m_nClassMask;
    cnt += sizeof(DWORD);

    CGameObject* pInstance;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_lAttacker.m_nInstance,
            CGameObjectArray::THREAD_ASYNCH,
            &pInstance,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pInstance->m_remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = pInstance->m_remoteObjectID;
        cnt += sizeof(LONG);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_lAttacker.m_nInstance,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
        cnt += sizeof(LONG);
    }

    for (int nSpecialCase = 0; nSpecialCase < 5; nSpecialCase++) {
        // __FILE__: .\Include\CAIObjectType.h
        // __LINE__: 652
        UTIL_ASSERT_MSG(nSpecialCase < 5, "You suck.");
        (*pData)[cnt++] = m_lAttacker.m_SpecialCase[nSpecialCase];
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18334
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5073C0
BOOL CMessageSetLastAttacker::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18368
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    SHORT nameLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    CString sName(reinterpret_cast<const char*>(pData + cnt), nameLength);
    cnt += nameLength;

    m_lAttacker.m_sName = sName;

    m_lAttacker.m_nEnemyAlly = pData[cnt++];
    m_lAttacker.m_nGeneral = pData[cnt++];
    m_lAttacker.m_nRace = pData[cnt++];
    m_lAttacker.m_nSubRace = pData[cnt++];
    m_lAttacker.m_nClass = pData[cnt++];
    m_lAttacker.m_nSpecific = pData[cnt++];
    m_lAttacker.m_nGender = pData[cnt++];
    m_lAttacker.m_nAlignment = pData[cnt++];
    m_lAttacker.m_nAvClass = pData[cnt++];

    m_lAttacker.m_nClassMask = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    PLAYER_ID instancePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG instanceObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG instance;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(instancePlayerID, instanceObjectID, instance) == TRUE) {
        m_lAttacker.m_nInstance = instance;
    } else if (instancePlayerID == 0 && instanceObjectID == CGameObjectArray::INVALID_INDEX) {
        m_lAttacker.m_nInstance = CGameObjectArray::INVALID_INDEX;
    } else {
        return FALSE;
    }

    m_lAttacker.SetSpecialCase(pData + cnt);
    cnt += 5 * sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18473
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x5075A0
void CMessageSetLastAttacker::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_lAttacker.Set(m_lAttacker);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x45B780
CMessageSetLastObject::CMessageSetLastObject(const CAIObjectType& lAttacker, WORD type, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_lAttacker.Set(lAttacker);
    m_type = type;
}

// 0x45B840
CMessageSetLastObject::~CMessageSetLastObject()
{
}

// 0x40A0D0
SHORT CMessageSetLastObject::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageSetLastObject::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x45B810
BYTE CMessageSetLastObject::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_LAST_OBJECT;
}

// 0x507640
void CMessageSetLastObject::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18553
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pTarget;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pTarget->m_remotePlayerID;
    LONG remoteObjectID = pTarget->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);
    *dwSize += static_cast<DWORD>(m_lAttacker.GetName().GetLength()) + sizeof(SHORT);
    *dwSize += 8 * sizeof(BYTE)
        + sizeof(WORD)
        + sizeof(BYTE)
        + sizeof(DWORD)
        + sizeof(PLAYER_ID)
        + sizeof(LONG)
        + 5 * sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18584
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    CString sName;
    sName = m_lAttacker.GetName();

    SHORT nameLength = static_cast<SHORT>(sName.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = nameLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, sName.GetBuffer(nameLength), nameLength);
    cnt += nameLength;

    (*pData)[cnt++] = m_lAttacker.m_nEnemyAlly;
    (*pData)[cnt++] = m_lAttacker.m_nGeneral;
    (*pData)[cnt++] = m_lAttacker.m_nRace;
    (*pData)[cnt++] = m_lAttacker.m_nSubRace;
    (*pData)[cnt++] = m_lAttacker.m_nClass;
    (*pData)[cnt++] = m_lAttacker.m_nSpecific;
    (*pData)[cnt++] = m_lAttacker.m_nGender;
    (*pData)[cnt++] = m_lAttacker.m_nAlignment;

    *reinterpret_cast<WORD*>(*pData + cnt) = m_type;
    cnt += sizeof(WORD);

    (*pData)[cnt++] = m_lAttacker.m_nAvClass;

    *reinterpret_cast<DWORD*>(*pData + cnt) = m_lAttacker.m_nClassMask;
    cnt += sizeof(DWORD);

    CGameObject* pInstance;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_lAttacker.m_nInstance,
            CGameObjectArray::THREAD_ASYNCH,
            &pInstance,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pInstance->m_remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = pInstance->m_remoteObjectID;
        cnt += sizeof(LONG);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_lAttacker.m_nInstance,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
        cnt += sizeof(LONG);
    }

    for (int nSpecialCase = 0; nSpecialCase < 5; nSpecialCase++) {
        // __FILE__: .\Include\CAIObjectType.h
        // __LINE__: 652
        UTIL_ASSERT_MSG(nSpecialCase < 5, "You suck.");
        (*pData)[cnt++] = m_lAttacker.m_SpecialCase[nSpecialCase];
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18690
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5079B0
BOOL CMessageSetLastObject::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18724
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    SHORT nameLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    CString sName(reinterpret_cast<const char*>(pData + cnt), nameLength);
    cnt += nameLength;

    m_lAttacker.m_sName = sName;

    m_lAttacker.m_nEnemyAlly = pData[cnt++];
    m_lAttacker.m_nGeneral = pData[cnt++];
    m_lAttacker.m_nRace = pData[cnt++];
    m_lAttacker.m_nSubRace = pData[cnt++];
    m_lAttacker.m_nClass = pData[cnt++];
    m_lAttacker.m_nSpecific = pData[cnt++];
    m_lAttacker.m_nGender = pData[cnt++];
    m_lAttacker.m_nAlignment = pData[cnt++];
    m_lAttacker.m_nAvClass = pData[cnt++];

    m_lAttacker.m_nClassMask = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    m_type = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    PLAYER_ID instancePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG instanceObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG instance;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(instancePlayerID, instanceObjectID, instance) == TRUE) {
        m_lAttacker.m_nInstance = instance;
    } else if (instancePlayerID == 0 && instanceObjectID == CGameObjectArray::INVALID_INDEX) {
        m_lAttacker.m_nInstance = CGameObjectArray::INVALID_INDEX;
    } else {
        m_lAttacker.m_nInstance = CGameObjectArray::INVALID_INDEX;
        return FALSE;
    }

    m_lAttacker.SetSpecialCase(pData + cnt);
    cnt += 5 * sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18835
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x507BA0
void CMessageSetLastObject::Run()
{
    CGameAIBase* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pSprite->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            switch (m_type) {
            case 2:
                pSprite->m_lAttacker.Set(m_lAttacker);
                break;
            case 3:
                pSprite->m_lHelp.Set(m_lAttacker);
                break;
            case 6:
                pSprite->m_lOrderedBy.Set(m_lAttacker);
                break;
            case 7:
                pSprite->m_lTalkedTo.Set(m_lAttacker);
                break;
            case 32:
                pSprite->m_lHitter.Set(m_lAttacker);
                break;
            case 47:
                pSprite->m_lHeard.Set(m_lAttacker);
                break;
            case 16412:
                pSprite->m_lSeen.Set(m_lAttacker);
                break;
            default:
                pSprite->m_lTrigger.Set(m_lAttacker);
                break;
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F60B0
CMessageSetNumTimesTalkedTo::CMessageSetNumTimesTalkedTo(LONG times, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_nNumTimesTalkedTo = times;
}

// 0x43E170
SHORT CMessageSetNumTimesTalkedTo::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageSetNumTimesTalkedTo::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F60D0
BYTE CMessageSetNumTimesTalkedTo::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_NUM_TIMES_TALKED_TO;
}

// 0x507CF0
void CMessageSetNumTimesTalkedTo::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 18936
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 18957
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_nNumTimesTalkedTo;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 18980
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x507E20
BOOL CMessageSetNumTimesTalkedTo::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19008
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_nNumTimesTalkedTo = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19034
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x507ED0
void CMessageSetNumTimesTalkedTo::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_nNumberOfTimesTalkedTo = m_nNumTimesTalkedTo;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x507F70
CMessageSetPath::CMessageSetPath(LONG position, LONG* pPath, SHORT nPath, SHORT currPath, CPoint currDest, LONG caller, LONG target)
    : CMessage(caller, target)
{
    CResRef areaResRef;
    CString sAreaString;

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(target,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetArea() != NULL) {
            areaResRef = pObject->GetArea()->m_resRef;
            areaResRef.CopyToString(sAreaString);
        } else {
            sAreaString = "NO_AREA";
        }
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(target,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        sAreaString = "NO_AREA";
    }

    m_currDest = currDest;
    m_sAreaString = sAreaString;
    m_position = position;
    if (nPath > 0) {
        m_currPath = currPath;
        m_pPath = new LONG[nPath];
        memcpy(m_pPath, pPath, sizeof(LONG) * nPath);
        m_nPath = nPath;
    } else {
        m_currPath = 0;
        m_pPath = NULL;
        m_nPath = 0;
    }
}

// 0x4F60E0
CMessageSetPath::~CMessageSetPath()
{
    if (m_pPath != NULL) {
        delete[] m_pPath;
    }
}

// 0x453510
SHORT CMessageSetPath::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetPath::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6140
BYTE CMessageSetPath::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_PATH;
}

// 0x508120
void CMessageSetPath::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19169
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;
    BYTE nAreaLength = static_cast<BYTE>(m_sAreaString.GetLength());

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(BYTE)
        + nAreaLength
        + sizeof(LONG)
        + sizeof(SHORT)
        + sizeof(SHORT)
        + sizeof(LONG)
        + sizeof(LONG);
    *dwSize += sizeof(LONG) * m_nPath;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19198
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<BYTE*>(*pData + cnt) = nAreaLength;
    cnt += sizeof(BYTE);

    memcpy(*pData + cnt, static_cast<LPCTSTR>(m_sAreaString), nAreaLength);
    cnt += nAreaLength;

    *reinterpret_cast<LONG*>(*pData + cnt) = m_position;
    cnt += sizeof(LONG);

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_nPath;
    cnt += sizeof(SHORT);

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_currPath;
    cnt += sizeof(SHORT);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_currDest.x;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_currDest.y;
    cnt += sizeof(LONG);

    if (m_nPath > 0) {
        memcpy(*pData + cnt, m_pPath, sizeof(LONG) * m_nPath);
        cnt += sizeof(LONG) * m_nPath;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19244
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x508320
BOOL CMessageSetPath::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // NOTE: Unlike most of the sibling decoders, an unresolved target is
    // fatal here: the original returns FALSE without touching the message
    // (0x50838C).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) != TRUE) {
        return FALSE;
    }
    m_targetId = local;

    BYTE length = pData[cnt++];
    CHAR szArea[9] = { 0 };
    // NOTE: The original copies the wire byte (up to 255) into a 9-byte stack
    // buffer and overflows for a name longer than 8; bounded here (P4-10).
    memcpy(szArea, pData + cnt, length > 8 ? 8 : length);
    cnt += length;
    m_sAreaString = CString(szArea, length > 8 ? 8 : length);

    memcpy(&m_position, pData + cnt, sizeof(m_position));
    cnt += sizeof(m_position);
    memcpy(&m_nPath, pData + cnt, sizeof(m_nPath));
    cnt += sizeof(m_nPath);
    memcpy(&m_currPath, pData + cnt, sizeof(m_currPath));
    cnt += sizeof(m_currPath);
    memcpy(&m_currDest.x, pData + cnt, sizeof(LONG));
    cnt += sizeof(LONG);
    memcpy(&m_currDest.y, pData + cnt, sizeof(LONG));
    cnt += sizeof(LONG);

    if (m_nPath < 1) {
        m_pPath = NULL;
    } else {
        m_pPath = new LONG[m_nPath];
        memcpy(m_pPath, pData + cnt, sizeof(LONG) * m_nPath);
        cnt += sizeof(LONG) * m_nPath;
    }

    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x5084C0
void CMessageSetPath::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE
        && pSprite->GetArea() != NULL
        && g_pBaldurChitin->GetObjectGame()->GetArea(m_sAreaString) == pSprite->GetArea()) {
        POINT pt;
        CPathSearch::PositionToPoint(m_position, &pt);

        CPoint pos = pSprite->GetPos();
        BOOL bOnPath = TRUE;
        if (pos.x / CPathSearch::GRID_SQUARE_SIZEX != pt.x || pos.y / CPathSearch::GRID_SQUARE_SIZEY != pt.y) {
            // A sprite that is no longer where its path starts is moved
            // there only in a session; alone, the path is dropped.
            if (!g_pChitin->cNetwork.m_bConnectionEstablished) {
                bOnPath = FALSE;
            } else {
                pSprite->JumpToPoint(CPoint(pt.x * CPathSearch::GRID_SQUARE_SIZEX, pt.y * CPathSearch::GRID_SQUARE_SIZEY), FALSE);
            }
        }

        if (bOnPath) {
            pSprite->SetPath(m_pPath, m_nPath);
            pSprite->m_currPath = m_currPath;
            pSprite->InitializeWalkingSound();
            m_pPath = NULL;
        }
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// -----------------------------------------------------------------------------

// 0x453530
CMessageSetSequence::CMessageSetSequence(BYTE sequence, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_sequence = sequence;
}

// 0x453510
SHORT CMessageSetSequence::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetSequence::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453550
BYTE CMessageSetSequence::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_SEQUENCE;
}

// 0x5086D0
void CMessageSetSequence::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19503
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BYTE);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 19523
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BYTE*>(*pData + cnt) = m_sequence;
        cnt += sizeof(BYTE);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 19546
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x508800
BOOL CMessageSetSequence::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19574
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // NOTE: Stored before the lookup, as the original (0x50883C).
    m_sequence = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19600
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x5088A0
void CMessageSetSequence::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);

            // NOTE: Uninline.
            if (pSprite->GetAnimation()->GetAnimationId() != 0xEC0B) {
                pSprite->CheckSequence(m_sequence);
            }

            pSprite->SetSequence(m_sequence);

            // NOTE: Uninline.
            if (pSprite->InControl()) {
                pSprite->m_bSendSpriteUpdate = TRUE;
            }
        } else if (pObject->GetObjectType() == CGameObject::TYPE_STATIC) {
            CGameStatic* pStatic = static_cast<CGameStatic*>(pObject);
            pStatic->m_vidCell.SequenceSet(m_sequence);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6170
CMessage51::CMessage51(LONG caller, LONG target)
    : CMessage(caller, target)
{
    // NOTE: The exe leaves m_ptTarget uninitialized; every path that reads it
    // sets it first (UnmarshalMessage writes both arms, Run only follows a
    // successful unmarshal). The port's CPoint default constructor zeroes it.
    m_pSearchRequest = NULL;
    m_frontList = CSearchRequest::LIST_FRONT;
}

// The vtable 0x84D2B8 getters: 0x453510 (identical-code fold of every
// GetCommType returning BROADCAST), 0x40A0E0 (MSG_TYPE_CMESSAGE) and
// 0x4F61A0 (subtype 51). 0x4F61A0 is not a function start in the exports
// (a 13-byte folded `mov al, byte [0x84CF0A]; ret`), so it carries no address
// marker, as the tree's other folded getters whose addresses the export
// omits.
SHORT CMessage51::GetCommType()
{
    return BROADCAST;
}

BYTE CMessage51::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

BYTE CMessage51::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_51;
}

// 0x509100
void CMessage51::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    // The exe constructs the local CString before the share loop and
    // destructs it at the shared epilogue on EVERY exit, including the
    // miss return (ctor at 0x50911c..0x50912a; miss arm 0x5091bf jumps to
    // the epilogue 0x509706 whose 0x509712 calls CString_Destruct).
    CString sArea;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID player = pObject->m_remotePlayerID;
    LONG remoteId = pObject->m_remoteObjectID;

    CSearchRequest* pRequest = m_pSearchRequest;
    BYTE nAreaLength = 0;
    if (pRequest != NULL) {
        pObject->m_pArea->m_resRef.CopyToString(sArea);
        nAreaLength = static_cast<BYTE>(sArea.GetLength());
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    if (pRequest == NULL) {
        *dwSize = 0x12;
    } else {
        // NOTE: The exe computes 0x54 + len + 8 * (party + targets + points)
        // here (0x509228) but writes one byte more: its area name starts after
        // the two bytes at 0x12/0x13, so the bytes run to 0x55. Its closing
        // UTIL_ASSERT (0x5096E1) would therefore fire. Nothing in IWD2
        // constructs this class for sending (0x4EE020 is its only
        // construction site), so that arm is dead in the game; ours reports
        // the count it writes, so the closing assert holds and the codec can
        // be tested. The bytes are the exe's.
        *dwSize = nAreaLength + 0x55
            + 8 * (pRequest->m_nPartyIds + pRequest->m_nTargetIds + pRequest->m_nTargetPoints);
    }

    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    (*pData)[cnt++] = m_frontList;
    (*pData)[cnt++] = pRequest != NULL ? 1 : 0;

    if (pRequest == NULL) {
        memcpy(*pData + cnt, &m_ptTarget.x, sizeof(m_ptTarget.x));
        cnt += sizeof(m_ptTarget.x);
        memcpy(*pData + cnt, &m_ptTarget.y, sizeof(m_ptTarget.y));
        cnt += sizeof(m_ptTarget.y);
    } else {
        (*pData)[cnt++] = pRequest->m_sourceSide;
        (*pData)[cnt++] = pRequest->m_nPartyIds;
        (*pData)[cnt++] = pRequest->m_nTargetIds;
        (*pData)[cnt++] = pRequest->m_nTargetPoints;
        memcpy(*pData + cnt, &pRequest->m_removeSelf, sizeof(pRequest->m_removeSelf));
        cnt += sizeof(pRequest->m_removeSelf);
        (*pData)[cnt++] = pRequest->m_frontList;
        (*pData)[cnt++] = nAreaLength;
        memcpy(*pData + cnt, sArea.GetBuffer(sArea.GetLength()), nAreaLength);
        cnt += nAreaLength;
        memcpy(*pData + cnt, pRequest->m_terrainTable, sizeof(pRequest->m_terrainTable));
        cnt += sizeof(pRequest->m_terrainTable);
        memcpy(*pData + cnt, &pRequest->m_pathSmooth, sizeof(pRequest->m_pathSmooth));
        cnt += sizeof(pRequest->m_pathSmooth);
        memcpy(*pData + cnt, &pRequest->m_collisionSearch, sizeof(pRequest->m_collisionSearch));
        cnt += sizeof(pRequest->m_collisionSearch);
        (*pData)[cnt++] = pRequest->m_collisionDelay;
        memcpy(*pData + cnt, &pRequest->m_exclusiveTargetPoints, sizeof(pRequest->m_exclusiveTargetPoints));
        cnt += sizeof(pRequest->m_exclusiveTargetPoints);

        // One object id as the pair the wire carries: its remote player and
        // remote object ids, or (0, 0xFFFFFFFF) for an unknown id.
        auto writePair = [&](LONG id, LONG releaseId) {
            PLAYER_ID pairPlayer = 0;
            LONG pairObject = 0xFFFFFFFF;
            CGameObject* pPairObject;
            BYTE pairRc;
            do {
                pairRc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(id,
                    CGameObjectArray::THREAD_ASYNCH,
                    &pPairObject,
                    INFINITE);
            } while (pairRc == CGameObjectArray::SHARED || pairRc == CGameObjectArray::DENIED);
            if (pairRc == CGameObjectArray::SUCCESS) {
                pairPlayer = pPairObject->m_remotePlayerID;
                pairObject = pPairObject->m_remoteObjectID;
                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(releaseId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            }
            memcpy(*pData + cnt, &pairPlayer, sizeof(pairPlayer));
            cnt += sizeof(pairPlayer);
            memcpy(*pData + cnt, &pairObject, sizeof(pairObject));
            cnt += sizeof(pairObject);
        };

        // NOTE: The exe shares the request's source id but releases the
        // message's m_sourceId here (0x5093A8 shares request+0x2C, 0x509405
        // releases this+8); kept verbatim, so the request's share leaks and
        // the message's id, never shared, is what the array is asked to
        // release -- a defect of the dead Marshal arm.
        writePair(pRequest->m_sourceId, m_sourceId);

        memcpy(*pData + cnt, &pRequest->m_sourcePt.x, sizeof(pRequest->m_sourcePt.x));
        cnt += sizeof(pRequest->m_sourcePt.x);
        memcpy(*pData + cnt, &pRequest->m_sourcePt.y, sizeof(pRequest->m_sourcePt.y));
        cnt += sizeof(pRequest->m_sourcePt.y);

        for (BYTE index = 0; index < pRequest->m_nPartyIds; index++) {
            writePair(pRequest->m_partyIds[index], pRequest->m_partyIds[index]);
        }

        for (BYTE index = 0; index < pRequest->m_nTargetIds; index++) {
            writePair(pRequest->m_targetIds[index], pRequest->m_targetIds[index]);
        }

        for (BYTE index = 0; index < pRequest->m_nTargetPoints; index++) {
            memcpy(*pData + cnt, &pRequest->m_targetPoints[index].x, sizeof(LONG));
            cnt += sizeof(LONG);
            memcpy(*pData + cnt, &pRequest->m_targetPoints[index].y, sizeof(LONG));
            cnt += sizeof(LONG);
        }

        memcpy(*pData + cnt, &pRequest->m_minNodes, sizeof(LONG));
        cnt += sizeof(LONG);
        memcpy(*pData + cnt, &pRequest->m_maxNodes, sizeof(LONG));
        cnt += sizeof(LONG);
        memcpy(*pData + cnt, &pRequest->m_minNodesBack, sizeof(LONG));
        cnt += sizeof(LONG);
        memcpy(*pData + cnt, &pRequest->m_maxNodesBack, sizeof(LONG));
        cnt += sizeof(LONG);
        memcpy(*pData + cnt, &pRequest->m_bBump, sizeof(pRequest->m_bBump));
        cnt += sizeof(pRequest->m_bBump);
    }

    UTIL_ASSERT(cnt == *dwSize);
}

// 0x509730
BOOL CMessage51::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);

    PLAYER_ID player;
    LONG remoteId;
    memcpy(&player, pData + CNetwork::SPEC_MSG_HEADER_LENGTH, sizeof(player));
    memcpy(&remoteId, pData + CNetwork::SPEC_MSG_HEADER_LENGTH + 4, sizeof(remoteId));
    m_frontList = pData[0xB];
    BOOLEAN bSearchRequest = pData[0xC];

    LONG local;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) != TRUE) {
        return FALSE;
    }
    m_targetId = local;

    if (!bSearchRequest) {
        memcpy(&m_ptTarget.x, pData + 0xD, sizeof(m_ptTarget.x));
        memcpy(&m_ptTarget.y, pData + 0x11, sizeof(m_ptTarget.y));
        return TRUE;
    }

    CSearchRequest* pRequest = new CSearchRequest();
    m_pSearchRequest = pRequest;
    pRequest->m_sourceSide = pData[0xD];
    pRequest->m_nPartyIds = pData[0xE];
    pRequest->m_nTargetIds = pData[0xF];
    pRequest->m_nTargetPoints = pData[0x10];
    memcpy(&pRequest->m_removeSelf, pData + 0x11, sizeof(pRequest->m_removeSelf));
    pRequest->m_frontList = pData[0x15];

    BYTE nAreaLength = pData[0x16];
    CHAR szArea[9] = { 0 };
    // NOTE: The original copies nAreaLength bytes into this 9-byte stack
    // buffer and overflows for a name longer than 8 (0x5098C1); bounded here
    // (P4-10). The offsets below still use the wire byte, as the exe does.
    memcpy(szArea, pData + 0x17, nAreaLength > 8 ? 8 : nAreaLength);
    CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(CString(szArea));

    // NOTE: The original adds the member offset even to a NULL area pointer
    // (0x5098B6); the same value without the null-pointer arithmetic.
    pRequest->m_searchBitmap = pArea != NULL
        ? &pArea->m_search
        : reinterpret_cast<CSearchBitmap*>(0x76C);

    memcpy(pRequest->m_terrainTable, pData + nAreaLength + 0x17, sizeof(pRequest->m_terrainTable));
    memcpy(&pRequest->m_pathSmooth, pData + nAreaLength + 0x27, sizeof(pRequest->m_pathSmooth));
    memcpy(&pRequest->m_collisionSearch, pData + nAreaLength + 0x2B, sizeof(pRequest->m_collisionSearch));
    pRequest->m_collisionDelay = pData[nAreaLength + 0x2F];
    memcpy(&pRequest->m_exclusiveTargetPoints, pData + nAreaLength + 0x30, sizeof(pRequest->m_exclusiveTargetPoints));

    PLAYER_ID sourcePlayer;
    LONG sourceRemoteId;
    memcpy(&sourcePlayer, pData + nAreaLength + 0x34, sizeof(sourcePlayer));
    memcpy(&sourceRemoteId, pData + nAreaLength + 0x38, sizeof(sourceRemoteId));
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(sourcePlayer, sourceRemoteId, local) == TRUE) {
        pRequest->m_sourceId = local;
    } else {
        pRequest->m_sourceId = CGameObjectArray::INVALID_INDEX;
    }

    memcpy(&pRequest->m_sourcePt, pData + nAreaLength + 0x3C, sizeof(pRequest->m_sourcePt));

    DWORD cnt = nAreaLength + 0x44;

    if (pRequest->m_nPartyIds != 0) {
        pRequest->m_partyIds = new LONG[pRequest->m_nPartyIds];
        BYTE nCount = pRequest->m_nPartyIds;
        for (BYTE index = 0; index < nCount; index++) {
            PLAYER_ID listPlayer;
            LONG listRemoteId;
            memcpy(&listPlayer, pData + cnt, sizeof(listPlayer));
            memcpy(&listRemoteId, pData + cnt + 4, sizeof(listRemoteId));
            if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(listPlayer, listRemoteId, local) == TRUE) {
                pRequest->m_partyIds[index] = local;
            } else {
                // NOTE: The exe drops the count on a miss but keeps walking to
                // the initial bound, leaving that slot of the new LONG[] as it
                // was; kept.
                pRequest->m_nPartyIds--;
            }
            cnt += 8;
        }
    }

    if (pRequest->m_nTargetIds != 0) {
        pRequest->m_targetIds = new LONG[pRequest->m_nTargetIds];
        BYTE nCount = pRequest->m_nTargetIds;
        for (BYTE index = 0; index < nCount; index++) {
            PLAYER_ID listPlayer;
            LONG listRemoteId;
            memcpy(&listPlayer, pData + cnt, sizeof(listPlayer));
            memcpy(&listRemoteId, pData + cnt + 4, sizeof(listRemoteId));
            if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(listPlayer, listRemoteId, local) == TRUE) {
                pRequest->m_targetIds[index] = local;
            } else {
                pRequest->m_nTargetIds--;
            }
            cnt += 8;
        }
    }

    if (pRequest->m_nTargetPoints != 0) {
        pRequest->m_targetPoints = new POINT[pRequest->m_nTargetPoints];
        for (BYTE index = 0; index < pRequest->m_nTargetPoints; index++) {
            memcpy(&pRequest->m_targetPoints[index], pData + cnt, sizeof(POINT));
            cnt += sizeof(POINT);
        }
    }

    memcpy(&pRequest->m_minNodes, pData + cnt, sizeof(LONG));
    cnt += sizeof(LONG);
    memcpy(&pRequest->m_maxNodes, pData + cnt, sizeof(LONG));
    cnt += sizeof(LONG);
    memcpy(&pRequest->m_minNodesBack, pData + cnt, sizeof(LONG));
    cnt += sizeof(LONG);
    memcpy(&pRequest->m_maxNodesBack, pData + cnt, sizeof(LONG));
    cnt += sizeof(LONG);
    memcpy(&pRequest->m_bBump, pData + cnt, sizeof(pRequest->m_bBump));
    cnt += sizeof(pRequest->m_bBump);

    // NOTE: The original has no trailing cnt == dwSize guard here.
    return TRUE;
}

// 0x509B80
void CMessage51::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
        if (m_pSearchRequest == NULL) {
            // The virtual SetTarget(const CPoint&, BOOL) at vtable +0xB8.
            pSprite->SetTarget(m_ptTarget, FALSE);
        } else {
            // The search request's ownership passes to the sprite.
            pSprite->SetTarget(m_pSearchRequest, FALSE, m_frontList);
        }
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// 0x4F61B0
CMessageSetTrigger::CMessageSetTrigger(const CAITrigger& trigger, LONG caller, LONG target)
    : CMessage(caller, target)
    , m_trigger(CAITrigger::NO_TRIGGER, 0)
{
    m_trigger = trigger;
}

// 0x409370
CMessageSetTrigger::~CMessageSetTrigger()
{
}

// 0x40A0D0
SHORT CMessageSetTrigger::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageSetTrigger::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x409340
BYTE CMessageSetTrigger::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_TRIGGER;
}

// 0x509C40
void CMessageSetTrigger::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    PLAYER_ID player;
    LONG remoteId;
    CGameObject* pObject;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }
    player = pObject->m_remotePlayerID;
    remoteId = pObject->m_remoteObjectID;
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // The trigger: 0xE bytes of header, the cause as a CAIObjectType block,
    // the three fixed LONGs and the two length-prefixed strings.
    const CAIObjectType& cause = m_trigger.m_triggerCause;
    *dwSize = 0xE;
    *dwSize += cause.GetName().GetLength() + 2;
    // NOTE: The exe adds 0x26 here (0x509D63), which the following additions
    // keep: 0x1A for the object block's fixed bytes plus 0xC for the three
    // LONGs -- the trailing "+ 2" of each string is added below.
    *dwSize += 0x26;
    *dwSize += m_trigger.m_string1.GetLength() + 2;
    *dwSize += m_trigger.m_string2.GetLength() + 2;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    memcpy(*pData + cnt, &m_trigger.m_triggerID, sizeof(m_trigger.m_triggerID));
    cnt += sizeof(m_trigger.m_triggerID);
    memcpy(*pData + cnt, &m_trigger.m_specificID, sizeof(m_trigger.m_specificID));
    cnt += sizeof(m_trigger.m_specificID);

    CString sName = cause.GetName();
    SHORT nameLength = static_cast<SHORT>(sName.GetLength());
    memcpy(*pData + cnt, &nameLength, sizeof(nameLength));
    cnt += sizeof(nameLength);
    memcpy(*pData + cnt, sName.GetBuffer(sName.GetLength()), nameLength);
    cnt += nameLength;

    (*pData)[cnt++] = cause.m_nEnemyAlly;
    (*pData)[cnt++] = cause.m_nGeneral;
    (*pData)[cnt++] = cause.m_nRace;
    (*pData)[cnt++] = cause.m_nSubRace;
    (*pData)[cnt++] = cause.m_nClass;
    (*pData)[cnt++] = cause.m_nSpecific;
    (*pData)[cnt++] = cause.m_nGender;
    (*pData)[cnt++] = cause.m_nAlignment;
    (*pData)[cnt++] = cause.m_nAvClass;
    memcpy(*pData + cnt, &cause.m_nClassMask, sizeof(cause.m_nClassMask));
    cnt += sizeof(cause.m_nClassMask);

    // The cause's instance id as a remote pair, or (0, 0xFFFFFFFF).
    PLAYER_ID instancePlayer = 0;
    LONG instanceRemoteId = 0xFFFFFFFF;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(cause.m_nInstance,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc == CGameObjectArray::SUCCESS) {
        instancePlayer = pObject->m_remotePlayerID;
        instanceRemoteId = pObject->m_remoteObjectID;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(cause.m_nInstance,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
    memcpy(*pData + cnt, &instancePlayer, sizeof(instancePlayer));
    cnt += sizeof(instancePlayer);
    memcpy(*pData + cnt, &instanceRemoteId, sizeof(instanceRemoteId));
    cnt += sizeof(instanceRemoteId);

    memcpy(*pData + cnt, cause.m_SpecialCase, sizeof(cause.m_SpecialCase));
    cnt += sizeof(cause.m_SpecialCase);

    memcpy(*pData + cnt, &m_trigger.m_flags, sizeof(m_trigger.m_flags));
    cnt += sizeof(m_trigger.m_flags);
    memcpy(*pData + cnt, &m_trigger.m_specific2, sizeof(m_trigger.m_specific2));
    cnt += sizeof(m_trigger.m_specific2);
    memcpy(*pData + cnt, &m_trigger.m_specific3, sizeof(m_trigger.m_specific3));
    cnt += sizeof(m_trigger.m_specific3);

    SHORT stringLength = static_cast<SHORT>(m_trigger.m_string1.GetLength());
    memcpy(*pData + cnt, &stringLength, sizeof(stringLength));
    cnt += sizeof(stringLength);
    memcpy(*pData + cnt, m_trigger.m_string1.GetBuffer(m_trigger.m_string1.GetLength()), stringLength);
    cnt += stringLength;

    stringLength = static_cast<SHORT>(m_trigger.m_string2.GetLength());
    memcpy(*pData + cnt, &stringLength, sizeof(stringLength));
    cnt += sizeof(stringLength);
    memcpy(*pData + cnt, m_trigger.m_string2.GetBuffer(m_trigger.m_string2.GetLength()), stringLength);
    cnt += stringLength;

    UTIL_ASSERT(cnt == *dwSize);
}

// 0x50A090
BOOL CMessageSetTrigger::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    CAIObjectType objectType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // An unresolved target rejects the message (0x50A0B4).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) != TRUE) {
        return FALSE;
    }
    m_targetId = local;

    memcpy(&m_trigger.m_triggerID, pData + cnt, sizeof(m_trigger.m_triggerID));
    cnt += sizeof(m_trigger.m_triggerID);
    memcpy(&m_trigger.m_specificID, pData + cnt, sizeof(m_trigger.m_specificID));
    cnt += sizeof(m_trigger.m_specificID);

    SHORT nameLength;
    memcpy(&nameLength, pData + cnt, sizeof(nameLength));
    cnt += sizeof(nameLength);
    // NOTE: The original builds the CString from the wire length without
    // checking it; bounded to the engine's SCRIPTNAME_SIZE here (P4-10).
    SHORT nName = nameLength > 32 ? 32 : nameLength;
    objectType.m_sName = CString(reinterpret_cast<const char*>(pData + cnt), nName);
    cnt += nameLength;

    objectType.m_nEnemyAlly = pData[cnt++];
    objectType.m_nGeneral = pData[cnt++];
    objectType.m_nRace = pData[cnt++];
    objectType.m_nSubRace = pData[cnt++];
    objectType.m_nClass = pData[cnt++];
    objectType.m_nSpecific = pData[cnt++];
    objectType.m_nGender = pData[cnt++];
    objectType.m_nAlignment = pData[cnt++];
    objectType.m_nAvClass = pData[cnt++];
    memcpy(&objectType.m_nClassMask, pData + cnt, sizeof(objectType.m_nClassMask));
    cnt += sizeof(objectType.m_nClassMask);

    PLAYER_ID instancePlayer;
    LONG instanceRemoteId;
    memcpy(&instancePlayer, pData + cnt, sizeof(instancePlayer));
    memcpy(&instanceRemoteId, pData + cnt + 4, sizeof(instanceRemoteId));
    cnt += 8;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(instancePlayer, instanceRemoteId, local) == TRUE) {
        objectType.m_nInstance = local;
    } else if (instancePlayer == 0 && instanceRemoteId == static_cast<LONG>(0xFFFFFFFF)) {
        objectType.m_nInstance = CGameObjectArray::INVALID_INDEX;
    } else {
        // NOTE: An unresolved cause instance rejects the whole message
        // (0x50A0F2-0x50A0FE).
        return FALSE;
    }

    objectType.SetSpecialCase(pData + cnt);
    cnt += sizeof(objectType.m_SpecialCase);
    m_trigger.m_triggerCause.Set(objectType);

    memcpy(&m_trigger.m_flags, pData + cnt, sizeof(m_trigger.m_flags));
    cnt += sizeof(m_trigger.m_flags);
    memcpy(&m_trigger.m_specific2, pData + cnt, sizeof(m_trigger.m_specific2));
    cnt += sizeof(m_trigger.m_specific2);
    memcpy(&m_trigger.m_specific3, pData + cnt, sizeof(m_trigger.m_specific3));
    cnt += sizeof(m_trigger.m_specific3);

    SHORT stringLength;
    memcpy(&stringLength, pData + cnt, sizeof(stringLength));
    cnt += sizeof(stringLength);
    m_trigger.m_string1 = CString(reinterpret_cast<const char*>(pData + cnt), stringLength);
    cnt += stringLength;

    memcpy(&stringLength, pData + cnt, sizeof(stringLength));
    cnt += sizeof(stringLength);
    m_trigger.m_string2 = CString(reinterpret_cast<const char*>(pData + cnt), stringLength);
    cnt += stringLength;

    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x50A360
void CMessageSetTrigger::Run()
{
    CGameAIBase* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pSprite->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pSprite->SetTrigger(m_trigger);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// NOTE: Inlined
CMessageSpriteDeath::CMessageSpriteDeath(DWORD nDeathType, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_nDeathType = nDeathType;
}

// 0x4088A0
SHORT CMessageSpriteDeath::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageSpriteDeath::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4AD360
BYTE CMessageSpriteDeath::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_DEATH;
}

// 0x50B1C0
void CMessageSpriteDeath::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21835
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(DWORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 21856
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<DWORD*>(*pData + cnt) = m_nDeathType;
        cnt += sizeof(DWORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 21879
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x50B2F0
BOOL CMessageSpriteDeath::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21907
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_nDeathType = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21933
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x50B3A0
void CMessageSpriteDeath::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameEffectDeath death;
            death.m_dwFlags = m_nDeathType;
            death.ApplyEffect(pSprite);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x50B510
CMessageSpriteEquipment::CMessageSpriteEquipment(CGameSprite* pSprite, LONG caller, LONG target)
    : CMessage(caller, target)
{
    if (pSprite != NULL) {
        CGameSpriteEquipment* pEquipment = pSprite->GetEquipment();
        for (int index = 0; index < 51; index++) {
            m_equipment.m_items[index] = pEquipment->m_items[index];
        }
        m_equipment.m_selectedWeapon = pEquipment->m_selectedWeapon;
        m_equipment.m_selectedWeaponAbility = pEquipment->m_selectedWeaponAbility;
        m_nWeaponSet = pSprite->m_nWeaponSet;
    }

    m_equipment.m_pSprite = NULL;
}

// 0x50B620
CMessageSpriteEquipment::~CMessageSpriteEquipment()
{
    memset(&m_equipment, 0, sizeof(m_equipment));
}

// 0x4088A0
SHORT CMessageSpriteEquipment::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageSpriteEquipment::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x50B5F0
BYTE CMessageSpriteEquipment::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_EQUIPMENT;
}

// 0x50B680
void CMessageSpriteEquipment::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22086
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    // The exe constructs sResRef before the GetShare loop: its destructor
    // runs even on the miss early-return (evidence 50B680.md, dtor before
    // `*dwSize = 0`).
    CString sResRef;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    SHORT nCount = 0;
    DWORD nSize = 0xE;
    for (INT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        CItem* pItem = m_equipment.m_items[nSlot];
        if (pItem != NULL) {
            nCount++;
            nSize += sizeof(WORD);
            pItem->GetResRef().CopyToString(sResRef);
            nSize += 0xD + (sResRef.GetLength() & 0xFF);
        }
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22140
    UTIL_ASSERT(nSize < STATICBUFFERSIZE);
    *dwSize = nSize;

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<SHORT*>(*pData + cnt) = nCount;
    cnt += sizeof(SHORT);

    *reinterpret_cast<BYTE*>(*pData + cnt) = m_equipment.m_selectedWeapon;
    cnt += sizeof(BYTE);

    *reinterpret_cast<WORD*>(*pData + cnt) = m_equipment.m_selectedWeaponAbility;
    cnt += sizeof(WORD);

    *reinterpret_cast<BYTE*>(*pData + cnt) = m_nWeaponSet;
    cnt += sizeof(BYTE);

    for (INT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        CItem* pItem = m_equipment.m_items[nSlot];
        if (pItem == NULL) {
            continue;
        }

        *reinterpret_cast<WORD*>(*pData + cnt) = static_cast<WORD>(nSlot);
        cnt += sizeof(WORD);

        pItem->GetResRef().CopyToString(sResRef);
        BYTE nLength = static_cast<BYTE>(sResRef.GetLength());
        *reinterpret_cast<BYTE*>(*pData + cnt) = nLength;
        cnt += sizeof(BYTE);

        memcpy(*pData + cnt, static_cast<const char*>(sResRef), nLength);
        cnt += nLength;

        for (INT nAbility = 0; nAbility < 3; nAbility++) {
            *reinterpret_cast<WORD*>(*pData + cnt) = pItem->GetUsageCount(nAbility);
            cnt += sizeof(WORD);
        }

        *reinterpret_cast<WORD*>(*pData + cnt) = pItem->m_wear;
        cnt += sizeof(WORD);

        *reinterpret_cast<DWORD*>(*pData + cnt) = pItem->m_flags;
        cnt += sizeof(DWORD);
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22231
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x50B9A0
BOOL CMessageSpriteEquipment::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22271
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = -1;
    }

    SHORT nCount = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    BYTE nSelectedWeapon = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    WORD nSelectedWeaponAbility = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    BYTE nWeaponSet = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    for (INT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        m_equipment.m_items[nSlot] = NULL;
    }

    m_equipment.m_selectedWeapon = nSelectedWeapon;
    m_equipment.m_selectedWeaponAbility = nSelectedWeaponAbility;
    m_nWeaponSet = nWeaponSet;

    for (SHORT n = 0; n < nCount; n++) {
        WORD nSlot = *reinterpret_cast<WORD*>(pData + cnt);
        cnt += sizeof(WORD);

        BYTE nLength = *reinterpret_cast<BYTE*>(pData + cnt);
        cnt += sizeof(BYTE);

        CString sResRef(reinterpret_cast<char*>(pData + cnt), nLength);
        cnt += nLength;

        WORD nUsageCount[3];
        for (INT nAbility = 0; nAbility < 3; nAbility++) {
            nUsageCount[nAbility] = *reinterpret_cast<WORD*>(pData + cnt);
            cnt += sizeof(WORD);
        }

        WORD nWear = *reinterpret_cast<WORD*>(pData + cnt);
        cnt += sizeof(WORD);

        DWORD nFlags = *reinterpret_cast<DWORD*>(pData + cnt);
        cnt += sizeof(DWORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 22353
        m_equipment.m_items[nSlot] = new CItem(CResRef(sResRef),
            nUsageCount[0],
            nUsageCount[1],
            nUsageCount[2],
            nWear,
            nFlags);
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22369
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x50BBC0
void CMessageSpriteEquipment::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        for (INT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
            if (m_equipment.m_items[nSlot] != NULL) {
                delete m_equipment.m_items[nSlot];
                m_equipment.m_items[nSlot] = NULL;
            }
        }
        return;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameSpriteEquipment* pEquipment = pSprite->GetEquipment();

    CItem* pLauncher = NULL;
    if (pEquipment->m_items[pEquipment->m_selectedWeapon] == NULL) {
        pSprite->SelectWeaponAbility(CGameSpriteEquipment::SLOT_FIST, 0, 0, 0);
    } else {
        CItem* pWeapon = pEquipment->m_items[pEquipment->m_selectedWeapon];
        pWeapon->Demand();

        ITEM_ABILITY* pAbility = pWeapon->GetAbility(pEquipment->m_selectedWeaponAbility);
        if (pAbility == NULL) {
            pLauncher = NULL;
        } else {
            SHORT nLauncherSlot = 0;
            pLauncher = pSprite->GetLauncher(pAbility, nLauncherSlot);
        }

        pWeapon->Release();
    }

    for (SHORT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        CItem* pIncoming = m_equipment.m_items[nSlot];
        CItem* pCurrent = pEquipment->m_items[nSlot];

        BOOL bReplace;
        if (pIncoming == NULL) {
            if (pCurrent == NULL) {
                continue;
            }
            bReplace = TRUE;
        } else if (pCurrent == NULL) {
            bReplace = TRUE;
        } else {
            bReplace = pIncoming->m_useCount1 != pCurrent->m_useCount1
                || pIncoming->m_useCount2 != pCurrent->m_useCount2
                || pIncoming->m_useCount3 != pCurrent->m_useCount3
                || pIncoming->m_wear != pCurrent->m_wear
                || pIncoming->m_flags != pCurrent->m_flags
                || pIncoming->GetResRef() != pCurrent->GetResRef();
        }

        if (!bReplace) {
            if (pIncoming != NULL) {
                pGame->AddDisposableItem(pIncoming);
            }
            continue;
        }

        if (pCurrent != NULL) {
            if (nSlot < 10
                || (((nSlot > 10 && nSlot < 15) || nSlot > 42)
                    && (pEquipment->m_selectedWeapon == nSlot || pLauncher == pCurrent))) {
                pSprite->Unequip(nSlot);
            }

            pGame->AddDisposableItem(pCurrent);
        }

        pEquipment->m_items[nSlot] = pIncoming;
        m_equipment.m_items[nSlot] = NULL;

        if (nSlot < 10) {
            pSprite->Equip(nSlot);
        }

        if (pEquipment->m_items[nSlot] != NULL
            && nSlot == pEquipment->m_selectedWeapon) {
            pSprite->SelectWeaponAbility(nSlot, pEquipment->m_selectedWeaponAbility, 0, 1);
        }
    }

    pSprite->sub_726810(m_nWeaponSet);

    static_cast<CBaldurEngine*>(g_pBaldurChitin->pActiveEngine)->UpdatePersonalItemStatus(m_targetId);

    pGame->GetObjectArray()->ReleaseDeny(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// -----------------------------------------------------------------------------

// 0x4F62C0
CMessageSpritePetrify::CMessageSpritePetrify(BOOLEAN bPetrify, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bPetrify = bPetrify;
}

// 0x4088A0
SHORT CMessageSpritePetrify::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageSpritePetrify::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F62E0
BYTE CMessageSpritePetrify::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_PETRIFY;
}

// 0x50BE80
void CMessageSpritePetrify::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22552
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 22573
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bPetrify;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 22597
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x50BFB0
BOOL CMessageSpritePetrify::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22625
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_bPetrify = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22651
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x50C050
void CMessageSpritePetrify::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            if (m_bPetrify == TRUE) {
                CGameEffectPetrification petrify;
                petrify.ApplyEffect(pSprite);
            } else {
                CGameEffectStoneToFlesh unpetrify;
                unpetrify.ApplyEffect(pSprite);
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x50C260
CMessageSpriteUpdate::CMessageSpriteUpdate(CGameSprite* pSprite, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_nTranslucent = 0;
    m_nFadeSpeed = 0;
    field_64 = 0;
    field_66 = 0;
    field_68 = 0;
    field_6A = 0;
    m_nACCrushingMod = 0;
    m_nACMissileMod = 0;
    m_nACPiercingMod = 0;
    m_nACSlashingMod = 0;
    m_nEnemyAlly = 0;
    m_nEnemyAllyLive = 0;
    m_nEnemyAllyStart = 0;
    m_bMoralFailure = 0;
    m_nMoveScale = 0;
    m_nHPCONBonusTotalOld = 0;
    m_bLevelUp = FALSE;
    m_pPath = 0;
    m_nPath = 0;
    field_74 = 0;
    field_76 = NULL;
    m_currPath = 0;
    field_108 = 0;
    field_56 = 0;

    if (pSprite != NULL) {
        m_nFadeSpeed = pSprite->GetBaseStats()->m_fadeSpeed;
        m_nTranslucent = static_cast<BYTE>(pSprite->GetDerivedStats()->m_nTranslucent);
        m_visualEffects = pSprite->GetDerivedStats()->m_visualEffects;
        m_spellStates = pSprite->GetDerivedStats()->m_spellStates;
        memcpy(m_baseSkills, pSprite->GetBaseStats()->m_skills, sizeof(m_baseSkills));
        memcpy(m_skills, pSprite->GetDerivedStats()->m_nSkills, sizeof(m_skills));
        field_106 = pSprite->GetBaseStats()->field_2FF;
        m_nSequence = pSprite->m_nSequence;
        m_ptPosition = pSprite->GetPos();
        m_nFacing = pSprite->m_nDirection;
        m_dwState = pSprite->GetDerivedStats()->m_generalState;
        m_nHitPoints = pSprite->GetBaseStats()->m_hitPoints;
        m_nMaxHitPoints = pSprite->GetDerivedStats()->m_nMaxHitPoints;
        field_60 = pSprite->GetBaseStats()->m_flags;
        field_64 = pSprite->GetDerivedStats()->field_6;
        field_66 = pSprite->GetDerivedStats()->field_8;
        field_68 = pSprite->GetDerivedStats()->field_A;
        field_6A = pSprite->GetDerivedStats()->field_C;
        m_nACCrushingMod = pSprite->GetDerivedStats()->m_nACCrushingMod;
        m_nACMissileMod = pSprite->GetDerivedStats()->m_nACMissileMod;
        m_nACPiercingMod = pSprite->GetDerivedStats()->m_nACPiercingMod;
        m_nACSlashingMod = pSprite->GetDerivedStats()->m_nACSlashingMod;
        m_nEnemyAlly = pSprite->GetAIType().GetEnemyAlly();
        m_nEnemyAllyLive = pSprite->GetLiveAIType().GetEnemyAlly();
        m_nEnemyAllyStart = pSprite->m_startTypeAI.GetEnemyAlly();
        m_bMoralFailure = pSprite->m_moraleFailure;
        m_nMoveScale = pSprite->GetAnimation()->GetMoveScale();
        m_bLevelUp = static_cast<BOOLEAN>(pSprite->m_bLevelUp);
        m_nHPCONBonusTotalOld = pSprite->m_nHPCONBonusTotalOld;
        m_ptDest = pSprite->m_curDest;
        field_108 = 0;
        if (pSprite->GetArea() != NULL) {
            m_nPath = pSprite->m_nPath;
            m_currPath = pSprite->m_currPath;
            if (pSprite->m_pPath == NULL) {
                m_nPath = 0;
                m_currPath = 0;
            }
            if (m_nPath > 0) {
                m_pPath = new LONG[m_nPath];
                memcpy(m_pPath, pSprite->m_pPath, sizeof(LONG) * m_nPath);
            }
        } else {
            m_nPath = 0;
            m_pPath = NULL;
            m_currPath = 0;
        }
        field_85 = 0;
    }
}

// 0x4F6300
CMessageSpriteUpdate::~CMessageSpriteUpdate()
{
    if (m_pPath != NULL) {
        delete[] m_pPath;
    }

    if (field_76 != NULL) {
        delete[] static_cast<LONG*>(field_76);
    }
}

// 0x4088A0
SHORT CMessageSpriteUpdate::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageSpriteUpdate::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F62F0
BYTE CMessageSpriteUpdate::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_UPDATE;
}

// 0x50C550
void CMessageSpriteUpdate::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22948
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pSprite->m_remotePlayerID;
    LONG remoteObjectID = pSprite->m_remoteObjectID;

    // The area name is taken from the live sprite (the ctor does not capture
    // it): "NO_AREA" when the sprite is in none.
    if (pSprite->m_pArea == NULL) {
        m_sAreaString = "NO_AREA";
    } else {
        m_sAreaString = pSprite->m_pArea->m_resRef.GetResRefStr();
    }
    const BYTE nAreaLength = static_cast<BYTE>(m_sAreaString.GetLength());

    // The portrait icon list is taken from the live sprite too. The original
    // does not free a list a previous call left in the message (kept).
    field_74 = 0;
    POSITION pos = pSprite->m_portraitIcons.GetHeadPosition();
    while (pos != NULL) {
        pSprite->m_portraitIcons.GetNext(pos);
        field_74++;
    }
    if (field_74 > 0) {
        field_76 = new LONG[field_74];
        LONG* pIconIds = static_cast<LONG*>(field_76);
        pos = pSprite->m_portraitIcons.GetHeadPosition();
        for (SHORT nIcon = 0; pos != NULL; nIcon++) {
            pIconIds[nIcon] = static_cast<LONG>(reinterpret_cast<INT_PTR>(pSprite->m_portraitIcons.GetNext(pos)));
        }
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    CGameSpriteLastUpdate& last = pSprite->m_cLastSpriteUpdate;
    field_108 = 0;

    if (last.m_bFullUpdateRequired != FALSE) {
        // A full update sends every group and clears the flag.
        field_108 = 0xFFFFFFFF;
        last.m_bFullUpdateRequired = FALSE;
    } else {
        // A changed path (count, the LONGs, destination or move scale) also
        // forces the sequence, position and facing groups; the original
        // stores 1, 3, 0x103 and 0x303 in turn.
        BOOL bPathEqual = last.m_nPath == m_nPath;
        if (bPathEqual && m_nPath > 0) {
            bPathEqual = memcmp(last.m_pPath, m_pPath, sizeof(LONG) * m_nPath) == 0;
        }
        if (!bPathEqual || last.m_ptDest != m_ptDest || last.m_nMoveScale != m_nMoveScale) {
            field_108 = 0x303;
        }

        if (last.m_nSequence != m_nSequence) {
            field_108 |= 0x100;
            if (m_nSequence == 10) {
                // SEQ_WALK: the groups above travel with the sequence.
                field_108 |= 0x303;
            }
        }

        if ((last.m_ptPosition != m_ptPosition) && m_nSequence != 10) {
            field_108 |= 2;
        }

        if ((last.m_nFacing != m_nFacing) && m_nSequence != 10) {
            field_108 |= 0x200;
        }

        if (last.m_dwState != m_dwState) {
            field_108 |= 4;
        }

        if (last.m_nHitPoints != m_nHitPoints || last.m_nMaxHitPoints != m_nMaxHitPoints) {
            field_108 |= 8;
        }

        if (last.field_60 != field_60) {
            field_108 |= 0x800;
        }

        if (last.field_64 != field_64
            || last.field_66 != field_66
            || last.field_68 != field_68
            || last.field_6A != field_6A
            || last.m_nACCrushingMod != m_nACCrushingMod
            || last.m_nACMissileMod != m_nACMissileMod
            || last.m_nACPiercingMod != m_nACPiercingMod
            || last.m_nACSlashingMod != m_nACSlashingMod) {
            field_108 |= 0x10;
        }

        BOOL bIconsEqual = last.field_74 == field_74;
        if (bIconsEqual && field_74 > 0) {
            bIconsEqual = memcmp(last.field_76, field_76, sizeof(LONG) * field_74) == 0;
        }
        if (!bIconsEqual) {
            field_108 |= 0x20;
        }

        if (last.m_nEnemyAlly != m_nEnemyAlly
            || last.m_nEnemyAllyLive != m_nEnemyAllyLive
            || last.m_nEnemyAllyStart != m_nEnemyAllyStart
            || last.m_bMoralFailure != m_bMoralFailure) {
            field_108 |= 0x40;
        }

        if (last.m_bLevelUp != m_bLevelUp
            || last.m_nHPCONBonusTotalOld != m_nHPCONBonusTotalOld) {
            field_108 |= 0x80;
        }

        // The name travels with any other group so the receiver can place
        // the sprite; it is also stored in the shadow when sent (below), so
        // an unchanged sprite whose shadow carries the same name writes
        // nothing at all.
        if (strcmp(last.m_sAreaString, m_sAreaString) != 0 || field_108 != 0) {
            field_108 |= 0x400;
        }

        if (last.m_nFadeSpeed != m_nFadeSpeed) {
            field_108 |= 0x1000;
        }

        if (last.m_nTranslucent != m_nTranslucent) {
            field_108 |= 0x4000;
        }

        if (last.m_spellStates != m_spellStates) {
            field_108 |= 0x8000;
        }

        if (memcmp(last.m_baseSkills, m_baseSkills, sizeof(m_baseSkills)) != 0
            || memcmp(last.m_skills, m_skills, sizeof(m_skills)) != 0
            || last.field_106 != field_106) {
            field_108 |= 0x10000;
        }

        if (last.m_visualEffects != m_visualEffects) {
            field_108 |= 0x2000;
        }

        if (field_108 == 0) {
            *dwSize = 0;
            return;
        }

        // The receiver's "apply the hide animation" flag; a full update (the
        // branch above) never sets it.
        field_85 = pSprite->GetBaseStats()->field_294 != 0 ? 1 : 0;
    }

    DWORD nSize = 0xC;
    if ((field_108 & 0x400) != 0) {
        nSize = nAreaLength + 0xD;
    }
    if ((field_108 & 0x100) != 0) {
        nSize += 2;
    }
    if ((field_108 & 2) != 0) {
        nSize += 8;
    }
    if ((field_108 & 0x200) != 0) {
        nSize += 2;
    }
    if ((field_108 & 4) != 0) {
        nSize += 4;
    }
    if ((field_108 & 0x8000) != 0) {
        nSize += 0x20;
    }
    if ((field_108 & 0x10000) != 0) {
        nSize += 0x81;
    }
    if ((field_108 & 0x1000) != 0) {
        nSize += 1;
    }
    if ((field_108 & 0x4000) != 0) {
        nSize += 1;
    }
    if ((field_108 & 0x2000) != 0) {
        nSize += 4;
    }
    if ((field_108 & 8) != 0) {
        nSize += 4;
    }
    if ((field_108 & 0x800) != 0) {
        nSize += 4;
    }
    if ((field_108 & 0x10) != 0) {
        nSize += 0x10;
    }
    if ((field_108 & 0x40) != 0) {
        nSize += 4;
    }
    if ((field_108 & 0x80) != 0) {
        nSize += 5;
    }
    if ((field_108 & 0x20) != 0) {
        nSize += 2;
        if (field_74 > 0) {
            nSize += sizeof(LONG) * field_74;
        }
    }
    if ((field_108 & 1) != 0) {
        if (m_nPath > 0) {
            nSize += sizeof(LONG) * m_nPath;
        }
        nSize += 0xD;
    }
    nSize += 1;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 23304
    UTIL_ASSERT(nSize <= STATICBUFFERSIZE);
    *dwSize = nSize;

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<DWORD*>(*pData + cnt) = static_cast<DWORD>(field_108);
    cnt += sizeof(DWORD);

    if ((field_108 & 0x400) != 0) {
        *reinterpret_cast<BYTE*>(*pData + cnt) = nAreaLength;
        cnt += sizeof(BYTE);

        memcpy(*pData + cnt, static_cast<const char*>(m_sAreaString), nAreaLength);
        cnt += nAreaLength;

        // 0x50CC94: the shadow keeps the name the update just sent, so the
        // comparison against it only fails again after an area change.
        last.m_sAreaString = m_sAreaString;
    }

    if ((field_108 & 0x100) != 0) {
        *reinterpret_cast<SHORT*>(*pData + cnt) = m_nSequence;
        cnt += sizeof(SHORT);
        last.m_nSequence = m_nSequence;
    }

    if ((field_108 & 2) != 0) {
        *reinterpret_cast<LONG*>(*pData + cnt) = m_ptPosition.x;
        *reinterpret_cast<LONG*>(*pData + cnt + sizeof(LONG)) = m_ptPosition.y;
        cnt += 2 * sizeof(LONG);
        last.m_ptPosition = m_ptPosition;
    }

    if ((field_108 & 0x200) != 0) {
        *reinterpret_cast<SHORT*>(*pData + cnt) = m_nFacing;
        cnt += sizeof(SHORT);
        last.m_nFacing = m_nFacing;
    }

    if ((field_108 & 4) != 0) {
        *reinterpret_cast<DWORD*>(*pData + cnt) = m_dwState;
        cnt += sizeof(DWORD);
        last.m_dwState = m_dwState;
    }

    if ((field_108 & 0x8000) != 0) {
        memcpy(*pData + cnt, &m_spellStates, 0x20);
        cnt += 0x20;
        last.m_spellStates = m_spellStates;
    }

    if ((field_108 & 0x10000) != 0) {
        memcpy(*pData + cnt, m_baseSkills, sizeof(m_baseSkills));
        cnt += sizeof(m_baseSkills);

        memcpy(*pData + cnt, m_skills, sizeof(m_skills));
        cnt += sizeof(m_skills);

        *reinterpret_cast<BYTE*>(*pData + cnt) = field_106;
        cnt += sizeof(BYTE);

        memcpy(last.m_baseSkills, m_baseSkills, sizeof(m_baseSkills));
        memcpy(last.m_skills, m_skills, sizeof(m_skills));
        last.field_106 = field_106;
    }

    if ((field_108 & 0x1000) != 0) {
        *reinterpret_cast<BYTE*>(*pData + cnt) = m_nFadeSpeed;
        cnt += sizeof(BYTE);
        last.m_nFadeSpeed = m_nFadeSpeed;
    }

    if ((field_108 & 0x4000) != 0) {
        *reinterpret_cast<BYTE*>(*pData + cnt) = m_nTranslucent;
        cnt += sizeof(BYTE);
        last.m_nTranslucent = m_nTranslucent;
    }

    if ((field_108 & 0x2000) != 0) {
        DWORD dwVisualEffects = static_cast<DWORD>(m_visualEffects.to_ulong());
        *reinterpret_cast<DWORD*>(*pData + cnt) = dwVisualEffects;
        cnt += sizeof(DWORD);
        last.m_visualEffects = m_visualEffects;
    }

    if ((field_108 & 8) != 0) {
        *reinterpret_cast<SHORT*>(*pData + cnt) = m_nHitPoints;
        *reinterpret_cast<SHORT*>(*pData + cnt + sizeof(SHORT)) = m_nMaxHitPoints;
        cnt += 2 * sizeof(SHORT);
        last.m_nHitPoints = m_nHitPoints;
        last.m_nMaxHitPoints = m_nMaxHitPoints;
    }

    if ((field_108 & 0x800) != 0) {
        *reinterpret_cast<INT*>(*pData + cnt) = field_60;
        cnt += sizeof(INT);
        last.field_60 = field_60;
    }

    if ((field_108 & 0x10) != 0) {
        *reinterpret_cast<SHORT*>(*pData + cnt + 0) = field_64;
        *reinterpret_cast<SHORT*>(*pData + cnt + 2) = field_66;
        *reinterpret_cast<SHORT*>(*pData + cnt + 4) = field_68;
        *reinterpret_cast<SHORT*>(*pData + cnt + 6) = field_6A;
        *reinterpret_cast<SHORT*>(*pData + cnt + 8) = m_nACCrushingMod;
        *reinterpret_cast<SHORT*>(*pData + cnt + 10) = m_nACMissileMod;
        *reinterpret_cast<SHORT*>(*pData + cnt + 12) = m_nACPiercingMod;
        *reinterpret_cast<SHORT*>(*pData + cnt + 14) = m_nACSlashingMod;
        cnt += 8 * sizeof(SHORT);

        last.field_64 = field_64;
        last.field_66 = field_66;
        last.field_68 = field_68;
        last.field_6A = field_6A;
        last.m_nACCrushingMod = m_nACCrushingMod;
        last.m_nACMissileMod = m_nACMissileMod;
        last.m_nACPiercingMod = m_nACPiercingMod;
        last.m_nACSlashingMod = m_nACSlashingMod;
    }

    if ((field_108 & 0x40) != 0) {
        *reinterpret_cast<BYTE*>(*pData + cnt + 0) = m_nEnemyAlly;
        *reinterpret_cast<BYTE*>(*pData + cnt + 1) = m_nEnemyAllyLive;
        *reinterpret_cast<BYTE*>(*pData + cnt + 2) = m_nEnemyAllyStart;
        *reinterpret_cast<BOOLEAN*>(*pData + cnt + 3) = m_bMoralFailure;
        cnt += 4 * sizeof(BYTE);

        last.m_nEnemyAlly = m_nEnemyAlly;
        last.m_nEnemyAllyLive = m_nEnemyAllyLive;
        last.m_nEnemyAllyStart = m_nEnemyAllyStart;
        last.m_bMoralFailure = m_bMoralFailure;
    }

    if ((field_108 & 0x80) != 0) {
        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bLevelUp;
        *reinterpret_cast<LONG*>(*pData + cnt + sizeof(BOOLEAN)) = m_nHPCONBonusTotalOld;
        cnt += sizeof(BOOLEAN) + sizeof(LONG);

        last.m_bLevelUp = m_bLevelUp;
        last.m_nHPCONBonusTotalOld = m_nHPCONBonusTotalOld;
    }

    if ((field_108 & 0x20) != 0) {
        *reinterpret_cast<SHORT*>(*pData + cnt) = field_74;
        cnt += sizeof(SHORT);

        if (field_74 > 0) {
            memcpy(*pData + cnt, field_76, sizeof(LONG) * field_74);
            cnt += sizeof(LONG) * field_74;
        }

        delete[] last.field_76;
        last.field_74 = field_74;
        last.field_76 = new LONG[field_74];
        if (field_74 > 0) {
            memcpy(last.field_76, field_76, sizeof(LONG) * field_74);
        }

        delete[] static_cast<LONG*>(field_76);
        field_76 = NULL;
    }

    if ((field_108 & 1) != 0) {
        *reinterpret_cast<SHORT*>(*pData + cnt) = m_nPath;
        cnt += sizeof(SHORT);

        if (m_nPath > 0) {
            memcpy(*pData + cnt, m_pPath, sizeof(LONG) * m_nPath);
            cnt += sizeof(LONG) * m_nPath;
        }

        *reinterpret_cast<SHORT*>(*pData + cnt) = m_currPath;
        cnt += sizeof(SHORT);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_ptDest.x;
        *reinterpret_cast<LONG*>(*pData + cnt + sizeof(LONG)) = m_ptDest.y;
        cnt += 2 * sizeof(LONG);

        *reinterpret_cast<BYTE*>(*pData + cnt) = m_nMoveScale;
        cnt += sizeof(BYTE);

        delete[] last.m_pPath;
        last.m_nPath = m_nPath;
        last.m_pPath = new LONG[m_nPath];
        if (m_nPath > 0) {
            memcpy(last.m_pPath, m_pPath, sizeof(LONG) * m_nPath);
        }
        last.m_currPath = m_currPath;
        last.m_ptDest = m_ptDest;
        last.m_nMoveScale = m_nMoveScale;
    }

    *reinterpret_cast<BYTE*>(*pData + cnt) = field_85;
}

// 0x50D290
BOOL CMessageSpriteUpdate::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    (void)dwSize;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 23421
    UTIL_ASSERT(pData != NULL);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
            *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID)),
            localObjectID)
        != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;
    field_108 = *reinterpret_cast<DWORD*>(pData + 0xB);

    DWORD cnt = 0xF;

    if ((field_108 & 0x400) != 0) {
        BYTE nLength = *reinterpret_cast<BYTE*>(pData + cnt);
        cnt += sizeof(BYTE);
        m_sAreaString = CString(reinterpret_cast<char*>(pData + cnt), nLength);
        cnt = nLength + 0x10;
    }

    if ((field_108 & 0x100) != 0) {
        m_nSequence = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);
    }

    if ((field_108 & 2) != 0) {
        m_ptPosition.x = *reinterpret_cast<LONG*>(pData + cnt);
        m_ptPosition.y = *reinterpret_cast<LONG*>(pData + cnt + sizeof(LONG));
        cnt += 2 * sizeof(LONG);
    }

    if ((field_108 & 0x200) != 0) {
        m_nFacing = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);
    }

    if ((field_108 & 4) != 0) {
        m_dwState = *reinterpret_cast<DWORD*>(pData + cnt);
        cnt += sizeof(DWORD);
    }

    if ((field_108 & 0x8000) != 0) {
        // The exe block-copies the 32-byte set as eight DWORDs (lea
        // edi,[ebp+0x30]; mov ecx,8; rep movsd at 0x50D40D-0x50D417).
        // std::bitset<256> is four little-endian 64-bit words on both MSVC
        // and libstdc++, so the bytes land on the same bits; the explicit
        // DWORD loop keeps the exe's 4-byte write granularity where a
        // constant-size memcpy inlines to 8-byte movq stores.
        static_assert(sizeof(m_spellStates) == 0x20, "256-bit set is 32 bytes");
        for (DWORD i = 0; i < 8; ++i) {
            *reinterpret_cast<DWORD*>(reinterpret_cast<BYTE*>(&m_spellStates) + i * sizeof(DWORD)) =
                *reinterpret_cast<const DWORD*>(pData + cnt + i * sizeof(DWORD));
        }
        cnt += 0x20;
    }

    if ((field_108 & 0x10000) != 0) {
        // The exe copies each 0x40-byte skill block as sixteen DWORDs (rep
        // movsd x16 at 0x50D43F/0x50D44F); explicit DWORD loop for the same
        // write-granularity reason as the spell-state set above.
        for (DWORD i = 0; i < 16; ++i) {
            *reinterpret_cast<DWORD*>(reinterpret_cast<BYTE*>(m_baseSkills) + i * sizeof(DWORD)) =
                *reinterpret_cast<const DWORD*>(pData + cnt + i * sizeof(DWORD));
        }
        cnt += sizeof(m_baseSkills);
        for (DWORD i = 0; i < 16; ++i) {
            *reinterpret_cast<DWORD*>(reinterpret_cast<BYTE*>(m_skills) + i * sizeof(DWORD)) =
                *reinterpret_cast<const DWORD*>(pData + cnt + i * sizeof(DWORD));
        }
        cnt += sizeof(m_skills);
        field_106 = *reinterpret_cast<BYTE*>(pData + cnt);
        cnt += sizeof(BYTE);
    }

    if ((field_108 & 0x1000) != 0) {
        m_nFadeSpeed = *reinterpret_cast<BYTE*>(pData + cnt);
        cnt += sizeof(BYTE);
    }

    if ((field_108 & 0x4000) != 0) {
        m_nTranslucent = *reinterpret_cast<BYTE*>(pData + cnt);
        cnt += sizeof(BYTE);
    }

    if ((field_108 & 0x2000) != 0) {
        // One dword store in the exe (mov [ebp+0x50],edx at 0x50D490).
        m_visualEffects = std::bitset<32>(*reinterpret_cast<DWORD*>(pData + cnt));
        cnt += sizeof(DWORD);
    }

    if ((field_108 & 8) != 0) {
        m_nHitPoints = *reinterpret_cast<SHORT*>(pData + cnt);
        m_nMaxHitPoints = *reinterpret_cast<SHORT*>(pData + cnt + sizeof(SHORT));
        cnt += 2 * sizeof(SHORT);
    }

    if ((field_108 & 0x800) != 0) {
        field_60 = *reinterpret_cast<INT*>(pData + cnt);
        cnt += sizeof(INT);
    }

    if ((field_108 & 0x10) != 0) {
        field_64 = *reinterpret_cast<SHORT*>(pData + cnt + 0);
        field_66 = *reinterpret_cast<SHORT*>(pData + cnt + 2);
        field_68 = *reinterpret_cast<SHORT*>(pData + cnt + 4);
        field_6A = *reinterpret_cast<SHORT*>(pData + cnt + 6);
        m_nACCrushingMod = *reinterpret_cast<SHORT*>(pData + cnt + 8);
        m_nACMissileMod = *reinterpret_cast<SHORT*>(pData + cnt + 10);
        m_nACPiercingMod = *reinterpret_cast<SHORT*>(pData + cnt + 12);
        m_nACSlashingMod = *reinterpret_cast<SHORT*>(pData + cnt + 14);
        cnt += 8 * sizeof(SHORT);
    }

    if ((field_108 & 0x40) != 0) {
        m_nEnemyAlly = *reinterpret_cast<BYTE*>(pData + cnt + 0);
        m_nEnemyAllyLive = *reinterpret_cast<BYTE*>(pData + cnt + 1);
        m_nEnemyAllyStart = *reinterpret_cast<BYTE*>(pData + cnt + 2);
        m_bMoralFailure = *reinterpret_cast<BOOLEAN*>(pData + cnt + 3);
        cnt += 4 * sizeof(BYTE);
    }

    if ((field_108 & 0x80) != 0) {
        m_bLevelUp = *reinterpret_cast<BOOLEAN*>(pData + cnt);
        cnt += sizeof(BYTE);
        m_nHPCONBonusTotalOld = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);
    }

    if ((field_108 & 0x20) != 0) {
        field_74 = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);
        if (field_74 > 0) {
            field_76 = new LONG[field_74];
            memcpy(field_76, pData + cnt, sizeof(LONG) * field_74);
            cnt += sizeof(LONG) * field_74;
        }
    }

    if ((field_108 & 1) != 0) {
        m_nPath = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);

        if (m_nPath < 1) {
            m_pPath = NULL;
        } else {
            m_pPath = new LONG[m_nPath];
            memcpy(m_pPath, pData + cnt, sizeof(LONG) * m_nPath);
            cnt += sizeof(LONG) * m_nPath;
        }

        m_currPath = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);

        m_ptDest.x = *reinterpret_cast<LONG*>(pData + cnt);
        m_ptDest.y = *reinterpret_cast<LONG*>(pData + cnt + sizeof(LONG));
        cnt += 2 * sizeof(LONG);

        m_nMoveScale = *reinterpret_cast<BYTE*>(pData + cnt);
        cnt += sizeof(BYTE);
    }

    field_85 = *reinterpret_cast<BYTE*>(pData + cnt);

    return TRUE;
}

// Whether this sprite update applies in `sAreaString` -- the area a party
// transition is entering at every call site. TRUE when the message carries
// no area ("NO_AREA", what Run 0x50D6F0 stores for a sprite in none) or when
// its captured area (m_sAreaString, at +0x1C) is `sAreaString`, compared
// case-insensitively (CompareStrings 0x7E8182 is lstrcmpi; the sentinel test
// is the case-sensitive strcmp 0x7E7A54). The argument is a by-value CString:
// the callee destroys its own copy (SEH entry 0x818E58; the CString
// destructor 0x7FCC1A is called at 0x50D6AE and 0x50D6D3) and returns
// with `ret 4`.
//
// The exports leave the function unnamed; the callers are its identity.
// Every call site passes the CMessageSpriteUpdate it just built in ecx
// (ctor 0x50C260) and the body reads no other member. All six call sites
// -- three in CInfGame::sub_5C4AD0, three in
// CScreenWorldMap::MoveToArea -- are in the multiplayer-only blocks both
// functions leave unported (docs/adr/0002-single-player-only.md), so the
// body is dormant in single player; the unit test in
// tests/test_message_sprite_update.cpp covers it directly.
//
// 0x50D660
BOOL CMessageSpriteUpdate::sub_50D660(CString sAreaString)
{
    // The sentinel is a plain strcmp, so "no_area" is not it and is treated
    // as an ordinary area name below.
    if (strcmp(m_sAreaString, "NO_AREA") == 0) {
        return TRUE;
    }

    if (_stricmp(sAreaString, m_sAreaString) == 0) {
        return TRUE;
    }

    return FALSE;
}

// 0x50D6F0
void CMessageSpriteUpdate::Run()
{
    CGameSprite* pSprite;

    auto finish = [&]() {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->sub_75F3D0((field_85 & 0x1) != 0 ? 1 : 0);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    };

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (pSprite->GetObjectType() != CGameObject::TYPE_SPRITE) {
        finish();
        return;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // A full update from another player's machine is applied directly;
    // otherwise it is only applied while a cutscene runs on the host
    // (De Morgan form of the exe's provider / local-player check).
    if (g_pChitin->cNetwork.m_nServiceProvider == 0
        || g_pChitin->cNetwork.m_idLocalPlayer == pSprite->m_remotePlayerID) {
        if (pGame->GetGameSave()->m_cutScene != 1 || g_pChitin->cNetwork.m_bIsHost != 0) {
            finish();
            return;
        }
    }

    // Re-capture ladder: field groups whose mask bit is CLEAR are refreshed
    // from the local sprite before the update is applied. The old m_pPath is
    // overwritten without being deleted (matching the exe).
    if ((field_108 & 0x400) == 0) {
        if (pSprite->m_pArea == NULL) {
            m_sAreaString = "NO_AREA";
        } else {
            CResRef resRef;
            resRef = pSprite->m_pArea->m_resRef;
            resRef.CopyToString(m_sAreaString);
        }
    }

    if ((field_108 & 0x2) == 0) {
        m_ptPosition = pSprite->GetPos();
    }

    if ((field_108 & 0x100) == 0) {
        m_nSequence = pSprite->m_nSequence;
    }

    if ((field_108 & 0x200) == 0) {
        m_nFacing = pSprite->m_nDirection;
    }

    if ((field_108 & 0x4) == 0) {
        m_dwState = pSprite->GetDerivedStats()->m_generalState;
    }

    if ((field_108 & 0x1) == 0) {
        m_nMoveScale = pSprite->GetAnimation()->GetMoveScale();
        m_ptDest = pSprite->m_curDest;

        if (pSprite->m_pArea != NULL) {
            m_nPath = pSprite->m_nPath;
            m_currPath = pSprite->m_currPath;

            if (pSprite->m_pPath == NULL) {
                m_nPath = 0;
                m_currPath = 0;
            }

            if (m_nPath > 0) {
                m_pPath = new LONG[m_nPath];
                memcpy(m_pPath, pSprite->m_pPath, sizeof(LONG) * m_nPath);
            }
        } else {
            m_nPath = 0;
            m_pPath = NULL;
            m_currPath = 0;
        }
    }

    if ((field_108 & 0x8) != 0) {
        if (m_nHitPoints > 0 && pSprite->GetBaseStats()->m_hitPoints <= 0
            && pSprite->GetVertListType() == CGameObject::LIST_BACK) {
            pSprite->MoveToFront();
        }
    } else {
        m_nHitPoints = pSprite->GetBaseStats()->m_hitPoints;
        m_nMaxHitPoints = pSprite->GetDerivedStats()->m_nMaxHitPoints;
    }

    if ((field_108 & 0x800) == 0) {
        field_60 = pSprite->GetBaseStats()->m_flags;
    }

    if (strcmp(m_sAreaString, "NO_AREA") == 0) {
        // The sprite is nowhere: detach it, then make the visible area the
        // first party member's area (single machine) or the first loaded
        // area (connected).
        pGame->m_bInAreaTransition = TRUE;
        pSprite->RemoveFromArea();
        pGame->m_bInAreaTransition = FALSE;

        CGameArea* pCurArea = pGame->m_gameAreas[pGame->m_visibleArea];
        if (pCurArea->m_nCharacters == 0) {
            pGame->UnselectAll();
            pCurArea->m_bPicked = FALSE;
            pCurArea->m_iPicked = CGameObjectArray::INVALID_INDEX;
            pCurArea->m_nToolTip = 0;
            pCurArea->OnDeactivation();

            if (g_pChitin->cNetwork.m_nServiceProvider == 0) {
                for (int i = 0; i < 6; i++) {
                    LONG nCharacterId = pGame->m_characters[i];
                    if (nCharacterId == CGameObjectArray::INVALID_INDEX) {
                        continue;
                    }

                    CGameObject* pCharacter;

                    BYTE rcShare;
                    do {
                        rcShare = pGame->GetObjectArray()->GetShare(nCharacterId,
                            CGameObjectArray::THREAD_ASYNCH,
                            &pCharacter,
                            INFINITE);
                    } while (rcShare == CGameObjectArray::SHARED
                        || rcShare == CGameObjectArray::DENIED);

                    if (rcShare != CGameObjectArray::SUCCESS) {
                        continue;
                    }

                    if (pCharacter->m_pArea != NULL) {
                        pGame->m_visibleArea = pCharacter->m_pArea->m_id;
                        pGame->m_gameAreas[pGame->m_visibleArea]->OnActivation();

                        pGame->GetObjectArray()->ReleaseShare(nCharacterId,
                            CGameObjectArray::THREAD_ASYNCH,
                            INFINITE);
                        break;
                    }

                    pGame->GetObjectArray()->ReleaseShare(nCharacterId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);
                }
            } else {
                for (SHORT i = 0; i < CINFGAME_MAX_AREAS; i++) {
                    CGameArea* pArea = pGame->m_gameAreas[i];
                    if (pArea != NULL) {
                        pGame->m_visibleArea = static_cast<BYTE>(i);
                        pArea->OnActivation();
                    }
                }
            }
        }

        static_cast<CBaldurEngine*>(g_pBaldurChitin->pActiveEngine)->UpdatePersonalItemStatus(m_targetId);

        finish();
        return;
    }

    // -------------------------------------------------------------------------

    // The remaining phases run for a named area.
    CGameArea* pNewArea = pGame->GetArea(m_sAreaString);

    pSprite->GetDerivedStats()->m_generalState = m_dwState;
    if ((pSprite->GetBaseStats()->m_generalState & 0x800) != 0 && (m_dwState & 0x800) == 0) {
        pSprite->GetBaseStats()->m_generalState &= ~0x800;
    }

    if ((field_108 & 0x8000) != 0) {
        CDerivedStats* pDerived = pSprite->GetDerivedStats();

        if ((pDerived->m_spellStates[63] && !m_spellStates[63])
            || (pDerived->m_spellStates[66] && !m_spellStates[66])) {
            pDerived->m_nMirrorImages = 0;
        }

        if ((pDerived->m_spellStates[18] && !m_spellStates[18])
            || (pDerived->m_spellStates[19] && !m_spellStates[19])) {
            pDerived->m_nStoneSkins = 0;

            for (BYTE i = 0; i < 8; i++) {
                BYTE color = (i < 7) ? pSprite->GetBaseStats()->m_colors[i]
                                     : pSprite->GetBaseStats()->m_effectVersion;
                pSprite->GetAnimation()->SetColorRange(i, color);
            }

            pSprite->GetAnimation()->ClearColorEffectsAll();
        }

        pDerived->m_spellStates = m_spellStates;
    }

    if ((field_108 & 0x10000) != 0) {
        memcpy(pSprite->GetBaseStats()->m_skills, m_baseSkills, sizeof(m_baseSkills));
        memcpy(pSprite->GetDerivedStats()->m_nSkills, m_skills, sizeof(m_skills));
        pSprite->GetBaseStats()->field_2FF = field_106;
    }

    if ((field_108 & 0x1000) != 0) {
        pSprite->GetBaseStats()->m_fadeSpeed = m_nFadeSpeed;
    }

    if ((field_108 & 0x4000) != 0) {
        pSprite->GetDerivedStats()->m_nTranslucent = m_nTranslucent;
    }

    if ((field_108 & 0x2000) != 0) {
        CDerivedStats* pDerived = pSprite->GetDerivedStats();

        for (BYTE i = 0; i < 32; i++) {
            if (pDerived->m_visualEffects[i] && !m_visualEffects[i]) {
                if (i == 24) {
                    pSprite->InitBlur();
                } else if (i != 25) {
                    pSprite->field_7548[i].SequenceSet(0);
                    pSprite->field_7548[i].FrameSet(0);
                }
            } else if (!pDerived->m_visualEffects[i] && m_visualEffects[i]) {
                pSprite->field_9088[i].Stop();
            }
        }

        pDerived->m_visualEffects = m_visualEffects;
    }

    if ((pNewArea != NULL && pSprite->m_pArea == pNewArea)
        || g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(CResRef(m_sAreaString), 1010, TRUE) == NULL) {
        // The sprite is already in the destination area, or the destination
        // resource does not exist: only the named-creature update runs below.
    } else if (pSprite->m_pArea != NULL) {
        // Leave the sprite's current area for the new one via a
        // LEAVEAREALUA action. (The exe's temporary script-name string here
        // is dead and is not reproduced.)
        CAIAction action(CAIACTION_LEAVEAREALUA, m_ptPosition, 0, 1);
        action.SetString1(m_sAreaString);
        pSprite->ClearActions(FALSE);
        pSprite->m_interrupt = TRUE;
        pSprite->SetCurrAction(action);
        pSprite->ExecuteAction();

        CGameArea* pCurArea = pGame->m_gameAreas[pGame->m_visibleArea];
        if (pCurArea->m_nCharacters == 0) {
            pGame->UnselectAll();
            pCurArea->m_bPicked = FALSE;
            pCurArea->m_iPicked = CGameObjectArray::INVALID_INDEX;
            pCurArea->m_nToolTip = 0;
            pCurArea->OnDeactivation();
            pGame->m_visibleArea = pSprite->m_pArea->m_id;
            pGame->m_gameAreas[pGame->m_visibleArea]->OnActivation();
        }
    } else {
        // Area-less sprite: rebuild the animation for the sprite's
        // gender/race/class animation bits, then spawn it into the
        // destination area. Out-of-range gender/race/class values skip the
        // rebuild but not the spawn.
        const CAIObjectType& typeAI = pSprite->GetAIType();

        if (typeAI.m_nGender == 1 || typeAI.m_nGender == 2) {
            static const LONG RACE_BITS[7] = { 0, 1, 1, 2, 3, 2, 5 };
            static const LONG CLASS_BITS[11]
                = { 0x100, 0x300, 0, 0, 0x100, 0x100, 0x100, 0x100, 0x300, 0x200, 0x200 };

            if (typeAI.m_nRace >= 1 && typeAI.m_nRace <= 7
                && typeAI.m_nClass >= 1 && typeAI.m_nClass <= 11) {
                LONG nAnimationID = 0x6000
                    | ((typeAI.m_nGender == 2) ? 0x10 : 0)
                    | RACE_BITS[typeAI.m_nRace - 1]
                    | CLASS_BITS[typeAI.m_nClass - 1];

                pSprite->GetBaseStats()->m_animationType = static_cast<short>(nAnimationID);
                pSprite->GetBaseStats()->field_22 = 0;

                CGameAnimation* pAnimation = pSprite->GetAnimation();
                if (pAnimation->m_animation != NULL) {
                    delete pAnimation->m_animation;
                }

                pAnimation->m_animation = CGameAnimationType::SetAnimationType(
                    static_cast<USHORT>(nAnimationID), pSprite->GetBaseStats()->m_colors, 0);
            }
        }

        if (pNewArea == NULL) {
            pNewArea = pGame->LoadArea(CString(m_sAreaString), 0xff, FALSE, FALSE);
        }

        if (pNewArea != NULL) {
            BYTE personalSpace = pSprite->GetAnimation()->GetPersonalSpace();

            CPoint ptTile(m_ptPosition.x / 16, m_ptPosition.y / 12);
            CPoint ptOpen = pNewArea->m_search.GetNearestOpenSquare(ptTile,
                pSprite->GetTerrainTable(),
                personalSpace,
                m_nFacing);
            CPoint ptSpawn(16 * ptOpen.x + 8, 12 * ptOpen.y + 6);

            pGame->m_bInAreaTransition = TRUE;
            pSprite->AddToArea(pNewArea, ptSpawn, 0, CGameObject::LIST_FRONT);
            pGame->m_bInAreaTransition = FALSE;
        }
    }

    // Named creature bookkeeping and the sequence/path update only run for a
    // sprite that ended up in an area.
    if (pSprite->m_pArea != NULL) {
        CString sScriptName(pSprite->GetScriptName());

        CNamedCreatureVariableHash* pNamedCreatures = pSprite->GetArea()->GetNamedCreatures();
        if (pNamedCreatures->FindKey(sScriptName) == NULL) {
            CVariable variable;
            variable.SetName(CString(pSprite->GetScriptName()));
            variable.m_intValue = pSprite->m_id;
            pNamedCreatures->AddKey(variable);
        } else {
            // Tile of a path's last node (the search grid is 320 squares
            // wide; node indices are row-major from the bottom), or the
            // fallback point's tile when there is no path.
            auto pathTile = [](SHORT nPath, LONG* pPath, const CPoint& ptFallback) -> CPoint {
                if (nPath > 0 && pPath != NULL) {
                    LONG node = pPath[nPath - 1];
                    return CPoint(node % 320, 320 - node / 320 - 1);
                }

                return CPoint(ptFallback.x / 16, ptFallback.y / 12);
            };

            // 10 (the exe's constant at 0x85bbbd) marks the standing path
            // sequence.
            const SHORT SEQUENCE_PATH = 10;

            if (m_nSequence != SEQUENCE_PATH && pSprite->m_nSequence != SEQUENCE_PATH) {
                BYTE sequence = static_cast<BYTE>(m_nSequence);
                pSprite->CheckSequence(sequence);
                pSprite->SetSequence(sequence);

                if (m_nHitPoints > 0) {
                    CPoint ptMsgTile(m_ptPosition.x / 16, m_ptPosition.y / 12);

                    CPoint ptPos = pSprite->GetPos();
                    CPoint ptSpriteTile(ptPos.x / 16, ptPos.y / 12);

                    if (CAIUtil::CountSquares(ptSpriteTile, ptMsgTile) >= 2) {
                        pSprite->JumpToPoint(m_ptPosition, FALSE);
                    }
                }

                pSprite->SetDirection(m_nFacing);
            } else if (m_nSequence != SEQUENCE_PATH) {
                // The sprite walks a path while the update carries none:
                // re-align it to the message position when it strayed.
                CPoint ptDestTile = pathTile(pSprite->m_nPath, pSprite->m_pPath, pSprite->m_curDest);

                if (m_nHitPoints > 0) {
                    CPoint ptMsgTile(m_ptPosition.x / 16, m_ptPosition.y / 12);

                    if (CAIUtil::CountSquares(ptDestTile, ptMsgTile) >= 2) {
                        BYTE sequence = static_cast<BYTE>(m_nSequence);
                        pSprite->CheckSequence(sequence);
                        pSprite->SetSequence(sequence);
                        pSprite->JumpToPoint(m_ptPosition, FALSE);
                        pSprite->SetDirection(m_nFacing);
                    }
                }
            } else {
                CPoint ptMsgEnd = pathTile(m_nPath, m_pPath, m_ptDest);

                CPoint ptPos = pSprite->GetPos();
                CPoint ptSpriteTile(ptPos.x / 16, ptPos.y / 12);

                BOOL bFollowPath = (CAIUtil::CountSquares(ptSpriteTile, ptMsgEnd) >= 2)
                    && (m_nHitPoints > 0) && (m_pPath != NULL) && (m_nPath > 0);

                if (pSprite->m_nSequence == SEQUENCE_PATH) {
                    // Both walk: only re-align when the walked ends differ.
                    CPoint ptSpriteEnd = pathTile(pSprite->m_nPath, pSprite->m_pPath, pSprite->m_curDest);
                    bFollowPath = (CAIUtil::CountSquares(ptSpriteEnd, ptMsgEnd) >= 2)
                        && (m_nHitPoints > 0) && (m_pPath != NULL) && (m_nPath > 0);
                }

                if (bFollowPath) {
                    pSprite->JumpToPoint(m_ptPosition, FALSE);

                    BYTE sequence = static_cast<BYTE>(m_nSequence);
                    pSprite->CheckSequence(sequence);
                    pSprite->SetSequence(sequence);

                    pSprite->SetPath(m_pPath, m_nPath);
                    pSprite->m_currPath = m_currPath;
                    pSprite->InitializeWalkingSound();

                    m_pPath = NULL;
                }
            }
        }

        // Recompute the walking step when the move scale changed.
        CPoint ptDest = pSprite->m_posDest;
        CPoint ptPos = pSprite->GetPos();

        if (pSprite->GetAnimation()->GetMoveScale() != m_nMoveScale
            && pSprite->m_pPath != NULL) {
            pSprite->GetAnimation()->SetMoveScale(m_nMoveScale);

            LONG dx = ptDest.x - ptPos.x;
            LONG dy = ptDest.y - ptPos.y;
            LONG nDistance = static_cast<LONG>(sqrt(static_cast<double>(dy * dy * 16 / 9 + dx * dx)) + 0.5);

            if (nDistance != 0) {
                pSprite->m_posDelta.x = static_cast<LONG>(dx * 1024 * static_cast<UINT>(m_nMoveScale)) / nDistance;
                pSprite->m_posDelta.y = static_cast<LONG>(dy * 4 / 3 * 1024 * static_cast<UINT>(m_nMoveScale)) / nDistance;
            } else {
                pSprite->m_posDelta.x = 0;
                pSprite->m_posDelta.y = 0;
            }
        }
    }

    pSprite->GetBaseStats()->m_hitPoints = m_nHitPoints;
    pSprite->GetDerivedStats()->m_nMaxHitPoints = m_nMaxHitPoints;
    pSprite->GetBaseStats()->m_flags = field_60;

    if ((field_108 & 0x10) != 0) {
        CDerivedStats* pDerived = pSprite->GetDerivedStats();

        pDerived->field_6 = field_64;
        pDerived->field_8 = field_66;
        pDerived->field_A = field_68;
        pDerived->field_C = field_6A;
        pDerived->m_nACCrushingMod = m_nACCrushingMod;
        pDerived->m_nACMissileMod = m_nACMissileMod;
        pDerived->m_nACPiercingMod = m_nACPiercingMod;
        pDerived->m_nACSlashingMod = m_nACSlashingMod;
    }

    if ((field_108 & 0x80) != 0) {
        pSprite->m_nHPCONBonusTotalOld = m_nHPCONBonusTotalOld;
        pSprite->m_bLevelUp = m_bLevelUp;
    }

    if ((field_108 & 0x40) != 0) {
        CAIObjectType typeAI;
        typeAI.Set(pSprite->GetAIType());
        typeAI.SetEnemyAlly(m_nEnemyAlly);
        pSprite->SetAIType(typeAI, 0, 0);

        typeAI.Set(pSprite->m_liveTypeAI);
        typeAI.SetEnemyAlly(m_nEnemyAllyLive);
        pSprite->m_liveTypeAI.Set(typeAI);

        typeAI.Set(pSprite->m_startTypeAI);
        typeAI.SetEnemyAlly(m_nEnemyAllyStart);
        pSprite->m_startTypeAI.Set(typeAI);

        pSprite->m_moraleFailure = m_bMoralFailure;
    }

    if ((field_108 & 0x20) != 0) {
        LONG* pIconIds = static_cast<LONG*>(field_76);
        BOOL bRebuild = (pSprite->m_portraitIcons.GetCount() != field_74);

        if (!bRebuild) {
            POSITION pos = pSprite->m_portraitIcons.GetHeadPosition();

            for (SHORT i = 0; i < field_74; i++) {
                if (pos == NULL) {
                    break;
                }

                if (static_cast<LONG>(reinterpret_cast<INT_PTR>(pSprite->m_portraitIcons.GetNext(pos)))
                    != pIconIds[i]) {
                    bRebuild = TRUE;
                    break;
                }
            }
        }

        if (bRebuild) {
            pSprite->m_portraitIcons.RemoveAll();

            for (SHORT i = 0; i < field_74; i++) {
                pSprite->m_portraitIcons.AddTail(reinterpret_cast<int*>(pIconIds[i]));
            }
        }
    }

    static_cast<CBaldurEngine*>(g_pBaldurChitin->pActiveEngine)->UpdateCharacterStatus(m_targetId);
    static_cast<CBaldurEngine*>(g_pBaldurChitin->pActiveEngine)->UpdatePersonalItemStatus(m_targetId);

    finish();
}

// -----------------------------------------------------------------------------

// 0x4F6390
CMessageStartFollow::CMessageStartFollow(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x40A0D0
SHORT CMessageStartFollow::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageStartFollow::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x40A0F0
BYTE CMessageStartFollow::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_FOLLOW;
}

// 0x50EEE0
void CMessageStartFollow::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 24971
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 24991
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // NOTE: Missing trailing guard.
    } else {
        *dwSize = 0;
    }
}

// 0x50EFE0
BOOL CMessageStartFollow::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25043
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50F060
void CMessageStartFollow::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_followStart = 1;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// FIXME: `src` and `dest` should references.
//
// 0x4F63B0
CMessageStartScroll::CMessageStartScroll(CGameArea* pArea, CPoint src, CPoint dest, BYTE speed, LONG caller, LONG target)
    : CMessage(caller, target)
{
    if (pArea != NULL) {
        pArea->m_resRef.CopyToString(m_sAreaString);
    } else {
        m_sAreaString = "";
    }

    m_src = src;
    m_dest = dest;
    m_speed = speed;
}

// 0x45F580
CMessageStartScroll::~CMessageStartScroll()
{
}

// 0x453510
SHORT CMessageStartScroll::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageStartScroll::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x40A0F0
BYTE CMessageStartScroll::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_SCROLL;
}

// 0x50F100
void CMessageStartScroll::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25144
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        BYTE nAreaStringLength = static_cast<BYTE>(m_sAreaString.GetLength());

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BYTE)
            + nAreaStringLength
            + sizeof(LONG)
            + sizeof(LONG)
            + sizeof(LONG)
            + sizeof(LONG)
            + sizeof(BYTE);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 25171
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BYTE*>(*pData + cnt) = nAreaStringLength;
        cnt += sizeof(BYTE);

        memcpy(*pData + cnt, m_sAreaString.GetBuffer(nAreaStringLength), nAreaStringLength);
        cnt += nAreaStringLength;

        *reinterpret_cast<LONG*>(*pData + cnt) = m_src.x;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_src.y;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_dest.x;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_dest.y;
        cnt += sizeof(LONG);

        *reinterpret_cast<BYTE*>(*pData + cnt) = m_speed;
        cnt += sizeof(BYTE);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 25210
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x50F2C0
BOOL CMessageStartScroll::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25241
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    BYTE nAreaStringLength = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    CHAR szAreaString[9];
    memcpy(szAreaString, pData + cnt, nAreaStringLength);
    cnt += nAreaStringLength;

    CString sTempString(szAreaString, nAreaStringLength);
    m_sAreaString = sTempString;

    m_src.x = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_src.y = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_dest.x = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_dest.y = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_speed = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50F420
void CMessageStartScroll::Run()
{
    if (m_sAreaString.GetLength() > 0) {
        CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(m_sAreaString);
        if (pArea != NULL || g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(CResRef(m_sAreaString), 1010, TRUE) == NULL) {
            if (pArea != g_pBaldurChitin->GetObjectGame()->GetVisibleArea()) {
                g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_bPicked = FALSE;
                g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_iPicked = CGameObjectArray::INVALID_INDEX;
                g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_nToolTip = 0;
                g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->OnDeactivation();
                g_pBaldurChitin->GetObjectGame()->m_visibleArea = pArea->m_id;
                g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->OnActivation();
            }
        } else {
            pArea = g_pBaldurChitin->GetObjectGame()->LoadArea(m_sAreaString, -1, FALSE, FALSE);
            g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_bPicked = FALSE;
            g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_iPicked = CGameObjectArray::INVALID_INDEX;
            g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_nToolTip = 0;
            g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->OnDeactivation();
            g_pBaldurChitin->GetObjectGame()->m_visibleArea = pArea->m_id;
            g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->OnActivation();
        }

        if (pArea != NULL) {
            pArea->GetInfinity()->SetViewPosition(m_src.x, m_src.y, TRUE);
        }
    }

    g_pBaldurChitin->m_pEngineWorld->StartScroll(m_dest, m_speed);
}

// -----------------------------------------------------------------------------

// 0x4F6480
CMessageStopActions::CMessageStopActions(LONG caller, LONG target, CGameSprite* pSprite)
    : CMessage(caller, target)
{
    if (pSprite != NULL) {
        pSprite->DropPath();
        pSprite->DropSearchRequest();
        pSprite->ClearActions(FALSE);
        pSprite->SetCurrAction(CAIAction::NULL_ACTION);
        pSprite->SetIdleSequence();
        pSprite->m_targetPoint.x = -1;
        pSprite->m_targetPoint.y = -1;
    }
}

// 0x4088A0
SHORT CMessageStopActions::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageStopActions::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4088B0
BYTE CMessageStopActions::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STOP_ACTIONS;
}

// 0x50F860
void CMessageStopActions::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25556
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 25576
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 25596
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x50F980
BOOL CMessageStopActions::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25624
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50F9F0
void CMessageStopActions::Run()
{
    CGameAIBase* pAIBase;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pAIBase),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pAIBase->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pAIBase);
            pSprite->DropPath();
            pSprite->DropSearchRequest();
            pSprite->ClearActions(FALSE);
            pSprite->SetCurrAction(CAIAction::NULL_ACTION);
            pSprite->SetIdleSequence();
            pSprite->m_targetPoint.x = -1;
            pSprite->m_targetPoint.y = -1;
        } else if ((pAIBase->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            pAIBase->ClearActions(FALSE);
            pAIBase->SetCurrAction(CAIAction::NULL_ACTION);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6520
CMessageStopFollow::CMessageStopFollow(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x40A0D0
SHORT CMessageStopFollow::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageStopFollow::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x409810
BYTE CMessageStopFollow::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STOP_FOLLOW;
}

// 0x50FB00
void CMessageStopFollow::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25731
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 25751
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // NOTE: Missing trailing guard.
    } else {
        *dwSize = 0;
    }
}

// 0x50FC00
BOOL CMessageStopFollow::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25803
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50FC80
void CMessageStopFollow::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_followStart = 0;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6720
CMessageTriggerStatus::CMessageTriggerStatus(DWORD flags, WORD trapActivated, WORD trapDetected, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_dwFlags = flags;
    m_trapActivated = trapActivated;
    m_trapDetected = trapDetected;
}

// 0x43E170
SHORT CMessageTriggerStatus::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageTriggerStatus::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x466210
BYTE CMessageTriggerStatus::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_TRIGGER_STATUS;
}

// 0x5105B0
void CMessageTriggerStatus::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26399
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(remoteObjectID)
            + sizeof(LONG)
            + sizeof(DWORD)
            + sizeof(WORD)
            + sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 26422
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<DWORD*>(*pData + cnt) = m_dwFlags;
        cnt += sizeof(DWORD);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_trapActivated;
        cnt += sizeof(WORD);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_trapDetected;
        cnt += sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 26452
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5106F0
BOOL CMessageTriggerStatus::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26480
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    m_dwFlags = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    m_trapActivated = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    m_trapDetected = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x510790
void CMessageTriggerStatus::Run()
{
    CGameTrigger* pTrigger;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pTrigger),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        // DEVIATION: The door and the container send this message for their
        // own trap as well (0x486A44, 0x47CD76), and the original writes the
        // trigger's fields over whatever they keep there (a door's search
        // square pointer). Their own status message carries the same values.
        if (pTrigger->m_objectType == CGameObject::TYPE_TRIGGER) {
            pTrigger->m_dwFlags = m_dwFlags;
            pTrigger->m_trapActivated = m_trapActivated;
            pTrigger->m_trapDetected = m_trapDetected;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6760
CMessageUnlock::CMessageUnlock(DWORD flags, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_dwFlags = flags;
}

// 0x40A0D0
SHORT CMessageUnlock::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageUnlock::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x466F80
BYTE CMessageUnlock::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_UNLOCK;
}

// 0x510840
void CMessageUnlock::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26595
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(DWORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 26616
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<DWORD*>(*pData + cnt) = m_dwFlags;
        cnt += sizeof(DWORD);

        // NOTE: Missing trailing guard.
    } else {
        *dwSize = 0;
    }
}

// 0x510950
BOOL CMessageUnlock::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 22625
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_dwFlags = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    // NOTE: The exe (0x5109C4 hit path, 0x5109CD miss path) never re-reads
    // dwSize after the pData guard at 0x51096D -- no trailing size assert.

    return TRUE;
}

// 0x5109E0
void CMessageUnlock::Run()
{
    CGameAIBase* pAIBase;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pAIBase),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pAIBase->GetObjectType() == CGameObject::TYPE_DOOR) {
            CGameDoor* pDoor = static_cast<CGameDoor*>(pAIBase);

            // NOTE: The exe computes `(door ^ msg) & 2 ^ door` (0x510A54-
            // 0x510A66); the mask form below is the same expression.
            pDoor->m_dwFlags = (pDoor->m_dwFlags & ~0x2) | (m_dwFlags & 0x2);

            CMessageDoorStatus* pMessage = new CMessageDoorStatus(pDoor,
                m_targetId,
                m_targetId);

            g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);
        } else if (pAIBase->GetObjectType() == CGameObject::TYPE_CONTAINER) {
            CGameContainer* pContainer = static_cast<CGameContainer*>(pAIBase);

            pContainer->SetFlags(m_dwFlags);

            CMessageContainerStatus* pMessage = new CMessageContainerStatus(pContainer->m_dwFlags,
                pContainer->m_trapActivated,
                pContainer->m_trapDetected,
                m_targetId,
                m_targetId);

            g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6780
CMessageUpdateReaction::CMessageUpdateReaction(LONG nReaction, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_nReaction = nReaction;
}

// 0x453510
SHORT CMessageUpdateReaction::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageUpdateReaction::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x45DEC0
BYTE CMessageUpdateReaction::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_UPDATE_REACTION;
}

// 0x510BA0
void CMessageUpdateReaction::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26786
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 26807
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_nReaction;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 26830
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x510CD0
BOOL CMessageUpdateReaction::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26858
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_nReaction = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x510D50
void CMessageUpdateReaction::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_reactionRoll = static_cast<BYTE>(m_nReaction);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F67A0
CMessageVerbalConstant::CMessageVerbalConstant(LONG verbalConstant, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_verbalConstant = verbalConstant;
}

// 0x453510
SHORT CMessageVerbalConstant::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageVerbalConstant::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4535E0
BYTE CMessageVerbalConstant::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_VERBAL_CONSTANT;
}

// 0x510DF0
void CMessageVerbalConstant::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26957
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 26978
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_verbalConstant;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 27001
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x510F20
BOOL CMessageVerbalConstant::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27029
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_verbalConstant = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x510FA0
void CMessageVerbalConstant::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->VerbalConstant(m_verbalConstant);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F67C0
CMessageVisibilityMapMove::CMessageVisibilityMapMove(BOOLEAN moveOn, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_moveOntoList = moveOn;
}

// 0x453510
SHORT CMessageVisibilityMapMove::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageVisibilityMapMove::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4AD370
BYTE CMessageVisibilityMapMove::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_VISIBILITY_MAP_MOVE;
}

// 0x511040
void CMessageVisibilityMapMove::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27127
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 27148
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_moveOntoList;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 27171
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x511170
BOOL CMessageVisibilityMapMove::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27199
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_moveOntoList = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x5111F0
void CMessageVisibilityMapMove::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            if (m_moveOntoList) {
                CGameArea* pArea = pSprite->GetArea();
                if (pArea != NULL) {
                    pArea->m_visibility.AddCharacter(pSprite->GetPos(),
                        pSprite->GetId(),
                        pSprite->GetVisibleTerrainTable());
                    pSprite->m_posLastVisMapEntry = pSprite->GetPos();
                }
            } else {
                CGameArea* pArea = pSprite->GetArea();
                if (pArea != NULL) {
                    pArea->m_visibility.RemoveCharacter(pSprite->GetPos(),
                        pSprite->GetId(),
                        pSprite->GetVisibleTerrainTable());
                }
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F67E0
CMessageVisualEffect::CMessageVisualEffect(BYTE nEffectType, BYTE nEffectProperty, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_nEffectType = nEffectType;
    m_nEffectProperty = nEffectProperty;
}

// 0x453510
SHORT CMessageVisualEffect::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageVisualEffect::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4AA6C0
BYTE CMessageVisualEffect::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_VISUAL_EFFECT;
}

// 0x511310
void CMessageVisualEffect::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27347
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BYTE)
            + sizeof(BYTE);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 27369
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BYTE*>(*pData + cnt) = m_nEffectType;
        cnt += sizeof(BYTE);

        *reinterpret_cast<BYTE*>(*pData + cnt) = m_nEffectProperty;
        cnt += sizeof(BYTE);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 27395
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x511440
BOOL CMessageVisualEffect::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27423
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_nEffectType = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    m_nEffectProperty = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x5114D0
void CMessageVisualEffect::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            if (m_nEffectType == 3) {
                pSprite->GetDerivedStats()->m_nMirrorImages = m_nEffectProperty;
            } else if (m_nEffectType == 23) {
                pSprite->GetDerivedStats()->m_nStoneSkins = m_nEffectProperty;

                if (m_nEffectProperty == 0) {
                    // The exe's loop runs 8 iterations reading sprite bytes
                    // 0x5C8..0x5CF (0x51157D); m_colors is BYTE[7] at 0x5C8
                    // and 0x5CF is the adjacent m_effectVersion.
                    for (BYTE colorRange = 0; colorRange < 8; colorRange++) {
                        BYTE color = (colorRange < 7) ? pSprite->GetBaseStats()->m_colors[colorRange]
                                                      : pSprite->GetBaseStats()->m_effectVersion;
                        pSprite->GetAnimation()->SetColorRange(colorRange, color);
                    }
                    pSprite->GetAnimation()->ClearColorEffectsAll();
                } else {
                    pSprite->SetColorRange(14);
                }
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// FIXME: `dialog` should be reference.
//
// 0x4F5E30
CMessageSetDialogResRef::CMessageSetDialogResRef(CResRef dialog, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_cResRefDialog = dialog;
}

// 0x4088A0
SHORT CMessageSetDialogResRef::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageSetDialogResRef::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4B2330
BYTE CMessageSetDialogResRef::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_DIALOG_RESREF;
}

// 0x505C00
void CMessageSetDialogResRef::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    CString name;
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    PLAYER_ID player = 0;
    LONG remoteId = 0xFFFFFFFF;
    CGameObject* pObject;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc == CGameObjectArray::SUCCESS) {
        player = pObject->m_remotePlayerID;
        remoteId = pObject->m_remoteObjectID;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    // The original calls CopyToString straight on the member (0x505CED:
    // lea ecx,[esi+0xc]) -- no local CResRef temp.
    m_cResRefDialog.CopyToString(name);
    *dwSize = name.GetLength() + 9;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    (*pData)[cnt++] = static_cast<BYTE>(name.GetLength());
    memcpy(*pData + cnt, name.GetBuffer(name.GetLength()), name.GetLength());
    cnt += name.GetLength();
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x505DC0
BOOL CMessageSetDialogResRef::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // NOTE: The original also constructs an unused CAIObjectType local at
    // entry (SEH-protected, destructed on both exits); the port omits it.
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // NOTE: A miss is not fatal: the target becomes INVALID_INDEX and the
    // message is still decoded (the original returns TRUE either way).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) == TRUE) {
        m_targetId = local;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    BYTE length = pData[cnt++];
    CHAR szDialog[9] = { 0 };
    // NOTE: The original copies the wire byte (up to 255) into a 9-byte stack
    // buffer and overflows for a name longer than 8; bounded here (P4-10).
    memcpy(szDialog, pData + cnt, length > 8 ? 8 : length);
    cnt += length;
    m_cResRefDialog = CString(szDialog, length > 8 ? 8 : length);

    UTIL_ASSERT(dwSize == cnt);
    return TRUE;
}

// 0x505F50
void CMessageSetDialogResRef::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_dialog = m_cResRefDialog;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5680
CMessageEscapeArea::CMessageEscapeArea(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x4536E0
SHORT CMessageEscapeArea::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageEscapeArea::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F56A0
BYTE CMessageEscapeArea::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ESCAPE_AREA;
}

// 0x4FF4B0
void CMessageEscapeArea::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11068
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11089
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11109
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FF5D0
BOOL CMessageEscapeArea::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11137
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11160
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FF670
void CMessageEscapeArea::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_bEscapingArea = TRUE;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x48AC30
CMessageDisplayTextRefSend::CMessageDisplayTextRefSend(STRREF name, STRREF text, COLORREF nameColor, COLORREF textColor, LONG marker, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_name = name;
    m_text = text;
    m_nameColor = nameColor;
    m_textColor = textColor;
    m_marker = marker;
    m_moveToTop = FALSE;
}

// 0x40A0D0
SHORT CMessageDisplayTextRefSend::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageDisplayTextRefSend::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x489670
BYTE CMessageDisplayTextRefSend::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXTREF_SEND;
}

// 0x4FCA10
void CMessageDisplayTextRefSend::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8934
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(STRREF)
        + sizeof(STRREF)
        + sizeof(COLORREF)
        + sizeof(COLORREF)
        + sizeof(LONG)
        + sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 8962
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<STRREF*>(*pData + cnt) = m_name;
    cnt += sizeof(STRREF);

    *reinterpret_cast<STRREF*>(*pData + cnt) = m_text;
    cnt += sizeof(STRREF);

    *reinterpret_cast<COLORREF*>(*pData + cnt) = m_nameColor;
    cnt += sizeof(COLORREF);

    *reinterpret_cast<COLORREF*>(*pData + cnt) = m_textColor;
    cnt += sizeof(COLORREF);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_marker;
    cnt += sizeof(LONG);

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_moveToTop;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9003
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FCB60
BOOL CMessageDisplayTextRefSend::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9031
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    m_name = *reinterpret_cast<STRREF*>(pData + cnt);
    cnt += sizeof(STRREF);

    m_text = *reinterpret_cast<STRREF*>(pData + cnt);
    cnt += sizeof(STRREF);

    m_nameColor = *reinterpret_cast<COLORREF*>(pData + cnt);
    cnt += sizeof(COLORREF);

    m_textColor = *reinterpret_cast<COLORREF*>(pData + cnt);
    cnt += sizeof(COLORREF);

    m_marker = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_moveToTop = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 9076
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FCC30
void CMessageDisplayTextRefSend::Run()
{
    STR_RES strResName;
    STR_RES strResText;
    CString sName("");

    BYTE rc;
    CGameSprite* pSprite;

    if (m_name >= -7 && m_name != -1) {
        LONG nCharacterId = g_pBaldurChitin->GetObjectGame()->GetCharacterSlot(-2 - m_name);

        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pSprite),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            sName = pSprite->GetName();

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    } else {
        g_pBaldurChitin->GetTlkTable().Fetch(m_name, strResName);
        sName = strResName.szText;
    }

    g_pBaldurChitin->GetTlkTable().Fetch(m_text, strResText);

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (strResText.cSound.GetRes() != NULL) {
            if (strResText.cSound.m_nLooping == 0) {
                strResText.cSound.SetFireForget(TRUE);
            }

            strResText.cSound.SetChannel(14, reinterpret_cast<DWORD_PTR>(pSprite->GetArea()));

            // FIXME: Calls `GetPos` twice.
            strResText.cSound.Play(pSprite->GetPos().x,
                pSprite->GetPos().y,
                0,
                FALSE);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    g_pBaldurChitin->m_pEngineWorld->DisplayText(sName,
        strResText.szText,
        m_nameColor,
        m_textColor,
        m_marker,
        m_moveToTop);
}

// -----------------------------------------------------------------------------

// 0x4F5DF0
CMessageSetCurrentActionId::CMessageSetCurrentActionId(SHORT actionId, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_actionId = actionId;
}

// 0x453510
SHORT CMessageSetCurrentActionId::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetCurrentActionId::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5E20
BYTE CMessageSetCurrentActionId::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_CURRENT_ACTION_ID;
}

// 0x505980
void CMessageSetCurrentActionId::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16735
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 16756
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<SHORT*>(*pData + cnt) = m_actionId;
        cnt += sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 16779
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x505AB0
BOOL CMessageSetCurrentActionId::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16807
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_actionId = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 16833
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x505B60
void CMessageSetCurrentActionId::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_currentActionId = m_actionId;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F5740
CMessageFadeColor::CMessageFadeColor(BOOLEAN bFadeTo, BYTE redFade, BYTE greenFade, BYTE blueFade, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bFadeTo = bFadeTo;
    m_redFade = redFade;
    m_greenFade = greenFade;
    m_blueFade = blueFade;
}

// 0x43E170
SHORT CMessageFadeColor::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageFadeColor::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4678F0
BYTE CMessageFadeColor::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FADE_COLOR;
}

// 0x4FFDA0
void CMessageFadeColor::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11772
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = sizeof(BOOLEAN)
        + sizeof(BYTE)
        + sizeof(BYTE)
        + sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11780
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    (*pData)[cnt++] = m_bFadeTo;
    (*pData)[cnt++] = m_redFade;
    (*pData)[cnt++] = m_greenFade;
    (*pData)[cnt++] = m_blueFade;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11806
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FFE40
BOOL CMessageFadeColor::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11829
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_bFadeTo = pData[cnt++];
    m_redFade = pData[cnt++];
    m_greenFade = pData[cnt++];
    m_blueFade = pData[cnt++];

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11846
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FFEB0
void CMessageFadeColor::Run()
{
    g_pBaldurChitin->m_pEngineWorld->m_nBlackOutCountDown = 0;

    // NOTE: Uninlnie.
    g_pChitin->GetCurrentVideoMode()->SetFade(m_bFadeTo, m_redFade);

    CScreenWorld::dword_8F85BC = 3;

    // NOTE: `m_redFade` name is misleading.
    if (m_redFade < 10) {
        for (int i = 0; i < 20; i++) {
            // NOTE: Uninline.
            g_pChitin->GetCurrentVideoMode()->UpdateFade();

            g_pChitin->m_bDisplayStale = TRUE;
            SleepEx(60, FALSE);
        }
    }
}

// -----------------------------------------------------------------------------

// 0x4F6810
CMessageStartTextScreen::CMessageStartTextScreen(const CResRef& ref, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_screen = ref;
}

// 0x4088A0
SHORT CMessageStartTextScreen::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageStartTextScreen::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4535F0
BYTE CMessageStartTextScreen::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_TEXT_SCREEN;
}

// 0x5089E0
void CMessageStartTextScreen::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    CString name;
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    PLAYER_ID player = 0;
    LONG remoteId = 0xFFFFFFFF;
    CGameObject* pObject;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc == CGameObjectArray::SUCCESS) {
        player = pObject->m_remotePlayerID;
        remoteId = pObject->m_remoteObjectID;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    // The original calls CopyToString straight on the member (0x511ACD is
    // the CMessage84 twin: lea ecx,[esi+0xc]) -- no local CResRef temp.
    m_screen.CopyToString(name);
    *dwSize = name.GetLength() + 9;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    (*pData)[cnt++] = static_cast<BYTE>(name.GetLength());
    memcpy(*pData + cnt, name.GetBuffer(name.GetLength()), name.GetLength());
    cnt += name.GetLength();
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x508BA0
BOOL CMessageStartTextScreen::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // NOTE: The original also constructs an unused CAIObjectType local at
    // entry (SEH-protected, destructed on both exits); the port omits it.
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // NOTE: A miss is not fatal: the target becomes INVALID_INDEX and the
    // message is still decoded (the original returns TRUE either way).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) == TRUE) {
        m_targetId = local;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    BYTE length = pData[cnt++];
    CHAR szScreen[9] = { 0 };
    // NOTE: The original copies the wire byte (up to 255) into a 9-byte stack
    // buffer and overflows for a name longer than 8; bounded here (P4-10).
    memcpy(szScreen, pData + cnt, length > 8 ? 8 : length);
    cnt += length;
    m_screen = CString(szScreen, length > 8 ? 8 : length);

    UTIL_ASSERT(dwSize == cnt);
    return TRUE;
}

// 0x508D30
void CMessageStartTextScreen::Run()
{
    // NOTE: Unused.
    CString sScreen;

    m_screen.CopyToString(sScreen);

    g_pBaldurChitin->GetActiveEngine()->SelectEngine(g_pBaldurChitin->m_pEngineChapter);
}

// -----------------------------------------------------------------------------

// 0x453600
CMessage90::CMessage90(LONG caller, LONG target, int a3)
    : CMessage(caller, target)
{
    field_C = a3;
}

// 0x453490
CMessageSaveGame::CMessageSaveGame(STRREF strRef, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_strRef = strRef;
}

// 0x43E170
SHORT CMessageSaveGame::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageSaveGame::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4534B0
BYTE CMessageSaveGame::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SAVE_GAME;
}

// 0x504C40
void CMessageSaveGame::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    *dwSize = sizeof(STRREF);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15869
    UTIL_ASSERT(STATICBUFFERSIZE >= sizeof(STRREF));

    // NOTE: The original writes one byte of the four it declares;
    // UnmarshalMessage reads a DWORD back.
    **pData = static_cast<BYTE>(m_strRef);
}

// 0x504C80
BOOL CMessageSaveGame::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    m_strRef = *reinterpret_cast<STRREF*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH);
    return TRUE;
}

// 0x504CA0
void CMessageSaveGame::Run()
{
    if (g_pChitin->cNetwork.GetSessionOpen() && g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return;
    }

    STR_RES strRes;
    CString sName;

    // The save name is built with the tokens' text, not their strrefs.
    BOOLEAN bStrrefOn = CTlkTable::STRREF_ON;
    if (bStrrefOn == TRUE) {
        CTlkTable::STRREF_ON = FALSE;
    }

    g_pBaldurChitin->GetTlkTable().Fetch(m_strRef, strRes);
    sName.Format("000000000-%s - %s", (LPCSTR)CBaldurEngine::FetchString(39935), (LPCSTR)strRes.szText);

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_cOptions.m_nNightmareMode == TRUE) {
        STR_RES strNightmare;
        if (g_pBaldurChitin->GetTlkTable().Fetch(41363, strNightmare) == TRUE) {
            CString sSuffix;
            sSuffix.Format(" (%s)", (LPCSTR)strNightmare.szText);
            sName += sSuffix;
        }
    }

    if (bStrrefOn == TRUE) {
        CTlkTable::STRREF_ON = TRUE;
    }

    // Bit 0 of each area's flags is cleared while saving and put back after.
    DWORD areaFlags[CINFGAME_MAX_AREAS];
    for (INT nArea = 0; nArea < CINFGAME_MAX_AREAS; nArea++) {
        CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(static_cast<SHORT>(nArea));
        if (pArea != NULL) {
            areaFlags[nArea] = pArea->m_header.m_flags;
            pArea->m_header.m_flags &= ~0x1;
        }
    }

    g_pBaldurChitin->GetObjectGame()->m_sSaveGame = sName;
    CScreenCharacter::SAVE_NAME = sName;

    // DEVIATION: this save has no progress bar, so the exe goes on drawing
    // frames during it. One that starts before the save's files are in its
    // folder moves the pictures there too early, and they are gone. In the exe
    // the Sleep(100) of the picture lets a waiting frame through first; ours
    // is held back by the picture itself and would start right after it.
    platform::frame_gate::Hold hold;

    pGame = g_pBaldurChitin->GetObjectGame();
    pGame->field_366E = TRUE;
    pGame->field_50DC = 0;

    if (!g_pChitin->cVideo.m_bIs3dAccelerated) {
        if (!pGame->field_50D8) {
            pGame->SynchronousUpdate();
        }
        pGame->field_50D8 = TRUE;
    }

    if (g_pChitin->cNetwork.m_nServiceProvider == CNetwork::SERV_PROV_NULL) {
        g_pBaldurChitin->GetObjectGame()->field_50D8 = TRUE;
    } else {
        g_pBaldurChitin->GetObjectGame()->field_50D8 = FALSE;
    }

    g_pBaldurChitin->GetObjectGame()->SaveGame(FALSE, FALSE, TRUE);

    for (INT nArea = 0; nArea < CINFGAME_MAX_AREAS; nArea++) {
        CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(static_cast<SHORT>(nArea));
        if (pArea != NULL) {
            pArea->m_header.m_flags = areaFlags[nArea];
        }
    }
}

// 0x66F250
SHORT CMessage90::GetCommType()
{
    // NOTE: Strange case.
    return 5;
}

// 0x40A0E0
BYTE CMessage90::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453620
BYTE CMessage90::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_90;
}

// 0x513270
void CMessage90::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29093
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(int);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29114
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<int*>(*pData + cnt) = field_C;
        cnt += sizeof(int);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29137
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5133A0
BOOL CMessage90::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29151
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    field_C = *reinterpret_cast<int*>(pData + cnt);
    cnt += sizeof(int);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x513420
void CMessage90::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            // Only the low byte of field_C reaches sub_75F3D0 (exe
            // 0x513486 xor ecx,ecx / 0x513488 mov cl,[esi+0xC] before the
            // 0x513490 call 0x75F3D0 -- the callee reads the param as a
            // byte, 0x75F3EF mov al,[esp+0x20]).
            static_cast<CGameSprite*>(pObject)->sub_75F3D0(field_C & 0xFF);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6BE0
CMessageFloatText::CMessageFloatText(LONG caller, LONG target, STRREF strRef, BOOLEAN bSpell)
    : CMessage(caller, target)
{
    m_strRef = strRef;
    m_bSpell = bSpell;
}

// 0x453510
SHORT CMessageFloatText::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageFloatText::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453630
BYTE CMessageFloatText::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FLOAT_TEXT;
}

// 0x5134C0
void CMessageFloatText::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29222
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(STRREF)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29244
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<STRREF*>(*pData + cnt) = m_strRef;
        cnt += sizeof(STRREF);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bSpell;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29266
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5135F0
BOOL CMessageFloatText::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29280
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_strRef = *reinterpret_cast<STRREF*>(pData + cnt);
    cnt += sizeof(STRREF);

    m_bSpell = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x513680
void CMessageFloatText::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE
            || pObject->GetObjectType() == CGameObject::TYPE_DOOR) {
            if (m_bSpell) {
                STR_RES strRes;
                g_pBaldurChitin->GetTlkTable().Fetch(m_strRef, strRes);
                g_pBaldurChitin->GetTlkTable().SetToken(CRuleTables::CASTSPELL, strRes.szText);
                pObject->FloatText(39799, 10, 5);
            } else {
                pObject->FloatText(m_strRef, 0, 5);
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x453640
CMessage92::CMessage92(LONG caller, LONG target, int a3)
    : CMessage(caller, target)
{
    field_C = a3;
}

// 0x453510
SHORT CMessage92::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessage92::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453660
BYTE CMessage92::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_92;
}

// 0x513800
void CMessage92::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29361
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(int);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29382
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<int*>(*pData + cnt) = field_C;
        cnt += sizeof(int);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29405
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x513930
BOOL CMessage92::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29419
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    field_C = *reinterpret_cast<int*>(pData + cnt);
    cnt += sizeof(int);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x5139B0
void CMessage92::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            static_cast<CGameSprite*>(pObject)->sub_7615F0(field_C);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// NOTE: Inlined
CMessageMoveGlobal::CMessageMoveGlobal(const CString& sArea, const CPoint& ptStart, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_sArea = sArea;
    m_ptStart = ptStart;
}

// NOTE: The exe's 0x4670C0 destroys m_sArea (+0xC, CString_Destruct at
// 0x4670E8) then stores the CMessage vftable 0x847B40 (the inlined empty
// base destructor, 0x4670F1); the members below carry that destruction.
// 0x4670A0 (vtable slot 0 at 0x848CAC) is only the compiler's deleting
// destructor wrapper around this body.
CMessageMoveGlobal::~CMessageMoveGlobal()
{
}

// 0x453510
SHORT CMessageMoveGlobal::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageMoveGlobal::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x467090
BYTE CMessageMoveGlobal::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_MOVE_GLOBAL;
}

// 0x508DA0
void CMessageMoveGlobal::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19886
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        BYTE nAreaLength = static_cast<BYTE>(m_sArea.GetLength());

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BYTE)
            + nAreaLength
            + sizeof(LONG)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 19907
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BYTE*>(*pData + cnt) = nAreaLength;
        cnt += sizeof(BYTE);

        // DEVIATION: The original copies nAreaLength bytes from the CString
        // object itself (`lea esi, [ebx+0xC]` at 0x508E7A), so it sends the
        // name's address and part of m_ptStart. Ours sends the name, which
        // is what UnmarshalMessage reads.
        memcpy(*pData + cnt, m_sArea, nAreaLength);
        cnt += nAreaLength;

        *reinterpret_cast<LONG*>(*pData + cnt) = m_ptStart.x;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_ptStart.y;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 19937
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x508F30
BOOL CMessageMoveGlobal::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 19965
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    BYTE nAreaLength = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    m_sArea = CString(reinterpret_cast<char*>(pData + cnt), nAreaLength);
    cnt += nAreaLength;

    m_ptStart.x = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_ptStart.y = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 20000
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x509060
void CMessageMoveGlobal::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            static_cast<CGameSprite*>(pObject)->MoveGlobal(m_sArea, m_ptStart);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6270
CMessageSpawnPtActivate::CMessageSpawnPtActivate(BOOLEAN bActivate, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bActivate = bActivate;
}

// 0x453510
SHORT CMessageSpawnPtActivate::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSpawnPtActivate::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x467A70
BYTE CMessageSpawnPtActivate::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPAWNPT_ACTIVATE;
}

// 0x50AD10
void CMessageSpawnPtActivate::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21488
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 21509
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bActivate;
        cnt += sizeof(BOOLEAN);

        // NOTE: Missing trailing guard.
    } else {
        *dwSize = 0;
    }
}

// 0x50AE20
BOOL CMessageSpawnPtActivate::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21564
    UTIL_ASSERT(pData != NULL && dwSize == CNetwork::SPEC_MSG_HEADER_LENGTH
        + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(BOOLEAN));

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;
    m_bActivate = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50AEC0
void CMessageSpawnPtActivate::Run()
{
    CGameSpawning* pSpawning;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSpawning),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSpawning->GetObjectType() == CGameObject::TYPE_SPAWNING) {
            pSpawning->m_spawningObject.m_activated = m_bActivate;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6290
CMessageSpawnPtSpawn::CMessageSpawnPtSpawn(const CPoint& ptFacingTowards, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_ptFacingTowards = ptFacingTowards;
}

// 0x40A0D0
SHORT CMessageSpawnPtSpawn::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageSpawnPtSpawn::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x467BA0
BYTE CMessageSpawnPtSpawn::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPAWNPT_SPAWN;
}

// 0x50AF60
void CMessageSpawnPtSpawn::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21658
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(LONG)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 21679
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_ptFacingTowards.x;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_ptFacingTowards.y;
        cnt += sizeof(LONG);

        // NOTE: Missing trailing guard.
    } else {
        *dwSize = 0;
    }
}

// 0x50B080
BOOL CMessageSpawnPtSpawn::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21735
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        // Vanilla bails on a Find miss without storing anything (0x50B0ED
        // cmp eax,1, 0x50B0F0 jne 0x50B117, xor eax,eax at 0x50B119): no
        // INVALID_INDEX fallback, points untouched, return FALSE.
        return FALSE;
    }
    m_targetId = localObjectID;

    m_ptFacingTowards.x = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_ptFacingTowards.y = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50B120
void CMessageSpawnPtSpawn::Run()
{
    CGameSpawning* pSpawning;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSpawning),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSpawning->GetObjectType() == CGameObject::TYPE_SPAWNING) {
            pSpawning->Spawn(m_ptFacingTowards, 0);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6460
CMessageStaticStart::CMessageStaticStart(BOOLEAN bStart, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bStart = bStart;
}

// 0x453510
SHORT CMessageStaticStart::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageStaticStart::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x467C40
BYTE CMessageStaticStart::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STATIC_START;
}

// 0x50F610
void CMessageStaticStart::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25385
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    // exe 0x50F68D-0x50F69E: rc != SUCCESS -> *dwSize = 0 and return
    // (no ReleaseShare, no wire writes; same shape as SpawnPtSpawn/
    // StartFollow/StartScroll MarshalMessage)
    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    remotePlayerID = pObject->m_remotePlayerID;
    remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25406
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bStart;
    cnt += sizeof(BOOLEAN);

    // NOTE: Missing trailing guard.
}

// 0x50F720
BOOL CMessageStaticStart::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25462
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        // exe: cmp eax,1 / jne -> xor eax,eax / ret 8 at 0x50F779-0x50F79D:
        // no m_targetId store and no m_bStart read on this path, and the
        // call returns FALSE (not INVALID_INDEX).
        return FALSE;
    }

    m_targetId = localObjectID;

    m_bStart = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50F7B0
void CMessageStaticStart::Run()
{
    CGameStatic* pStatic;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pStatic),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pStatic->GetObjectType() == CGameObject::TYPE_STATIC) {
            if (m_bStart) {
                pStatic->m_header.m_dwFlags &= ~0x8;
            } else {
                pStatic->m_header.m_dwFlags |= 0x8;
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F65C0
CMessageStoreAddItem::CMessageStoreAddItem(const CResRef& store, const CCreatureFileItem& item, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_store = store;
    memcpy(&m_item, &item, sizeof(CCreatureFileItem));
}

// 0x4536E0
SHORT CMessageStoreAddItem::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageStoreAddItem::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6660
BYTE CMessageStoreAddItem::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_ADD_ITEM;
}

// 0x50FE30
void CMessageStoreAddItem::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26002
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = RESREF_SIZE
        + sizeof(CCreatureFileItem);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26011
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    memcpy(*pData + cnt, m_store.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;

    memcpy(*pData + cnt, &m_item, sizeof(CCreatureFileItem));
    cnt += sizeof(CCreatureFileItem);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26032
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x50FED0
BOOL CMessageStoreAddItem::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26056
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_store = pData + cnt;
    cnt += RESREF_SIZE;

    memcpy(&m_item, pData + cnt, sizeof(CCreatureFileItem));
    cnt += sizeof(CCreatureFileItem);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50FF30
void CMessageStoreAddItem::Run()
{
    CStore* pStore;

    if (g_pChitin->cNetwork.GetSessionHosting()) {
        pStore = g_pBaldurChitin->GetObjectGame()->GetServerStore(m_store);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 26111
        UTIL_ASSERT(pStore != NULL);

        CItem item(m_item);
        pStore->AddItemExt(item, 1);
    } else if (g_pChitin->cNetwork.GetSessionOpen()) {
        CStore::InvalidateStore(m_store);
    }

    pStore = g_pBaldurChitin->m_pEngineStore->m_pStore;
    if (pStore != NULL) {
        if (pStore->m_resRef == m_store) {
            CItem item(m_item);
            pStore->AddItemExt(item, 1);
            g_pBaldurChitin->m_pEngineStore->UpdateStoreItems();
            g_pBaldurChitin->m_pEngineStore->UpdateStoreCost();

            LONG nCharacterId = g_pBaldurChitin->m_pEngineWorld->m_internalLoadedDialog.m_characterIndex;
            if (nCharacterId != CGameObjectArray::BAD_INDEX) {
                CGameObject* pObject;

                BYTE rc;
                do {
                    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                        CGameObjectArray::THREAD_ASYNCH,
                        &pObject,
                        INFINITE);
                } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                if (rc == CGameObjectArray::SUCCESS) {
                    // NOTE: Uninline.
                    if (pObject->InControl()) {
                        g_pBaldurChitin->m_pEngineStore->UpdateMainPanel();
                    }

                    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);
                }
            }
        } else {
            pStore = g_pBaldurChitin->m_pEngineStore->m_pBag;
            if (pStore != NULL && pStore->m_resRef == m_store) {
                CItem item(m_item);
                pStore->AddItemExt(item, 1);
                g_pBaldurChitin->m_pEngineStore->UpdateGroupItems();
                g_pBaldurChitin->m_pEngineStore->UpdateGroupCost();

                LONG nCharacterId = g_pBaldurChitin->m_pEngineWorld->m_internalLoadedDialog.m_characterIndex;
                if (nCharacterId != CGameObjectArray::BAD_INDEX) {
                    CGameObject* pObject;

                    BYTE rc;
                    do {
                        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                            CGameObjectArray::THREAD_ASYNCH,
                            &pObject,
                            INFINITE);
                    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                    if (rc == CGameObjectArray::SUCCESS) {
                        // NOTE: Uninline.
                        if (pObject->InControl()) {
                            g_pBaldurChitin->m_pEngineStore->UpdateMainPanel();
                        }

                        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                            CGameObjectArray::THREAD_ASYNCH,
                            INFINITE);
                    }
                }
            }
        }
    }
}

// -----------------------------------------------------------------------------

// 0x4F6670
CMessageStoreRemoveItem::CMessageStoreRemoveItem(const CResRef& store, const CResRef& itemId, int a3, int a4, int a5, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_store = store;
    m_itemId = itemId;
    field_1C = a3;
    field_20 = a4;
    field_24 = a5;
}

// 0x848F48
SHORT CMessageStoreRemoveItem::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageStoreRemoveItem::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x47E020
BYTE CMessageStoreRemoveItem::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_REMOVE_ITEM;
}

// 0x5102B0
void CMessageStoreRemoveItem::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26219
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = RESREF_SIZE
        + RESREF_SIZE
        + sizeof(int)
        + sizeof(int)
        + sizeof(int);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26225
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    memcpy(*pData + cnt, m_store.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;

    memcpy(*pData + cnt, m_itemId.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;

    *reinterpret_cast<int*>(*pData + cnt) = field_1C;
    cnt += sizeof(int);

    *reinterpret_cast<int*>(*pData + cnt) = field_20;
    cnt += sizeof(int);

    *reinterpret_cast<int*>(*pData + cnt) = field_24;
    cnt += sizeof(int);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26247
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x510370
BOOL CMessageStoreRemoveItem::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 26270
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_store = pData + cnt;
    cnt += RESREF_SIZE;

    m_itemId = pData + cnt;
    cnt += RESREF_SIZE;

    // exe reads one zero-extended byte per field, not a dword: xor ecx,ecx /
    // mov cl,[esi+ebx] / mov [edi+1Ch],ecx at 0x5103C7/0x5103C9/0x5103D3, and the
    // same shape for field_20 (0x5103CF/0x5103D6/0x5103D9) and field_24
    // (0x5103D1/0x5103DC/0x5103E0). cnt still advances 4 per field.
    field_1C = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(int);

    field_20 = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(int);

    field_24 = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(int);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x5103F0
void CMessageStoreRemoveItem::Run()
{
    CStore* pStore;

    if (g_pChitin->cNetwork.GetSessionHosting()) {
        pStore = g_pBaldurChitin->GetObjectGame()->GetServerStore(m_store);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 26322
        UTIL_ASSERT(pStore != NULL);

        if (pStore->GetItemIndex(m_itemId) != INT_MAX) {
            pStore->RemoveItemExt(m_itemId,
                field_1C,
                field_20,
                field_24,
                NULL);
        }
    } else if (g_pChitin->cNetwork.GetSessionOpen()) {
        CStore::InvalidateStore(m_store);
    }

    pStore = g_pBaldurChitin->m_pEngineStore->m_pStore;
    if (pStore != NULL) {
        if (pStore->m_resRef == m_store) {
            if (pStore->GetItemIndex(m_itemId) != INT_MAX) {
                pStore->RemoveItemExt(m_itemId,
                    field_1C,
                    field_20,
                    field_24,
                    NULL);

                g_pBaldurChitin->m_pEngineStore->UpdateStoreItems();
                g_pBaldurChitin->m_pEngineStore->UpdateStoreCost();
                g_pBaldurChitin->m_pEngineStore->UpdateMainPanel();
            }
        } else {
            pStore = g_pBaldurChitin->m_pEngineStore->m_pBag;
            if (pStore != NULL && pStore->m_resRef == m_store) {
                if (pStore->GetItemIndex(m_itemId) != INT_MAX) {
                    pStore->RemoveItemExt(m_itemId,
                        field_1C,
                        field_20,
                        field_24,
                        NULL);

                    g_pBaldurChitin->m_pEngineStore->UpdateGroupItems();
                    g_pBaldurChitin->m_pEngineStore->UpdateGroupCost();
                    g_pBaldurChitin->m_pEngineStore->UpdateMainPanel();
                }
            }
        }
    }
}

// -----------------------------------------------------------------------------

// 0x4F5780
CMessageFamiliarAdd::CMessageFamiliarAdd(BOOLEAN bFamiliarAdd, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bFamiliarAdd = bFamiliarAdd;
}

// 0x43E170
SHORT CMessageFamiliarAdd::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageFamiliarAdd::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453480
BYTE CMessageFamiliarAdd::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FAMILIAR_ADD;
}

// 0x4FFF90
void CMessageFamiliarAdd::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11921
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11944
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bFamiliarAdd;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11967
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5000C0
BOOL CMessageFamiliarAdd::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11994
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    m_bFamiliarAdd = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12021
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x500170
void CMessageFamiliarAdd::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            if (pSprite->m_bGlobal) {
                if (m_bFamiliarAdd) {
                    pSprite->SetAIType(CAIObjectType(CAIObjectType::EA_FAMILIAR), TRUE, FALSE);
                    g_pBaldurChitin->GetObjectGame()->AddCharacterToFamiliars(m_targetId);
                } else {
                    pSprite->SetAIType(CAIObjectType(CAIObjectType::EA_NEUTRAL), TRUE, FALSE);
                    g_pBaldurChitin->GetObjectGame()->RemoveCharacterFromFamiliars(m_targetId);
                }
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F57A0
CMessageFamiliarRemoveResRef::CMessageFamiliarRemoveResRef(const CResRef& resRef, BYTE nAlignment, BYTE nLevel, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_resRef = resRef;
    m_nAlignment = nAlignment;
    m_nLevel = nLevel;
}

// 0x4536E0
SHORT CMessageFamiliarRemoveResRef::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageFamiliarRemoveResRef::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5820
BYTE CMessageFamiliarRemoveResRef::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FAMILIAR_REMOVE_RESREF;
}

// 0x500320
void CMessageFamiliarRemoveResRef::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12100
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = RESREF_SIZE
        + sizeof(BYTE)
        + sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12107
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    memcpy(*pData + cnt, m_resRef.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;

    *reinterpret_cast<BYTE*>(*pData + cnt) = m_nAlignment;
    cnt += sizeof(BYTE);

    *reinterpret_cast<BYTE*>(*pData + cnt) = m_nLevel;
    cnt += sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12129
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5003C0
BOOL CMessageFamiliarRemoveResRef::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12152
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_resRef = pData + cnt;
    cnt += RESREF_SIZE;

    m_nAlignment = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    m_nLevel = *reinterpret_cast<BYTE*>(pData + cnt);
    cnt += sizeof(BYTE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12165
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x500440
void CMessageFamiliarRemoveResRef::Run()
{
    g_pBaldurChitin->GetObjectGame()->RemoveFamiliarResRef(m_resRef,
        m_nAlignment,
        m_nLevel);
}

// -----------------------------------------------------------------------------

// 0x500470
CMessageFireProjectile::CMessageFireProjectile(WORD projectileType, LONG projectileTargetId, const CPoint& projectileTarget, LONG height, LONG caller, LONG target, unsigned char a7)
    : CMessage(caller, target)
{
    // Matches the exe: the stored word is projectileType + 1 (inc ecx
    // at 0x500481, word store at 0x500489; callers push the raw type,
    // e.g. 0x1015 at 0x586E4D, and the SpellHitEffectSecondaryProjectile
    // ctor 0x500960 has the same inc).
    m_projectileType = projectileType + 1;
    m_projectileTargetId = projectileTargetId;
    m_projectileTarget = projectileTarget;
    m_height = height;
    field_1E = a7;
    field_20 = 0;
}

// 0x453510
SHORT CMessageFireProjectile::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageFireProjectile::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x5004C0
BYTE CMessageFireProjectile::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FIRE_PROJECTILE;
}

// 0x5004D0
void CMessageFireProjectile::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    UTIL_ASSERT(pData != NULL && dwSize != NULL);
    auto* objects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    CGameObject* object;
    BYTE rc;
    do {
        rc = objects->GetShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, &object, INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }
    PLAYER_ID player = object->m_remotePlayerID;
    LONG remote = object->m_remoteObjectID;
    objects->ReleaseShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    *dwSize = 35;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);
    DWORD cnt = 0;
    auto write = [&](const void* value, DWORD size) { memcpy(*pData + cnt, value, size); cnt += size; };
    write(&player, sizeof(player));
    write(&remote, sizeof(remote));
    write(&m_projectileType, sizeof(WORD));
    do {
        rc = objects->GetShare(m_projectileTargetId, CGameObjectArray::THREAD_ASYNCH, &object, INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc == CGameObjectArray::SUCCESS) {
        player = object->m_remotePlayerID;
        remote = object->m_remoteObjectID;
        objects->ReleaseShare(m_projectileTargetId, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    } else {
        player = 0;
        remote = CGameObjectArray::INVALID_INDEX;
    }
    write(&player, sizeof(player));
    write(&remote, sizeof(remote));
    write(&m_projectileTarget, sizeof(CPoint));
    write(&m_height, sizeof(LONG));
    write(&field_20, sizeof(field_20));
    write(&field_1E, sizeof(field_1E));
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5006C0
BOOL CMessageFireProjectile::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);
    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    auto read = [&](void* value, DWORD size) { memcpy(value, pData + cnt, size); cnt += size; };
    PLAYER_ID player;
    LONG remote, local;
    read(&player, sizeof(player));
    read(&remote, sizeof(remote));
    auto* remotes = g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray();
    m_targetId = remotes->Find(player, remote, local) == TRUE ? local : CGameObjectArray::INVALID_INDEX;
    read(&m_projectileType, sizeof(WORD));
    read(&player, sizeof(player));
    read(&remote, sizeof(remote));
    if (remotes->Find(player, remote, local) != TRUE) {
        if (player != 0 || remote != CGameObjectArray::INVALID_INDEX)
            return FALSE;
        local = CGameObjectArray::INVALID_INDEX;
    }
    m_projectileTargetId = local;
    read(&m_projectileTarget, sizeof(CPoint));
    read(&m_height, sizeof(LONG));
    read(&field_20, sizeof(field_20));
    read(&field_1E, sizeof(field_1E));
    UTIL_ASSERT(cnt == dwSize);
    return TRUE;
}

// 0x5007F0
void CMessageFireProjectile::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    // NOTE: The firing object's own machine fired the projectile when it
    // queued this message; the message only fires it on the other players'
    // machines. Without a service provider (single player) it does nothing.
    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.m_idLocalPlayer == pObject->m_remotePlayerID) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (pObject->GetArea() == NULL) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    CProjectile* pProjectile;
    if ((pObject->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
        pProjectile = CProjectile::DecodeProjectile(m_projectileType,
            static_cast<CGameAIBase*>(pObject),
            field_1E);
    } else {
        pProjectile = CProjectile::DecodeProjectile(m_projectileType,
            NULL,
            field_1E);
    }

    if (pProjectile->m_projectileType == 304) {
        // 0x500906: type 305 builds CProjectileWhirlwind, whose +0x356 is
        // CProjectileSingleTarget::m_wanderSeed. Multiplayer replication only:
        // in single player this Run returns before here (the guard above,
        // ADR 0002).
        static_cast<CProjectileWhirlwind*>(pProjectile)->m_wanderSeed = field_20;
    }

    pProjectile->Fire(pObject->GetArea(),
        pObject->GetId(),
        m_projectileTargetId,
        m_projectileTarget,
        m_height,
        0);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// -----------------------------------------------------------------------------

// 0x500960
CMessageSpellHitEffectSecondaryProjectile::CMessageSpellHitEffectSecondaryProjectile(WORD projectileType, LONG projectileTargetId, const CPoint& projectileTarget, LONG height, LONG caller, LONG target, unsigned char a7)
    : CMessage(caller, target)
{
    // The stored type is the real projectile type: the helper passes
    // 0x1000 + n for a spell-hit type n and 0xD2 for the plain one.
    m_projectileType = projectileType + 1;
    m_projectileTargetId = projectileTargetId;
    m_projectileTarget = projectileTarget;
    m_height = height;
    field_1E = a7;
    field_20 = 0;
}

// 0x43E170
SHORT CMessageSpellHitEffectSecondaryProjectile::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageSpellHitEffectSecondaryProjectile::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x5009B0
BYTE CMessageSpellHitEffectSecondaryProjectile::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPELL_HIT_EFFECT_SECONDARY_PROJECTILE;
}

// 0x5009C0
void CMessageSpellHitEffectSecondaryProjectile::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12584
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    remotePlayerID = pObject->m_remotePlayerID;
    remoteObjectID = pObject->m_remoteObjectID;
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(WORD)
        + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(CPoint)
        + sizeof(LONG) + sizeof(int) + sizeof(unsigned char);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12613
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<WORD*>(*pData + cnt) = m_projectileType;
    cnt += sizeof(WORD);

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_projectileTargetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_projectileTargetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<CPoint*>(*pData + cnt) = m_projectileTarget;
    cnt += sizeof(CPoint);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_height;
    cnt += sizeof(LONG);

    *reinterpret_cast<int*>(*pData + cnt) = field_20;
    cnt += sizeof(int);

    *reinterpret_cast<unsigned char*>(*pData + cnt) = field_1E;
    cnt += sizeof(unsigned char);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12677
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x500BB0
BOOL CMessageSpellHitEffectSecondaryProjectile::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12705
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
            remoteObjectID,
            localObjectID)
        == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    m_projectileType = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
            remoteObjectID,
            localObjectID)
        != TRUE) {
        if (remotePlayerID != 0 || remoteObjectID != CGameObjectArray::INVALID_INDEX) {
            return FALSE;
        }
        localObjectID = CGameObjectArray::INVALID_INDEX;
    }
    m_projectileTargetId = localObjectID;

    m_projectileTarget = *reinterpret_cast<CPoint*>(pData + cnt);
    cnt += sizeof(CPoint);

    m_height = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    field_20 = *reinterpret_cast<int*>(pData + cnt);
    cnt += sizeof(int);

    field_1E = *reinterpret_cast<unsigned char*>(pData + cnt);
    cnt += sizeof(unsigned char);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 12771
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x500CE0
void CMessageSpellHitEffectSecondaryProjectile::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (pObject->GetArea() == NULL) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    CProjectile* pProjectile;
    if ((pObject->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
        pProjectile = CProjectile::DecodeProjectile(m_projectileType,
            static_cast<CGameAIBase*>(pObject),
            field_1E);
    } else {
        pProjectile = CProjectile::DecodeProjectile(m_projectileType,
            NULL,
            field_1E);
    }

    if (pProjectile->m_projectileType == 304) {
        // DecodeProjectile stamps m_projectileType with the requested type
        // minus one, so the 305 decode (the wandering tornado) is the one
        // that lands here; its MP-replicated wander seed sits at +0x356.
        static_cast<CProjectileWhirlwind*>(pProjectile)->m_wanderSeed = field_20;
    }

    pProjectile->Fire(pObject->GetArea(),
        pObject->GetId(),
        m_projectileTargetId,
        m_projectileTarget,
        m_height,
        0);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// -----------------------------------------------------------------------------

// 0x4F56B0
CMessageStopEscapeArea::CMessageStopEscapeArea(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x4536E0
SHORT CMessageStopEscapeArea::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageStopEscapeArea::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F56D0
BYTE CMessageStopEscapeArea::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STOP_ESCAPE_AREA;
}

// 0x4FF710
void CMessageStopEscapeArea::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11247
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11268
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11288
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FF830
BOOL CMessageStopEscapeArea::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11316
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 11339
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x4FF8D0
void CMessageStopEscapeArea::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            pSprite->m_bEscapingArea = FALSE;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6AF0
CMessageSetTimeStop::CMessageSetTimeStop(LONG time, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_time = time;
}

// 0x453510
SHORT CMessageSetTimeStop::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetTimeStop::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6B10
BYTE CMessageSetTimeStop::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_TIME_STOP;
}

// 0x512160
void CMessageSetTimeStop::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28267
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 28288
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_time;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 28311
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x512290
BOOL CMessageSetTimeStop::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28339
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_time = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x799CA0
void CMessageSetTimeStop::Run()
{
}

// -----------------------------------------------------------------------------

// 0x4F6540
CMessageStoreRelease::CMessageStoreRelease(const CResRef& store, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_store = store;
}

// 0x43E170
SHORT CMessageStoreRelease::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageStoreRelease::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x47E010
BYTE CMessageStoreRelease::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_RELEASE;
}

// 0x50FD20
void CMessageStoreRelease::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25889
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = RESREF_SIZE;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25894
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    memcpy(*pData + cnt, m_store.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25910
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x50FDB0
BOOL CMessageStoreRelease::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 25934
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_store = pData + cnt;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x50FE00
void CMessageStoreRelease::Run()
{
    if (g_pChitin->cNetwork.GetSessionHosting()) {
        g_pBaldurChitin->GetObjectGame()->ReleaseServerStore(m_store);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6B60
CMessageUnsummon::CMessageUnsummon(LONG summonedId, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_summonedId = summonedId;
}

// 0x512830
void CMessageUnsummon::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28616
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 28634
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 28654
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x512950
BOOL CMessageUnsummon::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28668
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // An unknown remote object is kept as an invalid id instead of rejecting
    // the message.
    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
        remoteObjectID,
        localObjectID) == TRUE) {
        m_summonedId = localObjectID;
    } else {
        m_summonedId = CGameObjectArray::INVALID_INDEX;
    }

    return TRUE;
}

// -----------------------------------------------------------------------------

// 0x4F6BC0
CMessageRemoveSummonLink::CMessageRemoveSummonLink(LONG summonedId, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_summonedId = summonedId;
}

// 0x512FE0
void CMessageRemoveSummonLink::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28957
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 28975
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 28995
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x513100
BOOL CMessageRemoveSummonLink::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29009
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // An unknown remote object is kept as an invalid id instead of rejecting
    // the message.
    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
        remoteObjectID,
        localObjectID) == TRUE) {
        m_summonedId = localObjectID;
    } else {
        m_summonedId = CGameObjectArray::INVALID_INDEX;
    }

    return TRUE;
}

// NOTE: Inlined in IcewindCGameEffectSummon::SpawnFromResRef (0x55FAD0):
// the vtable 0x84D360 store and the four ids.
CMessageAddSummonLink::CMessageAddSummonLink(LONG summonedId, LONG caller, LONG target, LONG masterId)
    : CMessage(caller, target)
{
    m_summonedId = summonedId;
    m_masterId = masterId;
}

// 0x453510
SHORT CMessageAddSummonLink::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageAddSummonLink::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6B50
BYTE CMessageAddSummonLink::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_88;
}

// 0x5125A0
// Run resolves both ids the message carries and drops the shares. The
// registry link it would make only matters on a machine that does not
// control the objects: a single player session (no service provider) or an
// object owned by the local player takes the early release, and the sprite
// test below it exits before the registry link for anything that is not a
// sprite. SpawnFromResRef already linked the pair inline, so on the
// posting machine this body is the balanced GetDeny/ReleaseDeny of the two
// ids and nothing else.
void CMessageAddSummonLink::Run()
{
    CGameObject* pSummoned;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            &pSummoned,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.m_idLocalPlayer == pSummoned->m_remotePlayerID) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (pSummoned->GetObjectType() != CGameObject::TYPE_SPRITE) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    CGameObject* pMaster;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_masterId,
            CGameObjectArray::THREAD_ASYNCH,
            &pMaster,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.m_idLocalPlayer == pMaster->m_remotePlayerID) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_masterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (pMaster->GetObjectType() != CGameObject::TYPE_SPRITE) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_summonedId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_masterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    Icewind586B70::Instance()->sub_586D60(static_cast<CGameSprite*>(pMaster), // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        static_cast<CGameSprite*>(pSummoned));

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_summonedId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_masterId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// -----------------------------------------------------------------------------

// 0x4F6B80
CMessage95::CMessage95(LONG link1Id, LONG link2Id, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_link1Id = link1Id;
    m_link2Id = link2Id;
}

// 0x453510
SHORT CMessage95::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessage95::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6BB0
BYTE CMessage95::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_95;
}

// 0x512AC0
void CMessage95::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28749
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_link1Id,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID1 = pObject->m_remotePlayerID;
    LONG remoteObjectID1 = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_link1Id,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(PLAYER_ID) + sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28768
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    *reinterpret_cast<PLAYER_ID*>(*pData) = remotePlayerID1;
    *reinterpret_cast<LONG*>(*pData + 4) = remoteObjectID1;

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_link2Id,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID2 = pObject->m_remotePlayerID;
        LONG remoteObjectID2 = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_link2Id,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *reinterpret_cast<PLAYER_ID*>(*pData + 8) = remotePlayerID2;
        *reinterpret_cast<LONG*>(*pData + 12) = remoteObjectID2;
    } else {
        *reinterpret_cast<PLAYER_ID*>(*pData + 8) = 0;
        *reinterpret_cast<LONG*>(*pData + 12) = CGameObjectArray::INVALID_INDEX;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28808
    UTIL_ASSERT(*dwSize == 16);
}

// 0x512C80
BOOL CMessage95::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28822
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // An unknown first object is kept as an invalid id; unlike the second
    // one it cannot reject the message.
    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
            remoteObjectID,
            localObjectID)
        == TRUE) {
        m_link1Id = localObjectID;
    } else {
        m_link1Id = CGameObjectArray::INVALID_INDEX;
    }

    remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
            remoteObjectID,
            localObjectID)
        == TRUE) {
        m_link2Id = localObjectID;
        return TRUE;
    }

    // The second id may be absent: the sender writes (0, INVALID_INDEX)
    // when it cannot share that object. Any other unresolved id is an error.
    if (remotePlayerID == 0 && remoteObjectID == CGameObjectArray::INVALID_INDEX) {
        m_link2Id = CGameObjectArray::INVALID_INDEX;
        return TRUE;
    }

    return FALSE;
}

// 0x512D50
void CMessage95::Run()
{
    CGameObject* pObject1;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_link1Id,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject1,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    // The message is for the machine that does not control the first object;
    // a single player session (no service provider) takes no action.
    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.m_idLocalPlayer == pObject1->m_remotePlayerID) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link1Id,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (pObject1->GetObjectType() != CGameObject::TYPE_SPRITE) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link1Id,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    CGameObject* pObject2;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_link2Id,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject2,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link1Id,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.m_idLocalPlayer == pObject2->m_remotePlayerID) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link1Id,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link2Id,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (pObject2->GetObjectType() != CGameObject::TYPE_SPRITE) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link1Id,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link2Id,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    Icewind586B70::Instance()->sub_586F20(reinterpret_cast<CGameSprite*>(pObject2),
        reinterpret_cast<CGameSprite*>(pObject1));

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link1Id,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_link2Id,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// -----------------------------------------------------------------------------

// 0x4F6C50
CMessage97::CMessage97(LONG caller, LONG target, INT nScript, const CResRef& resScript)
    : CMessage(caller, target)
    , m_nScript(nScript)
    , m_resScript(resScript)
{
}

// NOTE: The original folds this body into 0x4088A0 (identical-code folding:
// every GetCommType returning BROADCAST_OTHERS is one function there), whose
// address marker stays on the copies the tree already labels. The class
// vtable 0x84D398 holds it at +0x04.
SHORT CMessage97::GetCommType()
{
    return BROADCAST_OTHERS;
}

// NOTE: The original's GetMsgType slot (vtable 0x84D398+0x08) holds 0x40A0E0,
// the one shared body every plain CMessage subclass folds into there
// (CMessageAddAction carries the address marker).
BYTE CMessage97::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6C80
BYTE CMessage97::GetMsgSubType()
{
    return 97;
}

// 0x513F00
void CMessage97::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29748
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = 20;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29772
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    *reinterpret_cast<PLAYER_ID*>(*pData) = remotePlayerID;
    *reinterpret_cast<LONG*>(*pData + 4) = remoteObjectID;
    *reinterpret_cast<INT*>(*pData + 8) = m_nScript;
    memcpy(*pData + 12, m_resScript.GetResRef(), RESREF_SIZE);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29797
    UTIL_ASSERT(*dwSize == 20);
}

// 0x514040
BOOL CMessage97::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29811
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt + 4);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
        remoteObjectID,
        localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;
    m_nScript = *reinterpret_cast<INT*>(pData + cnt + 8);
    memcpy(&m_resScript, pData + cnt + 12, RESREF_SIZE);

    // Native code ignores dwSize and keeps the caller's source ID.
    return TRUE;
}

// 0x5140D0
void CMessage97::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CAIScript* pScript = new CAIScript;

            // The exe builds its two by-value CResRef arguments through the
            // CResRef(BYTE*) converting constructor (0x78A9D0: memcpy + MakeUpper)
            // from an inlined GetResRef(), so both the script's resref and the
            // one handed to Read are uppercased copies of m_resScript. The first
            // is installed via CAIScript::SetResRef (0x514220), which our tree
            // has not imported; m_cResRef is public, so assign it directly.
            CResRef resScript(m_resScript);
            resScript.MakeUpper();
            pScript->m_cResRef = resScript;
            pScript->Read(resScript, TRUE);
            static_cast<CGameSprite*>(pObject)->SetScript(static_cast<SHORT>(m_nScript), pScript);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6C90
CMessageChapterDone::CMessageChapterDone(LONG caller, LONG target)
    : CMessage(caller, target)
{
}

// 0x4536E0
SHORT CMessageChapterDone::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageChapterDone::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6CB0
BYTE CMessageChapterDone::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CHAPTER_DONE;
}

// 0x514240
void CMessageChapterDone::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29890
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29913
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    *reinterpret_cast<PLAYER_ID*>(*pData) = remotePlayerID;
    *reinterpret_cast<LONG*>(*pData + 4) = remoteObjectID;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29933
    UTIL_ASSERT(*dwSize == 8);
}

// 0x514360
BOOL CMessageChapterDone::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29947
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
            remoteObjectID,
            localObjectID)
        != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // Native code ignores dwSize and keeps the caller's source ID.
    return TRUE;
}

// 0x5143D0
void CMessageChapterDone::Run()
{
    // Only the machines still looking at the chapter screen take the click.
    if (g_pBaldurChitin->pActiveEngine == g_pBaldurChitin->m_pEngineChapter) {
        g_pBaldurChitin->m_pEngineChapter->OnDoneButtonClick();
    }
}

// -----------------------------------------------------------------------------

// 0x4F6C10
// exe 0x4F6C10: first declared arg -> m_sourceId (+8, store at 0x4F6C1A),
// second -> m_targetId (+4, 0x4F6C21), third -> m_nId (+0xC, 0x4F6C2A);
// the parameter order below is the exe's, not (nId, caller, target).
CMessageSetProtagonist::CMessageSetProtagonist(LONG caller, LONG target, LONG nId)
    : CMessage(caller, target)
{
    m_nId = nId;
}

// 0x453510
SHORT CMessageSetProtagonist::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetProtagonist::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4824E0
BYTE CMessageSetProtagonist::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_PROTAGONIST;
}

// 0x513A50
void CMessageSetProtagonist::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29490
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29511
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_nId;
        cnt += sizeof(LONG);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29534
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x513B80
BOOL CMessageSetProtagonist::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29548
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_nId = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x513C00
void CMessageSetProtagonist::Run()
{
    CGameObject* pObject;

    BYTE rc;
    // exe 0x513c29/0x513c9b: the deny pair, not the share pair
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pObject),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            g_pBaldurChitin->GetObjectGame()->SetProtagonist(m_nId);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6C30
// exe 0x4F6C30: same store map as CMessageSetProtagonist (caller -> +8 at
// 0x4F6C3A, target -> +4 at 0x4F6C41, slot -> +0xC at 0x4F6C4A), so the
// declared order is (caller, target, slot).
CMessageStartCombatMusic::CMessageStartCombatMusic(LONG caller, LONG target, int slot)
    : CMessage(caller, target)
{
    m_slot = slot;
}

// 0x4088A0
SHORT CMessageStartCombatMusic::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageStartCombatMusic::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x47A010
BYTE CMessageStartCombatMusic::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_COMBAT_MUSIC;
}

// 0x513CB0
void CMessageStartCombatMusic::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29620
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;
    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pObject->m_remotePlayerID;
        remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(int);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29641
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<int*>(*pData + cnt) = m_slot;
        cnt += sizeof(int);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 29664
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x513DE0
BOOL CMessageStartCombatMusic::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 29678
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_slot = *reinterpret_cast<int*>(pData + cnt);
    cnt += sizeof(int);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x513E60
void CMessageStartCombatMusic::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pObject),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        pObject->GetArea()->PlaySong(m_slot, 0x10000 | 0x100 | 0x80 | 0x40 | 0x20 | 0x10 | 0x04);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6CC0
CMessageStoreDemand::CMessageStoreDemand(const CResRef& store, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_store = store;
}

// 0x43E170
SHORT CMessageStoreDemand::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageStoreDemand::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x47E030
BYTE CMessageStoreDemand::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_DEMAND;
}

// 0x5143F0
void CMessageStoreDemand::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30020
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = RESREF_SIZE;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30025
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    memcpy(*pData + cnt, m_store.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30041
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x514480
BOOL CMessageStoreDemand::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30065
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_store = pData + cnt;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x5144D0
void CMessageStoreDemand::Run()
{
    if (g_pChitin->cNetwork.GetSessionHosting()) {
        g_pBaldurChitin->GetObjectGame()->DemandServerStore(m_store, FALSE);
    }
}

// 0x4F68A0
CMessage83::CMessage83(const CResRef& resRef, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_resRef = resRef;
}

// NOTE: The original folds this body into 0x4088A0 (identical-code folding:
// every GetCommType returning BROADCAST_OTHERS is one function there), whose
// address marker stays on the copies the tree already labels.
SHORT CMessage83::GetCommType()
{
    return BROADCAST_OTHERS;
}

// NOTE: The original's slot holds 0x40A0E0, the one GetMsgType body every
// CMessage subclass shares (identical-code folding).
BYTE CMessage83::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6890
BYTE CMessage83::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_83;
}

// 0x511640
void CMessage83::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27628
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pTarget;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;
    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pTarget->m_remotePlayerID;
        remoteObjectID = pTarget->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    CString sResRef;
    m_resRef.CopyToString(sResRef);
    DWORD nResRefLength = sResRef.GetLength();

    *dwSize = nResRefLength + 9;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27655
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    (*pData)[cnt++] = static_cast<BYTE>(nResRefLength);

    memcpy(*pData + cnt, sResRef.GetBuffer(nResRefLength), nResRefLength);
    cnt += nResRefLength;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27682
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5117F0
BOOL CMessage83::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27719
    UTIL_ASSERT(pData != NULL);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
            *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID)),
            localObjectID)
        == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID) + sizeof(LONG);
    BYTE nResRefLength = pData[cnt++];

    CString sResRef(reinterpret_cast<const char*>(pData + cnt), nResRefLength);
    m_resRef = sResRef;

    // NOTE: Missing trailing guard (the original has none).

    return TRUE;
}

// NOTE: The original folds this body into 0x511950 (identical-code folding):
// this class and CMessage84 share one Run.
//
// 0x511950
void CMessage83::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x4F6920
CMessage84::CMessage84(const CResRef& resRef, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_resRef = resRef;
}

// NOTE: The original folds this body into 0x4088A0 (identical-code folding:
// every GetCommType returning BROADCAST_OTHERS is one function there), whose
// address marker stays on the copies the tree already labels.
SHORT CMessage84::GetCommType()
{
    return BROADCAST_OTHERS;
}

// NOTE: The original's slot holds 0x40A0E0, the one GetMsgType body every
// CMessage subclass shares (identical-code folding).
BYTE CMessage84::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F69A0
BYTE CMessage84::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_84;
}

// 0x5119E0
void CMessage84::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27829
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pTarget;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    PLAYER_ID remotePlayerID;
    LONG remoteObjectID;
    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = pTarget->m_remotePlayerID;
        remoteObjectID = pTarget->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        remotePlayerID = 0;
        remoteObjectID = CGameObjectArray::INVALID_INDEX;
    }

    CString sResRef;
    m_resRef.CopyToString(sResRef);
    DWORD nResRefLength = sResRef.GetLength();

    *dwSize = nResRefLength + 9;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27856
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    (*pData)[cnt++] = static_cast<BYTE>(nResRefLength);

    memcpy(*pData + cnt, sResRef.GetBuffer(nResRefLength), nResRefLength);
    cnt += nResRefLength;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27883
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x511BA0
BOOL CMessage84::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 27920
    UTIL_ASSERT(pData != NULL);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            *reinterpret_cast<PLAYER_ID*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH),
            *reinterpret_cast<LONG*>(pData + CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID)),
            localObjectID)
        == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH + sizeof(PLAYER_ID) + sizeof(LONG);
    BYTE nResRefLength = pData[cnt++];

    CString sResRef(reinterpret_cast<const char*>(pData + cnt), nResRefLength);
    m_resRef = sResRef;

    // NOTE: Missing trailing guard (the original has none).

    return TRUE;
}

// 0x511950
void CMessage84::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// NOTE: The class name is inferred - the original symbol is unknown;
// `CInfGame::ChangeStoreMarkup` (0x5C9C90) constructs it to broadcast a
// store's new markups to the session.
CMessageStoreMarkup::CMessageStoreMarkup(const CResRef& store,
    LONG nBuyMarkUp,
    LONG nSellMarkDown,
    LONG nAdditionalMarkDown,
    LONG caller,
    LONG target)
    : CMessage(caller, target)
{
    m_store = store;
    m_nBuyMarkUp = nBuyMarkUp;
    m_nSellMarkDown = nSellMarkDown;
    m_nAdditionalMarkDown = nAdditionalMarkDown;
}

// 0x4536E0
SHORT CMessageStoreMarkup::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageStoreMarkup::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6EE0
BYTE CMessageStoreMarkup::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_MARKUP;
}

// 0x515BA0
void CMessageStoreMarkup::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31382
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    *dwSize = RESREF_SIZE + 3 * sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31387
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    memcpy(*pData + cnt, m_store.GetResRef(), RESREF_SIZE);
    cnt += RESREF_SIZE;

    *reinterpret_cast<LONG*>(*pData + cnt) = m_nBuyMarkUp;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_nSellMarkDown;
    cnt += sizeof(LONG);

    *reinterpret_cast<LONG*>(*pData + cnt) = m_nAdditionalMarkDown;
    cnt += sizeof(LONG);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31400
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x515C50
BOOL CMessageStoreMarkup::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31408
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_store = pData + cnt;
    cnt += RESREF_SIZE;

    m_nBuyMarkUp = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_nSellMarkDown = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_nAdditionalMarkDown = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x515CC0
void CMessageStoreMarkup::Run()
{
    CStore* pStore;

    if (g_pChitin->cNetwork.GetSessionHosting()) {
        pStore = g_pBaldurChitin->GetObjectGame()->GetServerStore(m_store);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 31433
        UTIL_ASSERT(pStore != NULL);

        pStore->m_header.m_nBuyMarkUp = m_nBuyMarkUp;
        pStore->m_header.m_nSellMarkDown = m_nSellMarkDown;
        pStore->m_header.m_nAdditionalMarkDown = m_nAdditionalMarkDown;
    } else if (g_pChitin->cNetwork.GetSessionOpen()) {
        CStore::InvalidateStore(m_store);
    }

    pStore = g_pBaldurChitin->m_pEngineStore->m_pStore;
    if (pStore != NULL) {
        if (pStore->m_resRef == m_store) {
            g_pBaldurChitin->GetObjectGame()->ChangeStoreMarkup(m_store,
                m_nBuyMarkUp,
                m_nSellMarkDown,
                m_nAdditionalMarkDown);
            g_pBaldurChitin->m_pEngineStore->UpdateStoreCost();

            LONG nCharacterId = g_pBaldurChitin->m_pEngineWorld->m_internalLoadedDialog.m_characterIndex;
            if (nCharacterId != CGameObjectArray::BAD_INDEX) {
                CGameObject* pObject;

                BYTE rc;
                do {
                    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                        CGameObjectArray::THREAD_ASYNCH,
                        &pObject,
                        INFINITE);
                } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                if (rc == CGameObjectArray::SUCCESS) {
                    // NOTE: Uninline.
                    if (pObject->InControl()) {
                        g_pBaldurChitin->m_pEngineStore->UpdateMainPanel();
                    }

                    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);
                }
            }
        } else {
            pStore = g_pBaldurChitin->m_pEngineStore->m_pBag;
            if (pStore != NULL && pStore->m_resRef == m_store) {
                g_pBaldurChitin->GetObjectGame()->ChangeStoreMarkup(m_store,
                    m_nBuyMarkUp,
                    m_nSellMarkDown,
                    m_nAdditionalMarkDown);
                g_pBaldurChitin->m_pEngineStore->UpdateGroupCost();

                LONG nCharacterId = g_pBaldurChitin->m_pEngineWorld->m_internalLoadedDialog.m_characterIndex;
                if (nCharacterId != CGameObjectArray::BAD_INDEX) {
                    CGameObject* pObject;

                    BYTE rc;
                    do {
                        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                            CGameObjectArray::THREAD_ASYNCH,
                            &pObject,
                            INFINITE);
                    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                    if (rc == CGameObjectArray::SUCCESS) {
                        // NOTE: Uninline.
                        if (pObject->InControl()) {
                            g_pBaldurChitin->m_pEngineStore->UpdateMainPanel();
                        }

                        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                            CGameObjectArray::THREAD_ASYNCH,
                            INFINITE);
                    }
                }
            }
        }
    }

    if (g_pChitin->cNetwork.GetSessionHosting()) {
        g_pBaldurChitin->GetObjectGame()->ReleaseServerStore(m_store);
    }
}

// -----------------------------------------------------------------------------

// NOTE: Very rare case - parameter after `caller` / `target` pair.
//
// 0x4F6D40
CMessage101::CMessage101(BOOLEAN a1, LONG caller, LONG target, BOOLEAN a4)
    : CMessage(caller, target)
{
    field_C = a1;
    field_D = a4;
}

// 0x43E170
SHORT CMessage101::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessage101::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6D70
BYTE CMessage101::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_101;
}

// 0x514500
void CMessage101::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30131
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BOOLEAN)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30153
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = field_C;
        cnt += sizeof(BOOLEAN);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = field_D;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30180
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x514630
BOOL CMessage101::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30207
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    field_C = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    field_D = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x5146C0
void CMessage101::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
            pSprite->sub_723BF0(field_C, field_D);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x514770
CMessageWeaponImmumityUpdate::CMessageWeaponImmumityUpdate(CGameSprite* pSprite, LONG caller, LONG target)
    : CMessage(caller, target)
{
    if (pSprite != NULL) {
        m_weaponImmunities = pSprite->GetDerivedStats()->m_cImmunitiesWeapon;
    }
}

// 0x4F7050
CMessageWeaponImmumityUpdate::~CMessageWeaponImmumityUpdate()
{
}

// 0x4088A0
SHORT CMessageWeaponImmumityUpdate::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageWeaponImmumityUpdate::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x514800
BYTE CMessageWeaponImmumityUpdate::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_WEAPON_IMMUNITIES_UPDATE;
}

// 0x514830
void CMessageWeaponImmumityUpdate::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30314
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        BYTE* immunities;
        ULONG immunitySize = m_weaponImmunities.Marshal(&immunities);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(ULONG)
            + immunitySize;

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30342
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<ULONG*>(*pData + cnt) = immunitySize;
        cnt += sizeof(ULONG);

        memcpy(*pData + cnt, immunities, immunitySize);
        cnt += immunitySize;

        if (immunities != NULL) {
            delete[] immunities;
        }

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30373
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5149A0
BOOL CMessageWeaponImmumityUpdate::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30388
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    ULONG immunitySize = *reinterpret_cast<ULONG*>(pData + cnt);
    cnt += sizeof(ULONG);

    m_weaponImmunities.Unmarshal(pData + cnt, immunitySize);
    cnt += immunitySize;

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x514A30
void CMessageWeaponImmumityUpdate::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
            pSprite->GetDerivedStats()->m_cImmunitiesWeapon = m_weaponImmunities;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x516CD0
CMessageSpellLevelImmumityUpdate::CMessageSpellLevelImmumityUpdate(CGameSprite* pSprite, LONG caller, LONG target)
    : CMessage(caller, target)
{
    if (pSprite != NULL) {
        m_spellLevelImmunities = pSprite->GetDerivedStats()->m_cImmunitiesSpellLevel;
    }
}

// NOTE: The original folds this destructor into 0x4B2340, a body it shares
// with the other message classes whose destructors do nothing of their own
// (the original calls it 121-411 times per scenario, ours never calls this
// copy), so the address is not this copy's to claim.
CMessageSpellLevelImmumityUpdate::~CMessageSpellLevelImmumityUpdate()
{
}

// NOTE: The original folds this body into 0x4088A0 (identical-code folding:
// every GetCommType returning BROADCAST_OTHERS is one function there), whose
// address marker stays on the copies the tree already labels.
SHORT CMessageSpellLevelImmumityUpdate::GetCommType()
{
    return BROADCAST_OTHERS;
}

// NOTE: The original's GetMsgType slot (vtable 0x84D580+0x08) holds 0x40A0E0,
// the one shared body every plain CMessage subclass folds into there
// (CMessageAddAction carries the address marker).
BYTE CMessageSpellLevelImmumityUpdate::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x516D40
BYTE CMessageSpellLevelImmumityUpdate::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPELL_LEVEL_IMMUNITIES_UPDATE;
}

// 0x516D50
void CMessageSpellLevelImmumityUpdate::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32328
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(m_spellLevelImmunities.m_levels);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 32349
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        memcpy(*pData + cnt, m_spellLevelImmunities.m_levels, sizeof(m_spellLevelImmunities.m_levels));
        cnt += sizeof(m_spellLevelImmunities.m_levels);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 32363
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x516E90
BOOL CMessageSpellLevelImmumityUpdate::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32378
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    memcpy(m_spellLevelImmunities.m_levels, pData + cnt, sizeof(m_spellLevelImmunities.m_levels));
    cnt += sizeof(m_spellLevelImmunities.m_levels);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x516F10
void CMessageSpellLevelImmumityUpdate::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
            pSprite->GetDerivedStats()->m_cImmunitiesSpellLevel = m_spellLevelImmunities;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6D80
CMessage103::CMessage103(BOOLEAN a1, PLAYER_ID idPlayer, INT nPortrait, LONG caller, LONG target)
    : CMessage(caller, target)
{
    field_C = a1;
    m_idPlayer = idPlayer;
    m_nCharacterPortraitSlotNumber = nPortrait;
}

// 0x43E170
SHORT CMessage103::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessage103::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6DB0
BYTE CMessage103::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_103;
}

// 0x514AE0
void CMessage103::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30472
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(BOOLEAN)
            + sizeof(PLAYER_ID)
            + sizeof(INT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30494
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = field_C;
        cnt += sizeof(BOOLEAN);

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = m_idPlayer;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<INT*>(*pData + cnt) = m_nCharacterPortraitSlotNumber;
        cnt += sizeof(INT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30509
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x514C20
BOOL CMessage103::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30525
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    field_C = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    m_idPlayer = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    m_nCharacterPortraitSlotNumber = *reinterpret_cast<INT*>(pData + cnt);
    cnt += sizeof(INT);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x514CB0
void CMessage103::Run()
{
    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30569
        UTIL_ASSERT(pGame != NULL);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30572
        UTIL_ASSERT(m_nCharacterPortraitSlotNumber >= -1 && m_nCharacterPortraitSlotNumber < CMultiplayerSettings::MAX_CHARACTERS);

        pGame->GetMultiplayerSettings()->sub_518580(m_idPlayer, m_nCharacterPortraitSlotNumber);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6DC0
CMessage120::CMessage120(PLAYER_ID idPlayer, BOOLEAN a2, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_idPlayer = idPlayer;
    field_10 = a2;
}

// 0x43E170
SHORT CMessage120::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessage120::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6DF0
BYTE CMessage120::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_120;
}

// 0x514D40
void CMessage120::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30594
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(PLAYER_ID)
            + sizeof(unsigned char);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30615
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = m_idPlayer;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = field_10;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30628
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x514E70
BOOL CMessage120::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30644
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_idPlayer = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    field_10 = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x514F00
void CMessage120::Run()
{
    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30686
        UTIL_ASSERT(pGame != NULL);

        pGame->GetMultiplayerSettings()->sub_518660(m_idPlayer, field_10);
    }
}

// -----------------------------------------------------------------------------

// 0x4536B0
CMessageSetAreaType::CMessageSetAreaType(WORD areaType, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_areaType = areaType;
}

// 0x4536E0
SHORT CMessageSetAreaType::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageSetAreaType::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4536F0
BYTE CMessageSetAreaType::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_AREA_TYPE;
}

// 0x515F60
void CMessageSetAreaType::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31544
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        CGameArea* pArea = pObject->GetArea();

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 31563
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        // NOTE: Unclear why it obtains `areaType` from target's area instead of
        // using `m_areaType` which is set in constructor.
        *reinterpret_cast<WORD*>(*pData + cnt) = pArea->m_header.m_areaType;
        cnt += sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 31570
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x516080
BOOL CMessageSetAreaType::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31594
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_areaType = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31601
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x5160E0
void CMessageSetAreaType::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        CGameArea* pArea = pObject->GetArea();
        if (pArea != NULL) {
            pArea->m_header.m_areaType = m_areaType;
            g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->GetInfinity()->m_areaType = m_areaType;
            g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_header.m_areaType = m_areaType;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x453700
CMessageSetAreaRestEncounter::CMessageSetAreaRestEncounter(WORD probDay, WORD probNight, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_probDay = probDay;
    m_probNight = probNight;
}

// 0x4536E0
SHORT CMessageSetAreaRestEncounter::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageSetAreaRestEncounter::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453730
BYTE CMessageSetAreaRestEncounter::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_AREA_REST_ENCOUNTER;
}

// 0x5161D0
void CMessageSetAreaRestEncounter::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31673
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        CGameArea* pArea = pObject->GetArea();

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(WORD) + sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 31695
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        // NOTE: Unclear why it obtains `probDay` from target's area instead of
        // using `m_probDay` which is set in constructor.
        *reinterpret_cast<WORD*>(*pData + cnt) = pArea->GetHeaderRestEncounter()->m_probDay;
        cnt += sizeof(WORD);

        // NOTE: Unclear why it obtains `probNight` from target's area instead of
        // using `m_probNight` which is set in constructor.
        *reinterpret_cast<WORD*>(*pData + cnt) = pArea->GetHeaderRestEncounter()->m_probNight;
        cnt += sizeof(WORD);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 31704
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x516300
BOOL CMessageSetAreaRestEncounter::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31728
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_probDay = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    m_probNight = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31737
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x516370
void CMessageSetAreaRestEncounter::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        CGameArea* pArea = pObject->GetArea();
        if (pArea != NULL) {
            pArea->GetHeaderRestEncounter()->m_probDay = m_probDay;
            pArea->GetHeaderRestEncounter()->m_probNight = m_probNight;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x453670
CMessageToggleInterface::CMessageToggleInterface(BOOLEAN bHide, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bHide = bHide;
}

// 0x453510
SHORT CMessageToggleInterface::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageToggleInterface::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453690
BYTE CMessageToggleInterface::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_TOGGLE_INTERFACE;
}

// 0x515810
void CMessageToggleInterface::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31130
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    // 0x515810 increments the incoming count (uVar1 = *param_2;
    // *param_2 = uVar1 + 1), it does not overwrite it.
    *dwSize += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31135
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bHide;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31152
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5158A0
BOOL CMessageToggleInterface::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31176
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_bHide = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x5158E0
void CMessageToggleInterface::Run()
{
    if (m_bHide) {
        if (!g_pBaldurChitin->GetScreenWorld()->GetManager()->m_bHidden) {
            g_pBaldurChitin->GetScreenWorld()->HideInterface();
            g_pBaldurChitin->GetScreenWorld()->m_nAutoUnhideInterface++;
        }
    } else {
        if (g_pBaldurChitin->GetScreenWorld()->m_nAutoUnhideInterface > 0) {
            g_pBaldurChitin->GetScreenWorld()->UnhideInterface();
            g_pBaldurChitin->GetScreenWorld()->m_nAutoUnhideInterface--;
        }
    }
}

// -----------------------------------------------------------------------------

// 0x4F6E20
CMessage107::CMessage107(unsigned char a1, LONG caller, LONG target)
    : CMessage(caller, target)
{
    field_C = a1;
}

// 0x43E170
SHORT CMessage107::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessage107::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6E40
BYTE CMessage107::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_107;
}

// 0x515950
void CMessage107::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31259
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        // 0x515950 stores *dwSize = 9 (assert literal at 0x515A46): the
        // wire is two dwords + one byte, not the CMessage120 13-byte sum.
        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(unsigned char);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 31279
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<unsigned char*>(*pData + cnt) = field_C;
        cnt += sizeof(unsigned char);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 31302
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x515A80
BOOL CMessage107::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31318
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    field_C = *reinterpret_cast<unsigned char*>(pData + cnt);
    cnt += sizeof(unsigned char);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    // NOTE: Missing trailing guard.

    return TRUE;
}

// 0x515B00
void CMessage107::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            static_cast<CGameSprite*>(pObject)->field_580 = field_C;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// 0x4F6E00
CMessageSetAreaExplored::CMessageSetAreaExplored(BOOLEAN bExplored, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_bExplored = bExplored;
}

// 0x453510
SHORT CMessageSetAreaExplored::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessageSetAreaExplored::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4536A0
BYTE CMessageSetAreaExplored::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_AREA_EXPLORED;
}

// 0x516420
void CMessageSetAreaExplored::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31807
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    // 0x516420 increments *dwSize (the trailing assert literal at
    // 0x516470 compares 1 against incoming + 1): this Marshal APPENDS
    // one byte, it does not overwrite the caller's running count.
    *dwSize += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31812
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_bExplored;
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31820
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5164B0
BOOL CMessageSetAreaExplored::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31844
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    m_bExplored = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31851
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x516510
void CMessageSetAreaExplored::Run()
{
    CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetVisibleArea();
    if (pArea != NULL) {
        if (m_bExplored) {
            pArea->m_visibility.SetAreaExplored();
        } else {
            pArea->m_visibility.SetAreaUnexplored();
        }
    }
}

// -----------------------------------------------------------------------------

// 0x4531F0
CMessageEndGame::CMessageEndGame(int a1, int a2, LONG caller, LONG target)
    : CMessage(caller, target)
{
    field_C = a1;
    field_10 = a2;
}

// 0x453330
CMessageEndGame::~CMessageEndGame()
{
}

// 0x4088A0
SHORT CMessageEndGame::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x40A0E0
BYTE CMessageEndGame::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453300
BYTE CMessageEndGame::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_END_GAME;
}

// 0x516550
void CMessageEndGame::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31915
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    // 0x516550 increments *dwSize (uVar1 = *param_2; *param_2 = uVar1 + 8;
    // the trailing cmp compares 8 against incoming + 8): this Marshal
    // APPENDS 8 bytes, it does not overwrite the caller's running count.
    *dwSize += sizeof(int) + sizeof(int);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31921
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<int*>(*pData + cnt) = field_C;
    cnt += sizeof(int);

    *reinterpret_cast<int*>(*pData + cnt) = field_10;
    cnt += sizeof(int);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31931
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x5165E0
BOOL CMessageEndGame::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31955
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    field_C = *reinterpret_cast<int*>(pData + cnt);
    cnt += sizeof(int);

    field_10 = *reinterpret_cast<int*>(pData + cnt);
    cnt += sizeof(int);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31964
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x516650
void CMessageEndGame::Run()
{
    g_pBaldurChitin->GetObjectGame()->ReadyCharacterTerminationSequence(field_C, field_10);
}

// -----------------------------------------------------------------------------

// 0x453740
CMessageChangeStat::CMessageChangeStat(WORD stat, DWORD value, BOOLEAN modify, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_stat = stat;
    m_value = value;
    m_modify = modify;
}

// 0x4536E0
SHORT CMessageChangeStat::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageChangeStat::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x453770
BYTE CMessageChangeStat::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CHANGE_STAT;
}

// 0x516670
void CMessageChangeStat::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32006
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(WORD)
            + sizeof(DWORD)
            + sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 32028
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<WORD*>(*pData + cnt) = m_stat;
        cnt += sizeof(WORD);

        *reinterpret_cast<DWORD*>(*pData + cnt) = m_value;
        cnt += sizeof(DWORD);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_modify;
        cnt += sizeof(BOOLEAN);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 32044
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x5167B0
BOOL CMessageChangeStat::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32071
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_stat = *reinterpret_cast<WORD*>(pData + cnt);
    cnt += sizeof(WORD);

    m_value = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    m_modify = *reinterpret_cast<BOOLEAN*>(pData + cnt);
    cnt += sizeof(BOOLEAN);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 32099
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x516870
void CMessageChangeStat::Run()
{
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        pSprite->SetAtOffset(m_stat,
            m_value,
            m_modify);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// NOTE: Inlined in `CScreenWorld::StartDialog` (0x68EE90).
CMessageEnterDialogMode::CMessageEnterDialogMode(DWORD nPartyGold, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_nPartyGold = nPartyGold;
}

// 0x4536E0
SHORT CMessageEnterDialogMode::GetCommType()
{
    return BROADCAST_FORCED_OTHERS;
}

// 0x40A0E0
BYTE CMessageEnterDialogMode::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5510
BYTE CMessageEnterDialogMode::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ENTER_DIALOG_MODE;
}

// 0x4FE3D0
void CMessageEnterDialogMode::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID player = pObject->m_remotePlayerID;
    LONG remoteId = pObject->m_remoteObjectID;
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    *dwSize = 0xC;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    memcpy(*pData + cnt, &player, sizeof(player));
    cnt += sizeof(player);
    memcpy(*pData + cnt, &remoteId, sizeof(remoteId));
    cnt += sizeof(remoteId);
    memcpy(*pData + cnt, &m_nPartyGold, sizeof(m_nPartyGold));
    cnt += sizeof(m_nPartyGold);
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x4FE500
BOOL CMessageEnterDialogMode::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID player;
    LONG remoteId, local;
    memcpy(&player, pData + cnt, sizeof(player));
    cnt += sizeof(player);
    memcpy(&remoteId, pData + cnt, sizeof(remoteId));
    cnt += sizeof(remoteId);
    // NOTE: A miss is not fatal: the target becomes INVALID_INDEX and the
    // message is still decoded (the original returns TRUE either way).
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remoteId, local) == TRUE) {
        m_targetId = local;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    memcpy(&m_nPartyGold, pData + cnt, sizeof(m_nPartyGold));
    cnt += sizeof(m_nPartyGold);
    UTIL_ASSERT(dwSize == cnt);
    return TRUE;
}

// NOTE: Run (0x4FE5B0) is the other players' side of StartDialog; the
// message is BROADCAST_FORCED_OTHERS, so single player never runs it.
// 0x4FE5B0
void CMessageEnterDialogMode::Run()
{
    PLAYER_ID idRemotePlayer = 0;

    if (g_pChitin->cNetwork.m_bIsHost == FALSE
        && g_pChitin->cNetwork.m_nServiceProvider != CNetwork::SERV_PROV_NULL) {
        // NOTE: A client of a multiplayer game sends the server its chatter
        // name here (0x436C00). Multiplayer is removed (ADR 0002).
    }

    g_pBaldurChitin->pActiveEngine->SelectEngine(g_pBaldurChitin->m_pEngineWorld);
    g_pBaldurChitin->m_pEngineWorld->m_bInControlOfDialog = FALSE;

    CGameSprite* pSprite = NULL;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetAIType().m_nGender == CAIObjectType::SEX_FEMALE) {
            g_pBaldurChitin->GetTlkTable().field_58 = byte_8BA28C;
        } else {
            g_pBaldurChitin->GetTlkTable().field_58 = byte_8FB954;
        }

        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            g_pBaldurChitin->m_pEngineWorld->SetDialogTokens(pSprite);
        }

        idRemotePlayer = pSprite->m_remotePlayerID;

        if (g_pChitin->cNetwork.GetServiceProvider() == 0
            || g_pChitin->cNetwork.m_idLocalPlayer == pSprite->m_remotePlayerID) {
            g_pBaldurChitin->m_pEngineWorld->m_bInControlOfDialog = TRUE;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_nHostPermittedDialogDelay = 0;
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_bHostPermittedDialog = TRUE;
        g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog = idRemotePlayer;
    }

    g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->StopTime();
    g_pBaldurChitin->m_pEngineWorld->m_bPaused = TRUE;
    g_pBaldurChitin->m_pEngineWorld->sub_695650(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    g_pBaldurChitin->m_pEngineWorld->sub_695570(FALSE, FALSE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)

    g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(9)->SetActive(TRUE);
    g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(9)->GetControl(0)->SetActive(FALSE);
    g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(9)->InvalidateRect(NULL);

    if (g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(g_pBaldurChitin->m_pEngineWorld->GetPanel_21_7())->m_bActive == TRUE) {
        g_pBaldurChitin->m_pEngineWorld->field_114C = g_pBaldurChitin->m_pEngineWorld->GetPanel_21_7();
    } else if (g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(g_pBaldurChitin->m_pEngineWorld->GetPanel_22_0())->m_bActive == TRUE) {
        g_pBaldurChitin->m_pEngineWorld->field_114C = g_pBaldurChitin->m_pEngineWorld->GetPanel_22_0();
    } else {
        g_pBaldurChitin->m_pEngineWorld->field_114C = g_pBaldurChitin->m_pEngineWorld->GetPanel_21_7();
    }

    g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(g_pBaldurChitin->m_pEngineWorld->GetPanel_21_7())->SetActive(FALSE);
    g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(g_pBaldurChitin->m_pEngineWorld->GetPanel_19_0())->SetActive(FALSE);
    g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(g_pBaldurChitin->m_pEngineWorld->GetPanel_21_0())->SetActive(FALSE);
    g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(g_pBaldurChitin->m_pEngineWorld->GetPanel_22_0())->SetActive(FALSE);

    CUIPanel* pDialogPanel = g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(g_pBaldurChitin->m_pEngineWorld->GetPanel_21_0());
    pDialogPanel->SetActive(TRUE);

    CUIControlTextDisplay* pOldDialogDisplay = g_pBaldurChitin->m_pEngineWorld->m_pActiveDialogDisplay;
    g_pBaldurChitin->m_pEngineWorld->m_pActiveDialogDisplay = static_cast<CUIControlTextDisplay*>(pDialogPanel->GetControl(1));
    static_cast<CUIControlTextDisplay*>(pDialogPanel->GetControl(1))->CopyDisplay(pOldDialogDisplay);
    g_pBaldurChitin->m_pEngineWorld->m_pActiveChatDisplay = static_cast<CUIControlTextDisplay*>(pDialogPanel->GetControl(3));

    g_pBaldurChitin->m_pEngineWorld->CopyChatEditBox(pOldDialogDisplay->m_pPanel, pDialogPanel);

    CBaldurEngine::UpdateLabel(pDialogPanel, 0x10000009, "%d", m_nPartyGold);

    if (pSprite != NULL && pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
        CResRef portraitResRef;

        CUIControlButtonSinglePlayerPortrait* pPortrait = static_cast<CUIControlButtonSinglePlayerPortrait*>(pDialogPanel->GetControl(11));

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 10583
        UTIL_ASSERT(pPortrait != NULL);

        pPortrait->SetEnabled(FALSE);
        portraitResRef = pSprite->GetBaseStats()->m_portraitSmall;
        pPortrait->SetPortrait(portraitResRef);
    }

    // NOTE: Uninline.
    g_pBaldurChitin->m_pEngineWorld->SetNewViewSize(CInfinity::stru_8E7958, FALSE);

    INT x;
    INT y;
    g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->GetInfinity()->GetViewPosition(x, y);
    // DEVIATION: Without the camera zoom, below too.
    g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->GetInfinity()->Unzoom(x, y);
    g_pBaldurChitin->m_pEngineWorld->field_F12 = CPoint(x, y);

    g_pBaldurChitin->GetObjectCursor()->SetCursor(0, FALSE);
    g_pBaldurChitin->GetObjectGame()->m_tempCursor = 4;
    g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_nScrollState = 0;

    if (g_pBaldurChitin->m_pEngineWorld->m_bInControlOfDialog) {
        g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode = 0x502;
    } else {
        g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode = 0x182;
    }

    g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->GetInfinity()->GetViewPosition(x, y);
    g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->GetInfinity()->Unzoom(x, y);
    g_pBaldurChitin->m_pEngineWorld->field_F12 = CPoint(x, y);

    CResRef resRefArea;
    resRefArea = g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_resRef;
    g_pBaldurChitin->m_pEngineWorld->field_F1A = resRefArea;

    g_pBaldurChitin->m_pEngineWorld->DisplayText(CString(""), CString(""), RGB(0, 0, 0), RGB(0, 0, 0), -1, TRUE); // re-lint: disable RE002 (char-based CString in this tree; no _T in the tree)

    g_pBaldurChitin->m_pEngineWorld->m_internalLoadedDialog.field_54 = TRUE;
}

// -----------------------------------------------------------------------------

// NOTE: Inlined in `CScreenWorld::StartDialog` (0x68F4EB).
CMessageLoadDialog::CMessageLoadDialog(const CString& sDialog, LONG nTalkerId, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_sDialog = sDialog;
    m_nTalkerId = nTalkerId;
}

// 0x4F5B40
CMessageLoadDialog::~CMessageLoadDialog()
{
}

// 0x43E170
SHORT CMessageLoadDialog::GetCommType()
{
    return BROADCAST_FORCED;
}

// 0x40A0E0
BYTE CMessageLoadDialog::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F5B10
BYTE CMessageLoadDialog::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_LOAD_DIALOG;
}

// 0x502B40
void CMessageLoadDialog::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14285
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // The exe stores 0xA into *dwSize here (0x502C0D) but the store is dead —
    // it is never read before the size computation below overwrites it
    // (0x502C1F).
    *dwSize = 0xA;

    *dwSize = m_sDialog.GetLength() + 0x12;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14308
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    SHORT nameLength = static_cast<SHORT>(m_sDialog.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = nameLength;
    cnt += sizeof(SHORT);

    memcpy(*pData + cnt, m_sDialog.GetBuffer(nameLength), nameLength);
    cnt += nameLength;

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_nTalkerId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pObject->m_remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = pObject->m_remoteObjectID;
        cnt += sizeof(LONG);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_nTalkerId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
        cnt += sizeof(LONG);
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14362
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x502D60
BOOL CMessageLoadDialog::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14390
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    SHORT dialogLength = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    m_sDialog = CString(reinterpret_cast<const char*>(pData + cnt), dialogLength);
    cnt += dialogLength;

    remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) == TRUE) {
        m_nTalkerId = localObjectID;
    } else if (remoteObjectID != CGameObjectArray::INVALID_INDEX || remotePlayerID != 0) {
        return FALSE;
    } else {
        m_nTalkerId = CGameObjectArray::INVALID_INDEX;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 14442
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x502EB0
void CMessageLoadDialog::Run()
{
    CGameAIBase* pCharacter;
    CGameAIBase* pTalker;
    BYTE rc;

    if (m_targetId != CGameObjectArray::INVALID_INDEX && m_nTalkerId != CGameObjectArray::INVALID_INDEX) {
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pCharacter),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            do {
                rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_nTalkerId,
                    CGameObjectArray::THREAD_ASYNCH,
                    reinterpret_cast<CGameObject**>(&pTalker),
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc == CGameObjectArray::SUCCESS) {
                pCharacter->m_lTalkedTo.Set(pTalker->GetAIType());
                pTalker->m_lTalkedTo.Set(pCharacter->GetAIType());

                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_nTalkerId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);

                g_pBaldurChitin->GetScreenWorld()->GetInternalLoadedDialog()->Load(CResRef(m_sDialog),
                    m_targetId,
                    m_nTalkerId);
            }

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    }
}

// -----------------------------------------------------------------------------

// NOTE: Inlined in `CGameDialogReply::Pick` (0x4857A8).
CMessageInsertResponse::CMessageInsertResponse(const CAIResponse& response, BOOL checkCurrentResponse, BOOL clearActions, BOOL bInstantActions, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_response.Set(response);
    m_checkCurrentResponse = checkCurrentResponse;
    m_clearActions = clearActions;
    m_bInstantActions = bInstantActions;
}

// 0x4632B0
CMessageInsertResponse::~CMessageInsertResponse()
{
}

// 0x40A0D0
SHORT CMessageInsertResponse::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageInsertResponse::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x463280
BYTE CMessageInsertResponse::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_INSERT_RESPONSE;
}

// 0x5017E0
void CMessageInsertResponse::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // The original normalizes each action's three object types through a
    // copy, so the wire carries the values CAIObjectType::Set produces
    // (subrace 0xFF becomes 0, an unset class mask is filled from the
    // class), exactly as CMessageAddAction::MarshalMessage does.
    CAIObjectType objectType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 13427
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // The 0x1E-byte header: the remote ids of the shared target, the three
    // response flags, the response's four shorts and the action count.
    *dwSize = sizeof(PLAYER_ID)
        + sizeof(LONG)
        + 3 * sizeof(BOOL)
        + 4 * sizeof(SHORT)
        + sizeof(SHORT);

    SHORT nActions = 0;

    POSITION pos = m_response.m_actionList.GetHeadPosition();
    while (pos != NULL) {
        CAIAction* pAction = m_response.m_actionList.GetNext(pos);

        *dwSize += sizeof(SHORT);

        *dwSize += static_cast<DWORD>(pAction->m_actorID.GetName().GetLength()) + sizeof(SHORT);
        *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
        *dwSize += static_cast<DWORD>(pAction->m_acteeID.GetName().GetLength()) + sizeof(SHORT);
        *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
        *dwSize += static_cast<DWORD>(pAction->m_acteeID2.GetName().GetLength()) + sizeof(SHORT);
        *dwSize += 9 * sizeof(BYTE) + sizeof(DWORD) + sizeof(PLAYER_ID) + sizeof(LONG) + 5 * sizeof(BYTE);
        *dwSize += 3 * sizeof(LONG);
        *dwSize += static_cast<DWORD>(pAction->GetString1().GetLength()) + sizeof(SHORT);
        *dwSize += static_cast<DWORD>(pAction->GetString2().GetLength()) + sizeof(SHORT);
        *dwSize += sizeof(CPoint);

        nActions++;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 13513
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);

    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);

    *reinterpret_cast<BOOL*>(*pData + cnt) = m_checkCurrentResponse;
    cnt += sizeof(BOOL);

    *reinterpret_cast<BOOL*>(*pData + cnt) = m_clearActions;
    cnt += sizeof(BOOL);

    *reinterpret_cast<BOOL*>(*pData + cnt) = m_bInstantActions;
    cnt += sizeof(BOOL);

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_response.m_weight;
    cnt += sizeof(SHORT);

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_response.m_responseNum;
    cnt += sizeof(SHORT);

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_response.m_responseSetNum;
    cnt += sizeof(SHORT);

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_response.m_scriptNum;
    cnt += sizeof(SHORT);

    *reinterpret_cast<SHORT*>(*pData + cnt) = nActions;
    cnt += sizeof(SHORT);

    pos = m_response.m_actionList.GetHeadPosition();
    while (pos != NULL) {
        CAIAction* pAction = m_response.m_actionList.GetNext(pos);

        *reinterpret_cast<SHORT*>(*pData + cnt) = pAction->m_actionID;
        cnt += sizeof(SHORT);

        for (int index = 0; index < 3; index++) {
            const CAIObjectType* pType;
            switch (index) {
            case 0:
                pType = &pAction->m_actorID;
                break;
            case 1:
                pType = &pAction->m_acteeID;
                break;
            default:
                pType = &pAction->m_acteeID2;
                break;
            }

            objectType.Set(*pType);

            CString sName;
            sName = objectType.GetName();

            SHORT nameLength = static_cast<SHORT>(sName.GetLength());
            *reinterpret_cast<SHORT*>(*pData + cnt) = nameLength;
            cnt += sizeof(SHORT);

            memcpy(*pData + cnt, sName.GetBuffer(nameLength), nameLength);
            cnt += nameLength;

            (*pData)[cnt++] = objectType.m_nEnemyAlly;
            (*pData)[cnt++] = objectType.m_nGeneral;
            (*pData)[cnt++] = objectType.m_nRace;
            (*pData)[cnt++] = objectType.m_nSubRace;
            (*pData)[cnt++] = objectType.m_nClass;
            (*pData)[cnt++] = objectType.m_nSpecific;
            (*pData)[cnt++] = objectType.m_nGender;
            (*pData)[cnt++] = objectType.m_nAlignment;
            (*pData)[cnt++] = objectType.m_nAvClass;

            *reinterpret_cast<DWORD*>(*pData + cnt) = objectType.m_nClassMask;
            cnt += sizeof(DWORD);

            CGameObject* pInstance;
            do {
                rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(objectType.m_nInstance,
                    CGameObjectArray::THREAD_ASYNCH,
                    &pInstance,
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc == CGameObjectArray::SUCCESS) {
                *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = pInstance->m_remotePlayerID;
                cnt += sizeof(PLAYER_ID);

                *reinterpret_cast<LONG*>(*pData + cnt) = pInstance->m_remoteObjectID;
                cnt += sizeof(LONG);

                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(objectType.m_nInstance,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            } else {
                *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = 0;
                cnt += sizeof(PLAYER_ID);

                *reinterpret_cast<LONG*>(*pData + cnt) = CGameObjectArray::INVALID_INDEX;
                cnt += sizeof(LONG);
            }

            for (int nSpecialCase = 0; nSpecialCase < 5; nSpecialCase++) {
                (*pData)[cnt++] = objectType.m_SpecialCase[nSpecialCase];
            }
        }

        *reinterpret_cast<LONG*>(*pData + cnt) = pAction->m_specificID;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = pAction->m_specificID2;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = pAction->m_specificID3;
        cnt += sizeof(LONG);

        CString sString1;
        sString1 = pAction->GetString1();

        SHORT stringLength = static_cast<SHORT>(sString1.GetLength());
        *reinterpret_cast<SHORT*>(*pData + cnt) = stringLength;
        cnt += sizeof(SHORT);

        memcpy(*pData + cnt, sString1.GetBuffer(stringLength), stringLength);
        cnt += stringLength;

        CString sString2;
        sString2 = pAction->GetString2();

        stringLength = static_cast<SHORT>(sString2.GetLength());
        *reinterpret_cast<SHORT*>(*pData + cnt) = stringLength;
        cnt += sizeof(SHORT);

        memcpy(*pData + cnt, sString2.GetBuffer(stringLength), stringLength);
        cnt += stringLength;

        *reinterpret_cast<LONG*>(*pData + cnt) = pAction->m_dest.x;
        cnt += sizeof(LONG);

        *reinterpret_cast<LONG*>(*pData + cnt) = pAction->m_dest.y;
        cnt += sizeof(LONG);
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 13727
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x501FE0
BOOL CMessageInsertResponse::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    CAIObjectType objectType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
    CAIAction action;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 13769
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_checkCurrentResponse = *reinterpret_cast<BOOL*>(pData + cnt);
    cnt += sizeof(BOOL);

    m_clearActions = *reinterpret_cast<BOOL*>(pData + cnt);
    cnt += sizeof(BOOL);

    m_bInstantActions = *reinterpret_cast<BOOL*>(pData + cnt);
    cnt += sizeof(BOOL);

    m_response.m_weight = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    m_response.m_responseNum = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    m_response.m_responseSetNum = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    m_response.m_scriptNum = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    SHORT nActions = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    while (nActions != 0) {
        action.m_actionID = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);

        for (int index = 0; index < 3; index++) {
            SHORT nameLength = *reinterpret_cast<SHORT*>(pData + cnt);
            cnt += sizeof(SHORT);

            CString sName(reinterpret_cast<const char*>(pData + cnt), nameLength);
            cnt += nameLength;

            objectType.m_sName = sName;

            objectType.m_nEnemyAlly = pData[cnt++];
            objectType.m_nGeneral = pData[cnt++];
            objectType.m_nRace = pData[cnt++];
            objectType.m_nSubRace = pData[cnt++];
            objectType.m_nClass = pData[cnt++];
            objectType.m_nSpecific = pData[cnt++];
            objectType.m_nGender = pData[cnt++];
            objectType.m_nAlignment = pData[cnt++];
            objectType.m_nAvClass = pData[cnt++];

            objectType.m_nClassMask = *reinterpret_cast<DWORD*>(pData + cnt);
            cnt += sizeof(DWORD);

            PLAYER_ID instancePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
            cnt += sizeof(PLAYER_ID);

            LONG instanceObjectID = *reinterpret_cast<LONG*>(pData + cnt);
            cnt += sizeof(LONG);

            LONG instance;
            if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(instancePlayerID, instanceObjectID, instance) == TRUE) {
                objectType.m_nInstance = instance;
            } else if (instancePlayerID == 0 && instanceObjectID == CGameObjectArray::INVALID_INDEX) {
                objectType.m_nInstance = CGameObjectArray::INVALID_INDEX;
            } else {
                return FALSE;
            }

            objectType.SetSpecialCase(pData + cnt);
            cnt += 5 * sizeof(BYTE);

            switch (index) {
            case 0:
                action.m_actorID.Set(objectType);
                break;
            case 1:
                action.m_acteeID.Set(objectType);
                break;
            default:
                action.m_acteeID2.Set(objectType);
                break;
            }
        }

        action.m_specificID = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        action.m_specificID2 = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        action.m_specificID3 = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        SHORT stringLength = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);
        action.SetString1(CString(reinterpret_cast<const char*>(pData + cnt), stringLength));
        cnt += stringLength;

        stringLength = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);
        action.SetString2(CString(reinterpret_cast<const char*>(pData + cnt), stringLength));
        cnt += stringLength;

        action.m_dest.x = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        action.m_dest.y = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        m_response.Add(action);

        nActions--;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 13981
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x502570
void CMessageInsertResponse::Run()
{
    CGameAIBase* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pObject),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if ((pObject->GetObjectType() & CGameObject::TYPE_AIBASE) != 0) {
            if (m_bInstantActions == TRUE) {
                // The response's dialog-instant actions (DLGINST.IDS) run
                // now, each as the object's current action; the rest are
                // queued below.
                POSITION pos = m_response.m_actionList.GetHeadPosition();
                while (pos != NULL) {
                    CAIAction curAction;
                    curAction = pObject->m_curAction;

                    POSITION posAction = pos;
                    CAIAction* pAction = m_response.m_actionList.GetNext(pos);
                    pAction->m_internalFlags |= 0x2;

                    if (g_pBaldurChitin->GetObjectGame()->GetRuleTables().m_lDLGINST.Find(pAction->GetActionID()) != NULL) {
                        pObject->SetCurrAction(*pAction);
                        pObject->ExecuteAction();
                        m_response.m_actionList.RemoveAt(posAction);
                        delete pAction;
                    }

                    pObject->SetCurrAction(curAction);
                }
            }

            if (m_response.m_actionList.GetCount() > 0) {
                pObject->InsertResponse(m_response, m_checkCurrentResponse, m_clearActions);
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// NOTE: Inlined in `CGameDialogSprite::AsynchronousUpdate` (0x4841A2).
CMessagePickedDialogResponse::CMessagePickedDialogResponse(const CString& sName, LONG nEntryIndex, LONG nMarker, COLORREF rgbNameColor, LONG nRemoveRepliesTarget, const CString& sNextDialog, LONG nTalkerId, LONG nCharacterId, DWORD nNextEntryIndex, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_nEntryIndex = nEntryIndex;
    m_nMarker = nMarker;
    m_rgbNameColor = rgbNameColor;
    m_sName = sName;
    m_nRemoveRepliesTarget = nRemoveRepliesTarget;
    m_sNextDialog = sNextDialog;
    m_nTalkerId = nTalkerId;
    m_nCharacterId = nCharacterId;
    m_nNextEntryIndex = nNextEntryIndex;
    field_30 = FALSE;
}

// 0x4844F0
CMessagePickedDialogResponse::~CMessagePickedDialogResponse()
{
}

// 0x40A0D0
SHORT CMessagePickedDialogResponse::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessagePickedDialogResponse::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4844C0
BYTE CMessagePickedDialogResponse::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PICKED_DIALOG_RESPONSE;
}

// 0x4FDF80
void CMessagePickedDialogResponse::Run()
{
    CMessage* pMessage;

    pMessage = new CMessageRemoveReplies(m_nEntryIndex,
        m_nMarker,
        m_rgbNameColor,
        m_sName,
        m_nRemoveRepliesTarget,
        m_nRemoveRepliesTarget);
    g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE, pMessage->GetCommType());

    pMessage = new CMessageLoadDialog(m_sNextDialog,
        m_nTalkerId,
        m_nCharacterId,
        m_nCharacterId);
    g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE, pMessage->GetCommType());

    pMessage = new CMessageEnterDialog(m_nNextEntryIndex,
        field_30,
        m_targetId,
        m_targetId);
    g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE, pMessage->GetCommType());
}

// -----------------------------------------------------------------------------

// 0x45B890
//
// NOTE: The exe writes m_sScope (0xC) then m_sName (0x10) via the
// CString copy ctor 0x7FCD07 and finally the four scalars; a0 is the NAME,
// a1 the SCOPE.  Only 0x4F1A55/0x4F1B38 call it out-of-line; every other
// exe site inlines this body.
CMessageSetVariable::CMessageSetVariable(const CString& sName, const CString& sScope,
    LONG nValue, BYTE bIncrement, LONG caller, LONG target, DWORD dwFlags)
    : CMessage(caller, target)
{
    m_sScope = sScope;
    m_sName = sName;
    m_nValue = nValue;
    m_bIncrement = bIncrement;
    m_dwFlags = dwFlags;
}

// 0x50A4D0
void CMessageSetVariable::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    UTIL_ASSERT(pData != NULL && dwSize != NULL);
    CGameObject* object;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH, &object, INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }
    PLAYER_ID player = object->m_remotePlayerID;
    LONG remote = object->m_remoteObjectID;
    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH, INFINITE);
    *dwSize = 21 + m_sName.GetLength() + m_sScope.GetLength();
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);
    DWORD cnt = 0;
    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = player;
    cnt += sizeof(PLAYER_ID);
    *reinterpret_cast<LONG*>(*pData + cnt) = remote;
    cnt += sizeof(LONG);
    SHORT length = static_cast<SHORT>(m_sName.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = length;
    cnt += sizeof(SHORT);
    memcpy(*pData + cnt, m_sName.GetBuffer(length), length);
    cnt += length;
    length = static_cast<SHORT>(m_sScope.GetLength());
    *reinterpret_cast<SHORT*>(*pData + cnt) = length;
    cnt += sizeof(SHORT);
    memcpy(*pData + cnt, m_sScope.GetBuffer(length), length);
    cnt += length;
    *reinterpret_cast<LONG*>(*pData + cnt) = m_nValue;
    cnt += sizeof(LONG);
    (*pData)[cnt++] = m_bIncrement;
    *reinterpret_cast<DWORD*>(*pData + cnt) = m_dwFlags;
    cnt += sizeof(DWORD);
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x50A6C0
BOOL CMessageSetVariable::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21254
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID player = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remote = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG local;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(player, remote, local) == TRUE) {
        m_targetId = local;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    // The name comes first on the wire, then the scope (0x50A75F stores the
    // first string to +0x10, 0x50A79B the second to +0xC), the order
    // MarshalMessage writes them in.
    SHORT length = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);
    m_sName = CString(reinterpret_cast<const char*>(pData + cnt), length);
    cnt += length;

    length = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);
    m_sScope = CString(reinterpret_cast<const char*>(pData + cnt), length);
    cnt += length;

    m_nValue = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    m_bIncrement = pData[cnt++];
    m_dwFlags = *reinterpret_cast<DWORD*>(pData + cnt);
    cnt += sizeof(DWORD);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 21302
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}

// 0x50A820
void CMessageSetVariable::Run()
{
    CGameObject* pObject;
    BYTE rc;

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (pObject != NULL && (m_dwFlags & 0x6) != 0) {
        if ((m_dwFlags & 0x2) != 0) {
            CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(m_sScope);
            if (pArea != NULL) {
                pArea->GetNamedCreatures()->RemoveKey(m_sName, TRUE, pObject->m_id);
            }
        }

        if ((m_dwFlags & 0x4) != 0) {
            g_pBaldurChitin->GetObjectGame()->GetNamedCreatures()->RemoveKey(m_sName, TRUE, pObject->m_id);
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (strcmp(m_sScope, "GLOBAL") == 0) {
        CVariable* pVariable = g_pBaldurChitin->GetObjectGame()->GetVariables()->FindKey(m_sName);
        if (pVariable != NULL) {
            if (m_bIncrement == TRUE) {
                pVariable->m_intValue += m_nValue;
            } else {
                pVariable->m_intValue = m_nValue;
            }
        } else {
            CVariable* pNew = new CVariable();
            pNew->SetName(m_sName);
            pNew->m_intValue = m_nValue;
            g_pBaldurChitin->GetObjectGame()->m_variables.AddKey(*pNew);
            delete pNew;
        }
    }

    // NOTE: The original goes on to the LOCALS and area checks after a GLOBAL
    // variable, as it does here.
    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (strcmp(m_sScope, "LOCALS") == 0) {
        if (pObject != NULL && pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
            CString sName(m_sName);
            CVariable* pVariable = pSprite->GetLocalVariables()->FindKey(sName);
            if (pVariable != NULL) {
                if (m_bIncrement == TRUE) {
                    pVariable->m_intValue += m_nValue;
                } else {
                    pVariable->m_intValue = m_nValue;
                }
            } else {
                CVariable* pNew = new CVariable();
                pNew->SetName(sName);
                pNew->m_intValue = m_nValue;
                pSprite->GetLocalVariables()->AddKey(*pNew);
                delete pNew;
            }
        }
    } else {
        if (strcmp(m_sScope, "MYAREA") == 0) {
            // NOTE: The area's name is read as a C string from the start of
            // the area (its header's RESREF), as the original does.
            m_sScope = reinterpret_cast<const char*>(pObject->m_pArea->m_header.m_areaName);
        }

        CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(m_sScope);
        if (pArea != NULL) {
            CVariable* pVariable = pArea->GetVariables()->FindKey(m_sName);
            if (pVariable != NULL) {
                if (m_bIncrement == TRUE) {
                    pVariable->m_intValue += m_nValue;
                } else {
                    pVariable->m_intValue = m_nValue;
                }
            } else {
                CVariable* pNew = new CVariable();
                pNew->SetName(m_sName);
                pNew->m_intValue = m_nValue;
                pArea->m_variables.AddKey(*pNew);
                delete pNew;
            }
        }
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// -----------------------------------------------------------------------------

// 0x5152C0
CMessageGroup::CMessageGroup(const std::list<CMessage*>& messages, LONG caller, LONG target)
    : CMessage(caller, target)
{
    // The exe's VC6 std::list copies its (empty) allocator byte from the
    // caller argument: mov dl,[esp+0x28] at 0x5152F4, mov [esi+0xC],dl at
    // 0x515303.
    m_anAllocator[0] = static_cast<BYTE>(caller);
    m_messages = messages; // inlined std::list operator= (self-guard 0x51531C)
}

// 0x515430
CMessageGroup::~CMessageGroup()
{
    for (std::list<CMessage*>::iterator it = m_messages.begin(); it != m_messages.end(); ++it) {
        if (*it != NULL) {
            delete *it;
            *it = NULL;
        }
    }
}

// 0x40A0D0
SHORT CMessageGroup::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageGroup::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x515400
BYTE CMessageGroup::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_GROUP;
}

// 0x5157F0
void CMessageGroup::Run()
{
    for (std::list<CMessage*>::iterator it = m_messages.begin(); it != m_messages.end(); ++it) {
        (*it)->Run();
    }
}

// 0x5154E0
void CMessageGroup::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30862
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        *dwSize = 0;
        return;
    }

    PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
    LONG remoteObjectID = pObject->m_remoteObjectID;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // Marshalled size of one sub-message (a CMessageAddEffect).
    const DWORD SUBMESSAGE_SIZE = 0x59;

    *dwSize = sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(BYTE) + sizeof(DWORD)
        + static_cast<DWORD>(m_messages.size()) * SUBMESSAGE_SIZE;
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30941
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;

    memcpy(*pData + cnt, &remotePlayerID, sizeof(remotePlayerID));
    cnt += sizeof(remotePlayerID);

    memcpy(*pData + cnt, &remoteObjectID, sizeof(remoteObjectID));
    cnt += sizeof(remoteObjectID);

    BYTE nCount = static_cast<BYTE>(m_messages.size());
    memcpy(*pData + cnt, &nCount, sizeof(nCount));
    cnt += sizeof(nCount);

    memcpy(*pData + cnt, &SUBMESSAGE_SIZE, sizeof(SUBMESSAGE_SIZE));
    cnt += sizeof(SUBMESSAGE_SIZE);

    BYTE* pSubData = *pData + cnt;
    for (std::list<CMessage*>::iterator it = m_messages.begin(); it != m_messages.end(); ++it) {
        DWORD subSize = 0;
        (*it)->MarshalMessage(&pSubData, &subSize);
        pSubData += subSize;
        cnt += subSize;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30985
    UTIL_ASSERT(cnt == *dwSize);
}

// Inverse of MarshalMessage: resolve the local target id, then rebuild one
// CMessageAddEffect per serialised entry.  Each entry's bytes are copied into a
// scratch buffer past the spec-message header that the sub-message's own
// UnmarshalMessage skips.
// 0x515670
BOOL CMessageGroup::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 31015
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID;
    LONG remoteObjectID, localObjectID;
    memcpy(&remotePlayerID, pData + cnt, sizeof(remotePlayerID));
    memcpy(&remoteObjectID, pData + cnt + sizeof(PLAYER_ID), sizeof(remoteObjectID));
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
            remoteObjectID, localObjectID)
        != TRUE) {
        return FALSE;
    }
    m_targetId = localObjectID;

    BYTE nCount;
    DWORD subSize;
    memcpy(&nCount, pData + cnt + sizeof(PLAYER_ID) + sizeof(LONG), sizeof(nCount));
    memcpy(&subSize, pData + cnt + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(BYTE),
        sizeof(subSize));
    DWORD dataOffset = cnt + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(BYTE) + sizeof(DWORD);

    BYTE* pSubBuf = new BYTE[CNetwork::SPEC_MSG_HEADER_LENGTH + subSize];

    for (BYTE i = 0; i < nCount; i++) {
        memcpy(pSubBuf + CNetwork::SPEC_MSG_HEADER_LENGTH, pData + dataOffset, subSize);
        dataOffset += subSize;

        CMessageAddEffect* pSub = new CMessageAddEffect(NULL, 0, 0);
        pSub->UnmarshalMessage(pSubBuf, CNetwork::SPEC_MSG_HEADER_LENGTH + subSize);

        m_messages.push_back(pSub);
    }

    delete[] pSubBuf;
    return TRUE;
}

// NOTE: Inlined in CGameEffectDeath::ApplyEffect (0x4AB510) and the skill
// unsummon (0x4B4BD0): the vtable 0x84C3A8 and the three ids.
CMessage89::CMessage89(LONG spriteId, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_spriteId = spriteId;
}

// 0x453510
SHORT CMessage89::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessage89::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4AD380
BYTE CMessage89::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_89;
}

// 0x5129D0
void CMessage89::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_spriteId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    // NOTE: Only in a multiplayer game, for a sprite another player owns
    // (docs/adr/0002-single-player-only.md): never here.
    if (g_pChitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL
        && g_pChitin->cNetwork.m_idLocalPlayer != pObject->m_remotePlayerID) {
        if (pObject->GetObjectType() != CGameObject::TYPE_SPRITE) {
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_spriteId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            return;
        }

        // 0x586DC0
        Icewind586B70::Instance()->sub_586DC0(static_cast<CGameSprite*>(pObject));
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_spriteId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// NOTE: Inlined in CGameEffectDeath::ApplyEffect (0x4AB510): the vtable
// 0x84C38C and the three ids.
CMessage96::CMessage96(LONG spriteId, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_spriteId = spriteId;
}

// 0x453510
SHORT CMessage96::GetCommType()
{
    return BROADCAST;
}

// 0x40A0E0
BYTE CMessage96::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4AD390
BYTE CMessage96::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_96;
}

// 0x513180
void CMessage96::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_spriteId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    // NOTE: Only in a multiplayer game, for a sprite another player owns
    // (docs/adr/0002-single-player-only.md): never here.
    if (g_pChitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL
        && g_pChitin->cNetwork.m_idLocalPlayer != pObject->m_remotePlayerID) {
        if (pObject->GetObjectType() != CGameObject::TYPE_SPRITE) {
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_spriteId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            return;
        }

        Icewind586B70::Instance()->Remove(static_cast<CGameSprite*>(pObject));
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_spriteId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// ---------------------------------------------------------------------------

// NOTE: The original folds this body into 0x4088A0 (identical-code folding:
// every GetCommType returning BROADCAST_OTHERS is one function there), whose
// address marker stays on the copies the tree already labels.
SHORT CMessageProjectileTrailingVFX::GetCommType()
{
    return BROADCAST_OTHERS;
}

// NOTE: The original's GetMsgType slot holds 0x40A0E0, the one shared body
// every plain CMessage subclass folds into there (CMessageAddAction carries
// the address marker).
BYTE CMessageProjectileTrailingVFX::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4F6A70
BYTE CMessageProjectileTrailingVFX::GetMsgSubType()
{
    // NOTE: The BYTE at 0x84CF2D (86).
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PROJECTILE_TRAILING_VFX;
}

// 0x799CA0
void CMessageProjectileTrailingVFX::Run()
{
    // NOTE: The exe's body is a bare `ret` (the same empty virtual as
    // IcewindCGameEffectDominate's 0x799CA0 neighbours); the message only
    // exists to announce a trailing effect to the other players.
}

// 0x511D00
void CMessageProjectileTrailingVFX::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28029
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    PLAYER_ID remotePlayerID = 0;
    LONG remoteObjectID = CGameObjectArray::INVALID_INDEX;

    CGameObject* object;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &object,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        remotePlayerID = object->m_remotePlayerID;
        remoteObjectID = object->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    CString resName;
    m_resRef.CopyToString(resName);
    DWORD resLength = resName.GetLength();
    DWORD areaLength = m_resRef2.GetLength();

    *dwSize = 28 + resLength + areaLength;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28063
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

    DWORD cnt = 0;
    *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
    cnt += sizeof(PLAYER_ID);
    *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
    cnt += sizeof(LONG);
    (*pData)[cnt++] = static_cast<BYTE>(resLength);
    memcpy(*pData + cnt, resName.GetBuffer(resLength), resLength);
    cnt += resLength;
    (*pData)[cnt++] = static_cast<BYTE>(areaLength);
    memcpy(*pData + cnt, m_resRef2.GetBuffer(areaLength), areaLength);
    cnt += areaLength;
    *reinterpret_cast<LONG*>(*pData + cnt) = m_launchX;
    cnt += sizeof(LONG);
    *reinterpret_cast<LONG*>(*pData + cnt) = m_launchY;
    cnt += sizeof(LONG);
    *reinterpret_cast<LONG*>(*pData + cnt) = m_targetX;
    cnt += sizeof(LONG);
    *reinterpret_cast<LONG*>(*pData + cnt) = m_targetY;
    cnt += sizeof(LONG);
    *reinterpret_cast<SHORT*>(*pData + cnt) = m_launchHeight;
    cnt += sizeof(SHORT);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28110
    UTIL_ASSERT(cnt == *dwSize);
}

// 0x511F40
BOOL CMessageProjectileTrailingVFX::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // The exe builds (and tears down) an unused CString and CAIObjectType on
    // its stack; keep locals to mirror it.
    CString unusedString;
    CAIObjectType unusedType;
    (void)unusedString;
    (void)unusedType;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 28147
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;
    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);
    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
            remoteObjectID, localObjectID)
        == TRUE) {
        m_targetId = localObjectID;
    } else {
        m_targetId = CGameObjectArray::INVALID_INDEX;
    }

    BYTE resLength = pData[cnt++];
    CHAR resName[9] = {};
    memcpy(resName, pData + cnt, resLength);
    cnt += resLength;
    CString resString(resName, resLength);
    m_resRef = resString;

    BYTE areaLength = pData[cnt++];
    CHAR areaName[9] = {};
    memcpy(areaName, pData + cnt, areaLength);
    cnt += areaLength;
    CString areaString(areaName, areaLength);
    m_resRef2 = areaString;

    m_launchX = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);
    m_launchY = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);
    m_targetX = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);
    m_targetY = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);
    m_launchHeight = *reinterpret_cast<SHORT*>(pData + cnt);
    return TRUE;
}

// NOTE: The original folds this body into 0x4088A0 (identical-code folding:
// every GetCommType returning BROADCAST_OTHERS is one function there), whose
// address marker stays on the copies the tree already labels.
SHORT CMessageProjectileImmumityUpdate::GetCommType()
{
    return BROADCAST_OTHERS;
}

// 0x514F60
CMessageProjectileImmumityUpdate::CMessageProjectileImmumityUpdate(CGameSprite* pSprite, LONG caller, LONG target)
    : CMessage(caller, target)
{
    if (pSprite != NULL) {
        m_projectileImmunities = pSprite->GetDerivedStats()->m_cImmunitiesProjectile;
    }
}

// 0x514FF0
CMessageProjectileImmumityUpdate::~CMessageProjectileImmumityUpdate()
{
}

// NOTE: The original's slot holds 0x40A0E0, the one GetMsgType body every
// CMessage subclass shares (identical-code folding), so the address stays on
// the copies the tree already labels.
BYTE CMessageProjectileImmumityUpdate::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// NOTE: The original's slot holds 0x516D40, one body for both immunity
// messages (vtables 0x84D548 and 0x84D580): it returns the spell-level
// immunities subtype (the byte at 0x84CF3F) for this message too.
BYTE CMessageProjectileImmumityUpdate::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPELL_LEVEL_IMMUNITIES_UPDATE;
}

// 0x515010
void CMessageProjectileImmumityUpdate::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30714
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        BYTE* immunities;
        ULONG immunitySize = m_projectileImmunities.Marshal(&immunities);

        *dwSize = sizeof(PLAYER_ID)
            + sizeof(LONG)
            + sizeof(ULONG)
            + immunitySize;

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30742
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<ULONG*>(*pData + cnt) = immunitySize;
        cnt += sizeof(ULONG);

        memcpy(*pData + cnt, immunities, immunitySize);
        cnt += immunitySize;

        if (immunities != NULL) {
            delete[] immunities;
        }

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 30773
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x515180
BOOL CMessageProjectileImmumityUpdate::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 30788
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    ULONG immunitySize = *reinterpret_cast<ULONG*>(pData + cnt);
    cnt += sizeof(ULONG);

    m_projectileImmunities.Unmarshal(pData + cnt, immunitySize);
    cnt += immunitySize;

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID,
            remoteObjectID, localObjectID)
        != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    return TRUE;
}

// 0x515210
void CMessageProjectileImmumityUpdate::Run()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
            pSprite->GetDerivedStats()->m_cImmunitiesProjectile = m_projectileImmunities;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// -----------------------------------------------------------------------------

// NOTE: Inlined in CGameSprite::ExecuteAction at 0x72A883-0x72A892.
CMessageRemoveItem::CMessageRemoveItem(SHORT slot, LONG caller, LONG target)
    : CMessage(caller, target)
{
    m_slot = slot;
}

// 0x40A0D0
SHORT CMessageRemoveItem::GetCommType()
{
    return SEND;
}

// 0x40A0E0
BYTE CMessageRemoveItem::GetMsgType()
{
    return CBaldurMessage::MSG_TYPE_CMESSAGE;
}

// 0x4641F0
BYTE CMessageRemoveItem::GetMsgSubType()
{
    return CBaldurMessage::MSG_SUBTYPE_CMESSAGE_REMOVE_ITEM;
}

// 0x504070
void CMessageRemoveItem::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15295
    UTIL_ASSERT(pData != NULL && dwSize != NULL);

    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
        LONG remoteObjectID = pObject->m_remoteObjectID;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        *dwSize = sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 15316
        UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);

        DWORD cnt = 0;

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = remotePlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = remoteObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<SHORT*>(*pData + cnt) = m_slot;
        cnt += sizeof(SHORT);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
        // __LINE__: 15339
        UTIL_ASSERT(cnt == *dwSize);
    } else {
        *dwSize = 0;
    }
}

// 0x504250
void CMessageRemoveItem::Run()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CItem* pItem = pSprite->m_equipment.m_items[m_slot];
            if (pItem != NULL) {
                pSprite->Unequip(m_slot);
                // The original re-reads the slot after Unequip (0x50430A).
                pGame->AddDisposableItem(pSprite->m_equipment.m_items[m_slot]);
                pSprite->m_equipment.m_items[m_slot] = NULL;
                if (m_slot == pSprite->m_equipment.m_selectedWeapon) {
                    pSprite->EquipMostDamagingMelee();
                }
            }

            CMessage* message = new CMessageSpriteEquipment(pSprite, pSprite->GetId(), pSprite->GetId());
            // 0x504374 calls the three-argument AddMessage after evaluating
            // GetCommType (0x4F7530), not the two-argument wrapper (0x4F7500).
            g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE, message->GetCommType());

            static_cast<CBaldurEngine*>(g_pBaldurChitin->pActiveEngine)->UpdatePersonalItemStatus(m_targetId);

            if (m_slot >= CGameSpriteEquipment::SLOT_WEAPON && m_slot <= CGameSpriteEquipment::SLOT_WEAPON + 7) {
                pSprite->SetQuickWeapon(static_cast<BYTE>(m_slot - CGameSpriteEquipment::SLOT_WEAPON),
                    CButtonData());
                pSprite->SetQuickWeapon(static_cast<BYTE>(m_slot - CGameSpriteEquipment::SLOT_WEAPON),
                    static_cast<BYTE>(0));
            } else if (m_slot >= CGameSpriteEquipment::SLOT_MISC && m_slot <= CGameSpriteEquipment::SLOT_MISC + 2) {
                pSprite->SetQuickItem(static_cast<BYTE>(m_slot - CGameSpriteEquipment::SLOT_MISC),
                    CButtonData());
            }

            if ((m_slot - CGameSpriteEquipment::SLOT_WEAPON) / 2 == pSprite->m_nWeaponSet) {
                pSprite->sub_726F20();

                // 0x5045A6 skips the button bar too for any other slot.
                if (pGame->GetCharacterPortraitNum(pSprite->GetId()) == g_pBaldurChitin->m_pEngineWorld->GetSelectedCharacter()) {
                    pGame->GetButtonArray()->UpdateButtons();
                }
            }
        }

        pGame->GetObjectArray()->ReleaseDeny(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x5041A0
BOOL CMessageRemoveItem::UnmarshalMessage(BYTE* pData, DWORD dwSize)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15367
    UTIL_ASSERT(pData != NULL);

    DWORD cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    PLAYER_ID remotePlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
    cnt += sizeof(PLAYER_ID);

    LONG remoteObjectID = *reinterpret_cast<LONG*>(pData + cnt);
    cnt += sizeof(LONG);

    LONG localObjectID;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(remotePlayerID, remoteObjectID, localObjectID) != TRUE) {
        return FALSE;
    }

    m_targetId = localObjectID;

    m_slot = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(m_slot);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CMessage.cpp
    // __LINE__: 15393
    UTIL_ASSERT(cnt == dwSize);

    return TRUE;
}
