#ifndef CMESSAGE_H_
#define CMESSAGE_H_

#include "mfc.h"
#include "compat/exe_container.h"

#include <bitset>
#include <list>

#include "BalDataTypes.h"
#include "CAIAction.h"
#include "CAIResponse.h"
#include "CAITrigger.h"
#include "CChatBuffer.h"
#include "CColorEffects.h"
#include "CGameSpriteEquipment.h"
#include "CImmunities.h"
#include "CItem.h"
#include "CResRef.h"
#include "FileFormat.h"

class CGameArea;
class CGameContainer;
class CGameDoor;
class CGameEffect;
class CGameSprite;
class CSearchRequest;

// The exe lays out every message at pack(2): besides the classes pinned
// below, the allocations ahead of the message ctors give tail sizes that
// only pack(2) reproduces (CMessageAnimationChange 0xE at 0x4EF81C,
// CMessageDoorStatus 0x16 at 0x486C04, CMessageDisplayTextRefSend 0x22 at
// 0x489733, CMessageSpriteEquipment 0xE2 at 0x4B866A, CMessageEndGame 0xEA
// at 0x4F39B9). The whole header is wrapped; the per-class regions below
// predate that and are kept with their evidence.
#pragma pack(push, 2)

// The exe compiles CBaldurMessage at pack(2): every member offset from
// 0x82 up is even but not 4-aligned (voters 0x82, field_9A 0x9A,
// m_pRemovedPlayerID 0xBA, m_nDialogReplyUpdates 0xD6, strings 0xE6/0xEA)
// and sizeof == 0xF8 (last BOOLEAN at 0xF6 rounds to the pack bound).
// Natural alignment drifts the whole tail +2.
#pragma pack(push, 2)
class CBaldurMessage {
public:
    static const BYTE MSG_TYPE_PROGRESSBAR;
    static const BYTE MSG_SUBTYPE_PROGRESSBAR_STATUS;

    static const BYTE MSG_TYPE_CMESSAGE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_ADD_ACTION;
    static const BYTE MSG_SUBTYPE_CMESSAGE_ADD_EFFECT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_ADD_ITEM;
    static const BYTE MSG_SUBTYPE_CMESSAGE_ANIMATION_CHANGE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CHANGE_DIRECTION;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CLEAR_ACTIONS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CLEAR_DIALOG_ACTIONS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CLEAR_GROUP_SLOT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CLEAR_TRIGGERS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_COLOR_CHANGE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_COLOR_RESET;
    static const BYTE MSG_SUBTYPE_CMESSAGE_COLOR_UPDATE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CONTAINER_ADD_ITEM;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CONTAINER_ITEMS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CONTAINER_STATUS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CUT_SCENE_MODE_STATUS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXTREF;
    static const BYTE MSG_SUBTYPE_CMESSAGE_DOOR_OPEN;
    static const BYTE MSG_SUBTYPE_CMESSAGE_DOOR_STATUS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_DROP_PATH;
    static const BYTE MSG_SUBTYPE_CMESSAGE_ENTER_DIALOG;
    static const BYTE MSG_SUBTYPE_CMESSAGE_ENTER_DIALOG_MODE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_ENTER_STORE_MODE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_EXIT_DIALOG_MODE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_EXIT_STORE_MODE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_FIRE_PROJECTILE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SPELL_HIT_EFFECT_SECONDARY_PROJECTILE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_INSERT_ACTION;
    static const BYTE MSG_SUBTYPE_CMESSAGE_INSERT_RESPONSE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_LEAVE_PARTY;
    static const BYTE MSG_SUBTYPE_CMESSAGE_LOAD_DIALOG;
    static const BYTE MSG_SUBTYPE_CMESSAGE_PARTY_GOLD;
    static const BYTE MSG_SUBTYPE_CMESSAGE_PLAY_SOUND;
    static const BYTE MSG_SUBTYPE_CMESSAGE_PLAY_SOUND_REF;
    static const BYTE MSG_SUBTYPE_CMESSAGE_REMOVE_ITEM;
    static const BYTE MSG_SUBTYPE_CMESSAGE_REMOVE_REPLIES;
    static const BYTE MSG_SUBTYPE_CMESSAGE_REPUTATION_CHANGE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_ACTIVE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_AISPEED;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_COMMAND_PAUSE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_DIALOG_WAIT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_DIRECTION;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_DRAW_POLY;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_FORCE_ACTION_PICK;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_HAPPINESS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_IN_CUT_SCENE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_LAST_ATTACKER;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_LAST_OBJECT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_NUM_TIMES_TALKED_TO;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_PATH;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_SEQUENCE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_TRIGGER;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SPRITE_DEATH;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SPRITE_EQUIPMENT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SPRITE_PETRIFY;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SPRITE_UPDATE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_START_FOLLOW;
    static const BYTE MSG_SUBTYPE_CMESSAGE_START_SCROLL;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STOP_ACTIONS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STOP_FOLLOW;
    static const BYTE MSG_SUBTYPE_CMESSAGE_TRIGGER_STATUS;
    static const BYTE MSG_SUBTYPE_CMESSAGE_UNLOCK;
    static const BYTE MSG_SUBTYPE_CMESSAGE_UPDATE_REACTION;
    static const BYTE MSG_SUBTYPE_CMESSAGE_VERBAL_CONSTANT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_VISIBILITY_MAP_MOVE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_VISUAL_EFFECT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_DIALOG_RESREF;
    static const BYTE MSG_SUBTYPE_CMESSAGE_ESCAPE_AREA;
    static const BYTE MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXTREF_SEND;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_CURRENT_ACTION_ID;
    static const BYTE MSG_SUBTYPE_CMESSAGE_MOVE_GLOBAL;
    static const BYTE MSG_SUBTYPE_CMESSAGE_FADE_COLOR;
    static const BYTE MSG_SUBTYPE_CMESSAGE_START_TEXT_SCREEN;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SPAWNPT_ACTIVATE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SPAWNPT_SPAWN;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STATIC_START;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STORE_ADD_ITEM;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STORE_REMOVE_ITEM;
    static const BYTE MSG_SUBTYPE_CMESSAGE_FAMILIAR_ADD;
    static const BYTE MSG_SUBTYPE_CMESSAGE_FAMILIAR_REMOVE_RESREF;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STOP_ESCAPE_AREA;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_TIME_STOP;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STORE_RELEASE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_51;
    static const BYTE MSG_SUBTYPE_CMESSAGE_88;
    static const BYTE MSG_SUBTYPE_CMESSAGE_89;
    static const BYTE MSG_SUBTYPE_CMESSAGE_83;
    static const BYTE MSG_SUBTYPE_CMESSAGE_84;
    static const BYTE MSG_SUBTYPE_CMESSAGE_90;
    static const BYTE MSG_SUBTYPE_CMESSAGE_FLOAT_TEXT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_92;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_PROTAGONIST;
    static const BYTE MSG_SUBTYPE_CMESSAGE_START_COMBAT_MUSIC;
    static const BYTE MSG_SUBTYPE_CMESSAGE_95;
    static const BYTE MSG_SUBTYPE_CMESSAGE_96;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CHAPTER_DONE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SCREENSHAKE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STORE_DEMAND;
    static const BYTE MSG_SUBTYPE_CMESSAGE_WEAPON_IMMUNITIES_UPDATE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SPELL_LEVEL_IMMUNITIES_UPDATE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_101;
    static const BYTE MSG_SUBTYPE_CMESSAGE_103;
    static const BYTE MSG_SUBTYPE_CMESSAGE_GROUP;
    static const BYTE MSG_SUBTYPE_CMESSAGE_TOGGLE_INTERFACE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_107;
    static const BYTE MSG_SUBTYPE_CMESSAGE_112;
    static const BYTE MSG_SUBTYPE_CMESSAGE_STORE_MARKUP;
    static const BYTE MSG_SUBTYPE_CMESSAGE_PICKED_DIALOG_RESPONSE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_AREA_TYPE;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_AREA_REST_ENCOUNTER;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SAVE_GAME;
    static const BYTE MSG_SUBTYPE_CMESSAGE_SET_AREA_EXPLORED;
    static const BYTE MSG_SUBTYPE_CMESSAGE_CHANGE_STAT;
    static const BYTE MSG_SUBTYPE_CMESSAGE_117;
    static const BYTE MSG_SUBTYPE_CMESSAGE_120;
    static const BYTE MSG_SUBTYPE_CMESSAGE_PROJECTILE_TRAILING_VFX;
    static const BYTE MSG_SUBTYPE_CMESSAGE_END_GAME;

    static const BYTE MSG_TYPE_DIALOG;
    static const BYTE MSG_SUBTYPE_DIALOG_PERMIT_REQUEST;
    static const BYTE MSG_SUBTYPE_DIALOG_PERMIT_REPLY;
    static const BYTE MSG_SUBTYPE_DIALOG_CANCEL_REQUEST;
    static const BYTE MSG_SUBTYPE_DIALOG_KILL_OR_USE;
    static const BYTE DIALOG_REQUESTPENDING;
    static const BYTE DIALOG_NOT_PERMITTED;

    static const BYTE MSG_TYPE_SWAPITEM;
    static const BYTE MSG_SUBTYPE_SWAPITEM_REQUEST;
    static const BYTE MSG_SUBTYPE_SWAPITEM_REPLY;

    static const BYTE MSG_TYPE_CHAPTER;
    static const BYTE MSG_SUBTYPE_CHAPTER_ANNOUNCE_STATUS;

    static const BYTE MSG_TYPE_JOURNAL;
    static const BYTE MSG_SUBTYPE_JOURNAL_ADD_ENTRY;
    static const BYTE MSG_SUBTYPE_JOURNAL_ANNOUNCE;
    static const BYTE MSG_SUBTYPE_JOURNAL_ADD_USER_ENTRY;
    static const BYTE MSG_SUBTYPE_JOURNAL_ANNOUNCE_USER_ENTRY;
    static const BYTE MSG_SUBTYPE_JOURNAL_CHANGE_ENTRY;
    static const BYTE MSG_SUBTYPE_JOURNAL_ANNOUNCE_CHANGE;

    static const BYTE MSG_TYPE_BIOGRAPHY;
    static const BYTE MSG_SUBTYPE_BIOGRAPHY_CHANGE;
    static const BYTE MSG_SUBTYPE_BIOGRAPHY_CHANGE_ANNOUNCE;

    static const BYTE MSG_TYPE_AREAMAPNOTE;
    static const BYTE MSG_SUBTYPE_AREAMAPNOTE_SEND;
    static const BYTE MSG_SUBTYPE_AREAMAPNOTE_ANNOUNCE;

    static const BYTE MSG_TYPE_DELETEAREA;
    static const BYTE MSG_SUBTYPE_DELETEAREA_POLL;
    static const BYTE MSG_SUBTYPE_DELETEAREA_VOTE;
    static const BYTE MSG_SUBTYPE_DELETEAREA_RESULT;

    static const BYTE MSG_TYPE_KICK_PLAYER;
    static const BYTE MSG_SUBTYPE_KICK_PLAYER_REQUEST;
    static const BYTE MSG_SUBTYPE_KICK_PLAYER_SERVER_SUPPORT;
    static const BYTE MSG_SUBTYPE_KICK_PLAYER_HOOFED_OUT;

    static const BYTE DELETEAREA_EMPTY_VOTE;
    static const BYTE DELETEAREA_PENDING_VOTE;
    static const BYTE DELETEAREA_YES_VOTE;
    static const BYTE DELETEAREA_NO_VOTE;

