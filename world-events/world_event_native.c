/* Postwar event UI and objectives. All persistent writes use the reserved bank. */
typedef unsigned int u32;
typedef unsigned short u16;
#define SC __attribute__((stdcall))
#define TC __attribute__((thiscall))
#define EXPORT __declspec(dllexport)
#define V(a) (*(volatile u32 *)(u32)(a))
#define PTR(a) ((u32)(a))
typedef u32 (SC *F0)(void);
typedef u32 (SC *F1)(u32);
typedef u32 (SC *F2)(u32,u32);
typedef u32 (SC *F3)(u32,u32,u32);
typedef u32 (SC *F4)(u32,u32,u32,u32);
typedef u32 (*Allocate)(u32);
typedef void (*Release)(u32);
typedef u32 (TC *T1)(u32,u32);
typedef u32 (TC *T2)(u32,u32,u32);
typedef int (*Format)(char *,const char *,...);
typedef struct {const char *label,*result;int next,cost[3],reward[3];int cost_item,cost_count,item,item_count,machine,hire_class,hire_count,job,army_type,profile,legs,roles,project_part;u32 role_sequence;int cost_machine;} Choice;
typedef struct {const char *title,*text;const Choice *choices;int count,min_completed;} Stage;
typedef struct {const char *key,*title,*conditions;int category,kind,repeat_days,job,facility,country,min_completed;u32 dep_low,dep_high,predicates;int count;const Stage *stages;int early,goal,building,target_fixed,goal_roles;} Event;
#include "world_event_generated.h"
#define G(n) V(0x48d398+(n)*4)
static void records_tick(u32 parent);
static void expedition_tick(void);
static int expedition_battle_active(void);
static void expedition_battle_result(void);
static int expedition_pending(void);
static int expedition_present(u32);
static u32 expedition_menu(u32);
static void expedition_close(u32);
#define HEADPTR(t,o) V((t)+(o))
#define STAGE_REWARDED (1u<<22)
#define BATTLE_RESERVED (1u<<23)
#define SEASON_RATE_SET (1u<<26)
#define SEASON_DOUBLE (1u<<27)
#define DELIVERY_MACHINE_TAKEN (1u<<23)
#define SIMPLE_RULES (1u<<30)
#define SIMPLE_FORM (1u<<28)
/* New contracts only. Low 18 bits still hold the field story seed and step.
   c[3] records the legions already at this destination, never a live pointer. */
#define FIELD_TRIP (1u<<19)
#define ON_SITE (1u<<18)
#define TRAVELLING(c) (((c)[7]&(FIELD_TRIP|LEGACY_FORM))==FIELD_TRIP)
#define LEGACY_FORM (1u<<29)
#define AUTO_BUSY (1u<<31)
/* Accepted day fits 28 bits; upper flags preserve old choice/progress layouts. */
#define OFFER_SHOWN (1u<<30)
#define READY_SHOWN (1u<<31)
#define TOUR_ENABLED (1u<<29)
#define TOUR_PERFORMED (1u<<30)
#define TOUR_REST_MASK (65535u<<13)
#define CONTROL(id,stage,status,flags) ((u32)(id)|((u32)(stage)<<8)|((u32)(status)<<16)|((u32)(flags)<<24))
#define ID(c) ((c)[0]&255)
#define STAGE(c) (((c)[0]>>8)&255)
#define STATUS(c) (((c)[0]>>16)&255)
#define FLAGS(c) ((c)[0]>>24)
/* Every amount before the currency name gets thousands separators. */
static int won_commas(char *out,int len){
    for(int i=0,run=0;out[i];){
        unsigned char c=out[i];
        if(c>='0'&&c<='9'){run++;i++;continue;}
        const unsigned char *u=(const unsigned char *)out+i+(c==' ');
        if(run>3&&u[0]==0xb0&&u[1]==0xd6&&u[2]==0xb4&&u[3]==0xf5)
            for(int at=i-3;at>i-run;at-=3){
                for(int k=len;k>=at;k--)out[k+1]=out[k];
                out[at]=',';len++;
            }
        run=0;
        i+=c>=128&&out[i+1]?2:1;
    }
    return len;
}
#define FMT(out,...) won_commas(out,((Format)V(0x46019c))(out,__VA_ARGS__))
void *memcpy(void *dst,const void *src,u32 n){volatile unsigned char *d=dst;const volatile unsigned char *s=src;while(n--)*d++=*s++;return dst;}
void *memset(void *dst,int v,u32 n){volatile unsigned char *d=dst;while(n--)*d++=(unsigned char)v;return dst;}
static int pop(u32 x){int n=0;while(x){n++;x&=x-1;}return n;}
static u32 now(void){return V(0x48d388)/24;}
static int eid(const Event *e){return (int)(e-EVENTS);}
static u32 *card(int slot){return (u32 *)((F1)S_GETSLOT)(slot);}
static int done(int id){return ((F1)S_COMPLETED)(id)!=0;}
static int total(void){return ((F0)S_COUNT_COMPLETED)();}
static void migrate(void);
static void sync(void){
 int fresh=V(S_BASE)!=S_MAGIC;u32 day=now(),previous=V(S_LAST_DAY),tour=G(82),rest=(tour>>13)&65535;
 ((F2)S_TICK)(day,V(0x48d388)/720);
 if(fresh){G(87)=0;V(S_NEXT_OFFER)=day;}
 else if(rest&&day>=previous){u32 elapsed=day-previous;rest=rest>elapsed?rest-elapsed:0;G(82)=(G(82)&~TOUR_REST_MASK)|(rest<<13);}
 migrate();
}
static void migrate(void){int i;if(G(38)&SIMPLE_RULES)return;for(i=0;i<3;i++){u32 *c=card(i);if(!STATUS(c)||ID(c)>=WORLD_EVENT_COUNT)continue;if(STATUS(c)==1){if(c[7]&STAGE_REWARDED){c[0]=(c[0]&~(255u<<16))|(3u<<16);((F2)S_FINISH)(i,EVENTS[ID(c)].repeat_days);continue;}c[0]=CONTROL(ID(c),0,1,0);c[2]=c[3]=c[4]=c[5]=c[6]=0;c[7]=SIMPLE_FORM;}else c[7]|=LEGACY_FORM;}G(38)|=SIMPLE_RULES;}
static u32 world(void){return V(0x48c3d8);}
static u32 town_actor(int id){u32 w=world();int i;if(!w)return 0;for(i=0;i<100;i++){u32 a=V(w+0x23c+i*4);if(a&&V(a+0x7c)&&V(V(a+0x7c)+4)==(u32)id)return a;}return 0;}
static u32 town(int id){u32 a=town_actor(id);return a?V(a+0x7c):0;}
static const char *town_name(int id){u32 t=town(id);return t?(const char *)(t+0x14):"도시 없음";}
static int country(u32 t){return t?(int)V(t+8):0;}
static int region(u32 t){int c=country(t);return c>=2&&c<=11?c-2:-1;}
static u32 ui_town(u32 parent){return parent&&V(parent)==0x462738?V(parent+0x50):0;}
static int facility(u32 t,int id){
 u32 p;int last;if(!id)return 1;if(!t)return 0;if(id==20&&V(t+4)==28)return 1;
 last=id==7?9:id==13?15:id==17?18:id;
 p=((T2)0x437880)(t,id,last);
 return p&&(*(u16 *)(p+8)==1||*(u16 *)(p+8)==3);
}
static int alive(u32 p){return p&&V(p+4)==0&&(int)V(p+0x54)>0;}
static int army_ok(u32 a){return a&&V(a)==1&&V(a+0x14)>=1&&V(a+0x14)<=9&&V(a+0x1c)&&alive(V(a+0x34));}
static u32 resolve_army(u32 *c){u32 w=world();int i,j;if(!w)return 0;for(i=0;i<100;i++){u32 a=V(w+0xac+i*4),t;if(a){a=V(a+0x808);if(a&&V(a)==1&&V(a+0x14)==c[4]&&V(a+4)&&V(V(a+4)+4)==c[3])return a;}a=V(w+0x23c+i*4);t=a?V(a+0x7c):0;if(!t)continue;for(j=0;j<15;j++){a=V(t+0x50654+j*4);if(a&&V(a)==1&&V(a+0x14)==c[4]&&V(a+4)&&V(V(a+4)+4)==c[3])return a;}}return 0;}
static u32 companion(int *group){u32 t=town(1),h,p;int guard=0;if(!t)return 0;h=V(t+0x50a4c);p=h?V(h):0;while(p&&p!=h&&guard++<255){u32 v=V(p+8);if(v&&alive(v)&&V(v+8)==3){int id=V(v),g=id<55?0:id<95?1:2;if(id>=14&&id<=137&&!(G(84)&(1u<<g))){*group=g;return v;}}p=V(p);}return 0;}
static int occupied(u32 t){int i;for(i=0;t&&i<15;i++){u32 a=V(t+0x50654+i*4);if(army_ok(a))return 1;}return 0;}
static int is_combat(const Event *e){int i,j;for(i=0;i<e->count;i++)for(j=0;j<e->stages[i].count;j++)if(e->stages[i].choices[j].profile)return 1;return 0;}
static int duplicate(int id){int i;for(i=0;i<3;i++)if(STATUS(card(i))&&ID(card(i))==(u32)id)return 1;return 0;}
static int acceptable_town(const Event *e,u32 t){(void)e;return t&&V(t+4)>=1&&V(t+4)<=62&&!(V(t+0x10)&1)&&(country(t)!=6||G(11)==10);}
static int origin_for(const Event *e){
    u32 w=world();
    int cities[62],count=0;
    for(int i=0;w&&i<100&&count<62;i++){
        u32 actor=V(w+0x23c+i*4),t=actor?V(actor+0x7c):0;
        if(!acceptable_town(e,t)||V(actor+0x14)||(V(t+0x10)&2)||country(t)<1||country(t)>11)continue;
        cities[count++]=V(t+4);
    }
    return count?cities[((F0)S_RNG)()%count]:0;
}
enum { ART_CONVOY=10, ART_HANDOVER, ART_REWARD, ART_RESEARCH, ART_DEPARTURE, ART_TRADE,
       ART_GARRISON=23, ART_TANK_DEALER=24, ART_AIR_DEALER=25, ART_ROUTE=26, ART_STAGE=27, ART_RUIN_GATE=28,
       ART_FORUM=120, ART_COMMAND, ART_LOGBOOK, ART_LAB, ART_COMMERCE,
       ART_AIRPORT, ART_SCHOOL, ART_FACTORY, ART_OFFICE };
