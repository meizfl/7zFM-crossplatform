#ifndef Z7_NATIVE_DROP_H
#define Z7_NATIVE_DROP_H
/* Native COM contracts; CF_HDROP is separately serialized as little-endian. */
typedef struct {uint16_t format;void *device;uint32_t aspect;int32_t index;uint32_t medium;} NativeDropFormat;
typedef struct {uint32_t type;void *value;void *owner;} NativeDropMedium;
typedef struct {int32_t x,y;} NativeDropPoint;
typedef struct NativeDropData NativeDropData;
typedef struct {
 int32_t (*query)(NativeDropData *,const void *,void **);
 uint32_t (*addref)(NativeDropData *);uint32_t (*release)(NativeDropData *);
 int32_t (*get)(NativeDropData *,const NativeDropFormat *,NativeDropMedium *);
 int32_t (*get_here)(NativeDropData *,const NativeDropFormat *,NativeDropMedium *);
 int32_t (*can_get)(NativeDropData *,const NativeDropFormat *);
 int32_t (*canonical)(NativeDropData *,const NativeDropFormat *,NativeDropFormat *);
 int32_t (*set)(NativeDropData *,const NativeDropFormat *,NativeDropMedium *,int32_t);
 int32_t (*enumerate)(NativeDropData *,uint32_t,void **);
 int32_t (*advise)(NativeDropData *,const NativeDropFormat *,uint32_t,void *,uint32_t *);
 int32_t (*unadvise)(NativeDropData *,uint32_t);
 int32_t (*enum_advise)(NativeDropData *,void **);
} NativeDropDataMethods;
struct NativeDropData {const NativeDropDataMethods *methods;CPU cpu;uint32_t references;unsigned char *bytes;size_t size;};
typedef struct NativeDropTarget NativeDropTarget;
typedef struct {
 int32_t (*query)(NativeDropTarget *,const void *,void **);
 uint32_t (*addref)(NativeDropTarget *);uint32_t (*release)(NativeDropTarget *);
 int32_t (*enter)(NativeDropTarget *,NativeDropData *,uint32_t,NativeDropPoint,uint32_t *);
 int32_t (*over)(NativeDropTarget *,uint32_t,NativeDropPoint,uint32_t *);
 int32_t (*leave)(NativeDropTarget *);
 int32_t (*drop)(NativeDropTarget *,NativeDropData *,uint32_t,NativeDropPoint,uint32_t *);
} NativeDropTargetMethods;
struct NativeDropTarget {const NativeDropTargetMethods *methods;};
#endif