    static const BYTE MSG_TYPE_MPSETTINGS;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_FULLDEMAND;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_FULLSET;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_PERMISSION;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_PLAYER_READY;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_CHAR_READY;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_CHAR_CONTROL;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_IMPORTING;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_LISTEN_JOIN;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_SLOT_STATUS;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_LOCK_STATUS;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_LOCK_ALLOW_INPUT;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_LOCK_REQUEST;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_GORE_LEVEL;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_RESTRICT_STORE;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_NIGHTMAREMODE;
    static const BYTE MSG_SUBTYPE_MPSETTINGS_DEMAND_NIGHTMAREMODE;

    static const BYTE MSG_TYPE_MAPWORLD;
    static const BYTE MSG_SUBTYPE_MAPWORLD_START_REQUEST;
    static const BYTE MSG_SUBTYPE_MAPWORLD_CANCEL_REQUEST;
    static const BYTE MSG_SUBTYPE_MAPWORLD_ANNOUNCE_STATUS;
    static const BYTE MSG_SUBTYPE_MAPWORLD_REVEAL_AREA;
    static const BYTE MSG_SUBTYPE_MAPWORLD_TRAVEL_ANNOUNCE;
    static const BYTE MSG_SUBTYPE_MAPWORLD_TRAVEL_REQUEST;

    static const BYTE MSG_TYPE_MOVIE;
    static const BYTE MSG_SUBTYPE_MOVIE_REQUEST;
    static const BYTE MSG_SUBTYPE_MOVIE_ANNOUNCE;
    static const BYTE MSG_TYPE_REST;
    static const BYTE MSG_SUBTYPE_REST_REQUEST;
    static const BYTE MSG_SUBTYPE_REST_ANNOUNCE;
    static const BYTE MSG_SUBTYPE_CHAPTER_REQUEST;
    static const BYTE MSG_SUBTYPE_REFORMPARTY_REQUEST;

    static const BYTE MSG_TYPE_OBJECT;
    static const BYTE MSG_SUBTYPE_OBJECT_ADD;
    static const BYTE MSG_SUBTYPE_OBJECT_CONTROL;
    static const BYTE MSG_SUBTYPE_OBJECT_CONTROL_REQUEST;
    static const BYTE MSG_SUBTYPE_OBJECT_CONTROL_SUGGEST;
    static const BYTE MSG_SUBTYPE_OBJECT_DELETE;
    static const BYTE MSG_SUBTYPE_OBJECT_CONTROL_STATUS;

    static const BYTE MSG_TYPE_PLAYERCHAR;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_UPDATE_DEMAND;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_UPDATE_REPLY;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_DEMAND_SLOT;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_DEMAND_REPLY;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_70;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_102;

    static const BYTE MSG_TYPE_PLAYERCHAR_112;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_PARTYORDER_REQUEST;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_PARTYORDER_STATUS;
    static const BYTE MSG_SUBTYPE_PLAYERCHAR_PARTYORDER_REPLY;

    static const BYTE MSG_TYPE_PAUSING;
    static const BYTE MSG_SUBTYPE_PAUSING_PERMIT_REQUEST;
    static const BYTE MSG_SUBTYPE_PAUSING_ANNOUNCE;

    static const BYTE MSG_TYPE_REFORMPARTY;
    static const BYTE MSG_SUBTYPE_REFORMPARTY_ANNOUNCE_STATUS;

    static const BYTE MSG_TYPE_RESOURCE;
    static const BYTE MSG_SUBTYPE_RESOURCE_DEMAND;
    static const BYTE MSG_SUBTYPE_RESOURCE_DEMAND_REPLY;
    static const BYTE MSG_SUBTYPE_RESOURCE_SUGGEST;

    static const BYTE MSG_TYPE_SIGNAL;
    static const BYTE MSG_SUBTYPE_SIGNAL;
    static const BYTE MSG_SUBTYPE_SIGNAL_REQUEST;
    static const BYTE SIGNAL_ALL_CLIENTS;
    static const BYTE SIGNAL_SERVER;
    static const BYTE SIGNAL_END_MAJOR_EVENT;
    static const BYTE SIGNAL_END_GAME;
    static const BYTE SIGNAL_MPSYNCH;
    static const DWORD SIGNAL_SECONDSTOMPTIMEOUT;

    static const BYTE MSG_TYPE_MPSYNCH;
    static const BYTE MSG_SUBTYPE_MPSYNCH_REQUEST;
    static const BYTE MSG_SUBTYPE_MPSYNCH_REPLY;

    static const BYTE MSG_TYPE_TIME;
    static const BYTE MSG_SUBTYPE_TIME_SYNCH_BROADCAST;
    static const BYTE MSG_SUBTYPE_TIME_CHANGE_TO_SERVER;

    static const BYTE MSG_TYPE_VERSION;
    static const BYTE MSG_SUBTYPE_VERSION_SERVER;
    static const BYTE VERSION_NUM_FIELDS;

    static const BYTE MSG_TYPE_WEATHER;
    static const BYTE MSG_SUBTYPE_WEATHER_BROADCAST;

    static const BYTE MSG_TYPE_LEAVEAREALUA;
    static const BYTE MSG_SUBTYPE_LEAVEAREALUA_PERMIT_REQUEST;
    static const BYTE MSG_SUBTYPE_LEAVEAREALUA_PERMIT_REPLY;

    static const BYTE MSG_TYPE_LEAVEAREANAME;
    static const BYTE MSG_SUBTYPE_LEAVEAREANAME_PERMIT_REQUEST;
    static const BYTE MSG_SUBTYPE_LEAVEAREANAME_PERMIT_REPLY;