/* The stock speech font draws KS X 1001 symbols as a wrong glyph. */
static int say_plain(char *b,const char *s,int n){
    int out=0;
    for(int i=0;i<n;i++){
        unsigned char a=s[i],c=i+1<n?s[i+1]:0;
        if(a<128){b[out++]=a;continue;}
        i++;
        if(a==0xa1&&c==0xa4)b[out++]='/';
        else if(a==0xa1&&c==0xe6)b[out++]='>';
        else if(a==0xa1&&c==0xbf)b[out++]='x';
        else {b[out++]=a;b[out++]=c;}
    }
    return out;
}
static void scene_say(u32 parent,int scene,const char *title,const char *text){char b[152];int at=0,n,last;if(!text)return;while(text[at]){n=0;last=0;while(text[at+n]&&n<138){unsigned char ch=text[at+n];if(ch>=128){if(n>136)break;n+=2;}else{if(ch==' ')last=n;n++;}}if(text[at+n]&&last>35)n=last;last=say_plain(b,text+at,n);b[last++]='@';b[last++]='w';b[last]=0;if(scene>=0&&UI_ART_SPEECH)((F4)UI_ART_SPEECH)(parent,PTR(title),PTR(b),scene);else ((F3)UI_SPEECH)(parent,PTR(title),PTR(b));at+=n;while(text[at]==' ')at++;}}
static void say(u32 parent,const char *title,const char *text){scene_say(parent,-1,title,text);}
static int quest_scene(int id){
    /* Atlas order: city, hangar, front, ruins, radio, festival. */
    static const unsigned char scenes[]={0,1,5,0,4,1,4,0,4,1,0,0,2,2,5,1,1,4,3,3,3,4,1,0,2,2,2,2,2,2,1,1,2,0,1,5,1,1,4,3,5};
    return id>=0&&(unsigned)id<sizeof(scenes)?scenes[id]:-1;
}
static int quest_intro_scene(const Event *event) {
    if(event->goal==4 || event->goal==3) return ART_HANDOVER;
    if(event->goal==2) return ART_TRADE;
    if(event->goal==5) return ART_RESEARCH;
    if(event->kind==1) return ART_CONVOY;
    return quest_scene(eid(event));
}
static int select(u32 parent,const char **labels,int count){return ((F3)UI_SELECT)(parent,PTR(labels),count);}
static int roster_jobs(u32,int,const char **,int,const int *,int,const char *);
static int roster_pick(u32,int,const char **,int,const u32 *,int,const char *);
static int scene_select(u32 parent,int scene,const char **labels,int count){
    if(scene<0 || !UI_ART_SELECT)return select(parent,labels,count);
    return ((F4)UI_ART_SELECT)(parent,PTR(labels),count,scene);
}
static void message(u32 p,const char *s){say(p,"전역 소식",s);}
enum { CALM, OCCUPATION, BATTLE_XP, FREIGHT };
static unsigned calendar_month(void){return (V(0x48d388)/720u)%12u+1u;}
static int month_event(void){
    static const unsigned char events[]={OCCUPATION,CALM,BATTLE_XP,CALM,FREIGHT,CALM};
    return events[(calendar_month()-1)%6];
}
static const char *month_name(int event){
    static const char *names[]={"정규 일정","도시 탈환 지원","전투 경험의 달","대륙 수송 특수"};
    return names[event];
}
static void show_calendar(u32 parent,int full){
    int event=month_event();
    char title[70];
    static const char *details[]={
        "이번 달에는 기본 보상을 받습니다.",
        "도시 탈환/점령 의뢰의 겔더 보수와 점거한 용병단 본거지의 월 상납금이 두 배입니다.",
        "이번 달에 끝낸 전투에서 아군이 얻는 전투 경험치가 두 배입니다.",
        "이번 달에 정산하는 관청 수송과 전역 배송/납품 의뢰의 겔더 보수가 두 배입니다."
    };
    FMT(title,"%d월 / %s",calendar_month(),month_name(event));
    scene_say(parent,event==FREIGHT?ART_CONVOY:event==CALM?5:event==OCCUPATION?ART_GARRISON:2,title,details[event]);
    if(full)scene_say(parent,5,"연간 행사표","1월, 7월 점령 보수/상납금 두 배 / 3월, 9월 전투 경험치 두 배 / 5월, 11월 배송 보수 두 배. 행사는 매년 반복됩니다.");
}
static int month_news(void){
    return month_event()!=CALM && !(G(38)&MONTH_NOTICE_SHOWN) && !expedition_battle_active();
}
static int freight_contract(int id){
    switch(id){
    case 0:case 1:case 6:case 7:case 8:case 9:case 10:case 12:case 14:
    case 20:case 21:case 22:case 30:case 31:case 33:case 36:case 37:return 1;
    default:return 0;
    }
}
static u32 quest_gold(const Event *e,const Choice *ch){
    int event=month_event();
    int double_gold=(event==FREIGHT && freight_contract(eid(e))) || (event==OCCUPATION && e->goal==6);
    return ch->reward[0]*(double_gold?2u:1u);
}
static u32 card_gold(u32 *c,const Choice *ch){
    if(c[7]&SEASON_RATE_SET)return ch->reward[0]*((c[7]&SEASON_DOUBLE)?2u:1u);
    return quest_gold(&EVENTS[ID(c)],ch);
}
static void quest_terms(char *text,const Event *e,const Choice *ch){
    u32 gold=quest_gold(e,ch);
    if(gold>(u32)ch->reward[0])FMT(text,"%s / 이번 달 정산 시 총 %d겔더",ch->label,gold);
    else FMT(text,"%s",ch->label);
}
static int dist(u32 a,u32 b){int x=(int)V(a+0x34)-(int)V(b+0x34),y=(int)V(a+0x38)-(int)V(b+0x38);if(x<0)x=-x;if(y<0)y=-y;return x+y;}
static int destination(u32 *c,const Choice *ch){
 int i,best=0,score=-2147483647,from=c[2]?c[2]:c[1];
 int remaining=(c[7]>>12)&255,leg=ch->legs-remaining;
 u32 roles=ch->roles,seq=(ch->role_sequence>>(leg*4))&15,fa=town_actor(from);
 if(seq)roles=1u<<(seq-1);
 if(roles&R_HOME)return town(1)?1:0;
 if(roles&R_BLACK_POWER_HQ){fa=town_actor(63);if(!fa)return 0;}
 if(roles&R_CAPITAL)return town(40)?40:0;
 for(i=1;i<=62;i++){
  u32 a=town_actor(i),t=a?V(a+0x7c):0;int r,s,d,ok=1;
  if(!t||i==from||(i==c[1]&&ch->legs>1))continue;
  if((country(t)<1||country(t)>11)&&i!=28)continue;if(((V(a+0x14)||(V(t+0x10)&1))&&!occupied(t))||((V(t+0x10)&2)&&i!=28))continue;r=region(t);
  if(roles&R_AIRPORT)ok=facility(t,20);
  if(roles&R_LAB)ok=facility(t,17)||facility(t,18);
  if(roles&R_FACTORY)ok=facility(t,7)||facility(t,8)||facility(t,9)||facility(t,10)||facility(t,11)||facility(t,12);
  if(roles&R_DIFFERENT_COUNTRY)if(r<0||(c[7]&(1u<<r)))ok=0;
  if(!ok)continue;d=fa?dist(fa,a):1;s=(roles&R_FAR)?d:-d;
  if(s>score){score=s;best=i;}
 }
 return best;
}static u32 choose_army(u32 parent,u32 t,int type){const char *labels[5];char names[9][64];u32 list[9];int i,n=0,base=0,ans,count;for(i=0;t&&i<15&&n<9;i++){u32 a=V(t+0x50654+i*4);if(!army_ok(a)||V(a+8)!=t||(type==-2&&V(a+0x18)>=3)||(type>=0&&V(a+0x18)!=(u32)type))continue;FMT(names[n],"제%d군단 / 인원 %d",V(a+0x14),V(a+0x1c));list[n++]=a;}if(!n){message(parent,"이 도시에 조건을 만족하는 군단이 없습니다. 군단장/병력 상태와 주둔 위치를 확인하세요.");return 0;}if(n==1)return list[0];for(;;){count=n-base;if(count>4)count=4;for(i=0;i<count;i++)labels[i]=names[base+i];if(base+count<n)labels[count++]="다음 군단 목록";u32 actors[5]={0};for(i=0;i<4&&base+i<n;i++)actors[i]=list[base+i];ans=roster_pick(parent,type==3?ART_STAGE:ART_ROUTE,labels,count,actors,1,"군단 선택 / 군단장과 병력");if(ans<0)return 0;if(ans<4&&base+ans<n)return list[base+ans];base+=4;if(base>=n)base=0;}}
static int move(u32 parent,u32 *c){u32 a=resolve_army(c),t,actor,target,w=world();int i;if(!army_ok(a)||!c[2]||!w)return 0;target=town_actor(c[2]);if(!target)return 0;t=V(a+8);if(t){for(i=0;i<100;i++)if(!V(w+0xac+i*4))break;if(i==100)return 0;((T1)0x4382e0)(t,V(a+0x14));actor=V(a+0x10);if(!actor)return 0;}else actor=V(a+0x10);if(!actor)return 0;V(a+0x55a4)=V(actor+0x34);V(a+0x55a8)=V(actor+0x38);V(a+0x55ac)=20;((T1)0x4200a0)(actor,target);V(w+0x80)=actor;return 1;}
static const Choice *chosen(u32 *c){const Event *e;u32 s,idx;if(!c||ID(c)>=WORLD_EVENT_COUNT)return 0;if((c[7]&LEGACY_FORM)&&ID(c)>=LEGACY_EVENT_COUNT)return 0;e=(c[7]&LEGACY_FORM)?&LEGACY_EVENTS[ID(c)]:&EVENTS[ID(c)];s=STAGE(c);idx=(c[7]>>24)&3;if(s>=(u32)e->count||idx>=(u32)e->stages[s].count)return 0;return &e->stages[s].choices[idx];}
static void battle_result(void){u32 result=G(81),slot=G(82)&3;u32 *c;if(!result||slot<1||slot>3)return;c=card(slot-1);if(STATUS(c)==2){if(result==3){c[0]|=2u<<24;c[5]&=~READY_SHOWN;}else c[0]&=~(2u<<24);}G(81)=0;G(82)&=~3u;}
static u32 item_army(int item){int i,j;u32 w=world();if(!w)return 0;for(i=0;i<100;i++){u32 actor=V(w+0xac+i*4),a=actor?V(actor+0x808):0,t=town(i+1);if(a&&V(a)==1&&((F2)A_FIND_ITEM)(a,item))return a;for(j=0;t&&j<15;j++){a=V(t+0x50654+j*4);if(a&&V(a)==1&&((F2)A_FIND_ITEM)(a,item))return a;}}return 0;}
static int present_army(u32 t,int military){int i,found=0;if(!t||(military&&(V(t+0x10)&1)))return 0;for(i=0;i<15;i++){u32 a=V(t+0x50654+i*4);if(!a||V(a+8)!=t||!V(a+0x14)||!V(a+0x1c))continue;if(military&&V(a+0x18)==3)continue;if(V(a)!=1){if(military)return 0;continue;}if(army_ok(a))found=1;}return found;}
static int give_item_any(u32 preferred,int item){int i,j;u32 w=world();if(army_ok(preferred)&&((F2)A_GIVE_ITEM)(preferred,item)==1)return 1;if(!w)return 0;for(i=0;i<100;i++){u32 actor=V(w+0xac+i*4),a=actor?V(actor+0x808):0,t=town(i+1);if(a!=preferred&&army_ok(a)&&((F2)A_GIVE_ITEM)(a,item)==1)return 1;for(j=0;t&&j<15;j++){a=V(t+0x50654+j*4);if(a!=preferred&&army_ok(a)&&((F2)A_GIVE_ITEM)(a,item)==1)return 1;}}return 0;}
static int goal_target(u32 *c){const Event *e=&EVENTS[ID(c)];int i,j,k,n=0,choices[3]={0,0,0},scores[3]={0,0,0};u32 from=town_actor(c[1]);if(e->target_fixed)return town(e->target_fixed)?e->target_fixed:0;if(e->goal_roles&R_HOME)return town(1)?1:0;if(e->goal_roles&R_CAPITAL)return town(40)?40:0;for(i=1;i<=62;i++){u32 t=town(i),a=town_actor(i);int d;if(!t||!a||i==(int)c[1])continue;if((e->goal==2||e->goal==3||e->goal==4||e->goal==7)&&i==1)continue;if(e->goal==6){if(!(V(t+0x10)&1)||(V(t+0x10)&2))continue;}else if(!acceptable_town(e,t)||(V(t+0x10)&2))continue;if(country(t)==6&&G(11)!=10)continue;if((e->goal_roles&R_AIRPORT)&&!facility(t,20))continue;d=from?dist(from,a):1;if(!(e->goal_roles&R_FAR))d=-d;for(j=0;j<3;j++)if(!choices[j]||d>scores[j]){for(k=2;k>j;k--){choices[k]=choices[k-1];scores[k]=scores[k-1];}choices[j]=i;scores[j]=d;if(n<3)n++;break;}}return n?choices[((F0)S_RNG)()%n]:0;}
static u32 stationed(u32 t);
static int plan_trip(u32 *c) {
    const Event *e=&EVENTS[ID(c)];
    if(c[2])return 1;
    if(e->goal==2||e->goal==3||e->goal==4||e->goal==7){
        u32 origin=town(c[1]);
        if(c[1]!=1&&acceptable_town(e,origin)&&!(V(origin+0x10)&2)&&!stationed(origin))c[2]=c[1];
        else c[2]=goal_target(c);
        if(c[2]==1)c[2]=0;
    }else c[2]=goal_target(c);
    return c[2]!=0;
}
static u32 stationed(u32 t){
    u32 mask=0;
    for(int i=0;t&&i<15;i++){
        u32 a=V(t+0x50654+i*4);
        if(a&&V(a)==1&&V(a+8)==t&&V(a+0x14)>=1&&V(a+0x14)<=9)
            mask|=1u<<(V(a+0x14)-1);
    }
    return mask;
}
static u32 arrived(u32 *c,int item){
    u32 t=town(c[2]);
    if(!t||(V(t+0x10)&3))return 0;
    for(int i=0;i<15;i++){
        u32 a=V(t+0x50654+i*4);
        if(!army_ok(a)||V(a+8)!=t||(c[3]&(1u<<(V(a+0x14)-1))))continue;
        if(EVENTS[ID(c)].goal==6&&V(a+0x18)==3)continue;
        if(!item||((F2)A_FIND_ITEM)(a,item))return a;
    }
    return 0;
}
static u32 supply_army(u32 *c,int item){
    return TRAVELLING(c)?arrived(c,item):item_army(item);
}
/* Only the delivering legion can give up a machine. */
static u32 trip_machine(u32 t,int model,u32 *owner,int *seat,u32 excluded) {
    u32 home=town(1);
    if(!home||!t||t==home||(V(t+0x10)&3))return 0;
    for(int i=0;i<15;i++){
        u32 a=V(t+0x50654+i*4);
        if(!army_ok(a)||V(a+4)!=home||V(a+8)!=t||!V(a+0x20))continue;
        if(excluded&(1u<<(V(a+0x14)-1)))continue;
        for(int j=0;j<9;j++){
            u32 m=V(a+0x3c+j*4),id;
            if(!m||!V(m+0x54)||V(m+0x54)!=V(m+0x58))continue;
            id=V(m+4);
            if(model ? (id!=(u32)model || V(m+0x4c)) : (id<0x10001||V(m+0x4c)!=1))continue;
            if(model==6 && V(m+0x50)!=0)continue;
            if(owner)*owner=a;
            if(seat)*seat=j;
            return m;
        }
    }
    return 0;
}

