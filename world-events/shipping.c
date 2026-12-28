/* Merchant ships are independent of land formations. Never save actor pointers. */
#include "sea_routes.h"
typedef struct Vessel Vessel;
enum { SL_EMPTY, SL_BUILD, SL_DOCK, SL_SAIL, SL_PIRATE, SL_STORM };
enum { SL_NONE, SL_READY, SL_LAND, SL_DIVERT, SL_ALARM, SL_DAMAGE, SL_WIN, SL_PAID, SL_ESCAPE, SL_FLED };
typedef struct {const char *name;int capacity,speed,cannon,price,iron;} Hull;
static const Hull hulls[]={
    {"빈 선대",0,1,0,0,0},
    {"제비급 쾌속선",60,96,22,300000,20},
    {"들소급 화물선",108,60,28,600000,45},
    {"해오라기급 무장선",72,76,42,500000,80}
};
static const char *const ship_mod[]={"기본형","확장 선창","증기 기관","장갑포"};
static int port_index(int id){
    for(int i=0;i<SEA_PORTS;i++)if(ports[i]==id)return i;
    return -1;
}
static int port_open(int id){
    return port_index(id)>=0&&trade_destination(town(id));
}
static int ship_units(const Vessel *v){
    int n=0;
    for(int g=0;g<GOODS;g++)n+=v->lot[g].units;
    return n;
}
static int ship_capacity(const Vessel *v){return hulls[v->type].capacity+(v->mod==1?24:0);}
static int ship_strength(const Vessel *v){return hulls[v->type].cannon+(v->mod==3?16:0);}
/* In transit, event 1/2 is pending. A resolved encounter stores the
   additional hours spent at the midpoint until the next docking. */
static int ship_delay(const Vessel *v){return v->state==SL_SAIL&&v->event>2?v->event:0;}
static int fleet_valid(const EXSave *s){
    for(int i=0;i<3;i++){
        const Vessel *v=s->fleet+i;
        if(v->type>3||v->mod>3||v->state>SL_STORM||v->log>SL_FLED||v->hp>100)return 0;
        if(!v->type){
            if(v->state||v->port||v->dest||v->start||v->due||v->hp||v->event||v->log||v->mod)return 0;
        }else if(!v->hp||!v->state||port_index(v->port)<0)return 0;
        if(v->state>=SL_SAIL){
            if(port_index(v->dest)<0||v->port==v->dest||v->due<=v->start||v->due-v->start>1440)return 0;
            if(v->state==SL_PIRATE&&(v->event<1||v->event>100))return 0;
            if(v->state==SL_STORM&&v->event!=2)return 0;
            int delay=ship_delay(v);
            if(delay&&((delay!=6&&delay!=12&&delay!=24)||v->due-v->start<=(u32)delay))return 0;
        }else if(v->dest||v->event||(v->state==SL_BUILD&&(v->due<=v->start||v->due-v->start!=24*v->type)))return 0;
        for(int g=0;g<GOODS;g++){
            const CargoLot *l=v->lot+g;
            if(!l->units){if(l->cost||l->source)return 0;}
            else if(v->state<SL_DOCK||!lot_cost(l)||port_index(lot_origin(l))<0||lot_cost(l)>900*l->units)return 0;
        }
        if(ship_units(v)>ship_capacity(v))return 0;
    }
    return 1;
}
static int port_arrived(const EXSave *s,u32 t){
    if(t)for(int i=0;i<3;i++){
        const Vessel *v=s->fleet+i;
        if(v->state!=SL_DOCK||v->port!=V(t+4))continue;
        for(int g=0;g<GOODS;g++)
            if(v->lot[g].units&&lot_origin(v->lot+g)!=v->port)return i;
    }
    return -1;
}
/* Optional F8 campaign. EXSave::guards holds garrison formations for cities
   2..62 only (militia[63], alert_city <= 62). Slot 63 is the unused sentinel.
   Never take ownership of an occupied row. Respect both 3-bit nibbles.
   Layout: tag, resolved scenes, 3 ports, 6 responses, legacy, tag, 3 arrivals.
   Slot-local, version 1, no changes to EXSave length or offsets. */
