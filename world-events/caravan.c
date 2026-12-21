/* One encounter roll per loaded army between two stops. Only stable IDs,
   the route and the decision state survive a save, never map pointers. */

static int caravan_valid(const EXSave *s){
 if(s->convoy_battle>9)return 0;
 for(int i=0;i<9;i++){
    const struct Convoy *c=&s->convoy[i];
    if(c->kind>CV_LOST||c->origin>71||c->target>71)return 0;
    if(c->kind&&!c->chief)return 0;
    if(s->convoy_battle==i+1&&(!c->kind||c->kind>=CV_CLEAR||!s->raid_fighting))return 0;
 }
 return 1;
}

static u32 caravan_army(const EXSave *s,int i){
 u32 order[5]={0,0,0,1,i+1},a=resolve_army(order);
 return army_ok(a)&&V(a+4)==town(1)&&V(V(a+0x34))==s->holds[i].chief?a:0;
}

/* Suppress only the second automatic patrol prompt for the actual hauler.
   Direct clicks on a patrol and other armies' contacts still work. */
static int caravan_loaded(const EXSave *s,u32 a){
 if(!army_ok(a)||V(a+4)!=town(1))return 0;
 const CargoHold *h=s->holds+V(a+0x14)-1;
 return h->chief&&h->chief==V(V(a+0x34))&&load_count(h)>0;
}

static int caravan_target(u32 actor){
 u32 w=world(),dest=V(actor+0x50);
 if(!w||!dest)return 0;
 for(int k=0;k<100;k++)if(V(w+0x23c+4*k)==dest&&V(dest+0x7c)){
    u32 id=V(V(dest+0x7c)+4);
    return id<=71?id:0;
 }
 return 0;
}

static int caravan_island(int id){return id>=25&&id<=30;}
static int caravan_sea(int origin,int target){return caravan_island(origin)!=caravan_island(target);}
static int caravan_hot(int target){return (target+now()/10)%4==1;}
static int caravan_foe(int origin,int target){
 return caravan_sea(origin,target)?CV_PIRATES:caravan_hot(target)?CV_MERCS:CV_BANDITS;
}
static const char *const caravan_names[]={"","산적","해적","용병단"};
static const char *caravan_road(int origin,int target){return caravan_names[caravan_foe(origin,target)];}

static int caravan_security(const EXSave *s,int id,u32 actor){
 if(!actor||id<1||id>62)return 0;
 return 2*s->militia[id]+3*guild_level(s,V(actor+0x7c));
}
/* Preview and departure use the same local conditions. Only departure rolls RNG. */
static int caravan_risk(const EXSave *s,int origin,int target,int units){
 if(units<=0||target<=0||origin==target||(s->prefs&PREF_NO_ROAM))return 0;
 u32 a=town_actor(origin),b=town_actor(target);
 int risk=caravan_sea(origin,target)?52:a&&b&&dist(a,b)<=18?16:30;
 if(caravan_hot(target))risk+=16;
 risk+=units>=24?23:units>=12?15:0;
 risk-=caravan_security(s,origin,a)+caravan_security(s,target,b);
 return risk<5?5:risk>85?85:risk;
}

static void caravan_tick(EXSave *s){
 for(int i=0;i<9;i++){
    struct Convoy *c=s->convoy+i;
    CargoHold *h=s->holds+i;
    if(c->kind>=CV_WON||s->convoy_battle==i+1)continue;
    if(!h->chief||h->chief!=c->chief){
        if(c->chief)memset(c,0,sizeof(*c));
        if(!h->chief)continue;
    }
    u32 a=caravan_army(s,i);
    if(!a)continue;
    c->chief=h->chief;
    if(V(a+8)){
        u32 id=V(V(a+8)+4);
        c->origin=id<=71?id:0;
        c->kind=c->target=c->due=0;
        continue;
    }
    if(c->kind||!V(a+0x10)||V(V(a+0x10)+0x808)!=a)continue;
    int target=caravan_target(V(a+0x10));
    if(!target||!load_count(h))continue;
    /* Older saves and departures directly from the shop may lack a dock tick. */
    for(int g=0;!c->origin&&g<GOODS;g++)c->origin=h->lot[g].source;
    c->target=target;
    int risk=caravan_risk(s,c->origin,target,load_count(h));
    c->kind=CV_CLEAR;
    if(!risk)continue;
    u32 roll=exp_random(s);
    if(roll%100>=risk)continue;
    c->kind=caravan_foe(c->origin,target);
    c->due=V(0x48d388)+1+(roll>>16)%4;
 }
}