/* Older character editors sometimes changed the job but left the old
   qualification mask. Restore only the missing bit for the actual job. */
static void restore_crew_qualification(u32 army,u32 person) {
    if(!person)return;
    u32 kind=V(army+0x18),job=V(person+0x38);
    if((kind==1&&job==10)||(kind==2&&job==9))V(person+0x44)|=1u<<job;
}
EXPORT void SC we_mount_qualification(u32 army,u32 seat) {
    if(!army||V(army)!=1||seat>=9)return;
    const u32 *formation_position=(const u32 *)0x461750;
    restore_crew_qualification(army,V(army+0x60+formation_position[seat]*4));
    if(seat==4)restore_crew_qualification(army,V(army+0xfc));
}
EXPORT void SC we_loaded_equipment(u32 army) {
    if(!army||V(army)!=1)return;
    /* Load has already linked crew without adding their serialized bonuses.
       A base below -128 is outside the game's normal stat and item penalties.
       Use the original template value where the old edit lost the real base. */
    for(int seat=0;seat<9;seat++)we_mount_qualification(army,seat);
    u32 manager=V(0x4880e8);
    if(!manager||!V(manager+4))return;
    const int stat[]={0x60,0x64,0x70};
    for(int pos=0;pos<81;pos++){
        u32 person=V(army+0x60+pos*4),machine=0,id,initial;
        if(!person||(V(person+8)!=1&&V(person+8)!=3))continue;
        id=V(person);
        if(!id||id>V(manager))continue;
        initial=V(manager+4)+(id-1)*0x4e4;
        for(int seat=0;seat<9;seat++){
            u32 candidate=V(army+0x3c+seat*4);
            if(candidate&&V(candidate+0x8c)==person){machine=candidate;break;}
        }
        for(int i=0;i<3;i++){
            int total=(int)V(person+stat[i]);
            int bonus=machine?(int)V(machine+0x7c+i*4):0;
            if(bonus < -999||bonus > 999)continue;
            if(total < bonus-128){
                int baseline=(int)V(initial+stat[i]);
                if(baseline>=0&&baseline<=9999)V(person+stat[i])=baseline+bonus;
            }
        }
    }
}
/* Only move a fully registered, stationed player air legion. Its formation,
   current equipment, home roster and cargo remain attached to the legion. */
static int air_return(u32 army,u32 parent,int confirm) {
    if(!army_ok(army)||V(army+0x18)!=2)return 0;
    u32 home=town(1),origin=V(army+8),index=(V(army+0x14)-1)*4+0x50654;
    if(!home||!origin||home==origin||V(army+4)!=home||
       (V(origin+0x10)&3)||V(origin+index)!=army||V(home+index))return 0;
    if(confirm){
        const char *options[]={"군단을 포룸으로 귀환","취소"};
        if(scene_select(parent,ART_AIR_DEALER,options,2)!=0)return 0;
        if(V(army+8)!=origin||V(origin+index)!=army||V(home+index))return 0;
    }
    V(origin+index)=0;
    V(army+8)=home;
    V(home+index)=army;
    return 1;
}
EXPORT u32 SC we_air_return(u32 parent,u32 army) {
    return air_return(army,parent,1);
}
static int air_needs_return(u32 army,int seat) {
    if(V(army+0x18)!=2)return 0;
    const u32 *aircraft_slot=(const u32 *)0x461d10;
    for(int i=0;i<81;i++){
        if(V(army+0x60+i*4)&&
           (aircraft_slot[i]==(u32)seat||!V(army+0x3c+aircraft_slot[i]*4)))return 1;
    }
    return 0;
}
static int hand_over_machine(u32 army,int seat,u32 machine) {
    if(seat<0||seat>=9||!machine||!V(army+0x20)||
       V(army+0x3c+seat*4)!=machine)return 0;
    if(air_needs_return(army,seat)&&!air_return(army,0,0))return 0;
    ((Release)0x416970)(machine);
    V(army+0x3c+seat*4)=0;
    --V(army+0x20);
    if(!V(machine+8)&&V(army+0x24))--V(army+0x24);
    ((Release)0x4500e6)(machine);
    return 1;
}

