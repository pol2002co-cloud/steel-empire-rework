/* A regular field force is a stock 0x55b0 army and a stock 0xfc4 map
   actor, owned by the world until the battle board takes the army.
   The tail belongs to this actor only. Never put a pointer in EXSave. */
#define MARCH_ID 0x4d415243u
#define MARCH_TEMP 0x57454231u
#define MARCH_END 0xfc4u
typedef struct {u32 owner,city,deadline,rank,hour,route,progress;} March;
static March *march_data(u32 ac){return (March *)(ac+MARCH_END);}
static u32 march_find(void){
 u32 w=world();if(!w)return 0;
 for(int i=0;i<100;i++){
    u32 ac=V(w+0xac+4*i);
    if(ac&&V(ac+12)==MARCH_ID&&V(ac+4)==w)return ac;
 }
 return 0;
}
/* During a native reload the home and even its lists can be gone already.
   These profiles own their nine vehicle and 81 soldier slots individually.
   Crew and commander links alias the latter and are never released twice. */
EXPORT void SC we_march_release(u32 ac){
 if(!ac||V(ac+12)!=MARCH_ID)return;
 u32 a=V(ac+0x808);V(ac+0x808)=0;
 if(!a||V(a+0x10)!=ac||V(a+0x55ac)!=MARCH_TEMP)return;
 V(a+0x10)=V(a+0x55ac)=0;
 for(int i=0;i<90;i++){
    u32 p=V(a+0x3c+4*i);
    if(p)((Release)0x4500e6)(p);
 }
 ((Release)0x4500e6)(a);
}
static int march_valid(EXSave *s){
 return s->invader&&s->invader<=6&&s->alert_city>=2&&s->alert_city<=62&&!s->fallen&&
        !s->defense_battle&&now()<s->alert_end&&!(s->peace&(1u<<(s->invader-1)));
}
static int march_rank(EXSave *s){
 /* Town 0 is reserved. Pin the formation at departure, including across saves. */
 u32 r=s->tactics[0];
 if(!r||r>3)r=s->militia[s->alert_city];
 return r>=1&&r<=3?r:1;
}
static int march_same(u32 ac,EXSave *s){
 March *m=march_data(ac);
 return m->owner==s->invader&&m->city==s->alert_city&&m->deadline==s->alert_end;
}
/* Use the stock map projection and walk/idle animations. The clock advances
   the army even when the camera is elsewhere. The final day is the siege. */
EXPORT void SC we_march_step(u32 ac){
 if(!ac||V(ac+12)!=MARCH_ID)return;
 March *m=march_data(ac);
 u32 a=V(ac+0x808),hour=V(0x48d388);
 if(!a||m->hour==hour)return;
 u32 from=town_actor(raid_homes[m->owner-1]),to=town_actor(m->city);
 if(!from||!to)return;
 int elapsed=168-(int)(m->deadline*24-hour);
 if(elapsed<0)elapsed=0;if(elapsed>144)elapsed=144;
 int x=32*((int)V(from+0x34)*(144-elapsed)+(int)V(to+0x34)*elapsed)/144;
 int y=32*((int)V(from+0x38)*(144-elapsed)+(int)V(to+0x38)*elapsed)/144;
 road_position(m->route,from,to,elapsed,&x,&y);
 int dx=x+16-(int)V(ac+0x2c),dy=y+16-(int)V(ac+0x30);
 u32 tile[2]={(u32)x>>5,(u32)y>>5};
 int facing=V(ac+0x818),walk=elapsed<144;
 if(dx||dy)facing=dy<0?(dx<0?7:dx>0?1:0):dy>0?(dx<0?5:dx>0?3:4):dx<0?6:2;
 int change=m->hour==0xffffffffu||V(ac+0x28)!=(u32)walk||V(ac+0x818)!=(u32)facing;
 ((T1)0x41f6c0)(ac,PTR(tile));
 V(a+0x2c)=tile[0];V(a+0x30)=tile[1];
 V(ac+0x48)=V(to+0x34);V(ac+0x4c)=V(to+0x38);
 V(ac+0x818)=facing;V(ac+0x28)=walk;
 if(change)((T2)0x41f680)(ac,facing,walk);
 m->hour=hour;m->progress=elapsed;
}
static u32 march_spawn(EXSave *s){
 u32 w=world(),head=w?V(w+0x3d4):0;
 if(!head||!V(head+4)||V(V(head+4))!=head||!V(0x4880e8)||!V(0x4880ec)||!V(0x4880f0))return 0;
 u32 home=raid_homes[s->invader-1],origin=town_actor(home),target=town_actor(s->alert_city);
 if(!origin||!target||!V(origin+0x7c))return 0;
 int slot=0;while(slot<100&&V(w+0xac+4*slot))slot++;
 if(slot==100)return 0;
 int rank=march_rank(s);
 u32 a=((F3)A_ENEMY)(V(origin+0x7c),23+rank,20+rank*10);
 if(!a)return 0;
 u32 ac=((Allocate)0x450452)(MARCH_END+sizeof(March));
 if(!ac){((F1)A_DESTROY)(a);return 0;}
 memset((void*)ac,0,MARCH_END+sizeof(March));
 V(a)=home-51;V(a+0x2c)=V(origin+0x34);V(a+0x30)=V(origin+0x38);
 ((T1)0x421160)(w,a);
 ((u32(TC *)(u32,u32,u32,u32))0x41f280)(ac,w,a,MARCH_ID);
 /* Disable stock random encounters. Only a confirmed interception or
    defense may take ownership. The actor stays in both world registries. */
 V(ac+0x20)=0;
 March *m=march_data(ac);
 m->owner=s->invader;m->city=s->alert_city;m->deadline=s->alert_end;m->rank=rank;
 m->hour=0xffffffffu;m->route=8+61*(s->invader-1)+s->alert_city-2;
 we_march_step(ac);
 ((T1)0x420ac0)(w,ac);
 return ac;
}
EXPORT u32 SC we_march_sync(EXSave *s){
 if(!s||!world())return 0;
 u32 ac=march_find();
 int active=march_valid(s);
 if(ac&&(!active||!march_same(ac,s))){
    ((T1)0x420b70)(world(),ac);ac=0;
 }
 if(!active){if(!s->defense_battle)s->tactics[0]=0;return 0;}
 s->tactics[0]=march_rank(s);
 if(!ac)return march_spawn(s);
 we_march_step(ac);
 return ac;
}
static int march_xy(EXSave *s,int *x,int *y){
 if(!march_valid(s))return 0;
 u32 ac=march_find();
 if(ac&&march_same(ac,s)){
    *x=(int)V(ac+0x2c)-16;*y=(int)V(ac+0x30)-16;return 1;
 }
 /* Full map or missing assets: the prior strategic order stays accessible
    until there is room. Drawing never allocates or alters the world. */
 return march_fallback(s,x,y);
}
static int defense_start(EXSave *s,u32 ally,u32 rank){
 u32 ac=march_find();
 if(!ac||!march_same(ac,s))return ((F2)A_BATTLE)(ally,(23+rank)*256+20+rank*10);
 u32 a=V(ac+0x808);
 if(!a||V(a+0x10)!=ac||V(a+0x55ac)!=MARCH_TEMP)return 0;
 rank=march_data(ac)->rank;
 return ((F3)A_MARCH_BATTLE)(ally,(23+rank)*256+20+rank*10,ac);
}