static int caravan_pending(const EXSave *s){
 if(!combat_ready())return 0;
 for(int i=0;i<9;i++){
    const struct Convoy *c=s->convoy+i;
    if(c->kind>=CV_WON)return i+1;
    if(!c->kind||c->kind>=CV_CLEAR||c->due>V(0x48d388)||(s->prefs&PREF_NO_ROAM))continue;
    if(!c->chief||c->chief!=s->holds[i].chief||!load_count(s->holds+i))continue;
    u32 a=caravan_army(s,i);
    if(a&&!V(a+8)&&V(a+0x10)&&V(V(a+0x10)+0x808)==a)return i+1;
 }
 return 0;
}

/* A loss isn't a sale. Remove the matching fraction of purchase cost but
   leave the trade ledger, local demand and treasury alone. */
static void caravan_lose(CargoHold *h,int n){
 for(int g=0;g<GOODS&&n;g++){
    CargoLot *l=h->lot+g;
    if(!l->units)continue;
    int q=l->units<n?l->units:n;
    l->cost-=l->cost*q/l->units;
    l->units-=q;n-=q;
    if(!l->units)memset(l,0,sizeof(*l));
 }
 if(!load_count(h))h->chief=0;
}

/* Cargo cost is in hundreds of gelder. Round the toll up to a full hundred. */
static u32 caravan_cost(const CargoHold *h){
 u32 cost=0;
 for(int g=0;g<GOODS;g++)cost+=h->lot[g].cost;
 return cost;
}
static u32 caravan_bounty(u32 kind,u32 cost){
 u32 amount=cost*(kind==CV_MERCS?16:kind==CV_PIRATES?12:7);
 return amount>100000?100000:amount;
}
static void caravan_end(EXSave *s,u32 result){
 int i=s->convoy_battle-1;
 s->convoy_battle=0;
 if(i<0||i>=9)return;
 struct Convoy *c=s->convoy+i;
 CargoHold *h=s->holds+i;
 if(result==3){
    /* Old pending wins retain their destination and a date. Never pay at display. */
    c->due=c->chief==h->chief?caravan_bounty(c->kind,caravan_cost(h)):0;
    c->target=0;
    c->kind=CV_WON;
    if(c->due)bank_reward(s,c->due);
 }else{
    c->kind=CV_LOST;
    if(c->chief==h->chief)caravan_lose(h,(load_count(h)+2)/3);
 }
}

static u32 caravan_guard(u32 a){
 if(V(a+0x18)<3)return a;
 u32 actor=V(a+0x10);
 u32 guard=field_interceptor(32*V(actor+0x34),32*V(actor+0x38));
 return guard&&V(guard+4)==town(1)?guard:0;
}