static u32 contract_machine(u32 *c,int model,u32 *owner,int *seat){
    return trip_machine(town(c[2]),model,owner,seat,TRAVELLING(c)?c[3]:0);
}

static int goal_ready(u32 *c){
    const Event *e=&EVENTS[ID(c)];
    const Choice *ch=chosen(c);
    if(!ch)return 0;
    if(TRAVELLING(c)){
        c[3]&=stationed(town(c[2]));
        if(!arrived(c,0))return 0;
    }
    if(!(FLAGS(c)&1)){
        for(int i=0;i<3;i++)if(V(0x46e5d8+i*4)<(u32)ch->cost[i])return 0;
        if(ch->cost_item&&!supply_army(c,ch->cost_item))return 0;
    }
    if(ch->cost_machine&&!(c[7]&DELIVERY_MACHINE_TAKEN)){
        if(e->goal==4){
            if(!plan_trip(c)||!contract_machine(c,ch->cost_machine,0,0))return 0;
        }else if(!((F2)A_FIND_MACHINE)(town(1),ch->cost_machine))return 0;
    }
    if(e->goal==1||e->goal==6){
        if((c[7]&LEGACY_FORM)&&(FLAGS(c)&(2|4)))return 1;
        return plan_trip(c)&&present_army(town(c[2]),e->goal==6);
    }
    if(e->goal==5)return facility(town(1),e->building);
    return 1;
}
static void progress(void){
    for(int i=0;i<3;i++){
        u32 *c=card(i);
        if(STATUS(c)!=2||ID(c)>=WORLD_EVENT_COUNT||!goal_ready(c))continue;
        if(EVENTS[ID(c)].goal==7){
            /* Resume the original choice UI once, on arrival, with the same seed. */
            c[0]=CONTROL(ID(c),0,1,0);
            c[7]|=ON_SITE;
            c[5]&=~OFFER_SHOWN;
        }else{
            c[0]=(c[0]&~(255u<<16))|(3u<<16);
            c[5]&=~READY_SHOWN;
        }
    }
}
static u32 resource(int i){return 0x46e5d8+i*4;}
static int army_job(u32 a,int job){int i;if(!job)return 1;for(i=0;a&&i<81;i++){u32 p=V(a+0x60+i*4);if(alive(p)&&V(p+0x38)==(u32)job&&(job==9||job==10||V(p+8)==1))return 1;}return 0;}
static int healthy_for(u32 a,const Choice *ch){return army_ok(a)&&(ch->army_type<0||V(a+0x18)==(u32)ch->army_type)&&(!ch->profile||V(a+0x18)<3)&&(ch->profile!=3||(V(a+0x18)==2&&V(a+0x20)>0));}
static int major_city(u32 t){
 u32 actor;int id;if(!t)return 0;id=V(t+4);actor=town_actor(id);
 if(id<1||id>62||!actor||country(t)<1||country(t)>11)return 0;
 if(country(t)==6&&G(11)!=10)return 0;
 if(V(actor+0x14)||(V(t+0x10)&1))return 0;
 return 1;
}
static int dancers(u32 a){int i,j,n=0;u32 seen[8];for(i=0;a&&i<81&&n<8;i++){u32 p=V(a+0x60+i*4);if(!alive(p)||V(p+0x38)!=13)continue;for(j=0;j<n;j++)if(seen[j]==p)break;if(j==n)seen[n++]=p;}return n;}
static int tour_tick(u32 parent){
 u32 config=G(82),home=(config>>2)&127,legion=(config>>9)&15,c[8],a,t,selection;int i,next=0;
 (void)parent;if(!(config&TOUR_ENABLED)||(config&3)||G(19)!=0||!world())return 0;
 memset(c,0,sizeof(c));c[3]=home;c[4]=legion;a=resolve_army(c);
 if(!army_ok(a)||V(a+0x18)!=3||!dancers(a))return 0;

 if((config&TOUR_REST_MASK)||!V(a+8))return 0;t=V(a+8);
 if(major_city(t)&&!(config&TOUR_PERFORMED)){
  u32 income;if(V(0x46e5d8)>2000000000u-164800u)return 0;
  income=((F2)A_PERFORM)(a,((F0)S_RNG)());
  if(!income)return 0;V(0x46e5d8)+=income;G(82)|=TOUR_PERFORMED|(3u<<13);return 1;
 }
 for(i=1;i<=62;i++){int id=1+((int)V(t+4)+i-1)%62;if(id!=(int)V(t+4)&&major_city(town(id))){next=id;break;}}
 if(!next)return 0;c[2]=next;selection=V(world()+0x80);
 if(!move(0,c)){V(world()+0x80)=selection;return 0;}
 V(world()+0x80)=selection;G(82)&=~TOUR_PERFORMED;return 2;
}
static void tour_menu(u32 parent){
    const char *labels[]={"민간군단 지정/자동 순회 시작","자동 순회 중지","닫기"};
    char text[240];u32 config=G(82),legion=(config>>9)&15,t,a;
    if(legion){
        u32 order[8]={0};order[3]=(config>>2)&127;order[4]=legion;
        a=resolve_army(order);
        if(army_ok(a)){
            t=V(a+8);
            FMT(text,"제%d군단 / 댄서 %d명 / %s / %s. 남은 휴식 %d일.",legion,dancers(a),
                t?town_name(V(t+4)):"이동 중",(config&TOUR_ENABLED)?"순회 중":"순회 중지",(config>>13)&65535);
        }else FMT(text,"기존 제%d군단을 찾을 수 없습니다. 주둔 도시에서 민간군단을 다시 지정하세요.",legion);
    }else FMT(text,"군단 미지정. 댄서가 있는 민간군단의 주둔 도시에서 지정하세요. 시청/정부청사는 필요하지 않습니다.");
    scene_say(parent,ART_STAGE,"민간군단 순회 공연",text);
    int ans=scene_select(parent,ART_STAGE,labels,3);
    if(ans==1){
        G(82)&=~TOUR_ENABLED;
        scene_say(parent,ART_STAGE,"순회 중지","다음 출발을 중지했습니다. 재시작하면 남은 휴식 기간이 이어집니다.");return;
    }
    if(ans!=0)return;
    int count=0;
    for(int i=1;i<=62;i++)if(major_city(town(i)))count++;
    if(count<2){message(parent,"진입 가능한 비적대 일반 도시가 두 곳 이상 필요합니다. 건물 완공 조건은 없습니다.");return;}
    t=ui_town(parent);if(!t)t=town(1);a=choose_army(parent,t,3);
    if(!army_ok(a)||!dancers(a)){message(parent,"살아 있는 댄서가 포함된 민간군단이 필요합니다. 주둔 도시 화면에서 다시 지정하세요.");return;}
    const char *confirm[]={"이 군단의 이동/공연을 자동 관리","취소"};
    FMT(text,"제%d군단 / %s / 댄서 %d명. 비적대 도시에서 공연해 수입을 얻고 3일 휴식 후 다음 도시로 이동합니다.",
        V(a+0x14),town_name(V(t+4)),dancers(a));
    scene_say(parent,ART_STAGE,"순회 편성 확인",text);
    if(scene_select(parent,ART_STAGE,confirm,2)!=0)return;
    u32 unit=((V(V(a+4)+4)&127)<<2)|((V(a+0x14)&15)<<9);
    /* The rest is shared, so swapping legions cannot repeat a paid show. */
    u32 keep=TOUR_REST_MASK|((G(82)&((127u<<2)|(15u<<9)))==unit?TOUR_PERFORMED:0);
    G(82)=(G(82)&(keep|AUTO_BUSY|3))|TOUR_ENABLED|unit;
    tour_tick(parent);
    scene_say(parent,ART_STAGE,"순회 시작","F8 상황판의 자동 공연(D)에서 위치와 남은 휴식 일수를 확인할 수 있습니다.");
}
static int claim(u32 parent,int slot){
 u32 *c=card(slot),home=town(1),a;const Event *e;const Choice *ch;int i,n,level,next,r,returned_air=0;
 if(!c||STATUS(c)!=3||ID(c)>=WORLD_EVENT_COUNT)return 0;e=&EVENTS[ID(c)];ch=chosen(c);if(!ch)return 0;
 if(!(FLAGS(c)&1)){if(!goal_ready(c)){
  /* Nothing was paid yet, so the goal simply reopens. */
  c[0]=(c[0]&~(255u<<16))|(2u<<16);c[5]&=~READY_SHOWN;c[6]=0;
  message(parent,"납품할 자원·물품이나 군단이 목표 도시를 떠나 정산하지 못했습니다. 의뢰는 진행 중으로 돌아가며, 다시 갖추면 정산합니다.");return 0;
 }if(ch->cost_item){u32 donor=supply_army(c,ch->cost_item);if(!donor||!((F2)A_TAKE_ITEM)(donor,ch->cost_item))return 0;}for(i=0;i<3;i++)V(resource(i))-=(u32)ch->cost[i];c[0]|=1u<<24;}

 if(ch->cost_machine&&!(c[7]&DELIVERY_MACHINE_TAKEN)){
  if(e->goal==4){
   u32 carrier=0,m;int seat=-1;
   m=contract_machine(c,ch->cost_machine,&carrier,&seat);
   if(!m||!hand_over_machine(carrier,seat,m)){
    /* Only the machine is owed: let the quest reopen if the carrier leaves. */
    if(!ch->cost_item&&!ch->cost[0]&&!ch->cost[1]&&!ch->cost[2])c[0]&=~(1u<<24);
    return 0;
   }
   returned_air=V(carrier+8)==home;
  }else if(!home||!((F2)A_TAKE_MACHINE)(home,ch->cost_machine)){message(parent,"포룸 정비창에 납품 가능한 정상 미배치 장비가 없습니다. 준비한 뒤 정산하세요. 탑승/수리 중인 장비는 납품하지 않습니다.");return 0;}
  c[7]|=DELIVERY_MACHINE_TAKEN|STAGE_REWARDED;
 }
 /* Preserve the agreed gold when a full depot or treasury delays settlement. */
 if(!(FLAGS(c)&8)&&!(c[7]&SEASON_RATE_SET)){
    if(quest_gold(e,ch)>(u32)ch->reward[0])c[7]|=SEASON_DOUBLE;
    c[7]|=SEASON_RATE_SET;
 }
 for(i=0;i<3;i++)if(!(FLAGS(c)&(8u<<i))){u32 amount=i?ch->reward[i]:card_gold(c,ch),old=V(resource(i));if(old>2000000000u||amount>2000000000u-old){message(parent,"자원 보관 상한 때문에 보상이 대기 중입니다. 자원을 사용한 뒤 다시 받으세요.");return 0;}V(resource(i))=old+amount;if(amount)c[7]|=STAGE_REWARDED;c[0]|=(8u<<i)<<24;}
 a=resolve_army(c);n=(c[7]>>20)&3;
 if(ch->item){while(n<ch->item_count){if(!give_item_any(a,ch->item)){message(parent,"아군 군단의 예비 물품 가방에 빈칸이 필요합니다. 공간이 생기면 다음 날 자동 정산합니다.");return 0;}n++;c[7]|=STAGE_REWARDED;c[7]=(c[7]&~(3u<<20))|((u32)n<<20);}}
 if(ch->hire_class){if(!home)return 0;level=1;{u32 p=V(home+0xf4);if(p&&alive(p)){u32 training=V(p+0x48);if(training>82)training=82;if(training>1)level=1+(training-1)/3;}}while(n<ch->hire_count){if(((F3)A_HIRE)(home,ch->hire_class,level)!=1){message(parent,"포룸의 병과 해금 또는 대기 인원 여유를 확인하세요. 남은 인원은 보상 대기로 유지됩니다.");return 0;}n++;c[7]|=STAGE_REWARDED;c[7]=(c[7]&~(3u<<20))|((u32)n<<20);}}
 if(ch->machine&&!(FLAGS(c)&64)){if(!home||((F2)A_GIVE_MACHINE)(home,ch->machine)!=1){message(parent,"포룸 정비창에 장비를 보관할 수 없습니다. 공간을 만든 뒤 다시 받으세요.");return 0;}c[0]|=64u<<24;c[7]|=STAGE_REWARDED;}
 scene_say(parent,ch->cost_machine||ch->cost_item?ART_HANDOVER:ART_REWARD,e->title,ch->result);
 if(returned_air)message(parent,"기체를 인계한 항공군단은 포룸으로 귀환했습니다.");
 if(c[7]&SEASON_DOUBLE){
    char receipt[130];
    FMT(receipt,"기본 보수 %d겔더와 행사 수당 %d겔더를 합쳐 총 %d겔더를 지급했습니다.",ch->reward[0],ch->reward[0],2u*ch->reward[0]);
    scene_say(parent,ART_REWARD,"행사 정산",receipt);
 }
 if(ch->hire_class||ch->machine){
    const char *arrival=ch->hire_class&&ch->machine?"인원은 포룸 대기 명단에, 장비는 정비창에 인계했습니다.":
        ch->machine?"장비를 포룸 정비창에 인계했습니다.":"인원을 포룸 대기 명단에 인계했습니다.";
    scene_say(parent,ch->machine?1:ART_GARRISON,"포룸 도착",arrival);
 }
 r=region(town(c[1]));if(r>=0){if(ID(c)==18||ID(c)==19||ID(c)==23)G(83)|=1u<<((ID(c)==18?0:ID(c)==19?10:20)+r);if(ID(c)==17)G(84)|=1u<<(20+r);if(ID(c)>=6&&ID(c)<=11){G(84)|=1u<<(8+r);G(87)|=2u<<(r*3);}if(ID(c)==3)G(87)|=1u<<(r*3);if(FLAGS(c)&2)G(87)|=4u<<(r*3);}
 if(ID(c)==21)G(84)|=1u<<((c[7]>>10)&3);
 ((F2)S_FINISH)(slot,e->repeat_days);return 1;
}
static int settle(u32 parent,int slot){
    u32 *c=card(slot);
    int paid=claim(parent,slot);
    if(!paid&&c&&STATUS(c)==3){c[5]|=READY_SHOWN;c[6]=now()+1;}
    return paid;
}
/* QUEST_ENCOUNTERS */
static int accept(u32 parent,int slot,int idx){u32 *c=card(slot);const Event *e;(void)idx;if(!c||STATUS(c)!=1||ID(c)>=WORLD_EVENT_COUNT)return 0;e=&EVENTS[ID(c)];
    if(e->goal==7&&(c[7]&ON_SITE)){
        int outcome=encounter_choose(parent,c);
        if(outcome<0||outcome>=e->stages[0].count)return 0;
        c[0]=CONTROL(ID(c),0,3,0);
        c[7]=SIMPLE_FORM|((u32)outcome<<24);
        return settle(parent,slot);
    }
    int travel=e->goal!=5||facility(town(1),e->building);
    if(travel&&!plan_trip(c)){
        message(parent,"현재 방문 가능한 도시가 없습니다. 나중에 다시 확인하세요.");
        return 0;
    }
    if(!travel)c[2]=0;
    c[0]=CONTROL(ID(c),0,2,0);
    c[3]=travel?stationed(town(c[2])):0;
    c[4]=0;c[5]=now()|OFFER_SHOWN;c[6]=0;
    c[7]=SIMPLE_FORM|(travel?FIELD_TRIP:0)|(e->goal==7?(c[7]&0x3ffffu):0);
    return 1;
}
static int catalog_group(const Event *e){
    if(e->goal==1||e->goal==6)return 1;
    if(e->goal==5)return 3;
    if(e->goal==7)return 4;
    return 2;
}
static void catalog(u32 parent){
    const char *groups[]={"전체 의뢰","방문/점령","교역/납품","건설/연구","현장 선택"};
    const int scenes[]={4,ART_ROUTE,ART_HANDOVER,ART_RESEARCH,4};
    const char *nav[]={"이전 페이지","목표별로 찾기","연간 행사표 / 이번 달 혜택","목록으로"};
    int group=0,base=0;
    for(;;){
        int ids[WORLD_EVENT_COUNT],count=0;
        for(int id=0;id<WORLD_EVENT_COUNT;id++)if(!group||catalog_group(&EVENTS[id])==group)ids[count++]=id;
        const char *labels[5];char rows[2][100],next[80],buf[240];
        for(int step=0;step<2;step++){
            if(base+step>=count){labels[step]="목록 끝";continue;}
            int id=ids[base+step];
            FMT(rows[step],"%s %s [%s]",EVENTS[id].key,EVENTS[id].title,done(id)?"완료":"미완료");labels[step]=rows[step];
        }
        FMT(next,"다음 / %s %d/%d",groups[group],base/2+1,(count+1)/2);
        labels[2]="이전/목표별 찾기/행사표";labels[3]=next;labels[4]="목록 닫기";
        int ans=scene_select(parent,scenes[group],labels,5);
        if(ans<0||ans>=4)return;
        if(ans==2){
            int choice=scene_select(parent,scenes[group],nav,4);
            if(choice==0)base=base>=2?base-2:count?(count-1)/2*2:0;
            if(choice==1){int selected=scene_select(parent,4,groups,5);if(selected>=0&&selected<5){group=selected;base=0;}}
            if(choice==2)show_calendar(parent,1);
            continue;
        }
        if(ans==3){base=base+2<count?base+2:0;continue;}
        if(base+ans>=count)continue;
        int id=ids[base+ans];const Event *e=&EVENTS[id];int scene=quest_intro_scene(e);
        scene_say(parent,scene,e->title,e->stages[0].text);
        if(e->goal==7){
            for(int j=0;j<e->stages[0].count;j++)scene_say(parent,ART_REWARD,"선택에 따른 보상",e->stages[0].choices[j].label);
            scene_say(parent,5,"다시 만나는 시기","정산 후 90일이 지나면 새 소식으로 다시 등장할 수 있습니다.");continue;
        }
        quest_terms(buf,e,&e->stages[0].choices[0]);scene_say(parent,ART_REWARD,"목표와 보상",buf);
        if(e->repeat_days)FMT(buf,"한 가지 목표를 달성하면 자동 완료합니다. 완료 후 %d일 뒤 다시 제안될 수 있습니다. 최초 완료 기록 %d/%d종.",e->repeat_days,total(),WORLD_EVENT_COUNT);
        else FMT(buf,"한 가지 목표를 달성하면 자동 완료하는 일회성 의뢰입니다. 최초 완료 기록 %d/%d종.",total(),WORLD_EVENT_COUNT);
        scene_say(parent,scene,e->title,buf);
    }
}
static const char *quest_building(int id){return id==6?"창고":id==17?"연구소":id==7?"차량공장":id==19?"정비창":"시설";}
static const char *quest_item(int id){return id==1?"5mm 권총":id==53?"구급상자":"예비 물품";}
static const char *quest_machine(int id){return id==6?"고블린MK2":id==1?"드래곤MK2":"일반 장비";}
static void quest_row(u32 *c,char *text){const Event *e;const Choice *ch;char goal[48],reward[48];int i,remaining;if(!c||!STATUS(c)||ID(c)>=WORLD_EVENT_COUNT){FMT(text,"빈 의뢰 칸 / 새 소식 대기");return;}e=&EVENTS[ID(c)];ch=chosen(c);if(!ch){FMT(text,"진행 기록 확인 필요");return;}if(e->goal==7&&STATUS(c)==1){FMT(text,"현장 %s %s",e->key,(c[7]&ON_SITE)?"도착 / 응답하기":e->title);return;}if(e->goal==7&&STATUS(c)==2){FMT(text,"현장 %s %s 방문",e->key,town_name(c[2]));return;}if(e->goal==7)FMT(goal,"선택");else if(e->goal==1)FMT(goal,"방문");else if(e->goal==6)FMT(goal,"점령");else if(e->goal==5)FMT(goal,"%s",TRAVELLING(c)?"포룸 귀환":quest_building(e->building));else if(ch->cost_machine)FMT(goal,"%s",quest_machine(ch->cost_machine));else if(ch->cost_item)FMT(goal,"물품%d개",ch->cost_count);else{for(i=0;i<3&&!ch->cost[i];i++);if(i<3)FMT(goal,"%s%d",i==0?"금":i==1?"철":"석유",ch->cost[i]);else FMT(goal,"준비");}for(i=0;i<3;i++)if(ch->reward[i]&&!(STATUS(c)==3&&(FLAGS(c)&(8u<<i))))break;if(i<3)FMT(reward,"+%s%d",i==0?"금":i==1?"철":"석유",i?ch->reward[i]:card_gold(c,ch));else if(ch->machine&&!(FLAGS(c)&64))FMT(reward,"+장비1");else if(ch->item&&(remaining=ch->item_count-((c[7]>>20)&3))>0)FMT(reward,"+물품%d",remaining);else if(ch->hire_class&&(remaining=ch->hire_count-((c[7]>>20)&3))>0)FMT(reward,"+병력%d",remaining);else FMT(reward,"완료");const char *where=TRAVELLING(c)&&STATUS(c)==2&&c[2]?town_name(c[2]):e->key;
    FMT(text,"%s %s %s %s",STATUS(c)==1?"수락":STATUS(c)==2?"진행":"정산",where,goal,reward);}
