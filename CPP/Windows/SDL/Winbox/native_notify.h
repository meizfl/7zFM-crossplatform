#ifndef Z7_NATIVE_NOTIFY_H
#define Z7_NATIVE_NOTIFY_H
#include <stdint.h>
#include <stddef.h>
/* Native in-memory message contracts, distinct from serialized LE resources. */
typedef struct {uintptr_t sender,id;uint32_t code;} NativeNotifyHeader;
typedef struct {uint32_t mask;intptr_t item;uint16_t *text;int32_t text_max,image,selected_image,overlay,indent;uintptr_t parameter;} NativeComboBoxExItem;
typedef struct {NativeNotifyHeader header;int32_t changed,selection;uint16_t text[260];int32_t reason;} NativeComboEndEdit;
typedef struct {int32_t x,y;} NativeNotifyPoint;
typedef struct {NativeNotifyPoint point;uint32_t flags;int32_t item,subitem;} NativeListHitTest;
typedef struct {NativeNotifyHeader header;int32_t item,subitem;uint32_t new_state,old_state,changed;NativeNotifyPoint action;uintptr_t parameter;uint32_t key_flags;} NativeListViewNotify;
_Static_assert(offsetof(NativeListViewNotify,item)==sizeof(NativeNotifyHeader),"list notification item layout");
_Static_assert(offsetof(NativeListViewNotify,action)==sizeof(NativeNotifyHeader)+20,"list notification point layout");
_Static_assert(sizeof(uint16_t)==2,"Win32 text code unit must be 16 bits");
_Static_assert(offsetof(NativeNotifyHeader,code)==2*sizeof(uintptr_t),"notification header layout");
_Static_assert(offsetof(NativeComboEndEdit,text)==sizeof(NativeNotifyHeader)+8,"combo edit notification layout");
#endif