static int caravan_present(u32 parent,EXRuntime *rt){
 static const char *const threats[]={"","고갯길을 막았다. 통행료를 내라!","포문을 열었다. 배를 멈춰라!","퇴로를 봉쇄했다. 돈을 내놓아라!"};
 static const unsigned char profile[]={0,24,28,26};
 EXSave *s=&rt->save;
 int i=caravan_pending(s)-1;
 if(i<0)return 0;
 struct Convoy *c=s->convoy+i;
 CargoHold *h=s->holds+i;
 char info[224],fight[64],pay[64],escape[64];
 if(c->kind>=CV_WON){
    if(c->kind==CV_WON&&!c->target&&c->due)
        FMT(info,"제%d군단 호위 성공! 화물 %d개를 모두 지켰습니다. 현상금 %d겔더를 획득했습니다.",i+1,load_count(h),c->due);
    else FMT(info,"제%d군단 / %s / 남은 화물 %d개",i+1,
        c->kind==CV_WON?"호위 성공! 화물을 지켰습니다.":"호위 실패. 화물의 3분의 1을 잃었습니다.",load_count(h));
    c->kind=CV_CLEAR;
    c->due=0;
    scene_say(parent,ART_CONVOY,"수송 전투 결과",info);
    return 1;
 }
 u32 a=caravan_army(s,i),guard=caravan_guard(a),cost=caravan_cost(h);
 int rate=(c->kind==CV_MERCS?10:c->kind==CV_PIRATES?8:5)-(guard?2:0);
 u32 fee=((cost*rate+99)/100)*100;
 int loss=(c->kind==CV_MERCS?55:c->kind==CV_PIRATES?65:40)-(guard?15:0);
 int level=V(V(guard?guard+0x34:a+0x34)+0x48);
 level+=c->kind==CV_MERCS?5:c->kind==CV_PIRATES?2:-2;
 if(level<5)level=5;
 if(level>90)level=90;
 FMT(info,"제%d군단 / %s행 화물 %d개. %s Lv%d / %s 패배 또는 후퇴 시 1/3 손실.",
     i+1,town_name(c->target),load_count(h),caravan_names[c->kind],level,threats[c->kind]);
 scene_say(parent,ART_CONVOY,"수송로 습격",info);
 if(guard)FMT(fight,"전투 / 제%d군단 · 현상금 %d겔더",V(guard+0x14),caravan_bounty(c->kind,cost));
 FMT(pay,"협상 / %s%d겔더%s",guard?"호위 할인 ":"",fee,V(resource(0))<fee?" (부족)":"");
 FMT(escape,"도망 / ESC / %d%% 확률로 1개 분실",loss);
 int combat=1,negotiation=1;
 for(;;){
    const char *rows[3];int n=0;
    if(combat)rows[n++]=guard?fight:"전투 / 2칸 내 호위군 필요";
    if(negotiation)rows[n++]=pay;
    rows[n++]=escape;
    int k=scene_select(parent,ART_CONVOY,rows,n);
    if(caravan_pending(s)!=i+1)return 1;
    if(combat&&k==0){
        combat=0;
        if(!guard||caravan_guard(caravan_army(s,i))!=guard){
            message(parent,"민간군단은 2칸 안에 호위할 전투군단이 필요합니다. 남은 방법을 선택하세요.");
            continue;
        }
        s->convoy_battle=i+1;rt->raid_battle=s->raid_fighting=1;
        if(((F2)A_BATTLE)(guard,profile[c->kind]*256+level))return 1;
        s->convoy_battle=rt->raid_battle=s->raid_fighting=0;
        message(parent,"전투를 준비할 수 없습니다. 남은 방법을 선택하세요.");
        continue;
    }
    if(negotiation&&k==combat){
        if(V(resource(0))<fee){
            negotiation=0;
            message(parent,"통행료가 부족합니다. 남은 방법을 선택하세요.");
            continue;
        }
        V(resource(0))-=fee;
        c->kind=CV_CLEAR;
        message(parent,"통행료를 내고 화물 전부를 지켰습니다. 수송을 계속합니다.");
    }else{
        int lost=exp_random(s)%100<loss;
        c->kind=CV_CLEAR;
        if(lost)caravan_lose(h,1);
        message(parent,lost?"추격을 피하다 화물 1개를 잃었습니다.":"추격을 따돌려 화물을 모두 지켰습니다.");
    }
    return 1;
 }
}