static void quest_progress(u32 parent,u32 *c){
    const Event *e=&EVENTS[ID(c)];
    const Choice *ch=chosen(c);
    char text[200];
    if(!ch)return;
    if(STATUS(c)==3){
        message(parent,"목표 완료 / 미지급 보상을 자동 정산합니다. 이미 지급한 보상은 다시 지급하지 않습니다.");
        return;
    }
    int offer=STATUS(c)==1;
    if(offer&&!plan_trip(c)){message(parent,"아직 방문 가능한 도시가 없습니다.");return;}
    int travel=offer||TRAVELLING(c);
    if(e->goal==5){
        int built=facility(town(1),e->building);
        travel=offer?built:travel;
        FMT(text,"포룸 %s / %s. %s",quest_building(e->building),built?"완공":"미완공",
            travel?"수락 후 군단이 포룸에 귀환하면 인계합니다.":"완공하면 자동으로 완료합니다.");
        scene_say(parent,ART_RESEARCH,"시설 인계",text);
    }else if(travel||e->goal==1||e->goal==6){
        if(!c[2])plan_trip(c);
        const char *instruction=e->goal==6?"도시를 확보하고 전투 군단을 주둔시키세요.":
            e->goal==7?"도착하면 현장에서 대화와 선택이 열립니다.":
            e->goal==2?"군단이 도착하면 공통 재고에서 한 번만 납품합니다.":
            e->goal==3?"군단 가방에 예비 물품을 싣고 도착하세요.":
            e->goal==4?"장비를 배치한 군단을 보내세요.":"아군 군단을 보내세요.";
        FMT(text,"목표 도시 %s / %s",town_name(c[2]),instruction);
        scene_say(parent,e->goal==6?ART_GARRISON:ART_ROUTE,"목표 진행",text);
    }
    if(travel&&(offer?stationed(town(c[2])):c[3]))
        scene_say(parent,ART_ROUTE,"방문 조건","기존 주둔군은 출발 후 돌아와야 합니다. 다른 군단을 보내도 됩니다.");
    if(!(FLAGS(c)&1)){
        for(int i=0;i<3;i++)if(ch->cost[i]){
            u32 have=V(resource(i)),need=ch->cost[i];
            FMT(text,"%s %d/%d / 부족 %d",i==0?"금":i==1?"철":"석유",have,need,have<need?need-have:0);
            scene_say(parent,ART_HANDOVER,"납품 준비",text);
        }
        if(ch->cost_item){
            int prepared=supply_army(c,ch->cost_item)!=0;
            FMT(text,"예비 %s %d/%d. %s",quest_item(ch->cost_item),prepared?ch->cost_count:0,ch->cost_count,
                offer&&travel?"아군 전체 보유 기준입니다. 도착할 군단의 가방에 넣어 오세요.":travel?"도착한 군단의 가방에서만 인계합니다. 장착품은 제외합니다.":"아군 어느 군단의 가방이든 인정합니다. 장착품은 제외합니다.");
            scene_say(parent,ART_HANDOVER,"납품 준비",text);
        }
    }else message(parent,"이 의뢰의 비용은 이미 처리했습니다. 다시 차감하지 않습니다.");
    if(ch->cost_machine&&e->goal==4){
    FMT(text,"포룸에서 완전 수리한 %s를 군단에 배치한 뒤 %s에 주둔시키세요. 해당 기체를 인계하면 자동으로 정산합니다.",
        quest_machine(ch->cost_machine),town_name(c[2]));
    scene_say(parent,ART_HANDOVER,"장비 운송",text);
 }else if(ch->cost_machine){int prepared=(c[7]&DELIVERY_MACHINE_TAKEN)||((F2)A_FIND_MACHINE)(town(1),ch->cost_machine);FMT(text,"포룸 정비창 %s %d/1. 배치/승무원을 해제하고 수리를 완료한 예비 장비 1대가 필요합니다.",quest_machine(ch->cost_machine),prepared?1:0);scene_say(parent,ART_HANDOVER,"납품 준비",text);}if(c[7]&LEGACY_FORM)message(parent,"이전 버전에서 진행한 의뢰입니다. 기존 비용/선택 보상을 유지하며 현재 목표 하나만 마치면 됩니다.");}