#define AG_ROW(s) ((s)->guards[63])
static int ag_code(int port){int n=port_index(port)+1;return (n&7)+((n>>3)<<4);}
static int ag_id(int code){
    int n=(code&7)+((code>>4)<<3);
    return n>=1&&n<=SEA_PORTS?ports[n-1]:0;
}
static int ag_status(const EXSave *s){
    const unsigned char *r=AG_ROW(s);
    if(!r[0]){
        for(int i=1;i<16;i++)if(r[i])return -1;
        return 0;
    }
    if(r[0]!=0x53||r[12]!=0x61||r[1]>6||r[11]>3||(r[11]&&r[1]!=6))return -1;
    for(int i=0;i<6;i++){
        if(i<r[1]?(r[5+i]<1||r[5+i]>2):r[5+i]!=0)return -1;
    }
    for(int i=0;i<3;i++){
        int id=ag_id(r[2+i]);
        if(i*2<r[1]?id<=1:r[2+i]!=0)return -1;
        if(id)for(int j=0;j<i;j++)if(r[2+j]==r[2+i])return -1;
        if(r[13+i]&&!ag_id(r[13+i]))return -1;
    }
    return r[11]?2:1;
}
static int ag_bonus(const EXSave *s){
    return s&&ag_status(s)==2?AG_ROW(s)[11]:0;
}
static void ag_stamp(EXSave *s,int slot,int id){
    if(slot>=0&&slot<3&&ag_status(s)==1)AG_ROW(s)[13+slot]=id?ag_code(id):0;
}
static int ag_trust(const unsigned char *r){
    return (r[5]==1)+(r[7]==1)+(r[9]==1);
}
static int ag_cipher(const unsigned char *r){return r[6]==1||r[8]==1;}
static const char *const ag_gift[]={"","왕실 금고","밤바다의 키","쌍심지 등잔"};
static const char *const ag_effect[]={"","운항비 20% 절감","해적 위험 12%p 감소","항해 시간 15% 단축"};
static int ag_used(const unsigned char *r,int port){
    for(int i=0;i<3;i++)if(ag_id(r[2+i])==port)return 1;
    return 0;
}
/* Only real arrivals after accepting count. A half-lit station can be
   relocated if its port closes. No forced loss when a player sails away. */
static int ag_target(const unsigned char *r,int port){
    if(r[1]==6)return port==1;
    int pending=ag_id(r[2+r[1]/2]);
    if(pending&&port_open(pending))return pending==port;
    return port!=1&&!ag_used(r,port);
}
static int ag_import(const Vessel *v){
    for(int i=0;i<GOODS;i++)if(v->lot[i].units&&lot_origin(v->lot+i)!=v->port)return 1;
    return 0;
}
/* When several ships wait, one with imported cargo pays the lower price. */
static int ag_vessel(const EXSave *s){
    const unsigned char *r=AG_ROW(s);
    int found=-1;
    for(int i=0;i<3;i++){
        const Vessel *v=s->fleet+i;
        if(v->state!=SL_DOCK||v->port!=ag_id(r[13+i])||!port_open(v->port)||!ag_target(r,v->port))continue;
        if(ag_import(v))return i;
        if(found<0)found=i;
    }
    return found;
}
static const char *ag_order(const EXSave *s){
    const unsigned char *r=AG_ROW(s);
    if(ag_vessel(s)>=0)return "입항 확인 · 신호 결정";
    if(r[1]==6)return "포룸으로 귀항";
    return r[1]%2&&port_open(ag_id(r[2+r[1]/2]))?"점등 중인 항구로 복귀":"새 항구에 입항";
}