    CBaldurMessage();
    ~CBaldurMessage();
    BOOLEAN DemandResourceFromServer(const CString& sResName, UINT nType, BOOLEAN bSendMessage, BOOLEAN bWaitForMessage, BOOLEAN bSaveToTemp);
    BOOLEAN sub_42A3F0(BYTE* pData, DWORD dwSize, BOOLEAN bSaveToTemp);
    BOOLEAN OnUpdateCharacterSlotReply(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnResourceDemanded(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN ResourceSuggestLoad(const CString& sResName, UINT nType, DWORD dwFlags);
    BOOLEAN OnResourceSuggest(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnResourceRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOL OnSettingsFullDemanded(INT nMsgFrom);
    BOOL SendFullSettingsToClients(const CString& sPlayerName);
    BOOL OnSettingsFullSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL SendPermissionToServer(const CString& sPlayerName, INT nPermission, BOOLEAN bValue);
    BOOL OnSettingsPermissionSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN SendPlayerReadyToServer(PLAYER_ID idPlayer, BOOLEAN bValue);
    BOOLEAN OnSettingsPlayerReadySet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL SendCharacterControlToServer(CString& sPlayerName, INT nCharacterSlot, BOOLEAN bFlush, BOOLEAN bCharacterUpdate);
    BOOL OnSettingsCharacterControlSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL SendCharacterReadyToServer(INT nCharacterSlot, BOOLEAN bCharacterReady);
    BOOL OnSettingsCharacterReadySet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL SendGoreRequirementToServer(DWORD nGore, DWORD nGoreOption);
    BOOL OnSettingsGoreRequirement(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL SendImportingOptionToServer(BYTE nImportingBitField);
    BOOL OnSettingsImportingOptionSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL SendRestrictStoreOptionToServer(BOOLEAN bRestrictStore);
    BOOL OnSettingsRestrictStoreOptionSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL SendJoinRequestOptionToServer(BOOLEAN bListenToJoin);
    BOOL OnSettingsJoinRequestOptionSet(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN SendCharacterSlotStatusToServer(SHORT nCharacterSlot, BYTE nStatus);
    BOOLEAN OnSettingsCharacterSlotStatus(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN SendArbitrationLockRequestToServer(BOOLEAN bLockValue);
    BOOLEAN OnSettingsArbitrationLockRequest(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN SendArbitrationLockStatus(BOOLEAN bStatus, unsigned char a2);
    BOOLEAN OnSettingsArbitrationLockStatus(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN SendArbitrationLockAllowInput(BOOLEAN bAllowInput);
    BOOLEAN OnSettingsArbitrationLockAllowInput(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN KickPlayerRequest(const CString& sPlayerName);
    BOOL OnKickPlayerRequest(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    void KickPlayerServerSupport(const CString& sPlayerName);
    BOOLEAN OnKickPlayerServerSupport(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL OnKickPlayerHoofedOut(INT nMsgFrom);
    BOOL AddDroppedPlayer(PLAYER_ID playerID);
    BOOL PurgeDroppedPlayers();
    void UpdateDemandCharacters(BOOLEAN bUpdateAllCharacters, INT nUpdatedCharacterSlot, BOOLEAN bProgressBarInPlace);
    void BroadcastUpdateCharacterSlot(BOOLEAN bUpdateAllCharacters, INT nUpdatedCharacterSlot, BOOLEAN bProgressBarInPlace);
    BOOLEAN DemandCharacterSlotUpdate(SHORT nCharacterSlot, SHORT nPlayerSlot);
    BOOLEAN OnUpdateDemandCharacterSlot(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN sub_42E1B0(CString& sSendTo, SHORT nCharacterSlot, BOOLEAN bSendCharInfo);
    BOOLEAN DemandCharacterSlot(SHORT nCharacterSlot, BOOLEAN bDemandFromHost, SHORT nPlayerSlot);
    BOOLEAN OnDemandCharacterSlot(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN BroadcastDemandCharacterSlotReply(BOOLEAN bUpdateAllCharacters, INT nUpdatedCharacterSlot, BOOLEAN bProgressBarInPlace);
    BOOLEAN DemandCharacterSlotReply(CString& sSendTo, SHORT nCharacterSlot, BOOLEAN bSendCharInfo);
    BOOLEAN OnDemandCharacterSlotReply(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOL ObjectAdd(LONG localObjectID, BYTE nObjectType, BYTE* pObjectData, DWORD dwObjectDataSize);
    BOOLEAN OnObjectAdd(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOL ObjectControlSuggestion(PLAYER_ID playerToSuggestID, LONG localObjectID);
    BOOL ObjectControlRequest(LONG localObjectID);
    BOOL ObjectControl();
    BOOLEAN OnObjectControlSuggest(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnObjectControlRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnObjectControl(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOL SendObjectDelete(LONG nObject);
    BOOLEAN OnObjectControlStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOL SendObjectControlStatus(LONG nObject);
    BOOLEAN OnObjectDelete(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnSwapItemRequest(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN SwapItemReply(INT nMsgFrom, BOOLEAN bResult, CItem* pItem, STRREF errorCode);
    BOOLEAN CharacterPartyOrderRequest();
    BOOLEAN OnCharacterPartyOrderRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN SendCharacterPartyOrderStatus();
    BOOLEAN OnCharacterPartyOrderStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnCharacterPartyOrderReply(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN SendChatMessage(CString& sChatMessage);
    BOOLEAN OnChatMessage(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    void SetSignalDefaultSecondsToTimeout();
    BOOLEAN RequestClientSignal(BYTE signalToSend);
    BOOLEAN OnRequestClientSignal(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN RemoveSignalsFromQueue(BYTE signalType, BYTE signalData);
    BOOLEAN SendSignal(BYTE signalType, BYTE signalToSend);
    BOOLEAN OnSignal(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN NonBlockingWaitForSignal(BYTE signalType, BYTE signalToWaitFor);
    BYTE KickOutWaitingForSignal(BYTE signalType, BYTE signalToWaitFor);
    BOOLEAN WaitForSignal(BYTE signalType, BYTE signalToWaitFor);
    BOOLEAN SendProgressBarStatus(LONG nActionProgress, LONG nActionTarget, BOOLEAN bWaiting, LONG nWaitingReason, BOOLEAN bTimeoutVisible, DWORD nSecondsToTimeout);
    BOOLEAN OnProgressBarStatus(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN SendDialogRequestToServer(BOOLEAN bTestPermission);
    BOOLEAN OnDialogRequestToServer(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN OnDialogReplyFromServer(BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN DialogRequestKillOrUse();
    BOOLEAN OnDialogRequestKillOrUse(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN CancelDialogRequestToServer();
    BOOLEAN OnCancelDialogRequestToServer(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN SendPauseRequestToServer(BOOLEAN bVisualPause, BOOLEAN bPauseToBeSetTo);
    BOOLEAN OnPauseRequestToServer(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN PauseAnnounceStatus(BOOLEAN bHardPauseStatus, BOOLEAN bPauseStatus, PLAYER_ID idPauser);
    BOOLEAN OnPauseAnnounceStatus(INT nMsgFrom, BYTE* pMessage, DWORD dwSize);
    BOOLEAN ChapterAnnounceStatus(BYTE nChapter, CResRef cResRef);
    BOOLEAN SendMapWorldCancelRequestToServer();
    BOOLEAN SendMapWorldAnnounceStatus(BOOLEAN bActive, PLAYER_ID idController, LONG nLeavingEdge);
    BOOLEAN SendMapWorldRevealArea(CString sAreaResRef);
    BOOLEAN SendMapWorldStartRequest(SHORT nDirection);
    BOOLEAN OnMapWorldStartRequest(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN SendMovieRequestToServer(CResRef cResMovie);
    BOOLEAN MovieAnnounceStatus(CResRef cResMovie);
    BOOLEAN SendReformPartyAnnounceStatus();
    BOOLEAN WeatherBroadcast(WORD wWeatherFlags);
    void TimeSynchBroadcast(ULONG nGameTime, BOOLEAN bCompressTime);
    void TimeChangeToServer(ULONG deltaTime);
    BYTE RequestLeaveAreaLua(LONG nCharacterId, LONG nX, LONG nY, SHORT nDirection, CString sAreaName, CString sParchment);
    BOOLEAN OnLeaveAreaLuaRequestToServer(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN OnLeaveAreaLuaCancel(BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN OnLeaveAreaLuaAnnounce(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN OnLeaveAreaLuaPanicToServer(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BYTE sub_438710(LONG nCharacterId, LONG nTriggerId, CString sAreaName);
    BOOLEAN OnLeaveAreaNameRequestToServer(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN OnLeaveAreaNameCancel(BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN OnLeaveAreaNameAnnounce(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    void CleanLeaveAreaLuaRequest();
    BOOLEAN SendLeaveAreaLuaPanic(CPoint ptLocation, SHORT nDirection, CString sAreaName, CString sParchment);
    void CleanLeaveAreaNameRequest();
    BOOLEAN SendJournalEntryToServer(STRREF strText, INT nChapter, LONG nTime);
    BOOLEAN OnSendJournalEntry(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN AnnounceJournalEntry(STRREF strText, INT nChapter, LONG nTime);
    BOOLEAN OnAnnounceJournalEntry(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN SendJournalUserEntry(CString szText, BYTE nCharacter, INT nChapter, LONG nTime, DWORD nIndex);
    BOOLEAN OnSendJournalUserEntry(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN AnnounceJournalUserEntry(CString szText, BYTE nCharacter, INT nChapter, LONG nTime, DWORD nIndex);
    BOOLEAN OnAnnounceJournalUserEntry(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN SendJournalEntryChangeToServer(CString szText, BYTE nCharacter, INT nChapter, DWORD nIndex);
    BOOLEAN OnSendEntryJournalChange(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN AnnounceJournalEntryChange(CString szText, BYTE nCharacter, INT nChapter, DWORD nIndex);
    BOOLEAN OnAnnounceJournalEntryChange(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN SendAreaMapNoteToServer(CString sArea, WORD nStartX, WORD nStartY, CString sNote, DWORD dwFlags, STRREF strRef);
    BOOLEAN AnnounceAreaMapNote(CString sArea, WORD nStartX, WORD nStartY, CString sNote, DWORD dwFlags, STRREF strRef);
    BOOLEAN OnSendAreaMapNote(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN OnAnnounceAreaMapNote(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN SendBiographyToServer(BYTE nFixedPartyId, CString szBio);
    BOOLEAN OnSendBiography(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN AnnounceBiography(BYTE nFixedPartyId, CString szBio);
    BOOLEAN OnAnnounceBiography(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    void SetDeleteAreaString(CString sAreaString);
    CString GetDeleteAreaString();
    BOOLEAN SendDeleteAreaVote(CString sArea, BOOLEAN bVote);
    BOOLEAN OnDeleteAreaPoll(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN OnDeleteAreaResult(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN DeleteArea(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN StartDeleteAreaPoll(CString sAreaString, BOOLEAN bResend);
    BOOLEAN ResolveDeleteAreaPoll(CString sAreaString, BOOLEAN bResult);
    BOOLEAN CanResolveDeleteAreaPoll();
    BOOLEAN CancelDeleteAreaPoll();
    BOOLEAN DeleteAreaBallotResult();
    BOOLEAN MultiplayerSynchRequest();
    BOOLEAN OnMultiplayerSynchRequest(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN MultiplayerSynchReply();
    BOOLEAN OnMultiplayerSynchReply(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN VersionServer(CString sPlayerName);
    BOOLEAN OnVersionServer(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    void SetVersionControlShutdownServerString(CString sValue);
    void SetVersionControlShutdownClientString(CString sValue);
    BYTE* PollSpecificMessageType(BYTE nMsgType, BYTE nMsgSubType, INT& nMsgFrom, DWORD& dwSize);
    void HandleBlockingMessages();
    BOOLEAN GetGameSpyQueryBasic(CString& sResponse);
    BOOLEAN GetGameSpyQueryInfo(CString& sResponse);
    BOOLEAN GetGameSpyQueryRules(CString& sResponse);
    BOOLEAN GetGameSpyQueryPlayers(CString& sResponse);
    void GameSpyRemoveBadCharacters(CString& sString);
    BOOL SendSettingsNightmareMode(const CString& sPlayerName);
    BOOLEAN OnSettingsNightmareMode(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN DemandSettingsNightmareMode(BOOLEAN wait);
    BOOL OnDemandSettingsNightmareMode(INT nMsgFrom);
    BOOLEAN OnDemandCharacterUpdate(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN SendCharacterUpdate(const CString& sPlayerName, LONG nObject);
    BOOLEAN OnCharacterUpdate(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnMovieEndCredits(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize);
    BOOLEAN OnChapterRequestToServer(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnChapterAnnounceStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnMapWorldCancelRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnMapWorldAnnounceStatus(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnMapWorldTravelAnnounce(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnMapWorldTravelRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnMapWorldRevealArea(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnRestRequestToServer(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnRestAnnounce(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnMovieRequestToServer(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnMovieAnnounce(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnReformPartyRequest(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnReformPartyAnnounce(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnWeatherBroadcast(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnTimeSynchBroadcast(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOLEAN OnTimeChangeToServer(INT nMsgFrom, BYTE* pData, DWORD dwSize);
    BOOL DisplayText(const CString& sName, const CString& sText, COLORREF rgbNameColor, COLORREF rgbTextColor, LONG lMarker, LONG caller, LONG target);
    BOOL DisplayTextRef(STRREF name, STRREF text, COLORREF rgbNameColor, COLORREF rgbTextColor, LONG lMarker, LONG caller, LONG target);
    CString GetVersionControlShutdownServerString();
    CString GetVersionControlShutdownClientString();
    BOOLEAN GetDialogRequestPending();
    BOOLEAN GetDialogReplyReturned();
    INT GetDialogReplyUpdates();
    void SetDialogReplyUpdates(INT bValue);

    /* 0000 */ BOOLEAN m_bInOnObjectAdd;
    /* 0001 */ BOOLEAN m_bInOnObjectDelete;
    /* 0002 */ BOOLEAN m_bInOnRestAnnounce;
    /* 0003 */ BOOLEAN m_bInOnJournalAnnounce;
    /* 0004 */ BOOLEAN m_bInOnAreaMapNoteAnnounce;
    /* 0005 */ BOOLEAN m_bInOnAnnounceBiography;
    /* 0006 */ BOOLEAN m_bInHandleBlockingMessages;
    /* 0007 */ BOOLEAN m_bPlayerShutdown;
    /* 0008 */ CChatBuffer m_cChatBuffer;
    /* 0028 */ BYTE m_nSignalQueueSize;
    /* 0029 */ BYTE m_nSignalQueueStart;
    /* 002A */ BYTE m_nSignalQueueEnd;
    /* 002B */ BYTE m_pnSignalFrom[24];
    /* 0043 */ BYTE m_pnSignalType[24];
    /* 005B */ BYTE m_pnSignalData[24];
    /* 0073 */ BOOLEAN m_bDeleteAreaPolling;
    /* 0074 */ CString m_sDeleteAreaString;
    /* 0078 */ DWORD m_dwDeleteAreaTimeout;
    /* 007C */ BYTE m_pnDeleteAreaVotes[6];
    /* 0082 */ PLAYER_ID m_pnDeleteAreaVoters[6];
    /* 009A */ CCriticalSection field_9A;
    /* 00BA */ PLAYER_ID m_pRemovedPlayerID[6];
    /* 00D2 */ BOOLEAN m_bRemovedPlayerID;
    /* 00D3 */ BOOLEAN m_bDialogRequestPending;
    /* 00D4 */ BOOLEAN m_bDialogReplyReturned;
    /* 00D5 */ BOOLEAN m_bDialogReplyValue;
    /* 00D6 */ INT m_nDialogReplyUpdates;
    /* 00DA */ BOOLEAN m_bLeaveAreaLuaRequestPending;
    /* 00DB */ BOOLEAN m_bLeaveAreaLuaReplyReturned;
    /* 00DC */ BYTE m_nLeaveAreaLuaReplyValue;
    /* 00DD */ BOOLEAN m_bLeaveAreaNameRequestPending;
    /* 00DE */ BOOLEAN m_bLeaveAreaNameReplyReturned;
    /* 00DF */ BYTE m_nLeaveAreaNameReplyValue;
    /* 00E0 */ BOOLEAN m_bMultiplayerSynchClientPending;
    /* 00E1 */ BOOLEAN m_bMultiplayerSynchClientFinished;
    /* 00E2 */ BOOLEAN m_bMultiplayerSynchServerPending;
    /* 00E3 */ BOOLEAN m_bMultiplayerSynchServerFinished;
    /* 00E4 */ BOOLEAN m_nMultiplayerSynchClientLocation;
    /* 00E5 */ BOOLEAN m_bVersionControlShutdown;
    /* 00E6 */ CString m_sVersionControlShutdownClientString;
    /* 00EA */ CString m_sVersionControlShutdownServerString;
    /* 00EE */ BYTE m_nVersionControlShutdownReason;
    /* 00F0 */ DWORD m_dwSignalSecondsToTimeout;
    /* 00F4 */ BOOLEAN m_bMultiplayerSessionShutdown;
    /* 00F5 */ BOOLEAN m_bInReputationChange;
    /* 00F6 */ BOOLEAN m_bInMessageSetDrawPoly;
};
#pragma pack(pop)

// exe layout pins (iwd2.exe 0x43B4E0 ResolveDeleteAreaPoll writes voters at
// this+0x82+4i; field_9A is a CCriticalSection 0x9A..0xB9).  Guarded to the
// 32-bit build -- the 64-bit Linux build has no exe-layout contract.
static_assert(sizeof(void*) != 4 ||
                  offsetof(CBaldurMessage, m_pnDeleteAreaVoters) == 0x82,
              "CBaldurMessage exe layout: voters at 0x82");
static_assert(sizeof(void*) != 4 ||
                  offsetof(CBaldurMessage, field_9A) == 0x9A,
              "CBaldurMessage exe layout: field_9A at 0x9A");
static_assert(sizeof(void*) != 4 ||
                  offsetof(CBaldurMessage, m_pRemovedPlayerID) == 0xBA,
              "CBaldurMessage exe layout: m_pRemovedPlayerID at 0xBA");
static_assert(sizeof(void*) != 4 || sizeof(CBaldurMessage) == 0xF8,
              "CBaldurMessage exe sizeof 0xF8 (pack(2), last byte at 0xF6)");

class CMessage {
public:
    static const SHORT SEND;
    static const SHORT BROADCAST;
    static const SHORT BROADCAST_OTHERS;
    static const SHORT BROADCAST_FORCED;
    static const SHORT BROADCAST_FORCED_OTHERS;

    CMessage(LONG caller, LONG target);
    /* 0000 */ virtual ~CMessage();
    /* 0004 */ virtual SHORT GetCommType();
    /* 0008 */ virtual BYTE GetMsgType();
    /* 000C */ virtual BYTE GetMsgSubType();
    /* 0010 */ virtual void MarshalMessage(BYTE** pData, DWORD* dwSize);
    /* 0014 */ virtual BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize);
    /* 0018 */ virtual void Run();

    LONG GetTarget() { return m_targetId; }
    LONG GetSource() { return m_sourceId; }

    /* 0004 */ LONG m_targetId;
    /* 0008 */ LONG m_sourceId;
};

class CMessageHandler {
public:
    CMessageHandler();
    ~CMessageHandler();
    void AsynchronousUpdate();
    void PostAsynchronousUpdate();
    BOOL ImportantMessage(BYTE* pData, DWORD dwSize);
    SHORT AddMessage(CMessage* message, BOOL bForcePassThrough);
    SHORT AddMessage(CMessage* message, BOOL bForcePassThrough, SHORT nCommType);
    SHORT Broadcast(CMessage* message, BOOLEAN bSendMessageToSelf, BOOLEAN bIgnoreObjectControl);
    SHORT Send(CMessage* message);

    /* 0000 */ CTypedPtrList<CPtrList, CMessage*> m_messageList;
    /* 001C */ BOOLEAN m_bLastArbitrationLockStatus;
};

// A queued action (vtable 0x847B24, 0xDC bytes): SEND, so the action is
// handed to the player who controls the target sprite. On the wire: the
// target's remote ids, the action id, then each of the action's three
// CAIObjectTypes (length-prefixed name, nine one-byte selectors, class mask,
// the instance's remote ids, the five special-case bytes), the three
// specific ids, the two strings and the destination point. The action's
// m_internalFlags and the CAIObjectType location fields are not sent;
// UnmarshalMessage copies each decoded object into the action through
// CAIObjectType::Set, so those unsent fields keep their pre-message values.
class CMessageAddAction : public CMessage {
public:
    CMessageAddAction(const CAIAction& action, LONG caller, LONG target);
    ~CMessageAddAction() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CAIAction m_action;
};

class CMessageAddEffect : public CMessage {
public:
    CMessageAddEffect(CGameEffect* effect, LONG caller, LONG target);
    ~CMessageAddEffect() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CGameEffect* m_effect;
};

class CMessageAnimationChange : public CMessage {
public:
    CMessageAnimationChange(WORD animationId, LONG caller, LONG target);
    ~CMessageAnimationChange() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ WORD m_animationId;
};

class CMessageChangeDirection : public CMessage {
public:
    CMessageChangeDirection(SHORT face, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_face;
};

class CMessageClearActions : public CMessage {
public:
    CMessageClearActions(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageClearDialogActions : public CMessage {
public:
    CMessageClearDialogActions(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageClearGroupSlot : public CMessage {
public:
    CMessageClearGroupSlot(SHORT slotNum, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_slotNum;
};

class CMessageClearTriggers : public CMessage {
public:
    CMessageClearTriggers(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageColorChange : public CMessage {
public:
    CMessageColorChange(BYTE* colors, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BYTE m_colors[7];
};

class CMessageColorReset : public CMessage {
public:
    CMessageColorReset(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageColorUpdate : public CMessage {
public:
    CMessageColorUpdate(CGameSprite* pSprite, LONG caller, LONG target);
    ~CMessageColorUpdate() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CColorRanges m_appliedColorRanges;
    /* 0028 */ CColorEffects m_appliedColorEffects;
};

// GiveItem's item for its target (vtable 0x848BE8): the target puts a copy
// in its first empty inventory slot, else on the ground.
// The exe's messages that end on 2-boundaries are packed to 2 like the
// rest of the family: CMessageAddItem spans 0xFA (0x0C + the exe CItem's
// 0xEE), CMessageContainerAddItem 0xFE (m_slotNum at +0xFA, the compress
// flag at +0xFC -- the src annotations above are the exe's own offsets),
// CMessageRemoveItem 0xE and CMessageSetTrigger 0x62 (0x0C + the exe
// CAITrigger's 0x56). Unpacked, CMessage's vptr alignment (4) rounded
// every one of them up two bytes -- ours measured 0xFC/0x100/0x10/0x68
// against the exe's 0xFA/0xFE/0xE/0x62, which is where the 0x481EB0 and
// 0x4CD650 emu cases' heap-tail DIFFs came from.
#pragma pack(push, 2)
class CMessageAddItem : public CMessage {
public:
    CMessageAddItem(const CItem& item, LONG caller, LONG target);
    ~CMessageAddItem() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CItem m_item;
};

static_assert(sizeof(void*) != 4 || sizeof(CMessageAddItem) == 0xFA,
    "CMessageAddItem must span 0xFA on 32-bit builds (0x0C + CItem's 0xEE)");

class CMessageContainerAddItem : public CMessage {
public:
    CMessageContainerAddItem(const CItem&, SHORT slotNum, BOOLEAN bCompressContainer, LONG caller, LONG target);
    ~CMessageContainerAddItem() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CItem m_item;
    /* 00FA */ SHORT m_slotNum;
    /* 00FC */ BOOLEAN m_bCompressContainer;
};

static_assert(sizeof(void*) != 4 || sizeof(CMessageContainerAddItem) == 0xFE,
    "CMessageContainerAddItem must span 0xFE on 32-bit builds (m_bCompressContainer ends at +0xFD)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageContainerAddItem, m_slotNum) == 0xFA,
    "m_slotNum sits at CMessageContainerAddItem+0xFA in the exe");
#pragma pack(pop)

// pack(2): the exe keeps the count a WORD at +0xC and the array pointer
// unaligned at +0xE; sizeof == 0x12 (CompressContainer's `push 0x12`).
#pragma pack(push, 2)
class CMessageContainerItems : public CMessage {
public:
    CMessageContainerItems(CGameContainer* pContainer, LONG caller, LONG target);
    ~CMessageContainerItems() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_nItems;
    /* 000E */ CItem** m_pItems;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
// CMessageContainerItems::CMessageContainerItems (0x4FB3C0) stores the count
// to WORD +0xC (0x4FB40A) and the new'd array pointer to +0xE (0x4FB425);
// CGameContainer::CompressContainer allocates it with `push 0x12` (0x480250).
static_assert(sizeof(void*) != 4 || offsetof(CMessageContainerItems, m_pItems) == 0xE,
    "m_pItems sits at CMessageContainerItems+0xE in the exe (store at 0x4FB425)");
static_assert(sizeof(void*) != 4 || sizeof(CMessageContainerItems) == 0x12,
    "CMessageContainerItems must span 0x12 on 32-bit builds (exe `push 0x12` at 0x480250)");
#pragma pack(pop)

class CMessageContainerStatus : public CMessage {
public:
    CMessageContainerStatus(DWORD flags, WORD trapActivated, WORD trapDetected, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ DWORD m_dwFlags;
    /* 0010 */ WORD m_trapDetected;
    /* 0012 */ WORD m_trapActivated;
};

class CMessageCutSceneModeStatus : public CMessage {
public:
    CMessageCutSceneModeStatus(BOOLEAN mode, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_cutSceneMode;
};

class CMessageContinueDialog : public CMessage {
public:
    CMessageContinueDialog(LONG entryIndex, LONG marker, COLORREF nameColor,
        const CString& name, LONG sourceSpriteId, const CString& nextDialog, LONG talkerIndex,
        LONG characterIndex, LONG nextEntryIndex, BYTE flag, LONG id);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;

    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;

    /* 000C */ CString m_name;
    /* 0010 */ LONG m_entryIndex;
    /* 0014 */ LONG m_marker;
    /* 0018 */ COLORREF m_nameColor;
    /* 001C */ LONG m_sourceSpriteId;
    /* 0020 */ CString m_nextDialog;
    /* 0024 */ LONG m_talkerIndex;
    /* 0028 */ LONG m_characterIndex;
    /* 002C */ LONG m_nextEntryIndex;
    /* 0030 */ BYTE m_flag;
};

class CMessageDisplayText : public CMessage {
public:
    CMessageDisplayText(const CString& name, const CString& text, COLORREF nameColor, COLORREF textColor, LONG marker, LONG caller, LONG target);
    ~CMessageDisplayText() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CString m_name;
    /* 0010 */ CString m_text;
    /* 0014 */ COLORREF m_nameColor;
    /* 0018 */ COLORREF m_textColor;
    /* 001C */ LONG m_marker;
    /* 0020 */ BOOLEAN m_moveToTop;
};

class CMessageDisplayTextRef : public CMessage {
public:
    CMessageDisplayTextRef(STRREF name, STRREF text, COLORREF nameColor, COLORREF textColor, LONG marker, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ STRREF m_name;
    /* 0010 */ STRREF m_text;
    /* 0014 */ COLORREF m_nameColor;
    /* 0018 */ COLORREF m_textColor;
    /* 001C */ LONG m_marker;
    /* 0020 */ BOOLEAN m_moveToTop;
};

class CMessageDoorOpen : public CMessage {
public:
    CMessageDoorOpen(BOOLEAN bOpen, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bOpen;
};

class CMessageDoorStatus : public CMessage {
public:
    CMessageDoorStatus(CGameDoor* pDoor, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ DWORD m_dwFlags;
    /* 0010 */ WORD m_trapDetected;
    /* 0012 */ WORD m_trapActivated;
    /* 0014 */ BOOLEAN m_bOpen;
};

class CMessageEnterDialog : public CMessage {
public:
    CMessageEnterDialog(DWORD entryNum, BOOLEAN a2, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ DWORD m_entryNum;
    /* 0010 */ BOOLEAN field_10;
};

class CMessageDropPath : public CMessage {
public:
    CMessageDropPath(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageEnterStoreMode : public CMessage {
public:
    CMessageEnterStoreMode(const CAIObjectType& cAIProprietor, const CAIObjectType& cAICustomer, const CResRef cResStore, LONG caller, LONG target);
    ~CMessageEnterStoreMode();
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CAIObjectType m_cAIProprietor;
    /* 0048 */ CAIObjectType m_cAICustomer;
    /* 0084 */ CResRef m_cResStore;
};

class CMessageExitDialogMode : public CMessage {
public:
    CMessageExitDialogMode(BOOLEAN bButtonPushed, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bButtonPushed;
};

class CMessageExitStoreMode : public CMessage {
public:
    CMessageExitStoreMode(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageInsertAction : public CMessage {
public:
    CMessageInsertAction(const CAIAction& action, LONG caller, LONG target);
    ~CMessageInsertAction() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CAIAction m_action;
};

class CMessageLeaveParty : public CMessage {
public:
    CMessageLeaveParty(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessagePartyGold : public CMessage {
public:
    CMessagePartyGold(BOOLEAN bFeedback, BOOLEAN bAdj, LONG gold, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ LONG m_gold;
    /* 0010 */ BOOLEAN m_bAdjustment;
    /* 0011 */ BOOLEAN m_bFeedback;
};

class CMessagePlaySound : public CMessage {
public:
    CMessagePlaySound(BYTE soundId, BOOL text, BOOL circle, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOL m_showText;
    /* 0010 */ BOOL m_showCircle;
    /* 0014 */ BYTE m_soundId;
};

class CMessagePlaySoundRef : public CMessage {
public:
    CMessagePlaySoundRef(CResRef cResSound, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_cResSound;
    /* 0014 */ BYTE m_nChannel;
    /* 0015 */ BOOLEAN m_bPositioned;
};

// The subtype-112 positional-sound broadcast (vtable 0x848B5C), built by
// CGameAIBase::PlaySound for the other players: the sound, the channel and
// the position. Its original C++ name is unrecovered, so the tree names it
// by subtype like CMessage95/CMessage120.
// pack(2) in the exe: the ctor 0x4F5BF0 stores m_x at +0x16 (0x4F5C55).
#pragma pack(push, 2)
class CMessage112 : public CMessage {
public:
    CMessage112(CResRef cResSound, LONG x, LONG y, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_cResSound;
    /* 0014 */ BYTE m_nChannel;
    /* 0016 */ LONG m_x;
    /* 001A */ LONG m_y;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CMessage112, m_x) == 0x16,
    "the ctor stores m_x at +0x16 (0x4F5C55)");
static_assert(sizeof(void*) != 4 || offsetof(CMessage112, m_y) == 0x1A,
    "the ctor stores m_y at +0x1A (0x4F5C5C)");
static_assert(sizeof(void*) != 4 || sizeof(CMessage112) == 0x1E,
    "operator new(0x1E) before the CMessage112 ctor call (0x4F0E01)");
#pragma pack(pop)

// "When struck by spell X of level Y at Z" -- broadcast forced to the other
// players by the on-hit spell installer. Its original C++ name is
// unrecovered, so the tree names it by subtype like CMessage95/CMessage112.
// The exe Run (0x516B70) walks the deny-shared target sprite and appends a
// COnHitSpell to CDerivedStats::m_onHitSpells; that state lives in
// CGameSprite/CDerivedStats, so Run stays unported with the rest of that
// lane (base CMessage::Run's assert fires if one is ever Run here).
class CMessage117 : public CMessage {
public:
    CMessage117(const CResRef& sourceRes, const CResRef& spellRes, DWORD level, const CPoint& targetPoint, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;

    /* 000C */ CResRef m_sourceRes;
    /* 0014 */ CResRef m_spellRes;
    /* 001C */ DWORD m_level;
    /* 0020 */ CPoint m_target;
};

class CMessageRemoveReplies : public CMessage {
public:
    CMessageRemoveReplies(LONG entryIndex, LONG marker, COLORREF nameColor, const CString& name, LONG caller, LONG target);
    ~CMessageRemoveReplies() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CString m_name;
    /* 0010 */ LONG m_entryIndex;
    /* 0014 */ LONG m_marker;
    /* 0018 */ COLORREF m_nameColor;
};

class CMessageReputationChange : public CMessage {
public:
    CMessageReputationChange(SHORT deltaRep, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_deltaRep;
};

class CMessageScreenShake : public CMessage {
public:
    CMessageScreenShake(WORD duration, CHAR magnitudeX, CHAR magnitudeY, BOOLEAN bOverride, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ WORD m_duration;
    /* 000E */ CHAR m_magnitudeX;
    /* 000F */ CHAR m_magnitudeY;
    /* 0010 */ BOOLEAN m_bOverride;
};

class CMessageSetActive : public CMessage {
public:
    CMessageSetActive(BOOL active, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOL m_active;
};

class CMessageSetAISpeed : public CMessage {
public:
    CMessageSetAISpeed(BYTE speed, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BYTE m_nAISpeed;
};

class CMessageSetCommandPause : public CMessage {
public:
    CMessageSetCommandPause(SHORT pause, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_commandPause;
};

class CMessageSetDialogWait : public CMessage {
public:
    CMessageSetDialogWait(LONG wait, LONG waitTarget, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ LONG m_wait;
    /* 0010 */ LONG m_waitTarget;
};

class CMessageSetDirection : public CMessage {
public:
    CMessageSetDirection(CPoint face, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CPoint m_face;
};

// The exe allocates CMessageSetDrawPoly at new(0xE) (0x4cd914 push 0xe):
// the 0x0C CMessage base plus the SHORT m_time at +0x0C, ending on the
// pack(2) family's 2-boundary. Unpacked here the align-4 vptr rounded the
// object to 0x10, which the 0x4CD650 AddEffect case saw in the operator
// new argument and the block-zeroing shape.
#pragma pack(push, 2)
class CMessageSetDrawPoly : public CMessage {
public:
    CMessageSetDrawPoly(SHORT time, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_time;
};

static_assert(sizeof(void*) != 4 || sizeof(CMessageSetDrawPoly) == 0xE,
    "CMessageSetDrawPoly must span 0xE on 32-bit builds (the exe's new(0xE) at 0x4cd914)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSetDrawPoly, m_time) == 0xC,
    "m_time sits at CMessageSetDrawPoly+0x0C in the exe (the ctor's word store at 0x47d7cb)");
#pragma pack(pop)

class CMessageSetForceActionPick : public CMessage {
public:
    CMessageSetForceActionPick(BOOLEAN forceActionPick, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_forceActionPick;
};

class CMessageSetHappiness : public CMessage {
public:
    CMessageSetHappiness(SHORT happiness, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_happiness;
};

class CMessageSetInCutScene : public CMessage {
public:
    CMessageSetInCutScene(BOOL status, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOL m_status;
};

class CMessageSetLastAttacker : public CMessage {
public:
    CMessageSetLastAttacker(const CAIObjectType& lAttacker, LONG caller, LONG target);
    ~CMessageSetLastAttacker() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CAIObjectType m_lAttacker;
};

class CMessageSetLastObject : public CMessage {
public:
    CMessageSetLastObject(const CAIObjectType& lAttacker, WORD type, LONG caller, LONG target);
    ~CMessageSetLastObject() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CAIObjectType m_lAttacker;
    /* 0048 */ WORD m_type;
};

class CMessageSetNumTimesTalkedTo : public CMessage {
public:
    CMessageSetNumTimesTalkedTo(LONG times, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ LONG m_nNumTimesTalkedTo;
};

// pack(2): the exe keeps the pointer unaligned at +0xE, m_currPath at +0x12
// and m_position at +0x1C; sizeof == 0x24 (AIUpdateWalk's `push 0x24`).
#pragma pack(push, 2)
class CMessageSetPath : public CMessage {
public:
    CMessageSetPath(LONG position, LONG* pPath, SHORT nPath, SHORT currPath, CPoint currDest, LONG caller, LONG target);
    ~CMessageSetPath() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_nPath;
    /* 000E */ LONG* m_pPath;
    /* 0012 */ SHORT m_currPath;
    /* 0014 */ CPoint m_currDest;
    /* 001C */ LONG m_position;
    /* 0020 */ CString m_sAreaString;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
// CMessageSetPath::CMessageSetPath (0x507F70) stores WORD +0xC (0x5080F6),
// pointer +0xE (0x5080D8), WORD +0x12 (0x5080C4), CPoint +0x14/+0x18
// (0x50809A, 0x50809F), LONG +0x1C (0x5080B3), CString lea [ebp+0x20]
// (0x507FAF); CGameSprite::AIUpdateWalk allocates it with `push 0x24`
// (0x6F9267).
static_assert(sizeof(void*) != 4 || offsetof(CMessageSetPath, m_pPath) == 0xE,
    "m_pPath sits at CMessageSetPath+0xE in the exe (store at 0x5080D8)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSetPath, m_currPath) == 0x12,
    "m_currPath sits at CMessageSetPath+0x12 in the exe (store at 0x5080C4)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSetPath, m_currDest) == 0x14,
    "m_currDest sits at CMessageSetPath+0x14 in the exe (store at 0x50809A)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSetPath, m_position) == 0x1C,
    "m_position sits at CMessageSetPath+0x1C in the exe (store at 0x5080B3)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSetPath, m_sAreaString) == 0x20,
    "m_sAreaString sits at CMessageSetPath+0x20 in the exe (lea at 0x507FAF)");
static_assert(sizeof(void*) != 4 || sizeof(CMessageSetPath) == 0x24,
    "CMessageSetPath must span 0x24 on 32-bit builds (exe `push 0x24` at 0x6F9267)");
#pragma pack(pop)

class CMessageSetSequence : public CMessage {
public:
    CMessageSetSequence(BYTE sequence, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BYTE m_sequence;
};

// NOTE: The original's message that sets (or increments) a script variable
// on every machine (vtable 0x84882C, 0x1E bytes). Its comm type is
// BROADCAST_FORCED, so the local player runs it too. On the wire the name
// comes before the scope (MarshalMessage 0x50A4D0, UnmarshalMessage 0x50A6C0).
// pack(2) in the exe: Run 0x50A820 reads m_dwFlags at +0x1A (0x50A89A).
#pragma pack(push, 2)
class CMessageSetVariable : public CMessage {
public:
    // 0x45B890, out-of-line at its two exe callers 0x4F1A55/0x4F1B38
    // (inlined everywhere else).  Name first, scope second; the exe sites
    // pass bIncrement = FALSE.
    CMessageSetVariable(const CString& sName, const CString& sScope, LONG nValue,
        BYTE bIncrement, LONG caller, LONG target, DWORD dwFlags);

    SHORT GetCommType() override { return BROADCAST_FORCED; }
    BYTE GetMsgType() override { return CBaldurMessage::MSG_TYPE_CMESSAGE; }
    // NOTE: The BYTE at 0x84CF0C (53).
    BYTE GetMsgSubType() override { return 53; }
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CString m_sScope;
    /* 0010 */ CString m_sName;
    /* 0014 */ LONG m_nValue;
    /* 0018 */ BOOLEAN m_bIncrement;
    /* 001A */ DWORD m_dwFlags;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CMessageSetVariable, m_bIncrement) == 0x18,
    "the inlined ctor clears m_bIncrement at +0x18 (0x44DE28); Run tests it there (0x50A9C3)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSetVariable, m_dwFlags) == 0x1A,
    "the inlined ctor stores m_dwFlags at +0x1A (0x44DE2C); Run reads it there (0x50A89A)");
static_assert(sizeof(void*) != 4 || sizeof(CMessageSetVariable) == 0x1E,
    "operator new(0x1E) before the inlined CMessageSetVariable ctor (0x44DDCA)");
#pragma pack(pop)

// The subtype-51 message (vtable 0x84D2B8): a move order for the target
// sprite, either to a point (m_ptTarget) or as a search request
// (m_pSearchRequest). Receive-only in IWD2 -- the message dispatcher
// 0x4EE020 is its only construction site -- and named by its subtype like
// the tree's other unnamed message classes; BG2 calls the class
// CMessageSetTarget.
class CMessage51 : public CMessage {
public:
    CMessage51(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CPoint m_ptTarget;
    /* 0014 */ CSearchRequest* m_pSearchRequest;
    /* 0018 */ BYTE m_frontList;
};

// Packed to 2 like its item siblings: 0x0C + the exe CAITrigger's 0x56 =
// 0x62; unpacked the vptr alignment rounded it to 0x68, the 0x4CD650
// emu case's DETECTTRAPS heap-tail DIFF.
#pragma pack(push, 2)
class CMessageSetTrigger : public CMessage {
public:
    CMessageSetTrigger(const CAITrigger& trigger, LONG caller, LONG target);
    ~CMessageSetTrigger() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CAITrigger m_trigger;
};

static_assert(sizeof(void*) != 4 || sizeof(CMessageSetTrigger) == 0x62,
    "CMessageSetTrigger must span 0x62 on 32-bit builds (0x0C + CAITrigger's 0x56)");
#pragma pack(pop)

class CMessageSpriteDeath : public CMessage {
public:
    CMessageSpriteDeath(DWORD nDeathType, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ DWORD m_nDeathType;
};

class CMessageSpriteEquipment : public CMessage {
public:
    CMessageSpriteEquipment(CGameSprite* pSprite, LONG caller, LONG target);
    ~CMessageSpriteEquipment() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CGameSpriteEquipment m_equipment;
    /* 00E0 */ BYTE m_nWeaponSet;
};

class CMessageSpritePetrify : public CMessage {
public:
    CMessageSpritePetrify(BOOLEAN bPetrify, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bPetrify;
};

// pack(2): the exe keeps m_ptPosition at +0x22, m_nFacing at +0x2A and the
// skill arrays unaligned; sizeof == 0x10C (the 0x44E191 allocation).
#pragma pack(push, 2)
class CMessageSpriteUpdate : public CMessage {
public:
    CMessageSpriteUpdate(CGameSprite* pSprite, LONG caller, LONG target);
    ~CMessageSpriteUpdate() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    BOOL sub_50D660(CString sAreaString);
    void Run() override;

    /* 000C */ LONG* m_pPath;
    /* 0010 */ SHORT m_nPath;
    /* 0012 */ SHORT m_currPath;
    /* 0014 */ CPoint m_ptDest;
    /* 001C */ CString m_sAreaString;
    /* 0020 */ SHORT m_nSequence;
    /* 0022 */ CPoint m_ptPosition;
    /* 002A */ SHORT m_nFacing;
    /* 002C */ DWORD m_dwState;
    /* 0030 */ std::bitset<256> m_spellStates;
    /* 0050 */ std::bitset<32> m_visualEffects;
    /* 0054 */ BYTE m_nFadeSpeed;
    /* 0055 */ unsigned char field_55;
    /* 0056 */ int field_56;
    /* 005A */ BYTE m_nTranslucent;
    /* 005B */ unsigned char field_5B;
    /* 005C */ SHORT m_nHitPoints;
    /* 005E */ SHORT m_nMaxHitPoints;
    /* 0060 */ int field_60;
    /* 0064 */ short field_64;
    /* 0066 */ short field_66;
    /* 0068 */ short field_68;
    /* 006A */ short field_6A;
    /* 006C */ SHORT m_nACCrushingMod;
    /* 006E */ SHORT m_nACMissileMod;
    /* 0070 */ SHORT m_nACPiercingMod;
    /* 0072 */ SHORT m_nACSlashingMod;
    /* 0074 */ short field_74;
    /* 0076 */ void* field_76;
    /* 007A */ BYTE m_nEnemyAlly;
    /* 007B */ BYTE m_nEnemyAllyLive;
    /* 007C */ BYTE m_nEnemyAllyStart;
    /* 007D */ BOOLEAN m_bMoralFailure;
    /* 007E */ BYTE m_nMoveScale;
    /* 007F */ unsigned char field_7F;
    /* 0080 */ LONG m_nHPCONBonusTotalOld;
    /* 0084 */ BOOLEAN m_bLevelUp;
    /* 0085 */ unsigned char field_85;
    /* 0086 */ BYTE m_baseSkills[64];
    /* 00C6 */ BYTE m_skills[64];
    /* 0106 */ unsigned char field_106;
    /* 0107 */ unsigned char field_107;
    /* 0108 */ int field_108;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
// CMessageSpriteUpdate::CMessageSpriteUpdate (0x50C260) stores CPoint
// +0x22/+0x26 (0x50C3A2, 0x50C3A8), WORD +0x2A (0x50C3B2), DWORD +0x2C
// (0x50C3BC). The 256-bit spell-state set fills +0x30..+0x4F on its own:
// lea [ebp+0x30] (0x50C2A4) is cleared by the 8-dword bitset ctor 0x4486D0
// and later filled by lea [ebx+0xA0C]; mov ecx,8; rep movsd
// (0x50C34F..0x50C35A), and the 32-bit visual-effect set is the dword at
// +0x50 (0x50C34C) -- there is nothing between them. Allocated with
// `push 0x10C` (0x44E191).
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, m_ptPosition) == 0x22,
    "m_ptPosition sits at CMessageSpriteUpdate+0x22 in the exe (store at 0x50C3A2)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, m_nFacing) == 0x2A,
    "m_nFacing sits at CMessageSpriteUpdate+0x2A in the exe (store at 0x50C3B2)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, m_dwState) == 0x2C,
    "m_dwState sits at CMessageSpriteUpdate+0x2C in the exe (store at 0x50C3BC)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, m_spellStates) == 0x30,
    "m_spellStates sits at CMessageSpriteUpdate+0x30 in the exe (lea at 0x50C2A4)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, m_visualEffects) == 0x50,
    "m_visualEffects sits at CMessageSpriteUpdate+0x50 in the exe (store at 0x50C34C)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, field_56) == 0x56,
    "field_56 sits at CMessageSpriteUpdate+0x56 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, field_76) == 0x76,
    "field_76 sits at CMessageSpriteUpdate+0x76 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, m_nHPCONBonusTotalOld) == 0x80,
    "m_nHPCONBonusTotalOld sits at CMessageSpriteUpdate+0x80 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, m_baseSkills) == 0x86,
    "m_baseSkills sits at CMessageSpriteUpdate+0x86 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CMessageSpriteUpdate, field_108) == 0x108,
    "field_108 sits at CMessageSpriteUpdate+0x108 in the exe");
static_assert(sizeof(void*) != 4 || sizeof(CMessageSpriteUpdate) == 0x10C,
    "CMessageSpriteUpdate must span 0x10C on 32-bit builds (exe `push 0x10c` at 0x44E191)");
#pragma pack(pop)

class CMessageStartFollow : public CMessage {
public:
    CMessageStartFollow(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageStartScroll : public CMessage {
public:
    CMessageStartScroll(CGameArea* pArea, CPoint src, CPoint dest, BYTE speed, LONG caller, LONG target);
    ~CMessageStartScroll() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CString m_sAreaString;
    /* 0010 */ CPoint m_src;
    /* 0018 */ CPoint m_dest;
    /* 0020 */ BYTE m_speed;
};

class CMessageStopActions : public CMessage {
public:
    CMessageStopActions(LONG caller, LONG target, CGameSprite* pSprite);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageStopFollow : public CMessage {
public:
    CMessageStopFollow(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageTriggerStatus : public CMessage {
public:
    CMessageTriggerStatus(DWORD flags, WORD trapActivated, WORD trapDetected, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ DWORD m_dwFlags;
    /* 0010 */ WORD m_trapDetected;
    /* 0012 */ WORD m_trapActivated;
};

class CMessageUnlock : public CMessage {
public:
    CMessageUnlock(DWORD flags, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ DWORD m_dwFlags;
};

class CMessageUpdateReaction : public CMessage {
public:
    CMessageUpdateReaction(LONG nReaction, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ LONG m_nReaction;
};

class CMessageVerbalConstant : public CMessage {
public:
    CMessageVerbalConstant(LONG verbalConstant, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ LONG m_verbalConstant;
};

class CMessageVisibilityMapMove : public CMessage {
public:
    CMessageVisibilityMapMove(BOOLEAN moveOn, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_moveOntoList;
};

class CMessageVisualEffect : public CMessage {
public:
    CMessageVisualEffect(BYTE nEffectType, BYTE nEffectProperty, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BYTE m_nEffectType;
    /* 000D */ BYTE m_nEffectProperty;
};

class CMessageSetDialogResRef : public CMessage {
public:
    CMessageSetDialogResRef(CResRef dialog, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_cResRefDialog;
};

class CMessageEscapeArea : public CMessage {
public:
    CMessageEscapeArea(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

// NOTE: Same as `CMessageDisplayTextRef` but with different CommType (`SEND`
// instead of `BROADCAST_FORCED`).
class CMessageDisplayTextRefSend : public CMessage {
public:
    CMessageDisplayTextRefSend(STRREF name, STRREF text, COLORREF nameColor, COLORREF textColor, LONG marker, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ STRREF m_name;
    /* 0010 */ STRREF m_text;
    /* 0014 */ COLORREF m_nameColor;
    /* 0018 */ COLORREF m_textColor;
    /* 001C */ LONG m_marker;
    /* 0020 */ BOOLEAN m_moveToTop;
};

class CMessageSetCurrentActionId : public CMessage {
public:
    CMessageSetCurrentActionId(SHORT actionId, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_actionId;
};

class CMessageFadeColor : public CMessage {
public:
    CMessageFadeColor(BOOLEAN bFadeTo, BYTE redFade, BYTE greenFade, BYTE blueFade, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bFadeTo;
    /* 000D */ BYTE m_redFade;
    /* 000E */ BYTE m_greenFade;
    /* 000F */ BYTE m_blueFade;
};

class CMessageStartTextScreen : public CMessage {
public:
    CMessageStartTextScreen(const CResRef& ref, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_screen;
};

// Remote half of Icewind586B70::Unsummon: other machines replay the poof.
// The network face of the exe class with vtable 0x84C3A8 (0x10 bytes): the
// ctor 0x4F6B60 and the marshal pair 0x512830/0x512950. The dispatch face
// (GetCommType 0x453510, GetMsgType 0x40A0E0, GetMsgSubType 0x4AD380,
// Run 0x5129D0) is ported under CMessage89, the other face of the same exe
// class; the overrides stay undeclared here so the ctor can define the
// vtable without undefined entries.
class CMessageUnsummon : public CMessage {
public:
    CMessageUnsummon(LONG summonedId, LONG caller, LONG target);
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;

    /* 000C */ LONG m_summonedId;
};

// Remote half of the summon-registry unlink (Icewind586B70::Remove).
// The network face of the exe class with vtable 0x84C38C (0x10 bytes):
// the ctor 0x4F6BC0 and the marshal pair 0x512FE0/0x513100. The dispatch
// face (GetCommType 0x453510, GetMsgType 0x40A0E0, GetMsgSubType 0x4AD390,
// Run 0x513180) is ported under CMessage96, the other face of the same exe
// class; the overrides stay undeclared here so the ctor can define the
// vtable without undefined entries.
//
// NOTE: not the class issue #121's rows 115-117 point at. Those addresses
// (vtable 0x84D37C) are CMessage95's, the dominate link message above; this
// class's own pair is ported here and is live from CGameEffectDeath's
// dismissed-summon path.
class CMessageRemoveSummonLink : public CMessage {
public:
    CMessageRemoveSummonLink(LONG summonedId, LONG caller, LONG target);
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;

    /* 000C */ LONG m_summonedId;
};

// The link half of a summon (vtable 0x84D360, 0x14 bytes): SpawnFromResRef
// posts it right after the spawned creature joins the area so the summon
// registry (Icewind586B70) learns the new link. Caller, target and
// m_summonedId carry the spawned sprite, m_masterId the summoner. The three
// getters are the class's own slots (+0x04 0x453510 BROADCAST, +0x08
// 0x40A0E0 MSG_TYPE_CMESSAGE, +0x0C 0x4F6B50 subtype 88) and Run is +0x18
// (0x5125A0): AddMessage reads the comm type on every post, so a class that
// leaves them undeclared falls back to CMessage's asserting stubs and the
// first summon aborts. In a single player game Run resolves the two ids and
// drops the shares; the registry link SpawnFromResRef already made stands.
// The marshal halves (Marshal 0x512310, Unmarshal 0x5124D0) stay omitted --
// only the network send/receive blocks reach them (single player only,
// docs/adr/0002-single-player-only.md).
class CMessageAddSummonLink : public CMessage {
public:
    CMessageAddSummonLink(LONG summonedId, LONG caller, LONG target, LONG masterId);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void Run() override;

    /* 000C */ LONG m_summonedId;
    /* 0010 */ LONG m_masterId;
};

// The link message of IcewindCGameEffectDominate (opcode 263, 0x5645A0;
// vtable 0x84D37C, 0x14 bytes). The effect allocates it inline at 0x56485D
// with the dominated sprite's id in +0x04, +0x08 and +0x0C and the
// controlling sprite's id in +0x10, then calls AddMessage. On the receiving
// machine Run registers the pair with the dismissed-summon table
// (Icewind586B70::sub_586F20) and changes no object itself. The original
// C++ class name is unrecovered; the tree names it by its verified subtype
// 95 (getter 0x4F6BB0), like CMessage89/CMessage96/CMessage97.
//
// NOTE: issue #121's survey files this class's three virtuals under the name
// `CMessageRemoveSummonLink` (rows 115-117, vtable 0x84D37C): 0x512AC0
// Marshal, 0x512C80 Unmarshal and 0x512D50 Run are exactly the overrides
// below, already ported here. They are not a second, unported class: the
// real CMessageRemoveSummonLink is the vtable-0x84C38C class below, whose
// network face (0x512FE0/0x513100) is ported and whose dispatch face is
// CMessage96. So G11 needs no port and no drop note.
class CMessage95 : public CMessage {
public:
    // NOTE: Out-of-line ctor 0x4F6B80; the effect's copy at 0x56485D is the
    // same store sequence inlined. Arg order: both link ids, then caller and
    // target for CMessage.
    CMessage95(LONG link1Id, LONG link2Id, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ LONG m_link1Id;
    /* 0010 */ LONG m_link2Id;
};

// The SaveGame action's message (vtable 0x84888C): saves the game under a
// name made of the strref's text.
class CMessageSaveGame : public CMessage {
public:
    CMessageSaveGame(STRREF strRef, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ STRREF m_strRef;
};

// A summoned creature's death on a machine that does not own it (vtables
// 0x84C3A8 and 0x84C38C, 0x10 bytes; CGameEffectDeath sends both with the
// sprite as caller, target and m_spriteId): 89 asks the summon limit table to
// unsummon it, 96 to forget it. In a single player game nothing but the
// sprite's deny is taken. Marshal and Unmarshal (0x512830/0x512950,
// 0x512FE0/0x513100) are the network path and are omitted (single player
// only, docs/adr/0002-single-player-only.md).
// A message a client is sent for subtype 83: it carries the target's remote
// pair and a ref (vtable 0x84CFFC); Run only denies and releases the target.
class CMessage83 : public CMessage {
public:
    CMessage83(const CResRef& resRef, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_resRef;
};

// The subtype-84 twin of CMessage83 (vtable 0x84D30C); the original folds both
// Run bodies into 0x511950.
class CMessage84 : public CMessage {
public:
    CMessage84(const CResRef& resRef, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_resRef;
};

class CMessage89 : public CMessage {
public:
    CMessage89(LONG spriteId, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void Run() override;

    /* 000C */ LONG m_spriteId;
};

class CMessage96 : public CMessage {
public:
    CMessage96(LONG spriteId, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void Run() override;

    /* 000C */ LONG m_spriteId;
};

#pragma pack(push, 2)
// Native subtype 97: replace an AI script on a sprite.
class CMessage97 : public CMessage {
public:
    CMessage97(LONG caller, LONG target, INT nScript, const CResRef& resScript);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ INT m_nScript;
    /* 0010 */ CResRef m_resScript;
};
#pragma pack(pop)

// The chapter screen's Done button pressed on the machines that do not own
// it (vtable 0x84D3B4, 0xC bytes; subtype 98, getter 0x4F6CB0). The hosting
// machine constructs it in CScreenChapter::OnDoneButtonClick (0x5D4190) when
// it leaves the chapter screen mid-game, with the party slot 1 id in both
// m_sourceId and m_targetId. MarshalMessage writes the target sprite's remote
// ids; UnmarshalMessage maps them back to a local sprite id. Run presses the
// same button wherever the chapter screen is the active engine. The original
// C++ class name is unrecovered; the tree names it by its verified purpose,
// like CMessageFloatText/CMessageSetProtagonist.
class CMessageChapterDone : public CMessage {
public:
    CMessageChapterDone(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessage90 : public CMessage {
public:
    CMessage90(LONG caller, LONG target, int a3);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ int field_C;
};

class CMessageFloatText : public CMessage {
public:
    CMessageFloatText(LONG caller, LONG target, STRREF strRef, BOOLEAN bSpell);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ STRREF m_strRef;
    /* 0010 */ BOOLEAN m_bSpell;
};

class CMessage92 : public CMessage {
public:
    CMessage92(LONG caller, LONG target, int a3);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ int field_C;
};

class CMessageMoveGlobal : public CMessage {
public:
    CMessageMoveGlobal(const CString& sArea, const CPoint& ptStart, LONG caller, LONG target);
    ~CMessageMoveGlobal() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CString m_sArea;
    /* 0010 */ CPoint m_ptStart;
};

class CMessageSpawnPtActivate : public CMessage {
public:
    CMessageSpawnPtActivate(BOOLEAN bActivate, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bActivate;
};

class CMessageSpawnPtSpawn : public CMessage {
public:
    CMessageSpawnPtSpawn(const CPoint& ptFacingTowards, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CPoint m_ptFacingTowards;
};

class CMessageStaticStart : public CMessage {
public:
    CMessageStaticStart(BOOLEAN bStart, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bStart;
};

class CMessageStoreAddItem : public CMessage {
public:
    CMessageStoreAddItem(const CResRef& store, const CCreatureFileItem& item, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_store;
    /* 0014 */ CCreatureFileItem m_item;
};

class CMessageStoreRemoveItem : public CMessage {
public:
    CMessageStoreRemoveItem(const CResRef& store, const CResRef& itemId, int a3, int a4, int a5, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_store;
    /* 0014 */ CResRef m_itemId;
    /* 001C */ int field_1C;
    /* 0020 */ int field_20;
    /* 0024 */ int field_24;
};

class CMessageFamiliarAdd : public CMessage {
public:
    CMessageFamiliarAdd(BOOLEAN bFamiliarAdd, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bFamiliarAdd;
};

class CMessageFamiliarRemoveResRef : public CMessage {
public:
    CMessageFamiliarRemoveResRef(const CResRef& resRef, BYTE nAlignment, BYTE nLevel, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_resRef;
    /* 0014 */ BYTE m_nAlignment;
    /* 0015 */ BYTE m_nLevel;
};

// pack(2): the exe stores m_projectileTargetId unaligned at +0xE and field_1E
// at +0x1E (sizeof 0x24); without the pragma ours lands them at +0x10/+0x20
// (sizeof 0x28) and field_20 moves out of the 0x24-byte object.
#pragma pack(push, 2)
class CMessageFireProjectile : public CMessage {
public:
    CMessageFireProjectile(WORD projectileType, LONG projectileTargetId, const CPoint& projectileTarget, LONG height, LONG caller, LONG target, unsigned char a7);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ WORD m_projectileType;
    /* 000E */ LONG m_projectileTargetId;
    /* 0012 */ CPoint m_projectileTarget;
    /* 001A */ LONG m_height;
    /* 001E */ unsigned char field_1E;
    /* 0020 */ int field_20;
};
#pragma pack(pop)
static_assert(sizeof(void*) != 4 || sizeof(CMessageFireProjectile) == 0x24,
              "CMessageFireProjectile must match the packed exe layout");

// The spell-hit projectile a sprite reports to the other players' machines
// (vtable 0x84D4F4, subtype 115). Its ctor stores the projectile type it
// receives plus one, so the message carries 0x1001+n for a spell-hit type n
// and 0xD3 for the reserved 0xD2, the two forms DecodeProjectile understands.
// pack(2), same reasoning as CMessageFireProjectile above: the exe ctor
// (0x500960) stores targetId at +0xE, the CPoint at +0x12, height at +0x1A
// and field_1E at +0x1E, with field_20 at +0x20 (sizeof 0x24).
#pragma pack(push, 2)
class CMessageSpellHitEffectSecondaryProjectile : public CMessage {
public:
    CMessageSpellHitEffectSecondaryProjectile(WORD projectileType, LONG projectileTargetId, const CPoint& projectileTarget, LONG height, LONG caller, LONG target, unsigned char a7);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ WORD m_projectileType;
    /* 000E */ LONG m_projectileTargetId;
    /* 0012 */ CPoint m_projectileTarget;
    /* 001A */ LONG m_height;
    /* 001E */ unsigned char field_1E;
    /* 0020 */ int field_20;
};
#pragma pack(pop)
static_assert(sizeof(void*) != 4 ||
                  sizeof(CMessageSpellHitEffectSecondaryProjectile) == 0x24,
              "CMessageSpellHitEffectSecondaryProjectile must match the packed exe layout");

class CMessageStopEscapeArea : public CMessage {
public:
    CMessageStopEscapeArea(LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;
};

class CMessageSetTimeStop : public CMessage {
public:
    CMessageSetTimeStop(LONG time, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ LONG m_time;
};

class CMessageStoreRelease : public CMessage {
public:
    CMessageStoreRelease(const CResRef& store, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_store;
};

class CMessageSetProtagonist : public CMessage {
public:
    // exe arg order (see the ctor in CMessage.cpp): caller, target, nId
    CMessageSetProtagonist(LONG caller, LONG target, LONG nId);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ LONG m_nId;
};

class CMessageStartCombatMusic : public CMessage {
public:
    // exe arg order (see the ctor in CMessage.cpp): caller, target, slot
    CMessageStartCombatMusic(LONG caller, LONG target, int slot);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ int m_slot;
};

class CMessageStoreDemand : public CMessage {
public:
    CMessageStoreDemand(const CResRef& store, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_store;
};

// NOTE: The name is inferred - the original symbol is unknown;
// `CInfGame::ChangeStoreMarkup` (0x5C9C90) constructs it to broadcast a
// store's new markups to the session.
class CMessageStoreMarkup : public CMessage {
public:
    CMessageStoreMarkup(const CResRef& store,
        LONG nBuyMarkUp,
        LONG nSellMarkDown,
        LONG nAdditionalMarkDown,
        LONG caller,
        LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CResRef m_store;
    /* 0014 */ LONG m_nBuyMarkUp;
    /* 0018 */ LONG m_nSellMarkDown;
    /* 001C */ LONG m_nAdditionalMarkDown;
};

class CMessage101 : public CMessage {
public:
    CMessage101(BOOLEAN a1, LONG caller, LONG target, BOOLEAN a4);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN field_C;
    /* 000D */ BOOLEAN field_D;
};

class CMessageWeaponImmumityUpdate : public CMessage {
public:
    CMessageWeaponImmumityUpdate(CGameSprite* pSprite, LONG caller, LONG target);
    ~CMessageWeaponImmumityUpdate() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CImmunitiesWeapon m_weaponImmunities;
};

class CMessageSpellLevelImmumityUpdate : public CMessage {
public:
    CMessageSpellLevelImmumityUpdate(CGameSprite* pSprite, LONG caller, LONG target);
    ~CMessageSpellLevelImmumityUpdate() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    // The original's slot holds 0x516D40, one body shared (/OPT:ICF) with
    // CMessageProjectileImmumityUpdate::GetMsgSubType: both return the
    // spell-level immunities subtype (the byte at 0x84CF3F).
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CImmunitiesSpellLevel m_spellLevelImmunities;
};

// pack(2): the exe keeps the BOOLEAN at +0xC and the PLAYER_ID unaligned at
// +0xE; sizeof == 0x16 (the 0x4F3239 allocation).
#pragma pack(push, 2)
class CMessage103 : public CMessage {
public:
    CMessage103(BOOLEAN a1, PLAYER_ID idPlayer, INT nPortrait, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN field_C;
    /* 000E */ PLAYER_ID m_idPlayer;
    /* 0012 */ INT m_nCharacterPortraitSlotNumber;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
// CMessage103::CMessage103 (0x4F6D80) stores the BOOLEAN at +0xC (0x4F6D98)
// and the two dwords at +0xE/+0x12 (0x4F6DA5, 0x4F6DA8); the factory
// allocates it with `push 0x16` (0x4F3239) before the ctor call at 0x4F3266.
static_assert(sizeof(void*) != 4 || offsetof(CMessage103, m_idPlayer) == 0xE,
    "m_idPlayer sits at CMessage103+0xE in the exe (store at 0x4F6DA5)");
static_assert(sizeof(void*) != 4 || offsetof(CMessage103, m_nCharacterPortraitSlotNumber) == 0x12,
    "m_nCharacterPortraitSlotNumber sits at CMessage103+0x12 in the exe (store at 0x4F6DA8)");
static_assert(sizeof(void*) != 4 || sizeof(CMessage103) == 0x16,
    "CMessage103 must span 0x16 on 32-bit builds (exe `push 0x16` at 0x4F3239)");
#pragma pack(pop)

class CMessage120 : public CMessage {
public:
    CMessage120(PLAYER_ID idPlayer, BOOLEAN a2, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ PLAYER_ID m_idPlayer;
    /* 0010 */ BOOLEAN field_10;
};

class CMessageSetAreaType : public CMessage {
public:
    CMessageSetAreaType(WORD areaType, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ WORD m_areaType;
};

class CMessageSetAreaRestEncounter : public CMessage {
public:
    CMessageSetAreaRestEncounter(WORD probDay, WORD probNight, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ WORD m_probDay;
    /* 000E */ WORD m_probNight;
};

class CMessageToggleInterface : public CMessage {
public:
    CMessageToggleInterface(BOOLEAN bHide, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bHide;
};

class CMessageSetAreaExplored : public CMessage {
public:
    CMessageSetAreaExplored(BOOLEAN bExplored, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ BOOLEAN m_bExplored;
};

class CMessage107 : public CMessage {
public:
    CMessage107(unsigned char a1, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ unsigned char field_C;
};

class CMessageEndGame : public CMessage {
public:
    CMessageEndGame(int a1, int a2, LONG caller, LONG target);
    ~CMessageEndGame() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ int field_C;
    /* 0010 */ int field_10;
    /* 0014 */ CAIAction m_action;
};

// pack(2): the exe keeps the WORD at +0xC, the DWORD unaligned at +0xE and
// the BOOLEAN at +0x12; sizeof == 0x14 (the 0x452428 allocation).
#pragma pack(push, 2)
class CMessageChangeStat : public CMessage {
public:
    CMessageChangeStat(WORD stat, DWORD value, BOOLEAN modify, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ WORD m_stat;
    /* 000E */ DWORD m_value;
    /* 0012 */ BOOLEAN m_modify;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
// CMessageChangeStat::CMessageChangeStat (0x453740) stores the WORD at +0xC
// (0x453759), DWORD at +0xE (0x453767), BYTE at +0x12 (0x45376A); allocated
// with `push 0x14` (0x452428) before the ctor call at 0x452461.
static_assert(sizeof(void*) != 4 || offsetof(CMessageChangeStat, m_value) == 0xE,
    "m_value sits at CMessageChangeStat+0xE in the exe (store at 0x453767)");
static_assert(sizeof(void*) != 4 || offsetof(CMessageChangeStat, m_modify) == 0x12,
    "m_modify sits at CMessageChangeStat+0x12 in the exe (store at 0x45376A)");
static_assert(sizeof(void*) != 4 || sizeof(CMessageChangeStat) == 0x14,
    "CMessageChangeStat must span 0x14 on 32-bit builds (exe `push 0x14` at 0x452428)");
#pragma pack(pop)

// The dialog messages (0x68EA00 CScreenWorld::StartDialog, 0x483F00
// CGameDialogSprite::AsynchronousUpdate, 0x485750 CGameDialogReply::Pick).
// Marshal and Unmarshal are not ported: single player never sends them
// (docs/adr/0002-single-player-only.md).

class CMessageEnterDialogMode : public CMessage {
public:
    CMessageEnterDialogMode(DWORD nPartyGold, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ DWORD m_nPartyGold;
};

class CMessageLoadDialog : public CMessage {
public:
    CMessageLoadDialog(const CString& sDialog, LONG nTalkerId, LONG caller, LONG target);
    ~CMessageLoadDialog() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CString m_sDialog;
    /* 0010 */ LONG m_nTalkerId;
};

class CMessageInsertResponse : public CMessage {
public:
    CMessageInsertResponse(const CAIResponse& response, BOOL checkCurrentResponse, BOOL clearActions, BOOL bInstantActions, LONG caller, LONG target);
    ~CMessageInsertResponse() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CAIResponse m_response;
    /* 0030 */ BOOL m_checkCurrentResponse;
    /* 0034 */ BOOL m_clearActions;
    /* 0038 */ BOOL m_bInstantActions;
};

class CMessagePickedDialogResponse : public CMessage {
public:
    CMessagePickedDialogResponse(const CString& sName, LONG nEntryIndex, LONG nMarker, COLORREF rgbNameColor, LONG nRemoveRepliesTarget, const CString& sNextDialog, LONG nTalkerId, LONG nCharacterId, DWORD nNextEntryIndex, LONG caller, LONG target);
    ~CMessagePickedDialogResponse() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void Run() override;

    /* 000C */ CString m_sName;
    /* 0010 */ LONG m_nEntryIndex;
    /* 0014 */ LONG m_nMarker;
    /* 0018 */ COLORREF m_rgbNameColor;
    /* 001C */ LONG m_nRemoveRepliesTarget;
    /* 0020 */ CString m_sNextDialog;
    /* 0024 */ LONG m_nTalkerId;
    /* 0028 */ LONG m_nCharacterId;
    /* 002C */ DWORD m_nNextEntryIndex;
    /* 0030 */ BOOLEAN field_30;
};

// A message attaching a projectile's trailing visual effect, sent by the
// projectile's originator so remote clients mirror it (vtable 0x84D328; the
// exe packs the class to 42 bytes -- our member offsets are unaffected).
class CMessageProjectileTrailingVFX : public CMessage {
public:
    CMessageProjectileTrailingVFX(const CResRef& resRef, const CString& area,
        const CPoint& launch, CPoint targetPoint, SHORT launchHeight,
        LONG caller, LONG target);

    SHORT GetCommType() override; // returns BROADCAST_OTHERS (3)
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override; // 0x799CA0, the exe's empty body

    // The caller is the projectile's ID before Fire registers it.
    /* 000C */ CResRef m_resRef; // resource name from field_17E (8 bytes)
    /* 0014 */ CString m_resRef2; // area resource name
    /* 0018 */ LONG m_launchX; // launch position x
    /* 001C */ LONG m_launchY; // launch position y
    /* 0020 */ LONG m_targetX; // original Fire target point x
    /* 0024 */ LONG m_targetY; // original Fire target point y
    /* 0028 */ SHORT m_launchHeight; // launch height (from DetermineHeight, SHORT copy)
};

// A message replacing a sprite's projectile immunities before a projectile
// fires (the exe folds its GetMsgSubType with the spell-level immunities
// update: both report subtype 104).
class CMessageProjectileImmumityUpdate : public CMessage {
public:
    CMessageProjectileImmumityUpdate(CGameSprite* pSprite, LONG caller, LONG target);
    ~CMessageProjectileImmumityUpdate() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ CImmunitiesProjectile m_projectileImmunities;
};

// A message that runs a list of messages in order, sent as one (vtable
// 0x84D564).
class CMessageGroup : public CMessage {
public:
    CMessageGroup(const std::list<CMessage*>& messages, LONG caller, LONG target);
    ~CMessageGroup() override;
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    // The exe's VC6 std::list carries a 4-byte empty-base allocator slot
    // before _Myhead (list base 0x000C, _Myhead 0x0010, _Mysize 0x0014,
    // sizeof 0x18); ours' MSVC2022 list has no such slot, so the exe
    // padding is pinned as an explicit byte field to keep _Myhead/_Mysize
    // on the exe's offsets (the ctor 0x5152C0 byte-writes it).
    /* 000C */ BYTE m_anAllocator[4];
    /* 0010 */ ExeList<CMessage*> m_messages;
};

// A message removing an item from a player's inventory slot.
// Packed to 2 like its item siblings: the SHORT ends the message at 0x0E;
// unpacked, CMessage's vptr alignment rounded it to 0x10 (the 0x4C83F0
// emu case measured ours 0x10 against the exe's 0xE).
#pragma pack(push, 2)
class CMessageRemoveItem : public CMessage {
public:
    CMessageRemoveItem(SHORT slot, LONG caller, LONG target);
    SHORT GetCommType() override;
    BYTE GetMsgType() override;
    BYTE GetMsgSubType() override;
    void MarshalMessage(BYTE** pData, DWORD* dwSize) override;
    BOOL UnmarshalMessage(BYTE* pData, DWORD dwSize) override;
    void Run() override;

    /* 000C */ SHORT m_slot;
};

static_assert(sizeof(void*) != 4 || sizeof(CMessageRemoveItem) == 0xE,
    "CMessageRemoveItem must span 0xE on 32-bit builds (m_slot ends at +0x0E)");
#pragma pack(pop)

#pragma pack(pop) // whole header

#endif /* CMESSAGE_H_ */