static int quest_movable(u32 a,int military){return army_ok(a)&&V(a+4)&&(!military||V(a+0x18)!=3);}
static int quest_add_army(u32 *list,int count,u32 a,int military){int i;if(!quest_movable(a,military)||count>=9)return count;for(i=0;i<count;i++)if(list[i]==a)return count;list[count]=a;return count+1;}
static int order_city_move(u32 parent,int target,int military,int contract,u32 selected){
    u32 list[9],w=world(),order[8]={0},a=0;int n=0;
    const char *labels[5],*confirm[]={"이 군단을 이동","취소"};int per=4;char rows[4][92],text[180];
    if(!w||!town_actor(target))return 0;
    if(selected)n=quest_add_army(list,n,selected,military);
    for(int i=0;!selected&&i<100&&n<9;i++){
        u32 actor=V(w+0xac+i*4);
        if(actor)n=quest_add_army(list,n,V(actor+0x808),military);
        actor=V(w+0x23c+i*4);u32 t=actor?V(actor+0x7c):0;
        for(int j=0;t&&j<15&&n<9;j++)n=quest_add_army(list,n,V(t+0x50654+j*4),military);
    }
    if(!n){message(parent,military?"이동 가능한 아군 전투 군단이 없습니다.":"이동 가능한 아군 군단이 없습니다.");return 0;}
    if(n==1)a=list[0];
    if(n>4)per=3;
    for(int base=0;!a;){
        int count=n-base>per?per:n-base;
        for(int i=0;i<count;i++){u32 unit=list[base+i];FMT(rows[i],"제%d군단 / %s",V(unit+0x14),V(unit+8)?town_name(V(V(unit+8)+4)):"이동 중");labels[i]=rows[i];}
        int rowsn=count;if(n>4)labels[rowsn++]="다른 군단";labels[rowsn++]="취소";
        int choice=scene_select(parent,ART_ROUTE,labels,rowsn);
        if(choice<0||choice>=rowsn-1)return 0;
        if(choice<count)a=list[base+choice];
        else base=base+count<n?base+count:0;
    }
    if(V(a+8)==town(target)){message(parent,"이 군단은 이미 목표 도시에 주둔하고 있습니다.");return 1;}
    FMT(text,"제%d군단 -> %s. %s",V(a+0x14),town_name(target),contract?"의뢰는 이 군단에 묶이지 않습니다.":"이동 중인 군단은 목적지를 변경합니다.");
    scene_say(parent,ART_ROUTE,"이동 명령",text);
    if(scene_select(parent,ART_ROUTE,confirm,2)!=0)return 0;
    order[2]=target;order[3]=V(V(a+4)+4);order[4]=V(a+0x14);
    if(!move(parent,order)){message(parent,"현재 상태에서는 출격할 수 없습니다.");return 0;}
    message(parent,"이동 명령을 내렸습니다.");return 1;
}
static int quest_move(u32 parent,u32 *c){return order_city_move(parent,c[2],EVENTS[ID(c)].goal==6,1,0);}
enum { FIELD_ALL, FIELD_FRIENDLY, FIELD_AIRPORT, FIELD_TRADE, FIELD_CONTRACT, FIELD_OTHER };
static void field_notebook(u32 parent);
static void field_save_board(u32 parent);
/* Return -1 for the stock amount control, including when the menu is dismissed. */
EXPORT int SC we_repayment(u32 parent,int maximum){
    if(!parent||maximum<1000)return -1;
    const char *labels[5];char rows[3][68];int amounts[3],count=0;
    labels[0]="직접 조정 / 숫자키 천 겔더 단위";
    for(int fraction=1;fraction<=4;fraction*=2){
        int value=fraction==4?maximum:(maximum/(4/fraction)/1000)*1000;
        if(value<1000||(count&&amounts[count-1]==value))continue;
        FMT(rows[count],"%s / %d겔더",fraction==4?"전액":fraction==2?"절반":"4분의 1",value);
        amounts[count]=value;labels[count+1]=rows[count];count++;
    }
    int choice=scene_select(parent,ART_TRADE,labels,count+1);
    return choice>=1&&choice<=count?amounts[choice-1]:-1;
}
/* Only the month-end instance receives WM_CHAR. The amount and slider share
   the original control value, so keyboard and mouse can be freely mixed. */