typedef struct {int distance,hours,fee,risk,storm;} Sailing;
static Sailing sea_preview(const EXSave *s,const Vessel *v,int target,int units){
    Sailing q={0};
    int d=sea_distance(port_index(v->port),port_index(target));
    if(!d)return q;
    q.distance=d;
    int speed=hulls[v->type].speed+(v->mod==2?28:0);
    speed-=speed*units/(4*ship_capacity(v));
    q.hours=6+(24*d+speed-1)/speed;
    q.fee=200*(12+units+(d*(v->type+2)+9)/10);
    int security=caravan_security(s,v->port,town_actor(v->port))+caravan_security(s,target,town_actor(target));
    q.risk=16+d/12+units/6+(caravan_hot(target)?12:0)-security-(v->type==3?14:0)-(v->mod==3?8:0);
    if(q.risk<4)q.risk=4;
    if(q.risk>68)q.risk=68;
    if(s->prefs&PREF_NO_ROAM)q.risk=0;
    q.storm=4+d/60+((now()/7+target)%4==0?8:0);
    int gift=ag_bonus(s);
    if(gift==1)q.fee-=q.fee/5;
    if(gift==2)q.risk=q.risk>12?q.risk-12:0;
    if(gift==3)q.hours-=q.hours*15/100;
    return q;
}
static Sailing sea_quote(const EXSave *s,const Vessel *v,int target){
    return sea_preview(s,v,target,ship_units(v));
}
static int ship_depart(EXSave *s,Vessel *v,int target){
    if(v->state!=SL_DOCK||v->hp<25||!port_open(v->port)||!port_open(target)||v->port==target)return 0;
    Sailing q=sea_quote(s,v,target);
    if(!q.hours||V(resource(0))<(u32)q.fee)return 0;
    V(resource(0))-=q.fee;
    for(int slot=0;slot<3;slot++)if(v==s->fleet+slot)ag_stamp(s,slot,0);
    int roll=exp_random(s)%100;
    v->event=roll<q.risk?1:roll<q.risk+q.storm?2:0;
    v->state=SL_SAIL;v->dest=target;v->start=V(0x48d388);v->due=v->start+q.hours;v->log=0;
    return 1;
}
static void ship_wear(Vessel *v,int damage){
    v->hp=v->hp>(u32)damage?v->hp-damage:1;
}
static void ship_dock(Vessel *v,int id,int news){
    v->port=id;v->dest=v->start=v->due=v->event=0;
    v->state=SL_DOCK;v->log=news;
}
static void fleet_tick(EXSave *s){
    u32 hour=V(0x48d388);
    for(int i=0;i<3;i++){
        Vessel *v=s->fleet+i;
        if(v->state==SL_BUILD&&hour>=v->due)ship_dock(v,v->port,SL_READY);
        if(v->state==SL_DOCK&&!port_open(v->port)&&port_open(1)){ship_dock(v,1,SL_DIVERT);ag_stamp(s,i,0);}
        if(v->state!=SL_SAIL)continue;
        if(v->event&&!ship_delay(v)&&hour>=v->start+(v->due-v->start)/2){
            if(v->event==1&&!(s->prefs&PREF_NO_ROAM)){v->state=SL_PIRATE;v->event=80;}
            else if(v->event==2)v->state=SL_STORM;
            else v->event=0;
            if(v->event){v->log=SL_ALARM;continue;}
        }
        if(hour<v->due)continue;
        ship_wear(v,3+((int)(v->due-v->start)-ship_delay(v))/36);
        if(port_open(v->dest)){ship_dock(v,v->dest,SL_LAND);ag_stamp(s,i,v->port);}
        else ship_dock(v,port_open(v->port)?v->port:1,SL_DIVERT);
    }
}
static int fleet_notice(EXSave *s,u32 parent){
    static const char *const news[]={"","건조 완료","입항 완료","봉쇄로 대피","항해 중단","선체 손상","해적 격퇴","통행료 지불","도주 성공","화물 손실"};
    for(int i=0;i<3;i++){
        Vessel *v=s->fleet+i;
        if(!v->log)continue;
        if(!parent)return 1;
        int code=v->log;v->log=0;
        char text[182];
        if(code==SL_ALARM)FMT(text,"%d호선 / %s 항로에 %s! 교역소의 항만 메뉴에서 대응하기 전까지 항해가 멈춥니다.",i+1,town_name(v->dest),v->state==SL_PIRATE?"해적 출현":"폭풍 발생");
        else FMT(text,"%d호선 %s / %s / %s. 화물 %d개, 내구 %d. 교역소의 항만 메뉴를 확인하세요.",i+1,hulls[v->type].name,town_name(v->port),news[code],ship_units(v),v->hp);
        scene_say(parent,ART_CONVOY,"선단 보고",text);return 1;
    }
    return 0;
}
static int ship_trade(EXSave *s,Vessel *v,int g,int buy,int price,int q){
    if(v->state!=SL_DOCK||!port_open(v->port)||g<0||g>=GOODS)return 0;
    return settle_lot(s,town(v->port),v->lot+g,ship_capacity(v)-ship_units(v),g,buy,price,q);
}
static int ship_bounty(const Vessel *v){return 5000+ship_units(v)*100;}
static int ship_toll(const Vessel *v){
    int cost=0;
    for(int g=0;g<GOODS;g++)cost+=lot_cost(v->lot+g);
    return 2500+100*((cost+49)/50);
}
static void ship_loss(Vessel *v){
    int n=(ship_units(v)+3)/4;
    for(int g=0;g<GOODS&&n;g++){
        CargoLot *l=v->lot+g;
        if(!l->units)continue;
        int q=l->units<n?l->units:n;
        write_lot(l,lot_origin(l),l->units-q,lot_cost(l)-lot_basis(l,q));
        n-=q;
    }
}
static void ship_resume(Vessel *v,int delay){
    int leg=v->due-v->start,half=leg/2;
    v->start=V(0x48d388)-half;v->due=V(0x48d388)+leg-half+delay;
    v->state=SL_SAIL;v->event=delay;v->log=0;
}
static int escape_chance(const Vessel *v){return 50+(v->type==1?25:0)+(v->mod==2?15:0);}
static void ship_action(EXSave *s,Vessel *v,int action,char *text){
    if(v->state==SL_STORM){
        if(action==0){
            ship_resume(v,24);FMT(text,"안전한 만에서 하루 대기합니다. 선체와 화물을 지켰습니다.");
        }else{
            ship_wear(v,18);ship_resume(v,0);FMT(text,"폭풍을 뚫고 진행합니다. 내구가 18 감소했습니다.");
        }
        return;
    }
    if(v->state!=SL_PIRATE)return;
    if(action==2){
        u32 fee=ship_toll(v);
        if(V(resource(0))<fee){FMT(text,"통행료가 부족합니다. 함포나 도주를 선택하세요.");return;}
        V(resource(0))-=fee;ship_resume(v,0);FMT(text,"통행료 %d겔더를 지불하고 항로를 확보했습니다.",fee);return;
    }
    if(action==3){
        if((int)(exp_random(s)%100)<escape_chance(v)){
            ship_resume(v,0);FMT(text,"해적선을 따돌렸습니다. 화물을 모두 지켰습니다.");return;
        }
        ship_loss(v);ship_wear(v,12);ship_resume(v,6);
        FMT(text,"도주 중 적재 화물의 1/4을 잃었습니다. 항해가 6시간 늦어집니다.");return;
    }
    int hit=ship_strength(v)+(int)(exp_random(s)%9)-4;
    if(action)hit/=2;
    int hurt=(action?6:17)+(int)(exp_random(s)%9)-(v->mod==3?5:0);
    if(action&&exp_random(s)%100<40)hurt=0;
    if(hit>=(int)v->event){
        u32 reward=ship_bounty(v);
        int paid=bank_reward(s,reward);ship_resume(v,0);
        FMT(text,paid?"해적 격퇴! 현상금 %d겔더를 받았습니다. 항해를 계속합니다.":"해적 격퇴! 금고가 가득 차 현상금 %d겔더는 미수금으로 보관합니다. 자금을 쓰면 지급합니다.",reward);return;
    }
    v->event-=hit;ship_wear(v,hurt);
    if(v->hp<=1){
        ship_loss(v);ship_resume(v,12);FMT(text,"긴급 이탈! 화물의 1/4을 잃고 12시간 지연됩니다. 입항 후 수리하세요.");
    }else FMT(text,"적선에 %d 피해를 줬습니다. 아군 피해 %d. 다음 명령을 선택하세요.",hit,hurt);
}