EXPORT int SC we_repayment_digit(u32 dialog,u32 key){
    if(key!=8&&(key<'0'||key>'9'))return 0;
    if(!dialog||!V(dialog+0x50)||!V(dialog+0x54)||V(dialog+0x60)!=1000)return 0;
    u32 units=V(dialog+0x64)/1000u,limit=V(dialog+0x5c)/1000u;
    if(key==8)units/=10;
    else {units=units*10+(key-'0');if(units>limit)units=limit;}
    u32 value=units*1000;char label[20];
    V(dialog+0x64)=value;
    ((T1)0x40f320)(V(dialog+0x54),value);
    FMT(label,"%d",value);
    ((T1)0x40e790)(V(dialog+0x50),PTR(label));
    return 1;
}
static int field_pick_city(u32 parent,int filter);
static int quest_abandon(u32 parent,int slot){u32 *c=card(slot);const char *confirm[]={"이 의뢰 포기","계속 진행"};if(!c||STATUS(c)!=2||!(c[7]&SIMPLE_FORM)||(c[7]&(LEGACY_FORM|STAGE_REWARDED))||(FLAGS(c)&1)){message(parent,"이미 비용/보상을 처리했거나 이전 버전에서 진행한 의뢰는 포기할 수 없습니다. 남은 목표와 보상은 유지합니다.");return 0;}message(parent,"아직 납품 비용을 지급하지 않은 의뢰입니다. 포기해도 인원/자원/완료 기록은 바뀌지 않습니다.");if(scene_select(parent,4,confirm,2)!=0)return 0;return ((F1)S_CLEAR)(slot);}
static int detail(u32 parent,int slot){u32 *c=card(slot);const Event *e;const Choice *ch;const char *offer_labels[]={"이 목표 수락","나중에","소식 거절"};const char *travel_labels[]={"목표 도시로 이동","의뢰 포기","닫기"};const char *wait_labels[]={"의뢰 포기","닫기"};int ans;if(!c||!STATUS(c)||ID(c)>=WORLD_EVENT_COUNT)return 0;e=&EVENTS[ID(c)];ch=chosen(c);if(!ch)return 0;c[5]|=STATUS(c)==1?OFFER_SHOWN:READY_SHOWN;
    if(STATUS(c)==1)scene_say(parent,quest_intro_scene(e),e->title,e->stages[0].text);
    if(e->goal==7&&STATUS(c)==1&&(c[7]&ON_SITE)){
        const char *act[]={"현장에 응답","나중에","소식 거절"};
        ans=scene_select(parent,quest_intro_scene(e),act,3);
        if(ans==0)return accept(parent,slot,0);
        if(ans==2)((F1)S_CLEAR)(slot);
        return 0;
    }
    quest_progress(parent,c);if(STATUS(c)!=3&&e->goal!=7){char terms[240];quest_terms(terms,e,ch);scene_say(parent,quest_intro_scene(e),"목표와 보상",terms);}if(STATUS(c)==1){ans=scene_select(parent,quest_intro_scene(e),offer_labels,3);if(ans==0)return accept(parent,slot,0);if(ans==2){if(c[7]&STAGE_REWARDED)message(parent,"앞 단계 보상을 지급한 의뢰는 거절할 수 없습니다. 기존 진행을 유지합니다.");else ((F1)S_CLEAR)(slot);}return 0;}if(STATUS(c)==3)return settle(parent,slot);if(TRAVELLING(c)||e->goal==1||e->goal==6){ans=scene_select(parent,ART_ROUTE,travel_labels,3);if(ans==0)return quest_move(parent,c);if(ans==1)quest_abandon(parent,slot);}else{ans=scene_select(parent,quest_intro_scene(e),wait_labels,2);if(ans==0)quest_abandon(parent,slot);}return 0;}
EXPORT void SC we_tick(u32 parent){
 int i,j,id,origin,start,pass;u32 *c,active_goals=0;if(!parent||(V(parent)!=0x462738&&V(parent)!=0x461954)||!world()||G(19)!=0)return;
 sync();expedition_battle_result();if(expedition_battle_active())return;battle_result();if((G(82)&3)&&!G(81))G(82)&=~3u;progress();tour_tick(parent);expedition_tick();records_tick(parent);
 for(i=0;i<3;i++){c=card(i);if(STATUS(c)==3&&(c[5]&READY_SHOWN)&&c[6]&&now()>=c[6]){c[5]&=~READY_SHOWN;c[6]=0;}}
 if(now()<V(S_NEXT_OFFER))return;for(i=0;i<3;i++)if(STATUS(card(i))==0)break;if(i==3)return;
 start=((F0)S_RNG)()%WORLD_EVENT_COUNT;
for(j=0;j<3;j++){c=card(j);if(STATUS(c)&&ID(c)<WORLD_EVENT_COUNT)active_goals|=1u<<EVENTS[ID(c)].goal;}
/* Fill the ledger with different activities first. A scarce goal may still repeat. */
for(pass=0;pass<2;pass++)for(j=0;j<WORLD_EVENT_COUNT;j++){
    id=(start+j)%WORLD_EVENT_COUNT;
    const Event *e=&EVENTS[id];
    int same=(active_goals&(1u<<e->goal))!=0;
    if(same!=pass||duplicate(id)||!((F3)S_CAN_OFFER)(id,e->repeat_days,is_combat(e)))continue;
    origin=origin_for(e);if(!origin)continue;
    c=card(i);memset(c,0,32);c[0]=CONTROL(id,0,1,is_combat(e)?128:0);c[1]=origin;c[7]=SIMPLE_FORM;
    if(!plan_trip(c)){((F1)S_CLEAR)(i);continue;}
    if(id==38||id==39)c[7]|=1+((F0)S_RNG)()%60000u;
    ((F1)S_SCHEDULE)(now()+7+((F0)S_RNG)()%4);return;
}
((F1)S_SCHEDULE)(now()+1);
}
static u32 world_contract_menu(u32 parent){
 const char *labels[5];char rows[3][120];int ans,i;
 we_tick(parent);
 for(;;){char summary[2][80];int active=0;for(i=0;i<3;i++){u32 *c=card(i);quest_row(c,rows[i]);if(STATUS(c)&&ID(c)<WORLD_EVENT_COUNT)active++;labels[i]=rows[i];}FMT(summary[0],"전체 %d종/행사표 / 완료 %d종",WORLD_EVENT_COUNT,total());FMT(summary[1],"닫기 / 의뢰 %d/3",active);labels[3]=summary[0];labels[4]=summary[1];ans=scene_select(parent,4,labels,5);if(ans<0||ans==4)return 1;if(ans==3){catalog(parent);continue;}if(ans>=0&&ans<3&&detail(parent,ans)==2)return 1;}
}
static void field_guide(u32 parent);
static u32 router(u32 parent){
 char board[72];int pending=0,active=0,ready=0;
 const char *route[]={"본편 사건 / 진행과 조건",board,parent&&V(parent)==0x461954&&V(parent+0x38)?"도시·선박 찾기 / 공연 · 행사 · 저장":"도시 찾기 / 공연 · 행사 · 저장","해외 파견 / 유적 · 설계도","다음 목표 / 제국 · 포로 · 연구"};int ans;
 if(!parent||(V(parent)!=0x462738&&V(parent)!=0x461954))return 1;
 for(int i=0;i<3;i++){
        u32 *c=card(i);
        if(!c||ID(c)>=WORLD_EVENT_COUNT)continue;
        if(STATUS(c)==2||(STATUS(c)==1&&(c[7]&ON_SITE)))active++;
        else if(STATUS(c)==1)pending++;
        if(STATUS(c)==3)ready++;
    }
    FMT(board,"전역 의뢰 / 소식 %d · 진행 %d · 정산 %d",pending,active,ready);
    ans=scene_select(parent,ART_LOGBOOK,route,5);
if(ans==4){
if(G(19)||G(81)||(G(82)&3)||V(0x4880e0)||expedition_battle_active()){message(parent,"본편 대화와 전투가 끝난 뒤 목표를 확인하세요.");return 1;}
field_guide(parent);return 1;
}
 if(ans==0)return 0;
 if(ans==2){
    const char *tools[]={V(parent)==0x461954&&V(parent+0x38)?"도시/주둔군/선박 찾기":"도시/주둔군 찾기","민간군단 자동 공연","연간 행사표","저장/불러오기","닫기"};
    if(G(19)!=0){message(parent,"본편 대화가 끝난 뒤 작전 수첩을 여세요.");return 1;}
    switch(scene_select(parent,ART_ROUTE,tools,5)){
    case 0: field_notebook(parent);break;
    case 1: sync();tour_menu(parent);break;
    case 2: show_calendar(parent,1);break;
    case 3: field_save_board(parent);break;
    }
    return 1;
 }
 if(ans==3){
    if(G(19)!=0){message(parent,"본편 대화가 종료된 뒤 파견 장부를 열어 주세요.");return 1;}
    sync();return expedition_menu(parent);
 }
 if(ans!=1)return 1;
 if(G(19)!=0){message(parent,"본편 이벤트 진행 중입니다. 종료한 뒤 전역 소식을 확인하세요.");return 1;}
 return world_contract_menu(parent);
}
EXPORT u32 SC we_test_accept(u32 parent,u32 slot,u32 choice){sync();return accept(parent,slot,choice);}
EXPORT u32 SC we_test_claim(u32 parent,u32 slot){sync();return settle(parent,slot);}
EXPORT void SC we_test_progress(void){expedition_battle_result();battle_result();progress();}
EXPORT u32 SC we_test_prerequisite(u32 id,u32 townid){if(id>=WORLD_EVENT_COUNT)return 0;sync();return acceptable_town(&EVENTS[id],town(townid));}

EXPORT u32 SC we_test_tour(u32 parent){sync();return tour_tick(parent);}

EXPORT u32 SC we_router(u32 parent){
 u32 result;if(!parent||(V(parent)!=0x462738&&V(parent)!=0x461954)||!world())return 1;
 if(V(S_BASE)!=S_MAGIC)sync();if((G(82)&AUTO_BUSY)||expedition_battle_active())return 1;G(82)|=AUTO_BUSY;
 result=router(parent);G(82)&=~AUTO_BUSY;return result;
}
/* The toolbar consumes this frame after opening native dialogue or a battle. */
EXPORT u32 SC we_present(u32 parent){
 int pass,i,shown=0;
 if(!parent||(V(parent)!=0x462738&&V(parent)!=0x461954)||!world()||G(19)||V(0x4880e0))return 0;
 if(V(S_BASE)==S_MAGIC&&(G(82)&AUTO_BUSY))return 1;
 we_tick(parent);if(expedition_battle_active())return 1;G(82)|=AUTO_BUSY;
 for(pass=0;pass<2&&!shown;pass++)for(i=0;i<3&&!shown;i++){
    u32 *c=card(i);
    int type=pass==0?3:1;
    u32 seen=type==3?READY_SHOWN:OFFER_SHOWN;
    if(!c||STATUS(c)!=(u32)type||ID(c)>=WORLD_EVENT_COUNT||(c[5]&seen))continue;
    const Event *e=&EVENTS[ID(c)];
    if(!e->early&&G(11)!=10)continue;
    c[5]|=seen;shown=1;
    if(type==3){settle(parent,i);continue;}
    char intro[360],terms[240];
    const char *read[]={"지금 이야기 듣기","나중에 확인 / F8에 보관"};
    quest_terms(terms,e,&e->stages[0].choices[0]);
    const char *goal=e->goal==7?((c[7]&ON_SITE)?"현장에 도착했습니다. 지금 응답하거나 의뢰 장부에서 이어가세요.":"군단이 현장에 도착하면 선택에 따라 보상이 달라집니다."):terms;
    if(c[2]&&e->goal!=5)FMT(intro,"목표 도시 %s / %s",town_name(c[2]),goal);
    else FMT(intro,"%s에서 온 소식. %s",town_name(c[1]),goal);
    scene_say(parent,quest_intro_scene(e),e->title,intro);
    if(scene_select(parent,quest_intro_scene(e),read,2)==0)detail(parent,i);
}
G(82)&=~AUTO_BUSY;return shown;
}

/* Per-window transient state never enters a save; no modal UI runs from draw/update. */
typedef struct {u32 parent,generation,queued,handling,armed_at;} NoticeQueue;
typedef struct {F2 get;F3 set;F2 remove;F4 post;F0 ticks;} NoticeApi;
#define NOTICE_MESSAGE 0x86e0u
#define MAIN_HWND V(0x476fe8)
#define NOTICE_KEY "SteelEmpireRework.NoticeQueue.0113"
#define LOADING_KEY "SteelEmpireRework.NoticeLoading.0113"
#define TRAINING_KEY "SteelEmpireRework.TrainingCompleted.0121"
static int notice_api(NoticeApi *api){
 u32 user=((F1)V(0x460060))(PTR("user32.dll")),kernel=((F1)V(0x460060))(PTR("kernel32.dll"));
 if(!user||!kernel)return 0;
 api->get=(F2)((F2)V(0x460100))(user,PTR("GetPropA"));
 api->set=(F3)((F2)V(0x460100))(user,PTR("SetPropA"));
 api->remove=(F2)((F2)V(0x460100))(user,PTR("RemovePropA"));
 api->post=(F4)((F2)V(0x460100))(user,PTR("PostMessageA"));
 api->ticks=(F0)((F2)V(0x460100))(kernel,PTR("GetTickCount"));
 return api->get&&api->set&&api->remove&&api->post&&api->ticks;
}
static NoticeQueue *notice_state(NoticeApi *api,u32 hwnd,int create){
 NoticeQueue *s=(NoticeQueue *)api->get(hwnd,PTR(NOTICE_KEY));
 if(!s&&create){s=(NoticeQueue *)((Allocate)0x450452)(sizeof(NoticeQueue));if(!s)return 0;memset(s,0,sizeof(*s));s->armed_at=api->ticks();if(!api->set(hwnd,PTR(NOTICE_KEY),PTR(s))){((Release)0x4500e6)(PTR(s));return 0;}}
 return s;
}
static int notice_parent(u32 parent){
 u32 controller=V(0x48cc1c);
 if(!controller||V(controller+4)!=3||V(controller+0x10)!=parent)return 0;
 if(!parent||(V(parent)!=0x462738&&V(parent)!=0x461954))return 0;
 return world()&&!G(19)&&!V(0x4880e0);
}
static void notice_reset(NoticeQueue *s,NoticeApi *api){if(s){s->generation++;s->parent=0;s->queued=0;s->armed_at=api->ticks();}}
EXPORT void SC we_training_done(u32 t){NoticeApi api;u32 hwnd=MAIN_HWND,n;if(!t||(V(t+0x10)&1))return;if(!hwnd||!notice_api(&api)||api.get(hwnd,PTR(LOADING_KEY)))return;n=api.get(hwnd,PTR(TRAINING_KEY));if(n<10000)api.set(hwnd,PTR(TRAINING_KEY),n+1);}
EXPORT void SC we_load_begin(void){NoticeApi api;NoticeQueue *s;u32 hwnd=MAIN_HWND;if(!hwnd||!notice_api(&api))return;api.set(hwnd,PTR(LOADING_KEY),1);api.remove(hwnd,PTR(TRAINING_KEY));s=notice_state(&api,hwnd,0);notice_reset(s,&api);}
EXPORT void SC we_load_end(void){NoticeApi api;u32 hwnd=MAIN_HWND;if(V(S_BASE)==S_MAGIC)G(82)&=~AUTO_BUSY;if(!hwnd||!notice_api(&api))return;api.remove(hwnd,PTR(LOADING_KEY));api.remove(hwnd,PTR(TRAINING_KEY));notice_reset(notice_state(&api,hwnd,0),&api);}
EXPORT void SC we_window_close(u32 hwnd){NoticeApi api;NoticeQueue *s;if(!notice_api(&api))return;expedition_close(hwnd);s=(NoticeQueue *)api.remove(hwnd,PTR(NOTICE_KEY));api.remove(hwnd,PTR(LOADING_KEY));api.remove(hwnd,PTR(TRAINING_KEY));if(s)((Release)0x4500e6)(PTR(s));}
EXPORT u32 SC we_idle(u32 parent){
 NoticeApi api;NoticeQueue *s;u32 hwnd=MAIN_HWND,ticks;int i,pending=0;
 if(!hwnd||!notice_parent(parent)||!notice_api(&api)||api.get(hwnd,PTR(LOADING_KEY)))return 0;
 s=notice_state(&api,hwnd,1);if(!s)return 0;if(s->handling)return 1;
 ticks=api.ticks();if(s->parent!=parent){notice_reset(s,&api);s->parent=parent;return 0;}
 if((u32)(ticks-s->armed_at)<1000)return 0;
 we_tick(parent);if(s->queued)return 0;
 for(i=0;i<3;i++){u32 *c=card(i),type=STATUS(c);if(ID(c)<WORLD_EVENT_COUNT&&(type==1||type==3)&&!(c[5]&(type==1?OFFER_SHOWN:READY_SHOWN))){pending=1;break;}}
 if(!pending&&ui_town(parent)==town(1))pending=api.get(hwnd,PTR(TRAINING_KEY))!=0;
 if(!pending)pending=expedition_pending()||month_news();
 if(!pending)return 0;s->generation++;s->queued=1;
 if(!api.post(hwnd,NOTICE_MESSAGE,s->generation,parent))s->queued=0;
 return 0;
}
EXPORT u32 SC we_message(u32 hwnd,u32 message,u32 generation,u32 parent){
 NoticeApi api;NoticeQueue *s;
 if(message!=NOTICE_MESSAGE||hwnd!=MAIN_HWND||!notice_api(&api))return 0;
 s=notice_state(&api,hwnd,0);if(!s||!s->queued||s->generation!=generation||s->parent!=parent)return 0;
 s->queued=0;
 if(s->handling||api.get(hwnd,PTR(LOADING_KEY))||!notice_parent(parent))return 0;
 /* An open command screen owns the flag. Idle posts the notice again later. */
 if(V(S_BASE)==S_MAGIC&&(G(82)&AUTO_BUSY))return 0;
 if((u32)(api.ticks()-s->armed_at)<1000)return 0;
 s->handling=1;
 {u32 count=ui_town(parent)==town(1)?api.remove(hwnd,PTR(TRAINING_KEY)):0;if(count){char text[180];G(82)|=AUTO_BUSY;FMT(text,"재훈련이 완료되었습니다. 총 %d명이 재훈련을 마쳤습니다. 해당 도시의 대기 명단에서 확인할 수 있습니다.",count);scene_say(parent,ART_RESEARCH,"재훈련 완료",text);G(82)&=~AUTO_BUSY;}else{int shown;G(82)|=AUTO_BUSY;shown=expedition_present(parent);G(82)&=~AUTO_BUSY;if(!shown)shown=we_present(parent);
    if(!shown&&month_news()){
        G(38)|=MONTH_NOTICE_SHOWN;G(82)|=AUTO_BUSY;
        show_calendar(parent,0);G(82)&=~AUTO_BUSY;
    }}}
 if(api.get(hwnd,PTR(NOTICE_KEY))==PTR(s)){s->handling=0;s->armed_at=api.ticks();}
 return 0;
}
